"""🧠 Önceki sohbetleri hatırlama ve 🗄️ sohbet arşivi."""

import base64

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, gecmis_hatirla, yedek
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.hatirlatici import HatirlaticiDeposu
from server.ai.core.kisisel_hafiza import KisiselHafiza
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


@pytest.mark.parametrize(
    "metin",
    [
        "Geçen sefer konuştuğumuz mercimek çorbası tarifi neydi?",
        "daha önce sana sormuştum, Python ödevi",
        "Hatırlıyor musun bana kitap önermiştin",
        "önceki sohbette verdiğin plan",
        "Kapadokya gezisi hakkında konuşmuştuk",
    ],
)
def test_tetik_var(metin):
    assert gecmis_hatirla.tetik_mi(metin)


@pytest.mark.parametrize("metin", ["mercimek çorbası tarifi ver", "daha iyi bir yol var mı", ""])
def test_tetik_yok(metin):
    assert not gecmis_hatirla.tetik_mi(metin)


def test_kelimeler():
    k = gecmis_hatirla.kelimeler("Geçen sefer konuştuğumuz mercimek çorbası tarifi neydi?")
    assert k == ["merci", "corba", "tarif"]
    assert gecmis_hatirla.kelimeler("daha önce sormuştum") == []
    assert "odev2" in gecmis_hatirla.kelimeler("önceki sohbette ödev2 dosyası")


def _sohbet(sd, cihaz, baslik, ciftler):
    sid = sd.olustur(cihaz, baslik)
    for soru, cevap in ciftler:
        sd.ekle(sid, "Sen", soru)
        sd.ekle(sid, "BÖRÜ", cevap)
    return sid


def test_bul_ve_baglam(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    corba = _sohbet(
        sd,
        1,
        "Çorba",
        [
            (
                "Mercimek çorbası nasıl yapılır?",
                "1 su bardağı kırmızı mercimek, 1 soğan…" + "x" * 900,
            ),
            ("teşekkürler", "Afiyet olsun"),
        ],
    )
    _sohbet(sd, 1, "Kek", [("Kek tarifi", "3 yumurta, 1 bardak şeker")])
    _sohbet(sd, 2, "Başka cihaz", [("Mercimek çorbası", "GIZLI")])
    simdiki = _sohbet(sd, 1, "Şimdiki", [("mercimek çorbası tarifi?", "burada")])
    parcalar = gecmis_hatirla.bul(
        sd, 1, simdiki, "Geçen sefer konuştuğumuz mercimek çorbası tarifi"
    )
    assert [p["sohbet"] for p in parcalar] == [corba]  # bu sohbet ve başka cihaz hariç
    p = parcalar[0]
    assert p["soru"] == "Mercimek çorbası nasıl yapılır?" and len(p["cevap"]) <= 700
    assert p["baslik"] == "Çorba" and len(p["tarih"]) == 10
    b = gecmis_hatirla.baglam(parcalar)
    assert "ÖNCEKİ SOHBETLERİNDEN" in b and "«Çorba»" in b and "uydurma" in b
    assert gecmis_hatirla.baglam([]) == ""
    assert gecmis_hatirla.bul(sd, 1, simdiki, "daha önce sormuştum") == []
    assert gecmis_hatirla.bul(sd, 1, simdiki, "daha önce konuştuğumuz uzay roketi") == []
    # cevapta geçen kelime de bulunur (soru eşleşmese de)
    parcalar = gecmis_hatirla.bul(sd, 1, None, "önceki sohbette verdiğin yumurta miktarı")
    assert parcalar[0]["baslik"] == "Kek" and parcalar[0]["soru"] == "Kek tarifi"


def test_arsiv_deposu(tmp_path):
    sd = SohbetDeposu(tmp_path / "s.db")
    a = _sohbet(sd, 1, "A", [("a", "b")])
    b = _sohbet(sd, 1, "B", [("c", "d")])
    sd.sabitle(a, True)
    sd.arsivle(a, True)
    assert [s["id"] for s in sd.liste(1)] == [b]
    arsiv = sd.liste(1, arsiv=True)
    assert [s["id"] for s in arsiv] == [a] and arsiv[0]["sabit"] == 0  # sabitleme kalktı
    assert sd.arsiv_adedi(1) == 1 and sd.arsiv_adedi(2) == 0
    sd.ekle(a, "Sen", "yeni mesaj")  # yazınca arşivden çıkar
    assert sd.arsiv_adedi(1) == 0
    sd.arsivle(b, True)
    kh, hd = KisiselHafiza(tmp_path / "k.db"), HatirlaticiDeposu(tmp_path / "h.db")
    veri = yedek.disa_aktar(1, sd, kh, hd)
    yeni = SohbetDeposu(tmp_path / "y.db")
    yedek.ice_aktar(3, veri, yeni, kh, hd)
    assert [s["baslik"] for s in yeni.liste(3, arsiv=True)] == ["B"]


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
    return web.app.test_client(), sistemler, b


def test_gecmis_sohbet_uctan_uca(ortam):
    c, sistemler, b = ortam
    j = c.post(
        "/ask", json={"text": "Kapadokya gezisi için plan yap", "sohbet": None}, headers=H
    ).get_json()
    eski = j["sohbet"]
    r = c.post(
        "/ask",
        json={"text": "Geçen sefer konuştuğumuz Kapadokya gezisi planı neydi?", "sohbet": None},
        headers=H,
    ).get_json()
    assert "ÖNCEKİ SOHBETLERİNDEN" in sistemler[-1] and "Kapadokya gezisi için" in sistemler[-1]
    assert r["gecmis"] == [{"sohbet": eski, "baslik": j and r["gecmis"][0]["baslik"]}]
    # sonraki normal mesajda eklenmez
    c.post("/ask", json={"text": "teşekkürler, peki bütçe?", "sohbet": r["sohbet"]}, headers=H)
    assert "ÖNCEKİ SOHBETLERİNDEN" not in sistemler[-1]
    # ayar kapalıyken bakılmaz
    assert c.post("/v1/ayarlar", json={"gecmis_sohbet": "kapali"}, headers=H).status_code == 200
    assert c.get("/v1/ayarlar", headers=H).get_json()["gecmis_sohbet"] == "kapali"
    r = c.post(
        "/ask",
        json={"text": "Geçen sefer konuştuğumuz Kapadokya gezisi?", "sohbet": None},
        headers=H,
    ).get_json()
    assert "gecmis" not in r and "ÖNCEKİ SOHBETLERİNDEN" not in sistemler[-1]
    assert c.post("/v1/ayarlar", json={"gecmis_sohbet": "x"}, headers=H).status_code == 400
    c.post("/v1/ayarlar", json={"gecmis_sohbet": "acik"}, headers=H)
    # yerel modda bakılmaz
    b.mode = "yerel"
    r = c.post(
        "/ask", json={"text": "geçen sefer konuştuğumuz Kapadokya", "sohbet": None}, headers=H
    ).get_json()
    assert "gecmis" not in r


def test_arsiv_uclari(ortam):
    c, _, _ = ortam
    sid = c.post("/ask", json={"text": "kuantum nedir ki", "sohbet": None}, headers=H).get_json()[
        "sohbet"
    ]
    assert c.patch(f"/v1/sohbetler/{sid}", json={"arsiv": "evet"}, headers=H).status_code == 400
    assert c.patch(f"/v1/sohbetler/{sid}", json={"arsiv": True}, headers=H).get_json() == {
        "arsiv": True
    }
    j = c.get("/v1/sohbetler", headers=H).get_json()
    assert j["sohbetler"] == [] and j["arsiv_adedi"] == 1
    assert [s["id"] for s in c.get("/v1/sohbetler?arsiv=1", headers=H).get_json()["sohbetler"]] == [
        sid
    ]
    assert c.get(f"/v1/sohbetler/{sid}", headers=H).status_code == 200  # açılabilir
    c.patch(f"/v1/sohbetler/{sid}", json={"arsiv": False}, headers=H)
    assert c.get("/v1/sohbetler", headers=H).get_json()["arsiv_adedi"] == 0


def test_sayfa():
    for parca in ("gecmisCipi", "gecmis-ayar", "🗄️ Arşiv", "arsiv: !s.arsiv", "arsivModu"):
        assert parca in SOHBET_HTML, parca
