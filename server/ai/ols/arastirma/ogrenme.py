"""Öğrenme motoru (OLS-2 genişletmesi): doğrulamalı otomatik öğrenme.

BÖRÜ bilmediği bir konuyla karşılaşınca:
  1. önce hafızasına bakar (tam eşleşme, sonra benzerlik),
  2. yoksa birden fazla ücretsiz kaynağı paralel araştırır (kaynaklar.py),
  3. talimat/kod benzeri cümleleri atar ve kaynakları karşılaştırır (dogrulama.py),
  4. en az iki bağımsız kaynakça doğrulanan, çelişkisiz ve talimatsız bilgiyi kaynak
     adresleriyle hafızaya yazar (kaynak: arastirma, güven: doğrulamadan),
  5. doğrulanamayan bilgiyi kaydetmez: kullanıcıya gösterir ve onay ister,
  6. sonraki sorularda bilgiyi hafızadan (internetsiz) kullanır.

Mod (BORU_OGRENME): hibrit (varsayılan: doğrulanan kaydedilir, kalanı onaya) |
onayli (her kayıt onaya) | kapali (internetten öğrenme yok).
"""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass

from server.ai.core.matcher import normalize
from server.ai.core.memory_sqlite import LOW_CONFIDENCE
from server.ai.core.vector_memory import search as vector_search
from server.ai.ols.arastirma import kaynaklar as kaynak_modulu
from server.ai.ols.arastirma.dogrulama import Dogrulama, dogrula
from server.ai.ols.arastirma.wikipedia import Finding, save_finding

MODLAR = ("hibrit", "onayli", "kapali")
BENZERLIK_ESIGI = 0.6  # hafızadaki kayıt bu benzerlikte ise "biliniyor" sayılır
AZAMI_KONU = 80

BILINIYOR, KAYDEDILDI, ONAY_BEKLIYOR, BULUNAMADI, KAPALI = (
    "biliniyor",
    "kaydedildi",
    "onay_bekliyor",
    "bulunamadi",
    "kapali",
)

# "X nedir", "X kimdir", "X neresidir", "X ne demek", "X hakkında bilgi ver"
_SORU = re.compile(
    r"^(?P<konu>.+?)\s+(?:nedir|nelerdir|kimdir|kimlerdir|neresidir|nerededir|ne demek(?:tir)?"
    r"|ne anlama gelir|hakkında bilgi(?: ver)?|hakkında ne biliyorsun)\s*\??$",
    re.IGNORECASE,
)
_YASAK_KONU = re.compile(r"[<>{}`$|;\\]")


def mod() -> str:
    m = os.environ.get("BORU_OGRENME", "hibrit").strip().lower()
    return m if m in MODLAR else "hibrit"


def konu_cikar(metin: str) -> str | None:
    """Bilgi sorusundan konuyu çıkarır; bilgi sorusu değilse None."""
    m = _SORU.match((metin or "").strip())
    if not m:
        return None
    return konu_temizle(m.group("konu"))


def konu_temizle(konu: str) -> str | None:
    konu = re.sub(r"\s+", " ", (konu or "").strip(" ?!.,:'\"")).strip()
    if not konu or len(konu) > AZAMI_KONU or _YASAK_KONU.search(konu):
        return None
    return konu


@dataclass
class OgrenmeSonucu:
    durum: str
    konu: str
    cevap: str = ""  # hafızadaki ya da bulunan bilgi
    bulgu: Finding | None = None  # onay bekleyen ya da kaydedilen bulgu
    dogrulama: Dogrulama | None = None
    kayit: str | None = None  # hafızadaki kaydın sorusu (biliniyor)

    @property
    def mesaj(self) -> str:
        if self.durum == BILINIYOR:
            return self.cevap
        if self.durum == KAPALI:
            return "İnternetten öğrenme kapalı (BORU_OGRENME=kapali)."
        if self.durum == BULUNAMADI:
            return f"'{self.konu}' için güvenilir kaynaklı bilgi bulamadım."
        b, d = self.bulgu, self.dogrulama
        kaynaklar = "\n".join(f"  • {u}" for u in (b.url, *b.ek_kaynaklar))
        metin = f"📚 {b.title}\n{b.summary}\nKaynaklar:\n{kaynaklar}\nDoğrulama: {d.ozet()}"
        if self.durum == KAYDEDILDI:
            return metin + "\n✓ Doğrulandı, hafızama kaydettim; artık internetsiz de bilirim."
        return metin


class OgrenmeMotoru:
    def __init__(
        self,
        hafiza,
        kaynaklar=None,
        denetci: Callable[..., None] | None = None,
    ):
        self.hafiza = hafiza
        self.kaynaklar = kaynak_modulu.VARSAYILAN_KAYNAKLAR if kaynaklar is None else kaynaklar
        self.denetci = denetci or (lambda _olay, **_a: None)

    def bilinen(self, konu: str) -> tuple[str, str] | None:
        """Hafızada konuya karşılık gelen güvenilir kayıt: (soru, cevap)."""
        kayitlar = self.hafiza.all(min_confidence=LOW_CONFIDENCE)
        if not kayitlar:
            return None
        nk = normalize(konu)
        for soru, cevap in kayitlar.items():
            if normalize(soru) == nk:
                return soru, cevap
        sonuc = vector_search(konu, kayitlar, top_k=1, threshold=BENZERLIK_ESIGI)
        if sonuc:
            _skor, soru, cevap = sonuc[0]
            return soru, cevap
        return None

    def arastir(self, konu: str) -> Dogrulama:
        birincil = next((k.ad for k in self.kaynaklar if k.birincil), None)
        bulgular = kaynak_modulu.topla(konu, self.kaynaklar)
        return dogrula([(k.ad, b) for k, b in bulgular], birincil)

    def ogren(self, konu: str, *, kaydedebilir: bool = True, hafizaya_bak: bool = True):
        """Konuyu öğrenir. kaydedebilir=False ise (yetki/onaylı mod) hiçbir şey yazılmaz."""
        konu = konu_temizle(konu) or ""
        if not konu:
            return OgrenmeSonucu(BULUNAMADI, konu)
        if hafizaya_bak and (bilinen := self.bilinen(konu)):
            return OgrenmeSonucu(BILINIYOR, konu, cevap=bilinen[1], kayit=bilinen[0])
        if mod() == "kapali":
            return OgrenmeSonucu(KAPALI, konu)

        d = self.arastir(konu)
        if d.bulgu is None:
            return OgrenmeSonucu(BULUNAMADI, konu, dogrulama=d)
        bulgu = Finding(konu, d.bulgu.title, d.bulgu.summary, d.bulgu.url, d.guven,
                        d.bulgu.ek_kaynaklar)  # fmt: skip
        if d.dogrulandi and kaydedebilir and mod() == "hibrit":
            save_finding(self.hafiza, bulgu)
            self.denetci(
                "ogrenme_kayit",
                konu=konu,
                kaynaklar=[bulgu.url, *bulgu.ek_kaynaklar],
                guven=d.guven,
            )
            return OgrenmeSonucu(KAYDEDILDI, konu, cevap=bulgu.summary, bulgu=bulgu,
                                 dogrulama=d)  # fmt: skip
        if d.atilan_cumle:
            self.denetci("ogrenme_talimat_atildi", konu=konu, adet=d.atilan_cumle)
        return OgrenmeSonucu(ONAY_BEKLIYOR, konu, cevap=bulgu.summary, bulgu=bulgu, dogrulama=d)
