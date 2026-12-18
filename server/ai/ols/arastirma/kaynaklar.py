"""Öğrenme motorunun ücretsiz, anahtarsız bilgi kaynakları.

Her kaynak aynı biçimde (Finding | None, hata) döndürür. Kaynaklar birbirinden bağımsız
olduğu için paralel sorgulanır; biri yavaş ya da kapalıysa diğerleri yine sonuç verir.
İnternetten gelen her metin güvenilmez veridir: yalnızca özet metni ve https kaynak adresi
alınır, hiçbiri kod veya komut olarak yorumlanmaz.
"""

import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from server.ai.core.http import NETWORK_ERRORS
from server.ai.ols.arastirma import wikipedia
from server.ai.ols.arastirma.wikipedia import Finding, clean_text, is_valid_source

WIKIDATA_URL = (
    "https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q}"
    "&language=tr&uselang=tr&limit=1&format=json"
)
WIKIDATA_SAYFA = "https://www.wikidata.org/wiki/{id}"


@dataclass(frozen=True)
class Kaynak:
    ad: str
    sorgula: Callable[[str], tuple[Finding | None, str]]
    birincil: bool = False  # kaydedilecek özet tercihen bu kaynaktan alınır


def vikipedi_tr(konu: str) -> tuple[Finding | None, str]:
    return wikipedia.research(konu, "tr")


def vikipedi_en(konu: str) -> tuple[Finding | None, str]:
    return wikipedia.research(konu, "en")


def vikiveri(konu: str) -> tuple[Finding | None, str]:
    """Wikidata kısa tanımı: tek cümlelik ama bağımsız bir doğrulama kaynağı."""
    try:
        veri = wikipedia.get_json(
            WIKIDATA_URL.format(q=urllib.parse.quote(konu)), user_agent=wikipedia.USER_AGENT
        )
        sonuclar = veri.get("search") or []
    except NETWORK_ERRORS:
        return None, "Vikiveri'ye ulaşılamadı."
    if not sonuclar:
        return None, "Vikiveri'de kayıt yok."
    ilk = sonuclar[0]
    kimlik = str(ilk.get("id", ""))
    tanim = clean_text(ilk.get("description", ""), 300)
    url = WIKIDATA_SAYFA.format(id=urllib.parse.quote(kimlik))
    if not kimlik or not tanim or not is_valid_source(url):
        return None, "Vikiveri'de tanım yok."
    return Finding(konu, clean_text(ilk.get("label", konu), 120), tanim, url), ""


VARSAYILAN_KAYNAKLAR = (
    Kaynak("Vikipedi (tr)", vikipedi_tr, birincil=True),
    Kaynak("Wikipedia (en)", vikipedi_en),
    Kaynak("Vikiveri", vikiveri),
)


def topla(
    konu: str, kaynaklar=VARSAYILAN_KAYNAKLAR, zaman_asimi: float = 12.0
) -> list[tuple[Kaynak, Finding]]:
    """Kaynakları paralel sorgular; yalnızca geçerli https kaynaklı bulguları döndürür."""
    sonuc: list[tuple[Kaynak, Finding]] = []
    if not kaynaklar:
        return sonuc
    with ThreadPoolExecutor(max_workers=len(kaynaklar)) as havuz:
        isler = [(k, havuz.submit(k.sorgula, konu)) for k in kaynaklar]
        for kaynak, is_ in isler:
            try:
                bulgu, _hata = is_.result(timeout=zaman_asimi)
            except Exception:  # bir kaynağın çökmesi diğerlerini durdurmaz
                continue
            if bulgu is not None and is_valid_source(bulgu.url):
                sonuc.append((kaynak, bulgu))
    return sonuc
