package tech.yildiz.turkos.boru.goruntu

import com.google.zxing.BarcodeFormat
import com.google.zxing.EncodeHintType
import com.google.zxing.MultiFormatWriter
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.random.Random

class GoruntuAnaliziTest {
    private val BEYAZ = 0xFFFFFFFF.toInt()
    private val SIYAH = 0xFF000000.toInt()

    /** ZXing kodlayıcısıyla gerçek bir kod üretip ARGB görüntüye çevirir (kenar boşluklu). */
    private fun kodGoruntusu(metin: String, bicim: BarcodeFormat = BarcodeFormat.QR_CODE, en: Int = 300, boy: Int = 300): Goruntu {
        val m = MultiFormatWriter().encode(metin, bicim, en, boy, if (bicim == BarcodeFormat.QR_CODE) mapOf(EncodeHintType.CHARACTER_SET to "UTF-8", EncodeHintType.MARGIN to 4) else emptyMap())
        val p = IntArray(m.width * m.height) { i -> if (m.get(i % m.width, i / m.width)) SIYAH else BEYAZ }
        return Goruntu(m.width, m.height, p)
    }

    private fun duz(renk: Int, en: Int = 64, boy: Int = 64) = Goruntu(en, boy, IntArray(en * boy) { renk })

    @Test
    fun karekodTurkceMetinleOkunur() {
        val s = GoruntuAnalizi.analiz(kodGoruntusu("Toplantı yarın 14:00, Çankaya"))
        assertEquals("Toplantı yarın 14:00, Çankaya", s.kod)
        assertEquals("QR_CODE", s.kodBicimi)
        assertEquals("Bu karekod şunu içeriyor: “Toplantı yarın 14:00, Çankaya”.", GoruntuAnalizi.ozet(s).substringBefore(" Baskın"))
    }

    @Test
    fun barkodOkunur() {
        val s = GoruntuAnalizi.analiz(kodGoruntusu("8690000000005", BarcodeFormat.EAN_13, 400, 120))
        assertEquals("8690000000005", s.kod)
        assertTrue(GoruntuAnalizi.ozet(s).startsWith("Bu barkod şunu içeriyor"))
    }

    @Test
    fun baglantiAcilmazYalnizcaUyarilir() {
        for (k in listOf("https://ornek.com/giris", "tel:*#06#", "intent://x#Intent;end", "javascript:alert(1)")) {
            val o = GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(kodGoruntusu(k)))
            assertTrue(o, o.contains("açmadım"))
        }
        // Düz metindeki iki nokta bağlantı sayılmaz
        assertFalse(GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(kodGoruntusu("Not: süt al"))).contains("açmadım"))
    }

    @Test
    fun wifiSifresiGosterilmez() {
        val o = GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(kodGoruntusu("WIFI:T:WPA;S:Ev\\;Ağı;P:gizli-sifre-123;;")))
        assertTrue(o, o.contains("“Ev;Ağı”"))
        assertFalse(o, o.contains("gizli-sifre-123"))
    }

    @Test
    fun gorunmezVeYonKarakterleriAtilirUzunlukSinirlanir() {
        assertEquals("abc", GoruntuAnalizi.guvenliMetin("a\u202Eb\u0007c\u200B"))
        val uzun = GoruntuAnalizi.guvenliMetin("x".repeat(1000))
        assertEquals(GoruntuAnalizi.KOD_GOSTERIM_SINIRI + 1, uzun.length)
    }

    @Test
    fun kodYoksaDurustceSoylenirVeRenkVerilir() {
        val s = GoruntuAnalizi.analiz(duz(0xFF1E5AE6.toInt()))
        assertNull(s.kod)
        assertEquals(listOf("mavi"), s.renkler)
        val o = GoruntuAnalizi.ozet(s)
        assertTrue(o, o.contains("bulamadım") && o.contains("Baskın renk: mavi") && o.contains("Nesne tanıma ve yazı okuma henüz yok"))
    }

    @Test
    fun renkAdlari() {
        val beklenen = mapOf(
            Triple(220, 30, 30) to "kırmızı", Triple(30, 180, 60) to "yeşil", Triple(240, 220, 40) to "sarı",
            Triple(245, 140, 20) to "turuncu", Triple(130, 50, 200) to "mor", Triple(250, 250, 250) to "beyaz",
            Triple(10, 10, 10) to "siyah", Triple(128, 128, 128) to "gri", Triple(110, 60, 20) to "kahverengi",
            Triple(240, 150, 190) to "pembe",
        )
        beklenen.forEach { (rgb, ad) -> assertEquals("$rgb", ad, GoruntuAnalizi.renkAdi(rgb.first, rgb.second, rgb.third)) }
    }

    @Test
    fun karanlikGoruntuUyarisi() {
        val o = GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(duz(0xFF101010.toInt())))
        assertTrue(o, o.contains("çok karanlık"))
        assertFalse(GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(duz(BEYAZ))).contains("karanlık"))
    }

    @Test
    fun rastgeleGurultuCokertmez() {
        val r = Random(7)
        repeat(50) {
            val en = r.nextInt(1, 200)
            val boy = r.nextInt(1, 200)
            GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(Goruntu(en, boy, IntArray(en * boy) { r.nextInt() })))
        }
    }

    @Test(expected = IllegalArgumentException::class)
    fun asiriBuyukGoruntuReddedilir() {
        Goruntu(5000, 1, IntArray(5000))
    }
}
