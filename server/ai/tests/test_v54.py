"""BÖRÜ Video 0.16: boşlukları kes (sessiz yerler ve dolgu sözcükleri)."""

from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet

JAVA = Path(__file__).resolve().parents[3] / "android/video/src/main/java/tech/yildiz/boru/video"


@pytest.mark.parametrize(
    "metin, duzey",
    [
        ("videodaki sessiz yerleri kes", "normal"),
        ("videodaki boşlukları sil", "normal"),
        ("videodaki duraklamaları çıkar", "normal"),
        ("videoda sessizlikleri tamamen kes", "siki"),
        ("videodaki uzun boşlukları biraz kes", "hafif"),
    ],
)
def test_bosluk_kes(metin, duzey):
    a = coz(metin)
    assert a == {"bosluk_kes": duzey}
    assert ozet(a)[0].startswith("🔇")


@pytest.mark.parametrize("metin", ["videoyu kes", "videonun sesini kapat", "videoyu sessiz yap"])
def test_bosluk_degil(metin):
    assert "bosluk_kes" not in (coz(metin) or {})


def test_java_baglantilari():
    ana = (JAVA / "AnaEkran.java").read_text(encoding="utf-8")
    assert '"bosluk"' in ana and 'a.has("bosluk_kes")' in ana and "Sessizlik.bol" in ana
    s = (JAVA / "Sessizlik.java").read_text(encoding="utf-8")
    assert all(d in s for d in ('"hafif"', '"normal"', '"siki"'))
