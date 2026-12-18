package tech.yildiz.turkos.bulut

import android.content.Context
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment

@RunWith(RobolectricTestRunner::class)
class BulutAyarlariTest {
    /** Keystore Robolectric'te yok: tersine çevirip sabit bir önek ekleyen sahte kasa. */
    private class SahteKasa : SifreKasasi {
        override fun sifrele(acik: ByteArray) = byteArrayOf(7) + acik.reversedArray()
        override fun coz(kapali: ByteArray) = if (kapali.firstOrNull() == 7.toByte()) kapali.drop(1).reversed().toByteArray() else null
    }

    private val c: Context = RuntimeEnvironment.getApplication()
    private fun ham() = c.getSharedPreferences("bulut", Context.MODE_PRIVATE).all.values.joinToString("|")

    @After
    fun temizle() {
        BulutAyarlari(c, null).sil()
    }

    @Test
    fun sifreDuzMetinSaklanmaz() {
        val a = BulutAyarlari(c, SahteKasa())
        assertEquals(BulutAyarlari.KayitSonucu.TAMAM, a.kaydet("https://boru.ornek.tr", "ali", "gizli-sifre-123"))
        assertFalse(ham(), ham().contains("gizli-sifre-123"))
        assertEquals("gizli-sifre-123", BulutAyarlari(c, SahteKasa()).sifre)
    }

    @Test
    fun guvenliDepoYoksaSifreKaydedilmez() {
        val a = BulutAyarlari(c, null)
        assertEquals(BulutAyarlari.KayitSonucu.GUVENLI_DEPO_YOK, a.kaydet("https://boru.ornek.tr", "ali", "gizli"))
        assertNull(a.adres)
        // Şifresiz sunucu yine kaydedilebilir
        assertEquals(BulutAyarlari.KayitSonucu.TAMAM, a.kaydet("https://boru.ornek.tr", "", ""))
    }

    @Test
    fun eskiDuzMetinSifreTasinirVeSilinir() {
        c.getSharedPreferences("bulut", Context.MODE_PRIVATE).edit()
            .putString("adres", "https://boru.ornek.tr/ask").putString("sifre", "eski-sifre").commit()
        assertEquals("eski-sifre", BulutAyarlari(c, SahteKasa()).sifre)
        assertFalse(ham(), ham().contains("eski-sifre"))
    }

    @Test
    fun bozukVeriSifreVermez() {
        c.getSharedPreferences("bulut", Context.MODE_PRIVATE).edit().putString("sifre_sifreli", "%%%").commit()
        assertNull(BulutAyarlari(c, SahteKasa()).sifre)
    }
}
