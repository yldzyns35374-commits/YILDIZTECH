"""Gerçek FFmpeg ile uçtan uca testler. FFmpeg yoksa atlanır."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GECICI = tempfile.mkdtemp(prefix="boru_video_test_")
os.environ["BORU_VIDEO_KLASOR"] = os.path.join(GECICI, "cikti")

from server.ai.video import altyazi, engine, handle  # noqa: E402

FFMPEG = shutil.which("ffmpeg") is not None


def _video_yap(ad, sure=6, ses=True, boyut="640x360"):
    yol = Path(GECICI) / ad
    komut = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"testsrc=size={boyut}:rate=30:duration={sure}",
    ]
    if ses:
        komut += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={sure}", "-shortest"]
    komut += ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(yol)]
    subprocess.run(komut, check=True)
    return yol


def _ses_yap(ad, sure=2):
    yol = Path(GECICI) / ad
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=220:duration={sure}",
            str(yol),
        ],
        check=True,
    )
    return yol


@unittest.skipUnless(FFMPEG, "FFmpeg yok")
class MotorTesti(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = _video_yap("ornek.mp4")
        cls.sessiz_v = _video_yap("sessiz.mp4", sure=3, ses=False, boyut="320x240")
        cls.muzik = _ses_yap("muzik.mp3")

    def sure(self, yol):
        return engine.bilgi(yol)["sure"]

    def test_orijinal_degismez(self):
        once = self.v.stat().st_mtime
        engine.bastan_sil(self.v, 2)
        self.assertEqual(once, self.v.stat().st_mtime)

    def test_kesmeler(self):
        self.assertAlmostEqual(self.sure(engine.bastan_sil(self.v, 2)), 4, delta=0.3)
        self.assertAlmostEqual(self.sure(engine.sondan_sil(self.v, 1)), 5, delta=0.3)
        self.assertAlmostEqual(self.sure(engine.aralik_tut(self.v, 1, 3)), 2, delta=0.3)
        self.assertAlmostEqual(self.sure(engine.aralik_sil(self.v, 2, 4)), 4, delta=0.3)
        self.assertAlmostEqual(self.sure(engine.aralik_sil(self.sessiz_v, 1, 2)), 2, delta=0.3)

    def test_hata(self):
        with self.assertRaises(engine.MotorHatasi):
            engine.bastan_sil(self.v, 100)
        with self.assertRaises(engine.MotorHatasi):
            engine.bilgi(Path(GECICI) / "yok.mp4")

    def test_hiz(self):
        self.assertAlmostEqual(self.sure(engine.hiz(self.v, 2)), 3, delta=0.3)
        self.assertAlmostEqual(self.sure(engine.hiz(self.v, 0.5)), 12, delta=0.4)
        self.assertAlmostEqual(self.sure(engine.hiz(self.v, 4)), 1.5, delta=0.3)

    def test_birlestir(self):
        c = engine.birlestir([self.v, self.sessiz_v])
        b = engine.bilgi(c)
        self.assertAlmostEqual(b["sure"], 9, delta=0.4)
        self.assertEqual((b["genislik"], b["yukseklik"]), (640, 360))
        self.assertTrue(b["ses_var"])

    def test_dikey(self):
        b = engine.bilgi(engine.dikey(self.v))
        self.assertEqual((b["genislik"], b["yukseklik"]), (1080, 1920))

    def test_ses_ve_muzik(self):
        self.assertFalse(engine.bilgi(engine.sessiz(self.v))["ses_var"])
        m = engine.bilgi(engine.muzik_ekle(self.v, self.muzik))
        self.assertTrue(m["ses_var"])
        self.assertAlmostEqual(m["sure"], 6, delta=0.3)
        self.assertTrue(engine.bilgi(engine.muzik_ekle(self.sessiz_v, self.muzik))["ses_var"])

    def test_yazi(self):
        c = engine.yazi_ekle(self.v, "YILDIZTECH çğış: 'deneme'", "alt", 2)
        self.assertAlmostEqual(self.sure(c), 6, delta=0.3)

    def test_ffprobe_olmadan(self):
        beklenen = engine.bilgi(self.v)
        os.environ["BORU_FFPROBE"] = "/yok/ffprobe"
        try:
            self.assertIsNone(engine.ffprobe_yolu())
            b = engine.bilgi(self.v)
            self.assertAlmostEqual(b["sure"], beklenen["sure"], delta=0.05)
            self.assertEqual((b["genislik"], b["yukseklik"], b["ses_var"]), (640, 360, True))
            self.assertFalse(engine.bilgi(self.sessiz_v)["ses_var"])
            self.assertAlmostEqual(engine.bilgi(engine.bastan_sil(self.v, 2))["sure"], 4, delta=0.3)
        finally:
            del os.environ["BORU_FFPROBE"]

    def test_kayit(self):
        engine.sessiz(self.v)
        self.assertTrue(engine.KAYIT_DOSYASI.exists())


def bosluklu_video(ad):
    """1 sn ses + 3 sn sessizlik + 1 sn ses = 5 sn."""
    yol = Path(GECICI) / ad
    ses = "aevalsrc='if(lt(t,1)+gt(t,4),0.5*sin(2*PI*440*t),0)':s=44100:d=5"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x240:rate=30:duration=5",
            "-f",
            "lavfi",
            "-i",
            ses,
            "-shortest",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            str(yol),
        ],
        check=True,
    )
    return yol


SAHTE_WHISPER = """#!/bin/sh
while [ $# -gt 0 ]; do case "$1" in -of) shift; OF="$1";; esac; shift; done
printf '1\n00:00:00,000 --> 00:00:02,500\nMerhaba, ben BÖRÜ: çğıöşü\n\n' > "$OF.srt"
"""


@unittest.skipUnless(FFMPEG, "FFmpeg yok")
class V020Testi(unittest.TestCase):
    def test_bolum_hiz(self):
        v = _video_yap("bolum.mp4", sure=6)
        c = engine.bolum_hiz(v, 2, 4, 2)  # 2 sn'lik bölüm 1 sn'ye iner
        self.assertAlmostEqual(engine.bilgi(c)["sure"], 5, delta=0.3)
        s = _video_yap("bolum_sessiz.mp4", sure=6, ses=False)
        self.assertAlmostEqual(engine.bilgi(engine.bolum_hiz(s, 0, 2, 0.5))["sure"], 8, delta=0.3)

    def test_sessizleri_sil(self):
        v = bosluklu_video("bosluk.mp4")
        araliklar = engine.sessizlikleri_bul(v)
        self.assertEqual(len(araliklar), 1)
        c, silinen = engine.sessizleri_sil(v)
        self.assertGreater(silinen, 2.4)
        self.assertAlmostEqual(engine.bilgi(c)["sure"], 5 - silinen, delta=0.3)
        with self.assertRaises(engine.MotorHatasi):
            engine.sessizleri_sil(_video_yap("hep_ses.mp4", sure=3))

    def test_altyazi_sahte_whisper(self):
        cli = Path(GECICI) / "whisper-cli"
        cli.write_text(SAHTE_WHISPER)
        cli.chmod(0o755)
        model = Path(GECICI) / "ggml-base.bin"
        model.write_bytes(b"x")
        os.environ["BORU_WHISPER_CLI"], os.environ["BORU_WHISPER_MODEL"] = str(cli), str(model)
        try:
            self.assertTrue(altyazi.hazir_mi())
            c = altyazi.altyazi_ekle(_video_yap("konusma.mp4", sure=3))
            self.assertTrue(c.with_suffix(".srt").exists())
            self.assertAlmostEqual(engine.bilgi(c)["sure"], 3, delta=0.3)
            self.assertIn("✅", handle(f"{_video_yap('konusma2.mp4', sure=3)} altyazı ekle"))
        finally:
            del os.environ["BORU_WHISPER_CLI"], os.environ["BORU_WHISPER_MODEL"]
        self.assertIn("whisper_kur.sh", handle("altyazı ekle"))


@unittest.skipUnless(FFMPEG, "FFmpeg yok")
class AsistanTesti(unittest.TestCase):
    def test_zincir(self):
        v = _video_yap("zincir.mp4", sure=8)
        cevap = handle(f"video seç {v}")
        self.assertIn("Seçildi", cevap)
        cevap = handle("ilk 2 saniyeyi kes")
        self.assertIn("✅", cevap)
        self.assertIn("6 sn", cevap)
        cevap = handle("2 kat hızlandır")
        self.assertIn("2x hıza", cevap)
        self.assertIn("↩️", handle("geri al"))
        self.assertIn("6 sn", handle("bilgi"))

    def test_anlasilmayan(self):
        self.assertIn("anlayamadım", handle("bugün hava nasıl"))
        self.assertIn("seç", handle("video yardım"))


if __name__ == "__main__":
    unittest.main()
