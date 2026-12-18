"""BÖRÜ Video 0.9: ses dalgası, kategorili ve hareketli çıkartmalar, sürükleyerek klip sıralama."""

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
    "metin, emoji, hareket",
    [
        ("videoya kalp çıkartması ekle", "❤️", None),
        ("videoya hareketli kalp çıkartması ekle", "❤️", "nabiz"),
        ("videoya dönen yıldız emojisi koy", "⭐", "donme"),
        ("videoya türk bayrağı çıkartması ekle", "🇹🇷", None),
        ("videoya zıplayan ateş emojisi ekle", "🔥", "hoplama"),
        ("videoya ay yıldız çıkartması ekle", "🌙", None),
        ("videoya süzülen balon çıkartması ekle", "🎈", "suzulme"),
    ],
)
def test_cikartma_komutlari(metin, emoji, hareket):
    a = coz(metin)
    assert a["cikartma"] == emoji
    assert a.get("cikartma_hareket") == hareket
    assert "efekt" not in a  # "zıplayan" video efekti sayılmaz
    assert any("Çıkartma" in s for s in ozet(a))


@pytest.mark.parametrize(
    "metin", ["videoya çıkartma ekle", "çıkartma nasıl eklenir?", "videoyu ayarla"]
)
def test_cikartma_olmayanlar(metin):
    a = coz(metin)
    assert a is None or "cikartma" not in a


def test_cikartma_ritimle_birlikte():
    assert coz("videoya kalp çıkartması ekle ve ritme göre kes") == {"cikartma": "❤️", "ritim": 2}


def test_borunun_cikartmalari_uygulamada_var():
    k = _oku("Katman.java")
    grup = k[k.index("CIKARTMA_GRUPLARI") : k.index("String tip = YAZI")]
    for emoji in video_duzen.CIKARTMALAR:
        assert f'"{emoji}"' in grup, emoji
    sureklilar = re.findall(r'"([a-z]+)"', re.search(r"SUREKLILER = \{([^}]*)\}", k).group(1))
    assert set(video_duzen.CIKARTMA_HAREKETLERI) <= set(sureklilar)
    a = _oku("AnaEkran.java")
    assert '"cikartma_hareket"' in a and '"cikartma"' in a


def test_surekli_hareket_disa_aktarmada():
    assert "a[4]" in _oku("Disari.java")
    assert '"surekli"' in _oku("Katman.java")


def test_ses_dalgasi():
    d = _oku("Dalga.java")
    assert "Ritim.zarf" in d and "class Arka" in d and "class Cizgi" in d
    a = _oku("AnaEkran.java")
    assert a.count("Dalga.hazir(") >= 3 and "dalgaIste" in a


def test_surukleyerek_siralama():
    a = _oku("AnaEkran.java")
    assert "class KlipSurukle" in a and "yeniSira(" in a and "imleciGoster" in a


def test_java_testleri():
    t = (VIDEO / "src/test/java/tech/yildiz/boru/video/DalgaVeCikartmaTest.java").read_text(
        encoding="utf-8"
    )
    assert t.count("@Test") >= 4


def test_surum():
    g = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    surum = re.search(r'videoSurum = "(\d+)\.(\d+)', g)
    assert (int(surum.group(1)), int(surum.group(2))) >= (0, 9)
    a = (KOK / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert int(re.search(r"androidBuild = (\d+)", a).group(1)) >= 43
