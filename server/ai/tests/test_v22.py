"""⭐ Kaydedilen cevaplar, tema ve okuma hızı (sayfa)."""

import base64

import pytest

from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def test_yildizla_ve_listele(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    s1, s2 = sd.olustur(1, "Kuantum"), sd.olustur(2, "Başka cihaz")
    sd.ekle(s1, "Sen", "kuantum nedir")
    c1 = sd.ekle(s1, "BÖRÜ", "Bir fizik dalı.")
    sd.ekle(s1, "Sen", "örnek ver")
    c2 = sd.ekle(s1, "BÖRÜ", "Dolanıklık.")
    soru_id = sd.mesajlar(s1)[0]["id"]
    baska = sd.ekle(s2, "BÖRÜ", "gizli")
    assert sd.yildizla(c1, 1, True) and sd.yildizla(c2, 1, True)
    assert not sd.yildizla(soru_id, 1, True)  # kullanıcı mesajı kaydedilmez
    assert not sd.yildizla(baska, 1, True)  # başka cihazın cevabı
    assert not sd.yildizla(9999, 1, True)
    liste = sd.yildizlilar(1)
    assert [k["id"] for k in liste] == [c2, c1]
    assert liste[0]["soru"] == "örnek ver" and liste[1]["soru"] == "kuantum nedir"
    assert liste[0]["baslik"] == "Kuantum"
    assert [m["yildiz"] for m in sd.mesajlar(s1)] == [0, 1, 0, 1]
    assert sd.yildizla(c1, 1, False) and [k["id"] for k in sd.yildizlilar(1)] == [c2]
    assert sd.yildizlilar(2) == []
    sd.sil(s1)
    assert sd.yildizlilar(1) == []


def test_eski_veritabani_tasinir(tmp_path):
    import sqlite3
    from contextlib import closing

    yol = tmp_path / "eski.db"
    with closing(sqlite3.connect(yol)) as c, c:
        c.executescript(
            "CREATE TABLE sohbet (id INTEGER PRIMARY KEY, cihaz_id INTEGER, baslik TEXT NOT NULL "
            "DEFAULT 'x', olusturma TEXT DEFAULT CURRENT_TIMESTAMP, guncelleme TEXT DEFAULT "
            "CURRENT_TIMESTAMP);"
            "CREATE TABLE mesaj (id INTEGER PRIMARY KEY, sohbet_id INTEGER, rol TEXT, metin TEXT,"
            " ts TEXT DEFAULT CURRENT_TIMESTAMP);"
            "INSERT INTO sohbet (id, cihaz_id) VALUES (1, 1);"
            "INSERT INTO mesaj (sohbet_id, rol, metin) VALUES (1, 'BÖRÜ', 'eski cevap');"
        )
    sd = SohbetDeposu(yol)
    assert sd.mesajlar(1)[0]["yildiz"] == 0 and sd.yildizla(1, 1, True)


@pytest.fixture
def istemci(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client()


def test_kaydedilenler_uclari(istemci):
    r = istemci.post("/ask", json={"text": "merhaba", "sohbet": None}, headers=H).get_json()
    cevap = r["cevap_id"]
    assert istemci.patch(f"/v1/mesajlar/{cevap}", json={"yildiz": True}, headers=H).get_json() == {
        "yildiz": True
    }
    liste = istemci.get("/v1/kaydedilenler", headers=H).get_json()["kaydedilenler"]
    assert [k["id"] for k in liste] == [cevap] and liste[0]["soru"] == "merhaba"
    assert istemci.patch(f"/v1/mesajlar/{cevap}", json={"yildiz": 1}, headers=H).status_code == 400
    assert (
        istemci.patch(f"/v1/mesajlar/{r['soru_id']}", json={"yildiz": True}, headers=H).status_code
        == 404
    )
    assert (
        istemci.patch(f"/v1/mesajlar/{cevap}", json={"yildiz": False}, headers=H).status_code == 200
    )
    assert istemci.get("/v1/kaydedilenler", headers=H).get_json() == {"kaydedilenler": []}
    assert istemci.get("/v1/kaydedilenler").status_code == 401
    mesajlar = istemci.get(f"/v1/sohbetler/{r['sohbet']}", headers=H).get_json()["mesajlar"]
    assert all("yildiz" in m for m in mesajlar)


def test_sayfada_tema_hiz_ve_kaydedilenler(istemci):
    html = istemci.get("/", headers=H).get_data(as_text=True)
    assert 'id="tema"' in html and "html.acik" in html and "prefers-color-scheme" in html
    assert 'id="ses-hizi"' in html and "konusmaHizi" in html
    assert 'id="kaydedilenler-ac"' in html and "/v1/kaydedilenler" in html
    assert "Son cevabını daha kısa ve öz yaz." in html
