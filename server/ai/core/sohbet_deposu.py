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
_TR_KUCUK = str.maketrans("Iİ", "ıi")


def _kucuk(metin) -> str:
    return str(metin or "").translate(_TR_KUCUK).lower()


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
            sutunlar = {r["name"] for r in c.execute("PRAGMA table_info(sohbet)")}
            for ad, tanim in (
                ("ozet", "TEXT NOT NULL DEFAULT ''"),
                ("ozet_son", "INTEGER NOT NULL DEFAULT 0"),
                ("baslik_elle", "INTEGER NOT NULL DEFAULT 0"),
                ("sabit", "INTEGER NOT NULL DEFAULT 0"),
            ):
                if ad not in sutunlar:
                    c.execute(f"ALTER TABLE sohbet ADD COLUMN {ad} {tanim}")
            if "yildiz" not in {r["name"] for r in c.execute("PRAGMA table_info(mesaj)")}:
                c.execute("ALTER TABLE mesaj ADD COLUMN yildiz INTEGER NOT NULL DEFAULT 0")

    def _baglan(self):
        c = sqlite3.connect(self.yol)
        c.row_factory = sqlite3.Row
        c.create_function("trkucuk", 1, _kucuk, deterministic=True)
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

    def ekle(self, sohbet_id: int, rol: str, metin: str) -> int:
        if rol not in ROLLER:
            raise ValueError("Geçersiz rol")
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "INSERT INTO mesaj (sohbet_id, rol, metin) VALUES (?, ?, ?)",
                (sohbet_id, rol, metin),
            )
            c.execute("UPDATE sohbet SET guncelleme = CURRENT_TIMESTAMP WHERE id = ?", (sohbet_id,))
            return int(cur.lastrowid)

    def kes(self, sohbet_id: int, mesaj_id: int) -> str | None:
        """Düzenle / yeniden üret: kullanıcının bu mesajını ve sonrasını siler, metnini döndürür.

        Mesaj bu sohbette kullanıcı mesajı değilse hiçbir şey silinmez (None).
        """
        with closing(self._baglan()) as c, c:
            row = c.execute(
                "SELECT metin FROM mesaj WHERE id = ? AND sohbet_id = ? AND rol = 'Sen'",
                (mesaj_id, sohbet_id),
            ).fetchone()
            if row is None:
                return None
            c.execute("DELETE FROM mesaj WHERE sohbet_id = ? AND id >= ?", (sohbet_id, mesaj_id))
            # Özet silinen mesajları kapsıyorsa geçersiz kalır
            c.execute(
                "UPDATE sohbet SET ozet = '', ozet_son = 0 WHERE id = ? AND ozet_son >= ?",
                (sohbet_id, mesaj_id),
            )
            return row["metin"]

    def yeniden_adlandir(self, sohbet_id: int, baslik: str) -> str:
        baslik = baslik_uret(baslik)
        with closing(self._baglan()) as c, c:
            c.execute(
                "UPDATE sohbet SET baslik = ?, baslik_elle = 1 WHERE id = ?", (baslik, sohbet_id)
            )
        return baslik

    def otomatik_baslik(self, sohbet_id: int, baslik: str) -> bool:
        """Kullanıcı adını değiştirmediyse başlığı günceller."""
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "UPDATE sohbet SET baslik = ? WHERE id = ? AND baslik_elle = 0",
                (baslik_uret(baslik), sohbet_id),
            )
            return cur.rowcount > 0

    # --- Uzun sohbet özeti ---
    def ozet(self, sohbet_id: int) -> tuple[str, int]:
        with closing(self._baglan()) as c:
            row = c.execute(
                "SELECT ozet, ozet_son FROM sohbet WHERE id = ?", (sohbet_id,)
            ).fetchone()
        return (row["ozet"], row["ozet_son"]) if row else ("", 0)

    def ozet_yaz(self, sohbet_id: int, ozet: str, son_id: int) -> None:
        with closing(self._baglan()) as c, c:
            c.execute(
                "UPDATE sohbet SET ozet = ?, ozet_son = ? WHERE id = ?", (ozet, son_id, sohbet_id)
            )

    def ozetlenecekler(self, sohbet_id: int, pencere: int = 24) -> list[dict]:
        """Son `pencere` mesajdan önceki ve henüz özete girmemiş mesajlar (eskiden yeniye)."""
        with closing(self._baglan()) as c:
            row = c.execute(
                "SELECT id FROM mesaj WHERE sohbet_id = ? ORDER BY id DESC LIMIT 1 OFFSET ?",
                (sohbet_id, max(1, pencere) - 1),
            ).fetchone()
            if row is None:
                return []
            _, son = self.ozet(sohbet_id)
            rows = c.execute(
                "SELECT id, rol, metin FROM mesaj WHERE sohbet_id = ? AND id > ? AND id < ? "
                "ORDER BY id",
                (sohbet_id, son, row["id"]),
            ).fetchall()
        return [dict(r) for r in rows]

    def ara(self, cihaz_id: int | None, aranan: str, son: int = 50) -> list[dict]:
        """Başlıkta ya da mesajlarda geçen sohbetler (Türkçe büyük/küçük harf duyarsız)."""
        kalip = "%" + _kucuk(aranan).replace("\\", "").replace("%", "").replace("_", "") + "%"
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT s.id, s.baslik, s.guncelleme, s.sabit, "
                "(SELECT COUNT(*) FROM mesaj WHERE sohbet_id = s.id) AS adet, "
                "(SELECT metin FROM mesaj WHERE sohbet_id = s.id AND trkucuk(metin) LIKE ? "
                " ORDER BY id DESC LIMIT 1) AS eslesme "
                "FROM sohbet s WHERE s.cihaz_id IS ? AND (trkucuk(s.baslik) LIKE ? OR EXISTS "
                "(SELECT 1 FROM mesaj WHERE sohbet_id = s.id AND trkucuk(metin) LIKE ?)) "
                "ORDER BY s.sabit DESC, s.guncelleme DESC, s.id DESC LIMIT ?",
                (kalip, cihaz_id, kalip, kalip, max(1, son)),
            ).fetchall()
        sonuc = []
        for r in rows:
            d = dict(r)
            d["eslesme"] = _kesit(d["eslesme"], aranan) if d["eslesme"] else ""
            sonuc.append(d)
        return sonuc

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
                "SELECT id, rol, metin, ts, yildiz FROM mesaj WHERE sohbet_id = ? ORDER BY id",
                (sohbet_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def liste(self, cihaz_id: int | None, son: int = 50) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT s.id, s.baslik, s.guncelleme, s.sabit, COUNT(m.id) AS adet FROM sohbet s "
                "LEFT JOIN mesaj m ON m.sohbet_id = s.id WHERE s.cihaz_id IS ? "
                "GROUP BY s.id ORDER BY s.sabit DESC, s.guncelleme DESC, s.id DESC LIMIT ?",
                (cihaz_id, max(1, son)),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- ⭐ Kaydedilen cevaplar (sohbet silinince onlar da silinir) ---
    def yildizla(self, mesaj_id: int, cihaz_id: int | None, yildiz: bool) -> bool:
        """Bu cihazın sohbetindeki bir BÖRÜ cevabını kaydeder / kaydı kaldırır."""
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "UPDATE mesaj SET yildiz = ? WHERE id = ? AND rol = 'BÖRÜ' AND sohbet_id IN "
                "(SELECT id FROM sohbet WHERE cihaz_id IS ?)",
                (int(yildiz), mesaj_id, cihaz_id),
            )
            return cur.rowcount == 1

    def yildizlilar(self, cihaz_id: int | None, son: int = 200) -> list[dict]:
        """Kaydedilen cevaplar, yeniden eskiye; her biri sorusu ve sohbet başlığıyla."""
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT m.id, m.sohbet_id, m.metin, m.ts, s.baslik, "
                "(SELECT metin FROM mesaj WHERE sohbet_id = m.sohbet_id AND id < m.id "
                " AND rol = 'Sen' ORDER BY id DESC LIMIT 1) AS soru "
                "FROM mesaj m JOIN sohbet s ON s.id = m.sohbet_id "
                "WHERE m.yildiz = 1 AND s.cihaz_id IS ? ORDER BY m.id DESC LIMIT ?",
                (cihaz_id, max(1, son)),
            ).fetchall()
        return [{**dict(r), "soru": r["soru"] or ""} for r in rows]

    AZAMI_SABIT = 10

    def sabitle(self, sohbet_id: int, sabit: bool) -> bool:
        """📌 Sohbeti listenin başına sabitler (en çok AZAMI_SABIT); güncelleme zamanı değişmez."""
        with closing(self._baglan()) as c, c:
            row = c.execute(
                "SELECT cihaz_id, sabit FROM sohbet WHERE id = ?", (sohbet_id,)
            ).fetchone()
            if row is None:
                return False
            if sabit and not row["sabit"]:
                adet = c.execute(
                    "SELECT COUNT(*) FROM sohbet WHERE cihaz_id IS ? AND sabit = 1",
                    (row["cihaz_id"],),
                ).fetchone()[0]
                if adet >= self.AZAMI_SABIT:
                    return False
            c.execute("UPDATE sohbet SET sabit = ? WHERE id = ?", (int(sabit), sohbet_id))
        return True

    def sil(self, sohbet_id: int) -> None:
        with closing(self._baglan()) as c, c:
            c.execute("DELETE FROM sohbet WHERE id = ?", (sohbet_id,))

    # --- 💾 Yedek: bu cihazın tüm sohbetleri ---
    def disa_aktar(self, cihaz_id: int | None) -> list[dict]:
        with closing(self._baglan()) as c:
            sohbetler = c.execute(
                "SELECT id, baslik, olusturma, guncelleme, sabit FROM sohbet WHERE cihaz_id IS ? "
                "ORDER BY id",
                (cihaz_id,),
            ).fetchall()
            sonuc = []
            for s in sohbetler:
                mesajlar = c.execute(
                    "SELECT rol, metin, ts, yildiz FROM mesaj WHERE sohbet_id = ? ORDER BY id",
                    (s["id"],),
                ).fetchall()
                belgeler = c.execute(
                    "SELECT ad, metin, sayfa FROM belge WHERE sohbet_id = ? ORDER BY id", (s["id"],)
                ).fetchall()
                d = {k: s[k] for k in ("baslik", "olusturma", "guncelleme", "sabit")}
                d["mesajlar"] = [dict(m) for m in mesajlar]
                d["belgeler"] = [dict(b) for b in belgeler]
                sonuc.append(d)
        return sonuc

    def ice_aktar(self, cihaz_id: int | None, sohbet: dict) -> bool:
        """Yedekteki bir sohbeti ekler (aynı başlık ve oluşturma zamanlı sohbet varsa atlar)."""
        with closing(self._baglan()) as c, c:
            if c.execute(
                "SELECT 1 FROM sohbet WHERE cihaz_id IS ? AND baslik = ? AND olusturma = ?",
                (cihaz_id, sohbet["baslik"], sohbet["olusturma"]),
            ).fetchone():
                return False
            sabit_adet = c.execute(
                "SELECT COUNT(*) FROM sohbet WHERE cihaz_id IS ? AND sabit = 1", (cihaz_id,)
            ).fetchone()[0]
            sabit = int(bool(sohbet.get("sabit")) and sabit_adet < self.AZAMI_SABIT)
            sid = c.execute(
                "INSERT INTO sohbet (cihaz_id, baslik, olusturma, guncelleme, sabit, baslik_elle) "
                "VALUES (?, ?, ?, ?, ?, 1)",
                (cihaz_id, sohbet["baslik"], sohbet["olusturma"], sohbet["guncelleme"], sabit),
            ).lastrowid
            c.executemany(
                "INSERT INTO mesaj (sohbet_id, rol, metin, ts, yildiz) VALUES (?, ?, ?, ?, ?)",
                [(sid, m["rol"], m["metin"], m["ts"], m["yildiz"]) for m in sohbet["mesajlar"]],
            )
            c.executemany(
                "INSERT INTO belge (sohbet_id, ad, metin, sayfa) VALUES (?, ?, ?, ?)",
                [(sid, b["ad"], b["metin"], b["sayfa"]) for b in sohbet["belgeler"]],
            )
        return True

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


def _kesit(metin: str, aranan: str, genislik: int = 70) -> str:
    """Aramada eşleşen yerin çevresi (liste satırında gösterilir)."""
    tek = " ".join(metin.split())
    i = _kucuk(tek).find(_kucuk(aranan).strip())
    if i < 0:
        return tek[:genislik] + ("…" if len(tek) > genislik else "")
    bas = max(0, i - genislik // 3)
    son = bas + genislik
    return ("…" if bas else "") + tek[bas:son] + ("…" if son < len(tek) else "")
