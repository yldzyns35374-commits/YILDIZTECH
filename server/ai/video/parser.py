"""Türkçe video komutlarını eylemlere çevirir.

Her komut bir sözlüğe dönüşür, örn.:
    "ilk 10 saniyeyi kes"  -> {"eylem": "bastan_sil", "sure": 10.0}
    "2 kat hızlandır"      -> {"eylem": "hiz", "kat": 2.0}
Anlaşılamayan cümle için None döner.
"""

from __future__ import annotations

import re
import unicodedata

SAYILAR = {
    "sıfır": 0,
    "bir": 1,
    "iki": 2,
    "üç": 3,
    "dört": 4,
    "beş": 5,
    "altı": 6,
    "yedi": 7,
    "sekiz": 8,
    "dokuz": 9,
    "on": 10,
    "yirmi": 20,
    "otuz": 30,
    "kırk": 40,
    "elli": 50,
    "altmış": 60,
    "yetmiş": 70,
    "seksen": 80,
    "doksan": 90,
    "yüz": 100,
}

VIDEO_UZANTI = (".mp4", ".mov", ".mkv", ".3gp", ".webm", ".avi", ".m4v")
SES_UZANTI = (".mp3", ".m4a", ".aac", ".wav", ".ogg", ".opus", ".flac")


def kucult(metin: str) -> str:
    """Türkçe kurallarına göre küçük harfe çevirir (I->ı, İ->i)."""
    metin = unicodedata.normalize("NFC", metin)
    metin = metin.replace("I", "ı").replace("İ", "i")
    return metin.lower()


def _yaziyla_sayilari_cevir(metin: str) -> str:
    """'on beş saniye' -> '15 saniye', 'yarım dakika' -> '30 saniye'."""
    metin = re.sub(r"\byarım\s+dakika\w*", "30 saniye", metin)
    metin = re.sub(r"\bbuçuk\s+dakika\w*", "dakika 30 saniye", metin)
    kelimeler = metin.split()
    sonuc, toplam, aktif = [], 0, False
    for k in kelimeler:
        if k in SAYILAR:
            toplam += SAYILAR[k]
            aktif = True
            continue
        if aktif:
            sonuc.append(str(toplam))
            toplam, aktif = 0, False
        sonuc.append(k)
    if aktif:
        sonuc.append(str(toplam))
    return " ".join(sonuc)


def sure_coz(metin: str) -> float | None:
    """Bir metindeki süreyi saniyeye çevirir.

    '1:20' -> 80, '1 dakika 20 saniye' -> 80, '90 sn' -> 90, '2 dk' -> 120.
    """
    m = re.search(r"(\d+):(\d{1,2})(?::(\d{1,2}))?", metin)
    if m:
        a, b, c = m.group(1), m.group(2), m.group(3)
        if c is not None:
            return int(a) * 3600 + int(b) * 60 + int(c)
        return int(a) * 60 + int(b)
    toplam, bulundu = 0.0, False
    for sayi, birim in re.findall(
        r"(\d+(?:[.,]\d+)?)\s*(saat|sa\b|dakika\w*|dk\w*|saniye\w*|sn\w*|s\b)", metin
    ):
        deger = float(sayi.replace(",", "."))
        if birim.startswith("sa") and not birim.startswith("san"):
            toplam += deger * 3600
        elif birim.startswith("d"):
            toplam += deger * 60
        else:
            toplam += deger
        bulundu = True
    return toplam if bulundu else None


def _iki_sure(metin: str) -> tuple[float, float] | None:
    """'10 ile 20 saniye arası', '0:10-0:25 arası', '10. saniyeden 20. saniyeye'."""
    m = re.search(r"(\d+:\d{1,2})\s*(?:ile|ve|-|–|den|dan|'den|'dan)\s*(\d+:\d{1,2})", metin)
    if m:
        return sure_coz(m.group(1)), sure_coz(m.group(2))
    m = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(saniye\w*|sn|dakika\w*|dk)?\.?\s*(?:ile|ve|-|–|'?[dt][ae]n)\s*"
        r"(\d+(?:[.,]\d+)?)\s*\.?\s*(saniye\w*|sn|dakika\w*|dk)",
        metin,
    )
    if m:
        birim1 = m.group(2) or m.group(4)
        a = sure_coz(f"{m.group(1)} {birim1}")
        b = sure_coz(f"{m.group(3)} {m.group(4)}")
        if a is not None and b is not None:
            return a, b
    return None


def dosyalari_bul(ham: str) -> tuple[list[str], list[str]]:
    """Komuttaki video ve ses dosya adlarını ayırır (orijinal harf büyüklüğüyle)."""
    videolar, sesler = [], []
    for parca in re.findall(r"\"([^\"]+)\"|'([^']+)'|(\S+)", ham):
        yol = next(p for p in parca if p)
        yol = yol.strip(",;")
        alt = yol.lower()
        if alt.endswith(VIDEO_UZANTI):
            videolar.append(yol)
        elif alt.endswith(SES_UZANTI):
            sesler.append(yol)
    return videolar, sesler


def _tirnak_icindeki_yazi(ham: str) -> str | None:
    """Tırnak içindeki yazıyı bulur; dosya adlarını atlar."""
    for m in re.finditer(r"[\"“”']([^\"“”']+)[\"“”']", ham):
        aday = m.group(1).strip()
        if not aday.lower().endswith(VIDEO_UZANTI + SES_UZANTI):
            return aday
    m = re.search(r"(?:yazı|metin|başlık)\s*(?:ekle)?\s*:\s*(.+)$", ham, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None


VIDEO_KELIMELERI = (
    "video",
    "klip",
    "saniye",
    "dakika",
    "kes",
    "kırp",
    "hızlandır",
    "yavaşlat",
    "birleştir",
    "müzik",
    "altyazı",
    "dikey",
    "reels",
    "tiktok",
    "shorts",
    "sesi kapat",
    "sessiz",
    "yazı ekle",
    "başa",
    "sona",
    "kısım",
    "boşluk",
)
# Tek başına video komutu olduğunu gösteren kelimeler
GUCLU_KELIMELER = (
    "altyazı",
    "dikey",
    "reels",
    "tiktok",
    "shorts",
    "sessiz kısım",
    "boşlukları",
    "9:16",
)


def video_komutu_mu(ham: str) -> bool:
    """Cümle bir video komutuna benziyor mu? (BÖRÜ yönlendirmesi için)"""
    m = kucult(ham)
    if re.match(r"^\s*(boru)?video\b", m):
        return True
    if any(u in m for u in VIDEO_UZANTI):
        return True
    if any(k in m for k in GUCLU_KELIMELER):
        return True
    if re.search(r"\d+\s*kat (hızlandır|yavaşlat)|yarı hıza", m):
        return True
    puan = sum(1 for k in VIDEO_KELIMELERI if k in m)
    return puan >= 2 or bool(re.search(r"\bvideo\w*\b", m) and puan >= 1)


def coz(ham: str) -> dict | None:
    """Türkçe komutu eyleme çevirir."""
    metin = kucult(ham).strip()
    metin = re.sub(r"^(börü|hey börü|boru)[,\s]+", "", metin)
    metin = re.sub(r"^(boru)?video\s+", "", metin)
    metin = _yaziyla_sayilari_cevir(metin)
    videolar, sesler = dosyalari_bul(ham)
    eylem: dict | None = None

    # --- yardım / bilgi / seçim ---
    if re.fullmatch(r"\d{1,2}", metin):  # listeden numarayla seçim
        eylem = {"eylem": "sec"}
    elif re.fullmatch(r"(yardım|komutlar|ne yapabilirsin\??|help)", metin):
        eylem = {"eylem": "yardim"}
    elif re.match(r"^(seç|aç)\b", metin) or "videoyu seç" in metin:
        eylem = {"eylem": "sec"}
    elif re.search(r"\b(listele|son videolar|videolarım)\b", metin):
        eylem = {"eylem": "listele"}
    elif re.search(r"\b(bilgi|kaç saniye|uzunluğu|süresi ne)\b", metin):
        eylem = {"eylem": "bilgi"}
    elif re.search(r"\b(geri al)\b", metin):
        eylem = {"eylem": "geri_al"}

    # --- sessiz kısımları silme ---
    elif re.search(
        r"(sessiz|boş|ölü)\w* (kısım|yer|an|bölüm)\w*|boşlukları|sessizlikleri|duraksamaları", metin
    ):
        eylem = {"eylem": "sessizleri_sil"}

    # --- birleştirme ---
    elif "birleştir" in metin:
        eylem = {"eylem": "birlestir"}

    # --- hız ---
    elif re.search(r"hızlandır|yavaşlat|\bhız\b|\bhızı\b", metin):
        kat = None
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:kat|x\b)", metin) or re.search(
            r"\bx\s*(\d+(?:[.,]\d+)?)", metin
        )
        if m:
            kat = float(m.group(1).replace(",", "."))
        elif "yarı" in metin:
            kat = 2.0 if "yavaş" not in metin else 0.5
        if "yavaş" in metin:
            if kat is None:
                kat = 0.5
            elif kat > 1:
                kat = 1 / kat
        elif kat is None:
            kat = 1.5
        eylem = {"eylem": "hiz", "kat": round(kat, 3)}
        aralik = _iki_sure(metin)
        if aralik:
            eylem["bas"], eylem["son"] = sorted(aralik)

    # --- dikey ---
    elif re.search(r"dikey|reels|tiktok|shorts|9:16|hikaye için", metin):
        eylem = {"eylem": "dikey"}

    # --- ses kapatma ---
    elif re.search(r"\bses(i|ini)? (kapat|sil|kaldır|at)|sessiz yap|sessize al", metin):
        eylem = {"eylem": "sessiz"}

    # --- müzik ---
    elif re.search(r"müzik|şarkı|fon (sesi|müziği)", metin):
        seviye = 0.25
        if re.search(r"yüksek|yüksek sesle|baskın", metin):
            seviye = 0.6
        elif re.search(r"hafif|kısık|alçak", metin):
            seviye = 0.15
        eylem = {"eylem": "muzik", "seviye": seviye}

    # --- altyazı (Aşama 2) ---
    elif "altyazı" in metin:
        dil = "tr"
        if re.search(r"ingilizce|english", metin):
            dil = "en"
        elif re.search(r"otomatik dil|dili algıla", metin):
            dil = "auto"
        eylem = {"eylem": "altyazi", "dil": dil}

    # --- yazı ---
    elif re.search(r"yazı|yaz\b|metin ekle|başlık", metin):
        yazi = _tirnak_icindeki_yazi(ham)
        konum = "alt"
        if re.search(r"\b(üst|yukarı|tepe)", metin):
            konum = "ust"
        elif re.search(r"\b(orta|ortaya)", metin):
            konum = "orta"
        sure = None
        if re.search(r"\bbaşa\b|başında|başta", metin):
            sure = sure_coz(metin) or 3.0
        eylem = {"eylem": "yazi", "yazi": yazi, "konum": konum, "sure": sure}

    # --- kesme ---
    elif re.search(r"\b(kes|kırp|sil|at|çıkar|al|tut|bırak|ayır)\w*\b", metin):
        tut = bool(re.search(r"\b(al|tut|bırak|ayır)\b|\bsadece\b", metin))
        aralik = _iki_sure(metin)
        if aralik:
            a, b = sorted(aralik)
            eylem = {"eylem": "aralik_tut" if tut else "aralik_sil", "bas": a, "son": b}
        else:
            sure = sure_coz(metin)
            if sure is not None:
                if re.search(r"\bson\b|sondan|sonundaki|sonunu", metin):
                    eylem = {"eylem": "sondan_tut" if tut else "sondan_sil", "sure": sure}
                elif re.search(r"\bilk\b|baştan|başından|başındaki|başını", metin) or tut:
                    eylem = {"eylem": "bastan_tut" if tut else "bastan_sil", "sure": sure}

    if eylem is None:
        return None
    eylem["videolar"] = videolar
    eylem["sesler"] = sesler
    return eylem
