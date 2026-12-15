"""Kalıcı soru-cevap hafızası (SQLite)."""

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "database" / "memory" / "memory.db"


class SqliteMemory:
    def __init__(self, path: Path = DB_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        """Her işlemde bağlantıyı açar, işlemi onaylar ve bağlantıyı KAPATIR."""
        with closing(sqlite3.connect(self.path)) as conn, conn:
            yield conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT UNIQUE NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """)

    def set(self, question: str, answer: str) -> None:
        """Soru-cevap ekle veya güncelle."""
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO memory (question, answer) VALUES (?, ?)",
                (question, answer),
            )

    def get(self, question: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT answer FROM memory WHERE question = ?", (question,)
            ).fetchone()
        return row[0] if row else None

    def all(self) -> dict[str, str]:
        """Tüm hafızayı sözlük olarak döndür (eşleştirici için)."""
        with self._conn() as conn:
            rows = conn.execute("SELECT question, answer FROM memory").fetchall()
        return dict(rows)

    def delete(self, question: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM memory WHERE question = ?", (question,))
        return cur.rowcount > 0
