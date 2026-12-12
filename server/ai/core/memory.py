import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
MEMORY_FILE = BASE_DIR / "database" / "memory" / "memory.json"


class Memory:
    def __init__(self, path: Path = MEMORY_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load()

    def _load(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}

    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def set(self, question: str, answer: str) -> None:
        self.data[question] = answer
        self.save()

    def get(self, question: str):
        return self.data.get(question)

    def all(self) -> dict:
        return dict(self.data)
