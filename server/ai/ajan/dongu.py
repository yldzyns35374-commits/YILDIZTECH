"""Ajan döngüsü: hedef -> plan -> adım adım yürütme -> gözlem -> sonuç.

Güvenlik sözleşmesi (testlerle doğrulanır):
- DUR bayrağı (anayasa 3) her adımdan önce kontrol edilir; varsa görev hemen durur.
- Risk ≥ 2 adım onaysız ÇALIŞMAZ; görev `onay_bekliyor` durumunda bekler. Onay yalnızca
  `arac_riskli` yetkisiyle verilir. Risk 3 ayrıca ikinci doğrulama (TOTP) ister.
- Adım ve süre bütçesi aşılırsa görev güvenle durur; kalan adımlar atlanır.
- Her araç çağrısı, maskelenmiş parametrelerle denetim kaydına yazılır (anayasa 6).
- Bir adımın çıktısı sonraki adıma yalnızca VERİ olarak geçer; yeni adım üretmez (anayasa 5).
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import ClassVar

from server.ai import anayasa
from server.ai.ajan import depo as d
from server.ai.ajan.depo import AjanDeposu
from server.ai.ajan.kayit import RISK_ADI, AracKaydi, AracSonucu, Risk
from server.ai.ajan.planlayici import planla
from server.ai.ajan.politika import (
    Butce,
    denetim_icin_maskele,
    ikinci_dogrulama_gerekli,
    onay_gerekli,
)
from server.ai.guvenlik import kapsam

log = logging.getLogger(__name__)

Denetci = Callable[..., None]  # denetci(olay, **ayrinti)


@dataclass
class GorevSonucu:
    gorev_id: int | None
    durum: str
    metin: str
    bekleyen: dict | None = None  # onay bekleyen adım
    adimlar: list[dict] = field(default_factory=list)


def _kisalt(metin: str, n: int = 120) -> str:
    metin = " ".join(str(metin).split())
    return metin if len(metin) <= n else metin[: n - 1] + "…"


class Ajan:
    def __init__(
        self,
        kayit: AracKaydi,
        depo: AjanDeposu,
        denetci: Denetci | None = None,
        ikinci_dogrulayici: Callable[[str | None], bool] | None = None,
        butce: Butce | None = None,
        saat: Callable[[], float] = time.monotonic,
        durduruldu_mu: Callable[[], bool] = anayasa.durduruldu_mu,
    ):
        self.kayit = kayit
        self.depo = depo
        self._denetci = denetci
        # İkinci doğrulama yoksa risk 3 hiç onaylanamaz (güvenli varsayılan)
        self._ikinci = ikinci_dogrulayici or (lambda _kod: False)
        self.butce = butce or Butce()
        self._saat = saat
        self._durduruldu_mu = durduruldu_mu

    # ------------------------------------------------------------ dış arayüz
    def calistir(self, hedef: str, kapsamlar=kapsam.SAHIP) -> GorevSonucu:
        if self._durduruldu_mu():
            return GorevSonucu(None, d.DURDURULDU, "⛔ DUR bayrağı açık; ajan görev başlatmaz.")
        if kapsam.ARAC not in kapsamlar:
            self._denetle("yetki_reddedildi", kapsam=kapsam.ARAC, hedef=_kisalt(hedef))
            return GorevSonucu(None, d.HATA, f"Bu cihazın görev yetkisi ({kapsam.ARAC}) yok.")

        plan = planla(hedef, self.kayit)
        if not plan.adimlar or plan.anlasilmayan:
            anlasilmayan = ", ".join(f"'{p}'" for p in plan.anlasilmayan) or f"'{hedef}'"
            return GorevSonucu(
                None,
                d.ANLASILMADI,
                f"Şu kısmı hangi araçla yapacağımı bilmiyorum: {anlasilmayan}.\n"
                f"Kullanabildiğim araçlar: {', '.join(a.ad for a in self.kayit.liste())}",
            )
        if len(plan.adimlar) > self.butce.azami_adim:
            return GorevSonucu(
                None,
                d.BUTCE_ASILDI,
                f"Bu görev {len(plan.adimlar)} adım; tek görevde en fazla "
                f"{self.butce.azami_adim} adım çalıştırırım. Görevi bölebilir misin?",
            )

        gorev_id = self.depo.gorev_olustur(
            plan.hedef,
            [
                (a.arac, a.parametreler, a.metin, int(self.kayit.al(a.arac).risk))
                for a in plan.adimlar
            ],
        )
        self._denetle("ajan_gorev", gorev=gorev_id, adim=len(plan.adimlar))
        return self._yurut(gorev_id, kapsamlar)

    def onayla(
        self,
        gorev_id: int,
        kapsamlar=kapsam.SAHIP,
        onaylayan: str = "sahip",
        dogrulama_kodu: str | None = None,
    ) -> GorevSonucu:
        gorev = self.depo.gorev(gorev_id)
        if gorev is None or gorev["durum"] != d.ONAY_BEKLIYOR:
            return GorevSonucu(gorev_id, "yok", f"Onay bekleyen {gorev_id} numaralı görev yok.")
        adim = self._bekleyen_adim(gorev)
        arac = self.kayit.al(adim["arac"])
        gerekli = arac.gerekli_kapsamlar if arac else frozenset({kapsam.ARAC_RISKLI})
        if eksik := gerekli - frozenset(kapsamlar):
            self._denetle("yetki_reddedildi", kapsam=",".join(sorted(eksik)), gorev=gorev_id)
            return GorevSonucu(
                gorev_id,
                d.ONAY_BEKLIYOR,
                f"Bu cihazın bu işlemi onaylama yetkisi yok ({', '.join(sorted(eksik))}).",
                bekleyen=adim,
            )
        if ikinci_dogrulama_gerekli(Risk(adim["risk"])) and not self._ikinci(dogrulama_kodu):
            self._denetle("ikinci_dogrulama_basarisiz", gorev=gorev_id, arac=adim["arac"])
            return GorevSonucu(
                gorev_id,
                d.ONAY_BEKLIYOR,
                "Bu işlem geri alınamaz; ikinci doğrulama gerekiyor. "
                f"Doğrulayıcı uygulamandaki kodla yaz: onayla {gorev_id} <6 haneli kod>\n"
                "(TOTP kurulu değilse: boru-guvenlik totp-kur)",
                bekleyen=adim,
            )
        self._denetle("ajan_onay", gorev=gorev_id, arac=adim["arac"], onaylayan=onaylayan)
        return self._yurut(gorev_id, kapsamlar, onayli_adim=adim["id"], onaylayan=onaylayan)

    def reddet(self, gorev_id: int) -> GorevSonucu:
        gorev = self.depo.gorev(gorev_id)
        if gorev is None or gorev["durum"] != d.ONAY_BEKLIYOR:
            return GorevSonucu(gorev_id, "yok", f"Onay bekleyen {gorev_id} numaralı görev yok.")
        for adim in gorev["adimlar"]:
            if adim["durum"] == d.BEKLIYOR:
                self.depo.adim_guncelle(adim["id"], d.ATLANDI)
        self.depo.gorev_guncelle(gorev_id, d.REDDEDILDI, "Sahip reddetti.")
        self._denetle("ajan_ret", gorev=gorev_id)
        return GorevSonucu(
            gorev_id, d.REDDEDILDI, f"Tamam, {gorev_id} numaralı görevi iptal ettim."
        )

    # ------------------------------------------------------------ yürütme
    @staticmethod
    def _bekleyen_adim(gorev: dict) -> dict:
        return next(a for a in gorev["adimlar"] if a["durum"] == d.BEKLIYOR)

    def _yurut(
        self,
        gorev_id: int,
        kapsamlar,
        onayli_adim: int | None = None,
        onaylayan: str | None = None,
    ) -> GorevSonucu:
        gorev = self.depo.gorev(gorev_id)
        adimlar = gorev["adimlar"]
        toplam = len(adimlar)
        onceki = next(
            (a["cikti"] for a in reversed(adimlar) if a["durum"] == d.TAMAM),
            "",
        )
        baslangic = self._saat()
        self.depo.gorev_guncelle(gorev_id, d.CALISIYOR)

        kapsamlar = frozenset(kapsamlar)
        for adim in adimlar:
            if adim["durum"] != d.BEKLIYOR:
                continue
            sira = f"{adim['sira'] + 1}/{toplam}"

            # 1) Kapatma anahtarı: her adımdan önce
            if self._durduruldu_mu():
                return self._bitir(gorev_id, d.DURDURULDU, "⛔ DUR bayrağı açıldı; görev durdu.")
            # 2) Süre bütçesi
            if self._saat() - baslangic > self.butce.azami_sure_sn:
                return self._bitir(
                    gorev_id,
                    d.BUTCE_ASILDI,
                    f"⏱️ Süre bütçesi ({self.butce.azami_sure_sn:.0f} sn) aşıldı; görev durdu.",
                )
            arac = self.kayit.al(adim["arac"])
            if arac is None:
                return self._bitir(gorev_id, d.HATA, f"Araç artık kayıtlı değil: {adim['arac']}")

            parametreler = dict(adim["parametreler"])
            if (alan := arac.onceki_ciktiyi_al) and not parametreler.get(alan):
                if not onceki:
                    self.depo.adim_guncelle(adim["id"], d.HATA, "Önceki adımın çıktısı yok.")
                    return self._bitir(
                        gorev_id,
                        d.HATA,
                        f"Adım {sira} ({arac.ad}) için içerik gerekli; önceki bir adım yok.",
                    )
                parametreler[alan] = onceki

            # 3) Yetki ve onay
            if arac.risk <= Risk.YEREL_YAZMA and (eksik := arac.gerekli_kapsamlar - kapsamlar):
                self._denetle("yetki_reddedildi", kapsam=",".join(sorted(eksik)), gorev=gorev_id)
                return self._bitir(
                    gorev_id,
                    d.HATA,
                    f"Adım {sira} ({arac.ad}) için yetki yok: {', '.join(sorted(eksik))}.",
                )
            if onay_gerekli(arac.risk) and adim["id"] != onayli_adim:
                self.depo.adim_guncelle(adim["id"], d.BEKLIYOR, parametreler=parametreler)
                self.depo.gorev_guncelle(gorev_id, d.ONAY_BEKLIYOR)
                bekleyen = {**adim, "parametreler": parametreler}
                return GorevSonucu(
                    gorev_id,
                    d.ONAY_BEKLIYOR,
                    self._rapor(gorev_id, bekleyen),
                    bekleyen=bekleyen,
                    adimlar=self.depo.gorev(gorev_id)["adimlar"],
                )

            # 4) Dış etkili işlem, denetim kaydına yazılamıyorsa hiç çalışmaz (anayasa 6)
            if onay_gerekli(arac.risk) and not self._denetle(
                "ajan_arac_basla", gorev=gorev_id, arac=arac.ad, onaylayan=onaylayan
            ):
                return self._bitir(
                    gorev_id, d.HATA, "Denetim kaydı yazılamadı; riskli adımı çalıştırmadım."
                )

            # 5) Çalıştır, gözle, kaydet
            t0 = time.perf_counter()
            try:
                sonuc = arac.calistir(**parametreler)
                if not isinstance(sonuc, AracSonucu):
                    sonuc = AracSonucu(True, str(sonuc))
            except Exception as e:  # araç hatası görevi düşürür, BÖRÜ'yü değil
                log.exception("Araç hatası: %s", arac.ad)
                sonuc = AracSonucu(False, f"{type(e).__name__}: {e}")
            sure_ms = int((time.perf_counter() - t0) * 1000)
            self._denetle(
                "ajan_arac",
                gorev=gorev_id,
                arac=arac.ad,
                risk=int(arac.risk),
                parametreler=denetim_icin_maskele(parametreler),
                basarili=sonuc.basarili,
                sure_ms=sure_ms,
                onaylayan=onaylayan if adim["id"] == onayli_adim else None,
            )
            self.depo.adim_guncelle(
                adim["id"],
                d.TAMAM if sonuc.basarili else d.HATA,
                sonuc.metin,
                sure_ms,
                onaylayan if adim["id"] == onayli_adim else None,
                parametreler,
            )
            if not sonuc.basarili:
                return self._bitir(gorev_id, d.HATA, f"Adım {sira} ({arac.ad}) başarısız oldu.")
            onceki = sonuc.metin

        return self._bitir(gorev_id, d.TAMAMLANDI, onceki)

    def _bitir(self, gorev_id: int, durum: str, sonuc: str) -> GorevSonucu:
        gorev = self.depo.gorev(gorev_id)
        if durum != d.TAMAMLANDI:
            for adim in gorev["adimlar"]:
                if adim["durum"] == d.BEKLIYOR:
                    self.depo.adim_guncelle(adim["id"], d.ATLANDI)
            if durum in (d.DURDURULDU, d.BUTCE_ASILDI):
                self._denetle(f"ajan_{durum}", gorev=gorev_id)
        self.depo.gorev_guncelle(gorev_id, durum, sonuc)
        return GorevSonucu(
            gorev_id,
            durum,
            self._rapor(gorev_id, son_not=None if durum == d.TAMAMLANDI else sonuc),
            adimlar=self.depo.gorev(gorev_id)["adimlar"],
        )

    # ------------------------------------------------------------ rapor
    _IKON: ClassVar[dict[str, str]] = {
        d.TAMAM: "✅",
        d.HATA: "❌",
        d.ATLANDI: "⏭️",
        d.BEKLIYOR: "⏳",
    }

    def _rapor(
        self, gorev_id: int, bekleyen: dict | None = None, son_not: str | None = None
    ) -> str:
        gorev = self.depo.gorev(gorev_id)
        satirlar = [f"🤖 Görev #{gorev_id}: {_kisalt(gorev['hedef'], 80)}"]
        for a in gorev["adimlar"]:
            ikon = self._IKON.get(a["durum"], "•")
            cikti = f" → {_kisalt(a['cikti'], 300)}" if a["cikti"] else ""
            satirlar.append(f"{ikon} {a['sira'] + 1}. {a['arac']}{cikti}")
        if bekleyen:
            risk = Risk(bekleyen["risk"])
            ayrinti = ", ".join(
                f"{k}: {_kisalt(v, 80)}"
                for k, v in denetim_icin_maskele(bekleyen["parametreler"]).items()
            )
            satirlar.append(
                f"\n⚠️ Sıradaki adım onay istiyor: {bekleyen['arac']} ({RISK_ADI[risk]})"
                + (f"\n   {ayrinti}" if ayrinti else "")
                + f"\nOnaylamak için: onayla {gorev_id} · Vazgeçmek için: reddet {gorev_id}"
            )
        if son_not:
            satirlar.append(son_not)
        return "\n".join(satirlar)

    def _denetle(self, olay: str, **ayrinti) -> bool:
        """Denetim kaydına yazar; yazılamazsa False (riskli adımlar bu durumda çalışmaz)."""
        if self._denetci is None:
            return False
        try:
            self._denetci(olay, **ayrinti)
            return True
        except Exception:
            log.exception("Denetim kaydı yazılamadı: %s", olay)
            return False
