"""Hatırlatıcılar: "10 dakika sonra çayı hatırlat", "yarın 9'da toplantıyı hatırlat".

Zaman Türkçe ifadeden kurallarla çıkarılır (internet gerekmez). Hatırlatıcı veri
klasöründe saklanır; bildirimi telefon (Android AlarmManager) ya da açık tarayıcı sekmesi
gösterir. Her cihaz yalnızca kendi hatırlatıcılarını görür.
"""

import datetime as dt
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from server.ai.core import config

AZAMI_GUN = 366
AZAMI_BEKLEYEN = 50

SAYILAR = {
    "bir": 1, "iki": 2, "üç": 3, "uc": 3, "dört": 4, "dort": 4, "beş": 5, "bes": 5,
    "altı": 6, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10, "onbeş": 15,
    "on beş": 15, "yirmi": 20, "otuz": 30, "kırk": 40, "kirk": 40, "kırk beş": 45,
    "elli": 50, "yarım": 0.5, "yarim": 0.5, "çeyrek": 0.25,
}  # fmt: skip
GUNLER = {
    "pazartesi": 0, "salı": 1, "sali": 1, "çarşamba": 2, "carsamba": 2, "perşembe": 3,
    "persembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6,
}  # fmt: skip
BIRIM = {"saniye": 1 / 60, "dakika": 1, "dk": 1, "saat": 60, "gün": 1440, "gun": 1440}

_SAYI = r"(\d+(?:[.,]\d+)?|" + "|".join(sorted(SAYILAR, key=len, reverse=True)) + r")"
_GORELI = re.compile(
    rf"\b{_SAYI}\s*(saniye|dakika|dk|saat|gün|gun)\s*(?:buçuk\s*)?(?:sonra|içinde|icinde)\b",
    re.IGNORECASE,
)
_SAAT = re.compile(
    r"(?:\b(bugün|bugun|yarın|yarin|öbür gün|obur gun|ertesi gün|"
    + "|".join(sorted(GUNLER, key=len, reverse=True))
    + r")(?:\s+günü)?\s+)?"
    r"(?:\b(sabah|öğlen|oglen|öğleden sonra|ogleden sonra|akşam|aksam|gece)\s+)?"
    r"(?:saat\s+)?\b(\d{1,2})(?:[:.](\d{2}))?\s*['’]?\s*(?:de|da|te|ta|'de|'da)?\b",
    re.IGNORECASE,
)
_GUN_YALNIZ = re.compile(
    r"\b(yarın|yarin|öbür gün|obur gun|" + "|".join(sorted(GUNLER, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
HATIRLAT = re.compile(
    r"(?:bana\s+)?(?:hat[ıi]rlat(?:[ıi]r\s*m[ıi]s[ıi]n|abilir\s*misin|sana|)|"
    r"uyar(?:[ıi]r\s*m[ıi]s[ıi]n)?|haber\s+ver)\s*[.!?]*\s*$",
    re.IGNORECASE,
)
KOMUT = re.compile(r"^(?:hat[ıi]rlat(?:[ıi]c[ıi])?|alarm)\s*:\s*(.+)$", re.IGNORECASE)


_TR_BUYUK = str.maketrans("iı", "İI")


class HatirlaticiHatasi(ValueError):
    pass


@dataclass
class Cozum:
    zaman: dt.datetime
    metin: str


def _sayi(s: str) -> float:
    s = s.lower().replace(",", ".")
    return SAYILAR[s] if s in SAYILAR else float(s)


def _temizle(metin: str) -> str:
    metin = re.sub(r"\s+", " ", metin).strip(" ,.;:-")
    metin = re.sub(r"^(?:(?:bana|beni|lütfen|lutfen)\s+)+", "", metin + " ", flags=re.IGNORECASE)
    metin = metin.strip()
    return metin[:1].translate(_TR_BUYUK).upper() + metin[1:] if metin else ""


def coz(cumle: str, simdi: dt.datetime | None = None) -> Cozum | None:
    """Cümleden hatırlatma zamanını ve metnini çıkarır; zaman bulunamazsa None."""
    simdi = (simdi or dt.datetime.now()).replace(microsecond=0)
    metin = cumle.strip()
    if m := KOMUT.match(metin):
        metin = m.group(1)
    metin = HATIRLAT.sub("", metin).strip()

    if m := _GORELI.search(metin):
        dakika = _sayi(m.group(1)) * BIRIM[m.group(2).lower()]
        if "buçuk" in m.group(0).lower():
            dakika += BIRIM[m.group(2).lower()] / 2
        kalan = metin[: m.start()] + " " + metin[m.end() :]
        return Cozum(simdi + dt.timedelta(minutes=dakika), _temizle(kalan))

    for m in _SAAT.finditer(metin):
        gun, vakit, saat_yazi, dakika = m.group(1), m.group(2), m.group(3), m.group(4)
        saat = int(saat_yazi)
        # Yalnız bir sayı ("3 kitap") saat sayılmaz: gün, vakit, "saat" ya da ek gerekir
        ek_var = bool(re.search(r"(de|da|te|ta)$", m.group(0).strip(), re.IGNORECASE))
        if not (gun or vakit or dakika or ek_var or "saat" in m.group(0).lower()):
            continue
        dakika = int(dakika or 0)
        if saat > 23 or dakika > 59:
            continue
        v = (vakit or "").lower()
        if _ogleden_sonra_mi(v, saat):
            saat += 12
        hedef = _gunu_bul(gun, simdi).replace(hour=saat, minute=dakika, second=0)
        if not gun and hedef <= simdi:
            # "9'da": geçtiyse akşam 9'u (belirsizse) ya da yarını kastediyor
            belirsiz = not vakit and not m.group(4) and not saat_yazi.startswith("0")
            if belirsiz and saat < 12 and hedef + dt.timedelta(hours=12) > simdi:
                hedef += dt.timedelta(hours=12)
            else:
                hedef += dt.timedelta(days=1)
        kalan = metin[: m.start()] + " " + metin[m.end() :]
        return Cozum(hedef, _temizle(kalan))

    if m := _GUN_YALNIZ.search(metin):  # "yarın faturayı hatırlat": sabah 9
        hedef = _gunu_bul(m.group(1), simdi).replace(hour=9, minute=0, second=0)
        kalan = metin[: m.start()] + " " + metin[m.end() :]
        return Cozum(hedef, _temizle(kalan))
    return None


def _ogleden_sonra_mi(vakit: str, saat: int) -> bool:
    """ "akşam 8", "gece 11", "öğlen 1" → 20, 23, 13."""
    sinir = {
        "öğleden sonra": (0, 12), "ogleden sonra": (0, 12), "akşam": (0, 12), "aksam": (0, 12),
        "gece": (6, 12), "öğlen": (0, 6), "oglen": (0, 6),
    }.get(vakit)  # fmt: skip
    return sinir is not None and sinir[0] <= saat < sinir[1]


def _gunu_bul(gun: str | None, simdi: dt.datetime) -> dt.datetime:
    g = (gun or "").lower()
    if g in ("", "bugün", "bugun"):
        return simdi
    if g in ("yarın", "yarin", "ertesi gün"):
        return simdi + dt.timedelta(days=1)
    if g in ("öbür gün", "obur gun"):
        return simdi + dt.timedelta(days=2)
    fark = (GUNLER[g] - simdi.weekday()) % 7 or 7  # bugünse gelecek hafta
    return simdi + dt.timedelta(days=fark)


def istek_mi(metin: str) -> bool:
    """Mesaj bir hatırlatma isteği mi? ("… hatırlat", "hatırlat: …", "alarm: …")"""
    metin = metin.strip()
    return bool(KOMUT.match(metin) or HATIRLAT.search(metin))


def zaman_yazisi(zaman: dt.datetime, simdi: dt.datetime | None = None) -> str:
    simdi = simdi or dt.datetime.now()
    gunler = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
    fark = (zaman.date() - simdi.date()).days
    gun = {0: "bugün", 1: "yarın"}.get(fark) or (
        gunler[zaman.weekday()] if 0 < fark < 7 else f"{zaman:%d.%m.%Y}"
    )
    return f"{gun} {zaman:%H:%M}"


class HatirlaticiDeposu:
    def __init__(self, yol: Path | None = None):
        self.yol = yol or config.data_path("memory", "hatirlatici.db")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._baglan()) as c, c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS hatirlatici (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cihaz_id INTEGER,
                    zaman TEXT NOT NULL,
                    metin TEXT NOT NULL,
                    olusturma TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )""")

    def _baglan(self):
        c = sqlite3.connect(self.yol)
        c.row_factory = sqlite3.Row
        return c

    def ekle(self, cihaz_id: int | None, cozum: Cozum, simdi: dt.datetime | None = None) -> dict:
        simdi = simdi or dt.datetime.now()
        if cozum.zaman <= simdi:
            raise HatirlaticiHatasi("Bu zaman geçmiş; ileri bir zaman söyle.")
        if cozum.zaman > simdi + dt.timedelta(days=AZAMI_GUN):
            raise HatirlaticiHatasi("En fazla bir yıl sonrası için hatırlatıcı kurabilirim.")
        metin = (cozum.metin or "Hatırlatma")[:200]
        if len(self.bekleyenler(cihaz_id, simdi)) >= AZAMI_BEKLEYEN:
            raise HatirlaticiHatasi("Çok fazla bekleyen hatırlatıcın var; birkaçını sil.")
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "INSERT INTO hatirlatici (cihaz_id, zaman, metin) VALUES (?, ?, ?)",
                (cihaz_id, cozum.zaman.isoformat(timespec="seconds"), metin),
            )
            return _sozluk(int(cur.lastrowid), cozum.zaman, metin)

    def bekleyenler(self, cihaz_id: int | None, simdi: dt.datetime | None = None) -> list[dict]:
        simdi = simdi or dt.datetime.now()
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT id, zaman, metin FROM hatirlatici WHERE cihaz_id IS ? AND zaman > ? "
                "ORDER BY zaman",
                (cihaz_id, simdi.isoformat(timespec="seconds")),
            ).fetchall()
        return [_sozluk(r["id"], dt.datetime.fromisoformat(r["zaman"]), r["metin"]) for r in rows]

    def sil(self, cihaz_id: int | None, hid: int) -> bool:
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "DELETE FROM hatirlatici WHERE id = ? AND cihaz_id IS ?", (hid, cihaz_id)
            )
            return cur.rowcount > 0


def _sozluk(hid: int, zaman: dt.datetime, metin: str) -> dict:
    return {
        "id": hid,
        "zaman": zaman.isoformat(timespec="seconds"),
        "zaman_ms": int(zaman.timestamp() * 1000),
        "metin": metin,
    }
