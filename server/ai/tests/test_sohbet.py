"""ChatGPT benzeri deneyim: akan cevap, sohbet geçmişi, daha iyi istem. Ağ taklit edilir."""

import base64
import io
import json

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import cloud
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu, baslik_uret
from server.ai.dil import groq
from server.ai.dil.temel import ModelCevabi
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

BASIC = "Basic " + base64.b64encode(b"sahip:sifre").decode()


# --- sohbet deposu ---
def test_baslik_uret():
    assert baslik_uret("  merhaba   dünya ") == "merhaba dünya"
    assert baslik_uret("") == "Yeni sohbet"
    uzun = baslik_uret("kelime " * 20)
    assert uzun.endswith("…") and len(uzun) <= 49
    assert baslik_uret("x" * 60).startswith("x" * 48)


def test_depo_cihaz_ayrimi_ve_gecmis(tmp_path):
    d = SohbetDeposu(tmp_path / "s.db")
    a = d.olustur(None, "Çay nasıl demlenir?")
    b = d.olustur(7, "Tabletten")
    for i in range(30):
        d.ekle(a, "Sen" if i % 2 == 0 else "BÖRÜ", f"m{i}")
    assert d.sahibi_mi(a, None) and not d.sahibi_mi(a, 7) and d.sahibi_mi(b, 7)
    assert [s["id"] for s in d.liste(None)] == [a] and d.liste(7)[0]["baslik"] == "Tabletten"
    assert d.liste(None)[0]["adet"] == 30
    g = d.gecmis(a, 4)
    assert g == [("Sen", "m26"), ("BÖRÜ", "m27"), ("Sen", "m28"), ("BÖRÜ", "m29")]
    assert len(d.mesajlar(a)) == 30
    with pytest.raises(ValueError):
        d.ekle(a, "sistem", "x")
    d.sil(a)
    assert d.liste(None) == [] and d.mesajlar(a) == []


# --- Groq akışı ---
def _akis_yaniti(satirlar):
    class Yanit(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    return Yanit("".join(s + "\n" for s in satirlar).encode())


def _olay(metin):
    return "data: " + json.dumps({"choices": [{"delta": {"content": metin}}]})


def test_groq_akis_parcalari(monkeypatch):
    giden = {}

    def urlopen(istek, timeout):
        giden.update(json.loads(istek.data))
        return _akis_yaniti(
            [": ping", "", _olay("Mer"), "data: {bozuk", _olay("haba"), _olay(""), "data: [DONE]"]
        )

    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(groq.urllib.request, "urlopen", urlopen)
    gelen = []
    c = groq.GroqModeli().akis([{"role": "user", "content": "selam"}], gelen.append)
    assert c.metin == "Merhaba" and gelen == ["Mer", "haba"] and giden["stream"] is True
    assert giden["max_tokens"] == 2048


def test_groq_akis_iptal_ve_hatalar(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(
        groq.urllib.request, "urlopen", lambda i, timeout: _akis_yaniti([_olay("a"), _olay("b")])
    )
    gelen = []
    c = groq.GroqModeli().akis([], gelen.append, iptal=lambda: len(gelen) >= 1)
    assert c.metin == "a"

    def kopan(i, timeout):
        class Y:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def __iter__(self):
                yield _olay("yarım").encode()
                raise OSError("bağlantı koptu")

        return Y()

    monkeypatch.setattr(groq.urllib.request, "urlopen", kopan)
    assert groq.GroqModeli().akis([], lambda p: None).metin == "yarım"

    def hata(i, timeout):
        raise OSError("ağ yok")

    monkeypatch.setattr(groq.urllib.request, "urlopen", hata)
    assert "ağ yok" in groq.GroqModeli().akis([], lambda p: None).hata

    def http(i, timeout):
        raise groq.urllib.error.HTTPError(i.full_url, 429, "x", {}, io.BytesIO(b"limit"))

    monkeypatch.setattr(groq.urllib.request, "urlopen", http)
    assert groq.GroqModeli().akis([], lambda p: None).hata.startswith("HTTP 429")
    monkeypatch.delenv("GROQ_API_KEY")
    assert groq.GroqModeli().akis([], lambda p: None).hata == "GROQ_API_KEY yok"


def test_azami_token(monkeypatch):
    monkeypatch.setenv("BORU_MAX_TOKENS", "abc")
    assert groq.GroqModeli().max_tokens == 2048
    monkeypatch.setenv("BORU_MAX_TOKENS", "10")
    assert groq.GroqModeli().max_tokens == 64
    assert groq.GroqModeli(max_tokens=300).max_tokens == 300


class SahteModel:
    def __init__(self):
        self.mesajlar = None

    def tamamla(self, mesajlar, zaman_asimi=30.0):
        self.mesajlar = mesajlar
        return ModelCevabi("tam cevap", "", "sahte")

    def akis(self, mesajlar, parca, iptal, zaman_asimi=60.0):
        self.mesajlar = mesajlar
        for p in ("akan ", "cevap"):
            parca(p)
        return ModelCevabi("akan cevap", "", "sahte")


def test_ask_cloud_akis_ve_gecmis_limiti(monkeypatch):
    m = SahteModel()
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(cloud.dil, "sec", lambda: m)
    gecmis = [("Sen" if i % 2 == 0 else "BÖRÜ", str(i)) for i in range(40)]
    gelen = []
    assert cloud.ask_cloud(gecmis, parca=gelen.append) == ("akan cevap", "")
    assert gelen == ["akan ", "cevap"]
    assert len([x for x in m.mesajlar if x["role"] != "system"]) <= cloud.GECMIS_LIMITI
    assert cloud.ask_cloud(gecmis) == ("tam cevap", "")


def test_istem_tarih_ve_markdown():
    p = Personality().system_prompt()
    assert "Bugün" in p and "Markdown" in p and "birkaç cümle)" not in p


# --- beyin ve web ---
@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    m = SahteModel()
    monkeypatch.setattr(cloud.dil, "sec", lambda: m)
    monkeypatch.setattr("server.ai.core.boru_brain.is_online", lambda: True)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=None,
        personality=Personality(tmp_path / "p.json"),
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), b, m


def _olaylar(r):
    return [json.loads(s) for s in r.get_data(as_text=True).splitlines() if s]


def test_beyin_akis_geri_cagrisi(ortam):
    _, b, _ = ortam
    gelen = []
    r = b.handle("kuantum dolanıklığı anlatır mısın", on_parca=gelen.append)
    assert r.text == "akan cevap" and gelen == ["akan ", "cevap"]
    assert b._akis_istegi == (None, None)  # çağrı bitince sıfırlanır


def test_ask_akis_ndjson_ve_sohbet(ortam):
    c, _b, m = ortam
    h = {"Authorization": BASIC}
    r = c.post("/ask/akis", json={"text": "kuantum nedir anlat", "sohbet": None}, headers=h)
    assert r.mimetype == "application/x-ndjson"
    olaylar = _olaylar(r)
    turler = [o["tur"] for o in olaylar]
    assert "parca" in turler and turler[-1] == "son"
    son = olaylar[-1]
    assert son["reply"].startswith("akan cevap") and isinstance(son["sohbet"], int)
    sid = son["sohbet"]

    # Aynı sohbette ikinci mesaj: geçmiş sohbetten yüklenir
    c.post("/ask/akis", json={"text": "biraz daha aç", "sohbet": sid}, headers=h).get_data()
    icerik = [x["content"] for x in m.mesajlar if x["role"] == "user"]
    assert any("kuantum nedir anlat" in x for x in icerik)

    liste = c.get("/v1/sohbetler", headers=h).get_json()["sohbetler"]
    assert liste[0]["id"] == sid and liste[0]["baslik"] == "kuantum nedir anlat"
    msj = c.get(f"/v1/sohbetler/{sid}", headers=h).get_json()["mesajlar"]
    assert [x["rol"] for x in msj] == ["Sen", "BÖRÜ", "Sen", "BÖRÜ"]

    # Yeni sohbet öncekini hatırlamaz
    c.post("/ask/akis", json={"text": "ilk mesaj", "sohbet": None}, headers=h).get_data()
    icerik = [x["content"] for x in m.mesajlar if x["role"] == "user"]
    assert not any("kuantum" in x for x in icerik)

    assert c.delete(f"/v1/sohbetler/{sid}", headers=h).get_json()["tamam"]
    assert c.get(f"/v1/sohbetler/{sid}", headers=h).status_code == 404


def test_sohbet_baskasininkine_erisilemez(ortam):
    c, _, _ = ortam
    d = SohbetDeposu()
    yabanci = d.olustur(99, "başka cihaz")
    h = {"Authorization": BASIC}
    assert c.get(f"/v1/sohbetler/{yabanci}", headers=h).status_code == 404
    assert c.delete(f"/v1/sohbetler/{yabanci}", headers=h).status_code == 404
    r = c.post("/ask", json={"text": "selam", "sohbet": yabanci}, headers=h)
    assert r.status_code == 404
    assert c.post("/ask", json={"text": "selam", "sohbet": True}, headers=h).status_code == 404
    assert c.post("/ask/akis", json={"text": ""}, headers=h).status_code == 400
    assert c.get("/v1/sohbetler").status_code == 401


def test_ask_sohbetli_ve_sohbetsiz(ortam):
    c, _, _ = ortam
    h = {"Authorization": BASIC}
    eski = c.post("/ask", json={"text": "kuantum nedir anlat"}, headers=h).get_json()
    assert "sohbet" not in eski and eski["reply"].startswith("tam cevap")
    yeni = c.post("/ask", json={"text": "kuantum nedir anlat", "sohbet": None}, headers=h)
    assert isinstance(yeni.get_json()["sohbet"], int)


def test_akis_hata_olursa_son_olay_gelir(ortam, monkeypatch):
    c, _b, _ = ortam

    def patla(*a, **k):
        raise RuntimeError("beklenmedik")

    monkeypatch.setattr(web, "_sor", patla)
    olaylar = _olaylar(c.post("/ask/akis", json={"text": "x"}, headers={"Authorization": BASIC}))
    assert olaylar == [{"tur": "son", "reply": "Bir sorun oldu, tekrar dener misin?"}]


def test_gorsel_sohbete_kaydedilir(ortam, monkeypatch):
    c, _, _ = ortam
    from server.ai.vision import gorsel

    monkeypatch.setattr(
        gorsel, "analiz", lambda r, s, t, **k: gorsel.GorselSonucu("Bir kedi.", "", "m")
    )
    jpeg = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8x").decode()
    h = {"Authorization": BASIC}
    r = c.post("/v1/gorsel", json={"tur": "foto", "resimler": [jpeg], "sohbet": None}, headers=h)
    sid = r.get_json()["sohbet"]
    msj = c.get(f"/v1/sohbetler/{sid}", headers=h).get_json()["mesajlar"]
    assert msj[0]["metin"] == "[📷 Fotoğraf]" and msj[1]["metin"].startswith("Bir kedi.")
    r = c.post("/v1/gorsel", json={"tur": "foto", "resimler": [jpeg], "sohbet": 9999}, headers=h)
    assert r.status_code == 404
