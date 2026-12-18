"""BÖRÜ Video 0.7: GL gölgelendirici (yeşil perde, maske, vinyet), üst video ana kare/şekil/kenar,
ses yumuşatma, hazır yazı stilleri ve BÖRÜ'nün yeni sözlü komutları."""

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


def _dizi(kaynak: str, ad: str) -> list[str]:
    return re.findall(r'"([^"]*)"', re.search(ad + r" = \{([^}]*)\}", kaynak).group(1))


# ------------------------------------------------------------ BÖRÜ sözlü komutları


@pytest.mark.parametrize(
    "metin, vinyet",
    [
        ("videoya vinyet ekle", 45),
        ("videoya vinyet koy", 45),
        ("videonun kenarlarını karart", 45),
        ("videonun kenarlarını biraz karart", 25),
    ],
)
def test_vinyet(metin, vinyet):
    assert coz(metin)["ayar"]["vinyet"] == vinyet


def test_vinyet_iyilestirme_ile_birlikte():
    a = coz("videoyu iyileştir ve vinyet ekle")
    assert a["ayar"]["vinyet"] == 45 and a["ayar"]["kontrast"] == 18
    assert "vinyet +45" in ozet(a)[0]


@pytest.mark.parametrize(
    "metin, stil",
    [
        ('videoya "Merhaba" yazısını neon yazı olarak ekle', "neon"),
        ('videoya "Son dakika" haber tarzı yazı ekle', "haber"),
        ('videoya "Ayşe" imza gibi yazı ekle', "imza"),
        ('videoya "Bölüm 1" daktilo yazı ekle', "daktilo"),
    ],
)
def test_yazi_stili(metin, stil):
    a = coz(metin)
    assert a["yazi_stil"] == stil
    assert "stili" in "".join(ozet(a))


def test_neon_sablonu_yazi_stili_degil():
    a = coz("videoya neon şablonu uygula")
    assert a == {"sablon": "neon"}


@pytest.mark.parametrize("metin", ["vinyet nedir?", "videonun kenarları neden karanlık?"])
def test_soru_istek_degil(metin):
    assert coz(metin) is None


# ------------------------------------------------------------ uygulama ile BÖRÜ uyumu


def test_vinyet_ayarlarda_ve_bilinir():
    r = _oku("Renk.java")
    assert "vinyet" in _dizi(r, "AYARLAR")
    assert set(video_duzen.AYAR_ADLARI) <= set(_dizi(r, "AYARLAR"))


def test_yazi_stilleri_uygulamada_var():
    k = _oku("Katman.java")
    kimlikler = set(re.findall(r'new Hazir\("([a-z]+)"', k))
    assert len(kimlikler) >= 8
    assert set(video_duzen.YAZI_STILLERI) <= kimlikler
    assert '"yazi_stil"' in _oku("AnaEkran.java")


def test_golgelendirici_yesil_perde_maske_vinyet():
    g = _oku("Golge.java")
    assert "implements GlEffect" in g
    for parca in ("perde", "vinyet", "sekil", "kenarRengi", "gl_FragColor"):
        assert parca in g, parca
    d = _oku("Disari.java")
    assert "Golge.vinyet(" in d and "u.golge()" in d


def test_ust_katman_yeni_alanlari_kaydedilir():
    u = _oku("UstKatman.java")
    for anahtar in (
        '"aci"',
        '"sekil"',
        '"kenar"',
        '"perde"',
        '"perdeRengi"',
        '"perdeEsik"',
        '"anaKareler"',
    ):
        assert anahtar in u, anahtar
    assert len(_dizi(u, "PERDE_ADLARI")) == 4
    assert len(_dizi(u, "SEKIL_ADLARI")) == 3


def test_ust_panel_yeni_secenekleri():
    a = _oku("AnaEkran.java")
    for parca in (
        "UstKatman.SEKIL_ADLARI",
        "Yeşil perde",
        "Hassasiyet",
        "ustAnaKareBolumu",
        "ustAnaKareGuncelle",
    ):
        assert parca in a, parca


def test_ses_yumusatma_klip_ve_ses_klibi():
    a = _oku("AnaEkran.java")
    assert "yumusakSecici(k.sesGirisMs" in a and "yumusakSecici(x.girisMs" in a
    d = _oku("Disari.java")
    assert "sesAyari(" in d and "addFadeAt" in d
    s = _oku("SesKlibi.java")
    assert '"giris"' in s and '"cikis"' in s


def test_onizlemede_vinyet_ve_ust_sekil():
    o = _oku("Onizleyici.java")
    assert "vinyetGoster" in o and "RADIAL_GRADIENT" in o
    assert "sekilliResim" in o and "clipPath" in o and "u.durum(" in o


def test_sablonlarda_vinyet():
    s = _oku("Sablonlar.java")
    yedili = re.findall(r"\.ayar = new float\[\]\{([^}]*)\}", s)
    assert sum(1 for x in yedili if len(x.split(",")) == 7) >= 3


def test_surum():
    g = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    surum = re.search(r'videoSurum = "(\d+)\.(\d+)', g)
    assert (int(surum.group(1)), int(surum.group(2))) >= (0, 7)
    a = (KOK / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert int(re.search(r"androidBuild = (\d+)", a).group(1)) >= 41
