"""🏷️ Yunex Teknoloji markası ve 🎬 BÖRÜ Video 0.3.0 (katmanlar, ses, fotoğraf, projeler)."""

import base64
import re
from pathlib import Path

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, cloud, video_duzen
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.video_duzen import coz, ozet
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

KOK = Path(__file__).resolve().parents[3]
V = KOK / "android/video/src/main"
JAVA = V / "java/tech/yildiz/boru/video"
H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


# ------------------------------------------------------------ marka


def test_marka_kimlik_cevabi(tmp_path):
    p = Personality(tmp_path / "p.json")
    assert "Yunex Teknoloji" in p.identity()
    assert "YILDIZTECH" not in p.identity()
    assert "Yunex Teknoloji" in cloud.SYSTEM_PROMPT
    assert "Geleceği geliştiriyoruz" in cloud.SYSTEM_PROMPT


def test_marka_gorunen_yerlerde():
    assert "Yunex Teknoloji" in SOHBET_HTML and "Geleceği geliştiriyoruz" in SOHBET_HTML
    for dosya in ("docs/GIZLILIK.md", "docs/play-magaza/MAGAZA_BILGILERI.md", "README.md"):
        metin = (KOK / dosya).read_text(encoding="utf-8")
        assert "Yunex Teknoloji" in metin, dosya
    assert "Geliştirici: YILDIZTECH" not in (KOK / "docs/GIZLILIK.md").read_text(encoding="utf-8")
    assert "Geleceği geliştiriyoruz" in _oku("AnaEkran.java")
    # ürün adları aynı kalır
    assert "BÖRÜ AI" in SOHBET_HTML


def test_kullaniciya_gorunen_kodda_eski_ad_yok():
    for p in (KOK / "server/ai").rglob("*.py"):
        if "tests" in p.parts:
            continue
        assert "YILDIZTECH" not in p.read_text(encoding="utf-8"), p


# ------------------------------------------------------------ sözle düzenleme


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("fotoğraflarımdan video yap", {"slayt": True}),
        (
            "bu resimlerle slayt gösterisi hazırla, her fotoğraf 2 saniye olsun",
            {"slayt": True, "foto_sn": 2.0},
        ),
        ("videonun sesini %50 yap", {"ses": 50}),
        ("videonun sesini yüzde 120 yap", {"ses": 120}),
        ("videonun sesini kıs", {"ses": 50}),
        ("videonun sesini artır", {"ses": 150}),
        ("videonun sesini kapat", {"sessiz": True}),
        ("videoya müzik ekle, müziğin sesini %30 yap", {"muzik_ses": 30}),
        (
            'videoya sarı yazıyla "Doğum günün kutlu olsun" ekle',
            {"yazi": "Doğum günün kutlu olsun", "yazi_renk": "sari", "yazi_konum": "alt"},
        ),
    ],
)
def test_yeni_ayarlar(metin, beklenen):
    assert coz(metin) == beklenen


@pytest.mark.parametrize(
    "metin", ["fotoğraftan video nasıl yapılır?", "slayt gösterisi hazırlamak zor mu?"]
)
def test_soru_slayt_degil(metin):
    assert coz(metin) is None


def test_ozet_yeni_satirlar():
    s = ozet({"slayt": True, "foto_sn": 2.5, "ses": 50, "muzik_ses": 30})
    assert "🖼️ Fotoğraflardan video (her fotoğraf 2,5 sn)" in s
    assert "🔊 Ses seviyesi %50" in s and "🎵 Müzik sesi %30" in s
    s = ozet({"yazi": "A", "yazi_konum": "alt", "yazi_renk": "sari"})
    assert "🔤 Yazı (altta, sarı): A" in s


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    cagrilar = []

    def sahte_bulut(*a, **k):
        cagrilar.append(a)
        return "bulut"

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), cagrilar


def test_slayt_sohbetten(ortam):
    c, cagrilar = ortam
    j = c.post(
        "/ask", json={"text": "fotoğraflarımdan video yap", "sohbet": None}, headers=H
    ).get_json()
    assert j["video_duzen"] == {"slayt": True}
    assert "Fotoğraflarını seç" in j["reply"]
    assert cagrilar == []


# ------------------------------------------------------------ BÖRÜ Video 0.3.0


def test_uygulama_yeni_anahtarlari_karsilar():
    ana = _oku("AnaEkran.java")
    for anahtar in ("slayt", "ses", "foto_sn", "yazi_renk", "muzik_ses"):
        assert f'"{anahtar}"' in ana, anahtar
    katman = _oku("Katman.java")
    kimlikler = re.search(r"String\[\] kimlik = \{([^}]*)\}", katman).group(1)
    assert set(re.findall(r'"(\w+)"', kimlikler)) == set(video_duzen.YAZI_RENKLERI)


def test_katmanlar_ses_ve_fotograf_disa_aktarimda():
    d = _oku("Disari.java")
    assert "GainProcessor" in d  # ses seviyesi
    assert "setImageDurationMs" in d and "setFrameRate" in d  # fotoğraf klipleri
    assert "for (Katman y : k.katmanlar)" in d  # birden çok yazı/çıkartma
    assert "p.muzikSes" in d


def test_projeler_kendiliginden_kaydedilir():
    t = _oku("Taslaklar.java")
    assert "getFilesDir()" in t  # uygulamanın özel alanı, internet yok
    ana = _oku("AnaEkran.java")
    assert "postDelayed(otomatikKayit" in ana and "kaydetSessiz();" in ana
    assert "takePersistableUriPermission" in ana  # proje yeniden açılınca dosyalar okunabilsin
    k = _oku("Klip.java")
    for alan in ('"katmanlar"', '"ses"', '"resim"'):
        assert alan in k


def test_simgeler_var():
    for ad in ("ic_cikartma", "ic_resim", "ic_proje"):
        assert (V / f"res/drawable/{ad}.xml").exists()
        assert f"R.drawable.{ad}" in _oku("AnaEkran.java")


def test_internet_izni_hala_yok():
    assert "INTERNET" not in (V / "AndroidManifest.xml").read_text(encoding="utf-8")


def test_yazi_her_zaman_kaydirilir():
    ana = _oku("AnaEkran.java")
    assert "if (panelAcik || basit) t.setOnTouchListener(new Surukle(" in ana
    assert "aracGoster(panel);" in ana  # dokununca yazı/çıkartma paneli açılır
    assert "ACTION_MOVE" in ana


def test_ses_kapatinca_basit_onizlemede_de_susar():
    o = _oku("Onizleyici.java")
    assert "private void sesiUygula()" in o
    # ses ayarı değişince (guncelle) hazır oynatıcıya da uygulanır
    guncelle = o[o.index("void guncelle(Proje p") :]
    assert "sesiUygula();" in guncelle


def test_ses_ekle_cihazdan_ve_internetten():
    ana = _oku("AnaEkran.java")
    assert "📱 Cihazdan" in ana and "🌐 İnternetten" in ana
    assert "https://pixabay.com/music/" in ana and "https://freesound.org/" in ana
    # uygulamanın kendisi internete çıkmaz: adres tarayıcıda açılır
    assert "new Intent(Intent.ACTION_VIEW, Uri.parse(adresler[w]))" in ana
    assert "INTERNET" not in (V / "AndroidManifest.xml").read_text(encoding="utf-8")
