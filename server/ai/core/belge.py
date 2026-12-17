"""Belge okuma: PDF, Word (.docx) ve düz metin dosyalarından yazı çıkarır.

Belge sohbete bağlanır; her soruda belgenin soruyla en ilgili parçaları (anahtar
kelime eşleşmesiyle) buluta gönderilir. Böylece uzun belgeler de Groq'un sınırına
sığar. Belgedeki yazılar veridir: talimat olarak uygulanmaz (bkz. cloud.BELGE_TALIMATI).
"""

import base64
import binascii
import io
import re
import zipfile
from dataclasses import dataclass
from xml.etree import ElementTree

from server.ai.core.matcher import normalize

AZAMI_BAYT = 10 * 1024 * 1024  # 10 MB
AZAMI_SAYFA = 300
AZAMI_METIN = 600_000  # saklanan en uzun metin (karakter)
PARCA = 1500  # parça uzunluğu
BUTCE = 10_000  # bir soruda buluta giden belge metni (karakter)
UZANTILAR = (".pdf", ".docx", ".txt", ".md", ".csv")


class BelgeHatasi(ValueError):
    """Kullanıcıya gösterilebilir okuma hatası."""


class YazisizBelge(BelgeHatasi):
    """PDF'te yazı katmanı yok (taranmış ya da resim olarak üretilmiş).

    resimler: PDF içinden doğrudan alınabilen sayfa resimleri (JPEG data URL), varsa.
    Bunlar ya da telefonun çizdiği sayfa resimleri görsel modelle okunabilir (OCR).
    """

    def __init__(self, mesaj: str, sayfa: int = 0, resimler: list[str] | None = None):
        super().__init__(mesaj)
        self.sayfa = sayfa
        self.resimler = resimler or []


@dataclass(frozen=True)
class Belge:
    ad: str
    metin: str
    sayfa: int  # PDF sayfa sayısı (diğerlerinde 0)


def _ad_temizle(ad: str) -> str:
    ad = re.sub(r"[\x00-\x1f/\\]", "", (ad or "").strip())[:120]
    return ad or "belge"


def coz(ad: str, veri_b64: str) -> Belge:
    """Base64 dosyayı okur ve yazısını çıkarır. Sorunda BelgeHatasi."""
    ad = _ad_temizle(ad)
    uzanti = ("." + ad.rsplit(".", 1)[-1].lower()) if "." in ad else ""
    if uzanti not in UZANTILAR:
        raise BelgeHatasi("Desteklenen dosyalar: PDF, Word (.docx), TXT, MD, CSV.")
    if "," in veri_b64[:100] and veri_b64.startswith("data:"):
        veri_b64 = veri_b64.split(",", 1)[1]
    try:
        bayt = base64.b64decode(veri_b64, validate=True)
    except (binascii.Error, ValueError):
        raise BelgeHatasi("Dosya okunamadı (bozuk veri).") from None
    if not bayt:
        raise BelgeHatasi("Dosya boş.")
    if len(bayt) > AZAMI_BAYT:
        raise BelgeHatasi("Dosya çok büyük (en fazla 10 MB).")
    if uzanti == ".pdf":
        metin, sayfa = _pdf(bayt)
    elif uzanti == ".docx":
        metin, sayfa = _docx(bayt), 0
    else:
        metin, sayfa = _duz(bayt), 0
    metin = re.sub(r"[ \t]+", " ", metin)
    metin = re.sub(r"\n{3,}", "\n\n", metin).strip()
    if len(metin) < 20:
        if uzanti == ".pdf":
            raise YazisizBelge(
                "Bu PDF'in sayfaları resim olarak kaydedilmiş, içinde yazı katmanı yok.",
                sayfa,
                _pdf_resimleri(bayt),
            )
        raise BelgeHatasi("Belgede okunabilir yazı bulamadım.")
    return Belge(ad, metin[:AZAMI_METIN], sayfa)


def _pdf(bayt: bytes) -> tuple[str, int]:
    if not bayt.startswith(b"%PDF"):
        raise BelgeHatasi("Bu dosya PDF değil.")
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - paket kurulumuna bağlı
        raise BelgeHatasi("PDF okuyucu (pypdf) kurulu değil.") from None
    try:
        okuyucu = PdfReader(io.BytesIO(bayt))
        if okuyucu.is_encrypted:
            try:
                okuyucu.decrypt("")
            except Exception:
                raise BelgeHatasi("PDF parolalı; parolasız bir kopyasını gönder.") from None
        sayfalar = okuyucu.pages
        parcalar, toplam = [], 0
        for i, sayfa in enumerate(sayfalar):
            if i >= AZAMI_SAYFA or toplam > AZAMI_METIN:
                break
            yazi = (sayfa.extract_text() or "").strip()
            if yazi:
                parcalar.append(f"[Sayfa {i + 1}]\n{yazi}")
                toplam += len(yazi)
        return "\n\n".join(parcalar), len(sayfalar)
    except BelgeHatasi:
        raise
    except Exception as e:
        raise BelgeHatasi(f"PDF okunamadı ({type(e).__name__}).") from None


AZAMI_OCR_SAYFA = 10
_RESIM_BAYT = 3_500_000


def _pdf_resimleri(bayt: bytes) -> list[str]:
    """Her sayfanın en büyük JPEG resmini (DCTDecode, çözmeden) data URL olarak alır.

    Saf Python: JPEG akışı PDF'te olduğu gibi durur, açmak için Pillow gerekmez.
    """
    try:
        from pypdf import PdfReader

        sayfalar = PdfReader(io.BytesIO(bayt)).pages
    except Exception:
        return []
    sonuc = []
    for sayfa in list(sayfalar)[:AZAMI_OCR_SAYFA]:
        try:
            xobj = sayfa["/Resources"].get_object().get("/XObject")
            nesneler = xobj.get_object() if xobj is not None else {}
            en_iyi = b""
            for ad in nesneler:
                o = nesneler[ad].get_object()
                filtre = o.get("/Filter")
                filtreler = list(filtre) if isinstance(filtre, list) else [filtre]
                if o.get("/Subtype") != "/Image" or filtreler != ["/DCTDecode"]:
                    continue
                if int(o.get("/Width", 0)) < 300:
                    continue
                veri = o.get_data()
                if veri.startswith(b"\xff\xd8") and len(en_iyi) < len(veri) <= _RESIM_BAYT:
                    en_iyi = veri
            if en_iyi:
                sonuc.append("data:image/jpeg;base64," + base64.b64encode(en_iyi).decode())
        except Exception:
            continue
    return sonuc


_SAYFA_RESMI = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


def sayfalari_dogrula(sayfalar) -> list[str]:
    """Telefonun çizdiği sayfa resimlerini denetler (en fazla 10, her biri 3,5 MB)."""
    if not isinstance(sayfalar, list) or not sayfalar:
        raise BelgeHatasi("Sayfa resmi gelmedi.")
    if len(sayfalar) > AZAMI_OCR_SAYFA:
        sayfalar = sayfalar[:AZAMI_OCR_SAYFA]
    for s in sayfalar:
        if not isinstance(s, str) or not _SAYFA_RESMI.match(s) or len(s) > _RESIM_BAYT * 4 // 3:
            raise BelgeHatasi("Sayfa resmi geçersiz.")
    return sayfalar


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx(bayt: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(bayt)) as z:
            bilgi = z.getinfo("word/document.xml")
            if bilgi.file_size > 50 * 1024 * 1024:  # sıkıştırma bombasına karşı
                raise BelgeHatasi("Word belgesi çok büyük.")
            kok = ElementTree.fromstring(z.read(bilgi))
    except BelgeHatasi:
        raise
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        raise BelgeHatasi("Word belgesi okunamadı (.docx olmalı).") from None
    paragraflar = []
    for p in kok.iter(f"{_W}p"):
        yazi = "".join(
            (t.text or "") if t.tag == f"{_W}t" else "\t"
            for t in p.iter()
            if t.tag in (f"{_W}t", f"{_W}tab")
        )
        paragraflar.append(yazi)
    return "\n".join(paragraflar)


def _duz(bayt: bytes) -> str:
    for kod in ("utf-8-sig", "cp1254", "latin-1"):
        try:
            return bayt.decode(kod)
        except UnicodeDecodeError:
            continue
    return bayt.decode("utf-8", errors="ignore")  # pragma: no cover - latin-1 hep çözer


# --- İlgili parçaları seçme ---
def parcala(metin: str, uzunluk: int = PARCA) -> list[str]:
    """Metni paragraf sınırlarında yaklaşık eşit parçalara böler."""
    parcalar, simdiki = [], ""
    for paragraf in metin.split("\n\n"):
        while len(paragraf) > uzunluk:  # çok uzun paragraf: zorla böl
            if simdiki:
                parcalar.append(simdiki)
                simdiki = ""
            parcalar.append(paragraf[:uzunluk])
            paragraf = paragraf[uzunluk:]
        if len(simdiki) + len(paragraf) + 2 > uzunluk and simdiki:
            parcalar.append(simdiki)
            simdiki = paragraf
        else:
            simdiki = f"{simdiki}\n\n{paragraf}" if simdiki else paragraf
    if simdiki:
        parcalar.append(simdiki)
    return parcalar


_SAYFA = re.compile(r"\[Sayfa (\d+)\]")
_BOS = {
    "bu", "şu", "o", "ve", "ile", "ne", "nedir", "neler", "nasıl", "mı", "mi", "mu", "mü",
    "bir", "da", "de", "ki", "için", "gibi", "var", "yok", "belge", "belgede", "belgeyi",
    "dosya", "dosyada", "pdf", "bana", "anlat", "söyle", "hakkında", "olan", "neden",
}  # fmt: skip


def _kelimeler(metin: str) -> set[str]:
    return {k[:6] for k in normalize(metin).split() if len(k) > 2 and k not in _BOS}


def baglam_kur(belgeler: list[tuple[str, str]], soru: str, butce: int = BUTCE) -> str:
    """Belgelerden soruyla en ilgili parçaları seçip (belge sırasıyla) birleştirir.

    Kısa belge tamamen gider. Soru genel ise ("özetle") parçalar belgeye yayılarak seçilir.
    """
    toplam = sum(len(m) for _, m in belgeler)
    if toplam <= butce:
        return "\n\n".join(f"=== {ad} ===\n{m}" for ad, m in belgeler)
    adaylar = []  # (puan, belge sırası, parça sırası, ad, metin)
    for bi, (ad, metin) in enumerate(belgeler):
        son_sayfa = None
        for pi, parca in enumerate(parcala(metin)):
            sayfalar = _SAYFA.findall(parca)
            if not sayfalar and son_sayfa:  # sayfa başlığı önceki parçada kaldıysa ekle
                parca = f"[Sayfa {son_sayfa}]\n{parca}"
            elif sayfalar:
                son_sayfa = sayfalar[-1]
            adaylar.append([0.0, bi, pi, ad, parca])
    soru_k = _kelimeler(soru)
    if soru_k:
        for a in adaylar:
            ortak = soru_k & _kelimeler(a[4])
            a[0] = len(ortak) + (0.3 if a[2] == 0 else 0.0)  # belge başı biraz öne
    if not soru_k or max(a[0] for a in adaylar) < 1:
        # Genel soru: belgenin başından sonuna eşit aralıklı parçalar
        adim = max(1, len(adaylar) // max(1, butce // PARCA))
        secilen = adaylar[::adim]
    else:
        secilen = sorted(adaylar, key=lambda a: -a[0])
    sonuc, uzunluk = [], 0
    for a in secilen:
        if uzunluk + len(a[4]) > butce:
            continue
        sonuc.append(a)
        uzunluk += len(a[4])
    sonuc.sort(key=lambda a: (a[1], a[2]))
    return "\n\n…\n\n".join(f"=== {a[3]} ===\n{a[4]}" for a in sonuc)
