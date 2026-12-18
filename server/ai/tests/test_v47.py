"""BÖRÜ Video 0.12: gürültü azaltma (spektral, cihaz üstünde)."""

from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet

JAVA = Path(__file__).resolve().parents[3] / "android/video/src/main/java/tech/yildiz/boru/video"


@pytest.mark.parametrize(
    "metin, duzey",
    [
        ("videodaki gürültüyü azalt", "hafif"),
        ("videodaki cızırtıyı gider", "hafif"),
        ("videonun sesini temizle", "hafif"),
        ("videodaki parazitleri temizle", "hafif"),
        ("videodaki rüzgar sesini tamamen temizle", "guclu"),
        ("videodaki arka plan gürültüsünü iyice azalt", "guclu"),
        ("videoda gürültü azaltmayı kapat", "yok"),
    ],
)
def test_gurultu(metin, duzey):
    a = coz(metin)
    assert a == {"gurultu": duzey}
    assert ozet(a)[0].startswith("🧹")


def test_gurultu_ve_ses_degistirici_birlikte():
    assert coz("videodaki uğultuyu kaldır ve sesi robot yap") == {
        "gurultu": "hafif",
        "ses_efekti": "robot",
    }


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("videonun sesini azalt", {"ses": 50}),
        ("videoyu sessiz yap", {"sessiz": True}),
        ("videonun arka planını bulanık yap", {"arka": "bulanik"}),
    ],
)
def test_eski_ses_komutlari_bozulmadi(metin, beklenen):
    assert coz(metin) == beklenen


def test_java_baglantilari():
    g = (JAVA / "Gurultu.java").read_text(encoding="utf-8")
    assert '{"yok", "hafif", "guclu"}' in g and "static void fft(" in g
    d = (JAVA / "Disari.java").read_text(encoding="utf-8")
    assert "Gurultu.islemciler(gurultu)" in d
    assert d.count("sesZinciri(k.gurultu") == 1 and d.count("sesZinciri(s.gurultu") == 1
    a = (JAVA / "AnaEkran.java").read_text(encoding="utf-8")
    assert 'a.optString("gurultu")' in a and a.count("gurultuSecici(") == 3
    for ad in ("Klip.java", "SesKlibi.java"):
        assert (JAVA / ad).read_text(encoding="utf-8").count('"gurultu"') == 2, ad
