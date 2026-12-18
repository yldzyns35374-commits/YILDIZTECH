package tech.yildiz.turkos.boru

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.guvenlik.BellekIzinDeposu
import tech.yildiz.turkos.boru.guvenlik.IzinKapisi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.Uygulama
import java.time.LocalDateTime

class BoruAsistanTest {
    private val kamera = Uygulama("Kamera", "com.android.camera2")
    private val uygulamalar = listOf(kamera)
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
    fun dinleKomutuSesEkraniniAcar() {
        // Mikrofon onayı ses ekranının kendisinde (SesTanima.karar) denetlenir
        val y = asistan.isle("beni dinle", emptyList())
        assertEquals(Eylem.SesliDinlemeBaslat, (y as Yanit.Yurut).eylem)
    }

    @Test
    fun alarmVeZamanlayici() {
        val a = asistan.isle("akşam 8'e alarm kur", emptyList()) as Yanit.Yurut
        assertEquals(Eylem.AlarmKur(20, 0), a.eylem)
        assertEquals("Alarm 20:00 için kuruluyor.", a.mesaj)
        val z = asistan.isle("5 dakikalık zamanlayıcı kur", emptyList()) as Yanit.Yurut
        assertEquals(Eylem.ZamanlayiciKur(300), z.eylem)
        assertEquals("5 dakikalık zamanlayıcı kuruluyor.", z.mesaj)
        assertTrue("hangi saate" in asistan.isle("alarm kur", emptyList()).mesaj)
        assertTrue("Ne kadarlık" in asistan.isle("zamanlayıcı kur", emptyList()).mesaj)
    }

    @Test
    fun aramaYalnizcaCeviriciyiAcar() {
        val y = asistan.isle("0555 123 45 67'yi ara", emptyList()) as Yanit.Yurut
        assertEquals(Eylem.NumaraCevir("05551234567"), y.eylem)
        assertTrue("yeşil tuşa bas" in y.mesaj)
        assertTrue("V3" in asistan.isle("annemi ara", emptyList()).mesaj)
    }

    @Test
    fun denetimKaydinaCagiranYazilir() {
        asistan.isle("kamera aç", listOf(kamera), cagiran = "tech.yildiz.turkos.launcher")
        assertTrue(kapi.denetimKaydi().last().neden.startsWith("tech.yildiz.turkos.launcher:"))
    }

    @Test
    fun sureMetniUnluUyumu() {
        assertEquals("5 dakikalık", BoruAsistan.sureMetni(300))
        assertEquals("1 saatlik", BoruAsistan.sureMetni(3600))
        assertEquals("1 saat 30 dakikalık", BoruAsistan.sureMetni(5400))
        assertEquals("45 saniyelik", BoruAsistan.sureMetni(45))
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

    // --- Yerel model geri düşüşü (V3 temeli) ---

    private fun modelli(cikti: String?) = BoruAsistan(kapi, model = { _, _ -> cikti })

    @Test
    fun kuralCozumleyiciModeldenOnceGelir() {
        var cagrildi = false
        val a = BoruAsistan(kapi, model = { _, _ -> cagrildi = true; null })
        a.isle("kamera aç", uygulamalar)
        assertFalse("kural anladıysa model çağrılmamalı", cagrildi)
    }

    @Test
    fun modelYalnizcaAnlasilmayanCumledeVeDenetimdeIsaretli() {
        val y = modelli("""{"arac":"alarm_kur","parametreler":{"saat":6,"dakika":15}}""")
            .isle("şafak sökerken beni kaldır", uygulamalar, "test")
        assertEquals(Eylem.AlarmKur(6, 15), (y as Yanit.Yurut).eylem)
        assertTrue(kapi.denetimKaydi().last().neden.startsWith("test (model):"))
    }

    @Test
    fun modelHassasYetkiyiAtlayamaz() {
        val y = modelli("""{"arac":"kisisel_veri","parametreler":{"ne":"mesajlar"}}""")
            .isle("son yazışmalarıma bir bak", uygulamalar)
        assertEquals(Yetki.KISISEL_VERI, (y as Yanit.OnayGerekli).yetki)
    }

    @Test
    fun bozukModelCiktisiVeModelHatasiAnlayamadimDer() {
        for (a in listOf(modelli("bunu yapamam"), BoruAsistan(kapi, model = { _, _ -> error("çöktü") }))) {
            val y = a.isle("şafak sökerken beni kaldır", uygulamalar)
            assertTrue((y as Yanit.Bilgi).mesaj.startsWith("Anlayamadım"))
        }
    }

    @Test
    fun modeleGidenMetinSinirli() {
        var giden = ""
        BoruAsistan(kapi, model = { metin, _ -> giden = metin; null }).isle("ş".repeat(10_000), uygulamalar)
        assertEquals(BoruAsistan.MODEL_GIRDI_SINIRI, giden.length)
    }
}
