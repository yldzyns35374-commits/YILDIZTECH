"""Merkezi ayarlar. Hepsi ortam değişkeniyle (veya .env ile) değiştirilebilir."""

import logging
import os


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def web_host() -> str:
    # Güvenli varsayılan: yalnızca bu cihaz. Ağdan erişim için BORU_HOST=0.0.0.0
    return os.environ.get("BORU_HOST", "127.0.0.1")


def web_port() -> int:
    return _int("BORU_PORT", 8000)


def max_message_length() -> int:
    return _int("BORU_MAX_MESSAGE", 1000)


def rate_limit_per_minute() -> int:
    """IP başına dakikada en fazla kaç mesaj (0 = sınırsız)."""
    return _int("BORU_RATE_LIMIT", 30)


def setup_logging() -> None:
    level = os.environ.get("BORU_LOG_LEVEL", "WARNING").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.WARNING),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
