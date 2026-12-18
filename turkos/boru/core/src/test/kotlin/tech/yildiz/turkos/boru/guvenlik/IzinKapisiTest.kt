package tech.yildiz.turkos.boru.guvenlik

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class IzinKapisiTest {
    private fun kapi(depo: IzinDeposu = BellekIzinDeposu(), sinir: Int = 200) =
        IzinKapisi(depo, saat = { 42L }, denetim = BellekDenetimDeposu(sinir))

    @Test
    fun hassasYetkilerVarsayilanOlarakKapali() {
        val k = kapi()
        Yetki.entries.filter { it.hassas }.forEach {
            assertFalse("$it varsayılan kapalı olmalı", k.kontrol(it, "test"))
        }
    }

    @Test
    fun hassasOlmayanlarVarsayilanAcik() {
        val k = kapi()
        assertTrue(k.kontrol(Yetki.UYGULAMA_ACMA, "test"))
        assertTrue(k.kontrol(Yetki.AYAR_ACMA, "test"))
    }

    @Test
    fun yalnizcaKullaniciOnayiHassasYetkiyiAcar() {
        val depo = BellekIzinDeposu()
        val k = kapi(depo)
        assertFalse(k.kontrol(Yetki.MIKROFON, "dinle"))
        k.kullaniciOnayladi(Yetki.MIKROFON)
        assertTrue(k.kontrol(Yetki.MIKROFON, "dinle"))
        // Karar kalıcıdır: aynı depoyla yeni kapı da izni görür
        assertTrue(kapi(depo).izinliMi(Yetki.MIKROFON))
        // Diğer hassas yetkiler etkilenmez
        assertFalse(k.izinliMi(Yetki.KAMERA))
    }

    @Test
    fun geriAlinanYetkiReddedilir() {
        val k = kapi()
        k.kullaniciOnayladi(Yetki.KISISEL_VERI)
        k.geriAl(Yetki.KISISEL_VERI)
        assertFalse(k.kontrol(Yetki.KISISEL_VERI, "rehber"))
        k.geriAl(Yetki.UYGULAMA_ACMA)
        assertFalse(k.kontrol(Yetki.UYGULAMA_ACMA, "kamera"))
    }

    @Test
    fun herKararDenetimKaydinaYazilir() {
        val k = kapi()
        k.kontrol(Yetki.KAMERA, "foto çek")
        k.kullaniciOnayladi(Yetki.KAMERA)
        k.kontrol(Yetki.KAMERA, "foto çek")
        val kayit = k.denetimKaydi()
        assertEquals(listOf("reddedildi", "kullanıcı onayladı", "izin verildi"), kayit.map { it.sonuc })
        assertEquals("foto çek", kayit[0].neden)
        assertEquals(42L, kayit[0].zamanMs)
    }

    @Test
    fun denetimKaydiSinirliTutulur() {
        val k = kapi(sinir = 3)
        repeat(10) { k.kontrol(Yetki.AYAR_ACMA, "n$it") }
        assertEquals(listOf("n7", "n8", "n9"), k.denetimKaydi().map { it.neden })
    }

    @Test
    fun reddetmeKaydedilirAmaYetkiAcmaz() {
        val k = kapi()
        assertEquals(false, k.reddedildiMi(Yetki.ARAMA_BASLATMA))
        k.kullaniciReddetti(Yetki.ARAMA_BASLATMA)
        assertEquals(true, k.reddedildiMi(Yetki.ARAMA_BASLATMA))
        assertEquals(false, k.izinliMi(Yetki.ARAMA_BASLATMA))
        assertEquals("kullanıcı reddetti", k.denetimKaydi().last().sonuc)
        k.kullaniciOnayladi(Yetki.ARAMA_BASLATMA)
        assertEquals(false, k.reddedildiMi(Yetki.ARAMA_BASLATMA))
    }
}
