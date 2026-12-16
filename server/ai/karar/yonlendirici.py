"""Aday tabanlı yönlendirici: motorlardan adayları toplar, puanlar, en iyisini çalıştırır.

    puan = güven × başarı(motor, niyet) − λ × maliyet + bonus

Seçilen aday cevap veremezse (ör. bulut hatası) sıradakine geçilir. Puanlar eşitse
motorların veriliş sırası (eski sabit sıra) belirler.
"""

import logging
from collections.abc import Iterable

from server.ai.karar.depo import KararDeposu
from server.ai.karar.temel import Algi, Karar, Motor, Puanli

log = logging.getLogger(__name__)

MALIYET_AGIRLIGI = 0.2  # λ


class Yonlendirici:
    def __init__(self, depo: KararDeposu, maliyet_agirligi: float = MALIYET_AGIRLIGI):
        self.depo = depo
        self.maliyet_agirligi = maliyet_agirligi

    def puanla(self, algi: Algi, motorlar: Iterable[Motor]) -> list[Puanli]:
        puanlilar: list[tuple[float, int, Puanli]] = []
        for sira, motor in enumerate(motorlar):
            try:
                aday = motor.oner(algi)
            except Exception:  # bir motorun hatası kararı düşürmesin
                log.exception("Motor öneri hatası: %s", getattr(motor, "ad", motor))
                continue
            if aday is None:
                continue
            basari = self.depo.basari(aday.motor, algi.niyet) if aday.ogrenir else 1.0
            puan = aday.guven * basari - self.maliyet_agirligi * aday.maliyet + aday.bonus
            puanlilar.append((puan, sira, Puanli(aday, puan, basari)))
        puanlilar.sort(key=lambda x: (-x[0], x[1]))
        return [p for _, _, p in puanlilar]

    def karar_ver(self, algi: Algi, motorlar: Iterable[Motor]) -> Karar:
        karar = Karar(algi, self.puanla(algi, motorlar))
        for p in karar.siralama:
            cevap = p.aday.calistir()
            if cevap is not None:
                karar.secilen, karar.cevap = p.aday, cevap
                break
            karar.basarisiz.append(p.aday.motor)
        try:
            self.depo.iz_kaydet(karar)
        except Exception:  # iz yazılamasa da cevap verilir
            log.exception("Karar izi yazılamadı")
        return karar
