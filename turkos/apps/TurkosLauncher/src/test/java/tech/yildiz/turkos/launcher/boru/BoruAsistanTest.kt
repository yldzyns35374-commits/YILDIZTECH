package tech.yildiz.turkos.launcher.boru

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.launcher.guvenlik.BellekIzinDeposu
import tech.yildiz.turkos.launcher.guvenlik.IzinKapisi
import tech.yildiz.turkos.launcher.guvenlik.Yetki
import java.time.LocalDateTime

class BoruAsistanTest {
    private val kamera = Uygulama("Kamera", "com.android.camera2")
    private val kapi = IzinKapisi(BellekIzinDeposu())
    private val asistan = BoruAsistan(kapi, simdi = { LocalDateTime.of(2026, 12, 17, 9, 5) })

    @Test
    fun uygulamaAcmaYurutmeOnerir() {
        val y = asistan.isle("kamerayı aç", listOf(kamera))
        assertEquals(Yanit.Yurut(Eylem.UygulamaBaslat(kamera), "Kamera açılıyor."), y)
    }

    @Test
    fun ayarAcma() {
        val y = asistan.isle("bluetooth", emptyList())
        assertEquals(Eylem.AyarEkraniAc(Ayar.BLUETOOTH), (y as Yanit.Yurut).eylem)
    }

    @Test
    fun geriAlinmisYetkiOnayIster() {
        kapi.geriAl(Yetki.UYGULAMA_ACMA)
        val y = asistan.isle("kamera aç", listOf(kamera))
        assertEquals(Yetki.UYGULAMA_ACMA, (y as Yanit.OnayGerekli).yetki)
    }

    @Test
    fun kisiselVeriOnaysizErisilemez() {
        val y = asistan.isle("rehberimi göster", emptyList())
        assertEquals(Yetki.KISISEL_VERI, (y as Yanit.OnayGerekli).yetki)
        kapi.kullaniciOnayladi(Yetki.KISISEL_VERI)
        val sonra = asistan.isle("rehberimi göster", emptyList())
        assertTrue(sonra is Yanit.Bilgi && "henüz geliştirilmedi" in sonra.mesaj)
    }

    @Test
    fun mikrofonOnaysizKullanilmaz() {
        val y = asistan.isle("beni dinle", emptyList())
        assertEquals(Yetki.MIKROFON, (y as Yanit.OnayGerekli).yetki)
    }

    @Test
    fun saatVeTarih() {
        assertEquals(Yanit.Bilgi("Saat 09:05."), asistan.isle("saat kaç", emptyList()))
        assertEquals(
            Yanit.Bilgi("Bugün 17 Aralık 2026 Perşembe."),
            asistan.isle("bugün ayın kaçı", emptyList()),
        )
    }

    @Test
    fun anlasilmayanVeBulunamayan() {
        assertTrue("Anlayamadım" in asistan.isle("merhaba dünya", emptyList()).mesaj)
        assertTrue("bulamadım" in asistan.isle("spotify aç", emptyList()).mesaj)
        assertEquals(Yanit.Bilgi("Bir şey yazmadın."), asistan.isle("", emptyList()))
    }
}
