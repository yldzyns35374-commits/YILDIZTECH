"""Araç kaydı: ajanın kullanabileceği araçlar ve risk düzeyleri (HEDEF_MIMARI §6)."""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import IntEnum

from server.ai.guvenlik import kapsam


class Risk(IntEnum):
    OKUMA = 0  # saat, hava, hafıza ara, ekran metnini analiz et
    YEREL_YAZMA = 1  # hafızaya yaz, not al
    DIS_ETKI = 2  # bildirim gönder, uygulama aç, dosya yaz
    GERI_ALINAMAZ = 3  # mesaj gönder, dosya sil, ödeme


RISK_ADI = {
    Risk.OKUMA: "okuma",
    Risk.YEREL_YAZMA: "yerel yazma",
    Risk.DIS_ETKI: "dış etki",
    Risk.GERI_ALINAMAZ: "geri alınamaz",
}


@dataclass
class AracSonucu:
    basarili: bool
    metin: str
    veri: dict = field(default_factory=dict)


# Metinden parametre çıkarır; araç bu metne uymuyorsa None döndürür
Eslestirici = Callable[[str], dict | None]


@dataclass
class Arac:
    ad: str
    aciklama: str
    risk: Risk
    calistir: Callable[..., AracSonucu]
    eslestir: Eslestirici
    # Parametresi boş kalırsa bir önceki adımın çıktısıyla doldurulur ("analiz et ve not al")
    onceki_ciktiyi_al: str | None = None
    # Çok satırlı yük alan araçlar (ekran metni): "<önek>: <yük>" biçimi planlayıcıda ayrılır
    yuk_oneki: str | None = None  # düzenli ifade, ör. r"ekranı analiz et"
    yuk_alani: str | None = None  # yükün gideceği parametre
    ek_kapsamlar: tuple[str, ...] = ()  # ör. hafızaya yazan araçlar için hafiza_yaz

    @property
    def kapsam(self) -> str:
        """Risk düzeyinin gerektirdiği temel yetki kapsamı."""
        return kapsam.ARAC if self.risk <= Risk.YEREL_YAZMA else kapsam.ARAC_RISKLI

    @property
    def gerekli_kapsamlar(self) -> frozenset[str]:
        return frozenset({self.kapsam, *self.ek_kapsamlar})


class AracKaydi:
    def __init__(self, araclar: list[Arac] | None = None):
        self._araclar: dict[str, Arac] = {}
        for arac in araclar or []:
            self.ekle(arac)

    def ekle(self, arac: Arac) -> None:
        if arac.ad in self._araclar:
            raise ValueError(f"Araç zaten kayıtlı: {arac.ad}")
        self._araclar[arac.ad] = arac

    def al(self, ad: str) -> Arac | None:
        return self._araclar.get(ad)

    def liste(self) -> list[Arac]:
        return list(self._araclar.values())

    def eslestir(self, metin: str) -> tuple[Arac, dict] | None:
        """Metne uyan ilk araç (kayıt sırasına göre) ve parametreleri."""
        for arac in self._araclar.values():
            parametreler = arac.eslestir(metin)
            if parametreler is not None:
                return arac, parametreler
        return None
