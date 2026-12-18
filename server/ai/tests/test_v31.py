"""🎓 Çalışma modu (test) ve 📝 düzenleme alanı (tuval)."""

import base64
import json
import random
import re

import pytest

from server.ai.boru.personality import Personality
from server.ai.boru.router import HELP_TEXT
from server.ai.core import boru_brain, calisma, tuval
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}


def _soru(no, dogru=0):
    return {
        "soru": f"Soru {no}?",
        "secenekler": [f"doğru {no}", f"yanlış {no}a", f"yanlış {no}b", f"yanlış {no}c"],
        "dogru": dogru,
        "aciklama": f"Çünkü {no}.",
    }


def _test_json(n=5, baslik="Fotosentez"):
    return (
        "İşte test:\n```json\n"
        + json.dumps(
            {"baslik": baslik, "sorular": [_soru(i) for i in range(1, n + 1)]}, ensure_ascii=False
        )
        + "\n```"
    )


# --- 🎓 yardımcılar ---
@pytest.mark.parametrize(
    "metin,beklenen",
    [
        ("test hazırla: fotosentez", ("fotosentez", 5)),
        ("Test hazirla: 10 soruluk Osmanlı tarihi", ("10 soruluk Osmanlı tarihi", 10)),
        ("sınav hazırla: 2 soru kesirler", ("2 soru kesirler", 3)),  # en az 3
        ("quiz: 50 tane hayvan", ("50 tane hayvan", 10)),  # en çok 10
        ("beni test et: ingilizce", ("ingilizce", 5)),
        ("test hazırla:", ("", 5)),
        ("fotosentez testi hazırla", None),
        ("test: x", None),
    ],
)
def test_komut(metin, beklenen):
    assert calisma.komut(metin) == beklenen


def test_coz_karistirir_ve_denetler():
    veri = json.loads(_test_json(3)[_test_json(3).find("{") : _test_json(3).rfind("}") + 1])
    veri["sorular"] += [
        {"soru": "Soru 1?", "secenekler": ["a", "b"], "dogru": 0},  # tekrar
        {"soru": "Bozuk", "secenekler": ["a", "b"], "dogru": 5},
        {"soru": "Aynı şık", "secenekler": ["a", "A"], "dogru": 0},
        {"soru": "Bool", "secenekler": ["a", "b"], "dogru": True},
        "metin",
    ]
    test = calisma.coz(json.dumps(veri), 10, random.Random(3))
    assert [s["soru"] for s in test["sorular"]] == ["Soru 1?", "Soru 2?", "Soru 3?"]
    for i, s in enumerate(test["sorular"], 1):
        assert s["secenekler"][s["dogru"]] == f"doğru {i}" and len(s["secenekler"]) == 4
    # karıştırma: doğru şık her zaman ilk değil
    cok = calisma.coz(_test_json(10), 10, random.Random(1))
    assert {s["dogru"] for s in cok["sorular"]} != {0}
    assert calisma.coz(_test_json(10), 4)["sorular"][-1]["soru"] == "Soru 4?"
    assert calisma.coz("json yok", 5) is None
    assert calisma.coz('{"sorular": []}', 5) is None


def test_hazirla_bir_kez_daha_dener():
    cevaplar = iter([("bozuk", ""), (_test_json(5), "")])
    istekler = []

    def sor(history, facts, system=None):
        istekler.append((history[-1][1], system))
        return next(cevaplar)

    test, hata = calisma.hazirla("fotosentez", 5, sor, kaynak="Yapraklar ışık alır.")
    assert test and not hata and len(istekler) == 2
    assert "KAYNAK METİN" in istekler[0][0] and "Yapraklar" in istekler[0][0]
    assert "5 soru" in istekler[0][1]
    test, hata = calisma.hazirla("x", 5, lambda h, f, system=None: (None, "HTTP 429"))
    assert test is None and hata == "HTTP 429"
    b = calisma.blok({"baslik": "T", "sorular": [_soru(1)]})
    assert b.startswith("🎓 **T**") and "```boru-test\n{" in b and "\n\n(" not in b


# --- 📝 tuval yardımcıları ---
def test_tuval_secili_kisim():
    metin = "Birinci cümle. İkinci cümle uzun mu uzun. Üçüncü."
    bas = metin.index("İkinci")
    son = metin.index(" Üçüncü")
    istekler = []

    def sor(history, facts, system=None):
        istekler.append(history[-1][1])
        return "```\n«İkinci kısa.»\n```", ""

    sonuc, _ = tuval.duzenle(metin, "kısalt", (bas, son), sor)
    assert sonuc["metin"] == "Birinci cümle. İkinci kısa. Üçüncü."
    assert sonuc["metin"][sonuc["bas"] : sonuc["son"]] == "İkinci kısa."
    assert "[[SEÇİM]]İkinci cümle uzun mu uzun.[[/SEÇİM]]" in istekler[0]
    tam, _ = tuval.duzenle(metin, "resmi yap", None, lambda h, f, system=None: ("YENİ", ""))
    assert tam == {"metin": "YENİ", "bas": 0, "son": 4}
    assert tuval.duzenle(metin, "x", None, lambda h, f, system=None: ("  ", "boş")) == (
        None,
        "boş",
    )


@pytest.mark.parametrize(
    "metin,talimat,bas,son",
    [
        ("", "kısalt", None, None),
        ("x" * 20001, "kısalt", None, None),
        ("metin", "", None, None),
        ("metin", "a" * 1001, None, None),
        ("metin", "kısalt", 3, 2),
        ("metin", "kısalt", 0, 99),
        ("metin", "kısalt", 0, None),
        ("metin", "kısalt", True, 3),
    ],
)
def test_tuval_dogrula_hatalar(metin, talimat, bas, son):
    with pytest.raises(tuval.TuvalHatasi):
        tuval.dogrula(metin, talimat, bas, son)


def test_tuval_bos_secim_tamami():
    assert tuval.dogrula("a   b", "x", 1, 3)[2] is None


# --- uçtan uca ---
@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    cagrilar = []

    def sahte_bulut(history, facts=None, system=None, **k):
        cagrilar.append({"history": list(history), "system": system or ""})
        if "ÇOKTAN SEÇMELİ" in (system or ""):
            return _test_json(int(re.search(r"Soru sayısı: (\d+)", history[-1][1]).group(1))), ""
        if "METİN DÜZENLEYİCİSİ" in (system or ""):
            return "DÜZENLENDİ", ""
        return "Bulut cevabı", ""

    monkeypatch.setattr(boru_brain, "ask_cloud", sahte_bulut)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), cagrilar, b


def _blok_testi(reply):
    m = re.search(r"```boru-test\n(.*)\n```", reply, re.S)
    return json.loads(m.group(1))


def test_test_uctan_uca(ortam):
    c, cagrilar, b = ortam
    j = c.post(
        "/ask", json={"text": "test hazırla: 4 soruluk fotosentez", "sohbet": None}, headers=H
    ).get_json()
    test = _blok_testi(j["reply"])
    assert test["baslik"] == "Fotosentez" and len(test["sorular"]) == 4
    assert "Şıklara dokunarak" in j["reply"] and j["cevap_id"]
    assert "Konu: 4 soruluk fotosentez" in cagrilar[-1]["history"][-1][1]
    assert "KAYNAK METİN" not in cagrilar[-1]["history"][-1][1]
    assert "oneri" not in j  # teste devam önerisi istenmez
    # konu yok, belge yok
    j = c.post("/ask", json={"text": "test hazırla:"}, headers=H).get_json()
    assert "Hangi konuda" in j["reply"]
    b.mode = "yerel"
    j = c.post("/ask", json={"text": "test hazırla: x"}, headers=H).get_json()
    assert "Yerel moddayım" in j["reply"]


def test_test_belgeden(ortam):
    c, cagrilar, b = ortam
    veri = base64.b64encode("Mitokondri hücrenin enerji santralidir. ".encode() * 20).decode()
    j = c.post(
        "/v1/belge",
        json={"ad": "biyoloji.txt", "veri": veri, "soru": "", "sessiz": True, "sohbet": None},
        headers=H,
    ).get_json()
    sid = j["sohbet"]
    j = c.post("/ask", json={"text": "test hazırla:", "sohbet": sid}, headers=H).get_json()
    assert _blok_testi(j["reply"])["sorular"]
    istek = cagrilar[-1]["history"][-1][1]
    assert "KAYNAK METİN" in istek and "Mitokondri" in istek
    assert b.calisma_kaynagi == ""  # istekten sonra temizlenir


def test_tuval_ve_surum_kaydi(ortam):
    c, cagrilar, b = ortam
    j = c.post("/ask", json={"text": "bir yazı yaz", "sohbet": None}, headers=H).get_json()
    cid, sid = j["cevap_id"], j["sohbet"]
    r = c.post(
        "/v1/tuval",
        json={"metin": "Bir iki üç", "talimat": "kısalt", "bas": 4, "son": 7},
        headers=H,
    ).get_json()
    assert r == {"metin": "Bir DÜZENLENDİ üç", "bas": 4, "son": 14}
    assert "[[SEÇİM]]iki[[/SEÇİM]]" in cagrilar[-1]["history"][-1][1]
    assert c.post("/v1/tuval", json={"metin": "x", "talimat": ""}, headers=H).status_code == 400
    r = c.post(f"/v1/mesajlar/{cid}/surum", json={"metin": "Yeni hâli"}, headers=H).get_json()
    assert r["surum"] == 1 and r["surumler"][1] == "Yeni hâli"
    mesajlar = c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["mesajlar"]
    assert mesajlar[-1]["metin"] == "Yeni hâli" and len(mesajlar[-1]["surumler"]) == 2
    # sohbet düzenlenmiş hâliyle devam eder
    c.post("/ask", json={"text": "devam", "sohbet": sid}, headers=H)
    assert ("BÖRÜ", "Yeni hâli") in cagrilar[-1]["history"]
    # soru mesajı, olmayan mesaj, boş metin
    assert (
        c.post(f"/v1/mesajlar/{cid - 1}/surum", json={"metin": "x"}, headers=H).status_code == 404
    )
    assert c.post("/v1/mesajlar/9999/surum", json={"metin": "x"}, headers=H).status_code == 404
    assert c.post(f"/v1/mesajlar/{cid}/surum", json={"metin": " "}, headers=H).status_code == 400
    b.mode = "yerel"
    r = c.post("/v1/tuval", json={"metin": "a", "talimat": "b"}, headers=H)
    assert r.status_code == 409


def test_baska_cihazin_cevabi(ortam, tmp_path):
    c, _, _ = ortam
    j = c.post("/ask", json={"text": "selam", "sohbet": None}, headers=H).get_json()
    from server.ai.core.sohbet_deposu import SohbetDeposu

    assert SohbetDeposu().cevap_sahibi_mi(j["cevap_id"], None)
    assert not SohbetDeposu().cevap_sahibi_mi(j["cevap_id"], 42)


def test_komutlar_ve_sayfa():
    assert web._komut_mu("test hazırla: belgedeki konular")
    assert "test hazırla: konu" in HELP_TEXT
    for parca in (
        'id="test-dugme"',
        "'boru-test'",
        "function testKarti",
        "Yanlışları tekrar sor",
        'id="tuval"',
        "'/v1/tuval'",
        "/surum'",
        "Düzenleme alanında aç",
        "🎓 Beni test et",
    ):
        assert parca in SOHBET_HTML, parca
