"""📝 Otomatik altyazı: ses dosyasını Groq Whisper ile zamanlı bölümlere döker.

BÖRÜ Video, kullanıcının onayıyla kliplerin yalnızca sesini BÖRÜ'ye verir; BÖRÜ bu modülle
yazıya döker ve bölümleri ({bas, son, metin}, saniye) geri döndürür. Saf Python: urllib.
"""

import json
import os
import urllib.error
import urllib.request
import uuid

from server.ai.dil.groq import API_HOST, USER_AGENT, api_anahtari

SES_URL = f"https://{API_HOST}/openai/v1/audio/transcriptions"
MODEL = "whisper-large-v3-turbo"
AZAMI_BAYT = 25 * 1024 * 1024  # Groq ücretsiz katman sınırı
AZAMI_HARF = 42  # bir altyazı satırı (okunabilirlik)


def _cok_parcali(alanlar: dict[str, str], dosya_adi: str, veri: bytes) -> tuple[bytes, str]:
    sinir = "----boru" + uuid.uuid4().hex
    parcalar: list[bytes] = []
    for ad, deger in alanlar.items():
        parcalar.append(
            f'--{sinir}\r\nContent-Disposition: form-data; name="{ad}"\r\n\r\n{deger}\r\n'.encode()
        )
    parcalar.append(
        (
            f'--{sinir}\r\nContent-Disposition: form-data; name="file"; filename="{dosya_adi}"\r\n'
            "Content-Type: audio/mp4\r\n\r\n"
        ).encode()
        + veri
        + b"\r\n"
    )
    parcalar.append(f"--{sinir}--\r\n".encode())
    return b"".join(parcalar), f"multipart/form-data; boundary={sinir}"


def bol(bolumler: list[dict], azami: int = AZAMI_HARF) -> list[dict]:
    """Uzun bölümleri kelime sınırından, süreyi harf sayısıyla orantılı paylaştırarak böler."""
    sonuc: list[dict] = []
    for b in bolumler:
        metin = " ".join(str(b.get("metin", "")).split())
        if not metin:
            continue
        bas, son = float(b["bas"]), float(b["son"])
        if len(metin) <= azami:
            sonuc.append({"bas": round(bas, 2), "son": round(son, 2), "metin": metin})
            continue
        satirlar, satir = [], ""
        for kelime in metin.split(" "):
            aday = f"{satir} {kelime}".strip()
            if satir and len(aday) > azami:
                satirlar.append(satir)
                satir = kelime
            else:
                satir = aday
        if satir:
            satirlar.append(satir)
        toplam = sum(len(s) for s in satirlar) or 1
        t = bas
        for s in satirlar:
            pay = (son - bas) * len(s) / toplam
            sonuc.append({"bas": round(t, 2), "son": round(t + pay, 2), "metin": s})
            t += pay
    return sonuc


def yaziya_dok(yol: str, dil: str = "tr", zaman_asimi: float = 120.0) -> dict:
    """{"segmentler": [{"bas", "son", "metin"}...]} ya da {"hata": "..."} döndürür."""
    key = api_anahtari()
    if not key:
        return {"hata": "Groq anahtarı yok: BÖRÜ'de menüden anahtarını ekle."}
    try:
        boyut = os.path.getsize(yol)
    except OSError:
        return {"hata": "Ses dosyası okunamadı."}
    if boyut == 0:
        return {"hata": "Ses dosyası boş."}
    if boyut > AZAMI_BAYT:
        return {"hata": "Ses çok uzun (25 MB sınırı): klibi bölüp tekrar dene."}
    with open(yol, "rb") as f:
        veri = f.read()
    alanlar = {
        "model": MODEL,
        "response_format": "verbose_json",
        "temperature": "0",
    }
    if dil:
        alanlar["language"] = dil
    govde, tur = _cok_parcali(alanlar, os.path.basename(yol) or "ses.m4a", veri)
    istek = urllib.request.Request(
        SES_URL,
        data=govde,
        headers={"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT, "Content-Type": tur},
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            cevap = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return {"hata": "Groq anahtarı geçersiz."}
        if e.code == 429:
            return {"hata": "Groq sınırına ulaşıldı, biraz sonra tekrar dene."}
        return {"hata": f"Groq hatası (HTTP {e.code})."}
    except (urllib.error.URLError, TimeoutError, OSError):
        return {"hata": "İnternete ulaşılamadı."}
    except ValueError:
        return {"hata": "Groq'tan anlaşılmayan cevap geldi."}
    bolumler = []
    for s in cevap.get("segments") or []:
        try:
            bolumler.append(
                {"bas": float(s["start"]), "son": float(s["end"]), "metin": s.get("text", "")}
            )
        except (KeyError, TypeError, ValueError):
            continue
    if not bolumler and str(cevap.get("text", "")).strip():
        bolumler.append(
            {"bas": 0.0, "son": float(cevap.get("duration") or 3.0), "metin": cevap["text"]}
        )
    return {"segmentler": bol(bolumler)}
