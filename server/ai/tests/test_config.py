"""Veri klasörü (BORU_DATA_DIR) ve varsayılan yolların çalışma anında çözülmesi."""

import json

from server.ai.boru import learning
from server.ai.boru.personality import Personality
from server.ai.core import config, intent, sensor_log
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.ols.degerlendirme import history


def test_varsayilan_veri_klasoru_projedeki_database(monkeypatch):
    monkeypatch.delenv("BORU_DATA_DIR", raising=False)
    assert config.data_dir() == config.BASE_DIR / "database"


def test_ortam_degiskeni_veri_klasorunu_degistirir(monkeypatch, tmp_path):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    assert config.data_path("memory", "memory.db") == tmp_path / "memory" / "memory.db"


def test_varsayilan_yollar_cagri_aninda_okunur(monkeypatch, tmp_path):
    """İçe aktarmadan SONRA değiştirilen klasör de kullanılır (eski hata: tanımlama anında sabitti)."""
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))

    mem = SqliteMemory()
    mem.set("soru", "cevap")
    assert mem.path == tmp_path / "memory" / "memory.db"
    assert mem.path.exists()

    p = Personality()
    p.set_name("Deneme")
    assert p.path == tmp_path / "profile.json"
    assert p.path.exists()

    sensor_log.log_event("deneme", {"x": 1})
    assert (tmp_path / "sensors.jsonl").exists()

    assert learning.learned_path() == tmp_path / "model" / "learned.json"
    assert history.default_history_path() == tmp_path / "eval" / "history.jsonl"


def test_niyet_modeli_kullanici_modeli_yoksa_projedekini_yukler(monkeypatch, tmp_path):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    clf = intent.IntentClassifier.load()
    assert clf is not None  # projeyle gelen hazır model


def test_yeniden_egitilen_model_veri_klasorune_kaydedilir_ve_once_o_yuklenir(monkeypatch, tmp_path):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    bundled = intent.IntentClassifier.load()
    bundled.save()
    saved = tmp_path / "model" / "intent_model.json"
    assert saved.exists()

    # Kullanıcı modeli projedekinden farklıysa o yüklenmeli
    data = json.loads(saved.read_text("utf-8"))
    data["labels"] = list(data["labels"])
    data["labels"][0] = "kullanici_modeli"
    saved.write_text(json.dumps(data), "utf-8")
    assert "kullanici_modeli" in intent.IntentClassifier.load().labels
