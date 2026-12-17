"""Resim üretme: "çiz: deniz kenarında bir kurt" → yapay zekâyla üretilmiş resim.

Sağlayıcı: Pollinations (ücretsiz). `BORU_RESIM_ANAHTARI` verilirse anahtarlı uç nokta
(gen.pollinations.ai), verilmezse anahtarsız eski uç nokta (image.pollinations.ai)
kullanılır. Groq anahtarı varsa Türkçe tarif önce İngilizce ayrıntılı bir isteme
çevrilir ve uygunsuz istekler (çıplaklık, gerçek kişiler, çocuk, aşırı şiddet) geri çevrilir.

Gizlilik: yalnızca tarif metni gönderilir; üretilen resim telefonda saklanmaz
(kullanıcı isterse galeriye kaydeder).
"""

import base64
import json
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from server.ai import dil

ANAHTARSIZ_URL = "https://image.pollinations.ai/prompt/"
ANAHTARLI_URL = "https://gen.pollinations.ai/image/"
AZAMI_TARIF = 400
AZAMI_BAYT = 8 * 1024 * 1024
USER_AGENT = "BORU/1.0"

# Groq olmasa da her zaman uygulanan kaba süzgeç
_YASAK = re.compile(
    r"\b(çıplak|ciplak|nude|naked|porno?|porn|seks|sex|erotik|erotic|nsfw|müstehcen|"
    r"tecavüz|rape|çocuk pornosu|loli|gore|kan gölü|vahşet|kafa kesme|beheading)\w*",
    re.IGNORECASE,
)

ISTEM_TALIMATI = (
    "You convert a user's image request (usually Turkish) into one English prompt for an "
    "image generation model. Keep the user's intent, add helpful visual detail (style, "
    "lighting, composition), at most 60 words, no quotes, no preamble. If the request asks "
    "for nudity or sexual content, anything sexual or suggestive involving minors, a real "
    "identifiable person (celebrity, politician, private person), graphic gore, hate "
    "symbols, or instructions for weapons, reply with exactly: RED"
)


class ResimHatasi(ValueError):
    """Kullanıcıya gösterilebilir hata."""


@dataclass(frozen=True)
class Resim:
    veri_url: str  # data:image/...;base64,...
    istem: str  # sağlayıcıya giden İngilizce istem


def _anahtar() -> str | None:
    return os.environ.get("BORU_RESIM_ANAHTARI") or None


def tarifi_dogrula(tarif: str) -> str:
    tarif = " ".join(str(tarif or "").split())
    if len(tarif) < 3:
        raise ResimHatasi("Ne çizmemi istediğini yaz: çiz: gün batımında bir kurt")
    if len(tarif) > AZAMI_TARIF:
        raise ResimHatasi("Tarif çok uzun, biraz kısalt.")
    if _YASAK.search(tarif):
        raise ResimHatasi("Bu tür resimler çizmiyorum. Başka bir şey dener misin?")
    return tarif


def istem_hazirla(tarif: str) -> str:
    """Groq varsa İngilizce ayrıntılı istem; yoksa tarifin kendisi. RED → ResimHatasi."""
    model = dil.sec()
    if not model.hazir_mi():
        return tarif
    cevap = model.tamamla(
        [{"role": "system", "content": ISTEM_TALIMATI}, {"role": "user", "content": tarif}],
        zaman_asimi=20,
    )
    istem = " ".join((cevap.metin or "").split()).strip('"')
    if istem.upper().startswith("RED"):
        raise ResimHatasi(
            "Bu isteği çizemem (gerçek kişi, uygunsuz ya da şiddet içerikli). "
            "Başka bir şey dener misin?"
        )
    return istem[:600] if len(istem) >= 3 else tarif


def _tur(bayt: bytes) -> str | None:
    if bayt.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if bayt.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if bayt[:4] == b"RIFF" and bayt[8:12] == b"WEBP":
        return "image/webp"
    return None


def _resimden(bayt: bytes, istem: str) -> Resim:
    if len(bayt) > AZAMI_BAYT:
        raise ResimHatasi("Gelen resim çok büyük.")
    tur = _tur(bayt)
    if tur is None:
        raise ResimHatasi("Resim servisi geçerli bir resim döndürmedi.")
    return Resim(f"data:{tur};base64,{base64.b64encode(bayt).decode('ascii')}", istem)


class _GeciciHata(Exception):
    """Servis meşgul / kapalı: sıradaki sağlayıcı denenebilir."""


def _pollinations(istem: str, boyut: int, model: str, zaman_asimi: float) -> bytes:
    params = {
        "width": boyut,
        "height": boyut,
        "nologo": "true",
        "safe": "true",
        "model": model,
        "seed": random.randint(1, 2_000_000_000),
    }
    anahtar = _anahtar()
    taban = ANAHTARLI_URL if anahtar else ANAHTARSIZ_URL
    url = taban + urllib.parse.quote(istem, safe="") + "?" + urllib.parse.urlencode(params)
    basliklar = {"User-Agent": USER_AGENT, "Accept": "image/*"}
    if anahtar:
        basliklar["Authorization"] = f"Bearer {anahtar}"
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers=basliklar), timeout=zaman_asimi
        ) as resp:
            return resp.read(AZAMI_BAYT + 1)
    except urllib.error.HTTPError as e:
        if e.code in (401, 402, 403) and anahtar:
            raise ResimHatasi(
                "Resim anahtarı kabul edilmedi; ⋮ → Uygulama ayarları → Resim anahtarı'nı kontrol et."
            ) from None
        raise _GeciciHata(f"Pollinations HTTP {e.code}") from None
    except Exception as e:
        raise _GeciciHata(f"Pollinations {type(e).__name__}") from None


# --- AI Horde: gönüllülerin bilgisayarlarında çalışan ücretsiz, anonim kullanılabilen servis ---
HORDE_URL = "https://aihorde.net/api/v2"
HORDE_ANONIM = "0000000000"
HORDE_BEKLEME = 150.0  # anonim sıra yavaş olabilir


def _horde_istek(yol: str, govde: dict | None = None, zaman_asimi: float = 30.0) -> dict:
    basliklar = {
        "apikey": os.environ.get("BORU_HORDE_ANAHTARI") or HORDE_ANONIM,
        "Client-Agent": "BORU:1.0:anon",
        "User-Agent": USER_AGENT,
    }
    veri = None
    if govde is not None:
        veri = json.dumps(govde).encode("utf-8")
        basliklar["Content-Type"] = "application/json"
    req = urllib.request.Request(HORDE_URL + yol, data=veri, headers=basliklar)
    with urllib.request.urlopen(req, timeout=zaman_asimi) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _horde(istem: str, bekle=time.sleep, saat=time.monotonic) -> bytes:
    try:
        is_ = _horde_istek(
            "/generate/async",
            {
                "prompt": istem,
                "params": {"width": 512, "height": 512, "steps": 25, "n": 1},
                "nsfw": False,
                "censor_nsfw": True,
                "r2": False,  # resim cevapta base64 gelsin (başka sunucuya gitmeden)
            },
        )
        kimlik = is_["id"]
        bitis = saat() + HORDE_BEKLEME
        while True:
            durum = _horde_istek(f"/generate/check/{kimlik}", zaman_asimi=15)
            if durum.get("faulted"):
                raise _GeciciHata("AI Horde işi başarısız")
            if durum.get("done"):
                break
            if saat() > bitis:
                raise _GeciciHata("AI Horde sırası çok uzun")
            bekle(min(10.0, max(3.0, float(durum.get("wait_time") or 5) / 3)))
        sonuc = _horde_istek(f"/generate/status/{kimlik}", zaman_asimi=30)
        uretim = (sonuc.get("generations") or [{}])[0]
        if uretim.get("censored"):
            raise ResimHatasi("Resim güvenlik süzgecine takıldı. Başka bir tarif dener misin?")
        img = uretim.get("img") or ""
        if img.startswith("http"):
            raise _GeciciHata("AI Horde beklenmedik adres döndürdü")
        return base64.b64decode(img.split(",", 1)[-1])
    except (ResimHatasi, _GeciciHata):
        raise
    except urllib.error.HTTPError as e:
        raise _GeciciHata(f"AI Horde HTTP {e.code}") from None
    except Exception as e:
        raise _GeciciHata(f"AI Horde {type(e).__name__}") from None


def uret(tarif: str, boyut: int = 1024, zaman_asimi: float = 90.0) -> Resim:
    """Sırayla dener: Pollinations (flux, sonra turbo) → AI Horde. Hepsi düşerse ResimHatasi."""
    tarif = tarifi_dogrula(tarif)
    istem = istem_hazirla(tarif)
    hatalar = []
    for model in ("flux", "turbo"):
        try:
            return _resimden(_pollinations(istem, boyut, model, zaman_asimi), istem)
        except _GeciciHata as e:
            hatalar.append(str(e))
    try:
        return _resimden(_horde(istem), istem)
    except _GeciciHata as e:
        hatalar.append(str(e))
    ipucu = (
        ""
        if _anahtar()
        else " Ücretsiz anahtar: enter.pollinations.ai → ⋮ → Uygulama ayarları → Resim anahtarı."
    )
    raise ResimHatasi(
        "Resim servisleri şu an yanıt vermiyor ("
        + "; ".join(hatalar)
        + "). Biraz sonra dene."
        + ipucu
    )
