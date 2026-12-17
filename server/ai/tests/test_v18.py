"""Hatırlatıcılar, özel talimat (cevap tarzı), otomatik başlık ve uzun sohbet özeti."""

import base64
import datetime as dt
import threading

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import arka_plan, cloud, hatirlatici
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.hatirlatici import Cozum, HatirlaticiDeposu, HatirlaticiHatasi, coz
from server.ai.core.kisisel_hafiza import HafizaHatasi, KisiselHafiza
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.dil.temel import ModelCevabi
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
SIMDI = dt.datetime(2026, 12, 17, 10, 30)  # Perşembe


class SahteModel:
    def __init__(self):
        self.mesajlar = None

    def hazir_mi(self):
        return True

    def tamamla(self, mesajlar, zaman_asimi=30.0):
        self.mesajlar = mesajlar
        return ModelCevabi("tamam", "", "sahte")

    def akis(self, mesajlar, parca, iptal, zaman_asimi=60.0):
        self.mesajlar = mesajlar
        parca("tamam")
        return ModelCevabi("tamam", "", "sahte")


@pytest.fixture
def veri(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture
def beyin(veri, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    m = SahteModel()
    monkeypatch.setattr(cloud.dil, "sec", lambda: m)
    monkeypatch.setattr("server.ai.core.boru_brain.is_online", lambda: True)
    b = BoruBrain(
        SqliteMemory(veri / "m.db"), classifier=None, personality=Personality(veri / "p.json")
    )
    return b, m


@pytest.fixture
def ortam(beyin, veri, monkeypatch):
    b, m = beyin
    monkeypatch.setattr(web, "brain", b)
    depo = GuvenlikDeposu(veri / "g.db")
    monkeypatch.setattr(web, "_depo", depo)
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), b, m, depo


# --- zaman çözümü ---
@pytest.mark.parametrize(
    ("cumle", "beklenen", "metin"),
    [
        ("10 dakika sonra çayı hatırlat", "17 10:40", "Çayı"),
        ("yarım saat sonra bana fırını hatırlat", "17 11:00", "Fırını"),
        ("2 saat buçuk sonra ilacımı hatırlatır mısın", "17 13:00", "İlacımı"),
        ("iki gün sonra faturayı hatırlat", "19 10:30", "Faturayı"),
        ("yarın 9'da toplantıyı hatırlat", "18 09:00", "Toplantıyı"),
        ("akşam 8'de annemi aramayı hatırlat", "17 20:00", "Annemi aramayı"),
        ("öğleden sonra 3'te otobüsü hatırlat", "17 15:00", "Otobüsü"),
        ("gece 11'de yatmayı hatırlat", "17 23:00", "Yatmayı"),
        ("öğlen 1'de yemeği hatırlat", "17 13:00", "Yemeği"),
        ("saat 15:45'te otobüsü hatırlat", "17 15:45", "Otobüsü"),
        ("9'da su içmeyi hatırlat", "17 21:00", "Su içmeyi"),
        ("saat 9:00'da kalkmayı hatırlat", "18 09:00", "Kalkmayı"),
        ("alarm: 07:00 kalk", "18 07:00", "Kalk"),
        ("pazartesi 10'da faturayı hatırlat", "21 10:00", "Faturayı"),
        ("perşembe günü 14.00 da diş hekimi hatırlat", "24 14:00", "Diş hekimi"),
        ("öbür gün 8'de yazmayı hatırlat", "19 08:00", "Yazmayı"),
        ("yarın faturayı hatırlat", "18 09:00", "Faturayı"),
        ("beni yarın 7de uyar", "18 07:00", ""),
        ("5 dk sonra hatırlat", "17 10:35", ""),
    ],
)
def test_coz(cumle, beklenen, metin):
    r = coz(cumle, SIMDI)
    assert r is not None and f"{r.zaman:%d %H:%M}" == beklenen and r.metin == metin


def test_coz_zaman_yoksa_ve_gecersiz_saat():
    for cumle in ("hatırlat: 3 kitap al", "bunu hatırlat", "saat 25'te hatırlat", "12:75 hatırlat"):
        assert coz(cumle, SIMDI) is None, cumle
    assert hatirlatici.istek_mi("maç bitince haber ver")
    assert not hatirlatici.istek_mi("hatırla: kahve")


def test_zaman_yazisi():
    assert hatirlatici.zaman_yazisi(SIMDI.replace(hour=12), SIMDI) == "bugün 12:30"
    assert hatirlatici.zaman_yazisi(SIMDI + dt.timedelta(days=1), SIMDI) == "yarın 10:30"
    assert hatirlatici.zaman_yazisi(SIMDI + dt.timedelta(days=3), SIMDI) == "Pazar 10:30"
    assert hatirlatici.zaman_yazisi(SIMDI + dt.timedelta(days=30), SIMDI) == "16.01.2027 10:30"


def test_hatirlatici_deposu(veri, monkeypatch):
    d = HatirlaticiDeposu()
    h = d.ekle(None, Cozum(SIMDI + dt.timedelta(hours=1), ""), SIMDI)
    assert h["metin"] == "Hatırlatma" and h["zaman"] == "2026-12-17T11:30:00"
    assert h["zaman_ms"] == int((SIMDI + dt.timedelta(hours=1)).timestamp() * 1000)
    with pytest.raises(HatirlaticiHatasi, match="geçmiş"):
        d.ekle(None, Cozum(SIMDI, "x"), SIMDI)
    with pytest.raises(HatirlaticiHatasi, match="bir yıl"):
        d.ekle(None, Cozum(SIMDI + dt.timedelta(days=400), "x"), SIMDI)
    d.ekle(3, Cozum(SIMDI + dt.timedelta(hours=2), "tablet"), SIMDI)
    assert [x["metin"] for x in d.bekleyenler(None, SIMDI)] == ["Hatırlatma"]
    assert d.bekleyenler(None, SIMDI + dt.timedelta(hours=3)) == []  # zamanı geçenler düşer
    assert not d.sil(3, h["id"]) and d.sil(None, h["id"])
    monkeypatch.setattr(hatirlatici, "AZAMI_BEKLEYEN", 1)
    with pytest.raises(HatirlaticiHatasi, match="Çok fazla"):
        d.ekle(3, Cozum(SIMDI + dt.timedelta(hours=4), "y"), SIMDI)


# --- beyin komutları ---
def test_hatirlatici_komutlari(beyin):
    b, m = beyin
    r = b.handle("10 dakika sonra çayı hatırlat")
    assert r.text.startswith("⏰ Tamam,") and r.ek["hatirlatici"]["metin"] == "Çayı"
    assert m.mesajlar is None  # buluta gitmez, internetsiz çalışır
    hid = r.ek["hatirlatici"]["id"]
    assert "Ne zaman" in b.handle("hatırlat: süt al").text
    liste = b.handle("hatırlatıcılarım")
    assert f"#{hid}" in liste.text and liste.ek["hatirlaticilar"][0]["id"] == hid
    assert "yok" in b.handle("hatırlatıcılarım", cihaz_id=9).text  # cihazlar ayrı
    assert "yok" in b.handle(f"hatırlatıcıyı sil: {hid}", cihaz_id=9).text
    assert b.handle(f"hatırlatıcıyı sil: {hid}").ek == {"hatirlatici_iptal": hid}
    assert "yok" in b.handle("hatırlatıcılarım").text
    assert r.text.endswith(": Çayı")
    assert b.handle("5 dk sonra hatırlat").text.endswith("hatırlatacağım.")
    # zamansız "haber ver" normal sohbete gider
    b.handle("maç bitince haber ver")
    assert m.mesajlar is not None


def test_hatirlatici_hata_mesaji(beyin, monkeypatch):
    b, _ = beyin
    monkeypatch.setattr(hatirlatici, "AZAMI_BEKLEYEN", 0)
    assert "Çok fazla" in b.handle("10 dakika sonra çayı hatırlat").text


# --- özel talimat ---
def test_talimat_deposu(veri):
    h = KisiselHafiza()
    assert h.talimat(None) == ""
    assert (
        h.talimat_yaz(None, "  Kısa   yaz \n\n maddeler kullan ") == "Kısa yaz\n\nmaddeler kullan"
    )
    h.talimat_yaz(4, "Resmi ol")
    assert h.talimat(None).startswith("Kısa") and h.talimat(4) == "Resmi ol"
    assert h.talimat_yaz(None, "") == "" and h.talimat(None) == ""
    with pytest.raises(HafizaHatasi):
        h.talimat_yaz(None, "x" * 1001)


def test_talimat_ve_ozet_sistem_istemine_girer(beyin):
    b, m = beyin
    b.kisisel.talimat_yaz(None, "Hep maddeler halinde yaz")
    b.sohbet_ozeti = "- Kullanıcı tatil planlıyor"
    b.handle("bana bir öneri ver lütfen")
    sistem = m.mesajlar[0]["content"]
    assert "CEVAP TARZI" in sistem and "Hep maddeler" in sistem
    assert "ÖZETİ" in sistem and "tatil planlıyor" in sistem


def test_talimat_ucu(ortam):
    c, *_ = ortam
    assert c.get("/v1/talimat", headers=H).get_json() == {"metin": "", "azami": 1000}
    assert c.put("/v1/talimat", json={"metin": "Kısa yaz"}, headers=H).get_json() == {
        "metin": "Kısa yaz"
    }
    assert c.get("/v1/talimat", headers=H).get_json()["metin"] == "Kısa yaz"
    assert c.put("/v1/talimat", json={"metin": "x" * 1001}, headers=H).status_code == 400


def test_hatirlatici_uclari(ortam):
    c, *_ = ortam
    r = c.post(
        "/ask", json={"text": "yarın 9'da toplantıyı hatırlat", "sohbet": None}, headers=H
    ).get_json()
    hid = r["hatirlatici"]["id"]
    liste = c.get("/v1/hatirlaticilar", headers=H).get_json()["hatirlaticilar"]
    assert [h["id"] for h in liste] == [hid]
    assert c.delete(f"/v1/hatirlaticilar/{hid}", headers=H).get_json() == {"tamam": True}
    assert c.delete(f"/v1/hatirlaticilar/{hid}", headers=H).status_code == 404


# --- arka plan: başlık ve özet ---
def test_baslik_ve_ozet_uretimi(monkeypatch):
    gelen = []

    class Model:
        cevap = '"Tatil Planı."\nek satır'

        def __init__(self, **k):
            gelen.append(k)

        def tamamla(self, mesajlar, zaman_asimi=20):
            gelen.append(mesajlar)
            return ModelCevabi(Model.cevap, "", "s")

    monkeypatch.setattr("server.ai.dil.groq.GroqModeli", Model)
    assert arka_plan.baslik_uret("tatil", "öneriler") == "Tatil Planı"
    assert gelen[0]["model"] == arka_plan.MODEL
    Model.cevap = "x" * 80
    assert arka_plan.baslik_uret("a", "b") is None
    Model.cevap = ""
    assert arka_plan.baslik_uret("a", "b") is None and arka_plan.ozetle("", []) is None
    Model.cevap = "ö" * 2000
    assert len(arka_plan.ozetle("eski", [("Sen", "merhaba")])) == arka_plan.OZET_SINIRI
    assert "ÖNCEKİ ÖZET:\neski" in gelen[-1][1]["content"]


def test_arka_plan_acik_mi(monkeypatch):
    assert not arka_plan.acik()  # testlerde kapalı
    monkeypatch.delenv("BORU_ARKA_PLAN")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert not arka_plan.acik()
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    assert arka_plan.acik()


def test_calistir_ayni_isi_iki_kez_baslatmaz():
    bekle, bitti = threading.Event(), threading.Event()

    def is_():
        bekle.wait(2)
        bitti.set()

    assert arka_plan.calistir(("deneme", 1), is_)
    assert not arka_plan.calistir(("deneme", 1), is_)
    bekle.set()
    assert bitti.wait(2)

    def patla():
        raise RuntimeError("x")

    tamam = threading.Event()
    assert arka_plan.calistir(("patla", 1), patla)
    for _ in range(50):  # hata kilidi bırakır: aynı iş yeniden başlatılabilir
        if arka_plan.calistir(("patla", 1), tamam.set):
            break
        tamam.wait(0.02)
    assert tamam.wait(2)


def test_sohbet_ozet_alanlari(veri):
    sd = SohbetDeposu()
    sid = sd.olustur(None, "ilk")
    ids = [sd.ekle(sid, "Sen" if i % 2 == 0 else "BÖRÜ", f"m{i}") for i in range(30)]
    assert sd.ozet(sid) == ("", 0) and sd.ozet(9999) == ("", 0)
    eski = sd.ozetlenecekler(sid)
    assert [m["metin"] for m in eski] == [f"m{i}" for i in range(6)]
    sd.ozet_yaz(sid, "özet", eski[-1]["id"])
    assert sd.ozetlenecekler(sid) == [] and sd.ozet(sid) == ("özet", ids[5])
    assert sd.ozetlenecekler(sd.olustur(None, "boş")) == []
    sd.kes(sid, ids[4])  # özetlenen mesaj silinince özet geçersiz
    assert sd.ozet(sid) == ("", 0)
    assert sd.otomatik_baslik(sid, "Oto başlık") and sd.liste(None)[-1]["baslik"] == "Oto başlık"
    sd.yeniden_adlandir(sid, "Benim adım")
    assert not sd.otomatik_baslik(sid, "Başka")  # kullanıcı adı korunur


def test_web_arka_plan_isleri(ortam, monkeypatch):
    c, b, m, _ = ortam
    monkeypatch.delenv("BORU_ARKA_PLAN")
    isler = []
    monkeypatch.setattr(arka_plan, "calistir", lambda anahtar, is_: (isler.append(anahtar), is_()))
    monkeypatch.setattr(arka_plan, "baslik_uret", lambda s, c: "Kurtlar Hakkında")
    monkeypatch.setattr(arka_plan, "ozetle", lambda o, ms: f"{len(ms)} mesaj özeti")
    sid = c.post("/ask", json={"text": "kurtlar nerede yaşar", "sohbet": None}, headers=H)
    sid = sid.get_json()["sohbet"]
    assert c.get("/v1/sohbetler", headers=H).get_json()["sohbetler"][0]["baslik"] == (
        "Kurtlar Hakkında"
    )
    for i in range(14):
        c.post("/ask", json={"text": f"soru {i}", "sohbet": sid}, headers=H)
    assert ("ozet", sid) in isler and SohbetDeposu().ozet(sid)[0].endswith("mesaj özeti")
    c.post("/ask", json={"text": "son soru", "sohbet": sid}, headers=H)
    assert "mesaj özeti" in m.mesajlar[0]["content"]
    # başlık yalnızca yeni sohbette; yerel modda hiç arka plan işi yok
    assert isler.count(("baslik", sid)) == 1
    b.mode = "yerel"
    adet = len(isler)
    c.post("/ask", json={"text": "selam", "sohbet": None}, headers=H)
    assert len(isler) == adet
