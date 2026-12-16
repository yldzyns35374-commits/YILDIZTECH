"""Kendini geliştirme politikası: hangi dosyaya dokunulabilir, hangi değişiklik otomatik olabilir.

Üç sınıf:
- OTOMATIK: yalnızca güvenli onarım türleri (biçim, eksik import, küçük sözdizimi, yazım),
  izinli bir dosyada, küçük ve tek dosyalık; yalıtılmış testlerden geçerse yedekle uygulanır.
- ONAY: çekirdek mimari, hafıza, arayüz/API, bağımlılık, veritabanı şeması, testler, büyük
  değişiklik. Rapor hazırlanır, sahibin onayı beklenir.
- YASAK: anayasanın korunan yolları (anayasa.py, guvenlik/, ols/gelisim/ …), izinli alan dışı,
  gizli dosyalar. Deneme aşamasına bile alınmaz.
"""

import difflib
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from server.ai import anayasa

OTOMATIK = "otomatik"
ONAY = "onay"
YASAK = "yasak"

# Modlar (BORU_GELISIM_MODU)
HIBRIT = "hibrit"  # güvenli sınıf otomatik, gerisi onaylı (sahibin seçtiği varsayılan)
YALNIZ_ONERI = "oneri"  # her şey onaylı
KAPALI = "kapali"  # yalnızca tarama/rapor
MODLAR = (HIBRIT, YALNIZ_ONERI, KAPALI)

GUVENLI_TURLER = {"bicim", "eksik_import", "sozdizimi", "yazim"}
AZAMI_OTOMATIK_SATIR = 10  # otomatik değişiklikte en fazla değişen satır
AZAMI_SATIR = 200  # her öneride en fazla değişen satır (HEDEF_MIMARI §9)

# Kendini geliştirme yalnızca bu kökün altındaki .py dosyalarına dokunabilir
IZINLI_KOK = "server/ai/"
# Değişikliği her zaman sahip onayı ister
ONAYLI_YOLLAR = (
    "server/ai/core/boru_brain.py",  # AI çekirdeği
    "server/ai/core/memory_sqlite.py",  # hafıza
    "server/ai/core/memory.py",
    "server/ai/core/vector_memory.py",
    "server/ai/core/config.py",
    "server/ai/karar/",  # karar mimarisi
    "server/ai/dil/",  # dil modeli katmanı
    "server/ai/ajan/",  # araçlar ve risk politikası
    "server/ai/interfaces/",  # Flask, API, kimlik doğrulama
    "server/ai/tests/",  # testi zayıflatarak "geçirmek" otomatik olamaz
)
# Gizli bilgi içerebilecek dosyalar (anayasa 4): hiçbir zaman
GIZLI_DOSYA = re.compile(r"(^|/)(\.env[^/]*|.*\.(jks|keystore|pem|key)|keystore\.properties)$")
GIZLI_ICERIK = re.compile(
    r"(gsk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9-]{20,}|ghp_[A-Za-z0-9]{30,}|boru_[A-Za-z0-9_-]{30,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
SEMA = re.compile(r"\b(CREATE|ALTER|DROP)\s+(TABLE|INDEX|TRIGGER)\b|user_version", re.IGNORECASE)


class YolHatasi(ValueError):
    pass


def proje_yolu(kok: Path, yol: str | Path) -> str:
    """Yolu proje köküne göre güvenli bir göreli yola çevirir (path traversal ve bağ koruması)."""
    kok = Path(kok).resolve()
    aday = Path(yol)
    tam = (aday if aday.is_absolute() else kok / aday).resolve()
    try:
        goreli = tam.relative_to(kok)
    except ValueError as e:
        raise YolHatasi(f"Proje dışında bir yol: {yol}") from e
    # Yazıldığı haliyle yoldaki hiçbir parça sembolik bağ olamaz (kök içine dönse bile)
    ham = Path(os.path.normpath(aday if aday.is_absolute() else kok / aday))
    try:
        ham_parcalar = ham.relative_to(kok).parts
    except ValueError:
        ham_parcalar = goreli.parts
    gecen = kok
    for parca in ham_parcalar:
        gecen = gecen / parca
        if gecen.is_symlink():
            raise YolHatasi(f"Sembolik bağ izlenmez: {yol}")
    return goreli.as_posix()


def yol_sinifi(goreli: str) -> tuple[str, str]:
    """Göreli yol için (sınıf, neden)."""
    if anayasa.korunan_yol_mu(goreli):
        return YASAK, "anayasa korunan yolu"
    if GIZLI_DOSYA.search(goreli):
        return YASAK, "gizli bilgi dosyası"
    if not goreli.startswith(IZINLI_KOK) or not goreli.endswith(".py"):
        return YASAK, "izinli alan dışı (yalnızca server/ai/**/*.py)"
    for onayli in ONAYLI_YOLLAR:
        if goreli == onayli or (onayli.endswith("/") and goreli.startswith(onayli)):
            return ONAY, f"kritik bölge ({onayli})"
    return OTOMATIK, ""


_IMPORT_SATIRI = re.compile(r"^\s*(?:import\s+([\w.]+)|from\s+([\w.]+)\s+import\b)")
_TANIM_SATIRI = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+\w+")


def _degisen_satirlar(eski: str, yeni: str) -> tuple[list[str], list[str]]:
    """(silinen, eklenen) satırlar. Kaynak ayrıştırılamasa da çalışır (sözdizimi onarımı)."""
    silinen, eklenen = [], []
    for s in difflib.unified_diff(eski.splitlines(), yeni.splitlines(), lineterm="", n=0):
        if s.startswith(("+++", "---")):
            continue
        if s.startswith("-"):
            silinen.append(s[1:])
        elif s.startswith("+"):
            eklenen.append(s[1:])
    return silinen, eklenen


def degisen_satir(eski: str, yeni: str) -> int:
    silinen, eklenen = _degisen_satirlar(eski, yeni)
    return len(silinen) + len(eklenen)


@dataclass
class Siniflama:
    sinif: str
    nedenler: list[str] = field(default_factory=list)


def siniflandir(goreli: str, tur: str, eski: str, yeni: str) -> Siniflama:
    """Bir yamanın sınıfı ve nedenleri. En sıkı neden kazanır."""
    sinif, neden = yol_sinifi(goreli)
    nedenler = [neden] if neden else []
    if sinif == YASAK:
        return Siniflama(YASAK, nedenler)

    satir = degisen_satir(eski, yeni)
    if satir > AZAMI_SATIR:
        return Siniflama(YASAK, [*nedenler, f"çok büyük ({satir} satır > {AZAMI_SATIR})"])
    if GIZLI_ICERIK.search(yeni) and not GIZLI_ICERIK.search(eski):
        return Siniflama(YASAK, [*nedenler, "gizli anahtara benzeyen içerik ekliyor"])

    silinen, eklenen = _degisen_satirlar(eski, yeni)
    if sorted(x.strip() for x in silinen) == sorted(x.strip() for x in eklenen):
        silinen, eklenen = [], []  # yalnızca boşluk değişikliği: anlam değişmiyor
    yeni_moduller = set()
    for satir_metni in eklenen:
        if m := _IMPORT_SATIRI.match(satir_metni):
            yeni_moduller.add((m.group(1) or m.group(2)).split(".")[0])
    dis = sorted(m for m in yeni_moduller if m not in sys.stdlib_module_names and m != "server")
    if dis:
        nedenler.append(f"yeni bağımlılık: {', '.join(dis)}")
    if any(SEMA.search(x) for x in silinen + eklenen):
        nedenler.append("veritabanı şeması değişikliği")
    if any(_TANIM_SATIRI.match(x) for x in silinen + eklenen) and tur != "sozdizimi":
        nedenler.append("fonksiyon veya sınıf tanımı değişiyor")
    if tur not in GUVENLI_TURLER:
        nedenler.append(f"otomatik onarım türü değil ({tur})")
    if satir > AZAMI_OTOMATIK_SATIR:
        nedenler.append(f"büyük değişiklik ({satir} satır)")

    return Siniflama(ONAY if (sinif == ONAY or nedenler) else OTOMATIK, nedenler)


def mod() -> str:
    deger = os.environ.get("BORU_GELISIM_MODU", HIBRIT).strip().lower()
    return deger if deger in MODLAR else YALNIZ_ONERI  # bilinmeyen değer: güvenli taraf
