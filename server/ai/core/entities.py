"""BÖRÜ V6 - Varlık çıkarımı (entity extraction).

Metinden şehir, sayı, yön, zaman, cihaz gibi varlıkları çıkarır.
"""

import re

from server.ai.core.matcher import normalize

CITIES = {
    "istanbul",
    "ankara",
    "izmir",
    "bursa",
    "antalya",
    "adana",
    "konya",
    "gaziantep",
    "mersin",
    "kayseri",
    "eskişehir",
    "diyarbakır",
    "samsun",
    "denizli",
    "malatya",
    "trabzon",
    "erzurum",
    "van",
    "batman",
    "elazığ",
    "sivas",
    "manisa",
    "balıkesir",
    "aydın",
    "tekirdağ",
    "muğla",
    "sakarya",
    "ordu",
    "afyon",
    "çorum",
    "kütahya",
    "tokat",
    "zonguldak",
    "edirne",
    "çanakkale",
    "ısparta",
    "burdur",
    "aksaray",
    "karaman",
    "niğde",
    "nevşehir",
    "kırşehir",
    "yozgat",
    "kırıkkale",
    "bolu",
    "düzce",
    "bartın",
    "karabük",
    "kastamonu",
    "sinop",
    "amasya",
    "çankırı",
    "gümüşhane",
    "bayburt",
    "artvin",
    "ardahan",
    "kars",
    "iğdır",
    "ağrı",
    "muş",
    "bitlis",
    "siirt",
    "şırnak",
    "hakkari",
    "bingöl",
    "tunceli",
    "erzincan",
    "giresun",
    "rize",
    "yalova",
    "bilecik",
    "kocaeli",
    "kilis",
    "osmaniye",
    "hatay",
    "mardin",
    "adıyaman",
}

DIRECTIONS = {
    "sağ": "sag",
    "sag": "sag",
    "sağa": "sag",
    "saga": "sag",
    "sağ taraf": "sag",
    "sağa dön": "sag",
    "sağa kır": "sag",
    "sol": "sol",
    "sola": "sol",
    "sol taraf": "sol",
    "sola dön": "sol",
    "sola kır": "sol",
    "ileri": "ileri",
    "ilerle": "ileri",
    "düz": "ileri",
    "geri": "geri",
    "geriye": "geri",
    "geri dön": "geri",
    "geri git": "geri",
}

TIMES = {
    "bugün": "bugün",
    "bugun": "bugün",
    "yarın": "yarın",
    "yarin": "yarın",
    "dün": "dün",
    "dun": "dün",
    "şimdi": "şimdi",
    "simdi": "şimdi",
    "şu an": "şimdi",
    "su an": "şimdi",
    "birazdan": "birazdan",
    "az sonra": "birazdan",
    "bu akşam": "bu akşam",
    "bu aksam": "bu akşam",
    "bu sabah": "bu sabah",
    "bu gece": "bu gece",
    "hafta sonu": "hafta sonu",
    "haftasonu": "hafta sonu",
}

DEVICES = {
    "fener": "fener",
    "flaş": "fener",
    "flas": "fener",
    "ışık": "fener",
    "isik": "fener",
    "lamba": "fener",
    "ses": "ses",
    "hoparlör": "ses",
    "hoparlor": "ses",
    "titreşim": "titresim",
    "titresim": "titresim",
    "bildirim": "bildirim",
    "notifikasyon": "bildirim",
    "pil": "pil",
    "batarya": "pil",
    "şarj": "pil",
    "sarj": "pil",
    "wifi": "wifi",
    "internet": "wifi",
    "konum": "konum",
    "gps": "konum",
    "araba": "araba",
    "araç": "araba",
    "arac": "araba",
    "motor": "araba",
}

NUMBER_PATTERN = re.compile(r"\b(\d+)\b")


_CITY_SUFFIXES = ("", "da", "de", "ta", "te", "dan", "den", "tan", "ten", "nin", "nun", "in", "un")
_CITY_FORMS = {normalize(city) + suf: city for city in CITIES for suf in _CITY_SUFFIXES}


def extract_city(text: str, default: str | None = None) -> str | None:
    """Metindeki şehri bulur (tam kelime; 'devam' içindeki 'van' sayılmaz)."""
    for word in normalize(text).split():
        if word in _CITY_FORMS:
            return _CITY_FORMS[word]
    return default


def extract_number(text: str, default: int | None = None) -> int | None:
    m = NUMBER_PATTERN.search(text)
    if m:
        return int(m.group(1))
    return default


def extract_direction(text: str, default: str | None = None) -> str | None:
    norm = normalize(text)
    for key, val in DIRECTIONS.items():
        if key in norm:
            return val
    return default


def extract_time(text: str, default: str | None = None) -> str | None:
    norm = normalize(text)
    for key, val in TIMES.items():
        if key in norm:
            return val
    return default


def extract_device(text: str, default: str | None = None) -> str | None:
    norm = normalize(text)
    for key, val in DEVICES.items():
        if key in norm:
            return val
    return default


def extract_all(text: str) -> dict:
    return {
        "city": extract_city(text),
        "number": extract_number(text),
        "direction": extract_direction(text),
        "time": extract_time(text),
        "device": extract_device(text),
    }
