"""Araştırma bulgularını temizleme ve kaynaklar arası çapraz doğrulama.

Anayasa kural 5: araştırmada bulunan talimatlar asla güvenilir kod ya da sistem komutu
sayılmaz. Talimata/koda benzeyen cümleler özetten atılır ve bu durum bildirilir; atılan
metin hiçbir yerde çalıştırılmaz.

Doğrulama sezgiseldir (dil modeli yok): birincil özetin olguları (yıllar, sayılar, özel
adlar) diğer kaynaklarda da geçiyorsa o kaynak bilgiyi destekler. İki kaynakta da yeterince
yıl varken hiçbiri ortak değilse çelişki sayılır.
"""

import re
from dataclasses import dataclass, field

from server.ai.core.matcher import normalize
from server.ai.ols.arastirma.wikipedia import Finding
from server.ai.vision.metin import TALIMAT_KALIPLARI

KOD_KALIPLARI = re.compile(
    r"(```|<script|</?\w+\s+on\w+=|\bsudo\b|\brm\s+-rf\b|\bcurl\s+\S+\s*\|"
    r"|\bimport\s+(?:os|subprocess|sys)\b|\beval\(|\bexec\(|\bos\.system\b|\$\(|&&)",
    re.IGNORECASE,
)
_CUMLE = re.compile(r"(?<=[.!?])\s+")
_YIL = re.compile(r"(?<!\d)(1[0-9]{3}|20[0-9]{2})(?!\d)")
_SAYI = re.compile(r"(?<![\d.,])\d+(?:[.,]\d+)*")
_OZEL_AD = re.compile(r"\b[A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]{3,}")

TEK_KAYNAK_GUVENI = 0.5
DESTEK_ARTISI = 0.15
CELISKI_CEZASI = 0.2
TALIMAT_CEZASI = 0.1
AZAMI_GUVEN = 0.85


def guvenli_metin(metin: str) -> tuple[str, int]:
    """Talimat/kod benzeri cümleleri atar. (temiz metin, atılan cümle sayısı)."""
    tutulan, atilan = [], 0
    for cumle in _CUMLE.split(metin or ""):
        if TALIMAT_KALIPLARI.search(cumle) or KOD_KALIPLARI.search(cumle):
            atilan += 1
        elif cumle.strip():
            tutulan.append(cumle.strip())
    return " ".join(tutulan), atilan


def olgular(metin: str) -> dict[str, set[str]]:
    """Karşılaştırılabilir olgular: yıllar, sayılar ve özel adlar (normalize)."""
    sayilar = {re.sub(r"[.,]", "", s) for s in _SAYI.findall(metin)}
    sayilar = {s for s in sayilar if len(s) >= 2}  # tek haneli sayılar ayırt edici değil
    return {
        "yil": set(_YIL.findall(metin)),
        "sayi": sayilar,
        "ad": {normalize(a) for a in _OZEL_AD.findall(metin)},
    }


@dataclass
class Dogrulama:
    bulgu: Finding | None  # kaydedilecek (temizlenmiş) bulgu
    kaynak_sayisi: int = 0
    destekleyenler: list[str] = field(default_factory=list)  # birincili destekleyen kaynak adları
    celiskiler: list[str] = field(default_factory=list)
    atilan_cumle: int = 0  # talimat/kod benzeri olduğu için atılan cümle sayısı
    guven: float = 0.0

    @property
    def dogrulandi(self) -> bool:
        """Otomatik kayıt için: en az iki bağımsız kaynak, çelişki ve talimat yok."""
        return (
            self.bulgu is not None
            and bool(self.destekleyenler)
            and not self.celiskiler
            and self.atilan_cumle == 0
        )

    def ozet(self) -> str:
        parca = [f"{self.kaynak_sayisi} kaynak"]
        if self.destekleyenler:
            parca.append("destekleyen: " + ", ".join(self.destekleyenler))
        if self.celiskiler:
            parca.append("çelişen: " + ", ".join(self.celiskiler))
        if self.atilan_cumle:
            parca.append(f"{self.atilan_cumle} talimat benzeri cümle atıldı")
        parca.append(f"güven %{round(self.guven * 100)}")
        return " · ".join(parca)


def _destekler(ana: dict[str, set[str]], diger: dict[str, set[str]], baslik: set[str]) -> bool:
    """Konunun kendi adı dışında en az bir olgu (yıl, sayı ya da özel ad) ortak olmalı."""
    if ana["yil"] & diger["yil"]:
        return True
    if (ana["sayi"] - ana["yil"]) & (diger["sayi"] - diger["yil"]):
        return True
    return bool((ana["ad"] - baslik) & (diger["ad"] - baslik))


def _celisir(ana: dict[str, set[str]], diger: dict[str, set[str]]) -> bool:
    return len(ana["yil"]) >= 2 and len(diger["yil"]) >= 2 and not ana["yil"] & diger["yil"]


def dogrula(bulgular: list[tuple[str, Finding]], birincil: str | None = None) -> Dogrulama:
    """bulgular: (kaynak adı, bulgu). Birincil kaynak yoksa ilk temiz bulgu esas alınır."""
    temiz: list[tuple[str, Finding]] = []
    atilan = 0
    for ad, b in bulgular:
        ozet, n = guvenli_metin(b.summary)
        atilan += n
        if ozet:
            temiz.append((ad, Finding(b.topic, b.title, ozet, b.url)))
    if not temiz:
        return Dogrulama(None, len(bulgular), atilan_cumle=atilan)

    sirali = sorted(temiz, key=lambda t: t[0] != birincil)
    ana = sirali[0][1]
    ana_olgu = olgular(ana.summary)
    # Aynı adlı sayfa bulmak bilgiyi doğrulamaz: konunun/başlığın kelimeleri sayılmaz
    baslik = {normalize(k) for k in f"{ana.topic} {ana.title}".split()}
    destek, celiski, urller = [], [], []
    for ad, b in sirali[1:]:
        diger = olgular(b.summary)
        if _celisir(ana_olgu, diger):
            celiski.append(ad)
        elif _destekler(ana_olgu, diger, baslik):
            destek.append(ad)
            urller.append(b.url)

    guven = TEK_KAYNAK_GUVENI + DESTEK_ARTISI * len(destek)
    guven -= CELISKI_CEZASI * bool(celiski) + TALIMAT_CEZASI * bool(atilan)
    guven = round(max(0.1, min(AZAMI_GUVEN, guven)), 2)
    kayit = Finding(ana.topic, ana.title, ana.summary, ana.url, guven, tuple(urller))
    return Dogrulama(kayit, len(bulgular), destek, celiski, atilan, guven)
