"""Canlı hava durumu (Open-Meteo, anahtarsız ve ücretsiz)."""

import logging
import urllib.parse

from server.ai.core.http import NETWORK_ERRORS, get_json
from server.ai.core.matcher import TR_CHAR_MAP

log = logging.getLogger(__name__)

GEO_URL = (
    "https://geocoding-api.open-meteo.com/v1/search?name={name}&count=1&language=tr&format=json"
)
FORECAST_URL = (
    "https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
)

WEATHER_CODES = {
    0: "Açık", 1: "Az bulutlu", 2: "Parçalı bulutlu", 3: "Kapalı",
    45: "Sisli", 48: "Kırağılı sis", 51: "Hafif çisenti", 53: "Çisenti",
    55: "Yoğun çisenti", 61: "Hafif yağmurlu", 63: "Yağmurlu", 65: "Şiddetli yağmurlu",
    71: "Hafif kar", 73: "Kar yağışlı", 75: "Yoğun kar", 95: "Fırtına",
}  # fmt: skip

_SUFFIXES = ("da", "de", "ta", "te")


def city_candidates(city: str) -> list[str]:
    """Aranacak adlar: önce olduğu gibi, sonra ek (-da/-de/-ta/-te) atılmış hâli.

    "Isparta" gibi ek gibi görünen şehir adları bozulmasın diye ilk deneme ham addır.
    """
    # Önce Türkçe harfleri çevir: "İ".lower() Python'da i + birleşik nokta üretir
    name = city.split("'")[0].strip().translate(TR_CHAR_MAP).lower()
    candidates = [name.capitalize()]
    if name.endswith(_SUFFIXES) and len(name) > 3:
        candidates.append(name[:-2].capitalize())
    return candidates


def _find_place(city: str) -> dict | None:
    for query in city_candidates(city):
        geo = get_json(GEO_URL.format(name=urllib.parse.quote(query)))
        if geo.get("results"):
            return geo["results"][0]
    return None


def get_weather(city: str) -> str:
    """Şehir adına göre canlı hava durumunu döndürür."""
    try:
        place = _find_place(city)
        if place is None:
            return f"Üzgünüm, '{city}' şehrini bulamadım."
        data = get_json(FORECAST_URL.format(lat=place["latitude"], lon=place["longitude"]))
        current = data.get("current_weather", {})
        desc = WEATHER_CODES.get(current.get("weathercode", 0), "Bilinmiyor")
        return (
            f"🌤️ {place['name']} için hava durumu:\n"
            f"Sıcaklık: {current.get('temperature')}°C\n"
            f"Durum: {desc}\n"
            f"Rüzgar: {current.get('windspeed')} km/s"
        )
    except NETWORK_ERRORS as e:
        log.warning("Hava durumu hatası: %s", e)
        return "Hava durumu alınamadı. İnternet bağlantını kontrol edip tekrar dene."
