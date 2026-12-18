"""Belge okuma: PDF, Word (.docx), Excel (.xlsx), CSV ve düz metin dosyalarından yazı çıkarır.

Belge sohbete bağlanır; her soruda belgenin soruyla en ilgili parçaları (anahtar
kelime eşleşmesiyle) buluta gönderilir. Böylece uzun belgeler de Groq'un sınırına
sığar. Belgedeki yazılar veridir: talimat olarak uygulanmaz (bkz. cloud.BELGE_TALIMATI).
"""

import base64
import binascii
import csv
import datetime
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
UZANTILAR = (".pdf", ".docx", ".xlsx", ".txt", ".md", ".csv", ".tsv")
AZAMI_SATIR = 20_000  # tablo dosyalarında okunan en çok satır (tüm sayfalar)
AZAMI_SUTUN = 60
TABLO_BLOGU = 25  # bu kadar satırda bir başlık satırı tekrarlanır (parçalar anlaşılır kalsın)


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
        if uzanti == ".xls":
            raise BelgeHatasi(
                "Eski Excel (.xls) okunamıyor; dosyayı .xlsx ya da CSV olarak kaydet."
            )
        raise BelgeHatasi("Desteklenen dosyalar: PDF, Word (.docx), Excel (.xlsx), CSV, TXT, MD.")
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
    elif uzanti == ".xlsx":
        metin, sayfa = _xlsx(bayt), 0
    elif uzanti in (".csv", ".tsv"):
        metin, sayfa = _csv(_duz(bayt), "\t" if uzanti == ".tsv" else None), 0
    else:
        metin, sayfa = _duz(bayt), 0
    if uzanti not in (".csv", ".tsv", ".xlsx"):  # tablolarda sütun yapısı korunur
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


# --- Tablolar (Excel, CSV) ---
_X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_SUTUN = re.compile(r"([A-Z]+)")


def _zip_oku(z: zipfile.ZipFile, ad: str) -> bytes:
    bilgi = z.getinfo(ad)
    if bilgi.file_size > 80 * 1024 * 1024:  # sıkıştırma bombasına karşı
        raise BelgeHatasi("Excel dosyası çok büyük.")
    return z.read(bilgi)


def _sutun_no(ref: str) -> int:
    m = _SUTUN.match(ref or "")
    if not m:
        return -1
    n = 0
    for h in m.group(1):
        n = n * 26 + ord(h) - 64
    return n - 1


def _hucre_yazi(deger: str) -> str:
    """Excel sayısını okunur yaz (15.0 → 15, 0.1+0.2 gürültüsünü at)."""
    try:
        x = float(deger)
    except ValueError:
        return deger
    if x.is_integer() and abs(x) < 1e15:
        return str(int(x))
    return f"{x:.10g}"


def _tarih_bicimleri(z: zipfile.ZipFile, adlar: set[str]) -> list[bool]:
    """styles.xml: her hücre biçimi (s="n") tarih mi?"""
    if "xl/styles.xml" not in adlar:
        return []
    kok = ElementTree.fromstring(_zip_oku(z, "xl/styles.xml"))
    ozel = {}
    for f in kok.iter(f"{_X}numFmt"):
        kod = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", f.get("formatCode", "")).lower()
        ozel[f.get("numFmtId")] = bool(re.search(r"[dy]|m{3,}|(^|[^0#])m[/.\- ]", kod))
    sonuc = []
    xf_kok = kok.find(f"{_X}cellXfs")
    for xf in xf_kok if xf_kok is not None else []:
        no = xf.get("numFmtId", "0")
        sayi = int(no) if no.isdigit() else 0
        sonuc.append(14 <= sayi <= 22 or 45 <= sayi <= 47 or ozel.get(no, False))
    return sonuc


def _tarih_yaz(deger: str) -> str:
    try:
        x = float(deger)
        an = datetime.datetime(1899, 12, 30) + datetime.timedelta(days=x)
    except (ValueError, OverflowError):
        return deger
    if 0 < x < 1:
        return an.strftime("%H:%M")
    return an.strftime("%d.%m.%Y %H:%M" if x % 1 else "%d.%m.%Y")


def _xlsx(bayt: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(bayt)) as z:
            adlar = set(z.namelist())
            ortak = []
            if "xl/sharedStrings.xml" in adlar:
                for si in ElementTree.fromstring(_zip_oku(z, "xl/sharedStrings.xml")).iter(
                    f"{_X}si"
                ):
                    ortak.append("".join(t.text or "" for t in si.iter(f"{_X}t")))
            tarihler = _tarih_bicimleri(z, adlar)
            kitap = ElementTree.fromstring(_zip_oku(z, "xl/workbook.xml"))
            iliskiler = {}
            if "xl/_rels/workbook.xml.rels" in adlar:
                for r in ElementTree.fromstring(_zip_oku(z, "xl/_rels/workbook.xml.rels")):
                    hedef = r.get("Target", "").lstrip("/")
                    iliskiler[r.get("Id")] = hedef if hedef.startswith("xl/") else "xl/" + hedef
            bolumler, kalan = [], AZAMI_SATIR
            for i, sh in enumerate(kitap.iter(f"{_X}sheet")):
                if i >= 10 or kalan <= 0:
                    break
                yol = iliskiler.get(sh.get(f"{_R}id"), f"xl/worksheets/sheet{i + 1}.xml")
                if yol not in adlar:
                    continue
                satirlar = []
                for row in ElementTree.fromstring(_zip_oku(z, yol)).iter(f"{_X}row"):
                    hucreler: dict[int, str] = {}
                    for c in row.iter(f"{_X}c"):
                        no = _sutun_no(c.get("r", ""))
                        if no < 0:
                            no = len(hucreler)
                        if no >= AZAMI_SUTUN:
                            continue
                        tur, v = c.get("t"), c.find(f"{_X}v")
                        if tur == "inlineStr":
                            yazi = "".join(t.text or "" for t in c.iter(f"{_X}t"))
                        elif v is None or v.text is None:
                            continue
                        elif tur == "s":
                            k = int(v.text)
                            yazi = ortak[k] if 0 <= k < len(ortak) else ""
                        elif tur == "b":
                            yazi = "DOĞRU" if v.text == "1" else "YANLIŞ"
                        elif tur in ("str", "e"):
                            yazi = v.text
                        else:
                            stil = int(c.get("s", "0") or 0)
                            tarih = 0 <= stil < len(tarihler) and tarihler[stil]
                            yazi = _tarih_yaz(v.text) if tarih else _hucre_yazi(v.text)
                        hucreler[no] = yazi.strip()
                    if any(hucreler.values()):
                        genislik = max(hucreler) + 1
                        satirlar.append([hucreler.get(j, "") for j in range(genislik)])
                    if len(satirlar) >= kalan:
                        break
                kalan -= len(satirlar)
                if satirlar:
                    bolumler.append(
                        f"[Çalışma sayfası: {sh.get('name') or i + 1}]\n" + tablo_metni(satirlar)
                    )
    except BelgeHatasi:
        raise
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, ValueError):
        raise BelgeHatasi("Excel dosyası okunamadı (.xlsx olmalı).") from None
    return "\n\n".join(bolumler)


def _csv(yazi: str, ayrac: str | None = None) -> str:
    ornek = yazi[:20_000]
    if ayrac is None:
        ilk = ornek.split("\n", 1)[0]
        ayrac = max((";", ",", "\t", "|"), key=ilk.count)
        if not ilk.count(ayrac):
            return yazi  # tek sütunlu: düz yazı gibi
    satirlar = []
    for satir in csv.reader(io.StringIO(yazi), delimiter=ayrac):
        if any(h.strip() for h in satir):
            satirlar.append([h.strip() for h in satir[:AZAMI_SUTUN]])
        if len(satirlar) >= AZAMI_SATIR:
            break
    return tablo_metni(satirlar)


def sayi_coz(h: str) -> float | None:
    """'1.234,5' · '%45' · '3,5 kg' · '₺1,200.50' → sayı; sayı değilse None."""
    s = re.sub(r"[^0-9,.\-−]", "", h or "").replace("−", "-")
    if not re.search(r"\d", s) or len(s) > 30:
        return None
    if not re.fullmatch(
        r"\s*[-+−]?[\s%₺$€£]*[\d.,]+\s*[%a-zA-ZçğıöşüÇĞİÖŞÜ.₺$€£]{0,6}\s*", h or ""
    ):
        return None
    v, n = s.rfind(","), s.rfind(".")
    if v >= 0 and n >= 0:
        s = s.replace(".", "").replace(",", ".") if v > n else s.replace(",", "")
    elif v >= 0:
        s = s.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", s) else s.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def _tr_sayi(x: float) -> str:
    if abs(x) >= 1e15:
        return f"{x:.4g}"
    yazi = f"{x:,.2f}".rstrip("0").rstrip(".")
    return yazi.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def tablo_ozeti(satirlar: list[list[str]]) -> str:
    """İlk satır başlık sayılır; sayısal sütunların toplam/ortalama/en az/en çok değerleri.

    Model büyük tablolarda yalnızca bazı parçaları görür; bu özet sayesinde toplu sorular
    (toplam, ortalama, en yüksek) doğru cevaplanır.
    """
    if len(satirlar) < 2:
        return ""
    basliklar = [h or f"Sütun {i + 1}" for i, h in enumerate(satirlar[0])]
    veri = satirlar[1:]
    satirlar_ozet = [
        f"TABLO ÖZETİ (dosyadan hesaplandı, kesin): {len(veri)} veri satırı, "
        f"{len(basliklar)} sütun. Sütunlar: {', '.join(basliklar)}."
    ]
    for i, ad in enumerate(basliklar):
        hucreler = [r[i] for r in veri if i < len(r) and r[i]]
        sayilar = [x for x in (sayi_coz(h) for h in hucreler) if x is not None]
        if len(sayilar) >= 2 and len(sayilar) >= 0.8 * len(hucreler):
            en_az, en_cok = min(sayilar), max(sayilar)
            sira_az = next(r for r in veri if i < len(r) and sayi_coz(r[i]) == en_az)
            sira_cok = next(r for r in veri if i < len(r) and sayi_coz(r[i]) == en_cok)
            satirlar_ozet.append(
                f"- {ad}: toplam {_tr_sayi(sum(sayilar))}, ortalama "
                f"{_tr_sayi(sum(sayilar) / len(sayilar))}, en az {_tr_sayi(en_az)} "
                f"({sira_az[0]}), en çok {_tr_sayi(en_cok)} ({sira_cok[0]}), "
                f"{len(sayilar)} değer"
            )
        elif hucreler:
            farkli = len(set(hucreler))
            if farkli <= 12 and len(hucreler) > farkli:
                sayim: dict[str, int] = {}
                for h in hucreler:
                    sayim[h] = sayim.get(h, 0) + 1
                en_cok_gecen = sorted(sayim.items(), key=lambda x: -x[1])[:8]
                satirlar_ozet.append(
                    f"- {ad}: {farkli} farklı değer ("
                    + ", ".join(f"{k}: {v}" for k, v in en_cok_gecen)
                    + ")"
                )
    return "\n".join(satirlar_ozet)


def tablo_metni(satirlar: list[list[str]]) -> str:
    """Tabloyu özet + başlığı her blokta tekrarlanan '|' ayrılmış satırlar olarak yazar."""
    if not satirlar:
        return ""
    genislik = max(len(r) for r in satirlar)
    satirlar = [r + [""] * (genislik - len(r)) for r in satirlar]
    temiz = [[" ".join(h.replace("|", "/").split()) for h in r] for r in satirlar]
    baslik = " | ".join(temiz[0])
    bloklar = []
    for i in range(1, len(temiz), TABLO_BLOGU):
        blok = [baslik] + [" | ".join(r) for r in temiz[i : i + TABLO_BLOGU]]
        bloklar.append("\n".join(blok))
    if not bloklar:
        bloklar = [baslik]
    ozet = tablo_ozeti(satirlar)
    return (ozet + "\n\n" if ozet else "") + "\n\n".join(bloklar)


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
    # rakam içeren kelimeler (kod, numara, Öğrenci1500) tam eşleşmeli; diğerleri kök gibi 6 harf
    return {
        k if any(h.isdigit() for h in k) else k[:6]
        for k in normalize(metin).split()
        if len(k) > 2 and k not in _BOS
    }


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
    ozetler = [a for a in adaylar if "TABLO ÖZETİ (" in a[4]]  # tablo özeti her zaman gider
    if not soru_k or max(a[0] for a in adaylar) < 1:
        # Genel soru: belgenin başından sonuna eşit aralıklı parçalar
        adim = max(1, len(adaylar) // max(1, butce // PARCA))
        secilen = ozetler + [a for a in adaylar[::adim] if a not in ozetler]
    else:
        secilen = ozetler + sorted((a for a in adaylar if a not in ozetler), key=lambda a: -a[0])
    sonuc, uzunluk = [], 0
    for a in secilen:
        if uzunluk + len(a[4]) > butce:
            continue
        sonuc.append(a)
        uzunluk += len(a[4])
    sonuc.sort(key=lambda a: (a[1], a[2]))
    return "\n\n…\n\n".join(f"=== {a[3]} ===\n{a[4]}" for a in sonuc)
