"""Öneriler, çalışma zamanı hataları ve test tabanı (database/ols/gelisim.db)."""

import hashlib
import json
import re
import sqlite3
import threading
import traceback
from datetime import datetime
from pathlib import Path

from server.ai.core import config
from server.ai.karar.depo import _Bellek, _Dosya
from server.ai.vision.metin import maskele

# Öneri durumları
ONAY_BEKLIYOR = "onay_bekliyor"
UYGULANDI = "uygulandi"
REDDEDILDI = "reddedildi"
BASARISIZ = "basarisiz"  # deneme kırıldı veya uygulanamadı
YASAKLANDI = "yasaklandi"
GERI_ALINDI = "geri_alindi"
KAPANMIS = {REDDEDILDI, BASARISIZ, YASAKLANDI, GERI_ALINDI}

HATA_SAKLAMA = 200
_GIZLI = re.compile(r"(gsk_|sk-|ghp_|boru_)[A-Za-z0-9_-]{8,}")


def _simdi() -> str:
    return datetime.now().isoformat(timespec="seconds")


def varsayilan_yol() -> Path:
    return config.data_path("ols", "gelisim.db")


def temiz_mesaj(mesaj: str) -> str:
    """Hata mesajındaki gizli bilgileri maskeler (anayasa 4)."""
    return _GIZLI.sub(r"\1•••", maskele(str(mesaj))[0])[:500]


class GelisimDeposu:
    def __init__(self, path: Path | str | None = "varsayilan"):
        """path None ise bellekte; verilmezse database/ols/gelisim.db."""
        if path == "varsayilan":
            path = varsayilan_yol()
        self.path = Path(path) if path is not None else None
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._kilit = threading.Lock()
        self._bellek = (
            sqlite3.connect(":memory:", check_same_thread=False) if self.path is None else None
        )
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS oneriler (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    guncellendi TEXT NOT NULL,
                    durum TEXT NOT NULL,
                    sinif TEXT NOT NULL,
                    tur TEXT NOT NULL,
                    dosya TEXT NOT NULL,
                    bulgu TEXT NOT NULL,
                    aciklama TEXT NOT NULL,
                    nedenler TEXT NOT NULL,
                    fark TEXT NOT NULL,
                    eski_ozet TEXT NOT NULL,
                    yeni_ozet TEXT NOT NULL,
                    yeni_icerik TEXT NOT NULL,
                    deneme TEXT NOT NULL DEFAULT '{}',
                    agac_ozet TEXT NOT NULL DEFAULT '',
                    yedek TEXT,
                    not_ TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS hatalar (
                    parmak_izi TEXT PRIMARY KEY,
                    tur TEXT NOT NULL,
                    mesaj TEXT NOT NULL,
                    iz TEXT NOT NULL,
                    sayi INTEGER NOT NULL DEFAULT 1,
                    ilk TEXT NOT NULL,
                    son TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS test_tabani (
                    agac_ozet TEXT PRIMARY KEY,
                    ts TEXT NOT NULL,
                    sonuc TEXT NOT NULL
                );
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

    # ------------------------------------------------------------ öneriler
    def oneri_ekle(self, **alanlar) -> int:
        alanlar = {
            **alanlar,
            "nedenler": json.dumps(alanlar.get("nedenler", []), ensure_ascii=False),
            "deneme": json.dumps(alanlar.get("deneme", {}), ensure_ascii=False),
            "ts": _simdi(),
            "guncellendi": _simdi(),
        }
        sutunlar = ", ".join(alanlar)
        with self._kilit, self._conn() as conn:
            cur = conn.execute(
                f"INSERT INTO oneriler ({sutunlar}) VALUES ({', '.join('?' * len(alanlar))})",
                tuple(alanlar.values()),
            )
            return cur.lastrowid

    _GUNCELLENIR = frozenset({"durum", "deneme", "agac_ozet", "yedek", "not_"})

    def oneri_guncelle(self, oneri_id: int, **alanlar) -> None:
        if bilinmeyen := set(alanlar) - self._GUNCELLENIR:
            raise ValueError(f"Güncellenemez alan: {bilinmeyen}")
        if "deneme" in alanlar:
            alanlar["deneme"] = json.dumps(alanlar["deneme"], ensure_ascii=False)
        alanlar["guncellendi"] = _simdi()
        atama = ", ".join(f"{k} = ?" for k in alanlar)
        with self._kilit, self._conn() as conn:
            conn.execute(f"UPDATE oneriler SET {atama} WHERE id = ?", (*alanlar.values(), oneri_id))

    @staticmethod
    def _satir(row, sutunlar) -> dict:
        kayit = dict(zip(sutunlar, row, strict=True))
        kayit["nedenler"] = json.loads(kayit["nedenler"])
        kayit["deneme"] = json.loads(kayit["deneme"])
        return kayit

    def oneri(self, oneri_id: int) -> dict | None:
        with self._conn() as conn:
            cur = conn.execute("SELECT * FROM oneriler WHERE id = ?", (oneri_id,))
            row = cur.fetchone()
            sutunlar = [c[0] for c in cur.description]
        return self._satir(row, sutunlar) if row else None

    def oneriler(self, son: int = 20, durum: str | None = None) -> list[dict]:
        sorgu, parametre = "SELECT * FROM oneriler", ()
        if durum:
            sorgu, parametre = sorgu + " WHERE durum = ?", (durum,)
        with self._conn() as conn:
            cur = conn.execute(sorgu + " ORDER BY id DESC LIMIT ?", (*parametre, max(1, son)))
            rows = cur.fetchall()
            sutunlar = [c[0] for c in cur.description]
        return [self._satir(r, sutunlar) for r in rows]

    def daha_once_denendi(self, dosya: str, eski_ozet: str, yeni_ozet: str) -> dict | None:
        """Aynı yama zaten bekliyor, reddedildi veya başarısız olduysa o öneri."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id, durum FROM oneriler WHERE dosya = ? AND eski_ozet = ? "
                "AND yeni_ozet = ? AND durum != ? ORDER BY id DESC LIMIT 1",
                (dosya, eski_ozet, yeni_ozet, GERI_ALINDI),
            ).fetchone()
        return {"id": row[0], "durum": row[1]} if row else None

    def bekleyen_var(self, dosya: str) -> bool:
        with self._conn() as conn:
            return (
                conn.execute(
                    "SELECT 1 FROM oneriler WHERE dosya = ? AND durum = ? LIMIT 1",
                    (dosya, ONAY_BEKLIYOR),
                ).fetchone()
                is not None
            )

    # ------------------------------------------------------------ çalışma zamanı hataları
    def hata_kaydet(self, hata: BaseException) -> str:
        """İstisnayı parmak iziyle kaydeder (aynı hata tekrarlanırsa sayaç artar)."""
        iz = "".join(traceback.format_exception(type(hata), hata, hata.__traceback__))
        cerceveler = traceback.extract_tb(hata.__traceback__)
        proje = [c for c in cerceveler if "server/ai/" in c.filename.replace("\\", "/")]
        yer = proje[-1] if proje else (cerceveler[-1] if cerceveler else None)
        konum = "?"
        if yer:
            konum = f"{yer.filename.replace(chr(92), '/').split('server/ai/')[-1]}:{yer.lineno}"
        mesaj = temiz_mesaj(str(hata))
        normal = re.sub(r"\d+", "#", mesaj)
        parmak = hashlib.sha256(f"{type(hata).__name__}|{konum}|{normal}".encode()).hexdigest()[:16]
        iz = _GIZLI.sub(r"\1•••", maskele(iz)[0])[-6000:]
        with self._kilit, self._conn() as conn:
            conn.execute(
                "INSERT INTO hatalar (parmak_izi, tur, mesaj, iz, ilk, son) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(parmak_izi) DO UPDATE SET sayi = sayi + 1, son = excluded.son, "
                "iz = excluded.iz",
                (parmak, type(hata).__name__, mesaj, iz, _simdi(), _simdi()),
            )
            conn.execute(
                "DELETE FROM hatalar WHERE parmak_izi NOT IN "
                "(SELECT parmak_izi FROM hatalar ORDER BY son DESC LIMIT ?)",
                (HATA_SAKLAMA,),
            )
        return parmak

    def hatalar(self, son: int = 10) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT parmak_izi, tur, mesaj, iz, sayi, ilk, son FROM hatalar "
                "ORDER BY son DESC LIMIT ?",
                (max(1, son),),
            ).fetchall()
        anahtarlar = ("parmak_izi", "tur", "mesaj", "iz", "sayi", "ilk", "son")
        return [dict(zip(anahtarlar, r, strict=True)) for r in rows]

    # ------------------------------------------------------------ test tabanı
    def taban(self, agac_ozet: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT sonuc FROM test_tabani WHERE agac_ozet = ?", (agac_ozet,)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def taban_kaydet(self, agac_ozet: str, sonuc: dict) -> None:
        with self._kilit, self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO test_tabani (agac_ozet, ts, sonuc) VALUES (?, ?, ?)",
                (agac_ozet, _simdi(), json.dumps(sonuc, ensure_ascii=False)),
            )
            conn.execute(
                "DELETE FROM test_tabani WHERE agac_ozet NOT IN "
                "(SELECT agac_ozet FROM test_tabani ORDER BY ts DESC LIMIT 5)"
            )
