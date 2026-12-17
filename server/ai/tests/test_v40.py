"""🎬 BÖRÜ Video 0.6.0: renk ayarı, filtre yoğunluğu, klip başına geçiş (9 tür), kadraj, yazı
tipi / kenar / gölge / açı, ana kare animasyonu, müziğin yumuşak başlayıp bitmesi ve konuşurken
kısılması, dışa aktarma seçenekleri, yinele ve bunların BÖRÜ'den sözle istenmesi."""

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


# ------------------------------------------------------------ uygulama ile BÖRÜ uyumu


def test_filtre_ve_gecis_kimlikleri_ayni():
    r = _oku("Renk.java")
    assert set(_dizi(r, "FILTRELER")) == {"yok", *video_duzen.FILTRELER}
    assert len(_dizi(r, "FILTRELER")) == len(_dizi(r, "FILTRE_ADLARI"))
    e = _oku("Efektler.java")
    assert set(_dizi(e, "GECISLER")) == {"yok", *video_duzen.GECISLER}
    assert len(_dizi(e, "GECISLER")) == len(_dizi(e, "GECIS_ADLARI")) == 9


def test_ayar_kimlikleri_ayni():
    r = _oku("Renk.java")
    assert set(video_duzen.AYAR_KALIPLARI) <= set(_dizi(r, "AYARLAR"))
    assert len(_dizi(r, "AYARLAR")) == len(_dizi(r, "AYAR_ADLARI")) == 6


def test_yazi_tipleri_ayni():
    k = _oku("Katman.java")
    tipler = _dizi(k, "YAZI_TIPLERI")
    assert set(video_duzen.YAZI_TIPLERI) <= set(tipler)
    assert len(tipler) == len(_dizi(k, "YAZI_TIPI_ADLARI")) == len(_dizi(k, "YAZI_AILELERI"))


def test_sablonlar_on_tane_ve_yeni_ozellikleri_kullanir():
    s = _oku("Sablonlar.java")
    kimlikler = re.findall(r'new Sablon\("(\w+)"', s)
    assert len(kimlikler) == 10
    assert set(kimlikler) == set(video_duzen.SABLONLAR) == set(video_duzen.SABLON_ADLARI)
    for alan in ("k.gecis = ", "k.ayar = ", "y.yaziTipi = ", "y.anaKareEkle(", "p.muzikGirisMs"):
        assert alan in s, alan


def test_uygulama_yeni_anahtarlari_karsilar():
    ana = _oku("AnaEkran.java")
    for anahtar in (
        "ayar",
        "kadraj",
        "yazi_tipi",
        "yazi_kenar",
        "yazi_golge",
        "muzik_giris_sn",
        "muzik_cikis_sn",
        "kare_hizi",
        "gecis_sn",
    ):
        assert f'"{anahtar}"' in ana, anahtar


# ------------------------------------------------------------ sözlü komutlar


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("videonun parlaklığını artır", {"ayar": {"parlaklik": 30}}),
        ("videonun kontrastını biraz azalt", {"ayar": {"kontrast": -15}}),
        ("videoyu otomatik iyileştir", {"ayar": video_duzen.OTO_AYAR}),
        ("videoyu tam ekran yap", {"kadraj": "doldur"}),
        ("videoya sinema tonları filtresi uygula", {"filtre": "sinema"}),
        ("videoya altın saat filtresi uygula", {"filtre": "altin"}),
        ("videoya yana kayma geçişi ekle", {"gecis": "kayma"}),
        ("videoya bulanık geçiş koy", {"gecis": "bulanik"}),
        ("videoya bulanık arka plan koy", {"arka": "bulanik"}),
        ("videoya flaşlı geçiş koy", {"gecis": "beyaz"}),
        (
            "klipler arasına dönerek geçiş koy, geçiş süresi 0,7 saniye",
            {"gecis": "donme", "gecis_sn": 0.7},
        ),
        (
            "videoya müziği yavaşça başlat ve yavaşça bitir",
            {"muzik_giris_sn": 2, "muzik_cikis_sn": 3},
        ),
        ("videoyu 24 fps yap", {"kare_hizi": 24}),
        ("vlog şablonuyla video yap", {"sablon": "vlog"}),
        ("neon videosu hazırla", {"sablon": "neon"}),
    ],
)
def test_yeni_sozlu_komutlar(metin, beklenen):
    assert coz(metin) == beklenen


def test_yazi_tipi_ve_kenar():
    a = coz('videoya el yazısı kenarlı gölgeli "Merhaba" yazısı ekle')
    assert a["yazi"] == "Merhaba" and a["yazi_tipi"] == "el"
    assert a["yazi_kenar"] == "siyah" and a["yazi_golge"] is True


@pytest.mark.parametrize(
    "metin", ["klipler arasında ne var?", "geçiş nasıl yapılır?", "parlaklık nedir"]
)
def test_soru_olanlar_istek_degil(metin):
    assert coz(metin) is None


def test_ozet_yeni_satirlar():
    s = ozet(
        {
            "ayar": {"parlaklik": 30, "kontrast": -15},
            "kadraj": "doldur",
            "gecis": "donme",
            "gecis_sn": 0.7,
            "muzik_giris_sn": 2,
            "kare_hizi": 24,
        }
    )
    assert "🎨 Renk ayarı: parlaklık +30, kontrast -15" in s
    assert "🔀 Geçiş: dönerek (0,7 sn)" in s
    assert "🌊 Müzik yumuşak başlayacak" in s
    assert "🎞️ 24 kare/sn" in s
    assert any(x.startswith("✂️ Kadraj") for x in s)


# ------------------------------------------------------------ uygulama


def test_renk_tek_matriste_ve_onizlemede():
    r = _oku("Renk.java")
    assert "static float[] matris(String filtreAdi, float guc, float[] ayar)" in r
    assert "static ColorMatrix androidMatrisi(" in r and "RgbMatrix" in r
    d = _oku("Disari.java")
    assert "Renk.efekt(k.renkMatrisi())" in d
    o = _oku("Onizleyici.java")
    assert "ColorMatrixColorFilter(Renk.androidMatrisi(" in o and "gorunumUygula(" in o


def test_klip_yeni_alanlari_kaydedilir():
    k = _oku("Klip.java")
    for alan in ('"filtreGuc"', '"gecis"', '"kadraj"', '"ayar"'):
        assert k.count(alan) >= 2, alan
    assert "k.ayar = ayar.clone()" in k and "void kadrajSinirla()" in k
    p = _oku("Proje.java")
    for alan in ('"gecisMs"', '"muzikGiris"', '"muzikCikis"', '"kisma"', '"kareHizi"'):
        assert p.count(alan) >= 2, alan
    assert "String gecisSonra(int i)" in p


def test_katman_yazi_tipi_ve_ana_kareler_kaydedilir():
    k = _oku("Katman.java")
    for alan in ('"font"', '"kenar"', '"golge"', '"aci"', '"anaKareler"'):
        assert k.count(alan) >= 2, alan
    assert "float[] durum(long yerelMs)" in k and "void anaKareEkle(long ms)" in k


def test_yazi_cizer_disa_aktarma_ve_onizlemede_ayni():
    y = _oku("YaziCizer.java")
    assert "Paint.Style.STROKE" in y and "setShadowLayer" in y and "Typeface.create(" in y
    d = _oku("Disari.java")
    assert "YaziCizer.ciz(" in d and "setRotationDegrees(" in d and "y.durum(" in d
    ana = _oku("AnaEkran.java")
    assert "YaziCizer.ciz(y, y.metin.trim(), piksel)" in ana
    assert "private void anaKareBolumu(" in ana and "◆ Bu ana ekle" in ana


def test_gecisler_klip_basina_ve_sureli():
    d = _oku("Disari.java")
    assert "p.gecisSonra(i - 1)" in d and "p.gecisSonra(i)" in d and "gecisUs" in d
    e = _oku("Efektler.java")
    assert (
        "static List<Effect> gecis(String girisAd, String cikisAd, long sureUs, long gecisUs)" in e
    )
    assert "configure(int en, int boy)" in e  # dönme kareyi çarpıtmasın
    ana = _oku("AnaEkran.java")
    assert "private void gecisPaneli()" in ana and "gecisSinir" in ana


def test_muzik_yumusak_ve_kisma():
    d = _oku("Disari.java")
    assert "class SesZarfi implements GainProvider" in d
    assert "static float muzikZarfi(" in d and "kismaAraliklari(" in d
    assert "FrameDropEffect.createDefaultFrameDropEffect(p.kareHizi)" in d
    ana = _oku("AnaEkran.java")
    assert "Yumuşak başla" in ana and "Konuşurken müziği kıs" in ana


def test_disa_aktarma_secenekleri_ve_yinele():
    ana = _oku("AnaEkran.java")
    assert "setRequestedVideoEncoderSettings(" in ana and "static int bitHizi(" in ana
    assert '"Kare hızı"' in ana and "tahminiMb()" in ana
    assert "private void yinele()" in ana and "yinelenecek.push(" in ana
    for ikon in ("ic_ayarla", "ic_kadraj", "ic_yinele"):
        assert (VIDEO / f"src/main/res/drawable/{ikon}.xml").exists(), ikon
    for arac in ("ayarla", "kadraj"):
        assert f'"{arac}")' in ana, arac


def test_java_birim_testleri_var():
    t = VIDEO / "src/test/java/tech/yildiz/boru/video/RenkVeAnaKareTest.java"
    metin = t.read_text(encoding="utf-8")
    assert metin.count("@Test") >= 6


def test_surum():
    g = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    surum = re.search(r'videoSurum = "(\d+)\.(\d+)', g)
    assert (int(surum.group(1)), int(surum.group(2))) >= (0, 6)
    a = (KOK / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    assert int(re.search(r"androidBuild = (\d+)", a).group(1)) >= 40
