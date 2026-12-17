package tech.yildiz.turkos.launcher.boru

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
    fun kapatmaDurustceDesteklenmiyor() {
        assertTrue(coz("whatsapp'ı kapat") is Komut.Desteklenmiyor)
    }

    @Test
    fun bosVeAnlasilmayan() {
        assertEquals(Komut.Bos, coz("   "))
        assertEquals(Komut.Anlasilmadi, coz("aç"))
        assertEquals(Komut.Anlasilmadi, coz("bugün çok güzel bir gün"))
    }
}
