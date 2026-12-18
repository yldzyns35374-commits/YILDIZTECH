"""BÖRÜ Video 0.13: arka plan silme (telefonda çalışan kişi ayırma ağı)."""

from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet

VIDEO = Path(__file__).resolve().parents[3] / "android/video"
JAVA = VIDEO / "src/main/java/tech/yildiz/boru/video"


@pytest.mark.parametrize(
    "metin, tur",
    [
        ("videonun arka planını sil", "siyah"),
        ("videodaki arka planı kaldır", "siyah"),
        ("videonun arka planını beyaz yap", "beyaz"),
        ("videonun arka planını yeşil yap", "yesil"),
        ("videonun arka planını mavi yap", "mavi"),
        ("videoda kişinin arkasını bulanıklaştır", "bulanik"),
        ("videoyu portre modu yap", "bulanik"),
        ("videoda arka plan silmeyi kapat", "yok"),
    ],
)
def test_arka_sil(metin, tur):
    a = coz(metin)
    assert a == {"arka_sil": tur}
    assert ozet(a)[0].startswith("✂️")


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("videonun arka planını bulanık yap", {"arka": "bulanik"}),  # kenar boşluğu doldurma (eski)
        ("videoya bulanık arka plan koy", {"arka": "bulanik"}),
        ("videoyu dikey yap, arka planı bulanık olsun", {"arka": "bulanik", "oran": "9:16"}),
        ("videodaki arka plan gürültüsünü azalt", {"gurultu": "hafif"}),
    ],
)
def test_eski_arka_plan_komutlari_bozulmadi(metin, beklenen):
    assert coz(metin) == beklenen


def test_model_ve_lisans_uygulamada():
    model = VIDEO / "src/main/assets/kisi_ayir.bnn"
    assert model.read_bytes()[:4] == b"BNN1" and 150_000 < model.stat().st_size < 400_000
    lisans = (VIDEO / "src/main/assets/kisi_ayir_LISANS.txt").read_text(encoding="utf-8")
    assert "Apache License" in lisans and "MediaPipe" in lisans
    assert (VIDEO / "araclar/model_donustur.py").exists()


def test_java_baglantilari():
    d = (JAVA / "Disari.java").read_text(encoding="utf-8")
    assert d.count("ArkaSil.yap(") == 2  # ana klip + üst video
    a = (JAVA / "AnaEkran.java").read_text(encoding="utf-8")
    assert '"arkasil"' in a and 'a.optString("arka_sil")' in a and "arkaSilBolumu(u.arkaSil" in a
    for ad in ("Klip.java", "UstKatman.java"):
        s = (JAVA / ad).read_text(encoding="utf-8")
        assert s.count('"arkaSil"') == 2 and s.count('"arkaResim"') == 2, ad


def test_internet_izni_yok():
    manifest = (VIDEO / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert "android.permission.INTERNET" not in manifest
    gradle = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    assert "mlkit" not in gradle and "tensorflow" not in gradle and "litert" not in gradle
