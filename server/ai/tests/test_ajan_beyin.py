"""V6.1 entegrasyonu: sohbet komutları (görev, onayla, reddet, görevler, ekran, dur) ve web yetkileri."""

import base64

import pytest

from server.ai import anayasa
from server.ai.ajan import araclar as ar
from server.ai.boru.personality import Personality
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu, kapsam, totp
from server.ai.interfaces import web


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    anayasa.devam_et()
    yield BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=None,
        personality=Personality(tmp_path / "p.json"),
    )
    anayasa.devam_et()


@pytest.fixture
def bildirimler(monkeypatch):
    gonderilen = []
    monkeypatch.setattr(
        ar.cihaz, "bildirim", lambda b, m: gonderilen.append(m) or "🔔 Bildirim gönderildi."
    )
    return gonderilen


def test_gorev_calisir_ve_kalici(brain, tmp_path):
    cevap = brain.handle("görev: 6 * 7 hesapla sonra not al").text
    assert "🤖 Görev #1" in cevap and "6 * 7 = 42" in cevap
    assert "6 * 7 = 42" in brain.memory.all().values()
    # görev geçmişi hafıza veritabanında: yeni bir beyin de görür
    yeni = BoruBrain(SqliteMemory(tmp_path / "m.db"), classifier=None, personality=brain.persona)
    assert "#1 [tamam]" in yeni.handle("görevler").text


def test_gorev_onay_akisi(brain, bildirimler):
    cevap = brain.handle("görev: 2 + 2 sonra bildirim gönder").text
    assert "onayla 1" in cevap and bildirimler == []
    assert "#1 [onay bekliyor]" in brain.handle("görevler").text
    cevap = brain.handle("onayla 1").text
    assert "✅ 2. bildirim" in cevap
    assert bildirimler == ["2 + 2 = 4"]
    # denetim kaydına (değiştirilemez) işlendi
    olaylar = [o["olay"] for o in GuvenlikDeposu().denetim(20)]
    assert {"ajan_gorev", "ajan_onay", "ajan_arac_basla", "ajan_arac"} <= set(olaylar)


def test_gorev_reddet(brain, bildirimler):
    brain.handle("görev: bildirim gönder: selam")
    assert "iptal ettim" in brain.handle("reddet 1").text
    assert bildirimler == []
    assert "Onay bekleyen" in brain.handle("onayla 1").text


def test_cihaz_yetkileri_beyne_ulasir(brain, bildirimler):
    yalniz_sohbet = frozenset({kapsam.SOHBET})
    assert "görev yetkisi" in brain.handle("görev: saat kaç", kapsamlar=yalniz_sohbet).text
    arac = frozenset({kapsam.SOHBET, kapsam.ARAC})
    brain.handle("görev: bildirim gönder: x", kapsamlar=arac, cihaz_id=7)
    assert "yetkisi yok" in brain.handle("onayla 1", kapsamlar=arac, cihaz_id=7).text
    assert bildirimler == []
    reddedilen = [o for o in GuvenlikDeposu().denetim(20) if o["olay"] == "yetki_reddedildi"]
    assert reddedilen and reddedilen[-1]["cihaz_id"] == 7


def test_risk3_totp_ile_onaylanir(brain, tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path / "veri"))  # TOTP ortak veriye sızmasın
    silinen = []
    brain.ajan.kayit.ekle(
        ar.Arac(
            "dosya_sil",
            "test",
            ar.Risk.GERI_ALINAMAZ,
            lambda: silinen.append(1) or ar.AracSonucu(True, "silindi"),
            lambda m: {} if m == "dosyayı sil" else None,
        )
    )
    brain.handle("görev: dosyayı sil")
    assert "ikinci doğrulama" in brain.handle("onayla 1").text
    gizli = GuvenlikDeposu().totp_kur()
    assert "ikinci doğrulama" in brain.handle("onayla 1 000000").text
    assert silinen == []
    assert "silindi" in brain.handle(f"onayla 1 {totp.kod(gizli)}").text
    assert silinen == [1]


def test_ekran_komutu(brain):
    cevap = brain.handle("ekran: Giriş Yap\nŞifre\nTamam").text
    assert "giriş ekranı" in cevap and "Giriş Yap" in cevap
    assert brain.memory.all() == {}  # analiz hiçbir şey kaydetmez


def test_dur_komutu(brain):
    cevap = brain.handle("dur").text
    assert "Durdum" in cevap
    assert anayasa.durduruldu_mu()
    assert "DUR bayrağı" in brain.handle("görev: saat kaç").text
    assert "dur" in [o["olay"] for o in GuvenlikDeposu().denetim(5)]


def test_gorevler_bos_ve_anlasilmayan(brain):
    assert "Henüz görev yok" in brain.handle("görevler").text
    assert "bilmiyorum" in brain.handle("görev: bana pizza söyle").text


def test_arastirma_onayi_bozulmadi(brain):
    # Çıplak 'onayla' hâlâ araştırma onayıdır, ajan komutu değil
    assert brain.handle("onayla").text == "Onaylanacak bir araştırma yok."
    assert brain.handle("reddet").text == "Reddedilecek bir araştırma yok."


# ------------------------------------------------------------------ web
@pytest.fixture
def ortam(brain, tmp_path, monkeypatch):
    depo = GuvenlikDeposu(tmp_path / "g.db")
    monkeypatch.setattr(web, "brain", brain)
    monkeypatch.setattr(web, "_depo", depo)
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    web._pair_hits.clear()
    return web.app.test_client(), depo


def _token(c, depo, kapsamlar):
    kod = depo.eslestirme_kodu_olustur(None, kapsamlar)
    return c.post("/v1/eslestir", json={"kod": kod, "ad": "T"}).get_json()["token"]


def _sor(c, metin, tok=None):
    if tok:
        baslik = {"Authorization": f"Bearer {tok}"}
    else:
        baslik = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}
    return c.post("/ask", json={"text": metin}, headers=baslik).get_json()["reply"]


def test_web_varsayilan_cihaz_gorev_baslatamaz(ortam):
    c, depo = ortam
    tok = _token(c, depo, None)  # varsayılan: sohbet + hafiza_yaz
    assert "görev yetkisi" in _sor(c, "görev: saat kaç", tok)
    assert "ekran türü" in _sor(c, "ekran: Tamam", tok).lower()  # analiz yalnızca okuma


def test_web_arac_yetkili_cihaz_ve_sahip_onayi(ortam, bildirimler):
    c, depo = ortam
    tok = _token(c, depo, {kapsam.SOHBET, kapsam.ARAC})
    assert "onayla 1" in _sor(c, "görev: bildirim gönder: merhaba", tok)
    assert "yetkisi yok" in _sor(c, "onayla 1", tok)
    assert bildirimler == []
    assert "✅" in _sor(c, "onayla 1")  # sahip (parola) onaylar
    assert bildirimler == ["merhaba"]
