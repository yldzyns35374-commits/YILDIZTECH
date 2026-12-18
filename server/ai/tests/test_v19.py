"""Derin düşün, fotoğrafa takip soruları ve cevap paylaşımı (sunucu tarafı)."""

import base64
import io
import json
import urllib.error

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, cloud
from server.ai.core.boru_brain import BoruBrain, Reply
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.dil import groq
from server.ai.dil.temel import ModelCevabi
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.vision import gorsel

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0sahte-jpeg").decode()


class Yanit:
    def __init__(self, metin):
        self.veri = json.dumps({"choices": [{"message": {"content": metin}}]}).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.veri


# --- Groq: ek parametreler ---
def test_groq_ekstra_govdeye_girer(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    giden = {}

    def sahte(istek, timeout=0):
        giden.update(json.loads(istek.data))
        return Yanit("tamam")

    monkeypatch.setattr(groq.urllib.request, "urlopen", sahte)
    m = groq.GroqModeli(model="x", ekstra={"reasoning_effort": "high"})
    assert m.tamamla([{"role": "user", "content": "a"}]).metin == "tamam"
    assert giden["reasoning_effort"] == "high"


def test_groq_ekstra_reddedilirse_onsuz_tekrar_dener(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    govdeler = []

    def sahte(istek, timeout=0):
        govde = json.loads(istek.data)
        govdeler.append(govde)
        if "reasoning_effort" in govde:
            raise urllib.error.HTTPError(
                "u", 400, "x", {}, io.BytesIO(b"reasoning_effort is not supported")
            )
        return Yanit("oldu")

    monkeypatch.setattr(groq.urllib.request, "urlopen", sahte)
    m = groq.GroqModeli(model="x", ekstra={"reasoning_effort": "high"})
    assert m.tamamla([{"role": "user", "content": "a"}]).metin == "oldu"
    assert len(govdeler) == 2 and "reasoning_effort" not in govdeler[1]
    assert m.ekstra == {}


def test_groq_ilgisiz_400_tekrar_denenmez(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    sayi = []

    def sahte(istek, timeout=0):
        sayi.append(1)
        raise urllib.error.HTTPError("u", 400, "x", {}, io.BytesIO(b"bad messages"))

    monkeypatch.setattr(groq.urllib.request, "urlopen", sahte)
    m = groq.GroqModeli(model=groq.DEFAULT_MODEL, ekstra={"reasoning_effort": "high"})
    assert m.tamamla([{"role": "user", "content": "a"}]).metin is None
    assert len(sayi) == 1 and m.ekstra


def test_ekstrasiz_dene_kosullari():
    m = groq.GroqModeli(model="x")
    assert not m._ekstrasiz_dene(ModelCevabi(None, "HTTP 400: reasoning_effort", "groq"))
    m.ekstra = {"reasoning_effort": "high"}
    assert not m._ekstrasiz_dene(ModelCevabi("metin", "", "groq"))
    assert not m._ekstrasiz_dene(ModelCevabi(None, "HTTP 500: reasoning_effort", "groq"))


# --- cloud: derin model ---
def test_ask_cloud_derin_akil_yuruten_modeli_kullanir(monkeypatch, tmp_path):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "k")
    giden = {}

    def sahte(istek, timeout=0):
        giden.update(json.loads(istek.data), zaman=timeout)
        return Yanit("düşündüm")

    monkeypatch.setattr(groq.urllib.request, "urlopen", sahte)
    assert cloud.ask_cloud([("Sen", "zor soru")], derin=True) == ("düşündüm", "")
    assert giden["model"] == cloud.DERIN_MODEL
    assert giden["reasoning_effort"] == "high"
    assert giden["max_tokens"] == cloud.DERIN_TOKEN and giden["zaman"] >= 180

    giden.clear()
    cloud.ask_cloud([("Sen", "kolay soru")])
    assert "reasoning_effort" not in giden


# --- beyin: derin düşün ---
@pytest.fixture
def beyin(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    cagrilar = []

    def sahte_bulut(history, facts=None, system=None, **k):
        cagrilar.append(k)
        return ("DERIN" if k.get("derin") else "NORMAL"), ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    return b, cagrilar


def test_derin_dogrudan_buluta_gider(beyin):
    b, cagrilar = beyin
    durumlar = []
    r = b.handle("merhaba", on_status=durumlar.append, derin=True)
    assert r.text == "DERIN" and "Derin" in r.hint
    assert cagrilar[-1]["derin"] is True
    assert any("Derin düşünüyorum" in d for d in durumlar)
    assert b._derin is False  # sonraki mesaja taşınmaz


def test_derin_komutlari_bozmaz(beyin):
    b, cagrilar = beyin
    r = b.handle("mod: yerel", derin=True)
    assert not cagrilar and "yerel" in r.text.lower()
    r = b.handle("merhaba", derin=True)  # yerel modda derin düşünme buluta çıkmaz
    assert not cagrilar


def test_derin_bulut_hatasi(beyin, monkeypatch):
    b, _ = beyin
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: (None, "HTTP 429"))
    r = b.handle("zor bir soru", derin=True)
    assert "Buluta ulaşamadım" in r.text and "429" in r.text


# --- görsel: takip sorusu ---
def test_gorsel_mesajlar_gecmisi_ekler():
    msj = gorsel.mesajlar([JPEG], "rengi ne", "foto", [("Sen", "[📷] bu ne"), ("BÖRÜ", "Bir elma")])
    metin = msj[1]["content"][0]["text"]
    assert (
        "önceki konuşma" in metin and "BÖRÜ: Bir elma" in metin and "Yeni soru: rengi ne" in metin
    )
    assert "önceki" not in gorsel.mesajlar([JPEG], "x", "foto")[1]["content"][0]["text"]


def test_beyin_gorsel_takip_gecmis_verir(beyin, monkeypatch):
    b, _ = beyin
    gelen = {}

    def sahte_analiz(resimler, soru, tur, gecmis=None):
        gelen["gecmis"] = gecmis
        return gorsel.GorselSonucu("Kırmızı.", "", "m")

    monkeypatch.setattr(gorsel, "analiz", sahte_analiz)
    b.gorsel_analiz([JPEG], "bu ne", "foto")
    assert gelen["gecmis"] is None
    r = b.gorsel_analiz([JPEG], "rengi ne", "foto", takip=True)
    assert r.text == "Kırmızı." and "bellekte" in r.hint
    assert gelen["gecmis"][-1] == ("BÖRÜ", "Kırmızı.")
    assert b.history[-2] == ("Sen", "rengi ne")  # takip sorusu etiketsiz kaydedilir


# --- web ---
@pytest.fixture
def ortam(beyin, tmp_path, monkeypatch):
    b, cagrilar = beyin
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    web._gorsel_bellek.clear()
    sorular = []

    def sahte_analiz(resimler, soru, tur, gecmis=None):
        sorular.append((soru, gecmis))
        return gorsel.GorselSonucu(f"görsel:{soru}", "", "m")

    monkeypatch.setattr(gorsel, "analiz", sahte_analiz)
    yield web.app.test_client(), cagrilar, sorular
    web._gorsel_bellek.clear()


def test_web_derin_bayragi(ortam):
    c, *_ = ortam
    r = c.post("/ask", json={"text": "zor soru", "derin": True}, headers=H).get_json()
    assert r["answer"].startswith("DERIN")
    r = c.post("/ask", json={"text": "zor soru", "derin": "evet"}, headers=H).get_json()
    assert r["answer"].startswith("NORMAL")  # yalnızca gerçek true kabul edilir


def test_web_gorsel_takip(ortam):
    c, _, sorular = ortam
    r = c.post(
        "/v1/gorsel",
        json={"tur": "foto", "resimler": [JPEG], "soru": "bu ne", "sohbet": None},
        headers=H,
    ).get_json()
    sid = r["sohbet"]
    assert r["takip"] is True and [k[1] for k in web._gorsel_bellek] == [sid]

    r = c.post(
        "/ask", json={"text": "rengi ne", "sohbet": sid, "gorsel": True}, headers=H
    ).get_json()
    assert r["answer"].startswith("görsel:rengi ne")
    assert sorular[-1][1] and sorular[-1][1][-1][0] == "BÖRÜ"

    # komutlar görsele gitmez
    n = len(sorular)
    c.post("/ask", json={"text": "mod: otomatik", "sohbet": sid, "gorsel": True}, headers=H)
    assert len(sorular) == n

    # görsel bayrağı olmadan normal sohbet
    r = c.post("/ask", json={"text": "merhaba", "sohbet": sid}, headers=H).get_json()
    assert not r["answer"].startswith("görsel:") and len(sorular) == n

    # süre dolunca görsel unutulur
    for k, (t, res, tur) in list(web._gorsel_bellek.items()):
        web._gorsel_bellek[k] = (t - web.GORSEL_SURESI - 1, res, tur)
    r = c.post(
        "/ask", json={"text": "peki boyu", "sohbet": sid, "gorsel": True}, headers=H
    ).get_json()
    assert r["gorsel_yok"] is True and "yeniden gönder" in r["answer"]
    assert not web._gorsel_bellek


def test_gorsel_bellegi_sinirli(monkeypatch):
    web._gorsel_bellek.clear()
    for i in range(25):
        web._gorseli_hatirla(1, i, [JPEG], "foto")
    assert len(web._gorsel_bellek) == 20 and (1, 24) in web._gorsel_bellek
    assert (1, 0) not in web._gorsel_bellek
    web._gorsel_bellek.clear()


def test_gorsel_takip_sohbetsiz_yok_sayilir(ortam):
    c, _, sorular = ortam
    r = c.post("/ask", json={"text": "rengi ne", "gorsel": True}, headers=H).get_json()
    assert r["answer"].startswith("NORMAL") and not sorular


def test_reply_ek_alani():
    assert Reply("x", ek={"a": 1}).ek == {"a": 1}
