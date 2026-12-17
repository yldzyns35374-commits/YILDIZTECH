import unittest

from server.ai.video.parser import coz, sure_coz, video_komutu_mu


class SureTesti(unittest.TestCase):
    def test_sureler(self):
        self.assertEqual(sure_coz("10 saniye"), 10)
        self.assertEqual(sure_coz("1:20"), 80)
        self.assertEqual(sure_coz("1 dakika 20 saniye"), 80)
        self.assertEqual(sure_coz("2 dk"), 120)
        self.assertEqual(sure_coz("90 sn"), 90)
        self.assertEqual(sure_coz("1,5 saniye"), 1.5)
        self.assertIsNone(sure_coz("merhaba"))


class CozTesti(unittest.TestCase):
    def e(self, metin):
        sonuc = coz(metin)
        self.assertIsNotNone(sonuc, metin)
        return sonuc

    def test_kesme(self):
        self.assertEqual(self.e("ilk 10 saniyeyi kes")["eylem"], "bastan_sil")
        self.assertEqual(self.e("ilk 10 saniyeyi kes")["sure"], 10)
        self.assertEqual(self.e("İlk on saniyeyi kes")["sure"], 10)
        self.assertEqual(self.e("baştan on beş saniye sil")["sure"], 15)
        self.assertEqual(self.e("son 5 saniyeyi at")["eylem"], "sondan_sil")
        self.assertEqual(self.e("sadece ilk 30 saniyeyi al")["eylem"], "bastan_tut")
        self.assertEqual(self.e("son yarım dakikayı al")["sure"], 30)

    def test_aralik(self):
        e = self.e("0:10 ile 0:25 arasını sil")
        self.assertEqual((e["eylem"], e["bas"], e["son"]), ("aralik_sil", 10, 25))
        e = self.e("10 ile 20 saniye arasını al")
        self.assertEqual((e["eylem"], e["bas"], e["son"]), ("aralik_tut", 10, 20))

    def test_hiz(self):
        self.assertEqual(self.e("2 kat hızlandır")["kat"], 2)
        self.assertEqual(self.e("videoyu hızlandır")["kat"], 1.5)
        self.assertEqual(self.e("yavaşlat")["kat"], 0.5)
        self.assertEqual(self.e("2 kat yavaşlat")["kat"], 0.5)
        self.assertEqual(self.e("yarı hıza yavaşlat")["kat"], 0.5)

    def test_diger(self):
        self.assertEqual(self.e("dikey yap")["eylem"], "dikey")
        self.assertEqual(self.e("Reels için ayarla")["eylem"], "dikey")
        self.assertEqual(self.e("sesi kapat")["eylem"], "sessiz")
        self.assertEqual(self.e("a.mp4 b.mp4 birleştir")["videolar"], ["a.mp4", "b.mp4"])
        m = self.e("hafif müzik ekle sarki.mp3")
        self.assertEqual((m["eylem"], m["sesler"], m["seviye"]), ("muzik", ["sarki.mp3"], 0.15))
        self.assertEqual(self.e("altyazı ekle")["eylem"], "altyazi")
        self.assertEqual(self.e("video yardım")["eylem"], "yardim")
        self.assertEqual(self.e("son videolar")["eylem"], "listele")
        self.assertEqual(self.e("seç 2")["eylem"], "sec")
        self.assertEqual(self.e("geri al")["eylem"], "geri_al")

    def test_v020(self):
        self.assertEqual(self.e("sessiz kısımları sil")["eylem"], "sessizleri_sil")
        self.assertEqual(self.e("boşlukları at")["eylem"], "sessizleri_sil")
        self.assertEqual(self.e("sesi kapat")["eylem"], "sessiz")
        h = self.e("10 ile 20 saniye arasını 2 kat hızlandır")
        self.assertEqual((h["eylem"], h["bas"], h["son"], h["kat"]), ("hiz", 10, 20, 2))
        self.assertNotIn("bas", self.e("2 kat hızlandır"))
        self.assertEqual(self.e("altyazı ekle")["dil"], "tr")
        self.assertEqual(self.e("ingilizce altyazı ekle")["dil"], "en")
        self.assertEqual(self.e("1")["eylem"], "sec")

    def test_yazi(self):
        y = self.e('başa "YILDIZTECH" yaz')
        self.assertEqual((y["eylem"], y["yazi"], y["sure"]), ("yazi", "YILDIZTECH", 3.0))
        y = self.e("yazı ekle: Merhaba Dünya")
        self.assertEqual(y["yazi"], "Merhaba Dünya")
        self.assertIsNone(y["sure"])
        self.assertEqual(self.e('üste "Selam" yazı ekle')["konum"], "ust")

    def test_dosya_adi(self):
        e = self.e("kamera.mp4 ilk 10 saniyeyi kes")
        self.assertEqual(e["videolar"], ["kamera.mp4"])

    def test_yonlendirme(self):
        self.assertTrue(video_komutu_mu("videonun ilk 10 saniyesini kes"))
        self.assertTrue(video_komutu_mu("boruvideo dikey yap"))
        self.assertFalse(video_komutu_mu("bugün hava nasıl"))
        self.assertFalse(video_komutu_mu("bana bir şiir yaz"))
        self.assertIsNone(coz("bugün hava nasıl"))


if __name__ == "__main__":
    unittest.main()
