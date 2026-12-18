"""🔁 Zamanlanmış görevler ve 🖼️ fotoğraftan resim."""

import base64
import datetime as dt
import time

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, zamanli_gorev
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML
from server.ai.vision import gorsel, resim_uret

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


# --- 🔁 çözümleme ---
@pytest.mark.parametrize(
    "metin,istem,gunler,saat,dakika,tur",
    [
        (
            "her sabah 8'de bana günün İngilizce kelimesini gönder",
            "bana günün İngilizce kelimesini gönder",
            "0123456",
            8,
            0,
            "istem",
        ),
        (
            "Her akşam 9'da yarının hava durumunu söyle",
            "yarının hava durumunu söyle",
            "0123456",
            21,
            0,
            "istem",
        ),
        (
            "her pazartesi sabah 9:30'da haftalık plan hazırla",
            "haftalık plan hazırla",
            "0",
            9,
            30,
            "istem",
        ),
        (
            "her hafta içi 7'de trafik durumunu söyle",
            "trafik durumunu söyle",
            "01234",
            7,
            0,
            "istem",
        ),
        ("her hafta sonu 10'da gezi önerisi ver", "gezi önerisi ver", "56", 10, 0, "istem"),
        (
            "her sabah bana motivasyon sözü yaz",
            "bana motivasyon sözü yaz",
            "0123456",
            8,
            0,
            "istem",
        ),
        ("her gün 22'de ilacımı hatırlat", "ilacımı", "0123456", 22, 0, "hatirlat"),
        ("zamanla: her cuma 18'de film öner", "film öner", "4", 18, 0, "istem"),
        ("her öğlen 1'de su içmeyi hatırlat", "su içmeyi", "0123456", 13, 0, "hatirlat"),
    ],
)
def test_coz(metin, istem, gunler, saat, dakika, tur):
    assert zamanli_gorev.coz(metin) == zamanli_gorev.Cozum(istem, gunler, saat, dakika, tur)


@pytest.mark.parametrize(
    "metin",
    [
        "her gün spor yapmalı mıyım?",
        "her şey yolunda mı",
        "8'de bana kelime gönder",
        "her gün 8'de",
    ],
)
def test_gorev_degil(metin):
    assert zamanli_gorev.coz(metin) is None


def test_saatsiz_ve_gecersiz():
    with pytest.raises(zamanli_gorev.GorevHatasi, match="Saat kaçta"):
        zamanli_gorev.coz("her gün bana bir söz gönder")
    with pytest.raises(zamanli_gorev.GorevHatasi, match="geçersiz"):
        zamanli_gorev.coz("her gün 25'te bana söz gönder")


def test_sonraki_ve_yazi():
    pzt = dt.datetime(2026, 12, 14, 9, 0)  # pazartesi
    assert zamanli_gorev.sonraki("0123456", 8, 0, pzt) == dt.datetime(2026, 12, 15, 8, 0)
    assert zamanli_gorev.sonraki("0123456", 10, 0, pzt) == dt.datetime(2026, 12, 14, 10, 0)
    assert zamanli_gorev.sonraki("0", 9, 0, pzt) == dt.datetime(
        2026, 12, 21, 9, 0
    )  # tam o an geçti
    assert zamanli_gorev.sonraki("56", 10, 0, pzt) == dt.datetime(2026, 12, 19, 10, 0)
    assert zamanli_gorev.tekrar_yazisi("01234", 7, 5) == "Hafta içi her gün 07:05"
    assert zamanli_gorev.tekrar_yazisi("4", 18, 0) == "Her cuma 18:00"


def test_depo(tmp_path):
    d = zamanli_gorev.GorevDeposu(tmp_path / "g.db")
    g = d.ekle(None, zamanli_gorev.coz("her gün 8'de bana söz gönder"))
    assert g["aktif"] and g["tekrar"] == "Her gün 08:00" and g["zaman_ms"] > time.time() * 1000
    assert d.getir(5, g["id"]) is None and d.liste(5) == []  # başka cihaz göremez
    assert d.aktif_yap(None, g["id"], False) and not d.getir(None, g["id"])["aktif"]
    d.calisti(g["id"], "x" * 900)
    assert len(d.getir(None, g["id"])["son_sonuc"]) == 500
    assert not d.sil(5, g["id"]) and d.sil(None, g["id"])
    for i in range(zamanli_gorev.AZAMI_GOREV):
        d.ekle(None, zamanli_gorev.coz(f"her gün {i % 24}'de bana söz gönder"))
    with pytest.raises(zamanli_gorev.GorevHatasi, match="En fazla"):
        d.ekle(None, zamanli_gorev.coz("her gün 8'de bana söz gönder"))


# --- uçtan uca ---
@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    cagrilar = []

    def sahte_bulut(history, facts=None, system=None, **k):
        cagrilar.append(list(history))
        return f"Kelime #{len(cagrilar)}: serendipity", ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), cagrilar, b


def test_gorev_uctan_uca(ortam):
    c, cagrilar, _ = ortam
    j = c.post(
        "/ask",
        json={"text": "her sabah 8'de bana günün İngilizce kelimesini gönder", "sohbet": None},
        headers=H,
    ).get_json()
    g = j["gorev"]
    assert (
        j["reply"].startswith("🔁 Tamam, her gün 08:00")
        and "zamanlanmış görevi sil: " in j["reply"]
    )
    assert g["istem"] == "bana günün İngilizce kelimesini gönder" and g["zaman_ms"]
    assert not cagrilar  # kurarken yapay zekâ çalışmaz
    r = c.post(f"/v1/gorevler/{g['id']}/calistir", json={"zamanli": True}, headers=H).get_json()
    assert r["metin"].startswith("Kelime #1") and r["sonraki_ms"] == g["zaman_ms"]
    assert r["baslik"].startswith("🔁 bana günün") and r["sohbet"]
    # ikinci çalışma aynı sohbette, öncekini görerek
    r2 = c.post(f"/v1/gorevler/{g['id']}/calistir", json={}, headers=H).get_json()
    assert r2["sohbet"] == r["sohbet"]
    assert any(r == "BÖRÜ" and m.startswith("Kelime #1") for r, m in cagrilar[-1])
    sohbet = c.get(f"/v1/sohbetler/{r['sohbet']}", headers=H).get_json()
    assert len(sohbet["mesajlar"]) == 4
    liste = c.get("/v1/gorevler", headers=H).get_json()["gorevler"]
    assert liste[0]["son_sonuc"].startswith("Kelime #2") and liste[0]["son_calisma"]
    # duraklat: alarmla gelen çalışmaz, elle çalışır
    assert (
        c.patch(f"/v1/gorevler/{g['id']}", json={"aktif": False}, headers=H).get_json()["aktif"]
        is False
    )
    r = c.post(f"/v1/gorevler/{g['id']}/calistir", json={"zamanli": True}, headers=H).get_json()
    assert r["atla"] is True and len(cagrilar) == 2
    assert c.patch(f"/v1/gorevler/{g['id']}", json={"aktif": 1}, headers=H).status_code == 400
    # listele, sil
    j = c.post("/ask", json={"text": "zamanlanmış görevler"}, headers=H).get_json()
    assert f"#{g['id']} Her gün 08:00" in j["reply"] and "duraklatıldı" in j["reply"]
    j = c.post("/ask", json={"text": f"zamanlanmış görevi sil: {g['id']}"}, headers=H).get_json()
    assert j["gorev_iptal"] == g["id"]
    assert c.post(f"/v1/gorevler/{g['id']}/calistir", json={}, headers=H).status_code == 404
    assert c.delete(f"/v1/gorevler/{g['id']}", headers=H).status_code == 404


def test_gorev_hatirlatma_ve_saatsiz(ortam):
    c, cagrilar, _ = ortam
    j = c.post("/ask", json={"text": "her gün 22'de ilacımı hatırlat"}, headers=H).get_json()
    assert "hatırlatacağım: ilacımı" in j["reply"]
    r = c.post(f"/v1/gorevler/{j['gorev']['id']}/calistir", json={}, headers=H).get_json()
    assert r["metin"] == "ilacımı" and "sohbet" not in r and not cagrilar
    j = c.post("/ask", json={"text": "her gün bana bir söz gönder"}, headers=H).get_json()
    assert "Saat kaçta" in j["reply"] and "gorev" not in j
    j = c.post("/ask", json={"text": "zamanlanmış görevler"}, headers=H).get_json()
    assert "Her gün 22:00: ilacımı" in j["reply"]


def test_gorev_silinmis_sohbet_yeniden_acilir(ortam):
    c, _, _ = ortam
    gid = c.post("/ask", json={"text": "her gün 9'da bana söz yaz"}, headers=H).get_json()["gorev"][
        "id"
    ]
    sid = c.post(f"/v1/gorevler/{gid}/calistir", json={}, headers=H).get_json()["sohbet"]
    c.delete(f"/v1/sohbetler/{sid}", headers=H)
    yeni = c.post(f"/v1/gorevler/{gid}/calistir", json={}, headers=H).get_json()["sohbet"]
    assert yeni != sid


# --- 🖼️ fotoğraftan resim ---
def test_fotograftan_resim(ortam, monkeypatch):
    c, _, b = ortam
    monkeypatch.setattr(web.gorsel, "dogrula", lambda r, t: ["data:image/jpeg;base64,AA"])
    monkeypatch.setattr(
        b, "gorsel_analiz", lambda r, s, t, takip=False: boru_brain.Reply("Bir kedi")
    )
    sid = c.post(
        "/v1/gorsel", json={"tur": "foto", "resimler": ["x"], "sohbet": None}, headers=H
    ).get_json()["sohbet"]
    goren = {}

    def istem(resimler, istek, zaman_asimi=60.0):
        goren["resimler"], goren["istek"] = resimler, istek
        return gorsel.GorselSonucu('"A cartoon cat on a sofa"', "", "m")

    def uret(tarif, boyut=1024):
        goren["tarif"] = tarif
        return resim_uret.Resim("data:image/png;base64,AA", tarif)

    monkeypatch.setattr(web.gorsel, "duzenleme_istemi", istem)
    monkeypatch.setattr(web.resim_uret, "uret", uret)
    r = c.post(
        "/v1/resim", json={"tarif": "çizgi film gibi yap", "sohbet": sid, "kaynak": True}, headers=H
    )
    assert r.status_code == 200 and r.get_json()["resim"].startswith("data:image/png")
    assert goren == {
        "resimler": ["data:image/jpeg;base64,AA"],
        "istek": "çizgi film gibi yap",
        "tarif": "A cartoon cat on a sofa",
    }
    mesajlar = c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["mesajlar"]
    assert mesajlar[-2]["metin"] == "[🖼️ Fotoğraftan çiz: çizgi film gibi yap]"
    # kaynaksız istek eskisi gibi
    c.post("/v1/resim", json={"tarif": "bir kurt", "sohbet": sid}, headers=H)
    assert goren["tarif"] == "bir kurt"
    # süre dolunca / başka sohbette fotoğraf yok
    web._gorsel_bellek[(None, sid)] = (time.monotonic() - web.GORSEL_SURESI - 1, ["x"], "foto")
    r = c.post(
        "/v1/resim", json={"tarif": "anime yap", "sohbet": sid, "kaynak": True}, headers=H
    ).get_json()
    assert "göremiyorum" in r["hata"]
    r = c.post("/v1/resim", json={"tarif": "anime yap", "kaynak": True}, headers=H).get_json()
    assert "göremiyorum" in r["hata"]


def test_fotograftan_resim_bakamazsa(ortam, monkeypatch):
    c, _, _ = ortam
    sid = 1
    c.post("/ask", json={"text": "selam", "sohbet": None}, headers=H)
    web._gorsel_bellek[(None, sid)] = (time.monotonic(), ["data:image/jpeg;base64,AA"], "foto")
    monkeypatch.setattr(
        web.gorsel, "duzenleme_istemi", lambda r, i: gorsel.GorselSonucu(None, "HTTP 429")
    )
    r = c.post("/v1/resim", json={"tarif": "anime yap", "sohbet": sid, "kaynak": True}, headers=H)
    assert r.status_code == 400 and "HTTP 429" in r.get_json()["hata"]
    web._gorsel_bellek.clear()


def test_duzenleme_istemi_soru(monkeypatch):
    goren = {}

    def analiz(resimler, soru, tur, zaman_asimi=60.0, gecmis=None):
        goren.update(resimler=resimler, soru=soru, tur=tur)
        return gorsel.GorselSonucu("x", "", "m")

    monkeypatch.setattr(gorsel, "analiz", analiz)
    gorsel.duzenleme_istemi(["a", "b"], "arka planı deniz yap")
    assert goren["resimler"] == ["a"] and goren["tur"] == "foto"
    assert "«arka planı deniz yap»" in goren["soru"] and "kim olduklarını" in goren["soru"]


def test_sayfa():
    for parca in (
        'id="gorev-liste"',
        "function gorevBolumu",
        "gorevleriEsitle",
        "'/calistir'",
        "p.eylem === 'sohbet'",
        "const FOTO_DUZENLE",
        "resimCiz(text, true)",
        "kaynak: kaynak ? true : undefined",
    ):
        assert parca in SOHBET_HTML, parca
