"""Komut satırı: boruvideo "ilk 10 saniyeyi kes"  ya da sadece  boruvideo  (sohbet modu)."""

import sys

from . import __version__
from .assistant import YARDIM, handle


def main() -> int:
    if len(sys.argv) > 1:
        if sys.argv[1] in ("-h", "--help"):
            print(YARDIM)
            return 0
        if sys.argv[1] in ("-v", "--version"):
            print(f"BÖRÜ Video {__version__}")
            return 0
        print(handle(" ".join(sys.argv[1:])))
        return 0
    print(f"🎬 BÖRÜ Video {__version__} — komut yaz, çıkmak için: çık  (örnekler: yardım)")
    while True:
        try:
            metin = input("video> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if metin.lower() in ("çık", "cik", "exit", "q"):
            return 0
        if metin:
            print(handle(metin))


if __name__ == "__main__":
    sys.exit(main())
