"""Sohbet geçmişi: "Yeni sohbet" ve eski sohbetler listesi (ChatGPT benzeri).

Sohbetler telefonda (veri klasöründe) durur. Her cihaz yalnızca kendi sohbetlerini görür:
sahip (parola) cihaz_id = None, eşleştirilmiş cihazlar kendi kimlikleriyle.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

from server.ai.core import config

BASLIK_UZUNLUGU = 48
ROLLER = ("Sen", "BÖRÜ")


def baslik_uret(metin: str) -> str:
    tek = " ".join((metin or "").split())
    if len(tek) <= BASLIK_UZUNLUGU:
        return tek or "Yeni sohbet"
    kes = tek[:BASLIK_UZUNLUGU].rsplit(" ", 1)[0] or tek[:BASLIK_UZUNLUGU]
    return kes + "…"


class SohbetDeposu:
    def __init__(self, yol: Path | None = None):
        self.yol = yol or config.data_path("memory", "sohbetler.db")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._baglan()) as c, c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS sohbet (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cihaz_id INTEGER,
                    baslik TEXT NOT NULL,
                    olusturma TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    guncelleme TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS mesaj (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sohbet_id INTEGER NOT NULL REFERENCES sohbet(id) ON DELETE CASCADE,
                    rol TEXT NOT NULL,
                    metin TEXT NOT NULL,
                    ts TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS mesaj_sohbet ON mesaj(sohbet_id, id);
                CREATE TABLE IF NOT EXISTS belge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sohbet_id INTEGER NOT NULL REFERENCES sohbet(id) ON DELETE CASCADE,
                    ad TEXT NOT NULL,
                    metin TEXT NOT NULL,
                    sayfa INTEGER NOT NULL DEFAULT 0,
                    ts TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS belge_sohbet ON belge(sohbet_id, id);
                """)

    def _baglan(self):
        c = sqlite3.connect(self.yol)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        return c

    def olustur(self, cihaz_id: int | None, ilk_mesaj: str = "") -> int:
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "INSERT INTO sohbet (cihaz_id, baslik) VALUES (?, ?)",
                (cihaz_id, baslik_uret(ilk_mesaj)),
            )
            return int(cur.lastrowid)

    def sahibi_mi(self, sohbet_id: int, cihaz_id: int | None) -> bool:
        with closing(self._baglan()) as c:
            row = c.execute(
                "SELECT 1 FROM sohbet WHERE id = ? AND cihaz_id IS ?", (sohbet_id, cihaz_id)
            ).fetchone()
        return row is not None

    def ekle(self, sohbet_id: int, rol: str, metin: str) -> None:
        if rol not in ROLLER:
            raise ValueError("Geçersiz rol")
        with closing(self._baglan()) as c, c:
            c.execute(
                "INSERT INTO mesaj (sohbet_id, rol, metin) VALUES (?, ?, ?)",
                (sohbet_id, rol, metin),
            )
            c.execute("UPDATE sohbet SET guncelleme = CURRENT_TIMESTAMP WHERE id = ?", (sohbet_id,))

    def gecmis(self, sohbet_id: int, son: int = 24) -> list[tuple[str, str]]:
        """Beyne verilecek son mesajlar (eskiden yeniye)."""
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT rol, metin FROM mesaj WHERE sohbet_id = ? ORDER BY id DESC LIMIT ?",
                (sohbet_id, max(1, son)),
            ).fetchall()
        return [(r["rol"], r["metin"]) for r in reversed(rows)]

    def mesajlar(self, sohbet_id: int) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT rol, metin, ts FROM mesaj WHERE sohbet_id = ? ORDER BY id", (sohbet_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def liste(self, cihaz_id: int | None, son: int = 50) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT s.id, s.baslik, s.guncelleme, COUNT(m.id) AS adet FROM sohbet s "
                "LEFT JOIN mesaj m ON m.sohbet_id = s.id WHERE s.cihaz_id IS ? "
                "GROUP BY s.id ORDER BY s.guncelleme DESC, s.id DESC LIMIT ?",
                (cihaz_id, max(1, son)),
            ).fetchall()
        return [dict(r) for r in rows]

    def sil(self, sohbet_id: int) -> None:
        with closing(self._baglan()) as c, c:
            c.execute("DELETE FROM sohbet WHERE id = ?", (sohbet_id,))

    # --- Sohbete yüklenen belgeler (PDF, Word, metin) ---
    AZAMI_BELGE = 5

    def belge_ekle(self, sohbet_id: int, ad: str, metin: str, sayfa: int = 0) -> None:
        """Belgeyi sohbete bağlar; sohbette en fazla 5 belge tutulur (en eskisi düşer)."""
        with closing(self._baglan()) as c, c:
            c.execute(
                "INSERT INTO belge (sohbet_id, ad, metin, sayfa) VALUES (?, ?, ?, ?)",
                (sohbet_id, ad, metin, sayfa),
            )
            c.execute(
                "DELETE FROM belge WHERE sohbet_id = ? AND id NOT IN "
                "(SELECT id FROM belge WHERE sohbet_id = ? ORDER BY id DESC LIMIT ?)",
                (sohbet_id, sohbet_id, self.AZAMI_BELGE),
            )

    def belgeler(self, sohbet_id: int) -> list[tuple[str, str]]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT ad, metin FROM belge WHERE sohbet_id = ? ORDER BY id", (sohbet_id,)
            ).fetchall()
        return [(r["ad"], r["metin"]) for r in rows]

    def belge_listesi(self, sohbet_id: int) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT ad, sayfa, LENGTH(metin) AS uzunluk FROM belge WHERE sohbet_id = ? "
                "ORDER BY id",
                (sohbet_id,),
            ).fetchall()
        return [dict(r) for r in rows]
