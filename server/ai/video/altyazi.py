"""İnternetsiz otomatik altyazı: whisper.cpp ile konuşmayı yazıya çevirir, videoya basar."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import engine
from .engine import MotorHatasi

WHISPER_KLASOR = Path(os.environ.get("BORU_WHISPER_KLASOR", Path.home() / ".boru_whisper"))


def _whisper_cli() -> Path | None:
    for aday in (
        os.environ.get("BORU_WHISPER_CLI", ""),
        str(WHISPER_KLASOR / "build" / "bin" / "whisper-cli"),
        shutil.which("whisper-cli") or "",
    ):
        if aday and Path(aday).exists():
            return Path(aday)
    return None


def _model() -> Path | None:
    if os.environ.get("BORU_WHISPER_MODEL") and Path(os.environ["BORU_WHISPER_MODEL"]).exists():
        return Path(os.environ["BORU_WHISPER_MODEL"])
    for ad in ("ggml-small.bin", "ggml-base.bin", "ggml-tiny.bin"):  # en iyisi önce
        yol = WHISPER_KLASOR / "models" / ad
        if yol.exists():
            return yol
    return None


def hazir_mi() -> bool:
    return _whisper_cli() is not None and _model() is not None


KURULUM_MESAJI = (
    "Altyazı motoru henüz kurulu değil. Kurmak için (bir kez, ~10 dk, ~200 MB):\n"
    "bash ~/boru_video/whisper_kur.sh"
)


def yaziya_cevir(dosya: str | Path, dil: str = "tr") -> Path:
    """Videodaki konuşmayı .srt altyazı dosyasına çevirir."""
    dosya = Path(dosya)
    cli, model = _whisper_cli(), _model()
    if cli is None or model is None:
        raise MotorHatasi(KURULUM_MESAJI)
    if not engine.bilgi(dosya)["ses_var"]:
        raise MotorHatasi("Bu videoda ses yok, altyazı çıkarılamaz.")
    gecici = Path(tempfile.mkdtemp(prefix="boru_altyazi_"))
    wav = gecici / "ses.wav"
    engine._calistir(
        [
            engine.ffmpeg_yolu(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(dosya),
            "-vn",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(wav),
        ]
    )
    cikis_oneki = gecici / "altyazi"
    is_parcacigi = str(max(1, min(8, os.cpu_count() or 4)))
    sonuc = subprocess.run(
        [
            str(cli),
            "-m",
            str(model),
            "-f",
            str(wav),
            "-l",
            dil,
            "-t",
            is_parcacigi,
            "-osrt",
            "-of",
            str(cikis_oneki),
            "-ml",
            "42",
            "-sow",
            "-np",
        ],
        capture_output=True,
        text=True,
    )
    srt = cikis_oneki.with_suffix(".srt")
    if sonuc.returncode != 0 or not srt.exists():
        raise MotorHatasi(
            "Konuşma yazıya çevrilemedi:\n" + "\n".join(sonuc.stderr.strip().splitlines()[-4:])
        )
    if not srt.read_text(encoding="utf-8", errors="ignore").strip():
        raise MotorHatasi("Videoda anlaşılır konuşma bulamadım.")
    return srt


def altyazi_bas(dosya: str | Path, srt: str | Path) -> Path:
    """Altyazıyı videonun üzerine kalıcı olarak yazar."""
    dosya, srt = Path(dosya), Path(srt)
    b = engine.bilgi(dosya)
    boyut = 14 if b["yukseklik"] > b["genislik"] else 18  # dikey videoda biraz küçük
    stil = (
        f"FontName=Roboto,FontSize={boyut},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        f"BorderStyle=1,Outline=2,Shadow=0,MarginV=40"
    )

    def kacir(yol: str) -> str:
        return yol.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")

    filtre = f"subtitles='{kacir(str(srt))}':force_style='{stil}'"
    for font_klasoru in ("/system/fonts", "/usr/share/fonts"):
        if Path(font_klasoru).is_dir():
            filtre += f":fontsdir='{font_klasoru}'"
            break
    cikti = engine._cikti_yolu(dosya, "altyazili")
    komut = [
        *engine._bas(dosya),
        "-i",
        str(dosya),
        "-vf",
        filtre,
        *engine.video_kodlayici(),
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    engine._bitir(komut, "altyazi_bas", [dosya, srt], cikti)
    # .srt dosyasını da videonun yanına koy (başka uygulamalarda kullanmak için)
    shutil.copy(srt, cikti.with_suffix(".srt"))
    return cikti


def altyazi_ekle(dosya: str | Path, dil: str = "tr") -> Path:
    return altyazi_bas(dosya, yaziya_cevir(dosya, dil))
