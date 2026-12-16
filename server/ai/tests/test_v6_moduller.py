"""V6 modülleri: niyet modeli, varlık çıkarımı, vektör hafıza, sensör günlüğü, alışkanlık.

Kökteki elle çalıştırılan betiklerden (test_v4.py, test_entities.py, test_vector.py,
test_sensor.py, test_habit.py) gerçek teste çevrildi.
"""

from datetime import datetime

import pytest

from server.ai.core import cihaz, habit, intent, sensor_log
from server.ai.core.entities import extract_all
from server.ai.core.vector_memory import search


# --- niyet modeli (eski test_v4.py) ---
@pytest.fixture(scope="module")
def model():
    # Projeyle gelen model: başka testlerin eğittiği bir modelden etkilenmesin
    clf = intent.IntentClassifier.load(intent.MODEL_PATH)
    assert clf is not None
    return clf


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("merhaba", "selam"),
        ("sen kimsin", "kimlik"),
        ("araba çalıştır", "arac_calistir"),
        ("motoru kapat", "arac_durdur"),
        ("ilerle", "arac_hizlan"),
        ("yavaşla", "arac_fren"),
        ("sağa dön", "arac_don"),
        ("hız kaç", "arac_durum"),
        ("pil ne kadar", "cihaz_pil"),
        ("wifi bilgisi", "cihaz_wifi"),
        ("neredeyim", "cihaz_konum"),
        ("sesi aç", "cihaz_ses"),
        ("feneri aç", "cihaz_fener"),
        ("titresim ver", "cihaz_titresim"),
        ("bildirim gönder", "cihaz_bildirim"),
        ("şiir yaz", "diger"),
    ],
)
def test_niyet_modeli_v6_niyetleri(model, text, expected):
    label, conf = model.predict(text)
    assert label == expected
    assert conf >= 0.92


# --- varlık çıkarımı (eski test_entities.py) ---
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ankara hava nasıl", {"city": "ankara"}),
        ("sesi 10 yap", {"number": 10, "device": "ses"}),
        ("sağa dön", {"direction": "sag"}),
        ("yarın hava nasıl", {"time": "yarın"}),
        ("feneri aç", {"device": "fener"}),
        ("5 + 3", {"number": 5}),
        ("istanbul hava durumu", {"city": "istanbul"}),
        ("sesi 8 yap lütfen", {"number": 8, "device": "ses"}),
        ("sola dön", {"direction": "sol"}),
        ("bugün hava nasıl", {"time": "bugün"}),
    ],
)
def test_varlik_cikarimi(text, expected):
    empty = {"city": None, "number": None, "direction": None, "time": None, "device": None}
    assert extract_all(text) == {**empty, **expected}


# --- vektör hafıza (eski test_vector.py) ---
HAFIZA = {
    "ankara hava nasıl": "Ankara'da hava güneşli, 20 derece.",
    "istanbul hava nasıl": "İstanbul'da hava yağmurlu, 15 derece.",
    "izmir hava nasıl": "İzmir'de hava sıcak, 25 derece.",
    "python kodu yaz": "Tabii, hangi kod?",
    "şiir yaz": "Tabii, hangi konuda?",
    "saat kaç": "Şu an saat 14:30.",
}


@pytest.mark.parametrize(
    ("query", "best"),
    [
        ("ankara hava", "ankara hava nasıl"),
        ("hava nasıl ankara", "ankara hava nasıl"),  # kelime sırası önemsiz
        ("python", "python kodu yaz"),
        ("şiir yaz", "şiir yaz"),
        ("saat", "saat kaç"),
    ],
)
def test_vektor_hafiza_en_yakin_soru(query, best):
    results = search(query, HAFIZA, top_k=3, threshold=0.1)
    assert results[0][1] == best
    scores = [r[0] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_vektor_hafiza_bos_ve_esik():
    assert search("ankara", {}) == []
    assert search("   ", HAFIZA) == []
    assert search("tamamen alakasız kelimeler", HAFIZA, threshold=0.9) == []


# --- sensör günlüğü (eski test_sensor.py) ---
@pytest.fixture
def veri(monkeypatch, tmp_path):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(cihaz, "wifi_bilgisi", lambda: "📶 Wi-Fi: EvAgi")
    monkeypatch.setattr(cihaz, "konum", lambda: "📍 41.0, 29.0")
    return tmp_path


def test_sensor_gunlugu_kaydeder_ve_sayar(veri):
    assert sensor_log.stats() == {"total": 0, "by_type": {}}
    assert sensor_log.get_recent() == []

    assert sensor_log.log_wifi()["data"]["info"] == "📶 Wi-Fi: EvAgi"
    assert sensor_log.log_location()["type"] == "location"
    sensor_log.log_event("message", {"text": "merhaba"})

    assert sensor_log.stats() == {
        "total": 3,
        "by_type": {"wifi": 1, "location": 1, "message": 1},
    }
    assert [r["type"] for r in sensor_log.get_recent()] == ["wifi", "location", "message"]
    assert (veri / "sensors.jsonl").exists()


def test_sensor_gunlugu_bozuk_ve_eski_satirlari_atlar(veri):
    sensor_log.log_event("message", {})
    with open(veri / "sensors.jsonl", "a", encoding="utf-8") as f:
        f.write("bozuk satır\n\n")
        f.write('{"ts": "2000-01-01T00:00:00", "type": "eski", "data": {}}\n')
    assert [r["type"] for r in sensor_log.get_recent(hours=1)] == ["message"]
    assert sensor_log.stats()["total"] == 2  # bozuk satır sayılmaz, eski sayılır


def test_sensor_gunlugu_cihaz_hatasinda_cokmez(veri, monkeypatch):
    def patla():
        raise RuntimeError("termux yok")

    monkeypatch.setattr(cihaz, "wifi_bilgisi", patla)
    assert sensor_log.log_wifi()["data"]["info"] == "Hata: termux yok"


# --- alışkanlık (eski test_habit.py) ---
def test_aliskanlik_veri_yokken(veri):
    assert habit.analyze()["total"] == 0
    assert habit.get_patterns() == []
    assert "yeterli veri yok" in habit.predict()


def test_aliskanlik_analiz_oruntu_ve_tahmin(veri):
    for _ in range(3):
        sensor_log.log_event("message", {"text": "selam"})
    sensor_log.log_wifi()

    a = habit.analyze()
    assert a["total"] == 4
    assert a["by_type"] == {"message": 3, "wifi": 1}
    assert a["by_wifi"] == {"Wi-Fi:": 1}
    assert sum(a["by_hour"].values()) == 4

    kinds = {p["type"] for p in habit.get_patterns()}
    assert kinds == {"hour", "day", "event_type"}

    # Kayıtların saati (test tam saat başında çalışırsa da kararlı kalsın)
    now = datetime.now().replace(hour=next(iter(a["by_hour"])))
    assert "Bu saatte genelde aktifsin." in habit.predict(now)
    other_hour = now.replace(hour=(now.hour + 12) % 24)
    assert "Bu saatte genelde aktif değilsin." in habit.predict(other_hour)
