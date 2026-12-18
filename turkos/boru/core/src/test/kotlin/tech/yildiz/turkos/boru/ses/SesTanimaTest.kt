package tech.yildiz.turkos.boru.ses

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.guvenlik.Yetki

class SesTanimaTest {
    private val hepsiTamam = SesDurumu(
        boruMikrofonIzni = true,
        androidMikrofonIzni = true,
        cihazUstuTurkce = true,
        tanimaHizmetiVar = true,
        boruAgTanimaIzni = false,
    )

    @Test
    fun onceBoruOnayiSonraAndroidIzni() {
        assertEquals(
            SesKarari.BoruOnayiGerekli(Yetki.MIKROFON),
            SesTanima.karar(hepsiTamam.copy(boruMikrofonIzni = false, androidMikrofonIzni = false)),
        )
        assertEquals(SesKarari.AndroidIzniGerekli, SesTanima.karar(hepsiTamam.copy(androidMikrofonIzni = false)))
    }

    @Test
    fun cihazUstuTercihEdilir() {
        // Ağ izni olsa bile cihaz üstü varken ses dışarı gitmez
        assertEquals(
            SesKarari.Dinle(TanimaModu.CIHAZ_USTU),
            SesTanima.karar(hepsiTamam.copy(boruAgTanimaIzni = true)),
        )
    }

    @Test
    fun agTanimaAyriOnayIster() {
        val yerelYok = hepsiTamam.copy(cihazUstuTurkce = false)
        assertEquals(SesKarari.BoruOnayiGerekli(Yetki.AG_SES_TANIMA), SesTanima.karar(yerelYok))
        assertEquals(SesKarari.Dinle(TanimaModu.AG), SesTanima.karar(yerelYok.copy(boruAgTanimaIzni = true)))
        assertEquals(SesKarari.TanimaYok, SesTanima.karar(yerelYok.copy(tanimaHizmetiVar = false)))
        assertTrue(Yetki.AG_SES_TANIMA.hassas)
    }

    @Test
    fun hataMesajlariTurkce() {
        assertEquals("Seni duyamadım. Tekrar dener misin?", SesTanima.hataMesaji(SesTanima.HATA_ESLESME_YOK))
        assertTrue("Türkçe" in SesTanima.hataMesaji(SesTanima.HATA_DIL_DESTEKLENMIYOR))
        assertEquals("Konuşma tanımada bir hata oldu.", SesTanima.hataMesaji(999))
        assertTrue(SesTanima.dilHatasiMi(SesTanima.HATA_DIL_KULLANILAMIYOR))
        assertFalse(SesTanima.dilHatasiMi(SesTanima.HATA_AG))
    }

    @Test
    fun enIyiSonuc() {
        assertEquals("kamera aç", SesTanima.enIyiSonuc(listOf(" kamera aç ", "kamera aş")))
        assertEquals("wifi", SesTanima.enIyiSonuc(listOf("vay fi", "wifi"), floatArrayOf(0.2f, 0.9f)))
        assertEquals("a", SesTanima.enIyiSonuc(listOf("a", "b"), floatArrayOf(0.5f))) // boyut uyumsuz
        assertEquals("x", SesTanima.enIyiSonuc(listOf("", "x")))
        assertNull(SesTanima.enIyiSonuc(listOf(" ", "")))
        assertNull(SesTanima.enIyiSonuc(emptyList()))
    }

    @Test
    fun hizmetSirasiVarsayilanSonraGoogle() {
        val sira = SesTanima.hizmetSirasi(listOf("com.vivo.ses/.S", "com.google.android.tts/.G", "com.vivo.ses/.S"))
        assertEquals(listOf(null, "com.google.android.tts/.G", "com.vivo.ses/.S"), sira)
        assertTrue(SesTanima.baskaHizmetDenenmeli(SesTanima.HATA_AG))
        assertFalse(SesTanima.baskaHizmetDenenmeli(SesTanima.HATA_ESLESME_YOK))
        assertFalse(SesTanima.baskaHizmetDenenmeli(SesTanima.HATA_IZIN))
    }
}
