"""🎬 Sözle video düzenleme ve BÖRÜ Video bağlantısı."""

import base64
import re
from pathlib import Path

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, video_duzen
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
KOK = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    "metin,beklenen",
    [
        ("videonun ilk 5 saniyesini kes, sesini kapat", {"bas_sn": 5.0, "sessiz": True}),
        ("Videonun İlk 2 Saniyesini Kes", {"bas_sn": 2.0}),
        ("videonun son 3 saniyesini sil", {"sondan_sn": 3.0}),
        ("videonun ilk 10 saniyesini al", {"bas_sn": 0, "son_sn": 10.0}),
        ("videonun son 4 saniyesini bırak", {"son_kalan_sn": 4.0}),
        ("videoyu 10 ile 25. saniye arasını al", {"bas_sn": 10.0, "son_sn": 25.0}),
        ("videoyu 1:30 ile 2:10 saniye arasını al", {"bas_sn": 90, "son_sn": 130}),
        ("videoyu 2 kat hızlandır ve siyah beyaz yap", {"hiz": 2.0, "filtre": "siyah_beyaz"}),
        ("videoyu yavaşlat", {"hiz": 0.5}),
        ("videoyu 3 kat yavaş yap", {"hiz": 0.33}),
        ("videoyu sola döndür", {"dondur": 270}),
        ("videoyu döndür", {"dondur": 90}),
        ("videoyu ters çevir", {"dondur": 180}),
        ("videoyu küçült whatsapp için", {"kalite": 720}),
        ("videoyu 480p yap", {"kalite": 480}),
        ("videoyu kare yap", {"oran": "1:1"}),
        ("videoyu youtube için yatay yap", {"oran": "16:9"}),
        (
            'bu videoyu tiktok için dikey yap, üste "Merhaba dünya" yazısı ekle',
            {"oran": "9:16", "yazi": "Merhaba dünya", "yazi_konum": "ust"},
        ),
        ('videoya "Tatil 2026" yazısı ekle', {"yazi": "Tatil 2026", "yazi_konum": "alt"}),
        ("videoyu eski film gibi soluk yap", {"filtre": "soluk"}),
        ("video düzenle", {}),
        ("BÖRÜ Video'yu aç", {}),
    ],
)
def test_coz(metin, beklenen):
    assert video_duzen.coz(metin) == beklenen


@pytest.mark.parametrize(
    "metin",
    [
        "video nasıl kesilir?",
        "videoyu kesmeli miyim?",
        "bana bir video önerisi yap",
        "videoyu izledim çok güzeldi",
        "dün güzel bir video izledim",
        "videoyu kim çekti",
        "her sabah 8'de bana video öner",
    ],
)
def test_video_istegi_degil(metin):
    assert video_duzen.coz(metin) is None


def test_tirnaktaki_yazi_kurallari_etkilemez():
    a = video_duzen.coz('videoya "sesini kapat 2 kat hızlı" yazısı ekle')
    assert a == {"yazi": "sesini kapat 2 kat hızlı", "yazi_konum": "alt"}


def test_ozet():
    a = video_duzen.coz(
        'videonun ilk 5 saniyesini kes, 1,5 kat hızlandır, sesini kapat, "Selam" yazısı ekle'
    )
    o = video_duzen.ozet(a)
    assert o == [
        "✂️ İlk 5 saniye kesilecek",
        "🔇 Ses kapatılacak",
        "⚡ Hız 1,5x",
        "🔤 Yazı (altta): Selam",
    ]


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    cagrilar = []

    def sahte_bulut(history, facts=None, system=None, **k):
        cagrilar.append(history[-1][1])
        return "bulut", ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), cagrilar


def test_sohbetten_video_ayari(ortam):
    c, cagrilar = ortam
    j = c.post(
        "/ask",
        json={"text": "videonun ilk 5 saniyesini kes, sesini kapat", "sohbet": None},
        headers=H,
    ).get_json()
    assert j["video_duzen"] == {"bas_sn": 5.0, "sessiz": True}
    assert "🎬 BÖRÜ Video'yu açıyorum" in j["reply"] and "İlk 5 saniye kesilecek" in j["reply"]
    assert cagrilar == []  # buluta gitmez


def test_soru_buluta_gider(ortam):
    c, cagrilar = ortam
    j = c.post("/ask", json={"text": "video nasıl kesilir?", "sohbet": None}, headers=H).get_json()
    assert "video_duzen" not in j and cagrilar


def test_sayfa_baglantisi():
    for parca in (
        'id="video-duzenle"',
        "videoOlaylari(son);",
        "window.BoruAndroid.videoDuzenle(JSON.stringify(ayar || {}))",
    ):
        assert parca in SOHBET_HTML, parca


def test_android_koprusu():
    java = (KOK / "android/app/src/main/java/tech/yildiz/boru/MainActivity.java").read_text(
        encoding="utf-8"
    )
    assert "public void videoDuzenle(String ayarJson)" in java
    assert 'VIDEO_PAKETI = "tech.yildiz.boru.video"' in java
    manifest = (KOK / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert '<package android:name="tech.yildiz.boru.video" />' in manifest


def test_boru_video_uygulamasi():
    v = KOK / "android/video/src/main"
    manifest = (v / "AndroidManifest.xml").read_text(encoding="utf-8")
    assert "tech.yildiz.boru.video.DUZENLE" in manifest
    assert "android.permission.INTERNET" not in manifest  # video telefondan çıkmaz
    ana = (v / "java/tech/yildiz/boru/video/AnaEkran.java").read_text(encoding="utf-8")
    # BÖRÜ'nün gönderdiği her ayar anahtarı uygulamada karşılanır
    for anahtar in (
        "bas_sn",
        "son_sn",
        "sondan_sn",
        "son_kalan_sn",
        "sessiz",
        "hiz",
        "dondur",
        "filtre",
        "yazi",
        "yazi_konum",
        "oran",
        "kalite",
    ):
        assert f'"{anahtar}"' in ana, anahtar
    # filtre kimlikleri iki tarafta aynı
    disari = (v / "java/tech/yildiz/boru/video/Disari.java").read_text(encoding="utf-8")
    disari += (v / "java/tech/yildiz/boru/video/Efektler.java").read_text(encoding="utf-8")
    disari += (v / "java/tech/yildiz/boru/video/Renk.java").read_text(encoding="utf-8")
    for f in video_duzen.FILTRELER:
        assert f'case "{f}"' in disari, f
    assert set(
        re.findall(r'"(\d+:\d+)"', (v / "java/tech/yildiz/boru/video/Proje.java").read_text())
    ) >= set(video_duzen.ORAN_ADLARI)
    assert 'include(":video")' in (KOK / "android/settings.gradle.kts").read_text()
