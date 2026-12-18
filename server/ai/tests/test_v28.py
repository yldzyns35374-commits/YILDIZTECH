"""🤖 Asistanlar: hazır ve özel asistanlar, sohbete bağlama, istem, yedek, sayfa."""

import base64

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import asistan, boru_brain, yedek
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.hatirlatici import HatirlaticiDeposu
from server.ai.core.kisisel_hafiza import KisiselHafiza
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def test_hazir_asistanlar_gecerli():
    kimlikler = [a["kimlik"] for a in asistan.HAZIR]
    assert len(kimlikler) == len(set(kimlikler)) >= 6
    for a in asistan.HAZIR:
        assert a["kimlik"].startswith("h:") and a["ad"] and a["emoji"] and a["talimat"]
        assert 1 <= len(a["oneriler"]) <= asistan.AZAMI_ONERI
        assert all(len(o) <= 100 for o in a["oneriler"])
    assert asistan.hazir("h:kod")["ad"] == "Kod yardımcısı" and asistan.hazir("h:yok") is None
    metin = asistan.talimat_metni(asistan.hazir("h:sef"))
    assert "Şef" in metin and "güvenlik kurallarını" in metin
    assert asistan.talimat_metni(None) == ""


def test_alanlar():
    ad, emoji, talimat, oneriler = asistan.alanlar(
        "  Fizik   hocam ", "", "Fizik anlat", ["a", "a", "", "b" * 200, "c", "d", "e"]
    )
    assert (ad, emoji, talimat) == ("Fizik hocam", "🤖", "Fizik anlat")
    assert oneriler == ["a", "b" * 100, "c", "d"]
    with pytest.raises(ValueError, match="adı"):
        asistan.alanlar(" ", "x", "t", [])
    with pytest.raises(ValueError, match="talimat"):
        asistan.alanlar("Ad", "x", "  ", [])
    assert asistan.alanlar("A", "🧪 🔬", "t", "bozuk")[1:] == ("🧪🔬", "t", [])


def test_ozel_asistan_deposu(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    a = sd.asistan_olustur(1, "Fizik", "🔬", "Fizik öğret", ["Newton yasaları"])
    assert a["kimlik"] == f"o:{a['id']}" and a["oneriler"] == ["Newton yasaları"]
    with pytest.raises(ValueError, match="zaten"):
        sd.asistan_olustur(1, "FİZİK", "", "x", [])
    assert sd.asistan_bul(2, a["kimlik"]) is None  # başka cihaz
    assert sd.asistan_bul(1, "o:abc") is None and sd.asistan_bul(1, 5) is None
    b = sd.asistan_olustur(1, "Kimya", "", "Kimya öğret", [])
    with pytest.raises(ValueError, match="zaten"):
        sd.asistan_guncelle(1, b["id"], "fizik", "", "x", [])
    assert sd.asistan_guncelle(2, a["id"], "Başka", "", "x", []) is None
    assert sd.asistan_guncelle(1, a["id"], "Fizik 2", "⚛️", "Yeni", ["s"])["ad"] == "Fizik 2"
    sid = sd.olustur(1, "soru")
    assert not sd.sohbete_asistan(sid, 1, "o:9999")
    assert sd.sohbete_asistan(sid, 1, a["kimlik"])
    assert sd.sohbet_asistani(sid)["talimat"] == "Yeni"
    assert sd.liste(1)[0]["asistan"] == a["kimlik"]
    assert sd.asistan_sil(1, a["id"]) and not sd.asistan_sil(1, a["id"])
    assert sd.sohbet_asistani(sid) is None and len(sd.mesajlar(sid)) == 0
    assert sd.sohbete_asistan(sid, 1, "h:kod") and sd.sohbet_asistani(sid)["ad"] == "Kod yardımcısı"
    for i in range(asistan.AZAMI_OZEL - 1):
        sd.asistan_olustur(1, f"A{i}", "", "t", [])
    with pytest.raises(ValueError, match="En çok"):
        sd.asistan_olustur(1, "fazla", "", "t", [])


def test_yedekte_asistanlar(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    a = sd.asistan_olustur(1, "Fizik", "🔬", "Fizik öğret", ["Soru"])
    s1, s2 = sd.olustur(1, "bir"), sd.olustur(1, "iki")
    sd.ekle(s1, "Sen", "x")
    sd.ekle(s2, "Sen", "y")
    sd.sohbete_asistan(s1, 1, a["kimlik"])
    sd.sohbete_asistan(s2, 1, "h:sef")
    kh, hd = KisiselHafiza(tmp_path / "k.db"), HatirlaticiDeposu(tmp_path / "h.db")
    veri = yedek.disa_aktar(1, sd, kh, hd)
    assert veri["asistanlar"] == [
        {"ad": "Fizik", "emoji": "🔬", "talimat": "Fizik öğret", "oneriler": ["Soru"]}
    ]
    assert {s["asistan"] for s in veri["sohbetler"]} == {"ad:Fizik", "h:sef"}
    veri["asistanlar"] += [{"ad": 5}, "bozuk", {"ad": "Boş talimat", "talimat": ""}]
    veri["sohbetler"][0]["asistan"] = "ad:Fizik"
    yeni = SohbetDeposu(tmp_path / "y.db")
    yedek.ice_aktar(7, veri, yeni, kh, hd)
    assert [x["ad"] for x in yeni.asistanlar(7)] == ["Fizik"]
    asistanlar = {s["baslik"]: yeni.sohbet_asistani(s["id"]) for s in yeni.liste(7)}
    assert asistanlar["bir"]["ad"] == "Fizik" and asistanlar["iki"]["ad"] == "Şef"
    # bilinmeyen asistan güvenle yok sayılır
    veri["sohbetler"][0].update(asistan="h:olmayan", olusturma="2020-01-01 00:00:00")
    veri["sohbetler"][1].update(asistan="ad:Yok", olusturma="2020-01-01 00:00:01")
    yedek.ice_aktar(8, veri, yeni, kh, hd)
    assert len(yeni.liste(8)) == 2
    assert all(yeni.sohbet_asistani(s["id"]) is None for s in yeni.liste(8))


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


def test_asistan_uclari_ve_istem(ortam):
    c, sistemler = ortam
    j = c.get("/v1/asistanlar", headers=H).get_json()
    assert len(j["hazir"]) == len(asistan.HAZIR) and j["ozel"] == []
    assert "talimat" not in j["hazir"][0] and j["hazir"][0]["aciklama"]
    r = c.post(
        "/v1/asistanlar",
        json={"ad": "Fizik", "emoji": "🔬", "talimat": "Hep fizikçi gibi konuş", "oneriler": ["x"]},
        headers=H,
    )
    assert r.status_code == 201
    ozel = r.get_json()
    assert (
        c.post("/v1/asistanlar", json={"ad": "fizik", "talimat": "t"}, headers=H).status_code == 400
    )
    # hazır asistanla yeni sohbet
    r = c.post(
        "/ask", json={"text": "kuantum nedir ki", "sohbet": None, "asistan": "h:kod"}, headers=H
    )
    sid = r.get_json()["sohbet"]
    assert "Kod yardımcısı" in sistemler[-1] and "ASİSTAN TALİMATI" in sistemler[-1]
    d = c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()
    assert d["asistan"]["ad"] == "Kod yardımcısı" and "talimat" not in d["asistan"]
    # takip mesajında da talimat var
    c.post("/ask", json={"text": "peki ya bu nedir", "sohbet": sid}, headers=H)
    assert "Kod yardımcısı" in sistemler[-1]
    # özel asistan
    r = c.post(
        "/ask",
        json={"text": "kuantum nedir ki", "sohbet": None, "asistan": ozel["kimlik"]},
        headers=H,
    )
    sid2 = r.get_json()["sohbet"]
    assert "Hep fizikçi gibi konuş" in sistemler[-1]
    # bilinmeyen / başka tür asistan yok sayılır
    c.post("/ask", json={"text": "kuantum nedir ki", "sohbet": None, "asistan": "o:999"}, headers=H)
    assert "ASİSTAN" not in sistemler[-1]
    c.post("/ask", json={"text": "kuantum nedir ki", "sohbet": None, "asistan": 3}, headers=H)
    assert "ASİSTAN" not in sistemler[-1]
    # güncelle / sil
    r = c.patch(
        f"/v1/asistanlar/{ozel['id']}",
        json={"ad": "Fizik", "talimat": "Yeni talimat", "emoji": "⚛️"},
        headers=H,
    )
    assert r.get_json()["emoji"] == "⚛️"
    assert (
        c.patch("/v1/asistanlar/999", json={"ad": "x", "talimat": "y"}, headers=H).status_code
        == 404
    )
    assert c.patch(f"/v1/asistanlar/{ozel['id']}", json={"ad": ""}, headers=H).status_code == 400
    assert c.delete(f"/v1/asistanlar/{ozel['id']}", headers=H).status_code == 200
    assert c.delete(f"/v1/asistanlar/{ozel['id']}", headers=H).status_code == 404
    assert c.get(f"/v1/sohbetler/{sid2}", headers=H).get_json()["asistan"] is None
    # proje + asistan birlikte
    pid = c.post(
        "/v1/projeler", json={"ad": "Ödev", "talimat": "Fizik ödevi"}, headers=H
    ).get_json()["id"]
    c.post(
        "/ask",
        json={"text": "kuantum nedir ki", "sohbet": None, "proje": pid, "asistan": "h:sinav"},
        headers=H,
    )
    assert "Fizik ödevi" in sistemler[-1] and "Sınav koçu" in sistemler[-1]


def test_sayfa_asistanlar():
    for parca in (
        "asistan-seridi",
        "asistan-pencere",
        "/v1/asistanlar",
        "asistanSec",
        "🤖 Asistanlar",
    ):
        assert parca in SOHBET_HTML, parca
