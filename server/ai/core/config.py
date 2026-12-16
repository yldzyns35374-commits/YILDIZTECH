"""Merkezi ayarlar. Hepsi ortam değişkeniyle (veya .env ile) değiştirilebilir."""

import ipaddress
import logging
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
# Projeyle gelen veri (hazır niyet modeli, altın set). Varsayılan veri klasörü de budur.
BUNDLED_DATA_DIR = BASE_DIR / "database"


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


def sahip_yalniz_yerel() -> bool:
    """Açıksa sahip parolası yalnızca bu cihazdan (127.0.0.1) kabul edilir; uzaktan
    yalnızca eşleştirilmiş cihazların token'ı geçer (telefon sunucu modu)."""
    return os.environ.get("BORU_SAHIP_YALNIZ_YEREL", "").strip().lower() in ("1", "true", "evet")


def izinli_aglar() -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    """BORU_IZINLI_AGLAR='127.0.0.0/8,100.64.0.0/10': yalnızca bu ağlardan istek kabul edilir.
    Boşsa sınır yok. Hatalı girdiler yok sayılır (ve günlüğe yazılır)."""
    aglar = []
    for parca in os.environ.get("BORU_IZINLI_AGLAR", "").split(","):
        if not (parca := parca.strip()):
            continue
        try:
            aglar.append(ipaddress.ip_network(parca, strict=False))
        except ValueError:
            logging.getLogger(__name__).warning("BORU_IZINLI_AGLAR: geçersiz ağ %r", parca)
    return aglar


def karar_modu() -> str:
    """'yeni' (varsayılan): aday tabanlı karar çekirdeği. 'eski': Faz 2 öncesi sabit sıra."""
    return "eski" if os.environ.get("BORU_KARAR", "").strip().lower() == "eski" else "yeni"


DAGITIMLAR = ("sunucu", "tam", "play")


def dagitim() -> str:
    """Nasıl kuruldu: 'sunucu' (Termux/Linux/Docker), 'tam' (dışarıdan kurulan APK) ya da
    'play' (Google Play sürümü: kod değiştiren özellikler kapalı)."""
    d = os.environ.get("BORU_DAGITIM", "sunucu").strip().lower()
    return d if d in DAGITIMLAR else "sunucu"


def android_mi() -> bool:
    return dagitim() in ("tam", "play")


def max_message_length() -> int:
    return _int("BORU_MAX_MESSAGE", 1000)


def rate_limit_per_minute() -> int:
    """IP başına dakikada en fazla kaç mesaj (0 = sınırsız)."""
    return _int("BORU_RATE_LIMIT", 30)


def data_dir() -> Path:
    """Yazılabilir veri klasörü (hafıza, profil, model, günlükler).

    BORU_DATA_DIR ile değiştirilir: testler geçici klasör, sunucu ve telefon kendi
    klasörünü kullanır. Her çağrıda okunur, böylece içe aktarma sırası önemli değildir.
    """
    custom = os.environ.get("BORU_DATA_DIR")
    return Path(custom).expanduser() if custom else BUNDLED_DATA_DIR


def data_path(*parts: str) -> Path:
    return data_dir().joinpath(*parts)


def setup_logging() -> None:
    level = os.environ.get("BORU_LOG_LEVEL", "WARNING").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.WARNING),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
