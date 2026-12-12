import tempfile
from pathlib import Path

from server.ai.core.memory import Memory


def test_set_and_get():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.json"
        m = Memory(path)
        m.set("adın ne", "YILDIZTECH")
        assert m.get("adın ne") == "YILDIZTECH"


def test_persist():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "m.json"
        m1 = Memory(path)
        m1.set("a", "b")
        m2 = Memory(path)
        assert m2.get("a") == "b"
