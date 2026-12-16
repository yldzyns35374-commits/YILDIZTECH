"""Görüntüden metin (OCR) motorları.

BÖRÜ hiçbir OCR kütüphanesini zorunlu kılmaz. Termux'ta `pkg install tesseract`,
Linux'ta `apt install tesseract-ocr tesseract-ocr-tur` ile kurulan Tesseract varsa kullanılır.
Android'de ekran görüntüsü MediaProjection ile, yalnızca kullanıcının izniyle alınır (V6.4).
"""

import shutil
import subprocess
from pathlib import Path
from typing import Protocol

ZAMAN_ASIMI_SN = 30
AZAMI_DOSYA = 20 * 1024 * 1024
UZANTILAR = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


class OCRHatasi(Exception):
    pass


class OCRMotoru(Protocol):
    ad: str

    def oku(self, yol: Path) -> str: ...


class TesseractOCR:
    ad = "tesseract"

    def __init__(self, ikili: str = "tesseract", diller: str = "tur+eng"):
        self.ikili = ikili
        self.diller = diller

    def oku(self, yol: Path) -> str:
        yol = Path(yol)
        if yol.suffix.lower() not in UZANTILAR:
            raise OCRHatasi(f"Desteklenmeyen dosya türü: {yol.suffix or '-'}")
        if not yol.is_file():
            raise OCRHatasi("Görüntü dosyası bulunamadı.")
        if yol.stat().st_size > AZAMI_DOSYA:
            raise OCRHatasi("Görüntü çok büyük (en fazla 20 MB).")
        try:
            sonuc = subprocess.run(
                [self.ikili, str(yol), "stdout", "-l", self.diller],
                capture_output=True,
                text=True,
                timeout=ZAMAN_ASIMI_SN,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise OCRHatasi(f"Tesseract çalışmadı: {e}") from e
        if sonuc.returncode != 0:
            hata = (sonuc.stderr or "").strip().splitlines()[-1:] or ["bilinmeyen hata"]
            raise OCRHatasi(f"Tesseract hatası: {hata[0]}")
        return sonuc.stdout


def mevcut_motor() -> OCRMotoru | None:
    """Kurulu bir OCR motoru varsa onu döndürür, yoksa None."""
    if ikili := shutil.which("tesseract"):
        return TesseractOCR(ikili)
    return None
