"""BÖRÜ Video 0.14: otomatik kadraj (kişiyi takip et, akıllı dikey video)."""

from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet

JAVA = Path(__file__).resolve().parents[3] / "android/video/src/main/java/tech/yildiz/boru/video"


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("videoda kişiyi takip et", {"oto_kadraj": True}),
        ("videoda beni ortada tut", {"oto_kadraj": True}),
        ("videoya otomatik kadraj yap", {"oto_kadraj": True}),
        ("videoyu akıllı dikey yap", {"oto_kadraj": True, "oran": "9:16"}),
        ("videoyu dikey yap ve konuşanı ortala", {"oto_kadraj": True, "oran": "9:16"}),
    ],
)
def test_oto_kadraj(metin, beklenen):
    a = coz(metin)
    assert a == beklenen
    assert any(s.startswith("🎯") for s in ozet(a))


@pytest.mark.parametrize(
    "metin", ["videoyu dikey yap", "videonun arka planını sil", "videoyu yavaşlat"]
)
def test_oto_kadraj_degil(metin):
    assert "oto_kadraj" not in coz(metin)


def test_java_baglantilari():
    ana = (JAVA / "AnaEkran.java").read_text(encoding="utf-8")
    assert '"oto_kadraj"' in ana and "Akıllı dikey video" in ana and "Kişiyi takip et" in ana
    disari = (JAVA / "Disari.java").read_text(encoding="utf-8")
    assert "takipKadraji" in disari
    klip = (JAVA / "Klip.java").read_text(encoding="utf-8")
    assert '"takip"' in klip
