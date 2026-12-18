"""BÖRÜ Video 0.10: ses değiştirici ve yazıyı seslendir (telefonun metin okuma motoru)."""

import re
from pathlib import Path

import pytest

from server.ai.core import video_duzen
from server.ai.core.video_duzen import coz, ozet

KOK = Path(__file__).resolve().parents[3]
VIDEO = KOK / "android/video"
JAVA = VIDEO / "src/main/java/tech/yildiz/boru/video"


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "metin, efekt",
    [
        ("videodaki sesi robot yap", "robot"),
        ("videonun sesini kalınlaştır", "kalin"),
        ("videodaki sesi incelt", "ince"),
        ("videoya yankı ekle", "yanki"),
        ("videodaki sesi sincap sesi yap", "sincap"),
        ("videonun sesini telefon sesi gibi yap", "telefon"),
    ],
)
def test_ses_degistirici(metin, efekt):
    a = coz(metin)
    assert a["ses_efekti"] == efekt
    assert any("Ses değiştirici" in s for s in ozet(a))


@pytest.mark.parametrize(
    "metin, yazi",
    [
        ('videoya "Merhaba arkadaşlar" diye seslendirme ekle', "Merhaba arkadaşlar"),
        ('videoya "Hoş geldiniz" yazısını sesli oku', "Hoş geldiniz"),
    ],
)
def test_yaziyi_seslendir(metin, yazi):
    a = coz(metin)
    assert a["oku"] == yazi
    assert "yazi" not in a  # ekrana yazı olarak da eklenmez
    assert any("Seslendirme" in s for s in ozet(a))


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("videonun sesini kıs", {"ses": 50}),
        ("videonun sesini %50 yap", {"ses": 50}),
        ("robot nedir?", None),
        ("videoyu seslendir", None),
    ],
)
def test_eskiler_bozulmadi(metin, beklenen):
    assert coz(metin) == beklenen


def test_efekt_kimlikleri_ayni():
    s = _oku("SesDegistir.java")
    kimlikler = re.findall(r'"([a-z]+)"', re.search(r"EFEKTLER = \{([^}]*)\}", s).group(1))
    assert set(video_duzen.SES_EFEKTLERI) <= set(kimlikler)
    assert len(kimlikler) == len(
        re.findall(r'"([^"]+)"', re.search(r"ADLAR = \{([^}]*)\}", s).group(1))
    )


def test_ses_degistirici_disa_aktarmada_ve_onizlemede():
    d = _oku("Disari.java")
    assert d.count("sesZinciri(") >= 3
    o = _oku("Onizleyici.java")
    assert "setPitch(" in o and "SesDegistir.perde" in o
    s = _oku("SesDegistir.java")
    assert "SonicAudioProcessor" in s and "BaseAudioProcessor" in s


def test_metin_okuma_internetsiz():
    a = _oku("AnaEkran.java")
    assert "TextToSpeech" in a and "synthesizeToFile" in a and '"oku"' in a and '"ses_efekti"' in a
    m = (VIDEO / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert "android.intent.action.TTS_SERVICE" in m
    assert "android.permission.INTERNET" not in m


def test_java_testleri():
    t = (VIDEO / "src/test/java/tech/yildiz/boru/video/SesDegistirTest.java").read_text(
        encoding="utf-8"
    )
    assert t.count("@Test") >= 5


def test_surum():
    g = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    surum = re.search(r'videoSurum = "(\d+)\.(\d+)', g)
    assert (int(surum.group(1)), int(surum.group(2))) >= (0, 10)
    a = (KOK / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert int(re.search(r"androidBuild = (\d+)", a).group(1)) >= 44
