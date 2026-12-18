"""🩺 Sistem kontrolü: BÖRÜ'nün buluta bağlı özelliklerini gerçek servislerle tek tek dener.

Her kontrol küçük ve kısa bir istektir (ör. "yalnızca tamam yaz", 32x32 tek renk görsel);
sonuç {"ok", "sure_ms", "ayrinti"} olarak döner. Kullanıcı sonucu kopyalayıp paylaşabilir;
içinde anahtar ya da kişisel veri bulunmaz.
"""

from __future__ import annotations

import base64
import struct
import time
import zlib
from collections.abc import Callable

KONTROLLER = ("sohbet", "web", "gorsel", "resim")


def kirmizi_png(boyut: int = 32) -> str:
    """Görsel model denemesi için tek renk (kırmızı) PNG, data URL olarak."""

    def parca(tur: bytes, veri: bytes) -> bytes:
        return (
            struct.pack(">I", len(veri))
            + tur
            + veri
            + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF)
        )

    satir = b"\x00" + b"\xdc\x14\x3c" * boyut
    ham = (
        b"\x89PNG\r\n\x1a\n"
        + parca(b"IHDR", struct.pack(">IIBBBBB", boyut, boyut, 8, 2, 0, 0, 0))
        + parca(b"IDAT", zlib.compress(satir * boyut))
        + parca(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(ham).decode("ascii")


def calistir(ad: str, denemeler: dict[str, Callable[[], tuple[bool, str]]]) -> dict:
    """Tek kontrolü çalıştırır; beklenmeyen hata da sonuç olarak döner (500 değil)."""
    bas = time.monotonic()
    try:
        ok, ayrinti = denemeler[ad]()
    except Exception as e:  # kontrol hiçbir zaman sayfayı bozmamalı
        ok, ayrinti = False, f"Hata: {type(e).__name__}: {str(e)[:160]}"
    return {
        "ad": ad,
        "ok": ok,
        "sure_ms": int((time.monotonic() - bas) * 1000),
        "ayrinti": ayrinti[:300],
    }
