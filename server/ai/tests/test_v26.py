"""‹ 1/2 › Cevap sürümleri, ✍️ alıntıla ve sor, 🔍 sohbette bul (sayfa)."""

import base64
import sqlite3
from contextlib import closing

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, yedek
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.hatirlatici import HatirlaticiDeposu
from server.ai.core.kisisel_hafiza import KisiselHafiza
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def test_surum_deposu(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    sid = sd.olustur(1, "a")
    q1, a1 = sd.ekle(sid, "Sen", "soru"), sd.ekle(sid, "BÖRÜ", "cevap1")
    q2, _ = sd.ekle(sid, "Sen", "sonraki"), sd.ekle(sid, "BÖRÜ", "c2")
    assert sd.yeniden_hazirla(sid, a1, "başka soru") is None  # soru eşleşmeli
    assert sd.yeniden_hazirla(sid, q2, "soru") is None  # cevap değil
    assert sd.yeniden_hazirla(sid + 1, a1, "soru") is None
    assert len(sd.mesajlar(sid)) == 4  # hiçbir şey silinmedi
    assert sd.yeniden_hazirla(sid, a1, "soru") == q1
    assert [m["id"] for m in sd.mesajlar(sid)] == [q1, a1]  # sonrası silindi
    assert sd.gecmis(sid, oncesi=q1) == [] and len(sd.gecmis(sid)) == 2
    assert sd.surum_ekle(a1, "cevap2") == (["cevap1", "cevap2"], 1)
    m = sd.mesajlar(sid)[1]
    assert m["metin"] == "cevap2" and m["surumler"] == ["cevap1", "cevap2"] and m["surum"] == 1
    assert "surumler" not in sd.mesajlar(sid)[0]
    assert sd.surum_sec(a1, 2, 0) is None  # başka cihaz
    assert sd.surum_sec(a1, 1, 5) is None and sd.surum_sec(a1, 1, -1) is None
    assert sd.surum_sec(q1, 1, 0) is None
    assert sd.surum_sec(a1, 1, 0) == "cevap1"
    assert sd.gecmis(sid)[-1] == ("BÖRÜ", "cevap1")  # geçmiş seçilen sürümle devam eder
    # gösterilen eski sürümken yeniden üretilirse yeni sürüm sona eklenir
    assert sd.surum_ekle(a1, "cevap3") == (["cevap1", "cevap2", "cevap3"], 2)
    for i in range(12):
        sd.surum_ekle(a1, f"x{i}")
    surumler, _ = sd.surum_ekle(a1, "son")
    assert len(surumler) == sd.AZAMI_SURUM and surumler[-1] == "son"


def test_eski_veritabani_gocu(tmp_path):
    yol = tmp_path / "s.db"
    with closing(sqlite3.connect(yol)) as c, c:
        c.executescript("""
            CREATE TABLE sohbet (id INTEGER PRIMARY KEY, cihaz_id INTEGER, baslik TEXT,
                olusturma TEXT DEFAULT CURRENT_TIMESTAMP, guncelleme TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE mesaj (id INTEGER PRIMARY KEY, sohbet_id INTEGER, rol TEXT, metin TEXT,
                ts TEXT DEFAULT CURRENT_TIMESTAMP);
            INSERT INTO sohbet (id, cihaz_id, baslik) VALUES (1, 1, 'eski');
            INSERT INTO mesaj (sohbet_id, rol, metin) VALUES (1, 'BÖRÜ', 'merhaba');
        """)
    sd = SohbetDeposu(yol)
    m = sd.mesajlar(1)[0]
    assert m["metin"] == "merhaba" and m["yildiz"] == 0 and "surumler" not in m


def test_yedekte_surumler(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    sid = sd.olustur(1, "a")
    sd.ekle(sid, "Sen", "soru")
    a = sd.ekle(sid, "BÖRÜ", "bir")
    sd.surum_ekle(a, "iki")
    sd.surum_sec(a, 1, 0)
    kh, hd = KisiselHafiza(tmp_path / "k.db"), HatirlaticiDeposu(tmp_path / "h.db")
    veri = yedek.disa_aktar(1, sd, kh, hd)
    m = veri["sohbetler"][0]["mesajlar"][1]
    assert m["surumler"] == ["bir", "iki"] and m["surum"] == 0
    # bozuk sürüm bilgisi güvenle düzeltilir
    veri["sohbetler"][0]["mesajlar"][1]["surum"] = 99
    veri["sohbetler"][0]["mesajlar"][0]["surumler"] = ["kullanıcıya sürüm olmaz", "x"]
    yeni = SohbetDeposu(tmp_path / "y.db")
    yedek.ice_aktar(5, veri, yeni, kh, hd)
    mesajlar = yeni.mesajlar(yeni.liste(5)[0]["id"])
    assert "surumler" not in mesajlar[0]
    assert mesajlar[1]["surum"] == 1 and mesajlar[1]["metin"] == "iki"


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    gorulen = []
    sayac = {"n": 0}

    def sahte_bulut(history, facts=None, **k):
        sayac["n"] += 1
        gorulen.append(list(history))
        return f"Cevap {sayac['n']}", ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), gorulen


def test_yeniden_uret_surum_ekler(ortam):
    c, gorulen = ortam
    soru = "kuantum dolanıklığı nedir"
    j = c.post("/ask", json={"text": soru, "sohbet": None}, headers=H).get_json()
    sid, qid, aid = j["sohbet"], j["soru_id"], j["cevap_id"]
    c.post("/ask", json={"text": "peki ya ışınlanma nedir", "sohbet": sid}, headers=H)
    j = c.post("/ask/akis", json={"text": soru, "sohbet": sid, "yeniden": aid}, headers=H).get_data(
        as_text=True
    )
    assert '"surumler"' in j and '"surum": 1' in j
    # model eski cevabı ve sonraki mesajları görmedi
    metinler = [m for _, m in gorulen[-1]]
    assert metinler.count(soru) == 1 and "Cevap 1" not in str(metinler)
    assert not any("ışınlanma" in m for m in metinler)
    mesajlar = c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["mesajlar"]
    assert [m["id"] for m in mesajlar] == [qid, aid]
    assert len(mesajlar[1]["surumler"]) == 2 and mesajlar[1]["surum"] == 1
    # sürüm seç
    r = c.patch(f"/v1/mesajlar/{aid}", json={"surum": 0}, headers=H)
    assert r.status_code == 200 and r.get_json()["metin"].startswith("Cevap 1")
    assert c.patch(f"/v1/mesajlar/{aid}", json={"surum": 7}, headers=H).status_code == 404
    assert c.patch(f"/v1/mesajlar/{aid}", json={"surum": "1"}, headers=H).status_code == 400
    assert c.patch(f"/v1/mesajlar/{aid}", json={"surum": True}, headers=H).status_code == 400
    # takip sorusu seçilen sürümü görür
    c.post("/ask", json={"text": "biraz daha anlat bana", "sohbet": sid}, headers=H)
    assert any(m.startswith("Cevap 1") for _, m in gorulen[-1])


def test_yeniden_uret_hatalari(ortam):
    c, _ = ortam
    j = c.post("/ask", json={"text": "kuantum nedir ki", "sohbet": None}, headers=H).get_json()
    sid, aid = j["sohbet"], j["cevap_id"]
    r = c.post("/ask", json={"text": "başka soru", "sohbet": sid, "yeniden": aid}, headers=H)
    assert r.status_code == 409
    r = c.post("/ask", json={"text": "kuantum nedir ki", "sohbet": None, "yeniden": aid}, headers=H)
    assert r.status_code == 400
    r = c.post("/ask", json={"text": "kuantum nedir ki", "yeniden": aid}, headers=H)
    assert r.status_code == 400
    r = c.post("/ask", json={"text": "kuantum nedir ki", "sohbet": sid, "yeniden": "x"}, headers=H)
    assert r.status_code == 400
    assert len(SohbetDeposu().mesajlar(sid)) == 2  # hatalı istekler hiçbir şey silmedi


def test_sayfa_yeni_ozellikler():
    for parca in (
        "surumGezgini",
        "yeniden: secenek && secenek.yeniden",
        "alintiliMetin",
        "alinti-serit",
        "kullaniciMetni",
        "bul-cubugu",
        "CSS.highlights",
        "🔍 Sohbette bul",
    ):
        assert parca in SOHBET_HTML, parca
