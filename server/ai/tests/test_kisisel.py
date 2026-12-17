"""Kişisel hafıza, düzenle / yeniden üret, sohbet arama-adlandırma, çoklu belge. Ağ taklit edilir."""

import base64
import threading

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import ayarlar, cloud, kisisel_hafiza
from server.ai.core.boru_brain import BoruBrain, Reply
from server.ai.core.kisisel_hafiza import HafizaHatasi, KisiselHafiza
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.dil.temel import ModelCevabi
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


class SahteModel:
    def __init__(self):
        self.mesajlar = None
        self.cevap = "tamam"

    def hazir_mi(self):
        return True

    def tamamla(self, mesajlar, zaman_asimi=30.0):
        self.mesajlar = mesajlar
        return ModelCevabi(self.cevap, "", "sahte")

    def akis(self, mesajlar, parca, iptal, zaman_asimi=60.0):
        self.mesajlar = mesajlar
        parca(self.cevap)
        return ModelCevabi(self.cevap, "", "sahte")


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


def _cihaz(depo):
    kod = depo.eslestirme_kodu_olustur("Tablet", kapsamlar=["sohbet"])
    return {"Authorization": f"Bearer {depo.eslestir(kod)[1]}"}


# --- depo ---
def test_hafiza_deposu(veri):
    h = KisiselHafiza()
    b = h.ekle(None, "  izmir'de yaşıyor ")
    assert b["metin"] == "İzmir'de yaşıyor" and b["kaynak"] == "elle"
    assert h.ekle(None, "İZMİR'DE YAŞIYOR.") is None  # aynısı
    assert h.ekle(7, "Kedisi var", "otomatik")["kaynak"] == "otomatik"
    assert [x["metin"] for x in h.liste(None)] == ["İzmir'de yaşıyor"]
    assert len(h.liste(7)) == 1  # cihazlar birbirini görmez
    assert h.guncelle(None, b["id"], "Ankara'da yaşıyor") and not h.guncelle(7, b["id"], "x")
    assert h.unut(None, "ankara") == ["Ankara'da yaşıyor"] and h.unut(None, "a") == []
    assert not h.sil(None, b["id"]) and h.hepsini_sil(7) == 1
    for hatali in ("", "x" * 201, "şifrem kurt123", "kartım 4543 1234 5678 9012", "IBAN TR12 0006"):
        with pytest.raises(HafizaHatasi):
            h.ekle(None, hatali)


def test_hafiza_siniri_once_otomatigi_dusurur(veri, monkeypatch):
    monkeypatch.setattr(kisisel_hafiza, "AZAMI_BILGI", 3)
    h = KisiselHafiza()
    h.ekle(None, "elle bir")
    h.ekle(None, "oto bir", "otomatik")
    h.ekle(None, "elle iki")
    h.ekle(None, "elle üç")
    assert [b["metin"] for b in h.liste(None)] == ["Elle bir", "Elle iki", "Elle üç"]
    h.ekle(None, "elle dört")
    assert [b["metin"] for b in h.liste(None)] == ["Elle iki", "Elle üç", "Elle dört"]


def test_baglam_ve_sinir(veri, monkeypatch):
    h = KisiselHafiza()
    assert h.baglam(None) == ""
    for i in range(5):
        h.ekle(None, f"bilgi numarası {i}")
    assert "HATIRLADIKLARIN" in h.baglam(None) and "- Bilgi numarası 4" in h.baglam(None)
    monkeypatch.setattr(kisisel_hafiza, "BAGLAM_SINIRI", 40)
    metin = h.baglam(None)
    assert "numarası 4" in metin and "numarası 0" not in metin  # en yeniler öncelikli


def test_mod_ve_ipucu(veri, monkeypatch):
    assert kisisel_hafiza.mod() == "otomatik"
    ayarlar.yaz(kisisel_hafiza="kapali")
    assert kisisel_hafiza.mod() == "kapali"
    ayarlar.yaz(kisisel_hafiza="saçma")
    assert kisisel_hafiza.mod() == "otomatik"
    assert kisisel_hafiza.ipucu_var_mi("Ben İzmir'de yaşıyorum")
    assert kisisel_hafiza.ipucu_var_mi("Öğretmenim ve iki kedim var")
    for olmaz in ("Nerede yaşıyorum?", "kısa", "ara: dolar", "Türkiye'nin başkenti Ankara"):
        assert not kisisel_hafiza.ipucu_var_mi(olmaz), olmaz


def test_cikar_json_ve_dogrulama(veri, monkeypatch):
    gelen = {}

    class Model:
        def __init__(self, **k):
            gelen.update(k)

        def tamamla(self, mesajlar, zaman_asimi=12):
            gelen["mesajlar"] = mesajlar
            return ModelCevabi(
                'Tamam: {"bilgiler": ["Öğretmen", 5, "Kedisi var"], "eskiyen": [3, "99", "x"]}',
                "",
                "s",
            )

    monkeypatch.setattr("server.ai.dil.groq.GroqModeli", Model)
    sonuc = kisisel_hafiza.cikar("ben öğretmenim", [{"id": 3, "metin": "Mühendis"}])
    assert sonuc == {"bilgiler": ["Öğretmen", "Kedisi var"], "eskiyen": [3]}
    assert gelen["model"] == kisisel_hafiza.CIKARMA_MODELI
    assert "3. Mühendis" in gelen["mesajlar"][1]["content"]
    for bozuk in ("yok", "{bozuk", "[1]"):
        monkeypatch.setattr(
            Model, "tamamla", lambda self, m, zaman_asimi=12, b=bozuk: ModelCevabi(b, "", "s")
        )
        assert kisisel_hafiza.cikar("x", []) == {"bilgiler": [], "eskiyen": []}


def test_ogren_eskiyeni_siler(veri, monkeypatch):
    monkeypatch.delenv("BORU_KISISEL_CIKARMA")
    h = KisiselHafiza()
    eski = h.ekle(None, "İstanbul'da yaşıyor", "otomatik")
    monkeypatch.setattr(
        kisisel_hafiza,
        "cikar",
        lambda m, b: {"bilgiler": ["Ankara'da yaşıyor", "şifresi 1234"], "eskiyen": [eski["id"]]},
    )
    eklenen = kisisel_hafiza.ogren(h, None, "Artık Ankara'da yaşıyorum")
    assert [b["metin"] for b in eklenen] == ["Ankara'da yaşıyor"]
    assert [b["metin"] for b in h.liste(None)] == ["Ankara'da yaşıyor"]
    # hassas mesaj, soru ya da kapalı ayar: modele hiç gidilmez
    monkeypatch.setattr(kisisel_hafiza, "cikar", lambda m, b: pytest.fail("çağrılmamalı"))
    assert kisisel_hafiza.ogren(h, None, "benim şifrem kurt123 bunu kullanıyorum") == []
    assert kisisel_hafiza.ogren(h, None, "Nerede yaşıyorum?") == []
    ayarlar.yaz(kisisel_hafiza="elle")
    assert kisisel_hafiza.ogren(h, None, "Ben Bursa'da yaşıyorum") == []


# --- beyin ---
def test_hatirla_listele_unut_komutlari(beyin):
    b, _ = beyin
    r = b.handle("hatırla: kahveyi şekersiz içerim")
    assert "aklımda" in r.text and r.hafiza[0]["metin"] == "Kahveyi şekersiz içerim"
    assert "zaten" in b.handle("Bunu hatırla, kahveyi şekersiz içerim").text
    assert "saklamam" in b.handle("unutma: şifrem 12345678").text
    assert "Kahveyi şekersiz" in b.handle("Hakkımda ne biliyorsun?").text
    assert "Kahveyi" in b.handle("unut: kahve").text
    assert "bilmiyorum" in b.handle("hakkımda ne biliyorsun").text
    b.handle("hatırla: kedim var", cihaz_id=4)
    assert "bilmiyorum" in b.handle("hakkımda ne biliyorsun").text  # sahip görmez
    ayarlar.yaz(kisisel_hafiza="kapali")
    assert "kapalı" in b.handle("hakkımda ne biliyorsun", cihaz_id=4).text
    assert "1 bilgiyi" in b.handle("hakkımdakileri unut", cihaz_id=4).text
    assert "bulamadım" in b.handle("unut: yokolan").text


def test_bulut_hafizayi_kullanir_ve_ogrenir(beyin, monkeypatch):
    b, m = beyin
    b.kisisel.ekle(None, "Adı Yunus")
    b.handle("bana bir tavsiye ver lütfen")
    sistem = m.mesajlar[0]["content"]
    assert "HATIRLADIKLARIN" in sistem and "- Adı Yunus" in sistem
    ayarlar.yaz(kisisel_hafiza="kapali")
    b.handle("bana bir tavsiye daha ver")
    assert "HATIRLADIKLARIN" not in m.mesajlar[0]["content"]
    # otomatik öğrenme cevapla aynı anda çalışır, eklenenler cevapta döner
    ayarlar.yaz(kisisel_hafiza="otomatik")
    monkeypatch.delenv("BORU_KISISEL_CIKARMA")
    monkeypatch.setattr(kisisel_hafiza, "cikar", lambda m, b: {"bilgiler": ["Öğretmen"]})
    r = b.handle("ben öğretmenim, ders planı hazırlar mısın")
    assert [x["metin"] for x in r.hafiza] == ["Öğretmen"]
    b.mode = "yerel"
    assert b._ogrenmeyi_baslat("ben öğretmenim") is None


def test_ogrenme_hatasi_cevabi_bozmaz(beyin, monkeypatch):
    b, _ = beyin
    monkeypatch.delenv("BORU_KISISEL_CIKARMA")

    def patla(m, bl):
        raise RuntimeError("ağ yok")

    monkeypatch.setattr(kisisel_hafiza, "cikar", patla)
    r = b.handle("ben öğretmenim, ders planı hazırlar mısın")
    assert r.text.startswith("tamam") and r.hafiza == []
    # geç kalan çıkarma cevabı bekletmez
    olay = threading.Event()
    monkeypatch.setattr(kisisel_hafiza, "ogren", lambda *a: olay.wait(2) or [])
    is_ = b._ogrenmeyi_baslat("ben öğretmenim")
    assert b._ogrenmeyi_bitir(is_, Reply("x"), bekle=0.05).hafiza == []
    olay.set()
    assert b._ogrenmeyi_bitir(None, None) is None


def test_hafiza_okunamazsa_sistem_istemi_yine_kurulur(beyin, monkeypatch):
    b, _ = beyin

    def bozuk(_c):
        raise OSError("disk")

    monkeypatch.setattr(b.kisisel, "baglam", bozuk)
    assert b._sistem() == b.persona.system_prompt()


def test_belge_sor_cihaza_gore_hafiza(beyin):
    b, m = beyin
    b.kisisel.ekle(5, "Muhasebeci")
    b.belge_sor("özetle", "belge metni", cihaz_id=5)
    assert "Muhasebeci" in m.mesajlar[0]["content"]
    b.belge_sor("özetle", "belge metni")
    assert "Muhasebeci" not in m.mesajlar[0]["content"]


# --- sohbet deposu ---
def test_kes_ara_adlandir(veri):
    sd = SohbetDeposu()
    sid = sd.olustur(None, "İlk soru")
    s1 = sd.ekle(sid, "Sen", "İzmir'de hava nasıl")
    c1 = sd.ekle(sid, "BÖRÜ", "Güneşli")
    sd.ekle(sid, "Sen", "ya Ankara")
    assert sd.kes(sid, c1) is None and sd.kes(sid + 1, s1) is None  # cevap / başka sohbet
    assert [m["id"] for m in sd.mesajlar(sid)][:2] == [s1, c1]
    diger = sd.olustur(None, "Python")
    sd.ekle(diger, "Sen", "liste sıralama")
    sd.olustur(3, "İZMİR gezisi")  # başka cihaz
    assert [s["id"] for s in sd.ara(None, "izmir")] == [sid]
    assert sd.ara(None, "İZMİR")[0]["eslesme"].startswith("İzmir'de")
    assert sd.ara(None, "python")[0]["eslesme"] == ""  # yalnızca başlıkta
    assert sd.ara(None, "%") == sd.ara(None, "")  # joker karakterler etkisiz
    assert sd.kes(sid, s1) == "İzmir'de hava nasıl" and sd.mesajlar(sid) == []
    assert sd.yeniden_adlandir(sid, "  Hava   durumu ") == "Hava durumu"
    assert sd.liste(None)[-1]["baslik"] == "Hava durumu"


def test_kesit():
    from server.ai.core.sohbet_deposu import _kesit

    uzun = "a " * 60 + "hedef kelime " + "b " * 60
    k = _kesit(uzun, "HEDEF")
    assert k.startswith("…") and k.endswith("…") and "hedef" in k
    assert _kesit("kısa metin", "yok") == "kısa metin"


# --- web uç noktaları ---
def test_cevapta_kimlikler_ve_hafiza(ortam, monkeypatch):
    c, _b, _m, _ = ortam
    r = c.post("/ask", json={"text": "hatırla: çay severim", "sohbet": None}, headers=H).get_json()
    assert r["hafiza"][0]["metin"] == "Çay severim" and r["soru_id"] < r["cevap_id"]
    mesajlar = c.get(f"/v1/sohbetler/{r['sohbet']}", headers=H).get_json()["mesajlar"]
    assert [x["id"] for x in mesajlar] == [r["soru_id"], r["cevap_id"]]
    satirlar = c.post(
        "/ask/akis", json={"text": "selam nasılsın", "sohbet": r["sohbet"]}, headers=H
    ).get_data(as_text=True)
    assert '"soru_id"' in satirlar.splitlines()[-1]


def test_kes_ucu(ortam):
    c, *_ = ortam
    r = c.post("/ask", json={"text": "merhaba", "sohbet": None}, headers=H).get_json()
    sid = r["sohbet"]
    assert c.post(f"/v1/sohbetler/{sid}/kes", json={}, headers=H).status_code == 400
    assert c.post(f"/v1/sohbetler/{sid}/kes", json={"mesaj": True}, headers=H).status_code == 400
    yanlis = c.post(f"/v1/sohbetler/{sid}/kes", json={"mesaj": r["cevap_id"]}, headers=H)
    assert yanlis.status_code == 404
    assert c.post("/v1/sohbetler/9999/kes", json={"mesaj": 1}, headers=H).status_code == 404
    ok = c.post(f"/v1/sohbetler/{sid}/kes", json={"mesaj": r["soru_id"]}, headers=H)
    assert ok.get_json() == {"metin": "merhaba"}
    assert c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["mesajlar"] == []


def test_arama_ve_adlandirma_uclari(ortam):
    c, _b, _m, depo = ortam
    sid = c.post("/ask", json={"text": "kuantum nedir", "sohbet": None}, headers=H).get_json()[
        "sohbet"
    ]
    c.post("/ask", json={"text": "selam", "sohbet": None}, headers=H)
    bulunan = c.get("/v1/sohbetler?ara=KUANTUM", headers=H).get_json()
    assert [s["id"] for s in bulunan["sohbetler"]] == [sid] and bulunan["ara"] == "KUANTUM"
    assert len(c.get("/v1/sohbetler", headers=H).get_json()["sohbetler"]) == 2
    assert c.patch(f"/v1/sohbetler/{sid}", json={"baslik": " "}, headers=H).status_code == 400
    r = c.patch(f"/v1/sohbetler/{sid}", json={"baslik": "Fizik"}, headers=H).get_json()
    assert r == {"baslik": "Fizik"}
    # başka cihaz bu sohbete dokunamaz
    t = _cihaz(depo)
    assert c.patch(f"/v1/sohbetler/{sid}", json={"baslik": "x"}, headers=t).status_code == 404


def test_hafiza_uclari(ortam):
    c, _b, _m, depo = ortam
    assert c.get("/v1/hafiza", headers=H).get_json() == {"bilgiler": [], "mod": "otomatik"}
    b = c.post("/v1/hafiza", json={"metin": "Kedim Pamuk"}, headers=H)
    assert b.status_code == 201
    bid = b.get_json()["id"]
    assert c.post("/v1/hafiza", json={"metin": "kedim pamuk"}, headers=H).status_code == 409
    assert c.post("/v1/hafiza", json={"metin": "pin 1234"}, headers=H).status_code == 400
    assert c.patch(f"/v1/hafiza/{bid}", json={"metin": ""}, headers=H).status_code == 400
    assert c.patch(f"/v1/hafiza/{bid}", json={"metin": "Kedim Tekir"}, headers=H).status_code == 200
    t = _cihaz(depo)
    assert c.get("/v1/hafiza", headers=t).get_json()["bilgiler"] == []  # cihazlar ayrı
    assert c.delete(f"/v1/hafiza/{bid}", headers=t).status_code == 404
    c.post("/v1/hafiza", json={"metin": "Tablet bilgisi"}, headers=t)
    assert c.delete("/v1/hafiza", headers=H).get_json() == {"silinen": 1}
    assert len(c.get("/v1/hafiza", headers=t).get_json()["bilgiler"]) == 1
    assert c.delete(f"/v1/hafiza/{bid}", headers=H).status_code == 404


def test_hafiza_ayari(ortam):
    c, _b, _m, depo = ortam
    a = c.get("/v1/ayarlar", headers=H).get_json()
    assert a["kisisel_hafiza"] == "otomatik" and "kapali" in a["kisisel_hafiza_modlari"]
    assert c.post("/v1/ayarlar", json={"kisisel_hafiza": "x"}, headers=H).status_code == 400
    r = c.post("/v1/ayarlar", json={"kisisel_hafiza": "elle"}, headers=H)
    assert r.get_json()["kisisel_hafiza"] == "elle"
    t = _cihaz(depo)
    assert c.post("/v1/ayarlar", json={"kisisel_hafiza": "kapali"}, headers=t).status_code == 403


def test_coklu_belge_sessiz(ortam):
    c, _b, m, _ = ortam
    m.cevap = "İki belge özeti."
    v1 = base64.b64encode(b"Kurtlar suru halinde yasar.").decode()
    v2 = base64.b64encode(b"Kartallar yuksekte ucar.").decode()
    r1 = c.post("/v1/belge", json={"ad": "a.txt", "veri": v1, "sessiz": True}, headers=H)
    d1 = r1.get_json()
    assert d1["reply"] == "" and m.mesajlar is None
    r2 = c.post("/v1/belge", json={"ad": "b.txt", "veri": v2, "sohbet": d1["sohbet"]}, headers=H)
    assert r2.get_json()["reply"].startswith("İki belge özeti.")
    icerik = " ".join(x["content"] for x in m.mesajlar)
    assert "Kurtlar" in icerik and "Kartallar" in icerik and "Yüklediğim belgeleri" in icerik
    mesajlar = c.get(f"/v1/sohbetler/{d1['sohbet']}", headers=H).get_json()["mesajlar"]
    assert [x["rol"] for x in mesajlar] == ["Sen", "Sen", "BÖRÜ"]
