import json
import sqlite3

import pytest

from server.ai.boru.personality import Personality
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory


def make_old_db(path):
    """OLS öncesi şema + veri."""
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE memory (id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT UNIQUE NOT NULL,"
        " answer TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute("INSERT INTO memory (question, answer) VALUES ('adın ne', 'BÖRÜ')")
    conn.execute("INSERT INTO memory (question, answer) VALUES ('kurucu', 'Yunus')")
    conn.commit()
    conn.close()


def test_migration_keeps_data_and_makes_backup(tmp_path):
    db = tmp_path / "m.db"
    make_old_db(db)
    mem = SqliteMemory(db)
    assert mem.all() == {"adın ne": "BÖRÜ", "kurucu": "Yunus"}
    e = mem.entries()[0]
    assert e["kind"] == "bilgi" and e["source"] == "kullanici" and e["uses"] == 0
    assert (tmp_path / "m.db.bak_ols1").exists()
    # ikinci açılış sorunsuz ve yedeğin üzerine yazmaz
    SqliteMemory(db)
    assert SqliteMemory(db).all()["kurucu"] == "Yunus"


def test_new_db_has_no_backup(tmp_path):
    SqliteMemory(tmp_path / "n.db")
    assert not (tmp_path / "n.db.bak_ols1").exists()


def test_update_preserves_id_created_and_uses(tmp_path):
    mem = SqliteMemory(tmp_path / "m.db")
    mem.set("a", "1")
    first = mem.entries()[0]
    mem.touch("a")
    mem.set("a", "2", source="bulut", confidence=0.7)
    e = mem.entries()[0]
    assert (e["id"], e["created_at"]) == (first["id"], first["created_at"])
    assert e["answer"] == "2" and e["uses"] == 1 and e["source"] == "bulut"
    assert e["updated_at"] is not None


def test_invalid_kind_and_source(tmp_path):
    mem = SqliteMemory(tmp_path / "m.db")
    with pytest.raises(ValueError):
        mem.set("a", "b", kind="saçma")
    with pytest.raises(ValueError):
        mem.set("a", "b", source="saçma")


def test_events_log(tmp_path):
    mem = SqliteMemory(tmp_path / "m.db")
    mem.set("a", "1")
    mem.set("a", "2")
    mem.set("a", "2")  # değişmedi, kayıt düşmez
    mem.delete("a")
    actions = [e["action"] for e in mem.events()]
    assert actions == ["sil", "güncelle", "ekle"]


def test_search_and_stats(tmp_path):
    mem = SqliteMemory(tmp_path / "m.db")
    mem.set("Eskişehir nüfusu", "Yaklaşık 900 bin")
    mem.set("kurucu kim", "Yunus", kind="bilgi", source="bulut")
    mem.touch("kurucu kim")
    assert mem.search("eskisehir")[0]["question"] == "Eskişehir nüfusu"
    assert mem.search("") == []
    s = mem.stats()
    assert s["total"] == 2 and s["never_used"] == 1
    assert s["by_source"] == {"kullanici": 1, "bulut": 1}
    assert s["top"] == [("kurucu kim", 1)]


def test_export_import_roundtrip(tmp_path):
    a = SqliteMemory(tmp_path / "a.db")
    a.set("x", "1", source="bulut")
    out = a.export_json(tmp_path / "e.json")
    assert json.loads(out.read_text("utf-8"))[0]["question"] == "x"
    b = SqliteMemory(tmp_path / "b.db")
    b.set("x", "KORUNMALI")
    b.set("y", "2")
    c = SqliteMemory(tmp_path / "c.db")
    c.set("y", "ESKI")
    assert b.import_json(out) == 0 and b.get("x") == "KORUNMALI"
    assert c.import_json(out) == 1 and c.get("x") == "1" and c.get("y") == "ESKI"


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    return BoruBrain(
        SqliteMemory(tmp_path / "b.db"),
        classifier=IntentClassifier.load(),
        personality=Personality(tmp_path / "p.json"),
    )


def test_brain_forget_and_summary(brain):
    brain.handle("öğret: kurucu kim = Yunus")
    assert "1 kayıt" in brain.handle("hafıza özeti").text
    assert "unuttum" in brain.handle("unut: kurucu kim").text
    assert "bulamadım" in brain.handle("unut: kurucu kim").text
    assert "0 kayıt" in brain.handle("hafıza özeti").text


def test_brain_search_and_export(brain):
    brain.handle("öğret: kurucu kim = Yunus")
    assert "kurucu kim" in brain.handle("hafıza ara: kurucu").text
    assert "bulamadım" in brain.handle("hafıza ara: yokböyleşey").text
    out = brain.handle("hafıza dışa aktar").text
    assert "dışa aktardım" in out
    from pathlib import Path

    assert Path(out.split(": ", 1)[1]).exists()


def test_brain_cloud_save_marks_source_and_use_counts(brain):
    brain.last_cloud = ("başkent neresi", "Ankara")
    brain.handle("kaydet")
    e = brain.memory.entries()[0]
    assert e["source"] == "bulut" and e["confidence"] == 0.7
    assert brain.handle("başkent neresi").text == "Ankara"
    assert brain.memory.entries()[0]["uses"] >= 1
