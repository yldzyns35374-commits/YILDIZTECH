"""Telefon sunucu modu: ağ sınırı, sahibin yalnızca yerelden girmesi, Android köprüsü."""

import base64
import importlib.util
import json
import urllib.request
from pathlib import Path

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import config
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

BASIC = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
TAILSCALE = {"REMOTE_ADDR": "100.101.102.103"}
WIFI = {"REMOTE_ADDR": "192.168.1.20"}
KOPRU = Path(__file__).resolve().parents[3] / "android/app/src/main/python/boru_android.py"


@pytest.fixture
def c(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    brain = BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=None,
        personality=Personality(tmp_path / "p.json"),
    )
    monkeypatch.setattr(web, "brain", brain)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    monkeypatch.setattr(web, "uzak_adres", None)
    web._hits.clear()
    web._pair_hits.clear()
    return web.app.test_client()


def test_izinli_aglar_ayristirma(monkeypatch):
    monkeypatch.setenv("BORU_IZINLI_AGLAR", " 127.0.0.0/8, 100.64.0.0/10 ,bozuk,, ::1 ")
    assert [str(a) for a in config.izinli_aglar()] == ["127.0.0.0/8", "100.64.0.0/10", "::1/128"]
    monkeypatch.delenv("BORU_IZINLI_AGLAR")
    assert config.izinli_aglar() == []


def test_ag_siniri(c, monkeypatch):
    monkeypatch.setenv("BORU_IZINLI_AGLAR", "127.0.0.0/8,100.64.0.0/10")
    assert c.get("/health").status_code == 200
    assert c.get("/health", environ_base=TAILSCALE).status_code == 200
    r = c.get("/c", environ_base=WIFI)
    assert r.status_code == 403 and "ağdan" in r.get_json()["hata"]
    assert c.post("/v1/eslestir", json={"kod": "1"}, environ_base=WIFI).status_code == 403
    # Sınır yoksa herkes (eski davranış)
    monkeypatch.delenv("BORU_IZINLI_AGLAR")
    assert c.get("/c", environ_base=WIFI).status_code == 200


def test_sahip_parolasi_uzaktan_gecmez(c, monkeypatch):
    monkeypatch.setenv("BORU_SAHIP_YALNIZ_YEREL", "1")
    assert c.get("/", headers=BASIC).status_code == 200
    assert c.get("/", headers=BASIC, environ_base=TAILSCALE).status_code == 401
    assert c.get("/cihazlar", headers=BASIC, environ_base=TAILSCALE).status_code == 401
    r = c.post("/ask", json={"text": "5 + 3"}, headers=BASIC, environ_base=TAILSCALE)
    assert r.status_code == 401
    # Eşleştirilmiş cihaz uzaktan girer
    kod = web.depo().eslestirme_kodu_olustur()
    tok = c.post("/v1/eslestir", json={"kod": kod}, environ_base=TAILSCALE).get_json()["token"]
    r = c.post(
        "/ask",
        json={"text": "5 + 3"},
        headers={"Authorization": f"Bearer {tok}"},
        environ_base=TAILSCALE,
    )
    assert r.status_code == 200 and "8" in r.get_json()["reply"]
    monkeypatch.setenv("BORU_SAHIP_YALNIZ_YEREL", "0")
    assert c.get("/", headers=BASIC, environ_base=TAILSCALE).status_code == 200


def test_yerel_mi():
    assert web.yerel_mi("127.0.0.1") and web.yerel_mi("::1")
    assert not web.yerel_mi("100.64.0.1") and not web.yerel_mi(None) and not web.yerel_mi("x")


def test_yonetim_sayfasi_uzak_adresi_gosterir(c, monkeypatch):
    html = c.get("/cihazlar", headers=BASIC).get_data(as_text=True)
    assert "const UZAK_ADRES = null" in html
    monkeypatch.setattr(web, "uzak_adres", "http://100.101.102.103:8000")
    html = c.get("/cihazlar", headers=BASIC).get_data(as_text=True)
    assert 'const UZAK_ADRES = "http://100.101.102.103:8000"' in html


def _kopru():
    spec = importlib.util.spec_from_file_location("boru_android_test", KOPRU)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_kopru_uzak_sunucuyu_acar_kapatir(c, monkeypatch):
    kopru = _kopru()
    assert "100.64.0.0/10" in kopru.IZINLI_AGLAR
    assert kopru.sunucu_adresi() == ""
    adres = kopru.sunucu_ac("127.0.0.1", 0)
    try:
        assert adres.startswith("http://127.0.0.1:") and web.uzak_adres == adres
        with urllib.request.urlopen(adres + "/health", timeout=5) as r:
            assert json.load(r) == {"status": "ok"}
        assert kopru.sunucu_ac("127.0.0.1", 0) == adres  # aynı adres: dokunmaz
        assert kopru.sunucu_adresi() == adres
        yeni = kopru.sunucu_ac("127.0.0.2", 0)  # Tailscale IP'si değişti: yeniden açar
        assert yeni.startswith("http://127.0.0.2:") and kopru.sunucu_adresi() == yeni
    finally:
        kopru.sunucu_kapat()
    assert kopru.sunucu_adresi() == "" and web.uzak_adres is None
    kopru.sunucu_kapat()  # kapalıyken sorun çıkarmaz


def test_kopru_groq_anahtari(monkeypatch):
    kopru = _kopru()
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    kopru.set_groq_key("  gsk_x ")
    import os

    assert os.environ["GROQ_API_KEY"] == "gsk_x"
    kopru.set_groq_key("")
    assert "GROQ_API_KEY" not in os.environ
