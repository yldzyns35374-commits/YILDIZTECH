"""Görev geçmişi: ajan görevleri ve adımları hafıza veritabanında saklanır.

Onay bekleyen bir görev uygulama yeniden başlasa da kaybolmaz; `onayla <no>` kaldığı adımdan
devam eder. Denetim kaydı (değiştirilemez) ayrıca güvenlik veritabanında tutulur.
"""

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from server.ai.karar.depo import _Bellek, _Dosya

GOREV_SAKLAMA = 500

# Görev durumları
PLANLANDI = "planlandi"
CALISIYOR = "calisiyor"
ONAY_BEKLIYOR = "onay_bekliyor"
TAMAMLANDI = "tamamlandi"
HATA = "hata"
REDDEDILDI = "reddedildi"
DURDURULDU = "durduruldu"
BUTCE_ASILDI = "butce_asildi"
ANLASILMADI = "anlasilmadi"
BITMIS = {TAMAMLANDI, HATA, REDDEDILDI, DURDURULDU, BUTCE_ASILDI, ANLASILMADI}

# Adım durumları
BEKLIYOR = "bekliyor"
TAMAM = "tamam"
ATLANDI = "atlandi"


def _simdi() -> str:
    return datetime.now().isoformat(timespec="seconds")


class AjanDeposu:
    def __init__(self, path: Path | str | None = None):
        """path None ise bellekte çalışır (kalıcı değil)."""
        self.path = Path(path) if path is not None else None
        self._kilit = threading.Lock()
        self._bellek = (
            sqlite3.connect(":memory:", check_same_thread=False) if self.path is None else None
        )
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS ajan_gorev (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    hedef TEXT NOT NULL,
                    durum TEXT NOT NULL,
                    sonuc TEXT NOT NULL DEFAULT '',
                    guncellendi TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ajan_adim (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gorev_id INTEGER NOT NULL REFERENCES ajan_gorev(id) ON DELETE CASCADE,
                    sira INTEGER NOT NULL,
                    arac TEXT NOT NULL,
                    parametreler TEXT NOT NULL,
                    metin TEXT NOT NULL,
                    risk INTEGER NOT NULL,
                    durum TEXT NOT NULL,
                    cikti TEXT NOT NULL DEFAULT '',
                    sure_ms INTEGER,
                    onaylayan TEXT
                );
                CREATE INDEX IF NOT EXISTS ajan_adim_gorev ON ajan_adim(gorev_id, sira);
                """)

    def kapat(self) -> None:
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

    # ------------------------------------------------------------ yazma
    def gorev_olustur(self, hedef: str, adimlar: list[tuple[str, dict, str, int]]) -> int:
        """adimlar: (araç, parametreler, metin, risk). Yeni görevin numarasını döndürür."""
        with self._kilit, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO ajan_gorev (ts, hedef, durum, guncellendi) VALUES (?, ?, ?, ?)",
                (_simdi(), hedef, PLANLANDI, _simdi()),
            )
            gorev_id = cur.lastrowid
            conn.executemany(
                "INSERT INTO ajan_adim (gorev_id, sira, arac, parametreler, metin, risk, durum) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (gorev_id, i, a, json.dumps(p, ensure_ascii=False), m, r, BEKLIYOR)
                    for i, (a, p, m, r) in enumerate(adimlar)
                ],
            )
            eski = gorev_id - GOREV_SAKLAMA
            if eski > 0:
                conn.execute("DELETE FROM ajan_adim WHERE gorev_id <= ?", (eski,))
                conn.execute("DELETE FROM ajan_gorev WHERE id <= ?", (eski,))
        return gorev_id

    def gorev_guncelle(self, gorev_id: int, durum: str, sonuc: str | None = None) -> None:
        with self._kilit, self._conn() as conn:
            if sonuc is None:
                conn.execute(
                    "UPDATE ajan_gorev SET durum = ?, guncellendi = ? WHERE id = ?",
                    (durum, _simdi(), gorev_id),
                )
            else:
                conn.execute(
                    "UPDATE ajan_gorev SET durum = ?, sonuc = ?, guncellendi = ? WHERE id = ?",
                    (durum, sonuc, _simdi(), gorev_id),
                )

    def adim_guncelle(
        self,
        adim_id: int,
        durum: str,
        cikti: str = "",
        sure_ms: int | None = None,
        onaylayan: str | None = None,
        parametreler: dict | None = None,
    ) -> None:
        with self._kilit, self._conn() as conn:
            conn.execute(
                "UPDATE ajan_adim SET durum = ?, cikti = ?, sure_ms = ?, "
                "onaylayan = COALESCE(?, onaylayan), "
                "parametreler = COALESCE(?, parametreler) WHERE id = ?",
                (
                    durum,
                    cikti,
                    sure_ms,
                    onaylayan,
                    None if parametreler is None else json.dumps(parametreler, ensure_ascii=False),
                    adim_id,
                ),
            )

    # ------------------------------------------------------------ okuma
    def gorev(self, gorev_id: int) -> dict | None:
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            try:
                row = conn.execute("SELECT * FROM ajan_gorev WHERE id = ?", (gorev_id,)).fetchone()
                if row is None:
                    return None
                adimlar = conn.execute(
                    "SELECT * FROM ajan_adim WHERE gorev_id = ? ORDER BY sira", (gorev_id,)
                ).fetchall()
            finally:
                conn.row_factory = None
        return {
            **dict(row),
            "adimlar": [
                {**dict(a), "parametreler": json.loads(a["parametreler"])} for a in adimlar
            ],
        }

    def gorevler(self, son: int = 10, durum: str | None = None) -> list[dict]:
        sorgu = "SELECT id, ts, hedef, durum, sonuc FROM ajan_gorev"
        parametre: tuple = ()
        if durum:
            sorgu += " WHERE durum = ?"
            parametre = (durum,)
        with self._conn() as conn:
            rows = conn.execute(
                sorgu + " ORDER BY id DESC LIMIT ?", (*parametre, max(1, son))
            ).fetchall()
        return [{"id": i, "ts": t, "hedef": h, "durum": d, "sonuc": s} for i, t, h, d, s in rows]
