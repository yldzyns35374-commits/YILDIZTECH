"""📝 Otomatik altyazı: ses dosyasını Groq Whisper ile zamanlı bölümlere döker.

BÖRÜ Video, kullanıcının onayıyla kliplerin yalnızca sesini BÖRÜ'ye verir; BÖRÜ bu modülle
yazıya döker ve bölümleri ({bas, son, metin}, saniye) geri döndürür. Saf Python: urllib.
"""

import json
import os
import re
import urllib.error
import urllib.request
import uuid

from server.ai.dil.groq import API_HOST, USER_AGENT, api_anahtari

SES_URL = f"https://{API_HOST}/openai/v1/audio/transcriptions"
MODEL = "whisper-large-v3-turbo"
AZAMI_BAYT = 25 * 1024 * 1024  # Groq ücretsiz katman sınırı
AZAMI_HARF = 42  # bir altyazı satırı (okunabilirlik)


def _cok_parcali(alanlar, dosya_adi: str, veri: bytes) -> tuple[bytes, str]:
    """alanlar: sözlük ya da (ad, değer) listesi (aynı ad birden çok kez geçebilir)."""
    sinir = "----boru" + uuid.uuid4().hex
    parcalar: list[bytes] = []
    for ad, deger in alanlar.items() if isinstance(alanlar, dict) else alanlar:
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


def _sade(s: str) -> str:
    return re.sub(r"[^\w]", "", s.casefold())


def _kelime_zamanlari(jetonlar: list[str], kelimeler: list[dict], bas: float, son: float):
    """Satırdaki her jetona (boşlukla ayrılmış sözcük) Whisper kelime zamanı eşler.

    Sırayla, yazımı (noktalama ve büyük harf yok sayılarak) eşleşenler alınır; eşleşmeyenlerin
    zamanı komşulardan harf sayısıyla orantılı doldurulur. [[bas, son], ...] (saniye).
    """
    n = len(jetonlar)
    zaman: list[list[float] | None] = [None] * n
    if len(kelimeler) == n:
        zaman = [[float(k["start"]), float(k["end"])] for k in kelimeler]
    else:
        j = 0
        for i, jeton in enumerate(jetonlar):
            hedef = _sade(jeton)
            for ileri in range(j, min(len(kelimeler), j + 4)):
                if _sade(str(kelimeler[ileri].get("word", ""))) == hedef and hedef:
                    zaman[i] = [float(kelimeler[ileri]["start"]), float(kelimeler[ileri]["end"])]
                    j = ileri + 1
                    break
    # boşlukları doldur: bilinen iki nokta arasında harf sayısıyla orantılı
    i = 0
    while i < n:
        if zaman[i] is not None:
            i += 1
            continue
        k = i
        while k < n and zaman[k] is None:
            k += 1
        t0 = zaman[i - 1][1] if i > 0 else bas
        t1 = zaman[k][0] if k < n else son
        t1 = max(t0, t1)
        harf = [max(1, len(jetonlar[m])) for m in range(i, k)]
        toplam, t = sum(harf), t0
        for m, h in zip(range(i, k), harf, strict=True):
            pay = (t1 - t0) * h / toplam
            zaman[m] = [t, t + pay]
            t += pay
        i = k
    return [[round(a, 2), round(max(a, b), 2)] for a, b in zaman]


def bol(
    bolumler: list[dict], azami: int = AZAMI_HARF, kelimeler: list[dict] | None = None
) -> list[dict]:
    """Uzun bölümleri kelime sınırından böler.

    kelimeler (Whisper kelime zamanları) verilirse her satıra "kelimeler" ([[bas, son], ...])
    eklenir ve satır sınırları gerçek kelime zamanlarından gelir (🎤 karaoke altyazı); yoksa
    süre harf sayısıyla orantılı paylaştırılır.
    """
    sonuc: list[dict] = []
    kalan = sorted(kelimeler or [], key=lambda k: float(k.get("start", 0)))
    for b in bolumler:
        metin = " ".join(str(b.get("metin", "")).split())
        if not metin:
            continue
        bas, son = float(b["bas"]), float(b["son"])
        if kelimeler is not None:
            jetonlar = metin.split(" ")
            # bu bölüme düşen kelimeler (orta noktası bölüm içinde)
            icinde = [
                k
                for k in kalan
                if float(k["start"]) + (float(k["end"]) - float(k["start"])) / 2 <= son + 0.05
            ]
            kalan = kalan[len(icinde) :]
            zaman = _kelime_zamanlari(jetonlar, icinde, bas, son)
            satir: list[int] = []
            for i in range(len(jetonlar)):
                aday = " ".join(jetonlar[m] for m in [*satir, i])
                if satir and len(aday) > azami:
                    sonuc.append(_kelimeli(jetonlar, zaman, satir))
                    satir = []
                satir.append(i)
            if satir:
                sonuc.append(_kelimeli(jetonlar, zaman, satir))
            continue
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


def _kelimeli(jetonlar: list[str], zaman: list[list[float]], sira: list[int]) -> dict:
    z = [zaman[i] for i in sira]
    return {
        "bas": z[0][0],
        "son": z[-1][1],
        "metin": " ".join(jetonlar[i] for i in sira),
        "kelimeler": z,
    }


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
    alanlar = [
        ("model", MODEL),
        ("response_format", "verbose_json"),
        ("temperature", "0"),
        # 🎤 karaoke altyazı için kelime zamanları da istenir
        ("timestamp_granularities[]", "segment"),
        ("timestamp_granularities[]", "word"),
    ]
    if dil:
        alanlar.append(("language", dil))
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
    kelimeler = []
    for k in cevap.get("words") or []:
        try:
            kelimeler.append(
                {"word": str(k["word"]), "start": float(k["start"]), "end": float(k["end"])}
            )
        except (KeyError, TypeError, ValueError):
            continue
    return {"segmentler": bol(bolumler, kelimeler=kelimeler or None)}
