"""BÖRÜ Video 0.8: ritim algılama, ritme göre kes, vuruş işaretleri ve mıknatıs."""

import re
from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet

KOK = Path(__file__).resolve().parents[3]
VIDEO = KOK / "android/video"
JAVA = VIDEO / "src/main/java/tech/yildiz/boru/video"


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "metin, adim",
    [
        ("videoyu müziğin ritmine göre kes", 2),
        ("klipleri ritme göre kes", 2),
        ("videoyu vuruşlara oturt", 2),
        ("videoyu müzikle senkronla", 2),
        ("videoyu müziğe uyumlu kes", 2),
        ("videoyu her vuruşta kes", 1),
        ("videoyu 4 vuruşta bir değiştir", 4),
        ("videonun temposuna göre düzenle", 2),
    ],
)
def test_ritim_komutlari(metin, adim):
    a = coz(metin)
    assert a["ritim"] == adim
    assert any("ritmine göre" in s for s in ozet(a))


def test_ritim_sablonla_birlikte():
    a = coz("videoyu ritme göre kes ve neon şablonu uygula")
    assert a == {"sablon": "neon", "ritim": 2}


@pytest.mark.parametrize(
    "metin",
    ["ritim nedir?", "videoyu müziğin ritmine göre nasıl keserim?", "videodaki rengi değiştir"],
)
def test_ritim_olmayanlar(metin):
    a = coz(metin)
    assert a is None or "ritim" not in a


def test_kesme_hala_calisir():
    assert coz("videoyu ilk 3 saniyeden kes") == {"bas_sn": 3.0}


def test_ritim_cozucu_uygulamada():
    r = _oku("Ritim.java")
    for parca in (
        "MediaCodec",
        "baslangicGucu",
        "periyot",
        "vuruslar(",
        "ritmeGoreKes",
        "videoVuruslari",
        "miknatis",
    ):
        assert parca in r, parca
    assert "INTERNET" not in (VIDEO / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")


def test_vuruslar_projede_kaydedilir():
    p = _oku("Proje.java")
    assert '"vuruslar"' in p and '"bpm"' in p and "vurusKaynagi" in p


def test_arayuz_ritim_ve_miknatis():
    a = _oku("AnaEkran.java")
    for parca in (
        "ritimBolumu",
        "Ritmi bul",
        "Ritme göre kes",
        "VurusCizgileri",
        "miknatisHedefleri",
        "CLOCK_TICK",
        '"ritim"',
        "bekleyenRitim",
    ):
        assert parca in a, parca


def test_java_ritim_testleri():
    t = (VIDEO / "src/test/java/tech/yildiz/boru/video/RitimTest.java").read_text(encoding="utf-8")
    assert t.count("@Test") >= 6


def test_surum():
    g = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    surum = re.search(r'videoSurum = "(\d+)\.(\d+)', g)
    assert (int(surum.group(1)), int(surum.group(2))) >= (0, 8)
    a = (KOK / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert int(re.search(r"androidBuild = (\d+)", a).group(1)) >= 42
