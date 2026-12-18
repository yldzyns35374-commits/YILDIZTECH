"""🩺 Sistem kontrolü ve 💾 zamanlanmış görevlerin yedeği."""

import base64
import struct
import zlib
from pathlib import Path

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, sistem_kontrol, yedek
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML
from server.ai.vision import gorsel, resim_uret

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
KOK = Path(__file__).resolve().parents[3]


# --- sistem_kontrol modülü ---
def test_kirmizi_png_gecerli():
    url = sistem_kontrol.kirmizi_png(32)
    assert url.startswith("data:image/png;base64,")
    ham = base64.b64decode(url.split(",", 1)[1])
    assert ham[:8] == b"\x89PNG\r\n\x1a\n"
    uzunluk = struct.unpack(">I", ham[8:12])[0]
    assert ham[12:16] == b"IHDR"
    en, boy = struct.unpack(">II", ham[16:24])
    assert (en, boy) == (32, 32)
    crc = struct.unpack(">I", ham[16 + uzunluk : 20 + uzunluk])[0]
    assert crc == zlib.crc32(ham[12 : 16 + uzunluk]) & 0xFFFFFFFF
    assert ham.endswith(b"IEND\xaeB`\x82")


def test_calistir_hatayi_sonuca_cevirir():
    def patla():
        raise RuntimeError("x" * 500)

    s = sistem_kontrol.calistir("sohbet", {"sohbet": patla})
    assert s["ok"] is False and s["ad"] == "sohbet"
    assert s["ayrinti"].startswith("Hata: RuntimeError")
    assert len(s["ayrinti"]) <= 300 and s["sure_ms"] >= 0


def test_calistir_basari():
    s = sistem_kontrol.calistir("web", {"web": lambda: (True, "iyi")})
    assert s == {"ad": "web", "ok": True, "sure_ms": s["sure_ms"], "ayrinti": "iyi"}


# --- /v1/kontrol ---
@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda history, facts=None, **k: ("tamam", ""))
    monkeypatch.setattr(
        boru_brain,
        "web_cevabi",
        lambda history, system=None, timeout=60: ("haber", [{"baslik": "a", "url": "b"}] * 3, ""),
    )
    monkeypatch.setattr(
        gorsel,
        "analiz",
        lambda r, soru, tur, zaman_asimi=60, gecmis=None: gorsel.GorselSonucu("Kırmızı", "", "m"),
    )
    monkeypatch.setattr(
        resim_uret,
        "uret",
        lambda tarif, boyut=1024: resim_uret.Resim("data:image/png;base64," + "A" * 4096, tarif),
    )
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), b


def kontrol(c, ad):
    r = c.post("/v1/kontrol", json={"ad": ad}, headers=H)
    return r.status_code, r.get_json()


@pytest.mark.parametrize(
    "ad,parca",
    [
        ("sohbet", "Groq cevap verdi"),
        ("web", "3 kaynak"),
        ("gorsel", "Kırmızı"),
        ("resim", "Resim çizildi"),
    ],
)
def test_kontroller_basarili(ortam, ad, parca):
    c, _ = ortam
    kod, j = kontrol(c, ad)
    assert kod == 200 and j["ok"] is True and parca in j["ayrinti"], j


def test_bilinmeyen_kontrol_400(ortam):
    c, _ = ortam
    assert kontrol(c, "sil")[0] == 400
    assert c.post("/v1/kontrol", json={}, headers=H).status_code == 400


def test_kontrol_girissiz_olmaz(ortam):
    c, _ = ortam
    assert c.post("/v1/kontrol", json={"ad": "sohbet"}).status_code == 401


def test_yerel_modda_bulut_kontrolleri_aciklar(ortam):
    c, b = ortam
    b.mode = "yerel"
    for ad in ("sohbet", "web", "gorsel", "resim"):
        kod, j = kontrol(c, ad)
        assert kod == 200 and j["ok"] is False and "Yerel mod" in j["ayrinti"]


def test_anahtar_yoksa_soyler(ortam, monkeypatch):
    c, _ = ortam
    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.setattr(web.cloud, "get_api_key", lambda: None)
    _, j = kontrol(c, "sohbet")
    assert j["ok"] is False and "anahtar" in j["ayrinti"]


def test_groq_hatasi_gosterilir(ortam, monkeypatch):
    c, _ = ortam
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda history, facts=None, **k: ("", "HTTP 401"))
    _, j = kontrol(c, "sohbet")
    assert j["ok"] is False and "HTTP 401" in j["ayrinti"]


def test_web_kapaliysa(ortam, monkeypatch):
    c, _ = ortam
    monkeypatch.setattr(web.ayarlar, "web_arama", lambda: "kapali")
    assert "kapatılmış" in kontrol(c, "web")[1]["ayrinti"]


def test_resim_hatasi(ortam, monkeypatch):
    c, _ = ortam

    def hata(tarif, boyut=1024):
        raise resim_uret.ResimHatasi("servis meşgul")

    monkeypatch.setattr(resim_uret, "uret", hata)
    j = kontrol(c, "resim")[1]
    assert j["ok"] is False and "servis meşgul" in j["ayrinti"]


def test_beklenmeyen_hata_500_vermez(ortam, monkeypatch):
    c, _ = ortam

    def patla(*a, **k):
        raise OSError("disk")

    monkeypatch.setattr(gorsel, "analiz", patla)
    kod, j = kontrol(c, "gorsel")
    assert kod == 200 and j["ok"] is False and "OSError" in j["ayrinti"]


# --- 💾 görev yedeği ---
def test_gorevler_yedekten_geri_gelir(ortam):
    c, _ = ortam
    for metin in (
        "her sabah 8'de bana günün İngilizce kelimesini gönder",
        "her gün 22'de ilacımı hatırlat",
    ):
        assert c.post("/ask", json={"text": metin, "sohbet": None}, headers=H).get_json()["gorev"]
    gorevler = c.get("/v1/gorevler", headers=H).get_json()["gorevler"]
    ilac = next(g for g in gorevler if g["tur"] == "hatirlat")
    c.patch(f"/v1/gorevler/{ilac['id']}", json={"aktif": False}, headers=H)
    veri = c.get("/v1/yedek", headers=H).get_json()
    assert len(veri["gorevler"]) == 2
    assert set(veri["gorevler"][0]) == {"istem", "tur", "gunler", "saat", "dakika", "aktif"}
    for g in gorevler:
        c.delete(f"/v1/gorevler/{g['id']}", headers=H)
    s = c.post("/v1/yedek", json=veri, headers=H).get_json()
    assert s["gorev"] == 2
    yeni = c.get("/v1/gorevler", headers=H).get_json()["gorevler"]
    assert {(g["tur"], g["aktif"]) for g in yeni} == {("istem", True), ("hatirlat", False)}
    # ikinci yükleme kopya eklemez
    assert c.post("/v1/yedek", json=veri, headers=H).get_json()["gorev"] == 0


def test_eski_yedek_gorevsiz_yuklenir(ortam):
    c, _ = ortam
    veri = c.get("/v1/yedek", headers=H).get_json()
    veri.pop("gorevler", None)
    s = c.post("/v1/yedek", json=veri, headers=H).get_json()
    assert s["gorev"] == 0


@pytest.mark.parametrize(
    "g",
    [
        None,
        "metin",
        {"istem": "", "tur": "istem", "gunler": "0", "saat": 8, "dakika": 0},
        {"istem": "x", "tur": "sil", "gunler": "0", "saat": 8, "dakika": 0},
        {"istem": "x", "tur": "istem", "gunler": "7", "saat": 8, "dakika": 0},
        {"istem": "x", "tur": "istem", "gunler": "00", "saat": 8, "dakika": 0},
        {"istem": "x", "tur": "istem", "gunler": "0", "saat": 24, "dakika": 0},
        {"istem": "x", "tur": "istem", "gunler": "0", "saat": True, "dakika": 0},
        {"istem": "x", "tur": "istem", "gunler": "0", "saat": 8, "dakika": "5"},
    ],
)
def test_bozuk_gorev_atlanir(g):
    assert yedek._gorev(g) is None


def test_gecerli_gorev_duzenlenir():
    c = yedek._gorev(
        {"istem": "  film öner  ", "tur": "istem", "gunler": "40", "saat": 18, "dakika": 5}
    )
    assert (c.istem, c.gunler, c.saat, c.dakika, c.tur) == ("film öner", "04", 18, 5, "istem")


# --- sayfa ve Android ---
def test_sayfada_kontrol_paneli():
    for parca in (
        'id="kontrol-ac"',
        'id="kontrol-paneli"',
        "📋 Sonucu kopyala",
        "/v1/kontrol",
        "sistemDurumu",
        "zamanlanmış görev' : '') + ' eklendi'",
        "gorevleriEsitle();\n        if (s.gorev) gorevBolumu();",
    ):
        assert parca in SOHBET_HTML, parca


def test_android_koprusu():
    java = (KOK / "android/app/src/main/java/tech/yildiz/boru/MainActivity.java").read_text(
        encoding="utf-8"
    )
    for parca in (
        "public String sistemDurumu()",
        "public void bildirimIzni()",
        "public void pilAyari()",
        "areNotificationsEnabled()",
        "isIgnoringBatteryOptimizations(",
        "ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS",
    ):
        assert parca in java, parca
