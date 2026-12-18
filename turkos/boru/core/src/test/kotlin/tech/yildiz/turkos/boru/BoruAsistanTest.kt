package tech.yildiz.turkos.boru

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.guvenlik.BellekIzinDeposu
import tech.yildiz.turkos.boru.guvenlik.IzinKapisi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.Komut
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

    // --- Hafıza ---

    private class SahteOzel(var kullanilabilir: Boolean = true) : tech.yildiz.turkos.boru.hafiza.OzelHafizaYazici {
        val yazilan = mutableListOf<String>()
        override fun ekle(kayit: tech.yildiz.turkos.boru.hafiza.HafizaKaydi) = kullanilabilir.also { if (it) yazilan += kayit.metin }
        override fun sayi() = yazilan.size
    }

    @Test
    fun genelHafizaHatirlarVeGosterir() {
        val a = BoruAsistan(kapi)
        assertTrue((a.isle("hatırla: annemin doğum günü 5 Mayıs", uygulamalar) as Yanit.Bilgi).mesaj.contains("aklımda"))
        val goster = (a.isle("ne hatırlıyorsun", uygulamalar) as Yanit.Bilgi).mesaj
        assertTrue(goster, goster.contains("annemin doğum günü 5 Mayıs"))
        assertEquals("1 kaydı unuttum.", (a.isle("doğum gününü unut", uygulamalar) as Yanit.Bilgi).mesaj)
    }

    @Test
    fun ozelHafizaBoruTarafindanGosterilemez() {
        val ozel = SahteOzel()
        val a = BoruAsistan(kapi, ozelHafiza = ozel)
        val y = (a.isle("özel olarak hatırla kapı şifresi 4512", uygulamalar) as Yanit.Bilgi).mesaj
        assertTrue(y, y.contains("şifreli"))
        assertEquals(listOf("kapı şifresi 4512"), ozel.yazilan)
        val goster = (a.isle("ne hatırlıyorsun", uygulamalar) as Yanit.Bilgi).mesaj
        assertFalse("özel içerik asla gösterilmemeli: $goster", goster.contains("4512"))
        assertTrue(goster, goster.contains("1 kayıt var"))
        // Özel kayıt genel hafızaya da düşmemeli
        assertEquals(0, (a.isle("şifreyi unut", uygulamalar) as Yanit.Bilgi).mesaj.count { it.isDigit() })
    }

    @Test
    fun ozelHafizaYoksaHicbirSeyKaydedilmez() {
        val a = BoruAsistan(kapi, ozelHafiza = SahteOzel(kullanilabilir = false))
        assertTrue((a.isle("gizlice hatırla x", uygulamalar) as Yanit.Bilgi).mesaj.contains("kullanılamıyor"))
        assertTrue((a.isle("ne hatırlıyorsun", uygulamalar) as Yanit.Bilgi).mesaj.contains("bir şey yok"))
        assertTrue((BoruAsistan(kapi).isle("gizlice hatırla x", uygulamalar) as Yanit.Bilgi).mesaj.contains("kullanılamıyor"))
    }

    @Test
    fun topluSilmeSesleYapilmaz() {
        val a = BoruAsistan(kapi)
        a.isle("hatırla süt al", uygulamalar)
        a.isle("her şeyi unut", uygulamalar)
        assertTrue((a.isle("ne hatırlıyorsun", uygulamalar) as Yanit.Bilgi).mesaj.contains("süt al"))
    }

    // --- Onaylı öğrenme: hafızadan yanıt ve kısayollar ---

    @Test
    fun hafizadanSoruYanitlanir() {
        val a = BoruAsistan(kapi)
        a.isle("hatırla: annemin doğum günü 5 Mayıs", uygulamalar)
        val y = (a.isle("annemin doğum günü ne zaman?", uygulamalar) as Yanit.Bilgi).mesaj
        assertTrue(y, y.contains("5 Mayıs"))
        // Bilinmeyen soru: uydurma yok, "anlayamadım"
        assertTrue((a.isle("kardeşimin adı ne", uygulamalar) as Yanit.Bilgi).mesaj.startsWith("Anlayamadım"))
    }

    @Test
    fun kisayolOgretilirVeIzinKapisindanGecer() {
        val a = BoruAsistan(kapi)
        assertTrue((a.isle("öğret: foto = kamera aç", uygulamalar) as Yanit.Bilgi).mesaj.startsWith("Öğrendim"))
        val y = a.isle("foto", uygulamalar)
        assertEquals(Eylem.UygulamaBaslat(kamera), (y as Yanit.Yurut).eylem)
        assertTrue(kapi.denetimKaydi().last().neden.contains("kısayol: foto"))
        // Hassas hedef: kısayol onayı ATLAYAMAZ
        a.isle("öğret: kişiler = rehberimi göster", uygulamalar)
        assertEquals(Yetki.KISISEL_VERI, (a.isle("kişiler", uygulamalar) as Yanit.OnayGerekli).yetki)
    }

    @Test
    fun kisayolVarOlanKomutuGolgeleyemezVeAnlamsizHedefReddedilir() {
        val a = BoruAsistan(kapi)
        assertTrue((a.isle("öğret: saat kaç = kamera aç", uygulamalar) as Yanit.Bilgi).mesaj.contains("zaten"))
        assertTrue((a.isle("öğret: x = zırva laf", uygulamalar) as Yanit.Bilgi).mesaj.contains("anlamadım"))
        assertTrue((a.isle("öğret: y = öğret: z = kamera aç", uygulamalar) as Yanit.Bilgi).mesaj.contains("anlamadım"))
        assertTrue((a.isle("öğret: sil = her şeyi unut", uygulamalar) as Yanit.Bilgi).mesaj.contains("anlamadım"))
        assertEquals(Komut.Anlasilmadi.let { "Henüz" }, (a.isle("kısayolları göster", uygulamalar) as Yanit.Bilgi).mesaj.take(5))
    }

    @Test
    fun kisayolSilinir() {
        val a = BoruAsistan(kapi)
        a.isle("öğret: foto = kamera aç", uygulamalar)
        assertTrue((a.isle("kısayolları göster", uygulamalar) as Yanit.Bilgi).mesaj.contains("foto → kamera aç"))
        assertTrue((a.isle("kısayolu sil foto", uygulamalar) as Yanit.Bilgi).mesaj.contains("sildim"))
        assertTrue(a.isle("foto", uygulamalar) is Yanit.Bilgi)
    }
}
