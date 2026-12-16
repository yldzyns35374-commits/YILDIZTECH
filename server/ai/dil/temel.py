"""Dil modeli soyutlaması: bulut (Groq), ileride yerel model (llama.cpp) aynı arayüzle.

Karar çekirdeği hangi modelin çalıştığını bilmez; yalnızca `DilModeli` ister.
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ModelCevabi:
    metin: str | None  # None: cevap yok (hata metni `hata`da)
    hata: str = ""
    model: str = ""

    @property
    def basarili(self) -> bool:
        return bool(self.metin)


class DilModeli(Protocol):
    ad: str
    yetenekler: frozenset[str]  # {"sohbet", "arac_cagirma", "json", "uzun_baglam"}
    yerel: bool  # True: veri cihazdan çıkmaz (gizli bağlam gönderilebilir)

    def hazir_mi(self) -> bool: ...

    def tamamla(self, mesajlar: list[dict], zaman_asimi: float = 30.0) -> ModelCevabi: ...


class YokModel:
    """Hiç model yokken: her zaman 'hazır değil', cevabı hep boş."""

    ad = "yok"
    yetenekler: frozenset[str] = frozenset()
    yerel = True

    def hazir_mi(self) -> bool:
        return False

    def tamamla(self, mesajlar: list[dict], zaman_asimi: float = 30.0) -> ModelCevabi:
        return ModelCevabi(None, "kullanılabilir dil modeli yok", self.ad)
