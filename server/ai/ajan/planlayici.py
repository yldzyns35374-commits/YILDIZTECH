"""Kural tabanlı planlayıcı: hedef cümlesini araç adımlarına böler.

"pil ne kadar sonra bildirim gönder" -> [pil, bildirim(önceki çıktı)]

Dil modeli gerekmez; telefonda internetsiz çalışır. Araç çağırabilen bir DilModeli
geldiğinde (Faz 9) aynı Plan yapısını üreten ikinci bir planlayıcı eklenecek.
Planlayıcı YALNIZCA sahibin yazdığı hedefi okur; araç çıktılarından plan üretmez (anayasa 5).
"""

import re
from dataclasses import dataclass, field

from server.ai.ajan.kayit import Arac, AracKaydi

# Adımları ayıran bağlaçlar. " ve " yalnızca iki tarafı da bir araca uyuyorsa böler.
_KESIN_AYIRICI = re.compile(
    r"\s*(?:;|\n|,?\s+(?:ve\s+)?(?:sonra|ardından|ardindan|daha sonra|en son)\s+)\s*",
    re.IGNORECASE,
)
_VE = re.compile(r"\s+ve\s+", re.IGNORECASE)
_SONDAKI_BAGLAC = re.compile(
    r"[\s,;]*(?:\b(?:ve\s+)?(?:sonra|ardından|ardindan|daha sonra|en son))?\s*$", re.IGNORECASE
)
# Çok satırlı yükü bitiren satır: "sonra not al", "ardından bildirim gönder"
_YUK_SONU = re.compile(
    r"^\s*(?:ve\s+)?(?:sonra|ardından|ardindan|daha sonra|en son)\b\s*", re.IGNORECASE
)


@dataclass
class Adim:
    arac: str
    parametreler: dict
    metin: str  # adımın kaynağı olan cümle parçası


@dataclass
class Plan:
    hedef: str
    adimlar: list[Adim] = field(default_factory=list)
    anlasilmayan: list[str] = field(default_factory=list)

    @property
    def gecerli(self) -> bool:
        return bool(self.adimlar) and not self.anlasilmayan


def _parcala(hedef: str, kayit: AracKaydi) -> list[str]:
    parcalar = [p.strip(" ,.") for p in _KESIN_AYIRICI.split(hedef) if p and p.strip(" ,.")]
    sonuc: list[str] = []
    for parca in parcalar:
        alt = [a.strip(" ,.") for a in _VE.split(parca) if a.strip(" ,.")]
        if len(alt) > 1 and all(kayit.eslestir(a) for a in alt):
            sonuc.extend(alt)
        else:
            sonuc.append(parca)
    return sonuc


def _yuku_ayir(hedef: str, kayit: AracKaydi) -> tuple[str, tuple[Arac, str] | None, str]:
    """İlk "<yük öneki>: <yük>" bölümünü ayırır: (öncesi, (araç, yük), sonrası).

    Yük tek satırsa ilk bağlaçta ("sonra", "ardından") biter; çok satırlıysa bağlaçla başlayan
    satıra kadar sürer. Böylece OCR metni satırlarına bölünmez.
    """
    en_erken: tuple[int, int, Arac] | None = None
    for arac in kayit.liste():
        if not arac.yuk_oneki:
            continue
        m = re.search(rf"(?:^|\s)(?:{arac.yuk_oneki})\s*:", hedef, re.IGNORECASE)
        if m and (en_erken is None or m.start() < en_erken[0]):
            en_erken = (m.start(), m.end(), arac)
    if en_erken is None:
        return hedef, None, ""
    bas, son, arac = en_erken
    once = _SONDAKI_BAGLAC.sub("", hedef[:bas])  # "saat kaç sonra ekranı analiz et: ..."
    kalan = hedef[son:].lstrip(" \t")
    if "\n" not in kalan.strip():
        parcalar = _KESIN_AYIRICI.split(kalan.strip(), maxsplit=1)
        return once, (arac, parcalar[0]), parcalar[1] if len(parcalar) > 1 else ""
    satirlar = kalan.split("\n")
    for i, satir in enumerate(satirlar):
        if i and _YUK_SONU.match(satir):
            sonra = "\n".join([_YUK_SONU.sub("", satir, count=1), *satirlar[i + 1 :]])
            return once, (arac, "\n".join(satirlar[:i])), sonra
    return once, (arac, kalan), ""


def planla(hedef: str, kayit: AracKaydi) -> Plan:
    plan = Plan(hedef=hedef.strip())
    once, yuk, sonra = _yuku_ayir(plan.hedef, kayit)
    _ekle(plan, once, kayit)
    if yuk is not None:
        arac, metin = yuk
        if metin.strip():
            plan.adimlar.append(Adim(arac.ad, {arac.yuk_alani: metin.strip()}, arac.ad))
        else:
            plan.anlasilmayan.append(f"{arac.ad} (boş metin)")
    if sonra.strip():
        alt = planla(sonra, kayit)
        plan.adimlar.extend(alt.adimlar)
        plan.anlasilmayan.extend(alt.anlasilmayan)
    return plan


def _ekle(plan: Plan, metin: str, kayit: AracKaydi) -> None:
    for parca in _parcala(metin, kayit):
        bulunan = kayit.eslestir(parca)
        if bulunan is None:
            plan.anlasilmayan.append(parca)
            continue
        arac, parametreler = bulunan
        plan.adimlar.append(Adim(arac.ad, parametreler, parca))
