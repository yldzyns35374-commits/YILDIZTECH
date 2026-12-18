package tech.yildiz.turkos.boru.servis

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.IBoruService
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.protokol.Protokol

@RunWith(RobolectricTestRunner::class)
class BoruServiceTest {
    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
        sahteUygulamaEkle("Kamera", "com.android.camera2")
    }

    private fun baglan(): IBoruService {
        val servis = Robolectric.buildService(BoruService::class.java).create().get()
        return IBoruService.Stub.asInterface(servis.onBind(null))
    }

    @Test
    fun izinliIstemciKomutGonderir() {
        shadowOf(uygulama).grantPermissions(BoruCekirdegi.IZIN_BORU)
        val boru = baglan()
        assertEquals(Protokol.SURUM, boru.protokolSurumu())
        val y = boru.isle("kamerayı aç").yanit() as Yanit.Yurut
        // Uygulama listesini servis kendisi okudu
        assertEquals("com.android.camera2", (y.eylem as Eylem.UygulamaBaslat).uygulama.paket)
    }

    @Test(expected = SecurityException::class)
    fun izinsizIstemciReddedilir() {
        shadowOf(uygulama).denyPermissions(BoruCekirdegi.IZIN_BORU)
        baglan().isle("kamera aç")
    }

    @Test(expected = SecurityException::class)
    fun izinsizIstemciDenetimKaydiniOkuyamaz() {
        shadowOf(uygulama).denyPermissions(BoruCekirdegi.IZIN_BORU)
        baglan().denetimKaydi(10)
    }

    @Test
    fun hassasKomutOnayIsterVeKaydaGecer() {
        shadowOf(uygulama).grantPermissions(BoruCekirdegi.IZIN_BORU)
        val boru = baglan()
        val y = boru.isle("rehberimi göster").yanit() as Yanit.OnayGerekli
        assertEquals(Yetki.KISISEL_VERI, y.yetki)
        val kayit = boru.denetimKaydi(10).last().split("|")
        assertEquals(listOf("KISISEL_VERI", "reddedildi"), kayit.subList(1, 3))
        assertTrue("çağıran yazılmalı: ${kayit[3]}", kayit[3].contains(":"))
    }

    @Test
    fun cokUzunKomutKirpilir() {
        shadowOf(uygulama).grantPermissions(BoruCekirdegi.IZIN_BORU)
        val y = baglan().isle("x".repeat(100_000) + " kamera aç").yanit()
        // 500 karakterden sonrası işlenmez: "kamera aç" kırpılan kısımda kaldı
        assertTrue(y is Yanit.Bilgi)
    }

    @Test
    fun denetimKaydiDiskteKalir() {
        shadowOf(uygulama).grantPermissions(BoruCekirdegi.IZIN_BORU)
        baglan().isle("rehberimi göster")
        BoruCekirdegi.testIcinSifirla() // süreç yeniden başlamış gibi
        val kayitlar = BoruCekirdegi.kapi(uygulama).denetimKaydi()
        assertTrue(kayitlar.any { it.yetki == Yetki.KISISEL_VERI })
    }

    @Test
    fun kuralDisiCumleCihazUstuModelleAnlasilir() {
        shadowOf(uygulama).grantPermissions(BoruCekirdegi.IZIN_BORU)
        val boru = baglan()
        // Kural çözümleyici bunu anlamaz; APK içindeki veriden eğitilen niyet modeli anlar
        val y = boru.isle("müziğe bir mola versene").yanit() as Yanit.Yurut
        assertEquals(Eylem.MedyaKontrol(MedyaIslem.DURAKLAT), y.eylem)
        assertTrue(boru.denetimKaydi(10).last().contains("(model)"))
        // Alan dışı soru eyleme dönüşmez
        assertTrue(boru.isle("kuantum fiziği nedir").yanit() is Yanit.Bilgi)
    }
}
