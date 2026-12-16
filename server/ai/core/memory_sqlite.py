"""Kalıcı hafıza (SQLite) - OLS V1.

Geriye uyumlu: eski `set/get/all/delete` API'si aynen çalışır. Eski veritabanları
ilk açılışta yedeklenir ve bozulmadan yeni sütunlara taşınır.
"""

import json
import shutil
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from server.ai.core.matcher import normalize

BASE_DIR = Path(__file__).resolve().parents[3]
DB_PATH = BASE_DIR / "database" / "memory" / "memory.db"

KINDS = ("bilgi", "tercih", "deneyim")
SOURCES = ("kullanici", "bulut", "arastirma", "sistem")

# Eski tabloya eklenen sütunlar (sürüm 1)
_NEW_COLUMNS = {
    "kind": "TEXT NOT NULL DEFAULT 'bilgi'",
    "source": "TEXT NOT NULL DEFAULT 'kullanici'",
    "confidence": "REAL NOT NULL DEFAULT 1.0",
    "uses": "INTEGER NOT NULL DEFAULT 0",
    "last_used_at": "TIMESTAMP",
    "updated_at": "TIMESTAMP",
}
SCHEMA_VERSION = 1


class SqliteMemory:
    def __init__(self, path: Path = DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        """Her işlemde bağlantıyı açar, işlemi onaylar ve bağlantıyı KAPATIR."""
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.row_factory = sqlite3.Row
            yield conn

    # --- şema ve geçiş ---
    def _init_db(self) -> None:
        existed = self.path.exists() and self.path.stat().st_size > 0
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT UNIQUE NOT NULL,
                    answer TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """)
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if existed and version < SCHEMA_VERSION:
                self._backup_before_migration()
            have = {r["name"] for r in conn.execute("PRAGMA table_info(memory)")}
            for col, ddl in _NEW_COLUMNS.items():
                if col not in have:
                    conn.execute(f"ALTER TABLE memory ADD COLUMN {col} {ddl}")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    action TEXT NOT NULL,
                    question TEXT NOT NULL,
                    detail TEXT
                )
                """)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def _backup_before_migration(self) -> None:
        backup = self.path.with_suffix(".db.bak_ols1")
        if not backup.exists():
            shutil.copy2(self.path, backup)

    @staticmethod
    def _log(conn, action: str, question: str, detail: str = "") -> None:
        conn.execute(
            "INSERT INTO memory_events (action, question, detail) VALUES (?, ?, ?)",
            (action, question, detail),
        )

    # --- eski API (değişmedi) ---
    def set(
        self,
        question: str,
        answer: str,
        *,
        kind: str = "bilgi",
        source: str = "kullanici",
        confidence: float = 1.0,
    ) -> None:
        """Soru-cevap ekle veya güncelle (id, oluşturma tarihi ve kullanım sayısı korunur)."""
        if kind not in KINDS:
            raise ValueError(f"Geçersiz tür: {kind}")
        if source not in SOURCES:
            raise ValueError(f"Geçersiz kaynak: {source}")
        with self._conn() as conn:
            row = conn.execute(
                "SELECT answer FROM memory WHERE question = ?", (question,)
            ).fetchone()
            conn.execute(
                """
                INSERT INTO memory (question, answer, kind, source, confidence, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(question) DO UPDATE SET
                    answer = excluded.answer, kind = excluded.kind, source = excluded.source,
                    confidence = excluded.confidence, updated_at = CURRENT_TIMESTAMP
                """,
                (question, answer, kind, source, confidence),
            )
            if row is None:
                self._log(conn, "ekle", question, f"{source}/{kind}")
            elif row["answer"] != answer:
                self._log(conn, "güncelle", question, f"eski: {row['answer'][:200]}")

    def get(self, question: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT answer FROM memory WHERE question = ?", (question,)
            ).fetchone()
        return row["answer"] if row else None

    def all(self) -> dict[str, str]:
        """Tüm hafızayı sözlük olarak döndür (eşleştirici için)."""
        with self._conn() as conn:
            rows = conn.execute("SELECT question, answer FROM memory").fetchall()
        return {r["question"]: r["answer"] for r in rows}

    def delete(self, question: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM memory WHERE question = ?", (question,))
            if cur.rowcount:
                self._log(conn, "sil", question)
        return cur.rowcount > 0

    # --- OLS V1: kullanım izi, arama, özet, dışa/içe aktarma ---
    def touch(self, question: str) -> None:
        """Kaydın kullanıldığını işle (sayaç + son kullanım)."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE memory SET uses = uses + 1, last_used_at = CURRENT_TIMESTAMP "
                "WHERE question = ?",
                (question,),
            )

    def touch_by_answer(self, answer: str) -> None:
        """Verilen cevabı döndüren kaydı kullanılmış say."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE memory SET uses = uses + 1, last_used_at = CURRENT_TIMESTAMP "
                "WHERE id = (SELECT id FROM memory WHERE answer = ? ORDER BY id LIMIT 1)",
                (answer,),
            )

    def entries(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM memory ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def search(self, text: str, limit: int = 5) -> list[dict]:
        """Soru veya cevabında kelime geçen kayıtlar (Türkçe harf farkı gözetmez)."""
        words = [w for w in normalize(text).split() if w]
        if not words:
            return []
        hits = []
        for e in self.entries():
            hay = normalize(f"{e['question']} {e['answer']}")
            score = sum(w in hay for w in words)
            if score:
                hits.append((score, e))
        hits.sort(key=lambda x: (-x[0], -x[1]["uses"], x[1]["id"]))
        return [e for _, e in hits[:limit]]

    def stats(self) -> dict:
        entries = self.entries()
        by_kind: dict[str, int] = {}
        by_source: dict[str, int] = {}
        for e in entries:
            by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
            by_source[e["source"]] = by_source.get(e["source"], 0) + 1
        top = sorted((e for e in entries if e["uses"]), key=lambda e: -e["uses"])[:3]
        return {
            "total": len(entries),
            "by_kind": by_kind,
            "by_source": by_source,
            "never_used": sum(1 for e in entries if not e["uses"]),
            "top": [(e["question"], e["uses"]) for e in top],
        }

    def events(self, limit: int = 20) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT ts, action, question, detail FROM memory_events "
                "ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def export_json(self, path: Path | None = None) -> Path:
        """Tüm hafızayı JSON dosyasına yazar; dosya yolunu döndürür."""
        path = Path(path) if path else self.path.parent / (
            f"export_{datetime.now():%Y%m%d_%H%M%S}.json"
        )
        path.write_text(json.dumps(self.entries(), ensure_ascii=False, indent=2), "utf-8")
        return path

    def import_json(self, path: Path) -> int:
        """Dışa aktarılmış JSON'u içe alır; mevcut soruların üzerine YAZMAZ. Eklenen sayıyı döndürür."""
        data = json.loads(Path(path).read_text("utf-8"))
        added = 0
        for e in data:
            if self.get(e["question"]) is None:
                self.set(
                    e["question"],
                    e["answer"],
                    kind=e.get("kind", "bilgi") if e.get("kind") in KINDS else "bilgi",
                    source=e.get("source", "kullanici")
                    if e.get("source") in SOURCES
                    else "kullanici",
                    confidence=float(e.get("confidence", 1.0)),
                )
                added += 1
        return added
