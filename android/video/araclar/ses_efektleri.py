"""BÖRÜ Video'nun hazır ses efektlerini üretir (res/raw/*.wav).

Sesler tamamen burada sentezlenir (dışarıdan ses dosyası yok, lisans sorunu yok).
Çalıştırma: python3 android/video/araclar/ses_efektleri.py
"""

import math
import random
import struct
import wave
from pathlib import Path

ORNEK = 44100
HEDEF = Path(__file__).resolve().parent.parent / "src" / "main" / "res" / "raw"


def zarf(t: float, atak: float, sonum: float) -> float:
    """Hızlı yükselen, üstel sönen ses zarfı."""
    if t < atak:
        return t / atak
    return math.exp(-(t - atak) / sonum)


def ton(sure, frekanslar, atak=0.005, sonum=0.3, sweep=0.0):
    out = []
    for i in range(int(ORNEK * sure)):
        t = i / ORNEK
        f_kayma = 1 + sweep * t
        v = sum(a * math.sin(2 * math.pi * f * f_kayma * t) for f, a in frekanslar)
        out.append(v * zarf(t, atak, sonum))
    return out


def gurultu(sure, sonum, atak=0.002, tohum=1, suzgec=0.0):
    rnd = random.Random(tohum)
    out, onceki = [], 0.0
    for i in range(int(ORNEK * sure)):
        t = i / ORNEK
        g = rnd.uniform(-1, 1)
        onceki = suzgec * onceki + (1 - suzgec) * g
        out.append(onceki * zarf(t, atak, sonum))
    return out


def karistir(*parcalar):
    uzun = max(int(bas * ORNEK) + len(p) for bas, p in parcalar)
    out = [0.0] * uzun
    for bas, p in parcalar:
        b = int(bas * ORNEK)
        for i, v in enumerate(p):
            out[b + i] += v
    return out


def yaz(ad, ornekler, kazanc=0.8):
    tepe = max(1e-6, max(abs(x) for x in ornekler))
    HEDEF.mkdir(parents=True, exist_ok=True)
    with wave.open(str(HEDEF / f"{ad}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(ORNEK)
        w.writeframes(b"".join(struct.pack("<h", int(x / tepe * kazanc * 32767)) for x in ornekler))


def uret():
    yaz("ding", ton(1.2, [(1318.5, 1.0), (2637, 0.35), (3955, 0.12)], sonum=0.35))
    yaz("pop", [v * (1 - i / 4000) for i, v in enumerate(ton(0.12, [(600, 1.0)], sweep=-6, sonum=0.03))])
    whoosh = gurultu(0.7, 0.25, atak=0.3, tohum=3, suzgec=0.92)
    yaz("whoosh", whoosh, kazanc=0.7)
    yaz("bip", ton(0.18, [(1000, 1.0)], atak=0.003, sonum=0.5)[: int(0.18 * ORNEK)])
    davul = karistir((0, ton(0.5, [(60, 1.0), (90, 0.5)], sweep=-1.2, sonum=0.15)),
                     (0, gurultu(0.08, 0.02, tohum=5, suzgec=0.5)))
    yaz("davul", davul)
    alkis = karistir(*[(i * 0.045 + random.Random(i).uniform(0, 0.03), gurultu(0.12, 0.03, tohum=10 + i, suzgec=0.3))
                       for i in range(34)])
    yaz("alkis", [v * min(1, (len(alkis) - i) / 8000) for i, v in enumerate(alkis)], kazanc=0.7)
    yaz("zil", karistir((0, ton(1.4, [(880, 1), (2217, 0.5), (3520, 0.2)], sonum=0.5)),
                        (0.18, ton(1.2, [(1046.5, 0.8), (2637, 0.3)], sonum=0.45))))
    yaz("deklansor", karistir((0, gurultu(0.05, 0.012, tohum=7, suzgec=0.2)),
                              (0.09, gurultu(0.06, 0.015, tohum=8, suzgec=0.4))))
    boing = []
    for i in range(int(ORNEK * 0.8)):
        t = i / ORNEK
        f = 180 + 120 * math.sin(2 * math.pi * 9 * t) * math.exp(-4 * t)
        boing.append(math.sin(2 * math.pi * f * t) * zarf(t, 0.005, 0.3))
    yaz("boing", boing)
    notalar = [523.25, 659.25, 783.99, 1046.5]
    tada = karistir(*[(i * 0.09, ton(0.9 - i * 0.09 + 0.3, [(f, 1), (f * 2, 0.3)], sonum=0.35))
                      for i, f in enumerate(notalar)])
    yaz("tada", tada)


if __name__ == "__main__":
    uret()
