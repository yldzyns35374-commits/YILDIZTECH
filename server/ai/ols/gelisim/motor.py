"""Kendini geliştirme motoru (OLS-5, hibrit mod).

    TARA ─► YAMA ─► POLİTİKA ─► YALITILMIŞ DENEME ─┬─ güvenli ─► YEDEK ─► UYGULA ─► DOĞRULA
                                                     └─ kritik  ─► RAPOR ─► SAHİP ONAYI ─► …

Sözleşme (testlerle doğrulanır):
- Korunan yollara (anayasa.py, guvenlik/, ols/gelisim/ …) ve izinli alan dışına dokunan yama
  denemeye bile alınmaz.
- Testsiz (pytest yok) veya testi kıran yama hiçbir zaman otomatik uygulanmaz.
- Her uygulama öncesi yedek alınır, dosya özeti doğrulanır; uygulama sonrası dosya
  ayrıştırılamıyorsa hemen geri alınır.
- DUR bayrağı her yamadan önce kontrol edilir. Denetim kaydı yazılamazsa hiçbir şey uygulanmaz.
- Reddedilen veya başarısız olan aynı yama yeniden önerilmez.
"""

import ast
import hashlib
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from server.ai import anayasa
from server.ai.core import config
from server.ai.ols.gelisim import deneme as dn
from server.ai.ols.gelisim import depo as dp
from server.ai.ols.gelisim import politika as pl
from server.ai.ols.gelisim.analiz import (
    Bulgu,
    iz_bulgusu,
    kod_tara,
    python_dosyalari,
    traceback_coz,
)
from server.ai.ols.gelisim.depo import GelisimDeposu
from server.ai.ols.gelisim.onarici import Yama, ozet, yama_uret
from server.ai.ols.gelisim.yedek import CakismaHatasi, Yedekci, YedekHatasi

log = logging.getLogger(__name__)
_CALISIYOR = threading.Lock()  # aynı anda tek onarım
AZAMI_YAMA = 10  # bir onarım turunda en fazla
ONCELIK = {"sozdizimi": 0, "eksik_import": 1, "yazim": 2, "calisma_zamani": 3, "bicim": 9}


@dataclass
class OnarimSonucu:
    mesaj: str
    oneriler: list[dict] = field(default_factory=list)
    bulgu_sayisi: int = 0


DURUM_ADI = {
    dp.ONAY_BEKLIYOR: "onay bekliyor",
    dp.UYGULANDI: "uygulandı",
    dp.REDDEDILDI: "reddedildi",
    dp.BASARISIZ: "başarısız",
    dp.YASAKLANDI: "yasak",
    dp.GERI_ALINDI: "geri alındı",
}
TUR_ADI = {
    "bicim": "biçim",
    "eksik_import": "eksik import",
    "sozdizimi": "sözdizimi",
    "yazim": "yazım",
    "calisma_zamani": "çalışma zamanı hatası",
}


class GelisimMotoru:
    def __init__(
        self,
        kok: Path | None = None,
        depo: GelisimDeposu | None = None,
        yedekci: Yedekci | None = None,
        denetci: Callable[..., None] | None = None,
        totp_kurulu: Callable[[], bool] = lambda: False,
        totp_dogrula: Callable[[str | None], bool] = lambda _kod: False,
        test_kosucu: dn.TestKosucu | None = None,
        durduruldu_mu: Callable[[], bool] = anayasa.durduruldu_mu,
        mod: str | None = None,
    ):
        self.kok = Path(kok or config.BASE_DIR).resolve()
        self.depo = depo if depo is not None else GelisimDeposu()
        self.yedekci = yedekci or Yedekci(self.kok)
        self._denetci = denetci
        self._totp_kurulu = totp_kurulu
        self._totp_dogrula = totp_dogrula
        self._kosucu = test_kosucu
        self._durduruldu_mu = durduruldu_mu
        self._mod = mod

    @property
    def mod(self) -> str:
        return self._mod or pl.mod()

    # ------------------------------------------------------------ tarama
    def tara(self, dosyalar: list[str] | None = None) -> list[Bulgu]:
        """Statik bulgular + kayıtlı çalışma zamanı hatalarından gelen bulgular."""
        bulgular = kod_tara(self.kok, dosyalar)
        goruldu = {b.anahtar for b in bulgular}
        for hata in self.depo.hatalar(20):
            for iz in traceback_coz(hata["iz"]):
                b = iz_bulgusu(self.kok, iz)
                if b and b.anahtar not in goruldu and (dosyalar is None or b.dosya in dosyalar):
                    goruldu.add(b.anahtar)
                    bulgular.append(b)
        return bulgular

    def agac_ozeti(self) -> str:
        h = hashlib.sha256()
        for goreli in python_dosyalari(self.kok):
            h.update(goreli.encode())
            h.update((self.kok / goreli).read_bytes())
        return h.hexdigest()

    # ------------------------------------------------------------ onarım
    def onar(self, dosyalar: list[str] | None = None) -> OnarimSonucu:
        if self.mod == pl.KAPALI:
            return OnarimSonucu("Kendini geliştirme kapalı (BORU_GELISIM_MODU=kapali).")
        if not _CALISIYOR.acquire(blocking=False):
            return OnarimSonucu("Zaten bir onarım sürüyor; bitince 'öneriler' ile bak.")
        try:
            return self._onar(dosyalar)
        finally:
            _CALISIYOR.release()

    def _onar(self, dosyalar: list[str] | None) -> OnarimSonucu:
        bulgular = self.tara(dosyalar)
        if not bulgular:
            return OnarimSonucu("Kodumda düzeltilecek bir sorun bulmadım. ✅")
        sonuclar: list[dict] = []
        denenen: set[tuple] = set()
        taban: dn.TestSonucu | None = None
        taban_hazir = False

        # Önce kodu bozan hatalar, biçim en son (biçim önerisi dosyayı kilitlemesin)
        kuyruk = sorted(bulgular, key=lambda b: ONCELIK.get(b.tur, 5))
        while kuyruk and len(sonuclar) < AZAMI_YAMA:
            if self._durduruldu_mu():
                return OnarimSonucu("⛔ DUR bayrağı açık; onarım durdu.", sonuclar, len(bulgular))
            bulgu = kuyruk.pop(0)
            if bulgu.anahtar in denenen or self.depo.bekleyen_var(bulgu.dosya):
                continue
            denenen.add(bulgu.anahtar)
            yama = yama_uret(self.kok, bulgu)
            if yama is None:
                continue
            if self.depo.daha_once_denendi(yama.dosya, yama.eski_ozet, yama.yeni_ozet):
                continue
            if not taban_hazir:
                taban, taban_hazir = self._taban(), True
            oneri = self._isle(yama, taban)
            sonuclar.append(oneri)
            if oneri["durum"] == dp.UYGULANDI:
                # Dosya değişti: taban bayatladı (gerekirse yeniden koşulur), o dosyayı yeniden tara
                taban_hazir = False
                kuyruk = [b for b in kuyruk if b.dosya != yama.dosya]
                kuyruk = sorted(
                    kod_tara(self.kok, [yama.dosya]) + kuyruk,
                    key=lambda b: ONCELIK.get(b.tur, 5),
                )

        if not sonuclar:
            return OnarimSonucu(
                f"{len(bulgular)} bulgu var ama güvenle üretebildiğim yeni bir yama yok "
                "(ayrıntı: 'kendini tara').",
                bulgu_sayisi=len(bulgular),
            )
        return OnarimSonucu(self._ozet_metni(sonuclar), sonuclar, len(bulgular))

    def _taban(self) -> dn.TestSonucu | None:
        """Yamasız kodun test sonucu (ağaç özetine göre önbellekli)."""
        agac = self.agac_ozeti()
        if kayit := self.depo.taban(agac):
            return dn.TestSonucu(
                kayit["tamam"], kayit["gecen"], set(kayit["basarisiz"]), sure_sn=kayit["sure"]
            )
        sonuc = dn.test_et(self.kok, None, self._kosucu)
        if sonuc is not None:
            self.depo.taban_kaydet(
                agac,
                {
                    "tamam": sonuc.tamam,
                    "gecen": sonuc.gecen,
                    "basarisiz": sorted(sonuc.basarisiz),
                    "sure": sonuc.sure_sn,
                },
            )
        return sonuc

    def _isle(self, yama: Yama, taban: dn.TestSonucu | None) -> dict:
        siniflama = pl.siniflandir(yama.dosya, yama.tur, yama.eski, yama.yeni)
        kayit = {
            "sinif": siniflama.sinif,
            "tur": yama.tur,
            "dosya": yama.dosya,
            "bulgu": f"{yama.bulgu.satir}. satır: {yama.bulgu.mesaj}",
            "aciklama": yama.aciklama,
            "nedenler": siniflama.nedenler,
            "fark": yama.fark,
            "eski_ozet": yama.eski_ozet,
            "yeni_ozet": yama.yeni_ozet,
            "yeni_icerik": yama.yeni,
            "agac_ozet": self.agac_ozeti(),
        }
        if siniflama.sinif == pl.YASAK:
            oneri_id = self.depo.oneri_ekle(durum=dp.YASAKLANDI, **kayit)
            self._denetle("gelisim_yasak", oneri=oneri_id, dosya=yama.dosya)
            return self.depo.oneri(oneri_id)

        sonuc = dn.karsilastir(taban, dn.test_et(self.kok, yama, self._kosucu))
        kayit["deneme"] = sonuc.sozluk()
        if sonuc.durum == dn.KIRILDI:
            oneri_id = self.depo.oneri_ekle(durum=dp.BASARISIZ, **kayit)
            self._denetle("gelisim_deneme_kirildi", oneri=oneri_id, dosya=yama.dosya)
            return self.depo.oneri(oneri_id)

        otomatik = (
            siniflama.sinif == pl.OTOMATIK and sonuc.durum == dn.GECTI and self.mod == pl.HIBRIT
        )
        if not otomatik and sonuc.durum == dn.YAPILAMADI:
            kayit["nedenler"] = [*kayit["nedenler"], sonuc.ozet]
            kayit["sinif"] = pl.ONAY  # test kanıtı yok: otomatik sınıfta olsa da onaya düşer
        oneri_id = self.depo.oneri_ekle(durum=dp.ONAY_BEKLIYOR, **kayit)
        self._denetle("gelisim_oneri", oneri=oneri_id, dosya=yama.dosya, sinif=siniflama.sinif)
        if otomatik:
            basarili, mesaj = self._uygula(oneri_id, onaylayan="otomatik")
            if not basarili and self.depo.oneri(oneri_id)["durum"] == dp.ONAY_BEKLIYOR:
                self.depo.oneri_guncelle(oneri_id, not_=f"otomatik uygulanamadı: {mesaj}")
        return self.depo.oneri(oneri_id)

    def _uygula(self, oneri_id: int, onaylayan: str) -> tuple[bool, str]:
        oneri = self.depo.oneri(oneri_id)
        if self._durduruldu_mu():
            return False, "⛔ DUR bayrağı açık; uygulamadım."
        if not self._denetle(
            "gelisim_uygula_basla", oneri=oneri_id, dosya=oneri["dosya"], onaylayan=onaylayan
        ):
            return False, "Denetim kaydı yazılamadı; değişiklik yapmadım."
        try:
            klasor = self.yedekci.uygula(
                oneri_id, oneri["dosya"], oneri["eski_ozet"], oneri["yeni_icerik"]
            )
        except (CakismaHatasi, YedekHatasi, OSError) as e:
            self.depo.oneri_guncelle(oneri_id, durum=dp.BASARISIZ, not_=str(e))
            self._denetle("gelisim_uygulanamadi", oneri=oneri_id, neden=str(e))
            return False, f"Uygulanamadı: {e}"
        # İzle: uygulanan dosya ayrıştırılamıyorsa hemen geri al
        try:
            ast.parse((self.kok / oneri["dosya"]).read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover - yama üretici ayrıştırmayı zaten doğrular
            self.yedekci.geri_al(oneri_id, zorla=True)
            self.depo.oneri_guncelle(oneri_id, durum=dp.GERI_ALINDI, not_="ayrıştırılamadı")
            return False, "Uygulama sonrası dosya bozuldu; otomatik geri alındı."
        self.depo.oneri_guncelle(
            oneri_id, durum=dp.UYGULANDI, yedek=str(klasor), not_=f"onaylayan: {onaylayan}"
        )
        self._denetle(
            "gelisim_uygulandi", oneri=oneri_id, dosya=oneri["dosya"], onaylayan=onaylayan
        )
        return True, "Uygulandı."

    # ------------------------------------------------------------ sahip işlemleri
    def onayla(self, oneri_id: int, kod: str | None = None, onaylayan: str = "sahip") -> str:
        if self.mod == pl.KAPALI:
            return "Kendini geliştirme kapalı: bu sürümde kod değişikliği uygulanmaz."
        oneri = self.depo.oneri(oneri_id)
        if oneri is None or oneri["durum"] != dp.ONAY_BEKLIYOR:
            return f"Onay bekleyen {oneri_id} numaralı öneri yok."
        if self._totp_kurulu() and not self._totp_dogrula(kod):
            self._denetle("gelisim_ikinci_dogrulama_basarisiz", oneri=oneri_id)
            return f"Kod değişikliği ikinci doğrulama ister: öneri onayla {oneri_id} <TOTP kodu>"
        if ozet((self.kok / oneri["dosya"]).read_text(encoding="utf-8")) != oneri["eski_ozet"]:
            self.depo.oneri_guncelle(oneri_id, durum=dp.BASARISIZ, not_="dosya değişmiş")
            return f"{oneri['dosya']} öneriden sonra değişmiş; öneri geçersiz. 'kendini onar' ile yenisini üret."
        if oneri["agac_ozet"] != self.agac_ozeti():
            # Başka dosyalar değişti: deneme bayatladı, yeniden test et
            yama = Yama(oneri["dosya"], oneri["tur"], oneri["aciklama"],
                        (self.kok / oneri["dosya"]).read_text(encoding="utf-8"),
                        oneri["yeni_icerik"], Bulgu(oneri["tur"], oneri["dosya"], 0, ""))  # fmt: skip
            sonuc = dn.karsilastir(self._taban(), dn.test_et(self.kok, yama, self._kosucu))
            self.depo.oneri_guncelle(oneri_id, deneme=sonuc.sozluk(), agac_ozet=self.agac_ozeti())
            if sonuc.durum == dn.KIRILDI:
                self.depo.oneri_guncelle(oneri_id, durum=dp.BASARISIZ)
                return f"Kod değiştiği için yeniden test ettim: {sonuc.ozet} Uygulamadım."
        self._denetle("gelisim_onay", oneri=oneri_id, onaylayan=onaylayan)
        basarili, mesaj = self._uygula(oneri_id, onaylayan)
        return self.rapor(oneri_id) if basarili else mesaj

    def reddet(self, oneri_id: int) -> str:
        oneri = self.depo.oneri(oneri_id)
        if oneri is None or oneri["durum"] != dp.ONAY_BEKLIYOR:
            return f"Onay bekleyen {oneri_id} numaralı öneri yok."
        self.depo.oneri_guncelle(oneri_id, durum=dp.REDDEDILDI)
        self._denetle("gelisim_ret", oneri=oneri_id)
        return f"{oneri_id} numaralı öneriyi reddettim; aynı yamayı tekrar önermeyeceğim."

    def geri_al(self, oneri_id: int, zorla: bool = False) -> str:
        oneri = self.depo.oneri(oneri_id)
        if oneri is None or oneri["durum"] != dp.UYGULANDI:
            return f"Uygulanmış {oneri_id} numaralı öneri yok."
        try:
            dosya = self.yedekci.geri_al(oneri_id, zorla=zorla)
        except (CakismaHatasi, YedekHatasi) as e:
            return f"Geri alamadım: {e}"
        self.depo.oneri_guncelle(oneri_id, durum=dp.GERI_ALINDI)
        self._denetle("gelisim_geri_alindi", oneri=oneri_id, dosya=dosya)
        return f"↩️ {oneri_id} numaralı değişikliği geri aldım: {dosya} eski haline döndü."

    # ------------------------------------------------------------ rapor
    def rapor(self, oneri_id: int, fark: bool = True) -> str:
        o = self.depo.oneri(oneri_id)
        if o is None:
            return f"{oneri_id} numaralı öneri yok."
        d = o["deneme"] or {}
        satirlar = [
            f"🔧 Öneri #{o['id']} [{DURUM_ADI.get(o['durum'], o['durum'])}]",
            f"Hata: {TUR_ADI.get(o['tur'], o['tur'])} · {o['dosya']} · {o['bulgu']}",
            f"Çözüm: {o['aciklama']}",
            f"Test: {d.get('ozet', 'yapılmadı')}",
            f"Sınıf: {o['sinif']}" + (f" ({'; '.join(o['nedenler'])})" if o["nedenler"] else ""),
        ]
        if d.get("yeni_basarisiz"):
            satirlar.append("Kırılan testler: " + ", ".join(d["yeni_basarisiz"][:5]))
        if o["yedek"]:
            satirlar.append(f"Yedek: {o['yedek']}")
        if o["durum"] == dp.UYGULANDI:
            satirlar.append(f"Geri almak için: geri al {o['id']}")
        elif o["durum"] == dp.ONAY_BEKLIYOR:
            satirlar.append(f"Onay gerekiyor → öneri onayla {o['id']} · öneri reddet {o['id']}")
        if o["not_"]:
            satirlar.append(f"Not: {o['not_']}")
        if fark:
            satirlar.append("\n" + o["fark"][:3000])
        return "\n".join(satirlar)

    def _ozet_metni(self, sonuclar: list[dict]) -> str:
        satirlar = [f"🔧 Onarım turu: {len(sonuclar)} yama"]
        for o in sonuclar:
            satirlar.append(
                f"  #{o['id']} [{DURUM_ADI.get(o['durum'], o['durum'])}] "
                f"{TUR_ADI.get(o['tur'], o['tur'])} · {o['dosya']} · {o['aciklama']}"
            )
        bekleyen = [o["id"] for o in sonuclar if o["durum"] == dp.ONAY_BEKLIYOR]
        if bekleyen:
            satirlar.append(
                f"Onayını bekleyenler: {', '.join(map(str, bekleyen))} → ayrıntı: öneri <no>"
            )
        return "\n".join(satirlar)

    def teshis(self) -> str:
        """'Neden çalışmıyorsun?' cevabı: son hatalar + statik tarama özeti."""
        satirlar = []
        hatalar = self.depo.hatalar(5)
        if hatalar:
            satirlar.append("🩺 Son çalışma zamanı hataları:")
            for h in hatalar:
                yer = ""
                for iz in traceback_coz(h["iz"])[-1:]:
                    if b := iz_bulgusu(self.kok, iz):
                        yer = f" ({b.dosya}:{b.satir})"
                satirlar.append(f"  • {h['tur']}: {h['mesaj'][:120]}{yer} ×{h['sayi']}")
        else:
            satirlar.append("🩺 Kayıtlı çalışma zamanı hatası yok.")
        bulgular = kod_tara(self.kok)
        if bulgular:
            satirlar.append(f"Kod taramasında {len(bulgular)} bulgu:")
            satirlar += [
                f"  • {TUR_ADI.get(b.tur, b.tur)}: {b.dosya}:{b.satir} {b.mesaj}"
                for b in bulgular[:8]
            ]
        else:
            satirlar.append("Kod taramasında sorun yok.")
        return "\n".join(satirlar)

    def _denetle(self, olay: str, **ayrinti) -> bool:
        if self._denetci is None:
            return False
        try:
            self._denetci(olay, **ayrinti)
            return True
        except Exception:
            log.exception("Denetim kaydı yazılamadı: %s", olay)
            return False


def varsayilan_motor(kok: Path | None = None, cihaz_id: int | None = None) -> GelisimMotoru:
    """Denetim kaydı ve TOTP'si güvenlik veritabanına bağlı motor."""
    from server.ai.guvenlik.depo import GuvenlikDeposu

    gd = GuvenlikDeposu()
    return GelisimMotoru(
        kok,
        denetci=lambda olay, **a: gd.denetle(olay, cihaz_id, **a),
        totp_kurulu=gd.totp_var,
        totp_dogrula=lambda kod: bool(kod) and gd.totp_dogrula(kod),
    )
