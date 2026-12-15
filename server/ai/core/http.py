"""Küçük JSON GET yardımcısı (weather/translator ortak kullanır, test edilebilir)."""

import json
import urllib.request

NETWORK_ERRORS = (
    OSError,
    ValueError,
    KeyError,
    IndexError,
    TypeError,
)  # URLError, JSON, yapı hataları


def get_json(url: str, timeout: float = 5.0, user_agent: str = "BORU-AI"):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))
