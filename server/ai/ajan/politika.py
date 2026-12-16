"""Risk politikası (anayasa madde 2) ve bütçe.

| Risk            | Varsayılan                                       |
|-----------------|--------------------------------------------------|
| 0 Okuma         | Otomatik                                         |
| 1 Yerel yazma   | Otomatik + denetim kaydı                         |
| 2 Dış etki      | Her seferinde açık onay                          |
| 3 Geri alınamaz | Onay + ikinci doğrulama (TOTP; ileride biyometrik)|
"""

import re
from dataclasses import dataclass

from server.ai.ajan.kayit import Risk
from server.ai.vision.metin import maskele


@dataclass(frozen=True)
class Butce:
    azami_adim: int = 8
    azami_sure_sn: float = 60.0


def onay_gerekli(risk: Risk) -> bool:
    return risk >= Risk.DIS_ETKI


def ikinci_dogrulama_gerekli(risk: Risk) -> bool:
    return risk >= Risk.GERI_ALINAMAZ


_GIZLI_ANAHTAR = re.compile(r"(sifre|şifre|parola|token|anahtar|key|kod|secret|pin)", re.I)


def denetim_icin_maskele(parametreler: dict) -> dict:
    """Denetim kaydına giden parametreler: gizli alanlar ve IBAN/kart/kod maskelenir (anayasa 4)."""
    temiz = {}
    for ad, deger in parametreler.items():
        if _GIZLI_ANAHTAR.search(ad):
            temiz[ad] = "•••"
        elif isinstance(deger, str):
            temiz[ad] = maskele(deger)[0][:200]
        else:
            temiz[ad] = deger
    return temiz
