"""Sohbet geçmişi: "Yeni sohbet" ve eski sohbetler listesi (ChatGPT benzeri).

Sohbetler telefonda (veri klasöründe) durur. Her cihaz yalnızca kendi sohbetlerini görür:
sahip (parola) cihaz_id = None, eşleştirilmiş cihazlar kendi kimlikleriyle.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from server.ai.core import asistan as asistan_mod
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
                ("proje_id", "INTEGER"),
                ("asistan", "TEXT NOT NULL DEFAULT ''"),  # 🤖 "h:kod" ya da "o:<id>"
                ("arsiv", "INTEGER NOT NULL DEFAULT 0"),  # 🗄️ listeden kaldırıldı, silinmedi
            ):
                if ad not in sutunlar:
                    c.execute(f"ALTER TABLE sohbet ADD COLUMN {ad} {tanim}")
            c.executescript("""
                CREATE TABLE IF NOT EXISTS asistan (
                    id INTEGER PRIMARY KEY,
                    cihaz_id INTEGER,
                    ad TEXT NOT NULL,
                    emoji TEXT NOT NULL DEFAULT '🤖',
                    talimat TEXT NOT NULL DEFAULT '',
                    oneriler TEXT NOT NULL DEFAULT '[]',
                    olusturma TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS proje (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cihaz_id INTEGER,
                    ad TEXT NOT NULL,
                    talimat TEXT NOT NULL DEFAULT '',
                    olusturma TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """)
            msutunlar = {r["name"] for r in c.execute("PRAGMA table_info(mesaj)")}
            for ad, tanim in (
                ("yildiz", "INTEGER NOT NULL DEFAULT 0"),
                ("surumler", "TEXT NOT NULL DEFAULT ''"),  # JSON: cevabın tüm sürümleri
                ("surum", "INTEGER NOT NULL DEFAULT 0"),  # gösterilen sürümün sırası
            ):
                if ad not in msutunlar:
                    c.execute(f"ALTER TABLE mesaj ADD COLUMN {ad} {tanim}")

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
            c.execute(  # yeni mesaj yazılan sohbet arşivden çıkar
                "UPDATE sohbet SET guncelleme = CURRENT_TIMESTAMP, arsiv = 0 WHERE id = ?",
                (sohbet_id,),
            )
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
                "SELECT s.id, s.baslik, s.guncelleme, s.sabit, s.proje_id, "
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

    def gecmis(
        self, sohbet_id: int, son: int = 24, oncesi: int | None = None
    ) -> list[tuple[str, str]]:
        """Beyne verilecek son mesajlar (eskiden yeniye); oncesi verilirse o mesajdan öncekiler."""
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT rol, metin FROM mesaj WHERE sohbet_id = ? AND id < ? "
                "ORDER BY id DESC LIMIT ?",
                (sohbet_id, oncesi if oncesi is not None else 2**62, max(1, son)),
            ).fetchall()
        return [(r["rol"], r["metin"]) for r in reversed(rows)]

    def mesajlar(self, sohbet_id: int) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT id, rol, metin, ts, yildiz, surumler, surum FROM mesaj "
                "WHERE sohbet_id = ? ORDER BY id",
                (sohbet_id,),
            ).fetchall()
        sonuc = []
        for r in rows:
            d = dict(r)
            d["surumler"] = _surumler(d["surumler"])
            if not d["surumler"]:
                del d["surumler"], d["surum"]
            sonuc.append(d)
        return sonuc

    # --- ‹ 1/2 › Cevap sürümleri: yeniden üretilen cevap aynı mesaja yeni sürüm olarak eklenir ---
    AZAMI_SURUM = 10

    def yeniden_hazirla(self, sohbet_id: int, cevap_id: int, soru: str) -> int | None:
        """Cevap bu sohbette BÖRÜ'nün mesajıysa ve hemen öncesinde bu soru varsa sonrasını
        siler ve sorunun kimliğini döndürür; değilse hiçbir şeye dokunmaz (None)."""
        with closing(self._baglan()) as c, c:
            cevap = c.execute(
                "SELECT id FROM mesaj WHERE id = ? AND sohbet_id = ? AND rol = 'BÖRÜ'",
                (cevap_id, sohbet_id),
            ).fetchone()
            soru_row = c.execute(
                "SELECT id, rol, metin FROM mesaj WHERE sohbet_id = ? AND id < ? "
                "ORDER BY id DESC LIMIT 1",
                (sohbet_id, cevap_id),
            ).fetchone()
            if cevap is None or soru_row is None or soru_row["rol"] != "Sen":
                return None
            if soru_row["metin"] != soru:
                return None
            c.execute("DELETE FROM mesaj WHERE sohbet_id = ? AND id > ?", (sohbet_id, cevap_id))
            c.execute(
                "UPDATE sohbet SET ozet = '', ozet_son = 0 WHERE id = ? AND ozet_son >= ?",
                (sohbet_id, soru_row["id"]),
            )
            return int(soru_row["id"])

    def surum_ekle(self, cevap_id: int, metin: str) -> tuple[list[str], int]:
        """Yeni sürümü ekleyip gösterilen yapar; (tüm sürümler, gösterilen sıra)."""
        with closing(self._baglan()) as c, c:
            row = c.execute(
                "SELECT metin, surumler FROM mesaj WHERE id = ?", (cevap_id,)
            ).fetchone()
            surumler = _surumler(row["surumler"]) or [row["metin"]]
            surumler = [*surumler, metin][-self.AZAMI_SURUM :]
            c.execute(
                "UPDATE mesaj SET metin = ?, surumler = ?, surum = ? WHERE id = ?",
                (metin, json.dumps(surumler, ensure_ascii=False), len(surumler) - 1, cevap_id),
            )
        return surumler, len(surumler) - 1

    def surum_sec(self, mesaj_id: int, cihaz_id: int | None, surum: int) -> str | None:
        """Gösterilen sürümü değiştirir (sohbet geçmişi de bu sürümle devam eder)."""
        with closing(self._baglan()) as c, c:
            row = c.execute(
                "SELECT m.surumler FROM mesaj m JOIN sohbet s ON s.id = m.sohbet_id "
                "WHERE m.id = ? AND m.rol = 'BÖRÜ' AND s.cihaz_id IS ?",
                (mesaj_id, cihaz_id),
            ).fetchone()
            surumler = _surumler(row["surumler"]) if row else []
            if not 0 <= surum < len(surumler):
                return None
            c.execute(
                "UPDATE mesaj SET metin = ?, surum = ? WHERE id = ?",
                (surumler[surum], surum, mesaj_id),
            )
            return surumler[surum]

    def liste(
        self,
        cihaz_id: int | None,
        son: int = 50,
        proje_id: int | None = None,
        arsiv: bool = False,
    ) -> list[dict]:
        """Sohbetler; proje_id verilirse yalnızca o projedekiler. Arşivdekiler ayrı listelenir."""
        filtre, ek = ("AND s.proje_id = ? ", (proje_id,)) if proje_id is not None else ("", ())
        filtre += "AND s.arsiv = ? "
        ek = (*ek, int(arsiv))
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT s.id, s.baslik, s.guncelleme, s.sabit, s.proje_id, s.asistan, s.arsiv, "
                "COUNT(m.id) AS adet "
                "FROM sohbet s LEFT JOIN mesaj m ON m.sohbet_id = s.id WHERE s.cihaz_id IS ? "
                + filtre
                + "GROUP BY s.id ORDER BY s.sabit DESC, s.guncelleme DESC, s.id DESC LIMIT ?",
                (cihaz_id, *ek, max(1, son)),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- 🤖 Asistanlar: kullanıcının oluşturduğu özel asistanlar (hazırlar core/asistan.py) ---
    def _asistan_satiri(self, r) -> dict:
        return {
            "kimlik": f"o:{r['id']}",
            "id": r["id"],
            "ad": r["ad"],
            "emoji": r["emoji"],
            "talimat": r["talimat"],
            "oneriler": _surumler(r["oneriler"]),
        }

    def asistanlar(self, cihaz_id: int | None) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT * FROM asistan WHERE cihaz_id IS ? ORDER BY id", (cihaz_id,)
            ).fetchall()
        return [self._asistan_satiri(r) for r in rows]

    def asistan_bul(self, cihaz_id: int | None, kimlik: str) -> dict | None:
        """ "h:…" hazır ya da "o:<id>" bu cihazın asistanı; yoksa None."""
        if not isinstance(kimlik, str):
            return None
        if kimlik.startswith("h:"):
            return asistan_mod.hazir(kimlik)
        if kimlik.startswith("o:") and kimlik[2:].isdigit():
            with closing(self._baglan()) as c:
                r = c.execute(
                    "SELECT * FROM asistan WHERE id = ? AND cihaz_id IS ?",
                    (int(kimlik[2:]), cihaz_id),
                ).fetchone()
            return self._asistan_satiri(r) if r else None
        return None

    def asistan_olustur(self, cihaz_id: int | None, ad, emoji, talimat, oneriler) -> dict:
        ad, emoji, talimat, oneriler = asistan_mod.alanlar(ad, emoji, talimat, oneriler)
        with closing(self._baglan()) as c, c:
            adet = c.execute(
                "SELECT COUNT(*) FROM asistan WHERE cihaz_id IS ?", (cihaz_id,)
            ).fetchone()[0]
            if adet >= asistan_mod.AZAMI_OZEL:
                raise ValueError(f"En çok {asistan_mod.AZAMI_OZEL} asistan oluşturabilirsin.")
            if c.execute(
                "SELECT 1 FROM asistan WHERE cihaz_id IS ? AND trkucuk(ad) = trkucuk(?)",
                (cihaz_id, ad),
            ).fetchone():
                raise ValueError("Bu adla bir asistan zaten var.")
            aid = c.execute(
                "INSERT INTO asistan (cihaz_id, ad, emoji, talimat, oneriler) VALUES (?, ?, ?, ?, ?)",
                (cihaz_id, ad, emoji, talimat, json.dumps(oneriler, ensure_ascii=False)),
            ).lastrowid
        return self.asistan_bul(cihaz_id, f"o:{aid}")

    def asistan_guncelle(
        self, cihaz_id: int | None, asistan_id: int, ad, emoji, talimat, oneriler
    ) -> dict | None:
        ad, emoji, talimat, oneriler = asistan_mod.alanlar(ad, emoji, talimat, oneriler)
        with closing(self._baglan()) as c, c:
            if c.execute(
                "SELECT 1 FROM asistan WHERE cihaz_id IS ? AND trkucuk(ad) = trkucuk(?) AND id != ?",
                (cihaz_id, ad, asistan_id),
            ).fetchone():
                raise ValueError("Bu adla bir asistan zaten var.")
            cur = c.execute(
                "UPDATE asistan SET ad = ?, emoji = ?, talimat = ?, oneriler = ? "
                "WHERE id = ? AND cihaz_id IS ?",
                (
                    ad,
                    emoji,
                    talimat,
                    json.dumps(oneriler, ensure_ascii=False),
                    asistan_id,
                    cihaz_id,
                ),
            )
            if cur.rowcount != 1:
                return None
        return self.asistan_bul(cihaz_id, f"o:{asistan_id}")

    def asistan_sil(self, cihaz_id: int | None, asistan_id: int) -> bool:
        """Asistanı siler; sohbetleri silinmez, genel BÖRÜ ile devam eder."""
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "DELETE FROM asistan WHERE id = ? AND cihaz_id IS ?", (asistan_id, cihaz_id)
            )
            if cur.rowcount != 1:
                return False
            c.execute(
                "UPDATE sohbet SET asistan = '' WHERE asistan = ? AND cihaz_id IS ?",
                (f"o:{asistan_id}", cihaz_id),
            )
        return True

    def sohbete_asistan(self, sohbet_id: int, cihaz_id: int | None, kimlik: str) -> bool:
        if self.asistan_bul(cihaz_id, kimlik) is None:
            return False
        with closing(self._baglan()) as c, c:
            c.execute(
                "UPDATE sohbet SET asistan = ? WHERE id = ? AND cihaz_id IS ?",
                (kimlik, sohbet_id, cihaz_id),
            )
        return True

    def sohbet_asistani(self, sohbet_id: int) -> dict | None:
        with closing(self._baglan()) as c:
            r = c.execute(
                "SELECT cihaz_id, asistan FROM sohbet WHERE id = ?", (sohbet_id,)
            ).fetchone()
        return self.asistan_bul(r["cihaz_id"], r["asistan"]) if r and r["asistan"] else None

    # --- 📁 Projeler: sohbet grupları, her birinin kendi talimatıyla ---
    AZAMI_PROJE = 30
    AZAMI_PROJE_TALIMAT = 2000

    def projeler(self, cihaz_id: int | None) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT p.id, p.ad, p.talimat, (SELECT COUNT(*) FROM sohbet s WHERE "
                "s.proje_id = p.id) AS adet FROM proje p WHERE p.cihaz_id IS ? ORDER BY p.ad",
                (cihaz_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def proje(self, cihaz_id: int | None, proje_id: int) -> dict | None:
        with closing(self._baglan()) as c:
            row = c.execute(
                "SELECT id, ad, talimat FROM proje WHERE id = ? AND cihaz_id IS ?",
                (proje_id, cihaz_id),
            ).fetchone()
        return dict(row) if row else None

    def _proje_alanlari(self, ad: str, talimat: str) -> tuple[str, str]:
        ad = " ".join(str(ad or "").split())[:40]
        if not ad:
            raise ValueError("Proje adı boş olamaz.")
        return ad, str(talimat or "").strip()[: self.AZAMI_PROJE_TALIMAT]

    def proje_olustur(self, cihaz_id: int | None, ad: str, talimat: str = "") -> dict:
        ad, talimat = self._proje_alanlari(ad, talimat)
        with closing(self._baglan()) as c, c:
            adet = c.execute(
                "SELECT COUNT(*) FROM proje WHERE cihaz_id IS ?", (cihaz_id,)
            ).fetchone()[0]
            if adet >= self.AZAMI_PROJE:
                raise ValueError(f"En çok {self.AZAMI_PROJE} proje olabilir.")
            if c.execute(
                "SELECT 1 FROM proje WHERE cihaz_id IS ? AND trkucuk(ad) = trkucuk(?)",
                (cihaz_id, ad),
            ).fetchone():
                raise ValueError("Bu adla bir proje zaten var.")
            pid = c.execute(
                "INSERT INTO proje (cihaz_id, ad, talimat) VALUES (?, ?, ?)",
                (cihaz_id, ad, talimat),
            ).lastrowid
        return {"id": int(pid), "ad": ad, "talimat": talimat, "adet": 0}

    def proje_guncelle(self, cihaz_id: int | None, proje_id: int, ad: str, talimat: str) -> bool:
        ad, talimat = self._proje_alanlari(ad, talimat)
        with closing(self._baglan()) as c, c:
            if c.execute(
                "SELECT 1 FROM proje WHERE cihaz_id IS ? AND trkucuk(ad) = trkucuk(?) AND id != ?",
                (cihaz_id, ad, proje_id),
            ).fetchone():
                raise ValueError("Bu adla bir proje zaten var.")
            cur = c.execute(
                "UPDATE proje SET ad = ?, talimat = ? WHERE id = ? AND cihaz_id IS ?",
                (ad, talimat, proje_id, cihaz_id),
            )
            return cur.rowcount == 1

    def proje_sil(self, cihaz_id: int | None, proje_id: int) -> bool:
        """Projeyi siler; içindeki sohbetler silinmez, projesiz kalır."""
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "DELETE FROM proje WHERE id = ? AND cihaz_id IS ?", (proje_id, cihaz_id)
            )
            if cur.rowcount != 1:
                return False
            c.execute("UPDATE sohbet SET proje_id = NULL WHERE proje_id = ?", (proje_id,))
        return True

    def projeye_tasi(self, sohbet_id: int, cihaz_id: int | None, proje_id: int | None) -> bool:
        if proje_id is not None and self.proje(cihaz_id, proje_id) is None:
            return False
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "UPDATE sohbet SET proje_id = ? WHERE id = ? AND cihaz_id IS ?",
                (proje_id, sohbet_id, cihaz_id),
            )
            return cur.rowcount == 1

    def sohbet_projesi(self, sohbet_id: int) -> dict | None:
        with closing(self._baglan()) as c:
            row = c.execute(
                "SELECT p.id, p.ad, p.talimat FROM sohbet s JOIN proje p ON p.id = s.proje_id "
                "WHERE s.id = ?",
                (sohbet_id,),
            ).fetchone()
        return dict(row) if row else None

    # --- ⭐ Kaydedilen cevaplar (sohbet silinince onlar da silinir) ---
    def cevap_sahibi_mi(self, mesaj_id: int, cihaz_id: int | None) -> bool:
        """Mesaj bu cihazın bir sohbetindeki BÖRÜ cevabı mı?"""
        with closing(self._baglan()) as c:
            return (
                c.execute(
                    "SELECT 1 FROM mesaj m JOIN sohbet s ON s.id = m.sohbet_id "
                    "WHERE m.id = ? AND m.rol = 'BÖRÜ' AND s.cihaz_id IS ?",
                    (mesaj_id, cihaz_id),
                ).fetchone()
                is not None
            )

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

    def arsivle(self, sohbet_id: int, arsiv: bool) -> None:
        """🗄️ Arşive taşı / arşivden çıkar (arşivlenen sohbetin sabitlemesi kalkar)."""
        with closing(self._baglan()) as c, c:
            c.execute(
                "UPDATE sohbet SET arsiv = ?, sabit = CASE WHEN ? THEN 0 ELSE sabit END "
                "WHERE id = ?",
                (int(arsiv), int(arsiv), sohbet_id),
            )

    def arsiv_adedi(self, cihaz_id: int | None) -> int:
        with closing(self._baglan()) as c:
            return c.execute(
                "SELECT COUNT(*) FROM sohbet WHERE cihaz_id IS ? AND arsiv = 1", (cihaz_id,)
            ).fetchone()[0]

    def gecmiste_ara(
        self, cihaz_id: int | None, kelimeler: list[str], haric: int | None, son: int = 120
    ) -> list[dict]:
        """🧠 Diğer sohbetlerde kelimelerden biri geçen kullanıcı mesajları ve cevapları."""
        if not kelimeler:
            return []
        kosul = " OR ".join("trkucuk(m.metin) LIKE ?" for _ in kelimeler)
        kaliplar = [
            "%" + _kucuk(k).replace("%", "").replace("_", "").replace("\\", "") + "%"
            for k in kelimeler
        ]
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT m.id, m.sohbet_id, m.rol, m.metin, m.ts, s.baslik, s.sabit FROM mesaj m "
                "JOIN sohbet s ON s.id = m.sohbet_id WHERE s.cihaz_id IS ? AND s.id IS NOT ? "
                f"AND ({kosul}) ORDER BY m.id DESC LIMIT ?",
                (cihaz_id, haric, *kaliplar, max(1, son)),
            ).fetchall()
            sonuc = []
            for r in rows:
                if r["rol"] == "Sen":
                    soru = r["metin"]
                    sonraki = c.execute(
                        "SELECT metin FROM mesaj WHERE sohbet_id = ? AND id > ? ORDER BY id LIMIT 1",
                        (r["sohbet_id"], r["id"]),
                    ).fetchone()
                    cevap = sonraki["metin"] if sonraki else ""
                else:
                    cevap = r["metin"]
                    onceki = c.execute(
                        "SELECT metin FROM mesaj WHERE sohbet_id = ? AND id < ? "
                        "ORDER BY id DESC LIMIT 1",
                        (r["sohbet_id"], r["id"]),
                    ).fetchone()
                    soru = onceki["metin"] if onceki else ""
                sonuc.append(
                    {
                        "id": r["id"],
                        "sohbet": r["sohbet_id"],
                        "baslik": r["baslik"],
                        "sabit": r["sabit"],
                        "ts": r["ts"],
                        "soru": soru,
                        "cevap": cevap,
                    }
                )
        return sonuc

    def sil(self, sohbet_id: int) -> None:
        with closing(self._baglan()) as c, c:
            c.execute("DELETE FROM sohbet WHERE id = ?", (sohbet_id,))

    # --- 💾 Yedek: bu cihazın tüm sohbetleri ---
    def disa_aktar(self, cihaz_id: int | None) -> list[dict]:
        with closing(self._baglan()) as c:
            sohbetler = c.execute(
                "SELECT s.id, s.baslik, s.olusturma, s.guncelleme, s.sabit, s.asistan, s.arsiv, "
                "p.ad AS proje "
                "FROM sohbet s LEFT JOIN proje p ON p.id = s.proje_id WHERE s.cihaz_id IS ? "
                "ORDER BY s.id",
                (cihaz_id,),
            ).fetchall()
            sonuc = []
            for s in sohbetler:
                mesajlar = c.execute(
                    "SELECT rol, metin, ts, yildiz, surumler, surum FROM mesaj "
                    "WHERE sohbet_id = ? ORDER BY id",
                    (s["id"],),
                ).fetchall()
                belgeler = c.execute(
                    "SELECT ad, metin, sayfa FROM belge WHERE sohbet_id = ? ORDER BY id", (s["id"],)
                ).fetchall()
                d = {
                    k: s[k]
                    for k in ("baslik", "olusturma", "guncelleme", "sabit", "proje", "arsiv")
                }
                if s["asistan"].startswith("h:"):
                    d["asistan"] = s["asistan"]
                elif a := self.asistan_bul(cihaz_id, s["asistan"]):
                    d["asistan"] = "ad:" + a["ad"]  # özel asistan yedekte adıyla eşlenir
                d["mesajlar"] = []
                for m in mesajlar:
                    md = dict(m)
                    md["surumler"] = _surumler(md["surumler"])
                    if not md["surumler"]:
                        del md["surumler"], md["surum"]
                    d["mesajlar"].append(md)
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
            proje = None
            if sohbet.get("proje"):
                row = c.execute(
                    "SELECT id FROM proje WHERE cihaz_id IS ? AND ad = ?",
                    (cihaz_id, sohbet["proje"]),
                ).fetchone()
                proje = row["id"] if row else None
            asistan = ""
            istenen = sohbet.get("asistan") or ""
            if istenen.startswith("h:") and asistan_mod.hazir(istenen):
                asistan = istenen
            elif istenen.startswith("ad:"):
                row = c.execute(
                    "SELECT id FROM asistan WHERE cihaz_id IS ? AND ad = ?",
                    (cihaz_id, istenen[3:]),
                ).fetchone()
                asistan = f"o:{row['id']}" if row else ""
            sid = c.execute(
                "INSERT INTO sohbet (cihaz_id, baslik, olusturma, guncelleme, sabit, baslik_elle, "
                "proje_id, asistan, arsiv) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?)",
                (
                    cihaz_id,
                    sohbet["baslik"],
                    sohbet["olusturma"],
                    sohbet["guncelleme"],
                    sabit,
                    proje,
                    asistan,
                    int(bool(sohbet.get("arsiv"))),
                ),
            ).lastrowid
            c.executemany(
                "INSERT INTO mesaj (sohbet_id, rol, metin, ts, yildiz, surumler, surum) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        sid,
                        m["rol"],
                        m["metin"],
                        m["ts"],
                        m["yildiz"],
                        json.dumps(m["surumler"], ensure_ascii=False) if m.get("surumler") else "",
                        m.get("surum", 0),
                    )
                    for m in sohbet["mesajlar"]
                ],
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


def _surumler(ham) -> list[str]:
    if not ham:
        return []
    try:
        liste = json.loads(ham)
    except ValueError:
        return []
    return [x for x in liste if isinstance(x, str)] if isinstance(liste, list) else []


def _kesit(metin: str, aranan: str, genislik: int = 70) -> str:
    """Aramada eşleşen yerin çevresi (liste satırında gösterilir)."""
    tek = " ".join(metin.split())
    i = _kucuk(tek).find(_kucuk(aranan).strip())
    if i < 0:
        return tek[:genislik] + ("…" if len(tek) > genislik else "")
    bas = max(0, i - genislik // 3)
    son = bas + genislik
    return ("…" if bas else "") + tek[bas:son] + ("…" if son < len(tek) else "")
