"""Karar çekirdeğinin veri tipleri.

Her motor bir mesaj için en fazla bir **aday** cevap önerir; yönlendirici adayları puanlar
ve en iyisini çalıştırır. Pahalı işler (bulut, cihaz komutu) yalnızca aday seçilirse çalışır.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

BILINMEYEN_NIYET = "diger"  # intent.UNKNOWN ile aynı


@dataclass(frozen=True)
class Algi:
    """Bir mesajın tek seferde çıkarılan özeti: bütün motorlar aynısını görür."""

    metin: str
    kucuk: str  # metin.lower()
    normal: str  # noktalama/aksan temizlenmiş (eşleştirme için)
    niyet: str = BILINMEYEN_NIYET  # sinir ağı tahmini (eşik altındaysa "diger")
    niyet_guveni: float = 0.0


@dataclass
class Aday:
    motor: str  # "kural", "hafiza", "sinir_agi", "bulut", "arac", "cihaz", "bilinmeyen"
    guven: float  # 0-1: motorun kendi tahmini
    calistir: Callable[[], Any]  # seçilirse çalışır; None dönerse sıradaki adaya geçilir
    maliyet: float = 0.0  # ağ, para, süre (0-1)
    bonus: float = 0.0  # kesin kural, tam eşleşen hafıza
    ogrenir: bool = True  # başarı oranı geri bildirimden öğrenilir mi
    gerekce: str = ""  # karar izinde görünür
    kayit: str | None = None  # hafıza kaydı (geri bildirim için)


class Motor(Protocol):
    ad: str

    def oner(self, algi: Algi) -> Aday | None: ...


@dataclass
class Puanli:
    aday: Aday
    puan: float
    basari: float  # öğrenilmiş başarı oranı (öğrenmeyen motorda 1.0)


@dataclass
class Karar:
    algi: Algi
    siralama: list[Puanli]
    secilen: Aday | None = None
    cevap: Any = None
    basarisiz: list[str] = field(default_factory=list)  # çalıştırılıp cevap vermeyenler
