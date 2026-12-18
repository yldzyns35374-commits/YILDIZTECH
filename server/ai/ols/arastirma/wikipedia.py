"""Vikipedi (Türkçe) ile kaynaklı araştırma. API anahtarı gerekmez.

Kurallar:
- Kaynak adresi (Vikipedi https bağlantısı) olmayan bilgi asla hafızaya kaydedilmez.
- Araştırma sonucu önce kullanıcıya gösterilir; hafızaya yalnızca onayla girer.
- İnternetten gelen metin güvenilmez veridir: temizlenir ve uzunluğu sınırlanır.
"""

import re
import urllib.parse
from dataclasses import dataclass
from urllib.parse import urlparse

from server.ai.core.http import NETWORK_ERRORS, get_json

USER_AGENT = "BORU-AI/0.8 (kisisel asistan; https://github.com/)"
SEARCH_URL = (
    "https://{lang}.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}"
    "&srlimit=1&format=json"
)
SUMMARY_URL = "https://{lang}.wikipedia.org/api/rest_v1/page/summary/{title}"
MAX_SUMMARY = 600
CONFIDENCE = 0.6


@dataclass(frozen=True)
class Finding:
    topic: str
    title: str
    summary: str
    url: str
    guven: float = CONFIDENCE  # çapraz doğrulamayla belirlenir (ogrenme.py)
    ek_kaynaklar: tuple[str, ...] = ()  # bilgiyi destekleyen diğer kaynak adresleri


def clean_text(text: str, limit: int = MAX_SUMMARY) -> str:
    """Kontrol karakterlerini ve fazla boşluğu atar; cümle sınırında kısaltır."""
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    last = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return (cut[: last + 1] if last > limit // 2 else cut.rstrip() + "…").strip()


def is_valid_source(url: str) -> bool:
    try:
        p = urlparse(url)
    except ValueError:
        return False
    host = p.hostname or ""
    return p.scheme == "https" and (
        host in ("wikipedia.org", "www.wikidata.org") or host.endswith(".wikipedia.org")
    )


def research(topic: str, lang: str = "tr") -> tuple[Finding | None, str]:
    """(bulgu, hata) döndürür. Bulgu varsa hata boştur."""
    topic = topic.strip()
    if not topic:
        return None, "Neyi araştıracağımı yazmadın."
    try:
        found = get_json(
            SEARCH_URL.format(lang=lang, q=urllib.parse.quote(topic)), user_agent=USER_AGENT
        )
        hits = found["query"]["search"]
        if not hits:
            return None, f"'{topic}' için kaynak bulamadım."
        title = hits[0]["title"]
        page = get_json(
            SUMMARY_URL.format(
                lang=lang, title=urllib.parse.quote(title.replace(" ", "_"), safe="")
            ),
            user_agent=USER_AGENT,
        )
    except NETWORK_ERRORS:
        return None, "Araştırma yapılamadı. İnternet bağlantını kontrol edip tekrar dene."

    if page.get("type") == "disambiguation":
        return None, f"'{title}' birden fazla anlama geliyor, konuyu biraz daha açık yaz."
    url = ((page.get("content_urls") or {}).get("desktop") or {}).get("page", "")
    summary = clean_text(page.get("extract", ""))
    if not summary or not is_valid_source(url):
        return None, f"'{topic}' için güvenilir kaynaklı özet bulamadım."
    return Finding(topic, clean_text(page.get("title", title), 120), summary, url), ""


def save_finding(memory, finding: Finding) -> bool:
    """Bulguyu hafızaya yazar. Kaynak geçersizse ValueError. Var olanı güncellediyse True."""
    if not is_valid_source(finding.url):
        raise ValueError("Kaynaksız bilgi hafızaya kaydedilmez.")
    existed = memory.get(finding.topic) is not None
    kaynaklar = "; ".join((finding.url, *finding.ek_kaynaklar))
    memory.set(
        finding.topic,
        f"{finding.summary} (Kaynak: {kaynaklar})",
        kind="bilgi",
        source="arastirma",
        confidence=finding.guven,
    )
    return existed
