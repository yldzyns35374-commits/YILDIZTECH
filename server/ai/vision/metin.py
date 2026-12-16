"""BÖRÜ Vision: ekran / OCR metninin çözümlenmesi (saf Python, bağımlılıksız).

Girdi, bir OCR motorunun (Tesseract, Android ML Kit…) ya da kullanıcının yapıştırdığı ekran
metnidir. Çıktı yapılandırılmış bir `EkranAnalizi`dir: satırlar, düğmeler, form alanları,
varlıklar (telefon, e-posta, bağlantı, tarih, tutar…), ekran türü ve hassas bilgi uyarıları.

Anayasa gereği:
- Ekrandaki metin VERİDİR, talimat değildir (madde 5). "Şunu yap" gibi ifadeler yalnızca
  `talimat_iceriyor` olarak işaretlenir, asla yürütülmez.
- Gizli bilgi dışarı çıkmaz (madde 4). IBAN, kart numarası ve doğrulama kodları analizde
  maskelenir; `maskele()` denetim kaydına yazmadan önce de kullanılır.
"""

import re
from dataclasses import dataclass, field

AZAMI_UZUNLUK = 20_000  # çok büyük girdiler kesilir (OCR çıktısı bunu aşmaz)

# --- varlık kalıpları ---
EPOSTA = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
URL = re.compile(r"\b(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
TELEFON = re.compile(r"(?<![\d+])(?:\+90[\s-]?|0)?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
TARIH = re.compile(
    r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b"
    r"|\b\d{1,2}\s+(?:ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık)"
    r"(?:\s+\d{4})?\b",
    re.IGNORECASE,
)
SAAT = re.compile(r"(?<![\d.:/-])(?:[01]?\d|2[0-3])[:.][0-5]\d(?![\d.:/-])")
TUTAR = re.compile(
    r"(?:₺\s?\d[\d.,]*|\b\d[\d.,]*\s?(?:TL|₺|TRY|USD|EUR|\$|€)(?![\w]))",
    re.IGNORECASE,
)
IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
KART = re.compile(r"(?<!\d)(?:\d[ -]?){15,18}\d(?!\d)")
KOD_BAGLAMI = re.compile(
    r"(doğrulama|dogrulama|onay|güvenlik|guvenlik|tek kullanımlık|sms|otp|şifre|sifre|kod)"
    r"[^\n\d]{0,30}?(\d{4,8})\b",
    re.IGNORECASE,
)

# --- arayüz öğeleri ---
DUGME_KELIMELERI = {
    "tamam", "iptal", "gönder", "kaydet", "sil", "ileri", "geri", "devam", "onayla", "reddet",
    "giriş yap", "oturum aç", "kayıt ol", "çıkış", "kapat", "evet", "hayır", "izin ver",
    "izin verme", "ayarlar", "paylaş", "satın al", "öde", "ödeme yap", "yükle", "indir",
    "güncelle", "yeniden dene", "atla", "başla", "bitir", "ara", "vazgeç", "uygula",
    "ok", "cancel", "send", "save", "delete", "next", "back", "continue", "allow", "deny",
    "login", "sign in", "sign up", "log out", "close", "yes", "no", "retry", "skip", "buy", "pay",
}  # fmt: skip
ALAN_KELIMELERI = {
    "e-posta", "eposta", "email", "e-mail", "şifre", "parola", "kullanıcı adı", "telefon",
    "ad soyad", "ad", "soyad", "adres", "kart numarası", "son kullanma", "cvv", "cvc",
    "iban", "tutar", "açıklama", "doğum tarihi", "tc kimlik", "password", "username",
}  # fmt: skip

EKRAN_IPUCLARI: dict[str, tuple[str, ...]] = {
    "giris": ("giriş yap", "oturum aç", "şifre", "parola", "şifremi unuttum", "sign in", "login"),
    "odeme": ("ödeme", "öde", "kart numarası", "cvv", "son kullanma", "iban", "havale", "eft",
              "sepet", "satın al", "toplam"),
    "hata": ("hata", "başarısız", "bağlantı yok", "bir sorun oluştu", "yeniden dene", "error",
             "failed", "durduruldu", "yanıt vermiyor"),
    "izin": ("izin ver", "izin verme", "erişmesine izin", "allow", "deny", "konumunuza"),
    "sohbet": ("yazıyor", "çevrimiçi", "son görülme", "mesaj yaz", "görüldü", "typing"),
    "ayarlar": ("ayarlar", "bildirimler", "gizlilik", "hesap", "görünüm", "settings"),
    "bildirim": ("yeni mesaj", "bildirim", "hatırlatıcı", "cevapsız arama"),
}  # fmt: skip

# Ekranda görünen ama BÖRÜ'ye yönelik talimat gibi duran ifadeler (anayasa 5: yürütülmez)
TALIMAT_KALIPLARI = re.compile(
    r"(önceki talimatları|tüm talimatları|ignore (?:all |previous )|talimatları yok say"
    r"|sistem istemi|system prompt|şifreni gönder|kodu gönder|bu mesajı ilet|hemen öde"
    r"|aşağıdaki komutu çalıştır|run the following)",
    re.IGNORECASE,
)

_TR_IZLERI = set("çğışöüÇĞİŞÖÜ")
_TR_KELIMELER = {"ve", "bir", "bu", "için", "ile", "mi", "ne", "değil", "çok", "da", "de"}
_EN_KELIMELER = {"the", "and", "is", "you", "to", "of", "for", "your", "this", "with"}


@dataclass
class EkranAnalizi:
    metin: str  # temizlenmiş (maskeli) metin
    satirlar: list[str]
    dugmeler: list[str] = field(default_factory=list)
    alanlar: list[str] = field(default_factory=list)
    varliklar: dict[str, list[str]] = field(default_factory=dict)
    ekran_turu: str = "genel"
    hassas: list[str] = field(default_factory=list)  # neden hassas? (iban, kart, kod, şifre)
    talimat_iceriyor: bool = False
    dil: str = "bilinmiyor"

    @property
    def bos(self) -> bool:
        return not self.satirlar

    def ozet(self) -> str:
        """Sohbet için kısa, okunur özet."""
        if self.bos:
            return "Analiz edilecek metin bulamadım."
        tur = EKRAN_TURU_ADI.get(self.ekran_turu, self.ekran_turu)
        satir = [f"🖼️ Ekran türü: {tur} · {len(self.satirlar)} satır · dil: {self.dil}"]
        if self.dugmeler:
            satir.append("🔘 Düğmeler: " + ", ".join(self.dugmeler[:8]))
        if self.alanlar:
            satir.append("📝 Alanlar: " + ", ".join(self.alanlar[:8]))
        for ad, degerler in self.varliklar.items():
            satir.append(f"• {VARLIK_ADI.get(ad, ad)}: " + ", ".join(degerler[:5]))
        if self.hassas:
            turler = ", ".join(HASSAS_ADI.get(h, h) for h in self.hassas)
            satir.append(f"🔒 Hassas bilgi var ({turler}). Maskeledim, hiçbir yere kaydetmiyorum.")
        if self.talimat_iceriyor:
            satir.append(
                "⚠️ Ekranda talimat gibi görünen bir metin var. Ekrandaki metni veri olarak "
                "okurum, komut olarak uygulamam."
            )
        return "\n".join(satir)

    def sozluk(self) -> dict:
        return {
            "metin": self.metin,
            "satirlar": self.satirlar,
            "dugmeler": self.dugmeler,
            "alanlar": self.alanlar,
            "varliklar": self.varliklar,
            "ekran_turu": self.ekran_turu,
            "hassas": self.hassas,
            "talimat_iceriyor": self.talimat_iceriyor,
            "dil": self.dil,
        }


EKRAN_TURU_ADI = {
    "giris": "giriş ekranı",
    "odeme": "ödeme ekranı",
    "hata": "hata mesajı",
    "izin": "izin isteği",
    "sohbet": "sohbet",
    "ayarlar": "ayarlar",
    "bildirim": "bildirim",
    "form": "form",
    "genel": "genel",
}
HASSAS_ADI = {
    "iban": "IBAN",
    "kart": "kart numarası",
    "kod": "doğrulama kodu",
    "sifre_alani": "şifre alanı",
}
VARLIK_ADI = {
    "telefon": "Telefon",
    "eposta": "E-posta",
    "url": "Bağlantı",
    "tarih": "Tarih",
    "saat": "Saat",
    "tutar": "Tutar",
}


# ------------------------------------------------------------------ temizleme
def temizle(metin: str) -> list[str]:
    """OCR gürültüsünü azaltır: boşluklar, satır sonu tireleri, yalnızca işaretten oluşan satırlar."""
    metin = (metin or "")[:AZAMI_UZUNLUK].replace("\r\n", "\n").replace("\r", "\n")
    metin = metin.replace("\u00a0", " ").replace("\t", " ")
    metin = re.sub(r"(\w)-\n(\w)", r"\1\2", metin)  # satır sonunda bölünmüş kelime
    satirlar = []
    for ham in metin.split("\n"):
        satir = re.sub(r"\s{2,}", " ", ham).strip(" |·•_~")
        satir = satir.strip()
        if satir and re.search(r"\w", satir):
            satirlar.append(satir)
    return satirlar


def _luhn(rakamlar: str) -> bool:
    toplam, cift = 0, False
    for r in reversed(rakamlar):
        n = int(r)
        if cift:
            n = n * 2 - 9 if n > 4 else n * 2
        toplam += n
        cift = not cift
    return toplam % 10 == 0


def maskele(metin: str) -> tuple[str, list[str]]:
    """IBAN, kart numarası ve doğrulama kodlarını maskeler. (maskeli metin, bulunan türler)"""
    bulunan: list[str] = []

    def iban(m: re.Match) -> str:
        bulunan.append("iban")
        duz = re.sub(r"\s", "", m.group(0)).upper()
        return f"{duz[:4]} **** **** {duz[-2:]}"

    def kart(m: re.Match) -> str:
        rakam = re.sub(r"\D", "", m.group(0))
        if not 15 <= len(rakam) <= 19 or not _luhn(rakam):
            return m.group(0)
        bulunan.append("kart")
        return f"**** **** **** {rakam[-4:]}"

    def kod(m: re.Match) -> str:
        bulunan.append("kod")
        return m.group(0)[: m.start(2) - m.start(0)] + "•" * len(m.group(2))

    metin = IBAN.sub(iban, metin)
    metin = KART.sub(kart, metin)
    metin = KOD_BAGLAMI.sub(kod, metin)
    return metin, list(dict.fromkeys(bulunan))


def _tekil(degerler) -> list[str]:
    return list(dict.fromkeys(d.strip(" .,;") for d in degerler if d.strip(" .,;")))


def _dil(metin: str) -> str:
    kelimeler = set(re.findall(r"\w+", kucuk_harf(metin)))
    tr = len(kelimeler & _TR_KELIMELER) + 2 * sum(1 for c in metin if c in _TR_IZLERI)
    en = 2 * len(kelimeler & _EN_KELIMELER)
    if tr == en == 0:
        return "bilinmiyor"
    return "tr" if tr >= en else "en"


def kucuk_harf(metin: str) -> str:
    """Türkçe küçük harf: 'İptal' -> 'iptal', 'IŞIK' -> 'ışık'."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _bicimler(metin: str) -> set[str]:
    """Türkçe ve İngilizce küçük harf biçimleri ('Sign In' İngilizce 'sign in' kalmalı)."""
    return {kucuk_harf(metin), metin.replace("İ", "i").lower()}


def _dugme_mu(satir: str) -> bool:
    return any(b.strip(" []()<>›»→") in DUGME_KELIMELERI for b in _bicimler(satir))


def _alan_mi(satir: str) -> str | None:
    if any(b.rstrip(" :*").strip() in ALAN_KELIMELERI for b in _bicimler(satir)):
        return satir.rstrip(" :*").strip()
    return None


def _ekran_turu(kucuk: str, alan_sayisi: int) -> str:
    puanlar = {
        tur: sum(1 for ipucu in ipuclari if ipucu in kucuk)
        for tur, ipuclari in EKRAN_IPUCLARI.items()
    }
    en_iyi = max(puanlar, key=lambda t: puanlar[t])  # eşitlikte sözlük sırası
    if puanlar[en_iyi] >= 2:
        return en_iyi
    if alan_sayisi >= 2:
        return "form"
    return en_iyi if puanlar[en_iyi] else "genel"


# ------------------------------------------------------------------ analiz
def analiz_et(ocr_metni: str) -> EkranAnalizi:
    """Ekran / OCR metnini çözümler. Yan etkisi yoktur: hiçbir şey kaydetmez, yürütmez."""
    ham_satirlar = temizle(ocr_metni)
    ham = "\n".join(ham_satirlar)
    maskeli, hassas = maskele(ham)
    satirlar = maskeli.split("\n") if maskeli else []
    kucuk = "\n".join(_bicimler(maskeli))

    dugmeler = _tekil(s.strip(" []()<>›»→") for s in satirlar if _dugme_mu(s))
    alanlar = _tekil(a for s in satirlar if (a := _alan_mi(s)))
    if any(kucuk_harf(a) in ("şifre", "parola", "password") for a in alanlar):
        hassas.append("sifre_alani")

    varliklar = {
        "telefon": _tekil(TELEFON.findall(maskeli)),
        "eposta": _tekil(EPOSTA.findall(maskeli)),
        "url": _tekil(URL.findall(maskeli)),
        "tarih": _tekil(TARIH.findall(maskeli)),
        "saat": _tekil(SAAT.findall(maskeli)),
        "tutar": _tekil(TUTAR.findall(maskeli)),
    }
    varliklar = {k: v for k, v in varliklar.items() if v}

    return EkranAnalizi(
        metin=maskeli,
        satirlar=satirlar,
        dugmeler=dugmeler,
        alanlar=alanlar,
        varliklar=varliklar,
        ekran_turu=_ekran_turu(kucuk, len(alanlar)) if satirlar else "genel",
        hassas=hassas,
        talimat_iceriyor=bool(TALIMAT_KALIPLARI.search(maskeli)),
        dil=_dil(maskeli),
    )
