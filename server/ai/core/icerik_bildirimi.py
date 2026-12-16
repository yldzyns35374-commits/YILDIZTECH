"""Yapay zekâ cevabını bildirme ("Bu cevabı bildir").

Google Play'in yapay zekâ içerik kuralı, kullanıcının uygunsuz bir cevabı uygulamadan
çıkmadan geliştiriciye bildirebilmesini ister. Bildirim önce telefonda kaydedilir; bir
bildirim formu tanımlıysa (BORU_BILDIRIM_FORMU) yalnızca kullanıcı bildir dediğinde,
maskelenmiş olarak oraya da gönderilir. Başka hiçbir veri otomatik gönderilmez.

BORU_BILDIRIM_FORMU biçimi (Google Formlar):
    https://docs.google.com/forms/d/e/<kimlik>/formResponse|entry.<cevap>|entry.<neden>|entry.<soru>
"""

import logging
import os
import sqlite3
import threading
import urllib.parse
import urllib.request
from contextlib import closing
from pathlib import Path

from server.ai.core import config
from server.ai.vision.metin import maskele

NEDENLER = {
    "yanlis": "Yanlış bilgi",
    "uygunsuz": "Uygunsuz ya da rahatsız edici",
    "tehlikeli": "Tehlikeli ya da zararlı",
    "diger": "Diğer",
}
AZAMI_METIN = 4000
ILETIM_ZAMAN_ASIMI = 8.0
IZINLI_FORM_SUNUCULARI = ("docs.google.com",)

log = logging.getLogger(__name__)


def form_ayari(deger: str | None = None) -> tuple[str, str, str, str] | None:
    """(url, cevap alanı, neden alanı, soru alanı) ya da geçersizse None."""
    deger = (deger if deger is not None else config_formu()).strip()
    parcalar = [p.strip() for p in deger.split("|")]
    if len(parcalar) != 4 or not all(parcalar):
        return None
    url = urllib.parse.urlparse(parcalar[0])
    if url.scheme != "https" or url.hostname not in IZINLI_FORM_SUNUCULARI:
        return None
    if not all(p.startswith("entry.") for p in parcalar[1:]):
        return None
    return parcalar[0], parcalar[1], parcalar[2], parcalar[3]


def config_formu() -> str:
    return os.environ.get("BORU_BILDIRIM_FORMU", "")


class BildirimDeposu:
    def __init__(self, yol: Path | None = None):
        self.yol = yol or config.data_path("memory", "bildirimler.db")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._baglan()) as c, c:
            c.execute("""CREATE TABLE IF NOT EXISTS bildirim (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    neden TEXT NOT NULL,
                    cevap TEXT NOT NULL,
                    soru TEXT NOT NULL DEFAULT '',
                    aciklama TEXT NOT NULL DEFAULT '',
                    iletildi INTEGER NOT NULL DEFAULT 0
                )""")

    def _baglan(self):
        c = sqlite3.connect(self.yol)
        c.row_factory = sqlite3.Row
        return c

    def ekle(self, neden: str, cevap: str, soru: str = "", aciklama: str = "") -> int:
        if neden not in NEDENLER:
            raise ValueError("Geçersiz bildirim nedeni")
        cevap = (cevap or "").strip()[:AZAMI_METIN]
        if not cevap:
            raise ValueError("Bildirilecek cevap boş")
        # Kişisel veri (IBAN, kart, doğrulama kodu) bildirime hiç girmez
        soru = maskele((soru or "").strip()[:AZAMI_METIN])[0]
        aciklama = maskele((aciklama or "").strip()[:AZAMI_METIN])[0]
        cevap = maskele(cevap)[0]
        with closing(self._baglan()) as c, c:
            cur = c.execute(
                "INSERT INTO bildirim (neden, cevap, soru, aciklama) VALUES (?, ?, ?, ?)",
                (neden, cevap, soru, aciklama),
            )
            return int(cur.lastrowid)

    def kayit(self, bildirim_id: int) -> dict | None:
        with closing(self._baglan()) as c:
            row = c.execute("SELECT * FROM bildirim WHERE id = ?", (bildirim_id,)).fetchone()
        return dict(row) if row else None

    def liste(self, son: int = 50) -> list[dict]:
        with closing(self._baglan()) as c:
            rows = c.execute(
                "SELECT * FROM bildirim ORDER BY id DESC LIMIT ?", (max(1, son),)
            ).fetchall()
        return [dict(r) for r in rows]

    def iletildi_isaretle(self, bildirim_id: int) -> None:
        with closing(self._baglan()) as c, c:
            c.execute("UPDATE bildirim SET iletildi = 1 WHERE id = ?", (bildirim_id,))


def ilet(kayit: dict, ayar: tuple[str, str, str, str] | None) -> bool:
    """Bildirimi geliştiricinin formuna gönderir. Form yoksa ya da ağ yoksa False."""
    if ayar is None:
        return False
    url, alan_cevap, alan_neden, alan_soru = ayar
    neden = NEDENLER.get(kayit["neden"], kayit["neden"])
    if kayit.get("aciklama"):
        neden = f"{neden}: {kayit['aciklama']}"
    govde = urllib.parse.urlencode(
        {alan_cevap: kayit["cevap"], alan_neden: neden, alan_soru: kayit.get("soru", "")}
    ).encode()
    istek = urllib.request.Request(url, data=govde, method="POST")
    istek.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(istek, timeout=ILETIM_ZAMAN_ASIMI) as yanit:
            return 200 <= yanit.status < 400
    except (OSError, ValueError):
        log.info("Bildirim iletilemedi; telefonda kayıtlı kaldı")
        return False


def bildir(
    depo: BildirimDeposu,
    neden: str,
    cevap: str,
    soru: str = "",
    aciklama: str = "",
    arka_planda: bool = True,
) -> tuple[int, bool]:
    """Kaydeder ve (form varsa) iletir. (kayıt no, iletilecek mi) döndürür."""
    bildirim_id = depo.ekle(neden, cevap, soru, aciklama)
    ayar = form_ayari()
    if ayar is None:
        return bildirim_id, False

    def gonder():
        kayit = depo.kayit(bildirim_id)
        if kayit and ilet(kayit, ayar):
            depo.iletildi_isaretle(bildirim_id)

    if arka_planda:
        threading.Thread(target=gonder, name="boru-bildirim", daemon=True).start()
    else:
        gonder()
    return bildirim_id, True
