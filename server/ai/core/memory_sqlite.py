import sqlite3
from pathlib import Path

# Proje kök dizinini bul
BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "database" / "memory" / "memory.db"


class SqliteMemory:
    def __init__(self, path: Path = DB_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Veritabanı ve tablo yoksa oluştur."""
        with sqlite3.connect(self.path) as conn:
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
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO memory (question, answer) VALUES (?, ?)",
                (question, answer)
            )

    def get(self, question: str):
        """Belirli bir sorunun cevabını al."""
        with sqlite3.connect(self.path) as conn:
            row = conn.execute(
                "SELECT answer FROM memory WHERE question = ?", (question,)
            ).fetchone()
            return row[0] if row else None

    def all(self) -> dict:
        """Tüm hafızayı sözlük olarak döndür (matcher için)."""
        with sqlite3.connect(self.path) as conn:
            rows = conn.execute("SELECT question, answer FROM memory").fetchall()
            return dict(rows)
