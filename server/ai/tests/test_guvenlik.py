"""Faz 1 güvenlik: kapsamlar, TOTP, cihaz eşleştirme, iptal, denetim kaydı, anayasa."""

import base64
import sqlite3
import time
from contextlib import closing

import pytest

from server.ai import anayasa
from server.ai.guvenlik import EslestirmeHatasi, GuvenlikDeposu, TotpHatasi, kapsam, totp
from server.ai.guvenlik import depo as depo_mod


@pytest.fixture
def depo(tmp_path):
    return GuvenlikDeposu(tmp_path / "g.db")


# --- kapsamlar ---
def test_kapsam_ayristirma():
    assert kapsam.ayristir("") == kapsam.VARSAYILAN
    assert kapsam.ayristir(" sohbet , yonetim ") == {"sohbet", "yonetim"}
    with pytest.raises(kapsam.KapsamHatasi, match="bilinmez"):
        kapsam.ayristir("sohbet,bilinmez")
    with pytest.raises(kapsam.KapsamHatasi):
        kapsam.dogrula([])
    assert kapsam.metne({"yonetim", "sohbet"}) == "sohbet,yonetim"


# --- TOTP ---
RFC_GIZLI = base64.b32encode(b"12345678901234567890").decode()


def test_totp_rfc4226_test_vektorleri():
    beklenen = ["755224", "287082", "359152", "969429", "338314", "254676"]
    assert [totp.hotp(RFC_GIZLI, i) for i in range(6)] == beklenen


def test_totp_dogrulama_penceresi_ve_tekrar():
    t = 1_700_000_000
    simdi = totp.kod(RFC_GIZLI, t)
    s = totp.sayac(t)
    assert totp.dogrula(RFC_GIZLI, simdi, zaman=t) == s
    assert totp.dogrula(RFC_GIZLI, totp.kod(RFC_GIZLI, t - 30), zaman=t) == s - 1  # saat farkı
    assert totp.dogrula(RFC_GIZLI, totp.kod(RFC_GIZLI, t - 90), zaman=t) is None  # çok eski
    assert totp.dogrula(RFC_GIZLI, simdi, zaman=t, son_sayac=s) is None  # tekrar
    for bozuk in ("", "12345", "abcdef", "1234567"):
        assert totp.dogrula(RFC_GIZLI, bozuk, zaman=t) is None


def test_totp_anahtar_ve_kurulum_adresi():
    gizli = totp.gizli_anahtar_uret()
    assert len(base64.b32decode(gizli)) == 20
    adres = totp.kurulum_adresi(gizli)
    assert adres.startswith("otpauth://totp/B%C3%96R%C3%9C%3Asahip?secret=" + gizli)
    assert "digits=6" in adres and "period=30" in adres


# --- eşleştirme ---
def test_eslestirme_basarili_ve_token_dogrulama(depo):
    kod = depo.eslestirme_kodu_olustur(ad="Dizüstü", kapsamlar={"sohbet"})
    assert len(kod) == 6 and kod.isdigit()
    cihaz, token = depo.eslestir(kod)
    assert token.startswith("boru_") and len(token) > 40
    assert (cihaz.ad, cihaz.kapsamlar, cihaz.aktif) == ("Dizüstü", {"sohbet"}, True)
    assert depo.dogrula(token) == depo.cihaz(cihaz.id)
    assert depo.dogrula(token).son_gorulme is not None
    for kotu in (None, "", "boru_yanlis", token[:-1], "Bearer " + token):
        assert depo.dogrula(kotu) is None


def test_eslestirme_kodu_tek_kullanimlik(depo):
    kod = depo.eslestirme_kodu_olustur()
    depo.eslestir(kod, ad="Tablet")
    with pytest.raises(EslestirmeHatasi, match="Bekleyen kod yok"):
        depo.eslestir(kod)


def test_eslestirme_kodu_suresi_dolar(depo, monkeypatch):
    kod = depo.eslestirme_kodu_olustur(sure_sn=300)
    gercek = time.time
    monkeypatch.setattr(depo_mod.time, "time", lambda: gercek() + 301)
    with pytest.raises(EslestirmeHatasi):
        depo.eslestir(kod)


def test_eslestirme_bes_hatali_denemede_gecersizlesir(depo):
    kod = depo.eslestirme_kodu_olustur()
    yanlis = f"{(int(kod) + 1) % 10**6:06d}"
    for _ in range(depo_mod.AZAMI_HATALI_DENEME):
        with pytest.raises(EslestirmeHatasi, match="geçersiz"):
            depo.eslestir(yanlis)
    with pytest.raises(EslestirmeHatasi):  # doğru kod da artık işe yaramaz
        depo.eslestir(kod)


def test_yeni_kod_eskisini_iptal_eder(depo):
    eski = depo.eslestirme_kodu_olustur()
    yeni = depo.eslestirme_kodu_olustur()
    if eski != yeni:
        with pytest.raises(EslestirmeHatasi):
            depo.eslestir(eski)
    depo.eslestir(yeni)


def test_cihaz_adi_temizlenir(depo):
    cihaz, _ = depo.eslestir(depo.eslestirme_kodu_olustur(), ad="  a\n\tb  " + "x" * 100)
    assert cihaz.ad.startswith("a b") and len(cihaz.ad) == depo_mod.AD_UZUNLUGU
    cihaz2, _ = depo.eslestir(depo.eslestirme_kodu_olustur(), ad="   ")
    assert cihaz2.ad == "isimsiz cihaz"


def test_token_ve_kod_acik_saklanmaz(depo):
    kod = depo.eslestirme_kodu_olustur()
    ham = depo.path.read_bytes()
    assert kod.encode() not in ham
    _, token = depo.eslestir(kod)
    ham = depo.path.read_bytes()
    assert token.encode() not in ham and token[5:25].encode() not in ham


# --- iptal ---
def test_iptal_edilen_cihaz_aninda_duser(depo):
    cihaz, token = depo.eslestir(depo.eslestirme_kodu_olustur(), ad="Eski telefon")
    assert depo.iptal(cihaz.id, neden="çalındı")
    assert depo.dogrula(token) is None
    assert not depo.iptal(cihaz.id)  # ikinci kez iptal edilmez
    assert depo.cihazlar() == []
    assert [c.ad for c in depo.cihazlar(iptal_dahil=True)] == ["Eski telefon"]
    assert not depo.cihaz(cihaz.id).aktif


# --- denetim ---
def test_denetim_kaydi_olaylari_tutar_ve_sir_icermez(depo):
    kod = depo.eslestirme_kodu_olustur(kapsamlar={"sohbet"})
    with pytest.raises(EslestirmeHatasi):
        depo.eslestir("000000" if kod != "000000" else "111111")
    cihaz, token = depo.eslestir(kod, ad="PC")
    depo.iptal(cihaz.id)
    olaylar = [d["olay"] for d in depo.denetim()]
    assert olaylar == ["kod_uretildi", "eslestirme_reddedildi", "cihaz_eslesti", "cihaz_iptal"]
    metin = str(depo.denetim())
    assert kod not in metin and token not in metin
    assert depo.denetim(son=1)[0]["olay"] == "cihaz_iptal"


def test_denetim_kaydi_silinemez_ve_degistirilemez(depo):
    depo.denetle("deneme")
    with closing(sqlite3.connect(depo.path)) as conn:
        with pytest.raises(sqlite3.IntegrityError, match="silinemez"):
            conn.execute("DELETE FROM denetim")
        with pytest.raises(sqlite3.IntegrityError, match="değiştirilemez"):
            conn.execute("UPDATE denetim SET olay = 'x'")
    assert [d["olay"] for d in depo.denetim()] == ["deneme"]


# --- TOTP deposu ---
def test_totp_kurulum_dogrulama_ve_tekrar_saldirisi(depo):
    assert not depo.totp_var()
    assert not depo.totp_dogrula("123456")
    gizli = depo.totp_kur()
    assert depo.totp_var()
    kod = totp.kod(gizli)
    assert depo.totp_dogrula(kod)
    assert not depo.totp_dogrula(kod)  # aynı kod ikinci kez kabul edilmez
    assert "totp_reddedildi" in [d["olay"] for d in depo.denetim()]


def test_totp_yenileme_gecerli_kod_ister(depo):
    gizli = depo.totp_kur()
    with pytest.raises(TotpHatasi):
        depo.totp_kur()
    with pytest.raises(TotpHatasi):
        depo.totp_kur("000000")
    yeni = depo.totp_kur(totp.kod(gizli))
    assert yeni != gizli


# --- anayasa ---
def test_anayasa_korunan_yollar():
    for yol in (
        "server/ai/anayasa.py",
        "./server/ai/guvenlik/depo.py",
        "server/../server/ai/anayasa.py",
        "server/ai/core/../guvenlik/x.py",
        ".env",
        ".github/workflows/ci.yml",
    ):
        assert anayasa.korunan_yol_mu(yol), yol
    for yol in ("server/ai/core/cloud.py", "env", "server/ai/guvenlikler.py", "docs/x.md"):
        assert not anayasa.korunan_yol_mu(yol), yol
    assert len(anayasa.KURALLAR) == 6


def test_anayasa_kapatma_anahtari(monkeypatch, tmp_path):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    assert not anayasa.durduruldu_mu()
    bayrak = anayasa.durdur("deneme")
    assert anayasa.durduruldu_mu() and bayrak == tmp_path / "ols" / "DUR"
    assert "deneme" in bayrak.read_text()
    assert anayasa.devam_et()
    assert not anayasa.durduruldu_mu()
    assert not anayasa.devam_et()
