"""FFmpeg tabanlı video motoru.

Kurallar:
- Orijinal dosyaya asla dokunulmaz; her sonuç çıktı klasörüne yeni dosya olarak yazılır.
- Her işlem kayıt dosyasına (islemler.jsonl) yazılır.
"""

from __future__ import annotations

import contextlib
import datetime as _dt
import functools
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def _ana_klasor() -> Path:
    if os.environ.get("BORU_VIDEO_KLASOR"):
        return Path(os.environ["BORU_VIDEO_KLASOR"])
    paylasimli = Path.home() / "storage" / "shared"
    if paylasimli.exists():  # Termux: galeride görünsün diye Movies altına yaz
        return paylasimli / "Movies" / "BORU_Video"
    return Path.home() / "BORU_Video"


ANA_KLASOR = _ana_klasor()
CIKTI_KLASORU = ANA_KLASOR / "ciktilar"
KAYIT_DOSYASI = ANA_KLASOR / "islemler.jsonl"

FONT_ADAYLARI = [
    os.environ.get("BORU_VIDEO_FONT", ""),
    "/system/fonts/Roboto-Regular.ttf",
    "/system/fonts/NotoSans-Regular.ttf",
    "/system/fonts/DroidSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]


def ffmpeg_yolu() -> str:
    """FFmpeg programı: BORU_FFMPEG (Android uygulaması) ya da PATH'teki ffmpeg."""
    return os.environ.get("BORU_FFMPEG") or "ffmpeg"


def ffprobe_yolu() -> str | None:
    yol = os.environ.get("BORU_FFPROBE") or shutil.which("ffprobe")
    return yol if yol and (Path(yol).exists() or shutil.which(yol)) else None


class MotorHatasi(Exception):
    """Kullanıcıya gösterilebilecek, Türkçe açıklamalı hata."""


# ------------------------------------------------------------------ yardımcılar


def ffmpeg_var_mi() -> bool:
    yol = ffmpeg_yolu()
    return Path(yol).exists() or shutil.which(yol) is not None


def _calistir(komut: list[str]) -> None:
    try:
        sonuc = subprocess.run(komut, capture_output=True, text=True)
    except FileNotFoundError as e:
        raise MotorHatasi("FFmpeg bulunamadı. Kurulum için: pkg install ffmpeg") from e
    if sonuc.returncode != 0:
        son_satirlar = "\n".join(sonuc.stderr.strip().splitlines()[-6:])
        raise MotorHatasi(f"FFmpeg işlemi başarısız oldu:\n{son_satirlar}")


@functools.lru_cache(maxsize=1)
def video_kodlayici() -> list[str]:
    """Cihazda bulunan en uygun H.264 kodlayıcısını seçer."""
    try:
        cikti = subprocess.run(
            [ffmpeg_yolu(), "-hide_banner", "-encoders"], capture_output=True, text=True
        ).stdout
    except FileNotFoundError:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"]
    if "libx264" in cikti:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"]
    if "h264_mediacodec" in cikti:
        return ["-c:v", "h264_mediacodec", "-b:v", "6M"]
    return ["-c:v", "mpeg4", "-q:v", "4"]


SES_KODLAYICI = ["-c:a", "aac", "-b:a", "160k"]


def bilgi(dosya: str | Path) -> dict:
    """Süre, çözünürlük ve ses olup olmadığını döndürür."""
    dosya = Path(dosya)
    if not dosya.exists():
        raise MotorHatasi(f"Dosya bulunamadı: {dosya}")
    probe = ffprobe_yolu()
    if probe is None:
        return _bilgi_ffmpeg_ile(dosya)
    try:
        cikti = subprocess.run(
            [
                probe,
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=codec_type,width,height",
                "-of",
                "json",
                str(dosya),
            ],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return _bilgi_ffmpeg_ile(dosya)
    if cikti.returncode != 0:
        raise MotorHatasi(f"Dosya okunamadı, video olmayabilir: {dosya.name}")
    veri = json.loads(cikti.stdout or "{}")
    akislar = veri.get("streams", [])
    video = next((a for a in akislar if a.get("codec_type") == "video"), None)
    if video is None:
        raise MotorHatasi(f"Bu dosyada görüntü yok: {dosya.name}")
    return {
        "sure": float(veri.get("format", {}).get("duration") or 0),
        "genislik": int(video.get("width") or 0),
        "yukseklik": int(video.get("height") or 0),
        "ses_var": any(a.get("codec_type") == "audio" for a in akislar),
    }


def _bilgi_ffmpeg_ile(dosya: Path) -> dict:
    """ffprobe olmayan cihazlarda bilgiyi `ffmpeg -i` çıktısından okur."""
    try:
        cikti = subprocess.run(
            [ffmpeg_yolu(), "-hide_banner", "-i", str(dosya)], capture_output=True, text=True
        ).stderr
    except FileNotFoundError as e:
        raise MotorHatasi("FFmpeg bulunamadı. Kurulum için: pkg install ffmpeg") from e
    sure_m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", cikti)
    video_m = re.search(r"Stream #.*?Video:.*?(\d{2,5})x(\d{2,5})", cikti)
    if video_m is None:
        if "Invalid data" in cikti or "No such file" in cikti:
            raise MotorHatasi(f"Dosya okunamadı, video olmayabilir: {dosya.name}")
        raise MotorHatasi(f"Bu dosyada görüntü yok: {dosya.name}")
    sure = 0.0
    if sure_m:
        sure = int(sure_m.group(1)) * 3600 + int(sure_m.group(2)) * 60 + float(sure_m.group(3))
    return {
        "sure": sure,
        "genislik": int(video_m.group(1)),
        "yukseklik": int(video_m.group(2)),
        "ses_var": bool(re.search(r"Stream #.*?Audio:", cikti)),
    }


def _cikti_yolu(kaynak: Path, ek: str) -> Path:
    CIKTI_KLASORU.mkdir(parents=True, exist_ok=True)
    zaman = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    ad = kaynak.stem
    # Önceki BÖRÜ eklerini temizle ki ad uzayıp gitmesin
    if "__" in ad:
        ad = ad.split("__")[0]
    yol = CIKTI_KLASORU / f"{ad}__{ek}_{zaman}.mp4"
    sayac = 2
    while yol.exists():
        yol = CIKTI_KLASORU / f"{ad}__{ek}_{zaman}_{sayac}.mp4"
        sayac += 1
    return yol


def _kaydet(islem: str, girdiler: list[Path], cikti: Path, ayrinti: dict | None = None) -> None:
    ANA_KLASOR.mkdir(parents=True, exist_ok=True)
    satir = {
        "zaman": _dt.datetime.now().isoformat(timespec="seconds"),
        "islem": islem,
        "girdiler": [str(g) for g in girdiler],
        "cikti": str(cikti),
        "ayrinti": ayrinti or {},
    }
    with open(KAYIT_DOSYASI, "a", encoding="utf-8") as f:
        f.write(json.dumps(satir, ensure_ascii=False) + "\n")


def _bitir(
    komut: list[str], islem: str, girdiler: list[Path], cikti: Path, ayrinti: dict | None = None
) -> Path:
    _calistir(komut)
    if not cikti.exists() or cikti.stat().st_size == 0:
        raise MotorHatasi("İşlem bitti ama çıktı dosyası oluşmadı.")
    _kaydet(islem, girdiler, cikti, ayrinti)
    if shutil.which("termux-media-scan"):  # galeride hemen görünsün
        subprocess.run(["termux-media-scan", str(cikti)], capture_output=True)
    return cikti


def _bas(dosya: Path) -> list[str]:
    return [ffmpeg_yolu(), "-hide_banner", "-loglevel", "error", "-y"]


# ------------------------------------------------------------------ kesme


def aralik_tut(dosya: str | Path, bas: float, son: float) -> Path:
    """[bas, son] saniyeleri arasını alır, gerisini atar."""
    dosya = Path(dosya)
    b = bilgi(dosya)
    son = min(son, b["sure"]) if b["sure"] else son
    if bas < 0 or son <= bas:
        raise MotorHatasi("Geçersiz zaman aralığı.")
    cikti = _cikti_yolu(dosya, "kesit")
    komut = [
        *_bas(dosya),
        "-ss",
        f"{bas:.3f}",
        "-i",
        str(dosya),
        "-t",
        f"{son - bas:.3f}",
        *video_kodlayici(),
        *SES_KODLAYICI,
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    return _bitir(komut, "aralik_tut", [dosya], cikti, {"bas": bas, "son": son})


def aralik_sil(dosya: str | Path, bas: float, son: float) -> Path:
    """[bas, son] arasını çıkarır, kalan iki parçayı birleştirir."""
    dosya = Path(dosya)
    b = bilgi(dosya)
    sure = b["sure"]
    son = min(son, sure)
    if bas <= 0:
        return aralik_tut(dosya, son, sure)
    if son >= sure:
        return aralik_tut(dosya, 0, bas)
    if son <= bas:
        raise MotorHatasi("Geçersiz zaman aralığı.")
    v = (
        f"[0:v]trim=end={bas:.3f},setpts=PTS-STARTPTS[v0];"
        f"[0:v]trim=start={son:.3f},setpts=PTS-STARTPTS[v1];"
    )
    if b["ses_var"]:
        filtre = v + (
            f"[0:a]atrim=end={bas:.3f},asetpts=PTS-STARTPTS[a0];"
            f"[0:a]atrim=start={son:.3f},asetpts=PTS-STARTPTS[a1];"
            "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
        )
        esle = ["-map", "[v]", "-map", "[a]", *SES_KODLAYICI]
    else:
        filtre = v + "[v0][v1]concat=n=2:v=1:a=0[v]"
        esle = ["-map", "[v]"]
    cikti = _cikti_yolu(dosya, "kesildi")
    komut = [
        *_bas(dosya),
        "-i",
        str(dosya),
        "-filter_complex",
        filtre,
        *esle,
        *video_kodlayici(),
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    return _bitir(komut, "aralik_sil", [dosya], cikti, {"bas": bas, "son": son})


def bastan_sil(dosya, sure: float) -> Path:
    b = bilgi(dosya)
    if sure >= b["sure"]:
        raise MotorHatasi(
            f"Video zaten {b['sure']:.1f} saniye; {sure:g} saniye silinirse hiçbir şey kalmaz."
        )
    return aralik_tut(dosya, sure, b["sure"])


def bastan_tut(dosya, sure: float) -> Path:
    return aralik_tut(dosya, 0, sure)


def sondan_sil(dosya, sure: float) -> Path:
    b = bilgi(dosya)
    if sure >= b["sure"]:
        raise MotorHatasi(
            f"Video zaten {b['sure']:.1f} saniye; {sure:g} saniye silinirse hiçbir şey kalmaz."
        )
    return aralik_tut(dosya, 0, b["sure"] - sure)


def sondan_tut(dosya, sure: float) -> Path:
    b = bilgi(dosya)
    return aralik_tut(dosya, max(0.0, b["sure"] - sure), b["sure"])


# ------------------------------------------------------------------ hız


def _atempo_zinciri(kat: float) -> str:
    """atempo 0.5–2 aralığında çalışır; dışındaki değerler zincirlenir."""
    parcalar = []
    while kat > 2.0:
        parcalar.append("atempo=2.0")
        kat /= 2.0
    while kat < 0.5:
        parcalar.append("atempo=0.5")
        kat /= 0.5
    parcalar.append(f"atempo={kat:.4f}")
    return ",".join(parcalar)


def hiz(dosya: str | Path, kat: float) -> Path:
    """Videoyu kat kadar hızlandırır (kat<1 ise yavaşlatır)."""
    dosya = Path(dosya)
    if not 0.1 <= kat <= 10:
        raise MotorHatasi("Hız 0,1x ile 10x arasında olmalı.")
    b = bilgi(dosya)
    cikti = _cikti_yolu(dosya, f"hiz{kat:g}x".replace(".", "_"))
    komut = [*_bas(dosya), "-i", str(dosya), "-filter:v", f"setpts=PTS/{kat:.4f}"]
    if b["ses_var"]:
        komut += ["-filter:a", _atempo_zinciri(kat), *SES_KODLAYICI]
    komut += [*video_kodlayici(), "-movflags", "+faststart", str(cikti)]
    return _bitir(komut, "hiz", [dosya], cikti, {"kat": kat})


def bolum_hiz(dosya: str | Path, bas: float, son: float, kat: float) -> Path:
    """Sadece [bas, son] arasının hızını değiştirir, gerisi normal kalır."""
    dosya = Path(dosya)
    if not 0.1 <= kat <= 10:
        raise MotorHatasi("Hız 0,1x ile 10x arasında olmalı.")
    b = bilgi(dosya)
    son = min(son, b["sure"])
    if bas < 0 or son <= bas:
        raise MotorHatasi("Geçersiz zaman aralığı.")
    parcalar = []  # (başlangıç, bitiş, hız)
    if bas > 0.05:
        parcalar.append((0.0, bas, 1.0))
    parcalar.append((bas, son, kat))
    if b["sure"] - son > 0.05:
        parcalar.append((son, b["sure"], 1.0))
    filtre, etiketler = [], []
    for i, (p_bas, p_son, p_kat) in enumerate(parcalar):
        filtre.append(
            f"[0:v]trim=start={p_bas:.3f}:end={p_son:.3f},setpts=(PTS-STARTPTS)/{p_kat:.4f}[v{i}]"
        )
        if b["ses_var"]:
            filtre.append(
                f"[0:a]atrim=start={p_bas:.3f}:end={p_son:.3f},asetpts=PTS-STARTPTS,"
                f"{_atempo_zinciri(p_kat)}[a{i}]"
            )
            etiketler.append(f"[v{i}][a{i}]")
        else:
            etiketler.append(f"[v{i}]")
    a = 1 if b["ses_var"] else 0
    filtre.append(
        "".join(etiketler) + f"concat=n={len(parcalar)}:v=1:a={a}[v]" + ("[a]" if a else "")
    )
    esle = ["-map", "[v]"] + (["-map", "[a]", *SES_KODLAYICI] if a else [])
    cikti = _cikti_yolu(dosya, f"bolumhiz{kat:g}x".replace(".", "_"))
    komut = [
        *_bas(dosya),
        "-i",
        str(dosya),
        "-filter_complex",
        ";".join(filtre),
        *esle,
        *video_kodlayici(),
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    return _bitir(komut, "bolum_hiz", [dosya], cikti, {"bas": bas, "son": son, "kat": kat})


# ------------------------------------------------------------------ sessiz kısımlar


def sessizlikleri_bul(
    dosya: str | Path, esik_db: float = -35.0, en_az: float = 0.7
) -> list[tuple[float, float]]:
    """Sessiz aralıkları [(başlangıç, bitiş), ...] olarak döndürür."""
    dosya = Path(dosya)
    b = bilgi(dosya)
    if not b["ses_var"]:
        raise MotorHatasi("Bu videoda ses yok, sessiz kısım aranamaz.")
    sonuc = subprocess.run(
        [
            ffmpeg_yolu(),
            "-hide_banner",
            "-nostats",
            "-i",
            str(dosya),
            "-af",
            f"silencedetect=noise={esik_db}dB:d={en_az}",
            "-vn",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    araliklar, bas = [], None
    for satir in sonuc.stderr.splitlines():
        if "silence_start:" in satir:
            bas = max(0.0, float(satir.split("silence_start:")[1].split()[0]))
        elif "silence_end:" in satir and bas is not None:
            araliklar.append((bas, float(satir.split("silence_end:")[1].split()[0])))
            bas = None
    if bas is not None:  # video sessizlikle bitiyor
        araliklar.append((bas, b["sure"]))
    return araliklar


def sessizleri_sil(
    dosya: str | Path, esik_db: float = -35.0, en_az: float = 0.7, pay: float = 0.15
) -> tuple[Path, float]:
    """Sessiz kısımları çıkarır. (çıktı, kazanılan saniye) döner."""
    dosya = Path(dosya)
    b = bilgi(dosya)
    araliklar = [
        (s + pay, e - pay) for s, e in sessizlikleri_bul(dosya, esik_db, en_az) if e - s > 2 * pay
    ]
    if not araliklar:
        raise MotorHatasi("Videoda silinecek sessiz kısım bulamadım.")
    silinen = sum(e - s for s, e in araliklar)
    if b["sure"] - silinen < 0.5:
        raise MotorHatasi("Videonun neredeyse tamamı sessiz; silinirse geriye bir şey kalmaz.")
    kosul = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in araliklar)
    vf = f"select='not({kosul})',setpts=N/FRAME_RATE/TB"
    af = f"aselect='not({kosul})',asetpts=N/SR/TB"
    cikti = _cikti_yolu(dosya, "bosluksuz")
    komut = [
        *_bas(dosya),
        "-i",
        str(dosya),
        "-filter_complex",
        f"[0:v]{vf}[v];[0:a]{af}[a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        *video_kodlayici(),
        *SES_KODLAYICI,
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    _bitir(
        komut,
        "sessizleri_sil",
        [dosya],
        cikti,
        {"aralik_sayisi": len(araliklar), "silinen_sn": round(silinen, 2)},
    )
    return cikti, silinen


# ------------------------------------------------------------------ birleştirme


def birlestir(dosyalar: list[str | Path]) -> Path:
    """Videoları sırayla birleştirir; hepsini ilk videonun boyutuna getirir."""
    yollar = [Path(d) for d in dosyalar]
    if len(yollar) < 2:
        raise MotorHatasi("Birleştirmek için en az iki video gerekli.")
    bilgiler = [bilgi(y) for y in yollar]
    g, y = bilgiler[0]["genislik"] or 1280, bilgiler[0]["yukseklik"] or 720
    g, y = g - g % 2, y - y % 2
    girdi_arg: list[str] = []
    for yol in yollar:
        girdi_arg += ["-i", str(yol)]
    filtre, etiketler = [], []
    sonraki_girdi = len(yollar)
    for i, bl in enumerate(bilgiler):
        filtre.append(
            f"[{i}:v]scale={g}:{y}:force_original_aspect_ratio=decrease,"
            f"pad={g}:{y}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{i}]"
        )
        if bl["ses_var"]:
            filtre.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo[a{i}]")
        else:
            # Sesi olmayan videoya o uzunlukta sessizlik ekle
            girdi_arg += [
                "-f",
                "lavfi",
                "-t",
                f"{bl['sure']:.3f}",
                "-i",
                "anullsrc=r=44100:cl=stereo",
            ]
            filtre.append(
                f"[{sonraki_girdi}:a]aformat=sample_rates=44100:channel_layouts=stereo[a{i}]"
            )
            sonraki_girdi += 1
        etiketler.append(f"[v{i}][a{i}]")
    filtre.append("".join(etiketler) + f"concat=n={len(yollar)}:v=1:a=1[v][a]")
    cikti = _cikti_yolu(yollar[0], "birlesik")
    komut = (
        _bas(yollar[0])
        + girdi_arg
        + [
            "-filter_complex",
            ";".join(filtre),
            "-map",
            "[v]",
            "-map",
            "[a]",
            *video_kodlayici(),
            *SES_KODLAYICI,
            "-movflags",
            "+faststart",
            str(cikti),
        ]
    )
    return _bitir(komut, "birlestir", yollar, cikti)


# ------------------------------------------------------------------ format


def dikey(dosya: str | Path, genislik: int = 1080, yukseklik: int = 1920) -> Path:
    """Ortadan kırparak 9:16 dikey video yapar (Reels/TikTok/Shorts)."""
    dosya = Path(dosya)
    bilgi(dosya)
    filtre = f"crop='min(iw,ih*9/16)':'min(ih,iw*16/9)'," f"scale={genislik}:{yukseklik},setsar=1"
    cikti = _cikti_yolu(dosya, "dikey")
    komut = [
        *_bas(dosya),
        "-i",
        str(dosya),
        "-vf",
        filtre,
        *video_kodlayici(),
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    try:
        return _bitir(komut, "dikey", [dosya], cikti)
    except MotorHatasi:
        # Ses kopyalanamazsa yeniden kodla
        komut = [a if a != "copy" else "aac" for a in komut]
        return _bitir(komut, "dikey", [dosya], cikti)


def sessiz(dosya: str | Path) -> Path:
    """Sesi tamamen kaldırır (görüntü yeniden kodlanmaz, hızlıdır)."""
    dosya = Path(dosya)
    bilgi(dosya)
    cikti = _cikti_yolu(dosya, "sessiz")
    komut = [*_bas(dosya), "-i", str(dosya), "-c:v", "copy", "-an", str(cikti)]
    return _bitir(komut, "sessiz", [dosya], cikti)


# ------------------------------------------------------------------ müzik


def muzik_ekle(dosya: str | Path, muzik: str | Path, seviye: float = 0.25) -> Path:
    """Arkaya müzik ekler. Müzik kısaysa döngüye girer, video bitince biter."""
    dosya, muzik = Path(dosya), Path(muzik)
    if not muzik.exists():
        raise MotorHatasi(f"Müzik dosyası bulunamadı: {muzik}")
    b = bilgi(dosya)
    cikti = _cikti_yolu(dosya, "muzikli")
    girdi = ["-i", str(dosya), "-stream_loop", "-1", "-i", str(muzik)]
    if b["ses_var"]:
        filtre = (
            f"[1:a]volume={seviye:.2f}[m];"
            f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[a]"
        )
    else:
        filtre = f"[1:a]volume={min(1.0, seviye * 3):.2f}[a]"
    komut = (
        _bas(dosya)
        + girdi
        + [
            "-filter_complex",
            filtre,
            "-map",
            "0:v",
            "-map",
            "[a]",
            "-c:v",
            "copy",
            *SES_KODLAYICI,
            "-t",
            f"{b['sure']:.3f}",
            "-movflags",
            "+faststart",
            str(cikti),
        ]
    )
    return _bitir(komut, "muzik_ekle", [dosya, muzik], cikti, {"seviye": seviye})


# ------------------------------------------------------------------ yazı


def _font_bul() -> str | None:
    for aday in FONT_ADAYLARI:
        if aday and Path(aday).exists():
            return aday
    return None


def yazi_ekle(dosya: str | Path, yazi: str, konum: str = "alt", sure: float | None = None) -> Path:
    """Videoya yazı ekler. sure verilirse yazı sadece ilk 'sure' saniye görünür."""
    dosya = Path(dosya)
    if not yazi or not yazi.strip():
        raise MotorHatasi('Eklenecek yazıyı tırnak içinde yaz, örn: yazı ekle "YILDIZTECH"')
    b = bilgi(dosya)
    font = _font_bul()
    if font is None:
        raise MotorHatasi("Yazı tipi bulunamadı. BORU_VIDEO_FONT ile bir .ttf dosyası göster.")
    boyut = max(24, int((b["yukseklik"] or 720) / 14))
    y_ifade = {"ust": "h*0.08", "orta": "(h-text_h)/2", "alt": "h*0.85-text_h"}.get(
        konum, "h*0.85-text_h"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(yazi.strip())
        yazi_dosyasi = f.name

    def kacir(yol: str) -> str:
        return yol.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")

    filtre = (
        f"drawtext=fontfile='{kacir(font)}':textfile='{kacir(yazi_dosyasi)}':"
        f"fontsize={boyut}:fontcolor=white:borderw=3:bordercolor=black@0.8:"
        f"x=(w-text_w)/2:y={y_ifade}"
    )
    if sure:
        filtre += f":enable='lt(t,{sure:.2f})'"
    cikti = _cikti_yolu(dosya, "yazili")
    komut = [
        *_bas(dosya),
        "-i",
        str(dosya),
        "-vf",
        filtre,
        *video_kodlayici(),
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(cikti),
    ]
    try:
        return _bitir(
            komut, "yazi_ekle", [dosya], cikti, {"yazi": yazi, "konum": konum, "sure": sure}
        )
    finally:
        with contextlib.suppress(OSError):
            os.unlink(yazi_dosyasi)
