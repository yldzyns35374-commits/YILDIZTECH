"""libsodium "sealed box" (crypto_box_seal) şifrelemesinin saf Python hâli.

GitHub, depo sırlarını (Actions secrets) yalnızca deponun açık anahtarıyla bu yöntemle
şifrelenmiş olarak kabul eder. Telefonda (Chaquopy) yerel kütüphane gerektirmemek için
X25519 (RFC 7748), HSalsa20/XSalsa20 ve Poly1305 (RFC 8439) burada yazılmıştır.
Yalnızca şifreleme yapılır (çözme gerekmez); doğruluğu testlerde PyNaCl ile çözülerek denetlenir.

crypto_box_seal(m, pk):
    esk, epk = yeni X25519 anahtar çifti
    nonce   = BLAKE2b-192(epk || pk)
    k       = HSalsa20(X25519(esk, pk), 0^16)
    çıktı   = epk || XSalsa20-Poly1305(k, nonce, m)      (MAC 16 bayt, şifreli metnin önünde)
"""

from __future__ import annotations

import hashlib
import os
import struct

_P = 2**255 - 19
_A24 = 121665


def _x25519(k: bytes, u: bytes) -> bytes:
    """RFC 7748 X25519 skaler çarpımı (Montgomery merdiveni)."""
    kb = bytearray(k)
    kb[0] &= 248
    kb[31] &= 127
    kb[31] |= 64
    skaler = int.from_bytes(kb, "little")
    x1 = int.from_bytes(u, "little") & ((1 << 255) - 1)
    x2, z2, x3, z3, takas = 1, 0, x1, 1, 0
    for t in range(254, -1, -1):
        bit = (skaler >> t) & 1
        takas ^= bit
        if takas:
            x2, x3, z2, z3 = x3, x2, z3, z2
        takas = bit
        a, b = (x2 + z2) % _P, (x2 - z2) % _P
        aa, bb = a * a % _P, b * b % _P
        e = (aa - bb) % _P
        c, d = (x3 + z3) % _P, (x3 - z3) % _P
        da, cb = d * a % _P, c * b % _P
        x3 = (da + cb) ** 2 % _P
        z3 = x1 * (da - cb) ** 2 % _P
        x2 = aa * bb % _P
        z2 = e * (aa + _A24 * e) % _P
    if takas:
        x2, z2 = x3, z3
    return (x2 * pow(z2, _P - 2, _P) % _P).to_bytes(32, "little")


def acik_anahtar(gizli: bytes) -> bytes:
    return _x25519(gizli, (9).to_bytes(32, "little"))


def _dondur(v: int, c: int) -> int:
    return ((v << c) & 0xFFFFFFFF) | (v >> (32 - c))


def _salsa_tur(x: list[int]) -> None:
    def ceyrek(a, b, c, d):
        x[b] ^= _dondur((x[a] + x[d]) & 0xFFFFFFFF, 7)
        x[c] ^= _dondur((x[b] + x[a]) & 0xFFFFFFFF, 9)
        x[d] ^= _dondur((x[c] + x[b]) & 0xFFFFFFFF, 13)
        x[a] ^= _dondur((x[d] + x[c]) & 0xFFFFFFFF, 18)

    for _ in range(10):
        ceyrek(0, 4, 8, 12)
        ceyrek(5, 9, 13, 1)
        ceyrek(10, 14, 2, 6)
        ceyrek(15, 3, 7, 11)
        ceyrek(0, 1, 2, 3)
        ceyrek(5, 6, 7, 4)
        ceyrek(10, 11, 8, 9)
        ceyrek(15, 12, 13, 14)


_SABIT = struct.unpack("<4I", b"expand 32-byte k")


def _durum(anahtar: bytes, girdi16: bytes) -> list[int]:
    k = struct.unpack("<8I", anahtar)
    n = struct.unpack("<4I", girdi16)
    return [_SABIT[0], *k[:4], _SABIT[1], *n, _SABIT[2], *k[4:], _SABIT[3]]


def _hsalsa20(anahtar: bytes, girdi16: bytes) -> bytes:
    x = _durum(anahtar, girdi16)
    _salsa_tur(x)
    return struct.pack("<8I", *(x[i] for i in (0, 5, 10, 15, 6, 7, 8, 9)))


def _salsa20_akis(anahtar: bytes, nonce8: bytes, uzunluk: int) -> bytes:
    cikti = bytearray()
    sayac = 0
    while len(cikti) < uzunluk:
        ilk = _durum(anahtar, nonce8 + struct.pack("<Q", sayac))
        x = list(ilk)
        _salsa_tur(x)
        cikti += struct.pack("<16I", *((x[i] + ilk[i]) & 0xFFFFFFFF for i in range(16)))
        sayac += 1
    return bytes(cikti[:uzunluk])


def _poly1305(anahtar: bytes, mesaj: bytes) -> bytes:
    r = int.from_bytes(anahtar[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(anahtar[16:], "little")
    p = (1 << 130) - 5
    acc = 0
    for i in range(0, len(mesaj), 16):
        parca = mesaj[i : i + 16] + b"\x01"
        acc = (acc + int.from_bytes(parca, "little")) * r % p
    return ((acc + s) & ((1 << 128) - 1)).to_bytes(16, "little")


def _secretbox(mesaj: bytes, nonce24: bytes, anahtar: bytes) -> bytes:
    """crypto_secretbox (XSalsa20-Poly1305): MAC(16) || şifreli metin."""
    alt = _hsalsa20(anahtar, nonce24[:16])
    akis = _salsa20_akis(alt, nonce24[16:], 32 + len(mesaj))
    sifreli = bytes(a ^ b for a, b in zip(mesaj, akis[32:], strict=True))
    return _poly1305(akis[:32], sifreli) + sifreli


def muhurle(mesaj: bytes, alici_acik: bytes, _gecici: bytes | None = None) -> bytes:
    """crypto_box_seal: yalnız alıcının gizli anahtarıyla açılabilen şifreli paket."""
    if len(alici_acik) != 32:
        raise ValueError("açık anahtar 32 bayt olmalı")
    esk = _gecici or os.urandom(32)
    epk = acik_anahtar(esk)
    nonce = hashlib.blake2b(epk + alici_acik, digest_size=24).digest()
    ortak = _x25519(esk, alici_acik)
    if ortak == bytes(32):
        raise ValueError("geçersiz açık anahtar")
    k = _hsalsa20(ortak, bytes(16))
    return epk + _secretbox(mesaj, nonce, k)
