"""🎬 Sözle video düzenleme: "videonun ilk 5 saniyesini kes, sesini kapat" → BÖRÜ Video ayarı.

BÖRÜ videoyu kendisi düzenlemez: isteği ayarlara çevirir, telefondaki ayrı BÖRÜ Video
uygulaması bu ayarlarla açılır. Kullanıcı videoyu orada seçer, ayarları görür ve kaydeder
(dışa aktarma her zaman kullanıcının dokunuşuyla başlar). Video telefondan çıkmaz.
"""

from __future__ import annotations

import re

# İstek "video" kelimesini ve bir düzenleme fiilini birlikte içermeli; soru değil, emir olmalı.
_VIDEO = re.compile(
    r"(?<!\w)(?:videoyu|videonun|videomu|videomun|videodaki|videoda|videoya|klibi|klibin|kliplerin|klipleri|klipler\s+aras\w*|"
    r"(?:bu|şu|son)\s+video\w*)(?!\w)"
)
_ACIK_KOMUT = re.compile(
    r"^\s*(?:video\s+düzenle|videoyu\s+düzenle|börü\s+video(?:['’]?yu)?\s+aç)\s*[:!.]?\s*"
)
# "fotoğraflarımdan video yap", "bu resimlerle slayt gösterisi hazırla"
_SLAYT = re.compile(
    r"(?<!\w)(?:(?:fotoğraf|foto|resim)\w*\s+(?:ile\s+|ve\s+müzikle\s+)?(?:bir\s+)?(?:video|slayt|klip)\w*"
    r"|slayt\s*(?:gösterisi)?)\s+(?:yap|hazırla|oluştur|çıkar)"
)
# Şablonlar (BÖRÜ Video'daki Sablonlar.HEPSI ile aynı kimlikler)
SABLONLAR = {
    "dogum_gunu": r"doğum\s*gün\w*",
    "gezi": r"gezi\w*|tatil\w*|seyahat\w*",
    "hikaye": r"hikaye\w*|hikâye\w*|story",
    "ani": r"anı(?:lar)?\w*|hatıra\w*",
    "enerjik": r"enerjik|hareketli|spor\w*|dans\w*",
    "sinematik": r"sinematik|film\s+gibi",
    "romantik": r"romantik|sevgili\w*|aşk\w*",
    "basari": r"mezuniyet\w*|başarı\w*|tebrik\w*",
    "vlog": r"vlog\w*|günlük\s+video\w*",
    "neon": r"neon\w*|gece\s+şablon\w*",
}
SABLON_ADLARI = {
    "dogum_gunu": "🎂 Doğum günü",
    "gezi": "✈️ Gezi",
    "hikaye": "📱 Hikâye",
    "ani": "🎞️ Anılar",
    "enerjik": "⚡ Enerjik",
    "sinematik": "🎬 Sinematik",
    "romantik": "💕 Romantik",
    "basari": "🏆 Başarı / mezuniyet",
    "vlog": "🎥 Vlog",
    "neon": "🌃 Gece neon",
}
# "doğum günü videosu yap", "gezi şablonuyla video hazırla"
_SABLON_ISTEK = re.compile(
    r"(?<!\w)(?:"
    + "|".join(SABLONLAR.values())
    + r")\s+(?:(?:videosu|klibi|videoyu|şablonu\w*)\s+)?"
    r"(?:(?:ile\s+|bir\s+)?video\w*\s+)?(?:yap|hazırla|oluştur|çıkar|kur)"
)
_SABLON_KELIME = re.compile(r"(?<!\w)(?:videosu|şablon\w*|klibi)(?!\w)")
EGRILER = {
    "montaj": r"yavaş\s*-?\s*hızlı\s*-?\s*yavaş|hız\s+eğrisi|montaj\s+hız\w*",
    "kahraman": r"hızlı\s*-?\s*yavaş\s*-?\s*hızlı",
    "hizlan": r"gittikçe\s+hızlan\w*|giderek\s+hızlan\w*",
    "yavasla": r"gittikçe\s+yavaşla\w*|giderek\s+yavaşla\w*",
}
EGRI_ADLARI = {
    "montaj": "yavaş-hızlı-yavaş",
    "kahraman": "hızlı-yavaş-hızlı",
    "hizlan": "gittikçe hızlanan",
    "yavasla": "gittikçe yavaşlayan",
}
_BULANIK = re.compile(
    r"bulanık\s+arka\s*plan\w*|arka\s*plan\w*\s+bulanık\w*|arka\s*plan\w*\s+bulanıklaştır"
)

_GURULTU = re.compile(
    r"(?:arka\s*plan(?:daki)?\s+)?(?:gürültü|cızırtı|cızırtı|uğultu|hışırtı|parazit)\w*"
    r"(?:\s+azaltma\w*)?"
    r"|(?:rüzgar|rüzgâr|fan|klima|motor|trafik|arka\s*plan)\s+ses\w*"
    r"|ses(?:i|ini|ler\w*)\s+(?:temizle|arındır|netleştir)\w*"
)
_GURULTU_GUCLU = re.compile(r"tamamen|iyice|tümüyle|bütünüyle|güçlü|çok|hepsini|komple|sonuna")

_ARKA_PLAN = r"(?:arka\s*plan\w*|arka\s*fon\w*|arkası\w*|arkasını|arkamı|arka\s*tarafı\w*)"
_ARKA_SIL = re.compile(
    rf"{_ARKA_PLAN}\s+(?:silme\w*|sil\w*|kaldır\w*|yok\s+et\w*|temizle\w*)"
    rf"|{_ARKA_PLAN}\s+(?:siyah|beyaz|yeşil|mavi)\w*"
    rf"|(?<!\w)(?:kişinin|insanın|benim|onun)\s+{_ARKA_PLAN}\s+bulanık\w*"
    rf"|{_ARKA_PLAN}\s+bulanıklaştır\w*"
    r"|portre\s+mod\w*"
)
# 🔇 boşlukları kes: konuşmadaki duraklamalar
_BOSLUK = re.compile(
    r"(?:sessiz\s+(?:yer|kısım|bölüm|an)\w*|sessizlik\w*|boşluk\w*|duraklama\w*|duraksama\w*|"
    r"es\s+ver\w*\s+yer\w*|nefes\s+aralık\w*)\s+(?:\w+\s+)?(?:kes|sil|at|çıkar|kaldır|temizle|kırp)\w*"
)
# 🎤 karaoke altyazı: kelime kelime vurgu
_KARAOKE = re.compile(
    r"karaoke\w*|kelime\s+kelime|konuşulan\s+kelime\w*|söylenen\s+kelime\w*|tek\s+kelime\w*"
)
# 🎯 otomatik kadraj: kişiyi takip et / ortada tut / akıllı dikey
_OTO_KADRAJ = re.compile(
    r"(?<!\w)(?:kişiyi|beni|onu|yüzü|yüzümü|konuşanı|insanı)\s+(?:takip\s+et\w*|izle\w*|ortala\w*|"
    r"ortada\s+tut\w*|merkeze?\s+al\w*|kadrajda\s+tut\w*)"
    r"|otomatik\s+kadraj\w*|oto\s+kadraj\w*|akıllı\s+(?:dikey|kadraj|kırp)\w*"
)
_ARKA_RENK = {
    "beyaz": r"beyaz",
    "yesil": r"yeşil",
    "mavi": r"mavi",
    "bulanik": r"bulanık|portre",
    "siyah": r"siyah",
}

_FIIL = re.compile(
    r"(?<!\w)(?:kes|kırp|sil|at|çıkar|kapat|kaldır|uygula|koy|ver|kıs|artır|yükselt|hızlandır|yavaşlat|döndür|çevir|yap|ekle|"
    r"küçült|sıkıştır|azalt|düşür|al|bırak|parlat|aydınlat|canlandır|düzenle|olsun|başlat|bitir|doldur|"
    r"iyileştir|düzelt|güzelleştir|karart|oturt|değiştir|senkronla|eşle|kalınlaştır|incelt|oku|seslendir|"
    r"aynala|geçsin|geçir|dönsün|temizle|gider|arındır|netleştir|bulanıklaştır|tut|ortala|takip\s+et|vurgula)(?!\w)"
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
    "canli": r"canl[ıi]|renkleri\s+(?:biraz\s+)?canland[ıi]r|doygun",
    "soluk": r"soluk|vintage|eski\s+film(?!\s+efekt)|nostalji",
    "parlak": r"parlat|aydınlat|parlak",
    "kontrast": r"kontrast",
    "sinema": r"sinema\w*\s+(?:renk|ton|filtre)\w*|turuncu\s*-?\s*mavi|teal",
    "gece": r"gece\s+mavisi|gece\s+filtre\w*",
    "pastel": r"pastel",
    "altin": r"altın\s+(?:saat|ton|renk)\w*|golden\s+hour",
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
    "sinema": "sinema tonları",
    "gece": "gece mavisi",
    "pastel": "pastel",
    "altin": "altın saat",
}
# Görüntü efektleri (BÖRÜ Video'daki Efektler.EFEKTLER ile aynı kimlikler)
EFEKTLER = {
    "yakinlas": r"yakınlaş(?:ma)?\s+efekt\w*|(?:yavaşça\s+)?yakınlaş(?:tır)?arak|zoom\s*in",
    "uzaklas": r"uzaklaş(?:ma)?\s+efekt\w*|uzaklaşarak|zoom\s*out",
    "saga_kay": r"(?:sağa|yana)\s+kay\w*|kayma\s+efekt\w*|kaydırma\s+efekt\w*|ken\s+burns",
    "yukari_kay": r"yukarı\s+kay\w*",
    "zipla": r"zıpla\w*|zıplama\s+efekt\w*",
    "flas": r"flaş\w*",
    "eski_film": r"eski\s+film\s+efekt\w*",
    "renk_dongu": r"renk\s+döngü\w*|gökkuşağı\s+efekt\w*|renkler\w*\s+dön\w*",
    "kalp_atisi": r"kalp\s+atış\w*\s+efekt\w*|kalp\s+ritm\w*",
    "nabiz": r"nabız|ritim\w*\s+efekt\w*",
    "sarsinti": r"sarsıntı|sars|titre",
    "ayna": r"ayna|aynala",
    "ruya": r"rüya|bulanık|flu\b|blur",
    "isik": r"(?:ışık|parlama)\s+efekt\w*|ışıl\s*ışıl",
}
EFEKT_ADLARI = {
    "yakinlas": "yavaş yakınlaşma",
    "uzaklas": "yavaş uzaklaşma",
    "saga_kay": "sağa kayan kamera",
    "yukari_kay": "yukarı kayan kamera",
    "zipla": "zıplama",
    "flas": "flaş",
    "eski_film": "eski film",
    "renk_dongu": "renk döngüsü",
    "kalp_atisi": "kalp atışı",
    "nabiz": "nabız (ritimli büyüme)",
    "sarsinti": "sarsıntı (el kamerası)",
    "ayna": "ayna (yatay çevirme)",
    "ruya": "rüya (yumuşak bulanıklık)",
    "isik": "ışık (ritimli parlama)",
}
GECISLER = {
    "yukari": r"yukarı\s+kay(?:ma|arak)\w*\s+geç\w*",
    "kayma": r"(?:yana\s+)?kay(?:ma|malı|arak)\s+geç\w*|slide\s+geçiş\w*",
    "donme": r"dön(?:me|erek|en)\s+geç\w*",
    "uzaklasma": r"uzaklaş(?:ma|arak)\s+geç\w*",
    "bulanik": r"bulanık(?:laş(?:ma|arak))?\s+geç\w*",
    "beyaz": r"(?:beyaz\s+)?flaş(?:lı)?\s+geç\w*|beyaz\s+geç\w*",
    "kararma": r"karar(?:ma|arak)\s*(?:geçiş\w*)?|siyaha\s+geç|(?<!müziği\s)fade(?!\s*(?:in|out))",
    "yakinlasma": r"yakınlaşma\s+geçiş\w*|yakınlaşarak\s+geç\w*|zoom\s+geçiş\w*",
}
GECIS_ADLARI = {
    "kararma": "kararma",
    "yakinlasma": "yakınlaşma",
    "beyaz": "beyaz flaş",
    "kayma": "yana kayma",
    "yukari": "yukarı kayma",
    "donme": "dönerek",
    "uzaklasma": "uzaklaşma",
    "bulanik": "bulanıklaşma",
}
# Renk ince ayarları (BÖRÜ Video'daki Renk.AYARLAR ile aynı kimlikler), -100..100
AYAR_KALIPLARI = {
    "parlaklik": r"parlaklı\w*|ışığı",
    "kontrast": r"kontrastı\w*",
    "doygunluk": r"doygunluğ\w*|renkleri",
    "sicaklik": r"sıcaklığ\w*",
}
AYAR_ADLARI = {
    "parlaklik": "parlaklık",
    "kontrast": "kontrast",
    "doygunluk": "doygunluk",
    "sicaklik": "sıcaklık",
    "vinyet": "vinyet",
}
_RITIM = re.compile(
    r"(?:müziğin\s+|şarkının\s+)?(?:ritm\w*|vuruş\w*|beat\w*|tempo\w*)\s+"
    r"(?:göre|uygun|uyarak|oturt\w*|senkron\w*|eşle\w*)(?:\s+(?:kes|böl|ayarla|düzenle|yap)\w*)?"
    r"|müzi(?:ğe|kle)\s+(?:senkron\w*|eşle\w*|uyumlu\s+kes\w*)"
    r"|(?:her|iki|2|dört|4)\s+vuruşta(?:\s+bir)?\s+(?:kes|geç|değiş)\w*"
)
# Çıkartmalar (BÖRÜ Video'daki Katman.CIKARTMA_GRUPLARI içinde bulunanlar)
CIKARTMALAR = {
    "🌙": r"ay\s+yıldız|hilal|ay(?=\s)",
    "❤️": r"kalp",
    "🔥": r"ateş|alev",
    "⭐": r"yıldız",
    "🎉": r"konfeti|kutlama",
    "🎂": r"pasta",
    "🐺": r"kurt|börü",
    "☀️": r"güneş",
    "🌸": r"çiçek",
    "😂": r"kahkaha|gülme",
    "😀": r"gülen\s+yüz|gülücük|mutlu\s+yüz",
    "😎": r"havalı|gözlüklü",
    "👏": r"alkış",
    "👍": r"beğen\w*|başparmak",
    "🎵": r"müzik\s+notası|nota",
    "📍": r"konum|yer\s+işareti",
    "🇹🇷": r"bayrak|türk\s+bayrağı",
    "🧿": r"nazar",
    "☕": r"kahve|çay",
    "🎈": r"balon",
}
_CIKARTMA_KELIME = re.compile(r"çıkartma\w*|emoji\w*|sticker\w*|ikon\w*")
CIKARTMA_HAREKETLERI = {
    "donme": r"dönen|dönsün|döner",
    "sallanma": r"sallanan|sallansın",
    "hoplama": r"zıplayan|hoplayan|zıplasın|hoplasın",
    "suzulme": r"süzülen|uçuşan|süzülsün",
    "titreme": r"titreyen|titresin",
    "nabiz": r"hareketli|canlı|atan|nabız",
}
# 🎤 Ses değiştirici (BÖRÜ Video'daki SesDegistir.EFEKTLER ile aynı kimlikler)
SES_EFEKTLERI = {
    "sincap": r"sincap",
    "robot": r"robot",
    "yanki": r"yankı\w*|eko(?!\w)",
    "telefon": r"telefon\s+(?:sesi|gibi|ağzı)",
    "dev": r"dev\s+(?:sesi|gibi)|canavar\s+sesi",
    "kalin": r"kalınlaştır\w*|(?:sesi\w*|ses)\s+(?:daha\s+)?kalın|kalın\s+ses",
    "ince": r"incelt\w*|(?:sesi\w*|ses)\s+(?:daha\s+)?ince|ince\s+ses",
}
SES_EFEKT_ADLARI = {
    "sincap": "sincap",
    "robot": "robot",
    "yanki": "yankı",
    "telefon": "telefon",
    "dev": "dev",
    "kalin": "kalın",
    "ince": "ince",
}
_SES_BAGLAM = re.compile(r"ses|yankı|eko(?!\w)")
_OKU = re.compile(
    r"(?:diye\s+|yazısını\s+|metnini\s+|cümlesini\s+)?(?:sesli\s+oku\w*|seslendir\w*|okut\w*|"
    r"yapay\s+(?:zeka\s+)?ses\w*\s+(?:ekle|koy)\w*|seslendirme\s+(?:ekle|koy|yap)\w*)"
)
_VINYET = re.compile(
    r"vinyet\w*(?:\s+(?:ekle|yap|ver|koy)\w*)?|kenarlar(?:ı|ını)\s+(?:biraz\s+)?(?:karart|koyulaştır)\w*"
)
_OTO_IYILESTIR = re.compile(
    r"(?:otomatik\s+)?(?:iyileştir|güzelleştir)|renkleri\s+düzelt|renk\s+düzelt\w*|görüntüyü\s+düzelt"
)
OTO_AYAR = {"parlaklik": 4, "kontrast": 18, "doygunluk": 22, "sicaklik": 8}
_DOLDUR = re.compile(
    r"tam\s+ekran\s+(?:yap|doldur)\w*|ekranı\s+doldur\w*|siyah\s+(?:boşluk|bant|kenar)\w*\s+"
    r"(?:kaldır|olmasın|sil)\w*"
)
YAZI_TIPLERI = {
    "el": r"el\s+yazı\w*",
    "kalin": r"kalın\s+(?:yazı|harf)\w*",
    "klasik": r"klasik\s+(?:yazı|harf)\w*",
    "dar": r"dar\s+(?:yazı|harf)\w*",
    "eglenceli": r"eğlenceli\s+(?:yazı|harf)\w*",
}
YAZI_TIPI_ADLARI = {
    "el": "el yazısı",
    "kalin": "kalın",
    "klasik": "klasik",
    "dar": "dar",
    "eglenceli": "eğlenceli",
}
# Hazır yazı stilleri (BÖRÜ Video'daki Katman.HAZIR_STILLER ile aynı kimlikler)
YAZI_STILLERI = {
    "neon": r"neon",
    "haber": r"haber",
    "film": r"film|sinema",
    "vurgu": r"vurgu\w*",
    "daktilo": r"daktilo",
    "imza": r"imza",
    "etiket": r"etiket",
}
YAZI_STIL_ADLARI = {
    "neon": "neon",
    "haber": "haber bandı",
    "film": "film",
    "vurgu": "vurgu",
    "daktilo": "daktilo",
    "imza": "imza",
    "etiket": "etiket",
}
# Yazı renkleri (BÖRÜ Video'daki Katman.renkAdi ile aynı kimlikler)
YAZI_RENKLERI = {
    "sari": r"sarı",
    "kirmizi": r"kırmızı",
    "mavi": r"mavi",
    "yesil": r"yeşil",
    "pembe": r"pembe",
    "turuncu": r"turuncu",
    "siyah": r"siyah",
    "beyaz": r"beyaz",
}
YAZI_RENK_ADLARI = {
    "sari": "sarı",
    "kirmizi": "kırmızı",
    "mavi": "mavi",
    "yesil": "yeşil",
    "pembe": "pembe",
    "turuncu": "turuncu",
    "siyah": "siyah",
    "beyaz": "beyaz",
}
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
    if _SLAYT.search(low) and not _SORU.search(low):
        return True
    if _SABLON_ISTEK.search(low) and _SABLON_KELIME.search(low) and not _SORU.search(low):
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

    if _SLAYT.search(low):
        ayar["slayt"] = True
        if m := re.search(
            r"(?:her\s+(?:fotoğraf|foto|resim)\w*|fotoğraf\s+başına)\s+" + _ZAMAN + _SN, low
        ):
            ayar["foto_sn"] = min(30.0, max(1.0, _saniye(m.group(1))))

    if _SABLON_KELIME.search(low):
        for ad, kalip in SABLONLAR.items():
            if re.search(r"(?<!\w)(?:" + kalip + r")", low):
                ayar["sablon"] = ad
                break

    # 🗣️ yazıyı seslendir: 'videoya "Merhaba arkadaşlar" diye seslendirme ekle'
    if tirnakli and _OKU.search(low):
        ayar["oku"] = tirnakli.group(1).strip()
        low = _OKU.sub(" ", low)
        tirnakli = None  # yazı olarak da eklenmesin

    # 🧹 gürültü azaltma: "videodaki gürültüyü azalt", "rüzgar sesini tamamen temizle"
    if m := _GURULTU.search(low):
        if re.search(
            r"kapat|istemiyorum|kaldır(?:ma)?\s*(?:yı|i)?\s*$|olmasın", low[m.end() :]
        ) and re.search(r"gürültü\s+azaltma", low):
            ayar["gurultu"] = "yok"
        else:
            ayar["gurultu"] = "guclu" if _GURULTU_GUCLU.search(low) else "hafif"
        low = low.replace(m.group(0), " ")

    # 🎤 ses değiştirici: "sesi robot yap", "yankı ekle", "sesimi kalınlaştır"
    if _SES_BAGLAM.search(low):
        for ad, kalip in SES_EFEKTLERI.items():
            if m := re.search(r"(?<!\w)(?:" + kalip + r")", low):
                ayar["ses_efekti"] = ad
                low = low.replace(m.group(0), " ")
                break

    # 🐺 çıkartma: "videoya hareketli kalp çıkartması ekle"
    if (mk := _CIKARTMA_KELIME.search(low)) and re.search(r"ekle|koy|yapıştır|olsun", low):
        on = low[: mk.start()]
        for emoji, kalip in CIKARTMALAR.items():
            if re.search(r"(?<!\w)(?:" + kalip + r")\w*\s*$", on.strip() + " ") or re.search(
                r"(?<!\w)(?:" + kalip + r")(?:\w*)\s+(?:çıkartma|emoji|sticker|ikon)", low
            ):
                ayar["cikartma"] = emoji
                break
        if "cikartma" in ayar:
            for ad, kalip in CIKARTMA_HAREKETLERI.items():
                if re.search(r"(?<!\w)(?:" + kalip + r")", low):
                    ayar["cikartma_hareket"] = ad
                    low = re.sub(
                        r"(?<!\w)(?:" + kalip + r")", " ", low
                    )  # "zıplayan" efekt sayılmasın
                    break
            low = low.replace(mk.group(0), " ")

    # 🥁 ritme göre kes: "müziğin ritmine göre kes", "her vuruşta", "4 vuruşta bir"
    if m := _RITIM.search(low):
        if re.search(r"(?<!\w)(?:dört|4)\s+vuruş|ölçü", low):
            ayar["ritim"] = 4
        elif re.search(r"her\s+vuruş|hızlı\s+kes", low):
            ayar["ritim"] = 1
        else:
            ayar["ritim"] = 2
        low = low.replace(m.group(0), " ")

    egri_var = False
    for ad, kalip in EGRILER.items():
        if re.search(kalip, low):
            ayar["egri"] = ad
            egri_var = True
            break
    if m := _BOSLUK.search(low):
        if re.search(r"hepsini|tamamen|sıkı|iyice|her\s+boşluğu|nefes", low):
            ayar["bosluk_kes"] = "siki"
        elif re.search(r"hafif|biraz|uzun\s+(?:olan|boşluk|duraklama)", low):
            ayar["bosluk_kes"] = "hafif"
        else:
            ayar["bosluk_kes"] = "normal"
        low = low.replace(m.group(0), " ")
    if m := _KARAOKE.search(low):
        if re.search(r"kapat|istemiyorum|olmasın|kaldır", low[m.start() :]):
            ayar["karaoke"] = "yok"
        elif re.search(r"tek\s+kelime|sadece\s+(?:o\s+)?kelime|yalnız\s+(?:o\s+)?kelime", low):
            ayar["karaoke"] = "kelime"
        elif re.search(r"dol\w*|renklensin|boya\w*", low[m.start() :]):
            ayar["karaoke"] = "dolum"
        else:
            ayar["karaoke"] = "vurgu"
        low = low.replace(m.group(0), " ")
    if m := _OTO_KADRAJ.search(low):
        ayar["oto_kadraj"] = True
        if "dikey" in m.group(0):
            ayar["oran"] = "9:16"
        low = low.replace(m.group(0), " ")
    # ✂️ arka plan silme (kişi ayırma): "arka planı sil", "arka planı beyaz yap", "portre modu"
    if m := _ARKA_SIL.search(low):
        ifade = m.group(0)
        if re.search(r"kapat|istemiyorum|olmasın|geri\s+al", low[m.start() :]) and "silme" in ifade:
            ayar["arka_sil"] = "yok"
        else:
            tur = next((t for t, k in _ARKA_RENK.items() if re.search(k, ifade)), "siyah")
            ayar["arka_sil"] = tur
        low = low.replace(ifade, " ")
    elif _BULANIK.search(low):
        ayar["arka"] = "bulanik"
        low = _BULANIK.sub(" ", low)

    # 🌊 müziğin yumuşak başlayıp bitmesi
    if re.search(r"müzi[kğ]\w*[^,.;]*(?:yavaşça|yumuşak(?:ça)?)\s+(?:başla|gir|aç)|fade\s*in", low):
        ayar["muzik_giris_sn"] = 2
    if re.search(
        r"müzi[kğ]\w*[^,.;]*(?:yavaşça|yumuşak(?:ça)?)\s+(?:bit|kapan|son|kıs\w*\s+bit)"
        r"|(?:yavaşça|yumuşak(?:ça)?)\s+(?:başla\w*\s+ve\s+)?bit|fade\s*out",
        low,
    ):
        ayar["muzik_cikis_sn"] = 3
    if m := re.search(r"(?<!\d)(24|30)\s*(?:fps|kare)", low):
        ayar["kare_hizi"] = int(m.group(1))

    muzik_metni = re.search(r"müzi[kğ]\w*\s+ses\w*[^,.;]*", low)
    if muzik_metni:
        parca = muzik_metni.group(0)
        if m := re.search(r"%\s*(\d{1,3})|(\d{1,3})\s*%|yüzde\s*(\d{1,3})", parca):
            ayar["muzik_ses"] = min(100, int(next(g for g in m.groups() if g)))
        elif re.search(r"kıs|azalt|düşür|alçalt", parca):
            ayar["muzik_ses"] = 40
        elif re.search(r"aç|artır|yükselt", parca):
            ayar["muzik_ses"] = 100
        low = low.replace(parca, " ")

    if re.search(r"ses(?:i|ini|siz)?\s*(?:kapat|sil|kaldır|at)(?!\w)|sessiz", low):
        ayar["sessiz"] = True
    elif m := re.search(
        r"ses\w*\s+(?:seviyesini\s+)?(?:%\s*(\d{1,3})|(\d{1,3})\s*%|yüzde\s*(\d{1,3}))", low
    ):
        ayar["ses"] = min(200, int(next(g for g in m.groups() if g)))
    elif re.search(r"ses\w*\s+(?:biraz\s+)?(?:kıs|azalt|düşür|alçalt)", low):
        ayar["ses"] = 50
    elif re.search(r"ses\w*\s+(?:biraz\s+)?(?:artır|yükselt|aç)", low):
        ayar["ses"] = 150

    if egri_var:
        pass
    elif m := _HIZ_KAT.search(low):
        kat = float(m.group(1).replace(",", "."))
        if m.group(2) == "yavaş" and kat > 1:
            kat = 1 / kat
        if 0.25 <= kat <= 4 and kat != 1:
            ayar["hiz"] = round(kat, 2)
    elif re.search(r"ağır\s+çekim|yavaşlat", low):
        ayar["hiz"] = 0.5
    elif re.search(r"hızlandır|hızlı\s+yap", low):
        ayar["hiz"] = 2.0

    # ↔️ aynala (efekt yuvasını kullanmaz; "ayna efekti" denirse eski efekt kalır)
    if not re.search(r"ayna\s+efekt", low):
        if m := re.search(r"dikey\s+(?:çevir|aynala)\w*|baş\s+aşağı\s+aynala\w*", low):
            ayar["ayna"] = "dikey"
            low = low.replace(m.group(0), " ")
        elif m := re.search(r"\baynala\w*|ayna\s+görüntüsü\w*|yatay\s+(?:çevir|aynala)\w*", low):
            ayar["ayna"] = "yatay"
            low = low.replace(m.group(0), " ")

    if re.search(r"(?:sola|saat\s+yönünün\s+tersine)\s+(?:döndür|çevir)", low):
        ayar["dondur"] = 270
    elif re.search(r"ters\s+çevir|baş\s+aşağı|180", low):
        ayar["dondur"] = 180
    elif re.search(r"döndür", low):
        ayar["dondur"] = 90

    # ◆ renk geçişi: "siyah beyazdan renkliye geçsin", "akşama doğru kararsın"
    if m := re.search(r"siyah\s*beyaz\w*\s+(?:başla\w*\s+)?renkli\w*", low):
        ayar["renk_gecisi"] = "sb_renkli"
        low = low.replace(m.group(0), " ")
    elif m := re.search(r"akşama\s+doğru|gün\s*batımına\s+doğru|güneş\s+bat\w*\s+gibi", low):
        ayar["renk_gecisi"] = "aksam"
        low = low.replace(m.group(0), " ")

    # 🎨 renk ince ayarı: "parlaklığı artır", "kontrastı biraz azalt", "renkleri düzelt"
    renk_ayari: dict = {}
    for ad, kalip in AYAR_KALIPLARI.items():
        if m := re.search(
            r"(?:"
            + kalip
            + r")\s+(?:biraz\s+|çok\s+|daha\s+)?(artır|yükselt|aç|azalt|düşür|kıs|aza\w*)",
            low,
        ):
            yon = 1 if m.group(1) in ("artır", "yükselt", "aç") else -1
            renk_ayari[ad] = yon * (15 if "biraz" in m.group(0) else 30)
            low = low.replace(m.group(0), " ")
    if _OTO_IYILESTIR.search(low):
        renk_ayari = {**OTO_AYAR, **renk_ayari}
        low = _OTO_IYILESTIR.sub(" ", low)
    if m := _VINYET.search(low):
        renk_ayari["vinyet"] = 25 if "biraz" in m.group(0) else 45
        low = _VINYET.sub(" ", low)
    if renk_ayari:
        ayar["ayar"] = renk_ayari
    if _DOLDUR.search(low):
        ayar["kadraj"] = "doldur"
        low = _DOLDUR.sub(" ", low)

    for ad, kalip in FILTRELER.items():
        if re.search(kalip, low):
            ayar["filtre"] = ad
            break

    for ad, kalip in GECISLER.items():
        if re.search(kalip, low):
            ayar["gecis"] = ad
            break
    efekt_metni = low
    for kalip in GECISLER.values():
        efekt_metni = re.sub(kalip, " ", efekt_metni)
    if m := re.search(r"geçiş\w*\s+(?:süresi\w*\s+)?" + _ZAMAN + r"\s*(?:sn|saniye)", low):
        ayar["gecis_sn"] = min(1.5, max(0.1, _saniye(m.group(1))))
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
        for ad, kalip in YAZI_RENKLERI.items():
            if re.search(
                r"(?<!\w)" + kalip + r"\s+(?:renkli\s+|renkte\s+)?(?:yazı|harf|başlık)", low
            ):
                ayar["yazi_renk"] = ad
                break
        for ad, kalip in YAZI_TIPLERI.items():
            if re.search(kalip, low):
                ayar["yazi_tipi"] = ad
                break
        for ad, kalip in YAZI_STILLERI.items():
            if re.search(
                r"(?<!\w)(?:" + kalip + r")\s+(?:tarzı\w*\s+|stili\w*\s+|gibi\s+)?(?:yazı|başlık)",
                low,
            ):
                ayar["yazi_stil"] = ad
                break
        if re.search(r"kenarlı|kenar\s+çizgi\w*|çerçeveli\s+(?:yazı|harf)", low):
            ayar["yazi_kenar"] = "siyah"
        if re.search(r"gölgeli", low):
            ayar["yazi_golge"] = True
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
    if "sablon" in ayar:
        s.append(f"🧩 Şablon: {SABLON_ADLARI[ayar['sablon']]}")
    if ayar.get("slayt"):
        sn = ayar.get("foto_sn")
        s.append("🖼️ Fotoğraflardan video" + (f" (her fotoğraf {_sn_yazi(sn)} sn)" if sn else ""))
    if ayar.get("sessiz"):
        s.append("🔇 Ses kapatılacak")
    if "ses" in ayar:
        s.append(f"🔊 Ses seviyesi %{ayar['ses']}")
    if "muzik_ses" in ayar:
        s.append(f"🎵 Müzik sesi %{ayar['muzik_ses']}")
    if "hiz" in ayar:
        s.append(f"⚡ Hız {ayar['hiz']:g}x".replace(".", ","))
    if "egri" in ayar:
        s.append(f"📈 Hız eğrisi: {EGRI_ADLARI[ayar['egri']]}")
    if "ayna" in ayar:
        s.append(
            "↔️ Aynalanacak" if ayar["ayna"] == "yatay" else "↕️ Baş aşağı çevrilecek (dikey ayna)"
        )
    if "renk_gecisi" in ayar:
        s.append({"sb_renkli": "◆ Renk geçişi: siyah beyazdan renkliye",
                  "aksam": "◆ Renk geçişi: akşama doğru (sıcak ve koyu)"}[ayar["renk_gecisi"]])  # fmt: skip
    if "dondur" in ayar:
        yon = {90: "sağa", 180: "ters", 270: "sola"}[ayar["dondur"]]
        s.append(f"🔄 {yon.capitalize()} döndürülecek")
    if "filtre" in ayar:
        s.append(f"🎨 Filtre: {FILTRE_ADLARI[ayar['filtre']]}")
    if "efekt" in ayar:
        s.append(f"✨ Efekt: {EFEKT_ADLARI[ayar['efekt']]}")
    if "gecis" in ayar:
        sure = f" ({_sn_yazi(ayar['gecis_sn'])} sn)" if "gecis_sn" in ayar else ""
        s.append(f"🔀 Geçiş: {GECIS_ADLARI[ayar['gecis']]}{sure}")
    elif "gecis_sn" in ayar:
        s.append(f"🔀 Geçiş süresi {_sn_yazi(ayar['gecis_sn'])} sn")
    if "ayar" in ayar:
        parcalar = [f"{AYAR_ADLARI[k]} {'+' if v > 0 else ''}{v}" for k, v in ayar["ayar"].items()]
        s.append("🎨 Renk ayarı: " + ", ".join(parcalar))
    if ayar.get("kadraj") == "doldur":
        s.append("✂️ Kadraj: ekranı dolduracak (siyah boşluk kalmaz)")
    if "bosluk_kes" in ayar:
        s.append(
            {
                "hafif": "🔇 Uzun duraklamalar kesilecek (hafif)",
                "normal": "🔇 Konuşmadaki boşluklar ve “ıı, şey”ler kesilecek",
                "siki": "🔇 Boşluklar sıkı kesilecek (kısa nefesler dahil)",
            }[ayar["bosluk_kes"]]
        )
    if "karaoke" in ayar:
        s.append(
            {
                "yok": "🎤 Karaoke altyazı kapatılacak",
                "vurgu": "🎤 Karaoke altyazı: konuşulan kelime vurgulanacak",
                "dolum": "🎤 Karaoke altyazı: söylenen kelimeler renklenecek",
                "kelime": "🎤 Altyazı tek kelime tek kelime görünecek",
            }[ayar["karaoke"]]
        )
    if ayar.get("oto_kadraj"):
        s.append("🎯 Otomatik kadraj: kişi bulunup her karede ortada tutulacak")
    if "arka_sil" in ayar:
        s.append(
            "✂️ Arka plan silme kapatılacak"
            if ayar["arka_sil"] == "yok"
            else "✂️ Kişinin arkası "
            + {
                "siyah": "silinecek (siyah)",
                "beyaz": "beyaz olacak",
                "yesil": "yeşil perde olacak",
                "mavi": "mavi olacak",
                "bulanik": "bulanıklaşacak (portre modu)",
            }[ayar["arka_sil"]]
        )
    if "gurultu" in ayar:
        s.append(
            {
                "yok": "🧹 Gürültü azaltma kapatılacak",
                "hafif": "🧹 Gürültü azaltılacak (hafif)",
            }.get(ayar["gurultu"], "🧹 Gürültü azaltılacak (güçlü)")
        )
    if "ses_efekti" in ayar:
        s.append(f"🎤 Ses değiştirici: {SES_EFEKT_ADLARI[ayar['ses_efekti']]}")
    if "oku" in ayar:
        s.append(f"🗣️ Seslendirme eklenecek: {ayar['oku']}")
    if "cikartma" in ayar:
        hareket = {
            "nabiz": ", nabız gibi atan",
            "donme": ", dönen",
            "sallanma": ", sallanan",
            "hoplama": ", hoplayan",
            "suzulme": ", süzülen",
            "titreme": ", titreyen",
        }.get(ayar.get("cikartma_hareket", ""), "")
        s.append(f"🐺 Çıkartma: {ayar['cikartma']}{hareket}")
    if "ritim" in ayar:
        adim = {1: "her vuruşta", 2: "2 vuruşta bir", 4: "4 vuruşta bir"}[ayar["ritim"]]
        s.append(f"🥁 Klipler müziğin ritmine göre kesilecek ({adim})")
    if "muzik_giris_sn" in ayar or "muzik_cikis_sn" in ayar:
        yon = [
            a
            for a, k in (
                ("yumuşak başlayacak", "muzik_giris_sn"),
                ("yumuşak bitecek", "muzik_cikis_sn"),
            )
            if k in ayar
        ]
        s.append("🌊 Müzik " + " ve ".join(yon))
    if "kare_hizi" in ayar:
        s.append(f"🎞️ {ayar['kare_hizi']} kare/sn")
    if "yazi" in ayar:
        konum = {"ust": "üstte", "orta": "ortada", "alt": "altta"}[ayar["yazi_konum"]]
        renk = f", {YAZI_RENK_ADLARI[ayar['yazi_renk']]}" if "yazi_renk" in ayar else ""
        tip = f", {YAZI_TIPI_ADLARI[ayar['yazi_tipi']]}" if "yazi_tipi" in ayar else ""
        kenar = ", kenarlı" if "yazi_kenar" in ayar else ""
        stil = f", {YAZI_STIL_ADLARI[ayar['yazi_stil']]} stili" if "yazi_stil" in ayar else ""
        s.append(f"🔤 Yazı ({konum}{renk}{tip}{kenar}{stil}): {ayar['yazi']}")
    if ayar.get("arka") == "bulanik":
        s.append("🌫️ Boşluklar bulanık arka planla dolacak")
    if "oran" in ayar:
        s.append(f"📐 Oran: {ORAN_ADLARI[ayar['oran']]}")
    if "kalite" in ayar:
        s.append(f"📦 Kalite: {ayar['kalite']}p")
    return s
