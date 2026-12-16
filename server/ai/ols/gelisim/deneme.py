"""Yalıtılmış deneme: yama projenin geçici bir kopyasında uygulanır ve testler orada koşar.

- Ana sistem değişmez; kopya iş bitince silinir.
- Kopyaya kişisel veri (hafıza, profil, sensör günlüğü, güvenlik veritabanı) ALINMAZ.
- Testler ayrı bir süreçte; zaman aşımı, CPU/bellek/dosya boyutu sınırı, boş ortam
  değişkenleri (API anahtarı yok) ve kapalı ağ vekiliyle koşar.
- Karar: yamalı kopyada, yamasız tabanda geçen hiçbir test kırılmamalı.
"""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from server.ai.ols.gelisim.onarici import Yama

ZAMAN_ASIMI_SN = 900
BELLEK_SINIRI = 3 * 1024**3
DOSYA_SINIRI = 200 * 1024**2
# Kopyalanan şeyler: kod, test verisi (model, altın set) ve paket tanımı
KOPYALANAN = ("server", "database", "pyproject.toml", "android/app/src/main/python")
# Kopyaya asla girmeyen dosyalar. Klasör adları (memory, ols…) yalnızca database/ içinde
# dışlanır: server/ai/ols ve server/ai/guvenlik kod paketleridir, kopyalanmalıdır.
HER_YERDE_KOPYALANMAYAN = (
    "__pycache__", "*.pyc", "*.db", "*.db-*", "*.jsonl", "*.apk", ".env*", "*.jks",
    "keystore.properties", "*.yedek",
)  # fmt: skip
VERIDE_KOPYALANMAYAN = ("memory", "ols", "profile.json", "guvenlik*", "calisma")

GECTI = "gecti"
KIRILDI = "kirildi"
YAPILAMADI = "yapilamadi"


@dataclass
class TestSonucu:
    tamam: bool  # koşu tamamlandı mı (toplama hatası, zaman aşımı yok)
    gecen: int = 0
    basarisiz: set[str] = field(default_factory=set)
    cikti: str = ""
    sure_sn: float = 0.0


@dataclass
class DenemeSonucu:
    durum: str
    ozet: str
    yeni_basarisiz: list[str] = field(default_factory=list)
    test: TestSonucu | None = None

    def sozluk(self) -> dict:
        return {
            "durum": self.durum,
            "ozet": self.ozet,
            "yeni_basarisiz": self.yeni_basarisiz,
            "gecen": self.test.gecen if self.test else 0,
            "sure_sn": round(self.test.sure_sn, 1) if self.test else 0,
        }


def pytest_var() -> bool:
    return importlib.util.find_spec("pytest") is not None


def kopyala(kok: Path, hedef: Path) -> Path:
    kok = Path(kok)
    for ad in KOPYALANAN:
        kaynak = kok / ad
        if kaynak.is_dir():
            desenler = HER_YERDE_KOPYALANMAYAN + (VERIDE_KOPYALANMAYAN if ad == "database" else ())
            (hedef / ad).parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(
                kaynak, hedef / ad, ignore=shutil.ignore_patterns(*desenler), symlinks=True
            )
        elif kaynak.is_file():
            shutil.copy2(kaynak, hedef / ad)
    return hedef


def _sinirla():  # pragma: no cover - alt süreçte çalışır
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (ZAMAN_ASIMI_SN, ZAMAN_ASIMI_SN))
        resource.setrlimit(resource.RLIMIT_AS, (BELLEK_SINIRI, BELLEK_SINIRI))
        resource.setrlimit(resource.RLIMIT_FSIZE, (DOSYA_SINIRI, DOSYA_SINIRI))
    except (ImportError, ValueError, OSError):
        pass


_YEREL = ",".join(["localhost", "::1", *(f"127.0.0.{i}" for i in range(1, 11))])


def _ortam(kopya: Path, veri: Path) -> dict[str, str]:
    kapali = "http://127.0.0.1:9"  # ağ istekleri hemen başarısız olsun
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(veri),
        "LANG": "C.UTF-8",
        "PYTHONPATH": str(kopya),
        "PYTHONDONTWRITEBYTECODE": "1",
        "BORU_DATA_DIR": str(veri),
        "HTTP_PROXY": kapali,
        "HTTPS_PROXY": kapali,
        "http_proxy": kapali,
        "https_proxy": kapali,
        # Yerel testler (127.0.0.x sunucuları) vekile gitmesin; urllib CIDR anlamaz, tek tek
        "NO_PROXY": _YEREL,
        "no_proxy": _YEREL,
    }


def pytest_kos(kopya: Path, zaman_asimi: float = ZAMAN_ASIMI_SN) -> TestSonucu:
    """Kopyada pytest'i ayrı süreçte koşar ve JUnit XML'den sonuçları okur."""
    veri = Path(tempfile.mkdtemp(prefix="boru-deneme-veri-"))
    xml = veri / "sonuc.xml"
    baslangic = time.monotonic()
    try:
        sonuc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
             f"--junitxml={xml}", "-o", "addopts="],
            cwd=kopya,
            env=_ortam(kopya, veri),
            capture_output=True,
            text=True,
            timeout=zaman_asimi,
            preexec_fn=_sinirla if os.name == "posix" else None,
            check=False,
        )  # fmt: skip
        cikti = (sonuc.stdout + sonuc.stderr)[-4000:]
        sure = time.monotonic() - baslangic
        if not xml.exists():
            return TestSonucu(False, cikti=cikti, sure_sn=sure)
        kok_dugum = ET.parse(xml).getroot()
        basarisiz, gecen = set(), 0
        for vaka in kok_dugum.iter("testcase"):
            ad = f"{vaka.get('classname', '')}::{vaka.get('name', '')}"
            if vaka.find("failure") is not None or vaka.find("error") is not None:
                basarisiz.add(ad)
            elif vaka.find("skipped") is None:
                gecen += 1
        # 0 test bulundu, 2 kesildi, 3 iç hata, 4 kullanım hatası: koşu güvenilir değil
        tamam = sonuc.returncode in (0, 1) and gecen + len(basarisiz) > 0
        return TestSonucu(tamam, gecen, basarisiz, cikti, sure)
    except subprocess.TimeoutExpired:
        return TestSonucu(False, cikti="zaman aşımı", sure_sn=time.monotonic() - baslangic)
    finally:
        shutil.rmtree(veri, ignore_errors=True)


TestKosucu = Callable[[Path], TestSonucu]


def test_et(kok: Path, yama: Yama | None, kosucu: TestKosucu | None = None) -> TestSonucu | None:
    """Kopyada (yamalı veya yamasız) testleri koşar. pytest yoksa None."""
    if kosucu is None:
        if not pytest_var():
            return None
        kosucu = pytest_kos
    with tempfile.TemporaryDirectory(prefix="boru-deneme-") as gecici:
        kopya = kopyala(kok, Path(gecici))
        if yama is not None:
            hedef = kopya / yama.dosya
            if hedef.read_text(encoding="utf-8") != yama.eski:
                return TestSonucu(False, cikti="kopyadaki dosya yamanın tabanıyla uyuşmuyor")
            hedef.write_text(yama.yeni, encoding="utf-8")
        return kosucu(kopya)


def karsilastir(taban: TestSonucu | None, yamali: TestSonucu | None) -> DenemeSonucu:
    if taban is None or yamali is None:
        return DenemeSonucu(
            YAPILAMADI, "Test ortamı yok (pytest kurulu değil); otomatik uygulanamaz."
        )
    if not taban.tamam:
        # Kod o kadar bozuk ki testler koşamıyor (ör. modül yüklenmiyor). Yama test setini
        # yeniden tamamen geçer hale getiriyorsa kanıt odur; aksi halde karar sahibin.
        if yamali is not None and yamali.tamam and yamali.gecen and not yamali.basarisiz:
            return DenemeSonucu(
                GECTI,
                f"Mevcut kodda testler koşamıyordu; yamayla {yamali.gecen} testin hepsi geçti.",
                test=yamali,
            )
        return DenemeSonucu(
            YAPILAMADI,
            "Mevcut kodda testler tamamlanamıyor; yama da hepsini geçirmiyor.",
            test=taban,
        )
    if not yamali.tamam:
        return DenemeSonucu(
            KIRILDI, f"Yamalı kopyada testler tamamlanamadı: {yamali.cikti[-300:]}", test=yamali
        )
    yeni = sorted(yamali.basarisiz - taban.basarisiz)
    if yeni:
        return DenemeSonucu(KIRILDI, f"{len(yeni)} test kırıldı.", yeni, yamali)
    duzelen = len(taban.basarisiz - yamali.basarisiz)
    ek = f", {duzelen} başarısız test düzeldi" if duzelen else ""
    return DenemeSonucu(GECTI, f"{yamali.gecen} test geçti, kırılan yok{ek}.", test=yamali)
