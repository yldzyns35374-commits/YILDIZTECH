"""Öğrenilen başarı oranları (motor × niyet) ve karar izi.

Başarı, Beta(2, 1) önseliyle başlar (ortalama 2/3): 👍 başarı, 👎 / `yanlış:` / `düzelt:`
başarısızlık. Bu hafif bir bağlamsal bandittir: aynı niyette sık hata yapan motorun puanı
düşer, iyi gideninki artar. Veri, hafıza veritabanında ayrı tablolarda durur.
"""

import json
import sqlite3
import threading
from contextlib import closing
from datetime import datetime
from pathlib import Path

ONSEL_BASARI = 2.0
ONSEL_BASARISIZ = 1.0
IZ_SAKLAMA = 500  # en fazla bu kadar karar izi tutulur


class KararDeposu:
    def __init__(self, path: Path | str | None = None):
        """path None ise bellekte çalışır (kalıcı değil)."""
        self.path = Path(path) if path is not None else None
        self._kilit = threading.Lock()
        self._bellek = (
            sqlite3.connect(":memory:", check_same_thread=False) if self.path is None else None
        )
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS karar_basari (
                    motor TEXT NOT NULL,
                    niyet TEXT NOT NULL,
                    basari REAL NOT NULL DEFAULT 0,
                    basarisiz REAL NOT NULL DEFAULT 0,
                    PRIMARY KEY (motor, niyet)
                );
                CREATE TABLE IF NOT EXISTS karar_izi (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    metin TEXT NOT NULL,
                    niyet TEXT NOT NULL,
                    secilen TEXT,
                    adaylar TEXT NOT NULL
                );
                """)

    def kapat(self) -> None:
        """Bellek deposunun bağlantısını kapatır (dosya deposunda bağlantı zaten kısa ömürlü)."""
        if self._bellek is not None:
            self._bellek.close()
            self._bellek = None

    def __del__(self):
        bellek = getattr(self, "_bellek", None)
        if bellek is not None:
            bellek.close()

    def _conn(self):
        if self._bellek is not None:
            return _Bellek(self._bellek)
        return _Dosya(self.path)

    # ------------------------------------------------------------ başarı
    def basari(self, motor: str, niyet: str) -> float:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT basari, basarisiz FROM karar_basari WHERE motor = ? AND niyet = ?",
                (motor, niyet),
            ).fetchone()
        b, f = row if row else (0.0, 0.0)
        return (b + ONSEL_BASARI) / (b + f + ONSEL_BASARI + ONSEL_BASARISIZ)

    def guncelle(self, motor: str, niyet: str, basarili: bool) -> float:
        sutun = "basari" if basarili else "basarisiz"
        with self._kilit, self._conn() as conn:
            conn.execute(
                "INSERT INTO karar_basari (motor, niyet) VALUES (?, ?) "
                "ON CONFLICT(motor, niyet) DO NOTHING",
                (motor, niyet),
            )
            conn.execute(
                f"UPDATE karar_basari SET {sutun} = {sutun} + 1 WHERE motor = ? AND niyet = ?",
                (motor, niyet),
            )
        return self.basari(motor, niyet)

    def ozet(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT motor, niyet, basari, basarisiz FROM karar_basari "
                "ORDER BY basari + basarisiz DESC, motor, niyet"
            ).fetchall()
        return [
            {
                "motor": m,
                "niyet": n,
                "basari": b,
                "basarisiz": f,
                "oran": (b + ONSEL_BASARI) / (b + f + ONSEL_BASARI + ONSEL_BASARISIZ),
            }
            for m, n, b, f in rows
        ]

    # ------------------------------------------------------------ iz
    def iz_kaydet(self, karar) -> None:
        adaylar = [
            {
                "motor": p.aday.motor,
                "guven": round(p.aday.guven, 3),
                "basari": round(p.basari, 3),
                "puan": round(p.puan, 3),
                "gerekce": p.aday.gerekce,
                "kayit": p.aday.kayit,
                "calisti": p.aday is karar.secilen or p.aday.motor in karar.basarisiz,
            }
            for p in karar.siralama
        ]
        secilen = karar.secilen.motor if karar.secilen else None
        with self._kilit, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO karar_izi (ts, metin, niyet, secilen, adaylar) VALUES (?, ?, ?, ?, ?)",
                (
                    datetime.now().isoformat(timespec="seconds"),
                    karar.algi.metin[:500],
                    karar.algi.niyet,
                    secilen,
                    json.dumps(adaylar, ensure_ascii=False),
                ),
            )
            conn.execute("DELETE FROM karar_izi WHERE id <= ?", (cur.lastrowid - IZ_SAKLAMA,))

    def izler(self, son: int = 20) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT ts, metin, niyet, secilen, adaylar FROM karar_izi ORDER BY id DESC LIMIT ?",
                (son,),
            ).fetchall()
        return [
            {"ts": t, "metin": m, "niyet": n, "secilen": s, "adaylar": json.loads(a)}
            for t, m, n, s, a in rows
        ]


class _Dosya:
    """Her işlemde kısa ömürlü bağlantı (diğer modüllerle aynı desen)."""

    def __init__(self, path: Path):
        self._c = closing(sqlite3.connect(path))

    def __enter__(self):
        self.conn = self._c.__enter__()
        return self.conn.__enter__()

    def __exit__(self, *exc):
        self.conn.__exit__(*exc)
        return self._c.__exit__(*exc)


class _Bellek:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def __enter__(self):
        return self.conn.__enter__()

    def __exit__(self, *exc):
        return self.conn.__exit__(*exc)
