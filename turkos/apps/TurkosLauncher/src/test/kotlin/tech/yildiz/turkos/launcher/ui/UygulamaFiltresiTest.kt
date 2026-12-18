package tech.yildiz.turkos.launcher.ui

import org.junit.Assert.assertEquals
import org.junit.Test
import tech.yildiz.turkos.boru.komut.Uygulama

class UygulamaFiltresiTest {
    private val saat = Uygulama("Saat", "a.saat")
    private val ayarlar = Uygulama("Ayarlar", "a.ayarlar")
    private val hesap = Uygulama("Hesap Makinesi", "a.hesap")
    private val yasam = Uygulama("Sağlık ve Yaşam", "a.saglik")
    private val galeri = Uygulama("Galeri", "a.galeri")
    private val hepsi = listOf(saat, ayarlar, hesap, yasam, galeri)

    private fun f(s: String) = UygulamaFiltresi.filtrele(hepsi, s)

    @Test
    fun bosSorguHepsiniDondurur() {
        assertEquals(hepsi, f(""))
        assertEquals(hepsi, f("  !? "))
    }

    @Test
    fun siralamaBasKelimeIcerik() {
        // "Saat" ve "Sağlık ve Yaşam" "sa" ile başlar (alfabetik); "Hesap"ın içinde geçer → en sonda
        assertEquals(listOf(saat, yasam, hesap), f("sa"))
        // "Yaşam" kelime başı (1) "Ayarlar"ın içinde geçmesinden (2) önce gelir
        assertEquals(listOf(yasam, ayarlar), f("ya"))
    }

    @Test
    fun turkceKarakterDuyarsiz() {
        assertEquals(listOf(yasam), f("SAĞLIK"))
        assertEquals(listOf(yasam), f("saglik"))
        assertEquals(listOf(yasam), f("yaşa"))
    }

    @Test
    fun cokKelimeliSorgu() {
        assertEquals(listOf(hesap), f("hes mak"))
        assertEquals(listOf(hesap), f("makinesi hesap"))
    }

    @Test
    fun icindeGecenEnSona() {
        // "ler": Galeri değil; Ayarlar'ın içinde geçer → yalnızca içerik eşleşmesi
        assertEquals(listOf(ayarlar), f("lar"))
        assertEquals(emptyList<Uygulama>(), f("xyz"))
    }
}
