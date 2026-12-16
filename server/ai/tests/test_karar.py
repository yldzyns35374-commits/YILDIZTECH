"""Faz 2: aday tabanlı karar çekirdeği, öğrenen başarı oranları, karar izi, dil soyutlaması."""

import pytest

from server.ai import dil
from server.ai.boru.personality import Personality
from server.ai.core import boru_brain
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.dil.temel import ModelCevabi, YokModel
from server.ai.karar import Aday, Algi, KararDeposu, Yonlendirici
from server.ai.karar.depo import IZ_SAKLAMA

ADIN_NE = "Ben BÖRÜ'yüm, Yunus'un asistanı"


@pytest.fixture(scope="module")
def clf():
    return IntentClassifier.load()


@pytest.fixture
def yeni_beyin(tmp_path, monkeypatch, clf):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("BORU_KARAR", raising=False)

    def _yap(**kw):
        return BoruBrain(
            SqliteMemory(tmp_path / "m.db"),
            classifier=clf,
            personality=Personality(tmp_path / "p.json"),
            **kw,
        )

    return _yap


# --- depo ---
def test_basari_onseli_ve_guncelleme(tmp_path):
    d = KararDeposu(tmp_path / "k.db")
    assert d.basari("hafiza", "diger") == pytest.approx(2 / 3)
    assert d.guncelle("hafiza", "diger", True) == pytest.approx(3 / 4)
    assert d.guncelle("hafiza", "diger", False) == pytest.approx(3 / 5)
    # Niyet bağlamı ayrı tutulur
    assert d.basari("hafiza", "kimlik") == pytest.approx(2 / 3)
    ozet = d.ozet()
    assert ozet == [
        {
            "motor": "hafiza",
            "niyet": "diger",
            "basari": 1,
            "basarisiz": 1,
            "oran": pytest.approx(0.6),
        }
    ]
    # Kalıcıdır: yeni bağlantı aynı değeri okur
    assert KararDeposu(tmp_path / "k.db").basari("hafiza", "diger") == pytest.approx(0.6)


def test_bellek_deposu_ve_iz_siniri():
    d = KararDeposu()
    assert d.path is None
    algi = Algi("x", "x", "x")
    y = Yonlendirici(d)
    for _ in range(IZ_SAKLAMA + 5):
        y.karar_ver(algi, [_motor("a", 0.5, "A")])
    izler = d.izler(son=IZ_SAKLAMA + 50)
    assert len(izler) == IZ_SAKLAMA
    assert izler[0]["secilen"] == "a" and izler[0]["adaylar"][0]["calisti"] is True
    d.kapat()
    d.kapat()  # ikinci kez sorun çıkarmaz


# --- yönlendirici ---
class _M:
    def __init__(self, ad, aday):
        self.ad, self._aday = ad, aday

    def oner(self, algi):
        if isinstance(self._aday, Exception):
            raise self._aday
        return self._aday


def _motor(ad, guven, cevap, **kw):
    return _M(ad, Aday(ad, guven, lambda: cevap, **kw))


def test_yonlendirici_puan_sirasi_ve_esitlik():
    y = Yonlendirici(KararDeposu())
    algi = Algi("x", "x", "x")
    k = y.karar_ver(algi, [_motor("a", 0.5, "A"), _motor("b", 0.9, "B"), _motor("c", 0.9, "C")])
    assert k.cevap == "B"  # eşitlikte önce verilen motor
    assert [p.aday.motor for p in k.siralama] == ["b", "c", "a"]
    # Maliyet ve bonus
    k = y.karar_ver(
        algi, [_motor("pahali", 0.9, "P", maliyet=1.0), _motor("kural", 0.5, "K", bonus=0.5)]
    )
    assert k.cevap == "K"


def test_yonlendirici_basarisiz_adaydan_sonrakine_gecer():
    y = Yonlendirici(KararDeposu())
    k = y.karar_ver(
        Algi("x", "x", "x"),
        [_motor("bulut", 0.9, None), _M("bozuk", RuntimeError("çöktü")), _motor("yedek", 0.1, "Y")],
    )
    assert k.cevap == "Y" and k.secilen.motor == "yedek" and k.basarisiz == ["bulut"]


def test_yonlendirici_ogrenilen_basariyi_kullanir():
    d = KararDeposu()
    y = Yonlendirici(d)
    algi = Algi("x", "x", "x", niyet="kimlik", niyet_guveni=0.95)
    motorlar = [_motor("sinir_agi", 0.95, "S"), _motor("hafiza", 0.8, "H")]
    assert y.karar_ver(algi, motorlar).cevap == "S"
    for _ in range(3):
        d.guncelle("sinir_agi", "kimlik", False)
    assert y.karar_ver(algi, motorlar).cevap == "H"
    # Öğrenmeyen motor başarı oranından etkilenmez
    d2 = KararDeposu()
    for _ in range(9):
        d2.guncelle("kural", "diger", False)
    p = Yonlendirici(d2).puanla(Algi("x", "x", "x"), [_motor("kural", 1.0, "K", ogrenir=False)])
    assert p[0].puan == 1.0 and p[0].basari == 1.0


def test_iz_yazilamazsa_cevap_yine_verilir():
    class Bozuk(KararDeposu):
        def iz_kaydet(self, karar):
            raise OSError("disk dolu")

    assert Yonlendirici(Bozuk()).karar_ver(Algi("x", "x", "x"), [_motor("a", 1, "A")]).cevap == "A"


# --- beyin ---
def test_adin_ne_hafizadan_gelir(yeni_beyin):
    """Faz 2'nin bitti ölçütü: öğretilmiş 'adın ne' artık sinir ağına gölgelenmez."""
    b = yeni_beyin()
    b.memory.set("adın ne", ADIN_NE)
    assert b.handle("adın ne").text == ADIN_NE
    assert b.handle("Adın ne?").text == ADIN_NE  # tam eşleşme normalize edilir
    neden = b.handle("neden").text
    assert "Son cevap: hafıza" in neden and "kayıt: 'adın ne'" in neden
    assert "sinir ağı[kimlik]" in neden and "çalıştırılmadı" in neden
    # 'neden' son cevabı değiştirmez: geri bildirim hâlâ hafıza kaydına gider
    assert "arttı" in b.handle("👍").text


def test_eski_mod_eski_davranisi_korur(yeni_beyin, monkeypatch):
    monkeypatch.setenv("BORU_KARAR", "eski")
    b = yeni_beyin()
    b.memory.set("adın ne", ADIN_NE)
    assert b.handle("adın ne").text != ADIN_NE  # bilinen eski sorun
    assert "Eski karar modu" in b.handle("neden").text
    assert b.handle("5 + 3").text == "5 + 3 = 8"
    assert b.son_karar is None


def test_neden_komuttan_ve_bilinmeyenden_sonra(yeni_beyin):
    b = yeni_beyin()
    assert "henüz" in b.handle("neden").text
    b.handle("öğret: renk ne = mavi")
    assert "komut" in b.handle("neden?").text
    b.handle("xqzw tamamen bilinmeyen")
    assert "hiçbir motor" in b.handle("niye").text


def test_zayif_guvenli_tam_eslesme_sinir_agini_gecmez(yeni_beyin):
    b = yeni_beyin()
    b.memory.set("adın ne", ADIN_NE, confidence=0.5)  # şüpheli kayıt
    assert b.handle("adın ne").text != ADIN_NE


def test_yaklasik_hafiza_sinir_agini_gecmez(yeni_beyin):
    b = yeni_beyin()
    b.memory.set("saat kaç acaba bugün", "bilmem")
    assert b.handle("saat kaç").text.startswith("Şu an saat")


def test_geri_bildirim_motoru_ogretir(yeni_beyin):
    b = yeni_beyin()
    b.memory.set("kurucu kim", "Yunus")
    b.handle("kurucu kim")
    assert b._son_secim == ("hafiza", "diger")
    b.handle("👍")
    assert b.karar_deposu.basari("hafiza", "diger") == pytest.approx(3 / 4)
    b.handle("kurucu kim")
    b.handle("yanlış: Yunus Yıldız")
    assert b.karar_deposu.basari("hafiza", "diger") == pytest.approx(3 / 5)
    assert "hafıza / diger" in b.handle("karar özeti").text
    # Kural cevapları öğrenmeye girmez
    b.handle("5 + 3")
    b.handle("👎")
    assert all(r["motor"] != "kural" for r in b.karar_deposu.ozet())


def test_duzelt_sinir_agi_hatasini_ogrenir(yeni_beyin, monkeypatch):
    b = yeni_beyin()
    monkeypatch.setattr(boru_brain, "add_example", lambda *a: "eklendi")
    b.handle("selamlar")
    secim = b._son_secim
    assert secim[0] == "sinir_agi"
    b.handle("düzelt: selamlar = selam")
    assert b.karar_deposu.basari(*secim) == pytest.approx(2 / 4)


def test_karar_ozeti_bos(yeni_beyin):
    assert "eşit" in yeni_beyin().handle("karar özeti").text


def test_karar_izi_hafiza_veritabaninda(yeni_beyin):
    b = yeni_beyin()
    assert b.karar_deposu.path == b.memory.path
    b.handle("5 + 3")
    iz = b.karar_deposu.izler(1)[0]
    assert iz["metin"] == "5 + 3" and iz["secilen"] == "kural"


def test_bulut_hatasi_bilinmeyen_cevapta_gorunur(yeni_beyin, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: False)
    b = yeni_beyin()
    r = b.handle("xqzw bilinmeyen")
    assert "Buluta ulaşamadım" not in r.text  # çevrimdışı: hata değil
    assert "bulut 0.18 (cevap veremedi)" in b.handle("neden").text


def test_bulut_modu_yaklasik_hafizayi_gecer(yeni_beyin, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: ("Buluttan.", ""))
    b = yeni_beyin(mode="bulut")
    b.memory.set("türkiye başkent şehri", "Ankara")
    assert b.handle("başkent neresi").text == "Buluttan."
    b.mode = "otomatik"
    assert b.handle("başkent neresi").text == "Ankara"


def test_bir_motorun_hatasi_cevabi_dusurmez(yeni_beyin, monkeypatch):
    b = yeni_beyin()

    def bozuk(algi):
        raise RuntimeError("motor çöktü")

    monkeypatch.setattr(b, "_m_hafiza", bozuk)
    assert b.handle("5 + 3").text == "5 + 3 = 8"


# --- dil soyutlaması ---
class _Model:
    def __init__(self, ad, yerel, hazir):
        self.ad, self.yerel, self._hazir = ad, yerel, hazir
        self.yetenekler = frozenset({"sohbet"})

    def hazir_mi(self):
        return self._hazir

    def tamamla(self, mesajlar, zaman_asimi=30.0):
        return ModelCevabi("tamam", "", self.ad)


def test_dil_secimi_politikasi():
    bulut, yerel = _Model("bulut", False, True), _Model("yerel", True, True)
    assert dil.sec(adaylar=[bulut, yerel]) is bulut
    # Gizli bağlam asla buluta gitmez
    assert dil.sec(gizli=True, adaylar=[bulut, yerel]) is yerel
    assert isinstance(dil.sec(gizli=True, adaylar=[bulut]), YokModel)
    assert dil.sec(adaylar=[_Model("x", True, False), bulut]) is bulut


def test_yok_model_ve_groq_hazirlik(monkeypatch):
    y = YokModel()
    assert not y.hazir_mi() and not y.tamamla([]).basarili
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    g = dil.GroqModeli()
    assert not g.hazir_mi() and g.tamamla([]).hata == "GROQ_API_KEY yok"
    assert isinstance(dil.sec(), YokModel)
    monkeypatch.setenv("GROQ_API_KEY", "k")
    assert isinstance(dil.sec(), dil.GroqModeli) and not dil.sec().yerel
    assert dil.GroqModeli(model="ozel").model == "ozel"


# --- araç / cihaz motorları ve tembel (seçilince çalışan) kurallar ---
class _SahteNiyet:
    def __init__(self, niyet, guven=0.97):
        self.niyet, self.guven = niyet, guven

    def predict(self, text):
        return self.niyet, self.guven


@pytest.mark.parametrize(
    "niyet,metin,fonk,beklenen",
    [
        ("cihaz_pil", "pil kaç", "pil_durumu", ()),
        ("cihaz_wifi", "wifi", "wifi_bilgisi", ()),
        ("cihaz_konum", "neredeyim", "konum", ()),
        ("cihaz_ses", "sesi 5 yap", "ses_ayarla", (5,)),
        ("cihaz_fener", "feneri aç", "fener", (True,)),
        ("cihaz_fener", "feneri kapat", "fener", (False,)),
        ("cihaz_titresim", "titret 300", "titresim", (300,)),
        ("cihaz_bildirim", "bildirim gönder", "bildirim", ("BÖRÜ", "bildirim gönder")),
    ],
)
def test_cihaz_motoru(tmp_path, monkeypatch, niyet, metin, fonk, beklenen):
    cagri = {}

    def sahte(*a):
        cagri["a"] = a
        return "tamam"

    monkeypatch.setattr(boru_brain.cihaz, fonk, sahte)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=_SahteNiyet(niyet),
        personality=Personality(tmp_path / "p.json"),
    )
    assert b.handle(metin).text == "tamam"
    assert cagri["a"] == beklenen
    assert f"Son cevap: cihaz ({niyet}" in b.handle("neden").text


def test_arac_motoru_ve_bilinmeyen_cihaz_niyeti(tmp_path, monkeypatch):
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=_SahteNiyet("arac_not"),
        personality=Personality(tmp_path / "p.json"),
    )
    monkeypatch.setattr(b.arac, "handle", lambda niyet, metin: f"araç: {niyet}")
    assert b.handle("not al").text == "araç: arac_not"
    # Tanınmayan cihaz niyeti: cihaz motoru cevap veremez, sıradakine geçilir
    b.classifier = _SahteNiyet("cihaz_bilinmeyen")
    assert "bilmiyorum" in b.handle("garip cihaz işi").text
    assert "cihaz[cihaz_bilinmeyen] 0.65 (cevap veremedi)" in b.handle("neden").text


def test_ag_kurallari_yalnizca_secilince_calisir(yeni_beyin, monkeypatch):
    cagri = []
    monkeypatch.setattr(boru_brain, "get_weather", lambda sehir: cagri.append(sehir) or "güneşli")
    monkeypatch.setattr(boru_brain, "translate", lambda m, h: cagri.append((m, h)) or "merhaba")
    b = yeni_beyin()
    assert b.handle("ankara hava durumu nasıl").text == "güneşli"
    assert b.handle("hello ne demek").text == "merhaba"
    assert cagri == ["ankara", ("hello", "tr")]
    assert "anlayamadım" in b.handle("çevir").text
    assert "Sen" in b.handle("geçmiş").text


def test_eski_mod_hibrit_yolu(yeni_beyin, monkeypatch):
    monkeypatch.setenv("BORU_KARAR", "eski")
    b = yeni_beyin()
    b.memory.set("türkiye başkent şehri", "Ankara")
    assert b.handle("başkent neresi").text == "Ankara"
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: ("Buluttan.", ""))
    assert b.handle("xqzw nedir").text == "Buluttan."
