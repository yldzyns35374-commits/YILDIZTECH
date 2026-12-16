"""Zaman tabanlı tek kullanımlık kod (TOTP, RFC 6238), yalnızca standart kütüphaneyle.

Google Authenticator, Aegis, Microsoft Authenticator gibi uygulamalarla uyumludur:
30 saniyelik adım, 6 hane, HMAC-SHA1.
"""

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

ADIM_SN = 30
HANE = 6


def gizli_anahtar_uret() -> str:
    """160 bit rastgele anahtar, Base32 (uygulamaya elle girilebilir)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii")


def _anahtar_cozumle(gizli: str) -> bytes:
    temiz = gizli.replace(" ", "").upper()
    return base64.b32decode(temiz + "=" * (-len(temiz) % 8))


def hotp(gizli: str, sayac: int, hane: int = HANE) -> str:
    """RFC 4226: sayaç tabanlı kod."""
    mac = hmac.new(_anahtar_cozumle(gizli), struct.pack(">Q", sayac), hashlib.sha1).digest()
    ofset = mac[-1] & 0x0F
    deger = struct.unpack(">I", mac[ofset : ofset + 4])[0] & 0x7FFFFFFF
    return str(deger % 10**hane).zfill(hane)


def sayac(zaman: float | None = None) -> int:
    return int((time.time() if zaman is None else zaman) // ADIM_SN)


def kod(gizli: str, zaman: float | None = None) -> str:
    return hotp(gizli, sayac(zaman))


def dogrula(
    gizli: str,
    girilen: str,
    zaman: float | None = None,
    pencere: int = 1,
    son_sayac: int | None = None,
) -> int | None:
    """Kod geçerliyse kullanılan sayacı döndürür, değilse None.

    pencere=1: saat farkı için bir önceki ve bir sonraki 30 sn de kabul edilir.
    son_sayac: daha önce kullanılan kod (veya daha eskisi) tekrar kabul edilmez.
    """
    girilen = (girilen or "").replace(" ", "")
    if len(girilen) != HANE or not girilen.isdigit():
        return None
    simdi = sayac(zaman)
    for s in range(simdi - pencere, simdi + pencere + 1):
        if son_sayac is not None and s <= son_sayac:
            continue
        if hmac.compare_digest(hotp(gizli, s), girilen):
            return s
    return None


def kurulum_adresi(gizli: str, hesap: str = "sahip", yayinci: str = "BÖRÜ") -> str:
    """Doğrulayıcı uygulamanın QR koduna dönüştürülecek otpauth:// adresi."""
    etiket = quote(f"{yayinci}:{hesap}")
    return (
        f"otpauth://totp/{etiket}?secret={gizli}&issuer={quote(yayinci)}"
        f"&algorithm=SHA1&digits={HANE}&period={ADIM_SN}"
    )
