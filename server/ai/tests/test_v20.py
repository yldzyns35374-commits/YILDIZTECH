"""Devam önerileri, sohbet sabitleme (sunucu tarafı)."""

import base64

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import arka_plan, ayarlar, boru_brain
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


# --- öneri üretimi ---
@pytest.mark.parametrize(
    ("ham", "beklenen"),
    [
        (
            '["Örnek ver", "Daha kısa anlat", "Kaynak var mı?"]',
            ["Örnek ver", "Daha kısa anlat", "Kaynak var mı?"],
        ),
        (
            'Öneriler:\n["  Örnek  ver ", "örnek ver", "x", "Peki ya sonra?"]',
            ["Örnek ver", "Peki ya sonra?"],
        ),
        ('["' + "a" * 90 + '", "Bir", "İki", "Üçüncü", "Dört"]', ["Bir", "İki", "Üçüncü"]),
        ('["- Madde", 5, "*Yıldızlı*"]', ["Madde", "Yıldızlı"]),
        ("[bozuk json", []),
        ('{"a": 1}', []),
        ("", []),
    ],
)
def test_oneriler_ayristirma(monkeypatch, ham, beklenen):
    gelen = {}

    def sahte(sistem, metin, max_tokens):
        gelen.update(sistem=sistem, metin=metin)
        return ham

    monkeypatch.setattr(arka_plan, "_sor", sahte)
    assert arka_plan.oneriler("soru", "cevap") == beklenen
    assert "JSON" in gelen["sistem"] and "SORU: soru" in gelen["metin"]


def test_oneri_ayari(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    assert ayarlar.oneriler() == "acik"
    ayarlar.yaz(oneriler="kapali")
    assert ayarlar.oneriler() == "kapali"
    ayarlar.yaz(oneriler="saçma")
    assert ayarlar.oneriler() == "acik"


# --- sabitleme ---
def test_sabitleme_sirasi_ve_siniri(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    ids = [sd.olustur(1, f"sohbet {i}") for i in range(12)]
    for i in ids:
        sd.ekle(i, "Sen", "merhaba")
    assert sd.sabitle(ids[0], True)
    liste = sd.liste(1)
    assert liste[0]["id"] == ids[0] and liste[0]["sabit"] == 1
    assert sd.ara(1, "merhaba")[0]["id"] == ids[0]
    for i in ids[1:10]:
        assert sd.sabitle(i, True)
    assert not sd.sabitle(ids[10], True)  # en çok 10
    assert sd.sabitle(ids[0], True)  # zaten sabit olan yeniden sabitlenebilir
    assert sd.sabitle(ids[0], False)
    assert sd.sabitle(ids[10], True)
    assert not sd.sabitle(9999, True)
    assert sd.olustur(2) and sd.sabitle(sd.olustur(2), True)  # başka cihazın sınırı ayrı


# --- web ---
@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: ("Bulut cevabı", ""))
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    sorulan = []

    def sahte_oneriler(soru, cevap):
        sorulan.append((soru, cevap))
        return ["Örnek ver", "Daha kısa"]

    monkeypatch.setattr(arka_plan, "oneriler", sahte_oneriler)
    return web.app.test_client(), b, sorulan


def test_oneri_ucu(ortam, monkeypatch):
    c, b, sorulan = ortam
    govde = {"soru": "kuantum nedir", "cevap": "Bir fizik dalı."}
    # testlerde arka plan kapalı (BORU_ARKA_PLAN=kapali): Groq'a gidilmez
    assert c.post("/v1/oneriler", json=govde, headers=H).get_json() == {"oneriler": []}
    monkeypatch.setattr(arka_plan, "acik", lambda: True)
    r = c.post("/v1/oneriler", json=govde, headers=H).get_json()
    assert r == {"oneriler": ["Örnek ver", "Daha kısa"]} and sorulan == [
        ("kuantum nedir", "Bir fizik dalı.")
    ]
    assert c.post("/v1/oneriler", json={"soru": "x"}, headers=H).get_json() == {"oneriler": []}
    ayarlar.yaz(oneriler="kapali")
    assert c.post("/v1/oneriler", json=govde, headers=H).get_json() == {"oneriler": []}
    ayarlar.yaz(oneriler="acik")
    b.mode = "yerel"
    assert c.post("/v1/oneriler", json=govde, headers=H).get_json() == {"oneriler": []}
    assert len(sorulan) == 1
    assert c.post("/v1/oneriler", json=govde).status_code == 401


def test_oneri_ucu_hiz_siniri(ortam, monkeypatch):
    c, *_ = ortam
    monkeypatch.setattr(web, "rate_limited", lambda ip: True)
    r = c.post("/v1/oneriler", json={"soru": "a", "cevap": "b"}, headers=H)
    assert r.status_code == 429 and r.get_json() == {"oneriler": []}


def test_cevapta_oneri_isareti(ortam, monkeypatch):
    c, *_ = ortam
    r = c.post("/ask", json={"text": "kuantum dolanıklığı nedir"}, headers=H).get_json()
    assert "oneri" not in r  # arka plan kapalı
    monkeypatch.setattr(arka_plan, "acik", lambda: True)
    r = c.post("/ask", json={"text": "kuantum dolanıklığı nedir"}, headers=H).get_json()
    assert r["answer"].startswith("Bulut cevabı") and r["oneri"] is True
    r = c.post("/ask", json={"text": "hatırlatıcılarım"}, headers=H).get_json()
    assert "oneri" not in r  # komutlarda öneri yok
    ayarlar.yaz(oneriler="kapali")
    r = c.post("/ask", json={"text": "kuantum dolanıklığı nedir"}, headers=H).get_json()
    assert "oneri" not in r


def test_oneri_ayari_ucu(ortam):
    c, *_ = ortam
    assert c.get("/v1/ayarlar", headers=H).get_json()["oneriler"] == "acik"
    r = c.post("/v1/ayarlar", json={"oneriler": "kapali"}, headers=H)
    assert r.status_code == 200 and r.get_json()["oneriler"] == "kapali"
    assert c.post("/v1/ayarlar", json={"oneriler": "belki"}, headers=H).status_code == 400


def test_sabitleme_ucu(ortam):
    c, *_ = ortam
    r = c.post("/ask", json={"text": "merhaba", "sohbet": None}, headers=H).get_json()
    sid = r["sohbet"]
    yol = f"/v1/sohbetler/{sid}"
    assert c.patch(yol, json={"sabit": True}, headers=H).get_json() == {"sabit": True}
    assert c.get("/v1/sohbetler", headers=H).get_json()["sohbetler"][0]["sabit"] == 1
    assert c.patch(yol, json={"sabit": "evet"}, headers=H).status_code == 400
    assert c.patch(yol, json={"sabit": False}, headers=H).get_json() == {"sabit": False}
    assert c.patch(yol, json={"baslik": "Yeni ad"}, headers=H).get_json() == {"baslik": "Yeni ad"}
    sd = SohbetDeposu()
    for _ in range(sd.AZAMI_SABIT):
        sd.sabitle(sd.olustur(None), True)
    r = c.patch(yol, json={"sabit": True}, headers=H)
    assert r.status_code == 409 and "10" in r.get_json()["hata"]
