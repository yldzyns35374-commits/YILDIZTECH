"""OLS-5 entegrasyonu: hata yakalama, sohbet komutları ve /v1/gelisim API'si (yönetim yetkisi)."""

import base64
import threading

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain
from server.ai.core.boru_brain import HATA_CEVABI, BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu, kapsam
from server.ai.interfaces import web
from server.ai.ols.gelisim import politika as pl
from server.ai.ols.gelisim.depo import GelisimDeposu
from server.ai.ols.gelisim.motor import GelisimMotoru
from server.ai.ols.gelisim.yedek import Yedekci
from server.ai.tests.test_gelisim import BOZUK_MODUL, Denetim, SahteKosucu, yaz


@pytest.fixture
def proje(tmp_path):
    kok = tmp_path / "proje"
    yaz(kok, "server/ai/yardim.py", BOZUK_MODUL)
    return kok


@pytest.fixture
def brain(tmp_path, proje, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    motor = GelisimMotoru(
        proje,
        depo=GelisimDeposu(None),
        yedekci=Yedekci(proje, tmp_path / "y"),
        denetci=Denetim(),
        test_kosucu=SahteKosucu(),
        durduruldu_mu=lambda: False,
        mod=pl.YALNIZ_ONERI,
    )
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=None,
        personality=Personality(tmp_path / "p.json"),
        gelisim=motor,
    )
    b.gelisim_arka_plan = False
    return b


def test_beklenmeyen_hata_cokertmez_ve_kaydedilir(brain, monkeypatch):
    def bozuk(*a, **k):
        raise ZeroDivisionError("bölme")

    monkeypatch.setattr(brain, "_commands", bozuk)
    assert brain.handle("merhaba").text == HATA_CEVABI
    hata = brain.gelisim.depo.hatalar()[0]
    assert hata["tur"] == "ZeroDivisionError" and "Traceback" in hata["iz"]


def test_hata_kaydi_motor_kurulmadan(tmp_path, monkeypatch):
    b = BoruBrain(SqliteMemory(tmp_path / "m.db"), classifier=None,
                  personality=Personality(tmp_path / "p.json"))  # fmt: skip
    monkeypatch.setattr(b, "_commands", lambda *a: 1 / 0)
    assert b.handle("x").text == HATA_CEVABI
    assert GelisimDeposu().hatalar()[0]["tur"] == "ZeroDivisionError"
    # hata deposu da bozuksa BÖRÜ yine de cevap verir
    monkeypatch.setattr(boru_brain, "GelisimDeposu", lambda: 1 / 0)
    assert b.handle("x").text == HATA_CEVABI


def test_yonetim_yetkisi_olmadan_kod_islemleri_yok(brain, proje):
    for komut in ("kendini onar", "kendini tara", "öneriler", "öneri onayla 1", "geri al 1"):
        cevap = brain.handle(komut, kapsamlar=frozenset({kapsam.SOHBET, kapsam.ARAC})).text
        assert "yönetim yetkisi" in cevap
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL


def test_sohbet_komutlari(brain, proje):
    assert "Henüz öneri yok" in brain.handle("öneriler").text
    assert "bulgu" in brain.handle("kendini tara").text
    onarim = brain.handle("kendini onar").text
    assert "Onarım turu" in onarim
    assert "#1 [onay bekliyor]" in brain.handle("öneriler").text
    rapor = brain.handle("öneri 1").text
    assert "--- a/server/ai/yardim.py" in rapor and "öneri onayla 1" in rapor
    assert "[uygulandı]" in brain.handle("öneri onayla 1").text
    assert "import json" in (proje / "server/ai/yardim.py").read_text(encoding="utf-8")
    assert "geri aldım" in brain.handle("geri al 1").text
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL
    brain.handle("kendini onar")
    son = brain.gelisim.depo.oneriler(1)[0]["id"]
    assert "reddettim" in brain.handle(f"öneri reddet {son}").text
    assert "hatası yok" in brain.handle("hatalar").text


def test_neden_calismiyorsun_teshis_ve_onarim(brain):
    cevap = brain.handle("neden çalışmıyorsun").text
    assert "🩺" in cevap and "Onarım turu" in cevap


def test_temiz_kodda_tarama(brain, proje):
    (proje / "server/ai/yardim.py").write_text("x = 1\n", encoding="utf-8")
    assert "sorun bulmadım" in brain.handle("kendini tara").text


def test_onarim_arka_planda(brain):
    brain.gelisim_arka_plan = True
    assert "Onarıma başladım" in brain.handle("kendini onar").text
    for t in threading.enumerate():
        if t.name == "boru-onarim":
            t.join(10)
    assert brain.son_onarim is not None and brain.gelisim.depo.oneriler()


def test_varsayilan_motor_kurulumu(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path / "veri"))
    b = BoruBrain(SqliteMemory(tmp_path / "m.db"), classifier=None,
                  personality=Personality(tmp_path / "p.json"))  # fmt: skip
    g = b.gelisim
    assert g.kok == boru_brain.config.BASE_DIR.resolve() and g._totp_kurulu() is False
    assert b.gelisim is g


def test_sesle_komutu_yetki_yukseltmez(brain, monkeypatch):
    monkeypatch.setattr(boru_brain, "dinle", lambda: (True, "kendini onar"))
    cevap = brain.handle("sesle", kapsamlar=frozenset({kapsam.SOHBET})).text
    assert "yönetim yetkisi" in cevap


# ------------------------------------------------------------------ web API
@pytest.fixture
def ortam(brain, tmp_path, monkeypatch):
    depo = GuvenlikDeposu(tmp_path / "g.db")
    monkeypatch.setattr(web, "brain", brain)
    monkeypatch.setattr(web, "_depo", depo)
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    web._pair_hits.clear()
    return web.app.test_client(), depo


SAHIP = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def test_web_gelisim_api(ortam, proje):
    c, _ = ortam
    assert c.post("/v1/gelisim/onar", headers=SAHIP).status_code == 202
    liste = c.get("/v1/gelisim", headers=SAHIP).get_json()
    assert liste["mod"] == pl.YALNIZ_ONERI and liste["oneriler"][0]["durum"] == "onay_bekliyor"
    assert "yeni_icerik" not in liste["oneriler"][0]
    ayrinti = c.get("/v1/gelisim/1", headers=SAHIP).get_json()
    assert "import json" in ayrinti["fark"] and "Öneri #1" in ayrinti["rapor"]
    assert c.get("/v1/gelisim/99", headers=SAHIP).status_code == 404
    r = c.post("/v1/gelisim/1/onayla", json={}, headers=SAHIP).get_json()
    assert r["durum"] == "uygulandi"
    assert c.post("/v1/gelisim/1/geri-al", json={}, headers=SAHIP).get_json()["durum"] == (
        "geri_alindi"
    )
    c.post("/v1/gelisim/onar", headers=SAHIP)
    son = c.get("/v1/gelisim", headers=SAHIP).get_json()["oneriler"][0]["id"]
    assert c.post(f"/v1/gelisim/{son}/reddet", headers=SAHIP).get_json()["durum"] == "reddedildi"
    assert c.post("/v1/gelisim/1/sil", headers=SAHIP).status_code == 404
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL


def test_web_gelisim_yonetim_ister(ortam):
    c, depo = ortam
    kod = depo.eslestirme_kodu_olustur(None, {kapsam.SOHBET, kapsam.ARAC, kapsam.ARAC_RISKLI})
    tok = c.post("/v1/eslestir", json={"kod": kod, "ad": "T"}).get_json()["token"]
    baslik = {"Authorization": f"Bearer {tok}"}
    assert c.get("/v1/gelisim", headers=baslik).status_code == 403
    assert c.post("/v1/gelisim/onar", headers=baslik).status_code == 403
    assert c.post("/v1/gelisim/1/onayla", headers=baslik).status_code == 403
