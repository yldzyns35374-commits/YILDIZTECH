"""Çeviri (Google Translate'in resmi olmayan ücretsiz uç noktası).

Not: Bu uç nokta resmi bir API değildir ve haber verilmeden değişebilir/kapanabilir.
Kalıcı kullanım için resmi bir çeviri servisine geçilmelidir.
"""

import logging
import urllib.parse

from server.ai.core.http import NETWORK_ERRORS, get_json

log = logging.getLogger(__name__)
URL = (
    "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={lang}&dt=t&q={text}"
)


def translate(text: str, target_lang: str = "tr") -> str:
    """Metni hedef dile çevirir. (Varsayılan: Türkçe)"""
    url = URL.format(lang=urllib.parse.quote(target_lang), text=urllib.parse.quote(text))
    try:
        data = get_json(url, user_agent="Mozilla/5.0")
        return "".join(part[0] for part in data[0] if part[0])
    except NETWORK_ERRORS as e:
        log.warning("Çeviri hatası: %s", e)
        return "Çeviri yapılamadı. İnternet bağlantını kontrol edip tekrar dene."
