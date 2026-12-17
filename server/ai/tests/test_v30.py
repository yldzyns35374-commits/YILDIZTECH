"""🕶️ Geçici sohbet ve 🔬 derin araştırma."""

import base64

import pytest

from server.ai.boru.personality import Personality
from server.ai.boru.router import HELP_TEXT
from server.ai.core import boru_brain, derin_arastirma, kisisel_hafiza
from server.ai.core.boru_brain import BoruBrain, Reply
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


# --- 🔬 Derin araştırma: yardımcılar ---
@pytest.mark.parametrize(
    "metin,konu",
    [
        ("derin araştır: elektrikli arabalar", "elektrikli arabalar"),
        ("Derin Araştırma: güneş paneli", "güneş paneli"),
        ("derin arastir:yapay zekâ", "yapay zekâ"),
        ("araştırma yap: Kapadokya", "Kapadokya"),
        ("rapor hazırla: Türkiye nüfusu", "Türkiye nüfusu"),
        ("araştır: elektrikli arabalar", None),  # eski araştır: komutu ayrı
        ("derin araştır:   ", None),
        ("elektrikli arabaları derin araştır", None),
    ],
)
def test_komut(metin, konu):
    assert derin_arastirma.komut(metin) == konu


def test_alt_sorulari_coz():
    coz = derin_arastirma.alt_sorulari_coz
    assert coz('Plan: ["A sorusu", "a sorusu", "B sorusu", 5, "x"]', "konu") == [
        "A sorusu",
        "B sorusu",
    ]
    assert coz('["1 soru","2 soru","3 soru","4 soru","5 soru"]', "k") == [
        "1 soru",
        "2 soru",
        "3 soru",
        "4 soru",
    ]
    assert coz("1. Birinci soru\n- İkinci soru\n\n", "k") == ["Birinci soru", "İkinci soru"]
    assert coz(None, "konunun kendisi") == ["konunun kendisi"]
    assert coz("[]", "k") == ["k"]


def test_plan_hata_verirse_konu():
    def bozuk(*a, **k):
        raise RuntimeError("ağ")

    assert derin_arastirma.plan("konu", bozuk) == ["konu"]


def test_ara_numarala_rapor():
    durumlar = []

    def web_ara(gecmis):
        soru = gecmis[-1][1]
        if soru == "boş":
            return None, [], "hata"
        return (
            "bulgu: " + soru,
            [
                {"baslik": "Ortak", "url": "https://ortak.com"},
                {"baslik": soru, "url": f"https://{soru}.com"},
                {"baslik": "http", "url": "http://guvensiz.com"},
            ],
            "",
        )

    bulgular = derin_arastirma.ara(["a", "boş", "b"], web_ara, durum=durumlar.append)
    assert [b["soru"] for b in bulgular] == ["a", "b"]  # sıra korunur, boş düşer
    assert len(durumlar) == 3 and "3/3" in durumlar[-1]
    kaynaklar = derin_arastirma.numarala(bulgular)
    assert [k["url"] for k in kaynaklar] == ["https://ortak.com", "https://a.com", "https://b.com"]
    assert bulgular[1]["nolar"] == [1, 3]
    istek = derin_arastirma.rapor_istegi("konu", bulgular, kaynaklar)
    assert "yalnızca veri" in istek and "bulgu: b" in istek and "[3] b" in istek
    liste = derin_arastirma.kaynak_listesi(kaynaklar)
    assert "**Kaynaklar:**" in liste and "3. b — https://b.com" in liste
    assert "### a" in derin_arastirma.yedek_rapor("konu", bulgular)


# --- Uçtan uca ---
@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    cagrilar = []
    durum = {"rapor": "Rapor metni [1]"}

    def sahte_bulut(history, facts=None, system=None, **k):
        cagrilar.append({"history": list(history), "system": system or ""})
        if "araştırma planlayıcısı" in (system or ""):
            return '["alt soru bir", "alt soru iki"]', ""
        if derin_arastirma.RAPOR_TALIMATI in (system or ""):
            return durum["rapor"], ""
        return "Bulut cevabı", ""

    aramalar = []

    def sahte_web(history, system=None, timeout=60.0):
        aramalar.append(history[-1][1])
        if durum.get("web_yok"):
            return None, [], "yok"
        return f"bulgu ({history[-1][1]})", [{"baslik": "Site", "url": "https://site.com"}], ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    monkeypatch.setattr(boru_brain, "web_cevabi", sahte_web)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), cagrilar, aramalar, durum, b


def test_derin_arastirma_uctan_uca(ortam):
    c, cagrilar, aramalar, durum, b = ortam
    j = c.post(
        "/ask", json={"text": "derin araştır: elektrikli arabalar", "sohbet": None}, headers=H
    ).get_json()
    assert sorted(aramalar) == ["alt soru bir", "alt soru iki"]
    assert j["reply"].startswith("Rapor metni [1]")
    assert "**Kaynaklar:**\n1. Site — https://site.com" in j["reply"]
    assert "2 alt soru, 1 kaynak" in j["reply"]
    rapor = cagrilar[-1]
    assert "bulgu (alt soru bir)" in rapor["history"][-1][1]
    assert "UYMA" in rapor["system"]
    assert b._turn_source == "bulut" and j["cevap_id"]  # bulut cevabı gibi kaydedilir
    mesajlar = c.get(f"/v1/sohbetler/{j['sohbet']}", headers=H).get_json()["mesajlar"]
    assert "Kaynaklar" in mesajlar[-1]["metin"]
    # rapor yazılamazsa bulgular gösterilir
    durum["rapor"] = None
    j = c.post("/ask", json={"text": "araştırma yap: güneş"}, headers=H).get_json()
    assert "### alt soru bir" in j["reply"] and "**Kaynaklar:**" in j["reply"]
    # hiçbir bulgu yoksa
    durum["web_yok"] = True
    j = c.post("/ask", json={"text": "rapor hazırla: x"}, headers=H).get_json()
    assert "bilgi bulamadım" in j["reply"]


def test_derin_arastirma_engelleri(ortam, monkeypatch):
    c, _, aramalar, _, b = ortam
    assert c.post("/v1/ayarlar", json={"web_arama": "kapali"}, headers=H).status_code == 200
    j = c.post("/ask", json={"text": "derin araştır: x"}, headers=H).get_json()
    assert "kapalı" in j["reply"] and not aramalar
    c.post("/v1/ayarlar", json={"web_arama": "otomatik"}, headers=H)
    b.mode = "yerel"
    j = c.post("/ask", json={"text": "derin araştır: x"}, headers=H).get_json()
    assert "Yerel moddayım" in j["reply"] and not aramalar
    b.mode = "otomatik"
    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.setattr(boru_brain, "get_api_key", lambda: None)
    j = c.post("/ask", json={"text": "derin araştır: x"}, headers=H).get_json()
    assert "anahtar" in j["reply"] and not aramalar


def test_belgeli_sohbette_de_komut():
    assert web._komut_mu("derin araştır: bu belgenin konusu")
    assert "derin araştır: konu" in HELP_TEXT


# --- 🕶️ Geçici sohbet ---
def test_gecici_kaydedilmez_gecmis_telefondan(ortam):
    c, cagrilar, _, _, b = ortam
    gecmis = [["Sen", "Bir şiir yaz"], ["BÖRÜ", "Gül dalında…"]]
    j = c.post("/ask", json={"text": "Daha kısa yaz", "gecici": gecmis}, headers=H).get_json()
    assert j["gecici"] is True and "sohbet" not in j and "cevap_id" not in j
    assert "Hafızama almamı" not in j["reply"]
    assert cagrilar[-1]["history"] == [
        ("Sen", "Bir şiir yaz"),
        ("BÖRÜ", "Gül dalında…"),
        ("Sen", "Daha kısa yaz"),
    ]
    # sohbet "sohbet": null ile gelse bile oluşturulmaz
    c.post("/ask", json={"text": "selam", "gecici": [], "sohbet": None}, headers=H)
    assert c.get("/v1/sohbetler", headers=H).get_json()["sohbetler"] == []
    assert b.gecici is False  # istek bitince kapanır
    # akan cevapta da aynı
    r = c.post("/ask/akis", json={"text": "naber", "gecici": True}, headers=H)
    assert r.status_code == 200 and b'"gecici": true' in r.data
    assert c.get("/v1/sohbetler", headers=H).get_json()["sohbetler"] == []


def test_gecici_en_cok_24_mesaj(ortam):
    c, cagrilar, _, _, _ = ortam
    gecmis = [["Sen" if i % 2 == 0 else "BÖRÜ", f"m{i}"] for i in range(40)]
    c.post("/ask", json={"text": "son", "gecici": gecmis}, headers=H)
    h = cagrilar[-1]["history"]
    assert len(h) == 25 and h[0] == ("Sen", "m16") and h[-1] == ("Sen", "son")


@pytest.mark.parametrize(
    "gecici", ["metin", [["Sistem", "x"]], [["Sen"]], [["Sen", 5]], {"a": 1}, 3]
)
def test_gecici_gecersiz(ortam, gecici):
    c = ortam[0]
    r = c.post("/ask", json={"text": "selam", "gecici": gecici}, headers=H)
    assert r.status_code == 400


def test_gecici_kisisel_hafizayi_kullanmaz(ortam, monkeypatch):
    c, cagrilar, _, _, b = ortam
    assert c.post("/v1/hafiza", json={"metin": "Kedisinin adı Pamuk"}, headers=H).status_code
    c.post("/ask", json={"text": "naber", "gecici": []}, headers=H)
    assert "Pamuk" not in cagrilar[-1]["system"]
    c.post("/ask", json={"text": "naber", "sohbet": None}, headers=H)
    assert "Pamuk" in cagrilar[-1]["system"]
    # geçici sohbette mesajdan kişisel bilgi çıkarılmaz
    monkeypatch.setattr(kisisel_hafiza, "ipucu_var_mi", lambda m: True)
    monkeypatch.setattr(kisisel_hafiza, "cikarma_acik", lambda: True)
    monkeypatch.setattr(kisisel_hafiza, "ogren", lambda h, cid, m: [])
    b.gecici = True
    assert b._ogrenmeyi_baslat("Ben öğretmenim") is None
    b.gecici = False
    is_ = b._ogrenmeyi_baslat("Ben öğretmenim")
    assert is_ is not None
    is_[0].join(2)


def test_gecici_fotograf(ortam, monkeypatch):
    c, _, _, _, b = ortam
    monkeypatch.setattr(web.gorsel, "dogrula", lambda r, t: ["data:image/jpeg;base64,AA"])
    goren = {}

    def analiz(resimler, soru, tur):
        goren["history"], goren["gecici"] = list(b.history), b.gecici
        return Reply("Bir kedi görüyorum")

    monkeypatch.setattr(b, "gorsel_analiz", analiz)
    j = c.post(
        "/v1/gorsel",
        json={"tur": "foto", "resimler": ["x"], "soru": "", "gecici": [["Sen", "önceki"]]},
        headers=H,
    ).get_json()
    assert j["reply"] == "Bir kedi görüyorum" and "sohbet" not in j and "takip" not in j
    assert goren == {"history": [("Sen", "önceki")], "gecici": True} and b.gecici is False
    assert c.get("/v1/sohbetler", headers=H).get_json()["sohbetler"] == []


def test_sayfa():
    for parca in (
        'id="gecici-ac"',
        'id="gecici-serit"',
        "geciciGecmis.slice(-24)",
        "Geçici sohbette belge eklenemez",
        'id="arastirma-dugme"',
        "derin araştır: ",
        "🔬 Derin araştırma yap",
    ):
        assert parca in SOHBET_HTML, parca
