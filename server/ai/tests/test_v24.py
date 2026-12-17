"""📁 Projeler, yedekte projeler, uygulama kilidi ve tarih ayracı (sayfa)."""

import base64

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

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def test_proje_deposu(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    p = sd.proje_olustur(1, "  Ödevler  ", "Adım adım çöz")
    assert p == {"id": p["id"], "ad": "Ödevler", "talimat": "Adım adım çöz", "adet": 0}
    with pytest.raises(ValueError, match="zaten"):
        sd.proje_olustur(1, "ÖDEVLER")
    with pytest.raises(ValueError, match="boş"):
        sd.proje_olustur(1, "   ")
    assert sd.proje_olustur(2, "Ödevler")["id"] != p["id"]  # başka cihaz ayrı
    s1, s2 = sd.olustur(1, "a"), sd.olustur(1, "b")
    assert sd.projeye_tasi(s1, 1, p["id"])
    assert not sd.projeye_tasi(s1, 2, p["id"])  # başka cihaz taşıyamaz
    assert not sd.projeye_tasi(s2, 1, 9999)
    assert [s["id"] for s in sd.liste(1, proje_id=p["id"])] == [s1]
    assert len(sd.liste(1)) == 2 and sd.liste(1)[-1]["proje_id"] == p["id"]
    assert sd.projeler(1)[0]["adet"] == 1
    assert sd.sohbet_projesi(s1)["talimat"] == "Adım adım çöz" and sd.sohbet_projesi(s2) is None
    q = sd.proje_olustur(1, "İş")
    with pytest.raises(ValueError, match="zaten"):
        sd.proje_guncelle(1, q["id"], "ödevler", "")
    assert sd.proje_guncelle(1, p["id"], "Ödev", "x" * 3000)
    assert len(sd.proje(1, p["id"])["talimat"]) == sd.AZAMI_PROJE_TALIMAT
    assert not sd.proje_guncelle(2, p["id"], "Başka", "")
    assert not sd.proje_sil(2, p["id"])
    assert sd.proje_sil(1, p["id"]) and sd.sohbet_projesi(s1) is None
    assert sd.liste(1)[-1]["proje_id"] is None and sd.projeye_tasi(s1, 1, None)


def test_proje_siniri(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    for i in range(sd.AZAMI_PROJE):
        sd.proje_olustur(1, f"p{i}")
    with pytest.raises(ValueError, match="En çok"):
        sd.proje_olustur(1, "fazla")


def test_yedekte_projeler(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    p = sd.proje_olustur(1, "Ödevler", "Fizik")
    sid = sd.olustur(1, "Soru")
    sd.ekle(sid, "Sen", "x")
    sd.projeye_tasi(sid, 1, p["id"])
    kh, hd = KisiselHafiza(tmp_path / "k.db"), HatirlaticiDeposu(tmp_path / "h.db")
    veri = yedek.disa_aktar(1, sd, kh, hd)
    assert veri["projeler"] == [{"ad": "Ödevler", "talimat": "Fizik"}]
    assert veri["sohbetler"][0]["proje"] == "Ödevler"
    yeni = SohbetDeposu(tmp_path / "y.db")
    yeni.proje_olustur(5, "İş")
    veri["projeler"] += [{"ad": "İş"}, {"ad": 3}, "bozuk", {"ad": " "}]
    yedek.ice_aktar(5, veri, yeni, kh, hd)
    assert sorted(p["ad"] for p in yeni.projeler(5)) == ["Ödevler", "İş"]
    assert yeni.sohbet_projesi(yeni.liste(5)[0]["id"])["talimat"] == "Fizik"


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    sistemler = []

    def sahte_bulut(history, facts=None, system=None, **k):
        sistemler.append(system or "")
        return "Bulut cevabı", ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), sistemler


def test_proje_uclari_ve_istem(ortam):
    c, sistemler = ortam
    r = c.post("/v1/projeler", json={"ad": "Ödevler", "talimat": "Fizik ödevi"}, headers=H)
    assert r.status_code == 201
    pid = r.get_json()["id"]
    assert c.post("/v1/projeler", json={"ad": "ödevler"}, headers=H).status_code == 400
    assert c.get("/v1/projeler", headers=H).get_json()["projeler"][0]["ad"] == "Ödevler"
    # projede yeni sohbet: talimat ilk mesajda istemde
    r = c.post(
        "/ask", json={"text": "kuantum dolanıklığı nedir", "sohbet": None, "proje": pid}, headers=H
    )
    sid = r.get_json()["sohbet"]
    assert "PROJE TALİMATI" in sistemler[-1] and "Fizik ödevi" in sistemler[-1]
    assert c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["proje"]["ad"] == "Ödevler"
    assert [
        s["id"] for s in c.get(f"/v1/sohbetler?proje={pid}", headers=H).get_json()["sohbetler"]
    ] == [sid]
    # projesiz sohbet: talimat yok
    r = c.post("/ask", json={"text": "kuantum dolanıklığı nedir", "sohbet": None}, headers=H)
    sid2 = r.get_json()["sohbet"]
    assert "PROJE" not in sistemler[-1]
    # olmayan proje yok sayılır
    r = c.post(
        "/ask", json={"text": "kuantum dolanıklığı nedir", "sohbet": None, "proje": 999}, headers=H
    )
    assert c.get(f"/v1/sohbetler/{r.get_json()['sohbet']}", headers=H).get_json()["proje"] is None
    # taşı / çıkar
    assert c.patch(f"/v1/sohbetler/{sid2}", json={"proje": pid}, headers=H).get_json() == {
        "proje": pid
    }
    assert c.patch(f"/v1/sohbetler/{sid2}", json={"proje": "x"}, headers=H).status_code == 400
    assert c.patch(f"/v1/sohbetler/{sid2}", json={"proje": 999}, headers=H).status_code == 404
    assert c.patch(f"/v1/sohbetler/{sid2}", json={"proje": None}, headers=H).get_json() == {
        "proje": None
    }
    # düzenle / sil
    r = c.patch(f"/v1/projeler/{pid}", json={"ad": "Ödev", "talimat": "Kimya"}, headers=H)
    assert r.get_json()["talimat"] == "Kimya"
    assert c.patch(f"/v1/projeler/{pid}", json={"ad": ""}, headers=H).status_code == 400
    assert c.patch("/v1/projeler/999", json={"ad": "a"}, headers=H).status_code == 404
    assert c.delete(f"/v1/projeler/{pid}", headers=H).get_json() == {"tamam": True}
    assert c.delete(f"/v1/projeler/{pid}", headers=H).status_code == 404
    c.post("/ask", json={"text": "kuantum dolanıklığı nedir", "sohbet": sid}, headers=H)
    assert "PROJE" not in sistemler[-1]
    assert c.get("/v1/projeler").status_code == 401


def test_sayfada_proje_kilit_tarih(ortam):
    c, _ = ortam
    html = c.get("/", headers=H).get_data(as_text=True)
    assert 'id="proje-seridi"' in html and 'id="proje-pencere"' in html and "/v1/projeler" in html
    assert 'id="kilit-ayar"' in html and "kilitAyarla" in html
    assert "function gunYaz" in html and "tarih-ayrac" in html
