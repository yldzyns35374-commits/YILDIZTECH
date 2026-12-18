"""🔁 Zamanlanmış görevler: "her sabah 8'de bana günün İngilizce kelimesini gönder".

Görev, belirli günlerde belirli saatte BÖRÜ'nün kendisine sorduğu bir istektir. Zamanı gelince
telefon (Android AlarmManager) yerel sunucuya `/v1/gorevler/<id>/calistir` der; BÖRÜ isteği
görevin kendi sohbetinde cevaplar ve sonuç bildirim olarak gelir. "… hatırlat" ile biten
görevler yalnızca tekrarlayan hatırlatıcıdır (yapay zekâ çalışmaz).
Görev tanımı ve sonuçlar yalnızca telefonda saklanır.
"""

from __future__ import annotations

import datetime as dt
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from server.ai.core import config

AZAMI_GOREV = 20
AZAMI_ISTEM = 300
TUM_GUNLER = "0123456"
GUN_ADLARI = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"]
_GUN = {
    "pazartesi": 0, "salı": 1, "sali": 1, "çarşamba": 2, "carsamba": 2, "perşembe": 3,
    "persembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6,
}  # fmt: skip
_VARSAYILAN_SAAT = {"sabah": 8, "öğlen": 12, "oglen": 12, "akşam": 20, "aksam": 20, "gece": 22}
_GUN_KALIBI = "|".join(sorted(_GUN, key=len, reverse=True))
_VAKIT = r"sabah|öğlen|oglen|öğleden\s+sonra|ogleden\s+sonra|akşam|aksam|gece"

KALIP = re.compile(
    r"^\s*(?:zamanla\s*:\s*)?(?:bana\s+)?her\s+"
    r"(?P<ne>gün|gun|hafta\s*i[çc]i(?:\s+her\s+g[üu]n)?|hafta\s*sonu|"
    + _GUN_KALIBI
    + r"|"
    + _VAKIT
    + r")(?:\s+g[üu]n[üu])?\s*,?\s*"
    r"(?:(?P<vakit>" + _VAKIT + r")\s+)?"
    r"(?:saat\s+)?(?:(?P<saat>\d{1,2})(?:[:.](?P<dk>\d{2}))?\s*['’]?\s*(?:de|da|te|ta)\b)?"
    r"\s*,?\s*(?P<istem>.+)$",
    re.IGNORECASE | re.DOTALL,
)
_HATIRLAT_SONU = re.compile(
    r"\s*(?:bana\s+)?(?:hat[ıi]rlat(?:[ıi]r\s*m[ıi]s[ıi]n|abilir\s*misin)?|haber\s+ver)\s*[.!?]*$",
    re.IGNORECASE,
)
_EMIR_SONU = re.compile(
    r"\b(?:gönder|gonder|yolla|yaz|söyle|soyle|ver|hat[ıi]rlat|bildir|anlat|öner|oner|"
    r"haz[ıi]rla|paylaş|paylas|getir|özetle|ozetle|sor|çevir|cevir|hesapla|bul|at|"
    r"kontrol\s+et|haber\s+ver)(?:\s+(?:m[ıi]s[ıi]n|bana|l[üu]tfen))*\s*[.!?]*$",
    re.IGNORECASE,
)
LISTE = frozenset(
    {
        "zamanlanmış görevler",
        "zamanlanmis gorevler",
        "zamanlanmış görevlerim",
        "tekrarlayan görevler",
        "zamanlananlar",
    }
)
SIL = re.compile(r"^zamanlanm[ıi][sş]\s+g[öo]revi?\s+sil\s*:?\s*#?(\d+)\s*$", re.IGNORECASE)


class GorevHatasi(ValueError):
    pass


@dataclass
class Cozum:
    istem: str
    gunler: str  # "0123456": pazartesi=0
    saat: int
    dakika: int
    tur: str  # "istem" (yapay zekâ çalışır) | "hatirlat" (yalnızca bildirim)


def _kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def coz(metin: str) -> Cozum | None:
    """Tekrarlayan görev isteğiyse çözümü döndürür; değilse None. Saat yoksa ve vakit de
    yoksa (ör. "her gün bana söz gönder") None değil hata: saati sormak gerekir."""
    m = KALIP.match(metin.strip())
    if not m:
        return None
    ne = _kucuk(" ".join(m.group("ne").split()))
    vakit = _kucuk(" ".join((m.group("vakit") or "").split()))
    if ne in _VARSAYILAN_SAAT or ne.startswith(("öğleden", "ogleden")):
        vakit, gunler = vakit or ne, TUM_GUNLER
    elif ne in ("gün", "gun"):
        gunler = TUM_GUNLER
    elif ne.startswith("hafta") and "son" in ne:
        gunler = "56"
    elif ne.startswith("hafta"):
        gunler = "01234"
    else:
        gunler = str(_GUN[ne])
    istem = " ".join(m.group("istem").split()).strip(" ,")
    acik_komut = re.match(r"^\s*zamanla\s*:", metin, re.IGNORECASE) is not None
    if len(istem) < 3 or not (acik_komut or _EMIR_SONU.search(istem)):
        return None  # "her gün spor yapmalı mıyım?" bir soru, görev değil
    if m.group("saat") is not None:
        saat, dakika = int(m.group("saat")), int(m.group("dk") or 0)
        if (
            (vakit in ("akşam", "aksam") and saat < 12)
            or (vakit == "gece" and 6 <= saat < 12)
            or (vakit.startswith(("öğle", "ogle")) and 1 <= saat <= 6)
        ):
            saat += 12
    elif vakit:
        saat, dakika = _VARSAYILAN_SAAT.get(vakit, 14), 0
    else:
        raise GorevHatasi(
            "Saat kaçta yapayım? Örnek: her gün 8'de bana günün İngilizce kelimesini gönder"
        )
    if not (0 <= saat <= 23 and 0 <= dakika <= 59):
        raise GorevHatasi("Saat geçersiz; 0-23 arası bir saat yaz.")
    tur = "hatirlat" if _HATIRLAT_SONU.search(istem) else "istem"
    if tur == "hatirlat":
        istem = _HATIRLAT_SONU.sub("", istem).strip(" ,") or "Hatırlatma"
    return Cozum(istem[:AZAMI_ISTEM], gunler, saat, dakika, tur)


def sonraki(gunler: str, saat: int, dakika: int, simdi: dt.datetime | None = None) -> dt.datetime:
    """Görevin şu andan sonraki ilk çalışma zamanı."""
    simdi = simdi or dt.datetime.now()
    for ileri in range(8):
        gun = simdi + dt.timedelta(days=ileri)
        aday = gun.replace(hour=saat, minute=dakika, second=0, microsecond=0)
        if str(aday.weekday()) in gunler and aday > simdi:
            return aday
    raise GorevHatasi("Görevin günü yok.")  # gunler boşsa (olmamalı)


def tekrar_yazisi(gunler: str, saat: int, dakika: int) -> str:
    if gunler == TUM_GUNLER:
        ne = "Her gün"
    elif gunler == "01234":
        ne = "Hafta içi her gün"
    elif gunler == "56":
        ne = "Hafta sonu"
    else:
        ne = "Her " + ", ".join(GUN_ADLARI[int(g)] for g in gunler)
    return f"{ne} {saat:02d}:{dakika:02d}"


class GorevDeposu:
    def __init__(self, yol: Path | None = None):
        self.yol = yol or config.data_path("memory", "gorev.db")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._baglan()) as c, c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS gorev (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cihaz_id INTEGER,
                    istem TEXT NOT NULL,
                    tur TEXT NOT NULL DEFAULT 'istem',
                    gunler TEXT NOT NULL,
                    saat INTEGER NOT NULL,
                    dakika INTEGER NOT NULL,
                    aktif INTEGER NOT NULL DEFAULT 1,
                    sohbet_id INTEGER,
                    son_calisma TEXT,
                    son_sonuc TEXT,
                    olusturma TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )""")

    def _baglan(self):
        c = sqlite3.connect(self.yol)
        c.row_factory = sqlite3.Row
        return c

    def ekle(self, cihaz_id: int | None, cozum: Cozum) -> dict:
        if len(self.liste(cihaz_id)) >= AZAMI_GOREV:
            raise GorevHatasi(f"En fazla {AZAMI_GOREV} görev kurabilirsin; birkaçını sil.")
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "INSERT INTO gorev (cihaz_id, istem, tur, gunler, saat, dakika) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (cihaz_id, cozum.istem, cozum.tur, cozum.gunler, cozum.saat, cozum.dakika),
            )
            gid = int(cur.lastrowid)
        return self.getir(cihaz_id, gid)  # type: ignore[return-value]

    def liste(self, cihaz_id: int | None, simdi: dt.datetime | None = None) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT * FROM gorev WHERE cihaz_id IS ? ORDER BY saat, dakika, id", (cihaz_id,)
            ).fetchall()
        return [_sozluk(r, simdi) for r in rows]

    def getir(
        self, cihaz_id: int | None, gid: int, simdi: dt.datetime | None = None
    ) -> dict | None:
        with closing(self._baglan()) as c:
            r = c.execute(
                "SELECT * FROM gorev WHERE id = ? AND cihaz_id IS ?", (gid, cihaz_id)
            ).fetchone()
        return _sozluk(r, simdi) if r else None

    def sil(self, cihaz_id: int | None, gid: int) -> bool:
        with closing(self._baglan()) as c, c:
            return (
                c.execute("DELETE FROM gorev WHERE id = ? AND cihaz_id IS ?", (gid, cihaz_id))
            ).rowcount > 0

    def aktif_yap(self, cihaz_id: int | None, gid: int, aktif: bool) -> bool:
        with closing(self._baglan()) as c, c:
            return (
                c.execute(
                    "UPDATE gorev SET aktif = ? WHERE id = ? AND cihaz_id IS ?",
                    (int(aktif), gid, cihaz_id),
                )
            ).rowcount > 0

    def sohbet_ayarla(self, gid: int, sohbet_id: int) -> None:
        with closing(self._baglan()) as c, c:
            c.execute("UPDATE gorev SET sohbet_id = ? WHERE id = ?", (sohbet_id, gid))

    def calisti(self, gid: int, sonuc: str, simdi: dt.datetime | None = None) -> None:
        simdi = simdi or dt.datetime.now()
        with closing(self._baglan()) as c, c:
            c.execute(
                "UPDATE gorev SET son_calisma = ?, son_sonuc = ? WHERE id = ?",
                (simdi.isoformat(timespec="seconds"), sonuc[:500], gid),
            )


def _sozluk(r: sqlite3.Row, simdi: dt.datetime | None = None) -> dict:
    zaman = sonraki(r["gunler"], r["saat"], r["dakika"], simdi)
    return {
        "id": r["id"],
        "istem": r["istem"],
        "tur": r["tur"],
        "gunler": r["gunler"],
        "saat": r["saat"],
        "dakika": r["dakika"],
        "aktif": bool(r["aktif"]),
        "sohbet": r["sohbet_id"],
        "tekrar": tekrar_yazisi(r["gunler"], r["saat"], r["dakika"]),
        "zaman": zaman.isoformat(timespec="seconds"),
        "zaman_ms": int(zaman.timestamp() * 1000),
        "son_calisma": r["son_calisma"],
        "son_sonuc": r["son_sonuc"],
    }
