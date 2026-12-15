import tempfile
from pathlib import Path

from server.ai.core.memory_sqlite import SqliteMemory


def test_sqlite_set_and_get():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        m = SqliteMemory(path)
        m.set("adın ne", "YILDIZTECH")
        assert m.get("adın ne") == "YILDIZTECH"


def test_sqlite_persist():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        m1 = SqliteMemory(path)
        m1.set("a", "b")
        m2 = SqliteMemory(path)
        assert m2.get("a") == "b"


def test_sqlite_all():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.db"
        m = SqliteMemory(path)
        m.set("soru1", "cevap1")
        m.set("soru2", "cevap2")
        data = m.all()
        assert data == {"soru1": "cevap1", "soru2": "cevap2"}
