"""🎬 Sözle video düzenleme: "videonun ilk 5 saniyesini kes, sesini kapat" → BÖRÜ Video ayarı.

BÖRÜ videoyu kendisi düzenlemez: isteği ayarlara çevirir, telefondaki ayrı BÖRÜ Video
uygulaması bu ayarlarla açılır. Kullanıcı videoyu orada seçer, ayarları görür ve kaydeder
(dışa aktarma her zaman kullanıcının dokunuşuyla başlar). Video telefondan çıkmaz.
"""

from __future__ import annotations

import re

# İstek "video" kelimesini ve bir düzenleme fiilini birlikte içermeli; soru değil, emir olmalı.
_VIDEO = re.compile(
    r"(?<!\w)(?:videoyu|videonun|videomu|videomun|videodaki|videoda|videoya|klibi|klibin|"
    r"(?:bu|şu|son)\s+video\w*)(?!\w)"
)
_ACIK_KOMUT = re.compile(
    r"^\s*(?:video\s+düzenle|videoyu\s+düzenle|börü\s+video(?:['’]?yu)?\s+aç)\s*[:!.]?\s*"
)
_FIIL = re.compile(
    r"(?<!\w)(?:kes|kırp|sil|at|çıkar|kapat|kaldır|uygula|koy|ver|hızlandır|yavaşlat|döndür|çevir|yap|ekle|"
    r"küçült|sıkıştır|azalt|düşür|al|bırak|parlat|aydınlat|canlandır|düzenle|olsun)(?!\w)"
)
_SORU = re.compile(
    r"\?|(?<!\w)(?:nasıl|neden|niçin|nedir|ne\s+zaman|hangi|m[ıiuü]s[ıiuü]n|m[ıiuü]y[ıiuü]m)(?!\w)"
)

# 1:30, 90, 1,5 gibi zamanlar (saniyeye çevrilir)
_ZAMAN = r"(\d{1,2}:\d{2}|\d+(?:[.,]\d+)?)"
_SN = r"\s*(?:\.|'?\s*(?:d[ae]n|t[ae]n|y?[ae]|nc[ıiuü]|inci|ıncı|üncü|uncu))?\s*(?:sn|saniye|saniyey[ei]|saniyed[ae]n|saniyeye|saniyesin[ie]|saniyesi)"

_ILK = re.compile(r"(?<!\w)ilk\s+" + _ZAMAN + _SN + r"\S*\s+(kes|sil|at|çıkar|kırp|al|bırak)")
_SON = re.compile(r"(?<!\w)son\s+" + _ZAMAN + _SN + r"\S*\s+(kes|sil|at|çıkar|kırp|al|bırak)")
_ARALIK = re.compile(
    _ZAMAN
    + r"\s*(?:\.|'?\s*(?:d[ae]n|t[ae]n))?\s*(?:saniyeden|sn'?den|sn|saniye)?\s*(?:ile|-|–|ila)\s*"
    + _ZAMAN
    + r"\s*(?:\.|'?\s*(?:y?[ae]|nc[ıiuü]))?\s*(?:saniye|sn)\w*\s*(?:kadar|aras[ıi]\w*)"
)
_HIZ_KAT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:kat|x)\s*(hızl|yavaş)?")
_YAZI = re.compile(r"[\"“”'‘’«](.{1,80}?)[\"“”'’»]")
_KALITE = re.compile(r"(?<!\d)(480|720|1080)\s*p(?!\w)")

FILTRELER = {
    "siyah_beyaz": r"siyah\s*-?\s*beyaz",
    "negatif": r"negatif",
    "sepya": r"sepya|sepia",
    "sicak": r"sıcak\s+(?:renk|ton|filtre|hava)\w*",
    "soguk": r"soğuk\s+(?:renk|ton|filtre|hava)\w*",
    "canli": r"canl[ıi]|renkleri\s+canland[ıi]r|doygun",
    "soluk": r"soluk|vintage|eski\s+film|nostalji",
    "parlak": r"parlat|aydınlat|parlak",
    "kontrast": r"kontrast",
}
FILTRE_ADLARI = {
    "siyah_beyaz": "siyah beyaz",
    "negatif": "negatif",
    "sepya": "sepya",
    "sicak": "sıcak tonlar",
    "soguk": "soğuk tonlar",
    "canli": "canlı renkler",
    "soluk": "soluk (eski film)",
    "parlak": "parlak",
    "kontrast": "yüksek kontrast",
}
# Görüntü efektleri (BÖRÜ Video'daki Efektler.EFEKTLER ile aynı kimlikler)
EFEKTLER = {
    "yakinlas": r"yakınlaş(?:ma)?\s+efekt\w*|(?:yavaşça\s+)?yakınlaş(?:tır)?arak|zoom\s*in",
    "uzaklas": r"uzaklaş(?:ma)?\s+efekt\w*|uzaklaşarak|zoom\s*out",
    "nabiz": r"nabız|kalp\s+atışı|ritim\w*\s+efekt\w*",
    "sarsinti": r"sarsıntı|sars|titre",
    "ayna": r"ayna|aynala",
    "ruya": r"rüya|bulanık|flu\b|blur",
    "isik": r"(?:ışık|parlama)\s+efekt\w*|ışıl\s*ışıl|flaş",
}
EFEKT_ADLARI = {
    "yakinlas": "yavaş yakınlaşma",
    "uzaklas": "yavaş uzaklaşma",
    "nabiz": "nabız (ritimli büyüme)",
    "sarsinti": "sarsıntı (el kamerası)",
    "ayna": "ayna (yatay çevirme)",
    "ruya": "rüya (yumuşak bulanıklık)",
    "isik": "ışık (ritimli parlama)",
}
GECISLER = {
    "kararma": r"karar(?:ma|arak)\s*(?:geçiş\w*)?|siyaha\s+geç|fade",
    "yakinlasma": r"yakınlaşma\s+geçiş\w*|yakınlaşarak\s+geç\w*|zoom\s+geçiş\w*",
}
GECIS_ADLARI = {"kararma": "kararma", "yakinlasma": "yakınlaşma"}
ORAN_ADLARI = {"9:16": "dikey 9:16", "16:9": "yatay 16:9", "1:1": "kare 1:1"}


def _kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _saniye(deger: str) -> float:
    if ":" in deger:
        dk, sn = deger.split(":")
        return int(dk) * 60 + int(sn)
    return float(deger.replace(",", "."))


def _sn_yazi(sn: float) -> str:
    return (f"{sn:g}" if sn < 60 else f"{int(sn // 60)}:{int(sn % 60):02d}").replace(".", ",")


def video_istegi_mi(metin: str) -> bool:
    low = _kucuk(metin.strip())
    if _ACIK_KOMUT.match(low):
        return True
    return bool(_VIDEO.search(low) and _FIIL.search(low) and not _SORU.search(low))


def coz(metin: str) -> dict | None:
    """Video düzenleme isteğini BÖRÜ Video ayarına çevirir; istek değilse None."""
    if not video_istegi_mi(metin):
        return None
    low = _kucuk(metin.strip())
    tirnakli = _YAZI.search(metin)
    # tırnak içindeki yazı diğer kuralları etkilemesin
    if tirnakli:
        low = low.replace(_kucuk(tirnakli.group(0)), " ")
    ayar: dict = {}

    if m := _ARALIK.search(low):
        bas, son = _saniye(m.group(1)), _saniye(m.group(2))
        if son > bas:
            ayar["bas_sn"], ayar["son_sn"] = bas, son
    if m := _ILK.search(low):
        sn = _saniye(m.group(1))
        if m.group(2) in ("al", "bırak"):
            ayar["bas_sn"], ayar["son_sn"] = 0, sn
        else:
            ayar["bas_sn"] = sn
    if m := _SON.search(low):
        sn = _saniye(m.group(1))
        if m.group(2) in ("al", "bırak"):
            ayar["son_kalan_sn"] = sn
        else:
            ayar["sondan_sn"] = sn

    if re.search(r"ses(?:i|ini|siz)?\s*(?:kapat|sil|kaldır|kıs|at)|sessiz", low):
        ayar["sessiz"] = True

    if m := _HIZ_KAT.search(low):
        kat = float(m.group(1).replace(",", "."))
        if m.group(2) == "yavaş" and kat > 1:
            kat = 1 / kat
        if 0.25 <= kat <= 4 and kat != 1:
            ayar["hiz"] = round(kat, 2)
    elif re.search(r"ağır\s+çekim|yavaşlat", low):
        ayar["hiz"] = 0.5
    elif re.search(r"hızlandır|hızlı\s+yap", low):
        ayar["hiz"] = 2.0

    if re.search(r"(?:sola|saat\s+yönünün\s+tersine)\s+(?:döndür|çevir)", low):
        ayar["dondur"] = 270
    elif re.search(r"ters\s+çevir|baş\s+aşağı|180", low):
        ayar["dondur"] = 180
    elif re.search(r"döndür", low):
        ayar["dondur"] = 90

    for ad, kalip in FILTRELER.items():
        if re.search(kalip, low):
            ayar["filtre"] = ad
            break

    for ad, kalip in GECISLER.items():
        if re.search(kalip, low):
            ayar["gecis"] = ad
            break
    efekt_metni = re.sub(GECISLER["yakinlasma"], " ", low)
    for ad, kalip in EFEKTLER.items():
        if re.search(r"(?<!\w)(?:" + kalip + ")", efekt_metni):
            ayar["efekt"] = ad
            break

    if re.search(r"(?<!\w)(?:dikey|9\s*:\s*16|tiktok|reels|shorts|hikaye)(?!\w)", low):
        ayar["oran"] = "9:16"
    elif re.search(r"(?<!\w)(?:yatay|16\s*:\s*9|youtube)(?!\w)", low):
        ayar["oran"] = "16:9"
    elif re.search(r"(?<!\w)(?:kare|1\s*:\s*1)(?!\w)", low):
        ayar["oran"] = "1:1"

    if m := _KALITE.search(low):
        ayar["kalite"] = int(m.group(1))
    elif re.search(r"küçült|sıkıştır|boyut\w*\s+(?:azalt|düşür|küçült)|whatsapp", low):
        ayar["kalite"] = 720

    if tirnakli and re.search(r"yaz[ıi]|ekle|başlık", low):
        ayar["yazi"] = tirnakli.group(1).strip()
        if re.search(r"üst(?:e|te|ünde)", low):
            ayar["yazi_konum"] = "ust"
        elif re.search(r"orta(?:ya|da|sına)", low):
            ayar["yazi_konum"] = "orta"
        else:
            ayar["yazi_konum"] = "alt"
    if not ayar and not _ACIK_KOMUT.match(_kucuk(metin.strip())):
        return None  # "videoyu izledim, çok güzel yap" gibi: düzenleme ayarı yok
    return ayar


def ozet(ayar: dict) -> list[str]:
    """Kullanıcıya gösterilecek ayar listesi."""
    s: list[str] = []
    if "son_sn" in ayar:
        s.append(
            f"✂️ {_sn_yazi(ayar.get('bas_sn', 0))}–{_sn_yazi(ayar['son_sn'])}. saniye arası kalacak"
        )
    elif "bas_sn" in ayar:
        s.append(f"✂️ İlk {_sn_yazi(ayar['bas_sn'])} saniye kesilecek")
    if "sondan_sn" in ayar:
        s.append(f"✂️ Son {_sn_yazi(ayar['sondan_sn'])} saniye kesilecek")
    if "son_kalan_sn" in ayar:
        s.append(f"✂️ Yalnızca son {_sn_yazi(ayar['son_kalan_sn'])} saniye kalacak")
    if ayar.get("sessiz"):
        s.append("🔇 Ses kapatılacak")
    if "hiz" in ayar:
        s.append(f"⚡ Hız {ayar['hiz']:g}x".replace(".", ","))
    if "dondur" in ayar:
        yon = {90: "sağa", 180: "ters", 270: "sola"}[ayar["dondur"]]
        s.append(f"🔄 {yon.capitalize()} döndürülecek")
    if "filtre" in ayar:
        s.append(f"🎨 Filtre: {FILTRE_ADLARI[ayar['filtre']]}")
    if "efekt" in ayar:
        s.append(f"✨ Efekt: {EFEKT_ADLARI[ayar['efekt']]}")
    if "gecis" in ayar:
        s.append(f"🔀 Geçiş: {GECIS_ADLARI[ayar['gecis']]}")
    if "yazi" in ayar:
        konum = {"ust": "üstte", "orta": "ortada", "alt": "altta"}[ayar["yazi_konum"]]
        s.append(f"🔤 Yazı ({konum}): {ayar['yazi']}")
    if "oran" in ayar:
        s.append(f"📐 Oran: {ORAN_ADLARI[ayar['oran']]}")
    if "kalite" in ayar:
        s.append(f"📦 Kalite: {ayar['kalite']}p")
    return s
