package tech.yildiz.turkos.boru.guvenlik

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class DosyaDenetimDeposuTest {
    @get:Rule val gecici = TemporaryFolder()

    private fun kayit(i: Int, neden: String = "n$i") = DenetimKaydi(i.toLong(), Yetki.MIKROFON, "reddedildi", neden)

    @Test
    fun kayitlarSurecYenidenBaslayincaKorunur() {
        val dosya = gecici.root.resolve("alt/denetim.log")
        DosyaDenetimDeposu(dosya).apply { ekle(kayit(1)); ekle(kayit(2)) }
        val yeniden = DosyaDenetimDeposu(dosya)
        assertEquals(listOf(kayit(1), kayit(2)), yeniden.hepsi())
        assertFalse(yeniden.yazmaHatasi)
    }

    @Test
    fun sinirUygulanirVeDosyaSikistirilir() {
        val dosya = gecici.root.resolve("denetim.log")
        val depo = DosyaDenetimDeposu(dosya, sinir = 3)
        repeat(20) { depo.ekle(kayit(it)) }
        assertEquals(listOf(17, 18, 19), depo.hepsi().map { it.zamanMs.toInt() })
        assertTrue("dosya sınırsız büyümemeli", dosya.readLines().size <= 6)
        assertEquals(depo.hepsi(), DosyaDenetimDeposu(dosya, sinir = 3).hepsi())
    }

    @Test
    fun ozelKarakterlerKacislanir() {
        val dosya = gecici.root.resolve("denetim.log")
        val tuhaf = kayit(1, "satır\nkırılması\tsekme \\ ters bölü")
        DosyaDenetimDeposu(dosya).ekle(tuhaf)
        assertEquals(1, dosya.readLines().size) // tek satır: kayıt sahteciliği yok
        assertEquals(listOf(tuhaf), DosyaDenetimDeposu(dosya).hepsi())
    }

    @Test
    fun bozukSatirlarAtlanir() {
        val dosya = gecici.root.resolve("denetim.log")
        dosya.writeText("çöp\n1\tYOK\ta\tb\nx\tMIKROFON\ta\tb\n" + DosyaDenetimDeposu.kodla(kayit(5)) + "\n")
        assertEquals(listOf(kayit(5)), DosyaDenetimDeposu(dosya).hepsi())
        assertNull(DosyaDenetimDeposu.coz(""))
    }

    @Test
    fun yazilamayanDosyaBoruyuDurdurmaz() {
        val dizin = gecici.newFolder("dizin") // dosya yerine dizin: yazma başarısız olur
        val depo = DosyaDenetimDeposu(dizin)
        depo.ekle(kayit(1))
        assertTrue(depo.yazmaHatasi)
        assertEquals(listOf(kayit(1)), depo.hepsi())
    }

    @Test
    fun izinKapisiDosyaDeposuyla() {
        val dosya = gecici.root.resolve("denetim.log")
        val kapi = IzinKapisi(BellekIzinDeposu(), saat = { 7L }, denetim = DosyaDenetimDeposu(dosya))
        kapi.kontrol(Yetki.KAMERA, "foto")
        val sonra = IzinKapisi(BellekIzinDeposu(), denetim = DosyaDenetimDeposu(dosya))
        assertEquals("foto", sonra.denetimKaydi().single().neden)
    }
}
