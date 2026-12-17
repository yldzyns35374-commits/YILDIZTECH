"""✨ BÖRÜ Video 0.2.0: efektler, geçişler, yeni filtreler, simgeler ve canlı önizleme."""

import re
from pathlib import Path

import pytest

from server.ai.core import video_duzen
from server.ai.core.video_duzen import coz, ozet

KOK = Path(__file__).resolve().parents[3]
V = KOK / "android/video/src/main"
JAVA = V / "java/tech/yildiz/boru/video"


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("videoya yakınlaşma efekti ekle", {"efekt": "yakinlas"}),
        ("videoya uzaklaşma efekti ekle", {"efekt": "uzaklas"}),
        ("videoya nabız efekti ekle", {"efekt": "nabiz"}),
        ("videoyu sarsıntılı yap", {"efekt": "sarsinti"}),
        ("videoya ayna efekti uygula", {"efekt": "ayna"}),
        ("videoyu bulanık yap", {"efekt": "ruya"}),
        ("videoya ışık efekti ekle", {"efekt": "isik"}),
        ("videoya sepya filtre uygula", {"filtre": "sepya"}),
        ("videoya sıcak tonlar ver", {"filtre": "sicak"}),
        ("bu videoyu soğuk renklerle düzenle", {"filtre": "soguk"}),
        ("videoya yakınlaşma geçişi ekle", {"gecis": "yakinlasma"}),
        (
            "klipler arasına kararma geçişi koy, videoyu siyah beyaz yap",
            {"gecis": "kararma", "filtre": "siyah_beyaz"},
        ),
        (
            "videonun ilk 3 saniyesini kes, nabız efekti ekle",
            {"bas_sn": 3.0, "efekt": "nabiz"},
        ),
    ],
)
def test_efekt_gecis_filtre(metin, beklenen):
    assert coz(metin) == beklenen


@pytest.mark.parametrize(
    "metin",
    ["bu video çok güzel olmuş", "videoya hangi efekt yakışır?", "efekt nasıl eklenir"],
)
def test_istek_degil(metin):
    assert coz(metin) is None


def test_ozet_satirlari():
    s = ozet({"efekt": "ruya", "gecis": "kararma", "filtre": "sepya"})
    assert "✨ Efekt: rüya (yumuşak bulanıklık)" in s
    assert "🔀 Geçiş: kararma" in s
    assert "🎨 Filtre: sepya" in s


def test_kimlikler_uygulamayla_ayni():
    ef = _oku("Efektler.java")
    efektler = re.search(r"EFEKTLER = \{([^}]*)\}", ef).group(1)
    gecisler = re.search(r"GECISLER = \{([^}]*)\}", ef).group(1)
    assert set(re.findall(r'"(\w+)"', efektler)) == {"yok", *video_duzen.EFEKTLER}
    assert set(re.findall(r'"(\w+)"', gecisler)) == {"yok", *video_duzen.GECISLER}
    ana = _oku("AnaEkran.java")
    filtreler = re.search(r"FILTRELER = \{([^}]*)\}", _oku("Renk.java")).group(1)
    assert set(re.findall(r'"(\w+)"', filtreler)) == {"yok", *video_duzen.FILTRELER}
    for anahtar in ("efekt", "gecis"):
        assert f'a.has("{anahtar}")' in ana
    for ad in video_duzen.EFEKTLER:
        assert f'case "{ad}"' in ef, ad


def test_simgeler_ve_arac_cubugu():
    ana = _oku("AnaEkran.java")
    simgeler = set(re.findall(r"R\.drawable\.(ic_\w+)", ana + _oku("Onizleyici.java")))
    assert len(simgeler) >= 15
    for s in simgeler:
        assert (V / f"res/drawable/{s}.xml").exists(), s
    # emoji yerine vektör simge
    assert not re.search(r'arac\("[^\w\s]', ana)


def test_geri_al_ve_onizleme():
    ana = _oku("AnaEkran.java")
    assert "gecmiseKaydet()" in ana and "geriAl()" in ana
    oniz = _oku("Onizleyici.java")
    assert "CompositionPlayer" in oniz  # tüm projenin canlı önizlemesi
    assert "basitModaGecildi" in oniz  # desteklemeyen telefonda basit önizlemeye düşer


def test_surum():
    g = (KOK / "android/video/build.gradle.kts").read_text(encoding="utf-8")
    m = re.search(r'videoSurum = "(\d+)\.(\d+)\.(\d+)"', g)
    assert m and (int(m.group(1)), int(m.group(2))) >= (0, 2)
    assert int(re.search(r"videoDerleme = (\d+)", g).group(1)) >= 2
    assert "INTERNET" not in (V / "AndroidManifest.xml").read_text(encoding="utf-8")
