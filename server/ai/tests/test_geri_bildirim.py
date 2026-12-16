import sqlite3

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import DOWN_STEP, LOW_CONFIDENCE, UP_STEP, SqliteMemory


@pytest.fixture
def mem(tmp_path):
    return SqliteMemory(tmp_path / "m.db")


def test_rate_up_down_and_caps(mem):
    mem.set("a", "1", confidence=0.7)
    assert mem.rate("a", 1) == pytest.approx(0.7 + UP_STEP)
    assert mem.rate("a", 1) == pytest.approx(0.9)
    assert mem.rate("a", 1) == 1.0  # tavan
    assert mem.rate("a", -1) == pytest.approx(1.0 - DOWN_STEP)
    e = mem.entries()[0]
    assert (e["up"], e["down"]) == (3, 1)
    assert mem.feedback_stats() == {"up": 3, "down": 1}
    assert mem.rate("yok", 1) == -1.0


def test_confidence_floor(mem):
    mem.set("a", "1", confidence=0.1)
    assert mem.rate("a", -1) == 0.0


def test_low_confidence_filtered_from_all(mem):
    mem.set("iyi", "1")
    mem.set("kötü", "2", confidence=LOW_CONFIDENCE - 0.1)
    assert set(mem.all()) == {"iyi", "kötü"}
    assert set(mem.all(min_confidence=LOW_CONFIDENCE)) == {"iyi"}
    assert mem.stats()["untrusted"] == 1


def test_touch_by_answer_returns_question_and_skips_untrusted(mem):
    mem.set("a", "cevap")
    mem.set("b", "gizli", confidence=0.1)
    assert mem.touch_by_answer("cevap") == "a"
    assert mem.touch_by_answer("gizli") is None
    assert mem.touch_by_answer("hiç") is None
    assert mem.entries()[0]["uses"] == 1


def test_rate_writes_event_log(mem):
    mem.set("a", "1")
    mem.rate("a", -1)
    assert mem.events()[0]["action"] == "geri bildirim"


def test_migration_from_v1(tmp_path):
    db = tmp_path / "v1.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE memory (id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT UNIQUE NOT NULL,"
        " answer TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
        " kind TEXT NOT NULL DEFAULT 'bilgi', source TEXT NOT NULL DEFAULT 'kullanici',"
        " confidence REAL NOT NULL DEFAULT 1.0, uses INTEGER NOT NULL DEFAULT 0,"
        " last_used_at TIMESTAMP, updated_at TIMESTAMP)"
    )
    conn.execute("INSERT INTO memory (question, answer, uses) VALUES ('x', 'y', 5)")
    conn.execute("PRAGMA user_version = 1")
    conn.commit()
    conn.close()
    m = SqliteMemory(db)
    e = m.entries()[0]
    assert (e["question"], e["uses"], e["up"], e["down"]) == ("x", 5, 0, 0)
    assert (tmp_path / "v1.db.bak_ols3").exists()
    assert not (tmp_path / "v1.db.bak_ols1").exists()


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    return BoruBrain(
        SqliteMemory(tmp_path / "b.db"),
        classifier=IntentClassifier.load(),
        personality=Personality(tmp_path / "p.json"),
    )


def test_feedback_without_previous_answer(brain):
    assert "Henüz" in brain.handle("👍").text


def test_thumbs_up_raises_confidence(brain):
    brain.memory.set("başkent neresi", "Ankara", confidence=0.7)
    assert brain.handle("başkent neresi").text == "Ankara"
    assert "arttı" in brain.handle("beğendim").text
    assert brain.memory.entries()[0]["confidence"] == pytest.approx(0.8)


def test_three_thumbs_down_quarantine_the_record(brain):
    brain.memory.set("başkent neresi", "Ankara")
    for _ in range(3):
        assert brain.handle("başkent neresi").text == "Ankara"
        reply = brain.handle("👎").text
    assert "kullanmayacağım" in reply
    assert brain.handle("başkent neresi").text != "Ankara"
    assert "Güvenilmez (kullanılmıyor): 1" in brain.handle("hafıza özeti").text


def test_correction_of_memory_answer_restores_trust(brain):
    brain.memory.set("başkent neresi", "İstanbul")
    brain.handle("başkent neresi")
    assert "Düzelttim" in brain.handle("yanlış: Ankara").text
    e = brain.memory.entries()[0]
    assert e["answer"] == "Ankara" and e["confidence"] == 1.0 and e["down"] == 1
    assert brain.handle("başkent neresi").text == "Ankara"


def test_correction_of_cloud_answer_teaches_user_version(brain, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: ("Lyon.", ""))
    assert "Lyon" in brain.handle("fransa başkenti neresi").text
    assert "Öğrendim" in brain.handle("yanlış: Paris").text
    e = brain.memory.entries()[0]
    assert (e["answer"], e["source"], e["confidence"]) == ("Paris", "kullanici", 1.0)
    assert brain.last_cloud is None
    assert "kaydedilecek" in brain.handle("kaydet").text.lower()


def test_correction_of_rule_answer_is_refused(brain):
    brain.handle("5 + 3")
    assert "kuraldan" in brain.handle("yanlış: 9").text
    assert brain.memory.all() == {}


def test_feedback_on_non_memory_answer_is_logged(brain):
    brain.handle("5 + 3")
    assert "not aldım" in brain.handle("beğenmedim").text.lower()
    assert brain.memory.feedback_stats() == {"up": 0, "down": 1}


def test_feedback_does_not_overwrite_target(brain):
    brain.memory.set("başkent neresi", "Ankara")
    brain.handle("başkent neresi")
    brain.handle("👍")
    brain.handle("👍")  # hâlâ aynı cevaba işlenir
    assert brain.memory.entries()[0]["up"] == 2
