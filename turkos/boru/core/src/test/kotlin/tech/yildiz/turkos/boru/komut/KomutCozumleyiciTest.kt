package tech.yildiz.turkos.boru.komut

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class KomutCozumleyiciTest {
    private val kamera = Uygulama("Kamera", "com.android.camera2")
    private val whatsapp = Uygulama("WhatsApp", "com.whatsapp")
    private val hesap = Uygulama("Hesap Makinesi", "com.android.calculator2")
    private val haritalar = Uygulama("Haritalar", "com.google.android.apps.maps")
    private val ayarlar = Uygulama("Ayarlar", "com.android.settings")
    private val liste = listOf(kamera, whatsapp, hesap, haritalar, ayarlar)

    private fun coz(m: String) = KomutCozumleyici.coz(m, liste)

    @Test
    fun normalizeTurkceKarakterleriKatlar() {
        assertEquals("sarji goster", KomutCozumleyici.normalize("ŞARJI göster!"))
        assertEquals("istanbul i ac", KomutCozumleyici.normalize("İSTANBUL'ı   aç"))
        assertEquals("", KomutCozumleyici.normalize("  ?! "))
    }

    @Test
    fun uygulamaAcmaCesitleri() {
        assertEquals(Komut.UygulamaAc(kamera), coz("kamera aç"))
        assertEquals(Komut.UygulamaAc(kamera), coz("Kamerayı aç"))
        assertEquals(Komut.UygulamaAc(whatsapp), coz("WhatsApp'ı başlat"))
        assertEquals(Komut.UygulamaAc(whatsapp), coz("whatsapp uygulamasını açar mısın"))
        assertEquals(Komut.UygulamaAc(hesap), coz("hesap makinesini çalıştır"))
        assertEquals(Komut.UygulamaAc(hesap), coz("hesap aç"))
        assertEquals(Komut.UygulamaAc(haritalar), coz("lütfen haritaları aç"))
    }

    @Test
    fun bilinmeyenUygulama() {
        assertEquals(Komut.UygulamaBulunamadi("spotify"), coz("spotify aç"))
        assertNull(KomutCozumleyici.uygulamaBul("ka", liste)) // 3 harften kısa ön ek eşleşmez
    }

    @Test
    fun ayarlar() {
        assertEquals(Komut.AyarAc(Ayar.WIFI), coz("wifi ayarlarını aç"))
        assertEquals(Komut.AyarAc(Ayar.WIFI), coz("Wi-Fi"))
        assertEquals(Komut.AyarAc(Ayar.BLUETOOTH), coz("bluetooth'u aç"))
        assertEquals(Komut.AyarAc(Ayar.EKRAN), coz("parlaklığı ayarla"))
        assertEquals(Komut.AyarAc(Ayar.EKRAN), coz("parlaklık"))
        assertEquals(Komut.AyarAc(Ayar.SES), coz("ses ayarları"))
        assertEquals(Komut.AyarAc(Ayar.PIL), coz("pil durumu"))
        assertEquals(Komut.AyarAc(Ayar.PIL), coz("şarj"))
        assertEquals(Komut.AyarAc(Ayar.KONUM), coz("konumu aç"))
        assertEquals(Komut.AyarAc(Ayar.GENEL), coz("ayarları aç"))
        assertEquals(Komut.AyarAc(Ayar.GENEL), coz("ayarlar"))
    }

    @Test
    fun bilgiKomutlari() {
        assertEquals(Komut.SaatSoyle, coz("saat kaç"))
        assertEquals(Komut.SaatSoyle, coz("Saati söyle"))
        assertEquals(Komut.TarihSoyle, coz("bugün ayın kaçı"))
    }

    @Test
    fun hassasKomutlarTaninir() {
        assertEquals(Komut.KisiselVeri("kişiler"), coz("kişilerimi göster"))
        assertEquals(Komut.KisiselVeri("rehber"), coz("rehberi aç"))
        assertEquals(Komut.SesliDinleme, coz("beni dinle"))
    }

    @Test
    fun takvimOkumaGunleriyle() {
        assertEquals(Komut.TakvimOku(0, 1), coz("bugün takvimimde ne var"))
        assertEquals(Komut.TakvimOku(0, 1), coz("takvimimi aç"))
        assertEquals(Komut.TakvimOku(1, 1), coz("yarınki randevularım neler"))
        assertEquals(Komut.TakvimOku(2, 1), coz("öbür gün ajandamda ne var"))
        assertEquals(Komut.TakvimOku(0, 7), coz("bu hafta etkinliklerim neler"))
        assertTrue(coz("takvime toplantı ekle") is Komut.Desteklenmiyor)
        assertTrue(coz("yarınki randevuyu iptal et") is Komut.Desteklenmiyor)
        assertEquals(Komut.UygulamaBulunamadi("takvim"), coz("takvim uygulamasını aç"))
    }

    @Test
    fun alarmSaatleri() {
        assertEquals(Komut.AlarmKur(7, 0), coz("sabah 7'de alarm kur"))
        assertEquals(Komut.AlarmKur(7, 30), coz("7:30'a alarm kur"))
        assertEquals(Komut.AlarmKur(6, 30), coz("beni 6 buçukta uyandır"))
        assertEquals(Komut.AlarmKur(20, 15), coz("akşam 8 15 alarm"))
        assertEquals(Komut.AlarmKur(15, 0), coz("öğleden sonra 3'e alarm kur"))
        assertEquals(Komut.AlarmKur(23, 0), coz("gece 11'de alarm"))
        assertEquals(Komut.AlarmKur(2, 0), coz("gece 2'de alarm"))
        assertEquals(Komut.AlarmKur(21, 0), coz("saat 21'e alarm kur")) // "saat kaç" ile karışmaz
        assertEquals(Komut.AlarmSaatiEksik, coz("alarm kur"))
        assertEquals(Komut.AlarmSaatiEksik, coz("25'e alarm kur"))
    }

    @Test
    fun zamanlayiciSureleri() {
        assertEquals(Komut.ZamanlayiciKur(300), coz("5 dakikalık zamanlayıcı kur"))
        assertEquals(Komut.ZamanlayiciKur(5400), coz("1 saat 30 dakika zamanlayıcı"))
        assertEquals(Komut.ZamanlayiciKur(150), coz("2 buçuk dakika geri sayım"))
        assertEquals(Komut.ZamanlayiciKur(90), coz("90 saniyelik sayaç"))
        assertEquals(Komut.ZamanlayiciSuresiEksik, coz("zamanlayıcı kur"))
        assertEquals(Komut.ZamanlayiciSuresiEksik, coz("100 saat zamanlayıcı")) // 24 saat sınırı
    }

    @Test
    fun arama() {
        assertEquals(Komut.NumaraCevir("112"), coz("112'yi ara"))
        assertEquals(Komut.NumaraCevir("05551234567"), coz("0555 123 45 67 arar mısın"))
        assertEquals(Komut.IsimleArama("annemi"), coz("annemi ara"))
        assertEquals(Komut.Anlasilmadi, coz("ara"))
        // "haritalar" gibi "ara" ile biten kelimeler arama sayılmaz
        assertEquals(Komut.UygulamaAc(haritalar), coz("haritaları aç"))
    }

    @Test
    fun medya() {
        assertEquals(Komut.Medya(MedyaIslem.DURAKLAT), coz("müziği durdur"))
        assertEquals(Komut.Medya(MedyaIslem.DURAKLAT), coz("şarkıyı duraklat"))
        assertEquals(Komut.Medya(MedyaIslem.DURAKLAT), coz("duraklat"))
        assertEquals(Komut.Medya(MedyaIslem.OYNAT), coz("müziği aç"))
        assertEquals(Komut.Medya(MedyaIslem.OYNAT), coz("şarkıyı çal"))
        assertEquals(Komut.Medya(MedyaIslem.OYNAT), coz("devam et"))
        assertEquals(Komut.Medya(MedyaIslem.SONRAKI), coz("sonraki şarkı"))
        assertEquals(Komut.Medya(MedyaIslem.SONRAKI), coz("bu parçayı geç"))
        assertEquals(Komut.Medya(MedyaIslem.ONCEKI), coz("önceki şarkıya dön"))
        assertEquals(Komut.Medya(MedyaIslem.SES_ARTIR), coz("sesi aç"))
        assertEquals(Komut.Medya(MedyaIslem.SES_ARTIR), coz("sesi biraz artır"))
        assertEquals(Komut.Medya(MedyaIslem.SES_AZALT), coz("sesi kıs"))
        assertEquals(Komut.Medya(MedyaIslem.SESSIZ), coz("sessize al"))
        assertEquals(Komut.Medya(MedyaIslem.SESSIZ), coz("sesi kapat"))
        // Ses AYARLARI ekranı ve sesli komut ile karışmaz
        assertEquals(Komut.AyarAc(Ayar.SES), coz("ses ayarlarını aç"))
        assertEquals(Komut.SesliDinleme, coz("sesli komut"))
        // Medya olmayan "durdur" hâlâ uygulama kapatma
        assertTrue(coz("whatsapp'ı durdur") is Komut.Desteklenmiyor)
    }

    @Test
    fun kapatmaDurustceDesteklenmiyor() {
        assertTrue(coz("whatsapp'ı kapat") is Komut.Desteklenmiyor)
    }

    @Test
    fun bosVeAnlasilmayan() {
        assertEquals(Komut.Bos, coz("   "))
        assertEquals(Komut.Anlasilmadi, coz("aç"))
        assertEquals(Komut.Anlasilmadi, coz("bugün çok güzel bir gün"))
    }

    @Test
    fun mesajTaslagiOzgunMetinle() {
        assertEquals(Komut.MesajYaz("anneme", "Geliyorum, 10 dakikaya oradayım"), coz("anneme mesaj at Geliyorum, 10 dakikaya oradayım"))
        assertEquals(Komut.MesajYaz("ahmet e", "Yoldayım!"), coz("Ahmet'e mesaj gönder: Yoldayım!"))
        assertEquals(Komut.MesajYaz("anneme", "yoldayım"), coz("anneme yoldayım diye mesaj at"))
        assertEquals(Komut.MesajYaz("zeynep yilmaz a", "akşam görüşürüz"), coz("Zeynep Yılmaz'a akşam görüşürüz diye mesaj yollar mısın"))
        assertEquals(Komut.MesajYaz("05551112233", "selam"), coz("0555 111 22 33'e mesaj yaz selam"))
        assertEquals(Komut.MesajYaz("babama", ""), coz("babama mesaj at"))
        assertEquals(Komut.MesajYaz("babama", "Tamam"), coz("babama mesaj gönderir misin Tamam"))
        // Metindeki komut sözcükleri çözümlenmez
        assertEquals(Komut.MesajYaz("ahmete", "beni ara"), coz("ahmete mesaj at beni ara"))
        assertEquals(Komut.MesajYaz("ayseye", "7'de alarm kurdum"), coz("ayşeye mesaj at 7'de alarm kurdum"))
        // Mesaj okuma isteği değildir
        assertEquals(Komut.KisiselVeri("mesajlar"), coz("mesajlarımı göster"))
        assertEquals(Komut.Anlasilmadi, coz("lütfen mesaj at"))
    }

    @Test
    fun fener() {
        assertEquals(Komut.Fener(true), coz("feneri aç"))
        assertEquals(Komut.Fener(true), coz("el fenerini yak"))
        assertEquals(Komut.Fener(true), coz("Flaşı aç"))
        assertEquals(Komut.Fener(false), coz("feneri kapat"))
        assertEquals(Komut.Fener(false), coz("fener söndür"))
        assertEquals(Komut.Fener(false), coz("flaşı kapa"))
        // Kamera açmak fener değildir
        assertTrue(coz("kamerayı aç") !is Komut.Fener)
    }
}
