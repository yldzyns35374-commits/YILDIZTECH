"""Güvenlik deposu: eşleştirilmiş cihazlar, eşleştirme kodları, TOTP ve denetim kaydı.

İlkeler (docs/HEDEF_MIMARI.md §10):
- Token'lar ve kodlar asla açık saklanmaz; yalnızca SHA-256 özetleri tutulur.
- Eşleştirme kodu 6 hanelidir, 5 dakika geçerlidir, tek kullanımlıktır ve 5 hatalı
  denemede geçersizleşir. Yeni kod üretmek bekleyen eski kodları iptal eder.
- Denetim kaydı yalnızca eklenir: SQLite tetikleyicileri silmeyi ve değiştirmeyi engeller.
"""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
from contextlib import closing, contextmanager, suppress
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from server.ai.core import config
from server.ai.guvenlik import kapsam as kapsam_mod
from server.ai.guvenlik import totp

TOKEN_ONEKI = "boru_"
KOD_SURESI_SN = 300
AZAMI_HATALI_DENEME = 5
SON_GORULME_ARALIGI_SN = 60
AD_UZUNLUGU = 40


class EslestirmeHatasi(Exception):
    pass


class TotpHatasi(Exception):
    pass


@dataclass(frozen=True)
class Cihaz:
    id: int
    ad: str
    kapsamlar: frozenset[str]
    olusturma: str
    son_gorulme: str | None
    iptal: str | None

    @property
    def aktif(self) -> bool:
        return self.iptal is None


def _ozet(deger: str) -> str:
    return hashlib.sha256(deger.encode("utf-8")).hexdigest()


def _simdi() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _temiz_ad(ad: str | None) -> str:
    ad = " ".join((ad or "").split())[:AD_UZUNLUGU]
    return ad or "isimsiz cihaz"


def varsayilan_yol() -> Path:
    return config.data_path("guvenlik", "guvenlik.db")


class GuvenlikDeposu:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path is not None else varsayilan_yol()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._kilit = threading.Lock()
        self._init_db()

    @contextmanager
    def _conn(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.row_factory = sqlite3.Row
            yield conn

    def _init_db(self) -> None:
        yeni = not self.path.exists()
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS cihazlar (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ad TEXT NOT NULL,
                    token_ozet TEXT UNIQUE NOT NULL,
                    kapsamlar TEXT NOT NULL,
                    olusturma TEXT NOT NULL,
                    son_gorulme TEXT,
                    iptal TEXT
                );
                CREATE TABLE IF NOT EXISTS eslestirme (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kod_ozet TEXT NOT NULL,
                    ad TEXT,
                    kapsamlar TEXT NOT NULL,
                    son_gecerlilik REAL NOT NULL,
                    hatali INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS ayar (
                    anahtar TEXT PRIMARY KEY,
                    deger TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS denetim (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    olay TEXT NOT NULL,
                    cihaz_id INTEGER,
                    ayrinti TEXT
                );
                CREATE TRIGGER IF NOT EXISTS denetim_silinmez BEFORE DELETE ON denetim
                BEGIN SELECT RAISE(ABORT, 'denetim kaydı silinemez'); END;
                CREATE TRIGGER IF NOT EXISTS denetim_degismez BEFORE UPDATE ON denetim
                BEGIN SELECT RAISE(ABORT, 'denetim kaydı değiştirilemez'); END;
            """)
        if yeni:
            with suppress(OSError):  # Windows gibi sistemlerde desteklenmeyebilir
                os.chmod(self.path, 0o600)  # yalnızca sahibi okuyabilir

    # ------------------------------------------------------------ denetim
    def denetle(self, olay: str, cihaz_id: int | None = None, **ayrinti) -> None:
        """Denetim kaydına ekler. Token, kod veya parola buraya ASLA yazılmaz."""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO denetim (ts, olay, cihaz_id, ayrinti) VALUES (?, ?, ?, ?)",
                (_simdi(), olay, cihaz_id, json.dumps(ayrinti, ensure_ascii=False)),
            )

    def denetim(self, son: int = 50) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM denetim ORDER BY id DESC LIMIT ?", (max(1, son),)
            ).fetchall()
        return [{**dict(r), "ayrinti": json.loads(r["ayrinti"] or "{}")} for r in reversed(rows)]

    # ------------------------------------------------------------ eşleştirme
    def eslestirme_kodu_olustur(
        self, ad: str | None = None, kapsamlar=None, sure_sn: int = KOD_SURESI_SN
    ) -> str:
        """6 haneli tek kullanımlık kod üretir. Bekleyen eski kodlar iptal edilir."""
        secilen = kapsam_mod.dogrula(kapsamlar) if kapsamlar else kapsam_mod.VARSAYILAN
        kod = f"{secrets.randbelow(10**6):06d}"
        with self._kilit, self._conn() as conn:
            conn.execute("DELETE FROM eslestirme")
            conn.execute(
                "INSERT INTO eslestirme (kod_ozet, ad, kapsamlar, son_gecerlilik) VALUES (?, ?, ?, ?)",
                (
                    _ozet(kod),
                    _temiz_ad(ad) if ad else None,
                    kapsam_mod.metne(secilen),
                    time.time() + sure_sn,
                ),
            )
        self.denetle("kod_uretildi", kapsamlar=kapsam_mod.metne(secilen), sure_sn=sure_sn)
        return kod

    def eslestir(self, kod: str, ad: str | None = None) -> tuple[Cihaz, str]:
        """Kod doğruysa yeni cihaz oluşturur ve (cihaz, token) döndürür.

        Token yalnızca bu dönüşte görülür; depoda özeti saklanır.
        """
        kod = (kod or "").strip().replace(" ", "")
        with self._kilit, self._conn() as conn:
            conn.execute(
                "DELETE FROM eslestirme WHERE son_gecerlilik < ? OR hatali >= ?",
                (time.time(), AZAMI_HATALI_DENEME),
            )
            bekleyen = conn.execute("SELECT * FROM eslestirme").fetchall()
            eslesen = next(
                (r for r in bekleyen if hmac.compare_digest(r["kod_ozet"], _ozet(kod))), None
            )
            if eslesen is None:
                conn.execute("UPDATE eslestirme SET hatali = hatali + 1")
                hata = "Kod geçersiz veya süresi dolmuş." if bekleyen else "Bekleyen kod yok."
            else:
                conn.execute("DELETE FROM eslestirme WHERE id = ?", (eslesen["id"],))
                token = TOKEN_ONEKI + secrets.token_urlsafe(32)
                cihaz_adi = _temiz_ad(ad or eslesen["ad"])
                cur = conn.execute(
                    "INSERT INTO cihazlar (ad, token_ozet, kapsamlar, olusturma) VALUES (?, ?, ?, ?)",
                    (cihaz_adi, _ozet(token), eslesen["kapsamlar"], _simdi()),
                )
                cihaz_id = cur.lastrowid
        if eslesen is None:
            self.denetle("eslestirme_reddedildi", neden=hata)
            raise EslestirmeHatasi(hata)
        self.denetle("cihaz_eslesti", cihaz_id, ad=cihaz_adi, kapsamlar=eslesen["kapsamlar"])
        return self.cihaz(cihaz_id), token

    # ------------------------------------------------------------ cihazlar
    @staticmethod
    def _cihaz(row) -> Cihaz:
        return Cihaz(
            id=row["id"],
            ad=row["ad"],
            kapsamlar=frozenset(k for k in row["kapsamlar"].split(",") if k),
            olusturma=row["olusturma"],
            son_gorulme=row["son_gorulme"],
            iptal=row["iptal"],
        )

    def cihaz(self, cihaz_id: int) -> Cihaz | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM cihazlar WHERE id = ?", (cihaz_id,)).fetchone()
        return self._cihaz(row) if row else None

    def cihazlar(self, iptal_dahil: bool = False) -> list[Cihaz]:
        sql = "SELECT * FROM cihazlar" + ("" if iptal_dahil else " WHERE iptal IS NULL")
        with self._conn() as conn:
            return [self._cihaz(r) for r in conn.execute(sql + " ORDER BY id").fetchall()]

    def dogrula(self, token: str | None) -> Cihaz | None:
        """Geçerli ve iptal edilmemiş cihazın token'ı ise cihazı döndürür."""
        if not token or not token.startswith(TOKEN_ONEKI):
            return None
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM cihazlar WHERE token_ozet = ? AND iptal IS NULL", (_ozet(token),)
            ).fetchone()
            if row is None:
                return None
            cihaz = self._cihaz(row)
            son = cihaz.son_gorulme
            # Her istekte yazmamak için en fazla dakikada bir güncellenir
            if (
                son is None
                or (datetime.now() - datetime.fromisoformat(son)).total_seconds()
                > SON_GORULME_ARALIGI_SN
            ):
                cihaz = replace(cihaz, son_gorulme=_simdi())
                conn.execute(
                    "UPDATE cihazlar SET son_gorulme = ? WHERE id = ?",
                    (cihaz.son_gorulme, cihaz.id),
                )
        return cihaz

    def iptal(self, cihaz_id: int, neden: str = "") -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE cihazlar SET iptal = ? WHERE id = ? AND iptal IS NULL",
                (_simdi(), cihaz_id),
            )
        if cur.rowcount:
            self.denetle("cihaz_iptal", cihaz_id, neden=neden)
        return bool(cur.rowcount)

    # ------------------------------------------------------------ TOTP
    def _ayar(self, anahtar: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute("SELECT deger FROM ayar WHERE anahtar = ?", (anahtar,)).fetchone()
        return row["deger"] if row else None

    def _ayarla(self, conn, anahtar: str, deger: str) -> None:
        conn.execute(
            "INSERT INTO ayar (anahtar, deger) VALUES (?, ?) "
            "ON CONFLICT(anahtar) DO UPDATE SET deger = excluded.deger",
            (anahtar, deger),
        )

    def totp_var(self) -> bool:
        return self._ayar("totp_gizli") is not None

    def totp_kur(self, mevcut_kod: str | None = None) -> str:
        """Yeni TOTP anahtarı üretir. Zaten kuruluysa geçerli bir kod ister."""
        if self.totp_var() and not self.totp_dogrula(mevcut_kod or ""):
            raise TotpHatasi("TOTP zaten kurulu; yenilemek için geçerli bir kod gerekli.")
        gizli = totp.gizli_anahtar_uret()
        with self._conn() as conn:
            self._ayarla(conn, "totp_gizli", gizli)
            conn.execute("DELETE FROM ayar WHERE anahtar = 'totp_son_sayac'")
        self.denetle("totp_kuruldu")
        return gizli

    def totp_dogrula(self, girilen: str, zaman: float | None = None) -> bool:
        """Kod geçerliyse True. Aynı kod ikinci kez kabul edilmez (tekrar saldırısı)."""
        with self._kilit:
            gizli = self._ayar("totp_gizli")
            if gizli is None:
                return False
            son = self._ayar("totp_son_sayac")
            sayac = totp.dogrula(gizli, girilen, zaman=zaman, son_sayac=int(son) if son else None)
            if sayac is None:
                self.denetle("totp_reddedildi")
                return False
            with self._conn() as conn:
                self._ayarla(conn, "totp_son_sayac", str(sayac))
        return True
