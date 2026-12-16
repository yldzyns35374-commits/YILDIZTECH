"""Fotoğraf/video analizi. Groq çağrısı taklit edilir; hiçbir test ağa çıkmaz."""

import base64
import json
from typing import ClassVar

import pytest

from server.ai.boru.personality import Personality
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.dil import groq
from server.ai.dil.temel import ModelCevabi
from server.ai.interfaces import web
from server.ai.vision import gorsel

JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0sahte-jpeg").decode()
BASIC = "Basic " + base64.b64encode(b"sahip:sifre").decode()


class SahteModel:
    """GroqModeli yerine: hangi modelle ne sorulduğunu kaydeder."""

    cagrilar: ClassVar[list] = []
    cevaplar: ClassVar[dict] = {}

    def __init__(self, model=None, max_tokens=0, sicaklik=0.0):
        self.model = model

    def tamamla(self, mesajlar, zaman_asimi=30.0):
        SahteModel.cagrilar.append((self.model, mesajlar))
        metin, hata = SahteModel.cevaplar.get(self.model, (None, "HTTP 500: hata"))
        return ModelCevabi(metin, hata, "groq")


@pytest.fixture
def sahte(monkeypatch):
    SahteModel.cagrilar, SahteModel.cevaplar = [], {}
    monkeypatch.setattr(gorsel, "GroqModeli", SahteModel)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.delenv("BORU_GORSEL_MODELI", raising=False)
    return SahteModel


# --- doğrulama ---
def test_dogrula_gecerli_ve_temizler():
    assert gorsel.dogrula([JPEG], "foto") == [JPEG]
    png = "data:image/png;base64," + base64.b64encode(b"png").decode()
    assert gorsel.dogrula([png, png], "video")[1].startswith("data:image/png;base64,")


@pytest.mark.parametrize(
    "resimler,tur,mesaj",
    [
        ([JPEG], "ses", "Tür"),
        ([], "foto", "gelmedi"),
        ("x", "foto", "gelmedi"),
        ([JPEG] * 4, "video", "En fazla 3"),
        (["https://ornek.com/a.jpg"], "foto", "desteklenmiyor"),
        (["data:image/svg+xml;base64,PHN2Zz4="], "foto", "desteklenmiyor"),
        ([123], "foto", "desteklenmiyor"),
        (["data:image/jpeg;base64,===="], "foto", "boş"),
        (["data:image/jpeg;base64,abc"], "foto", "bozuk"),
    ],
)
def test_dogrula_reddeder(resimler, tur, mesaj):
    with pytest.raises(gorsel.GorselHatasi, match=mesaj):
        gorsel.dogrula(resimler, tur)


def test_dogrula_cok_buyuk(monkeypatch):
    monkeypatch.setattr(gorsel, "AZAMI_BAYT", 5)
    with pytest.raises(gorsel.GorselHatasi, match="çok büyük"):
        gorsel.dogrula([JPEG], "foto")


# --- mesaj ve model seçimi ---
def test_mesajlar_foto_ve_video():
    m = gorsel.mesajlar([JPEG], "", "foto")
    assert "talimat" in m[0]["content"] and "kişi tanıma" in m[0]["content"]
    icerik = m[1]["content"]
    assert icerik[0]["text"] == gorsel.VARSAYILAN_SORU["foto"]
    assert icerik[1] == {"type": "image_url", "image_url": {"url": JPEG}}
    v = gorsel.mesajlar([JPEG] * 3, "kim kazandı?", "video")[1]["content"]
    assert "3 kare" in v[0]["text"] and "Soru: kim kazandı?" in v[0]["text"] and len(v) == 4


def test_model_adaylari(monkeypatch):
    monkeypatch.delenv("BORU_GORSEL_MODELI", raising=False)
    assert gorsel.model_adaylari() == list(gorsel.VARSAYILAN_MODELLER)
    monkeypatch.setenv("BORU_GORSEL_MODELI", "ozel/model")
    assert gorsel.model_adaylari() == ["ozel/model"]


def test_analiz_ilk_model(sahte):
    sahte.cevaplar = {gorsel.VARSAYILAN_MODELLER[0]: ("Bir kedi.", "")}
    s = gorsel.analiz([JPEG], "", "foto")
    assert s.metin == "Bir kedi." and s.model == gorsel.VARSAYILAN_MODELLER[0]


def test_analiz_kalkan_modelde_siradakine_gecer(sahte):
    ilk, ikinci = gorsel.VARSAYILAN_MODELLER[:2]
    sahte.cevaplar = {
        ilk: (None, 'HTTP 404: {"error":{"message":"The model does not exist"}}'),
        ikinci: ("Deniz kenarı.", ""),
    }
    assert gorsel.analiz([JPEG], "", "foto").metin == "Deniz kenarı."
    assert [c[0] for c in sahte.cagrilar] == [ilk, ikinci]


def test_analiz_baska_hatada_durur(sahte):
    sahte.cevaplar = {gorsel.VARSAYILAN_MODELLER[0]: (None, "HTTP 401: invalid api key")}
    s = gorsel.analiz([JPEG], "", "foto")
    assert s.metin is None and "401" in s.hata and len(sahte.cagrilar) == 1


def test_analiz_anahtarsiz(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert gorsel.analiz([JPEG], "", "foto").hata == "GROQ_API_KEY yok"


def test_groq_istegi_coklu_icerik_gonderir(monkeypatch):
    """Gerçek GroqModeli: görsel içerik JSON'a bozulmadan girer."""
    giden = {}

    class Yanit:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": " Bir dağ. "}}]}).encode()

    def sahte_urlopen(istek, timeout):
        giden.update(json.loads(istek.data))
        return Yanit()

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.setattr(groq.urllib.request, "urlopen", sahte_urlopen)
    s = gorsel.analiz([JPEG], "ne var?", "foto")
    assert s.metin == "Bir dağ." and giden["model"] == gorsel.VARSAYILAN_MODELLER[0]
    assert giden["messages"][1]["content"][1]["image_url"]["url"] == JPEG


# --- beyin ---
@pytest.fixture
def beyin(tmp_path):
    return BoruBrain(SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality())


def test_beyin_gorsel_analiz(sahte, beyin):
    sahte.cevaplar = {gorsel.VARSAYILAN_MODELLER[0]: ("Masada bir çay bardağı var.", "")}
    r = beyin.gorsel_analiz([JPEG], "ne görüyorsun", "foto")
    assert r.text == "Masada bir çay bardağı var." and "kaydedilmedi" in r.hint
    assert beyin.history[-2] == ("Sen", "[📷 Fotoğraf] ne görüyorsun")
    assert beyin.history[-1][0] == "BÖRÜ" and beyin.memory.entries() == []


def test_beyin_gorsel_hata_yerel_anahtarsiz(sahte, beyin, monkeypatch):
    r = beyin.gorsel_analiz([JPEG], "", "video")
    assert r.text.startswith("Görseli analiz edemedim") and beyin.history[-2][1] == "[🎬 Video]"
    beyin.mode = "yerel"
    assert "Yerel moddayım" in beyin.gorsel_analiz([JPEG], "", "foto").text
    beyin.mode = "otomatik"
    monkeypatch.setattr("server.ai.core.boru_brain.get_api_key", lambda: None)
    r = beyin.gorsel_analiz([JPEG], "", "foto")
    assert "anahtar girilmemiş" in r.text and (
        "Bulut anahtarı" in r.hint or "GROQ_API_KEY" in r.hint
    )
    assert len(sahte.cagrilar) == 1


# --- web ---
@pytest.fixture
def istemci(tmp_path, monkeypatch):
    b = BoruBrain(SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality())
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    from server.ai.guvenlik import GuvenlikDeposu

    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    web._hits.clear()
    return web.app.test_client()


def test_gorsel_endpoint(sahte, istemci):
    sahte.cevaplar = {gorsel.VARSAYILAN_MODELLER[0]: ("Bir köpek.", "")}
    h = {"Authorization": BASIC}
    r = istemci.post("/v1/gorsel", json={"tur": "foto", "resimler": [JPEG]}, headers=h)
    assert r.status_code == 200 and r.get_json()["reply"].startswith("Bir köpek.")
    r = istemci.post("/v1/gorsel", json={"tur": "foto", "resimler": ["x"]}, headers=h)
    assert r.status_code == 400 and "desteklenmiyor" in r.get_json()["reply"]
    uzun = {"tur": "foto", "resimler": [JPEG], "soru": "a" * 5000}
    assert istemci.post("/v1/gorsel", json=uzun, headers=h).status_code == 413
    assert istemci.post("/v1/gorsel", json={"tur": "foto", "resimler": [JPEG]}).status_code == 401


def test_gorsel_endpoint_hiz_siniri(istemci, monkeypatch):
    monkeypatch.setattr(web, "rate_limited", lambda ip: True)
    r = istemci.post(
        "/v1/gorsel", json={"tur": "foto", "resimler": [JPEG]}, headers={"Authorization": BASIC}
    )
    assert r.status_code == 429


def test_sohbet_sayfasinda_ekle_dugmesi(istemci):
    html = istemci.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert 'id="ekle-dugme"' in html and 'accept="image/*"' in html and 'accept="video/*"' in html
    assert "/v1/gorsel" in html
