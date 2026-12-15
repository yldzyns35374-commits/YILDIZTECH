import urllib.error

import pytest

from server.ai.core import translator, weather


def fake_get_json(routes):
    def _get(url, **kw):
        for key, value in routes.items():
            if key in url:
                if isinstance(value, Exception):
                    raise value
                return value
        raise AssertionError(f"beklenmeyen url: {url}")

    return _get


# --- hava durumu ---
@pytest.mark.parametrize(
    "city,expected",
    [
        ("İstanbul", ["Istanbul"]),
        ("izmir'de", ["Izmir"]),
        ("istanbulda", ["Istanbulda", "Istanbul"]),
        ("Isparta", ["Isparta", "Ispar"]),
        ("Muğla", ["Mugla"]),
    ],
)
def test_city_candidates(city, expected):
    assert weather.city_candidates(city) == expected


def test_weather_success(monkeypatch):
    monkeypatch.setattr(
        weather,
        "get_json",
        fake_get_json(
            {
                "geocoding": {"results": [{"name": "Ankara", "latitude": 39.9, "longitude": 32.8}]},
                "forecast": {
                    "current_weather": {"temperature": 7.5, "weathercode": 61, "windspeed": 12}
                },
            }
        ),
    )
    out = weather.get_weather("ankara")
    assert "Ankara" in out and "7.5°C" in out and "Hafif yağmurlu" in out and "12 km/s" in out


def test_weather_falls_back_to_suffix_stripped_name(monkeypatch):
    calls = []

    def get(url, **kw):
        calls.append(url)
        if "geocoding" in url:
            if "name=Konyada" in url:
                return {}
            return {"results": [{"name": "Konya", "latitude": 1, "longitude": 2}]}
        return {"current_weather": {"temperature": 1, "weathercode": 0, "windspeed": 2}}

    monkeypatch.setattr(weather, "get_json", get)
    assert "Konya" in weather.get_weather("konyada")
    assert sum("geocoding" in c for c in calls) == 2


def test_weather_city_not_found(monkeypatch):
    monkeypatch.setattr(weather, "get_json", fake_get_json({"geocoding": {}}))
    assert "bulamadım" in weather.get_weather("zzzz")


def test_weather_network_error(monkeypatch):
    monkeypatch.setattr(
        weather, "get_json", fake_get_json({"geocoding": urllib.error.URLError("yok")})
    )
    assert "alınamadı" in weather.get_weather("ankara")


# --- çeviri ---
def test_translate_success(monkeypatch):
    monkeypatch.setattr(
        translator, "get_json", lambda url, **kw: [[["merhaba", "hello"], ["!", "!"]]]
    )
    assert translator.translate("hello") == "merhaba!"


def test_translate_error(monkeypatch):
    def boom(url, **kw):
        raise TimeoutError

    monkeypatch.setattr(translator, "get_json", boom)
    assert "yapılamadı" in translator.translate("hello")
