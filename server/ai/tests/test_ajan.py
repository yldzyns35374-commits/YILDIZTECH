"""Ajan (Faz 3 / V6.1): planlayıcı, risk politikası, onay akışı, DUR, bütçe, denetim."""

import pytest

from server.ai.ajan import (
    Ajan,
    AjanDeposu,
    Arac,
    AracKaydi,
    AracSonucu,
    Butce,
    Risk,
    planla,
    varsayilan_kayit,
)
from server.ai.ajan import depo as d
from server.ai.ajan.politika import denetim_icin_maskele, ikinci_dogrulama_gerekli, onay_gerekli
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import kapsam


# ------------------------------------------------------------------ yardımcılar
class Casus:
    """Çağrıları kaydeden sahte araç işlevi."""

    def __init__(self, cikti="tamam", basarili=True, hata: Exception | None = None):
        self.cagrilar: list[dict] = []
        self.cikti, self.basarili, self.hata = cikti, basarili, hata

    def __call__(self, **kw):
        self.cagrilar.append(kw)
        if self.hata:
            raise self.hata
        return AracSonucu(self.basarili, self.cikti)


def _tam(kelime):
    return lambda metin: {} if metin.strip().lower() == kelime else None


def _onekli(kelime, alan):
    def eslestir(metin):
        m = metin.strip()
        if not m.lower().startswith(kelime):
            return None
        return {alan: m[len(kelime) :].strip(" :")}

    return eslestir


@pytest.fixture
def araclar():
    return {
        "oku": Casus("okundu"),
        "yaz": Casus("yazıldı"),
        "gonder": Casus("gönderildi"),
        "sil": Casus("silindi"),
    }


@pytest.fixture
def kayit(araclar):
    return AracKaydi(
        [
            Arac("oku", "okur", Risk.OKUMA, araclar["oku"], _tam("oku")),
            Arac(
                "yaz",
                "yazar",
                Risk.YEREL_YAZMA,
                araclar["yaz"],
                _onekli("yaz", "metin"),
                onceki_ciktiyi_al="metin",
            ),
            Arac(
                "gonder",
                "gönderir",
                Risk.DIS_ETKI,
                araclar["gonder"],
                _onekli("gönder", "mesaj"),
                onceki_ciktiyi_al="mesaj",
            ),
            Arac("sil", "siler", Risk.GERI_ALINAMAZ, araclar["sil"], _tam("sil")),
        ]
    )


class Denetim(list):
    def __call__(self, olay, **ayrinti):
        self.append((olay, ayrinti))

    def olaylar(self):
        return [o for o, _ in self]


@pytest.fixture
def denetim():
    return Denetim()


@pytest.fixture
def ajan(kayit, denetim):
    return Ajan(kayit, AjanDeposu(), denetci=denetim, durduruldu_mu=lambda: False)


# ------------------------------------------------------------------ politika
def test_politika_tablosu():
    assert [onay_gerekli(r) for r in Risk] == [False, False, True, True]
    assert [ikinci_dogrulama_gerekli(r) for r in Risk] == [False, False, False, True]


def test_arac_kapsamlari(kayit):
    assert kayit.al("oku").kapsam == kapsam.ARAC
    assert kayit.al("yaz").kapsam == kapsam.ARAC
    assert kayit.al("gonder").kapsam == kapsam.ARAC_RISKLI
    assert kayit.al("sil").gerekli_kapsamlar == {kapsam.ARAC_RISKLI}


def test_kayit_ayni_ad_iki_kez_eklenemez(kayit, araclar):
    with pytest.raises(ValueError):
        kayit.ekle(Arac("oku", "", Risk.OKUMA, araclar["oku"], _tam("x")))


def test_denetim_maskeleme():
    temiz = denetim_icin_maskele(
        {
            "sifre": "gizli123",
            "api_anahtari": "sk-1",
            "mesaj": "IBAN TR33 0006 1005 1978 6457 8413 26",
            "sayi": 5,
            "uzun": "a" * 500,
        }
    )
    assert temiz["sifre"] == temiz["api_anahtari"] == "•••"
    assert "TR33 **** **** 26" in temiz["mesaj"]
    assert temiz["sayi"] == 5
    assert len(temiz["uzun"]) == 200


# ------------------------------------------------------------------ planlayıcı
def test_planla_baglaclar(kayit):
    plan = planla("oku sonra yaz: merhaba; gönder", kayit)
    assert [a.arac for a in plan.adimlar] == ["oku", "yaz", "gonder"]
    assert plan.adimlar[1].parametreler == {"metin": "merhaba"}
    assert plan.gecerli


def test_planla_ve_yalniz_iki_taraf_araca_uyarsa_boler(kayit):
    assert [a.arac for a in planla("oku ve sil", kayit).adimlar] == ["oku", "sil"]
    plan = planla("yaz: çay ve kahve", kayit)
    assert len(plan.adimlar) == 1
    assert plan.adimlar[0].parametreler == {"metin": "çay ve kahve"}


def test_planla_anlasilmayan(kayit):
    plan = planla("oku sonra uçak bileti al", kayit)
    assert plan.anlasilmayan == ["uçak bileti al"]
    assert not plan.gecerli


def test_planla_cok_satirli_ekran_metni_bolunmez():
    hafiza = _bellek_hafiza()
    kayit = varsayilan_kayit(hafiza)
    plan = planla("saat kaç sonra ekranı analiz et:\nGiriş Yap\nŞifre\nardından not al", kayit)
    assert [a.arac for a in plan.adimlar] == ["saat", "metin_analiz", "not_al"]
    assert plan.adimlar[1].parametreler == {"metin": "Giriş Yap\nŞifre"}


def test_planla_tek_satir_yuk_ve_bos_yuk():
    kayit = varsayilan_kayit(_bellek_hafiza())
    plan = planla("ekranı analiz et: Hata oluştu sonra bildirim gönder", kayit)
    assert [a.arac for a in plan.adimlar] == ["metin_analiz", "bildirim"]
    assert plan.adimlar[0].parametreler == {"metin": "Hata oluştu"}
    plan = planla("metni analiz et:   ", kayit)
    assert plan.anlasilmayan == ["metin_analiz (boş metin)"]
    plan = planla("ekranı analiz et:\nsatır 1\nsatır 2", kayit)
    assert plan.adimlar[0].parametreler == {"metin": "satır 1\nsatır 2"}


# ------------------------------------------------------------------ yürütme
def test_okuma_ve_yazma_otomatik_calisir(ajan, araclar, denetim):
    sonuc = ajan.calistir("oku sonra yaz")
    assert sonuc.durum == d.TAMAMLANDI
    # boş parametre önceki adımın çıktısıyla doldu
    assert araclar["yaz"].cagrilar == [{"metin": "okundu"}]
    assert "✅ 1. oku → okundu" in sonuc.metin
    assert denetim.olaylar() == ["ajan_gorev", "ajan_arac", "ajan_arac"]


def test_risk2_onaysiz_calismaz(ajan, araclar):
    sonuc = ajan.calistir("oku sonra gönder")
    assert sonuc.durum == d.ONAY_BEKLIYOR
    assert araclar["gonder"].cagrilar == []
    assert sonuc.bekleyen["arac"] == "gonder"
    assert sonuc.bekleyen["parametreler"] == {"mesaj": "okundu"}  # onaylanacak içerik görünür
    assert f"onayla {sonuc.gorev_id}" in sonuc.metin
    # aynı görevi yeniden çalıştırmak da onayı atlatamaz
    assert ajan.depo.gorev(sonuc.gorev_id)["durum"] == d.ONAY_BEKLIYOR


def test_onay_riskli_yetki_ister(ajan, araclar, denetim):
    gorev = ajan.calistir("gönder: selam").gorev_id
    sonuc = ajan.onayla(gorev, kapsamlar={kapsam.SOHBET, kapsam.ARAC})
    assert sonuc.durum == d.ONAY_BEKLIYOR
    assert "yetkisi yok" in sonuc.metin
    assert araclar["gonder"].cagrilar == []
    assert "yetki_reddedildi" in denetim.olaylar()


def test_onay_sonrasi_calisir_ve_denetlenir(ajan, araclar, denetim):
    gorev = ajan.calistir("oku sonra gönder sonra oku").gorev_id
    sonuc = ajan.onayla(gorev, onaylayan="cihaz#3")
    assert sonuc.durum == d.TAMAMLANDI
    assert araclar["gonder"].cagrilar == [{"mesaj": "okundu"}]
    assert len(araclar["oku"].cagrilar) == 2
    kayit = next(a for o, a in denetim if o == "ajan_arac" and a["arac"] == "gonder")
    assert kayit["onaylayan"] == "cihaz#3"
    assert "ajan_onay" in denetim.olaylar() and "ajan_arac_basla" in denetim.olaylar()
    adim = ajan.depo.gorev(gorev)["adimlar"][1]
    assert adim["onaylayan"] == "cihaz#3" and adim["durum"] == d.TAMAM


def test_ikinci_riskli_adim_ayrica_onay_ister(ajan, araclar):
    gorev = ajan.calistir("gönder: a sonra gönder: b").gorev_id
    sonuc = ajan.onayla(gorev)
    assert sonuc.durum == d.ONAY_BEKLIYOR
    assert araclar["gonder"].cagrilar == [{"mesaj": "a"}]
    assert ajan.onayla(gorev).durum == d.TAMAMLANDI
    assert araclar["gonder"].cagrilar == [{"mesaj": "a"}, {"mesaj": "b"}]


def test_reddet(ajan, araclar, denetim):
    gorev = ajan.calistir("gönder: x sonra oku").gorev_id
    sonuc = ajan.reddet(gorev)
    assert sonuc.durum == d.REDDEDILDI
    assert araclar["gonder"].cagrilar == [] and araclar["oku"].cagrilar == []
    adimlar = ajan.depo.gorev(gorev)["adimlar"]
    assert [a["durum"] for a in adimlar] == [d.ATLANDI, d.ATLANDI]
    assert ajan.reddet(gorev).durum == "yok"
    assert ajan.onayla(gorev).durum == "yok"
    assert "ajan_ret" in denetim.olaylar()


def test_risk3_ikinci_dogrulama_ister(kayit, araclar, denetim):
    ajan = Ajan(
        kayit,
        AjanDeposu(),
        denetci=denetim,
        ikinci_dogrulayici=lambda kod: kod == "123456",
        durduruldu_mu=lambda: False,
    )
    gorev = ajan.calistir("sil").gorev_id
    assert ajan.onayla(gorev).durum == d.ONAY_BEKLIYOR
    assert ajan.onayla(gorev, dogrulama_kodu="000000").durum == d.ONAY_BEKLIYOR
    assert araclar["sil"].cagrilar == []
    assert "ikinci_dogrulama_basarisiz" in denetim.olaylar()
    assert ajan.onayla(gorev, dogrulama_kodu="123456").durum == d.TAMAMLANDI
    assert araclar["sil"].cagrilar == [{}]


def test_risk3_dogrulayici_yoksa_hic_onaylanmaz(ajan, araclar):
    gorev = ajan.calistir("sil").gorev_id
    sonuc = ajan.onayla(gorev, dogrulama_kodu="123456")
    assert sonuc.durum == d.ONAY_BEKLIYOR and "ikinci doğrulama" in sonuc.metin
    assert araclar["sil"].cagrilar == []


def test_onay_bekleyen_gorev_yeniden_baslatmadan_sonra_surer(kayit, araclar, tmp_path):
    yol = tmp_path / "m.db"
    gorev = Ajan(kayit, AjanDeposu(yol), durduruldu_mu=lambda: False).calistir("gönder: x")
    yeni = Ajan(kayit, AjanDeposu(yol), denetci=Denetim(), durduruldu_mu=lambda: False)
    assert yeni.onayla(gorev.gorev_id).durum == d.TAMAMLANDI
    assert araclar["gonder"].cagrilar == [{"mesaj": "x"}]


# ------------------------------------------------------------------ DUR ve bütçe
def test_dur_bayragi_gorev_baslatmaz(kayit, araclar):
    ajan = Ajan(kayit, AjanDeposu(), durduruldu_mu=lambda: True)
    sonuc = ajan.calistir("oku")
    assert sonuc.durum == d.DURDURULDU and sonuc.gorev_id is None
    assert araclar["oku"].cagrilar == []


def test_dur_her_adimda_kontrol_edilir(kayit, araclar, denetim):
    durum = {"dur": False}

    def oku_ve_dur(**kw):
        durum["dur"] = True  # ilk adım çalışırken biri DUR dedi
        return AracSonucu(True, "okundu")

    kayit.al("oku").calistir = oku_ve_dur
    ajan = Ajan(kayit, AjanDeposu(), denetci=denetim, durduruldu_mu=lambda: durum["dur"])
    sonuc = ajan.calistir("oku sonra yaz sonra oku")
    assert sonuc.durum == d.DURDURULDU
    assert araclar["yaz"].cagrilar == []
    adimlar = ajan.depo.gorev(sonuc.gorev_id)["adimlar"]
    assert [a["durum"] for a in adimlar] == [d.TAMAM, d.ATLANDI, d.ATLANDI]
    assert "ajan_durduruldu" in denetim.olaylar()


def test_dur_onaydan_sonra_da_calisir(kayit, araclar):
    durum = {"dur": False}
    ajan = Ajan(kayit, AjanDeposu(), denetci=Denetim(), durduruldu_mu=lambda: durum["dur"])
    gorev = ajan.calistir("gönder: x").gorev_id
    durum["dur"] = True
    assert ajan.onayla(gorev).durum == d.DURDURULDU
    assert araclar["gonder"].cagrilar == []


def test_adim_butcesi(kayit, araclar):
    ajan = Ajan(kayit, AjanDeposu(), butce=Butce(azami_adim=2), durduruldu_mu=lambda: False)
    sonuc = ajan.calistir("oku sonra oku sonra oku")
    assert sonuc.durum == d.BUTCE_ASILDI and sonuc.gorev_id is None
    assert araclar["oku"].cagrilar == []


def test_sure_butcesi(kayit, araclar, denetim):
    zaman = iter([0.0, 0.0, 100.0, 100.0])
    ajan = Ajan(
        kayit,
        AjanDeposu(),
        denetci=denetim,
        butce=Butce(azami_sure_sn=60),
        saat=lambda: next(zaman),
        durduruldu_mu=lambda: False,
    )
    sonuc = ajan.calistir("oku sonra oku")
    assert sonuc.durum == d.BUTCE_ASILDI
    assert len(araclar["oku"].cagrilar) == 1
    assert "Süre bütçesi" in sonuc.metin
    assert "ajan_butce_asildi" in denetim.olaylar()


# ------------------------------------------------------------------ hatalar
def test_arac_istisnasi_gorevi_dusurur(kayit, araclar):
    kayit.al("oku").calistir = Casus(hata=RuntimeError("bozuk"))
    ajan = Ajan(kayit, AjanDeposu(), durduruldu_mu=lambda: False)
    sonuc = ajan.calistir("oku sonra yaz: x")
    assert sonuc.durum == d.HATA
    assert "RuntimeError: bozuk" in sonuc.metin
    assert araclar["yaz"].cagrilar == []


def test_basarisiz_arac(kayit):
    kayit.al("oku").calistir = Casus("olmadı", basarili=False)
    sonuc = Ajan(kayit, AjanDeposu(), durduruldu_mu=lambda: False).calistir("oku")
    assert sonuc.durum == d.HATA and "başarısız" in sonuc.metin


def test_arac_metin_dondururse_sarmalanir(kayit):
    kayit.al("oku").calistir = lambda: "düz metin"
    sonuc = Ajan(kayit, AjanDeposu(), durduruldu_mu=lambda: False).calistir("oku")
    assert sonuc.durum == d.TAMAMLANDI and "düz metin" in sonuc.metin


def test_onceki_cikti_yoksa_hata(ajan, araclar):
    sonuc = ajan.calistir("yaz")
    assert sonuc.durum == d.HATA and "içerik gerekli" in sonuc.metin
    assert araclar["yaz"].cagrilar == []


def test_denetim_yazilamazsa_riskli_adim_calismaz(kayit, araclar):
    def bozuk(olay, **kw):
        raise OSError("disk dolu")

    ajan = Ajan(kayit, AjanDeposu(), denetci=bozuk, durduruldu_mu=lambda: False)
    gorev = ajan.calistir("oku sonra gönder: x").gorev_id
    assert len(araclar["oku"].cagrilar) == 1  # okuma denetimsiz de çalışır
    sonuc = ajan.onayla(gorev)
    assert sonuc.durum == d.HATA and "Denetim kaydı yazılamadı" in sonuc.metin
    assert araclar["gonder"].cagrilar == []


def test_denetci_yoksa_riskli_adim_calismaz(kayit, araclar):
    ajan = Ajan(kayit, AjanDeposu(), durduruldu_mu=lambda: False)
    gorev = ajan.calistir("gönder: x").gorev_id
    assert ajan.onayla(gorev).durum == d.HATA
    assert araclar["gonder"].cagrilar == []


def test_kayittan_cikan_arac(kayit, araclar):
    ajan = Ajan(kayit, AjanDeposu(), denetci=Denetim(), durduruldu_mu=lambda: False)
    gorev = ajan.calistir("gönder: x").gorev_id
    del kayit._araclar["gonder"]
    # tanınmayan araç riskli sayılır: yalnızca arac_riskli yetkisi onaylayabilir
    assert ajan.onayla(gorev, kapsamlar={kapsam.ARAC}).durum == d.ONAY_BEKLIYOR
    sonuc = ajan.onayla(gorev, kapsamlar=kapsam.SAHIP)
    assert sonuc.durum == d.HATA and "kayıtlı değil" in sonuc.metin


# ------------------------------------------------------------------ yetki
def test_arac_yetkisi_olmadan_gorev_yok(ajan, araclar, denetim):
    sonuc = ajan.calistir("oku", kapsamlar={kapsam.SOHBET})
    assert sonuc.durum == d.HATA and sonuc.gorev_id is None
    assert araclar["oku"].cagrilar == []
    assert denetim.olaylar() == ["yetki_reddedildi"]


def test_ek_kapsam_eksikse_adim_calismaz(kayit, araclar, denetim):
    kayit.al("yaz").ek_kapsamlar = (kapsam.HAFIZA_YAZ,)
    ajan = Ajan(kayit, AjanDeposu(), denetci=denetim, durduruldu_mu=lambda: False)
    sonuc = ajan.calistir("yaz: x", kapsamlar={kapsam.SOHBET, kapsam.ARAC})
    assert sonuc.durum == d.HATA and "hafiza_yaz" in sonuc.metin
    assert araclar["yaz"].cagrilar == []


def test_anlasilmayan_gorev_kaydedilmez(ajan):
    sonuc = ajan.calistir("bana pizza söyle")
    assert sonuc.durum == d.ANLASILMADI and sonuc.gorev_id is None
    assert "Kullanabildiğim araçlar: oku, yaz, gonder, sil" in sonuc.metin
    assert ajan.depo.gorevler() == []


# ------------------------------------------------------------------ depo
def test_depo_gorev_listesi_ve_budama(monkeypatch):
    monkeypatch.setattr(d, "GOREV_SAKLAMA", 2)
    depo = AjanDeposu()
    for i in range(4):
        depo.gorev_olustur(f"g{i}", [("oku", {}, "oku", 0)])
    depo.gorev_guncelle(4, d.TAMAMLANDI, "bitti")
    assert [g["hedef"] for g in depo.gorevler()] == ["g3", "g2"]
    assert depo.gorevler(durum=d.TAMAMLANDI)[0]["sonuc"] == "bitti"
    assert depo.gorev(1) is None
    depo.kapat()
    depo.kapat()  # ikinci kez kapatmak sorun değil


# ------------------------------------------------------------------ gerçek araç seti
def _bellek_hafiza():
    import tempfile
    from pathlib import Path

    return SqliteMemory(Path(tempfile.mkdtemp()) / "m.db")


@pytest.fixture
def gercek():
    hafiza = _bellek_hafiza()
    return hafiza, Ajan(
        varsayilan_kayit(hafiza), AjanDeposu(), denetci=Denetim(), durduruldu_mu=lambda: False
    )


def test_gercek_hesap_ve_not(gercek):
    hafiza, ajan = gercek
    sonuc = ajan.calistir("5 * 7 hesapla ve not al")
    assert sonuc.durum == d.TAMAMLANDI
    notlar = {k: v for k, v in hafiza.all().items() if k.startswith("not ")}
    assert list(notlar.values()) == ["5 * 7 = 35"]


def test_gercek_ayni_saniyede_iki_not_ezilmez(gercek):
    hafiza, ajan = gercek
    ajan.calistir("not al: bir sonra not al: iki")
    assert sorted(v for k, v in hafiza.all().items() if k.startswith("not ")) == ["bir", "iki"]


def test_gercek_ekran_analizi_hassas_bilgiyi_nota_yazmaz(gercek):
    hafiza, ajan = gercek
    sonuc = ajan.calistir(
        "ekranı analiz et:\nÖdeme\nIBAN TR33 0006 1005 1978 6457 8413 26\nÖde\nsonra not al"
    )
    assert sonuc.durum == d.TAMAMLANDI
    yazilan = "\n".join(hafiza.all().values())
    assert "ödeme ekranı" in yazilan
    assert "1005 1978" not in yazilan


def test_gercek_hafiza_araclari(gercek):
    hafiza, ajan = gercek
    assert ajan.calistir("hatırla: wifi şifresi = gizli").durum == d.TAMAMLANDI
    assert hafiza.get("wifi şifresi") == "gizli"
    sonuc = ajan.calistir("hafızada wifi ara sonra hafıza özeti")
    assert "wifi şifresi → gizli" in sonuc.metin and "1 kayıt" in sonuc.metin
    assert "kayıt yok" in ajan.calistir("hafıza ara: uzay").metin


def test_gercek_saat_tarih(gercek):
    _hafiza, ajan = gercek
    sonuc = ajan.calistir("saat kaç sonra bugün ne gün")
    assert sonuc.durum == d.TAMAMLANDI and "saat" in sonuc.metin and "Bugün" in sonuc.metin


def test_gercek_hava_ve_cihaz(gercek, monkeypatch):
    from server.ai.ajan import araclar as ar

    _hafiza, ajan = gercek
    monkeypatch.setattr(ar, "get_weather", lambda sehir: f"{sehir}: güneşli")
    monkeypatch.setattr(ar.cihaz, "pil_durumu", lambda: "🔋 Pil: %80")
    gonderilen = []
    monkeypatch.setattr(
        ar.cihaz, "bildirim", lambda b, m: gonderilen.append((b, m)) or "🔔 Bildirim gönderildi."
    )
    sonuc = ajan.calistir("ankara hava nasıl sonra pil durumu sonra bildirim gönder")
    assert "ankara: güneşli" in sonuc.metin and "%80" in sonuc.metin
    assert sonuc.durum == d.ONAY_BEKLIYOR and gonderilen == []
    assert ajan.onayla(sonuc.gorev_id).durum == d.TAMAMLANDI
    assert gonderilen == [("BÖRÜ", "🔋 Pil: %80")]


def test_gercek_cihaz_hatasi_basarisiz_sayilir(gercek, monkeypatch):
    from server.ai.ajan import araclar as ar

    _hafiza, ajan = gercek
    monkeypatch.setattr(ar.cihaz, "pil_durumu", lambda: "Pil bilgisi alınamadı: Termux yok")
    assert ajan.calistir("pil").durum == d.HATA


def test_gercek_hesaplanamayan(gercek):
    _hafiza, ajan = gercek
    assert ajan.calistir("hesapla: elma").durum == d.ANLASILMADI
