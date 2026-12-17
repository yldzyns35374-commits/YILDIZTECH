"""💾 Yedekle / geri yükle."""

import base64
import datetime as dt

import pytest

from server.ai.core import yedek
from server.ai.core.hatirlatici import Cozum, HatirlaticiDeposu
from server.ai.core.kisisel_hafiza import KisiselHafiza
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
YARIN = dt.datetime.now().replace(microsecond=0) + dt.timedelta(days=1)


@pytest.fixture
def depolar(tmp_path):
    return (
        SohbetDeposu(tmp_path / "s.db"),
        KisiselHafiza(tmp_path / "k.db"),
        HatirlaticiDeposu(tmp_path / "h.db"),
    )


def _doldur(sd, kh, hd, cihaz=1):
    sid = sd.olustur(cihaz, "Kuantum")
    sd.ekle(sid, "Sen", "kuantum nedir")
    cevap = sd.ekle(sid, "BÖRÜ", "Bir fizik dalı.")
    sd.yildizla(cevap, cihaz, True)
    sd.sabitle(sid, True)
    sd.belge_ekle(sid, "not.pdf", "belge metni", 2)
    kh.ekle(cihaz, "İzmir'de yaşıyor", "otomatik")
    kh.talimat_yaz(cihaz, "Kısa yaz")
    hd.ekle(cihaz, Cozum(zaman=YARIN, metin="Çayı"))
    sd.olustur(2, "Başka cihazın sohbeti")


def test_disa_ve_ice_aktar(depolar, tmp_path):
    sd, kh, hd = depolar
    _doldur(sd, kh, hd)
    veri = yedek.disa_aktar(1, sd, kh, hd)
    assert veri["uygulama"] == "BÖRÜ" and veri["surum"] == 1
    assert [s["baslik"] for s in veri["sohbetler"]] == ["Kuantum"]
    s = veri["sohbetler"][0]
    assert s["sabit"] == 1 and [m["yildiz"] for m in s["mesajlar"]] == [0, 1]
    assert s["belgeler"] == [{"ad": "not.pdf", "metin": "belge metni", "sayfa": 2}]
    assert veri["hafiza"] == [{"metin": "İzmir'de yaşıyor", "kaynak": "otomatik"}]
    assert veri["talimat"] == "Kısa yaz" and veri["hatirlaticilar"][0]["metin"] == "Çayı"

    # yeni telefon: boş depolar
    yeni = (
        SohbetDeposu(tmp_path / "y.db"),
        KisiselHafiza(tmp_path / "yk.db"),
        HatirlaticiDeposu(tmp_path / "yh.db"),
    )
    sonuc = yedek.ice_aktar(7, veri, *yeni)
    assert sonuc == {
        "sohbet": 1, "atlanan_sohbet": 0, "hafiza": 1, "hatirlatici": 1, "talimat": True
    }  # fmt: skip
    ysd, ykh, yhd = yeni
    liste = ysd.liste(7)
    assert liste[0]["baslik"] == "Kuantum" and liste[0]["sabit"] == 1
    assert [k["soru"] for k in ysd.yildizlilar(7)] == ["kuantum nedir"]
    assert ysd.belgeler(liste[0]["id"]) == [("not.pdf", "belge metni")]
    assert ykh.talimat(7) == "Kısa yaz" and len(yhd.bekleyenler(7)) == 1
    assert ysd.mesajlar(liste[0]["id"])[0]["ts"] == s["mesajlar"][0]["ts"]

    # aynı yedek ikinci kez: hiçbir şey çoğalmaz
    tekrar = yedek.ice_aktar(7, veri, *yeni)
    assert tekrar == {
        "sohbet": 0, "atlanan_sohbet": 1, "hafiza": 0, "hatirlatici": 0, "talimat": False
    }  # fmt: skip
    assert len(ysd.liste(7)) == 1 and len(yhd.bekleyenler(7)) == 1


@pytest.mark.parametrize(
    ("veri", "hata"),
    [
        ([], "değil"),
        ({"uygulama": "başka"}, "değil"),
        ({"uygulama": "BÖRÜ", "surum": 99}, "sürüm"),
        ({"uygulama": "BÖRÜ", "surum": 1, "sohbetler": "x"}, "bozuk"),
        ({"uygulama": "BÖRÜ", "surum": 1, "sohbetler": [{"mesajlar": "x"}]}, "bozuk"),
        ({"uygulama": "BÖRÜ", "surum": 1, "sohbetler": [{"mesajlar": [{"rol": "x"}]}]}, "bozuk"),
        (
            {
                "uygulama": "BÖRÜ",
                "surum": 1,
                "sohbetler": [{"mesajlar": [{"rol": "Sen", "metin": 5}]}],
            },
            "bozuk",
        ),
        (
            {"uygulama": "BÖRÜ", "surum": 1, "sohbetler": [{"mesajlar": [], "belgeler": [1]}]},
            "bozuk",
        ),
    ],
)
def test_bozuk_yedek(depolar, veri, hata):
    sd, kh, hd = depolar
    with pytest.raises(yedek.YedekHatasi, match=hata):
        yedek.ice_aktar(1, veri, sd, kh, hd)
    assert sd.liste(1) == []  # yarım bir şey eklenmez


def test_yedek_temizleme_ve_atlamalar(depolar):
    sd, kh, hd = depolar
    kh.talimat_yaz(1, "Mevcut tarz")
    veri = {
        "uygulama": "BÖRÜ",
        "surum": 1,
        "sohbetler": [
            {
                "baslik": "  ",
                "olusturma": "dün",
                "sabit": "evet",
                "mesajlar": [{"rol": "Sen", "metin": "a" * 300_000, "ts": "bozuk", "yildiz": "1"}],
                "belgeler": [{"ad": "b", "metin": "c", "sayfa": True}],
            }
        ],
        "hafiza": [{"metin": "şifrem 1234"}, "bozuk", {"metin": 5}, {"metin": "Kedisi var"}],
        "talimat": "Yeni tarz",
        "hatirlaticilar": [
            {"zaman": "2000-01-01T10:00:00", "metin": "geçmiş"},
            {"zaman": "saçma"},
            "bozuk",
        ],
    }
    sonuc = yedek.ice_aktar(1, veri, sd, kh, hd)
    assert sonuc["sohbet"] == 1 and sonuc["hafiza"] == 1 and sonuc["hatirlatici"] == 0
    assert sonuc["talimat"] is False and kh.talimat(1) == "Mevcut tarz"
    s = sd.liste(1)[0]
    assert s["baslik"] == "Sohbet" and s["sabit"] == 0
    m = sd.mesajlar(s["id"])[0]
    assert len(m["metin"]) == yedek.AZAMI_METIN and m["yildiz"] == 0


@pytest.fixture
def istemci(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client()


def test_yedek_uclari(istemci, monkeypatch, tmp_path):
    istemci.post("/ask", json={"text": "merhaba", "sohbet": None}, headers=H)
    r = istemci.get("/v1/yedek", headers=H)
    assert r.status_code == 200 and "boru-yedek-" in r.headers["Content-Disposition"]
    veri = r.get_json()
    assert len(veri["sohbetler"]) == 1
    # aynı cihaza yeniden yüklemek çoğaltmaz
    s = istemci.post("/v1/yedek", json=veri, headers=H).get_json()
    assert s["sohbet"] == 0 and s["atlanan_sohbet"] == 1
    veri["sohbetler"][0]["olusturma"] = "2020-01-01 10:00:00"
    assert istemci.post("/v1/yedek", json=veri, headers=H).get_json()["sohbet"] == 1
    assert len(istemci.get("/v1/sohbetler", headers=H).get_json()["sohbetler"]) == 2
    r = istemci.post("/v1/yedek", json={"uygulama": "x"}, headers=H)
    assert r.status_code == 400 and "değil" in r.get_json()["hata"]
    assert istemci.post("/v1/yedek", data="bozuk", headers=H).status_code == 400
    assert istemci.get("/v1/yedek").status_code == 401


def test_sayfada_yedek_ve_yazdir(istemci):
    html = istemci.get("/", headers=H).get_data(as_text=True)
    assert 'id="yedek-al"' in html and 'id="yedek-dosya"' in html and "dosyaKaydet" in html
    assert 'id="yazdir-ac"' in html and "BoruAndroid.yazdir" in html
