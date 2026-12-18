package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.content.ComponentName
import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.TextView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.shadows.ShadowLooper
import tech.yildiz.turkos.boru.IBoruBulut
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

@RunWith(RobolectricTestRunner::class)
class BulutOnizlemeTest {
    /** Sahte BoruBulut: gelen metni kaydeder. */
    private class SahteKopru(val hedefAdi: String?) : IBoruBulut.Stub() {
        val gelenler = mutableListOf<String>()
        val bitti = CountDownLatch(1)
        override fun hedef() = hedefAdi
        override fun sor(metin: String?): Bundle {
            gelenler += metin.orEmpty()
            bitti.countDown()
            return Bundle().apply { putString("yanit", "Kuantum, kübitlerle hesaplamadır.") }
        }
    }

    private lateinit var kopru: SahteKopru

    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
        kurulu(SahteKopru("boru.ornek.tr"))
    }

    private fun kurulu(k: SahteKopru) {
        kopru = k
        val ad = ComponentName(BoruCekirdegi.BULUT_PAKETI, "tech.yildiz.turkos.bulut.BulutServisi")
        shadowOf(uygulama).setComponentNameAndServiceForBindServiceForIntent(BoruCekirdegi.bulutNiyeti(), ad, k)
    }

    private fun bekleyen(metin: String) = BoruCekirdegi.asistan(uygulama).bulutKuyrugu.ekle(metin)

    private fun ac(kimlik: String?) = Robolectric.buildActivity(
        BulutOnizlemeActivity::class.java,
        Intent().apply { kimlik?.let { putExtra(BulutOnizlemeActivity.EK_KIMLIK, it) } },
    ).setup().get().also { idle() }

    private fun idle() {
        repeat(5) {
            ShadowLooper.idleMainLooper()
            Thread.sleep(30)
        }
    }

    private fun sonucYaniti(a: Activity): Yanit? = shadowOf(a).resultIntent?.extras?.yanit()

    @Test
    fun gecersizKimlikHicbirSeyGostermez() {
        for (k in listOf(null, "0123456789abcdef0123456789abcdef")) {
            val a = ac(k)
            assertTrue(a.isFinishing)
            assertTrue((sonucYaniti(a) as Yanit.Bilgi).mesaj.contains("geçerli değil"))
        }
        assertTrue(kopru.gelenler.isEmpty())
    }

    @Test
    fun onizlemeTamMetniVeHedefiGosterir() {
        val a = ac(bekleyen("Kuantum bilgisayar nedir? ali@ornek.com"))
        assertEquals("Kuantum bilgisayar nedir? ali@ornek.com", a.findViewById<TextView>(R.id.bulut_metin).text.toString())
        assertTrue(a.findViewById<TextView>(R.id.bulut_hedef).text.contains("boru.ornek.tr"))
        assertTrue(a.findViewById<TextView>(R.id.bulut_uyari).text.contains("e-posta"))
        assertTrue(a.findViewById<Button>(R.id.bulut_gonder).filterTouchesWhenObscured)
        assertTrue("onaysız hiçbir şey gitmemeli", kopru.gelenler.isEmpty())
    }

    @Test
    fun gonderYetkiyiYenidenDenetlerVeTekKullanimlik() {
        val kimlik = bekleyen("Kuantum bilgisayar nedir")
        val a = ac(kimlik)
        // Yetki kapalı (varsayılan): gönderilmez
        a.findViewById<Button>(R.id.bulut_gonder).performClick()
        idle()
        assertTrue(kopru.gelenler.isEmpty())
        assertTrue((sonucYaniti(a) as Yanit.Bilgi).mesaj.contains("izni kapalı"))
        assertNull("istek tüketildi", BoruCekirdegi.asistan(uygulama).bulutKuyrugu.bak(kimlik))
    }

    @Test
    fun onaylanincaYalnizcaGosterilenMetinGider() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.BULUT)
        val a = ac(bekleyen("Kuantum bilgisayar nedir"))
        a.findViewById<Button>(R.id.bulut_gonder).performClick()
        assertTrue(kopru.bitti.await(2, TimeUnit.SECONDS))
        idle()
        assertEquals(listOf("Kuantum bilgisayar nedir"), kopru.gelenler)
        val y = sonucYaniti(a) as Yanit.Bilgi
        assertTrue(y.mesaj, y.mesaj.contains("kübit") && y.mesaj.contains("boru.ornek.tr"))
        assertTrue(BoruCekirdegi.kapi(uygulama).denetimKaydi().last().neden.contains("bulut gönderimi: boru.ornek.tr"))
    }

    @Test
    fun gondermeIstegiSiler() {
        val kimlik = bekleyen("x")
        val a = ac(kimlik)
        a.findViewById<Button>(R.id.bulut_gonderme).performClick()
        assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
        assertNull(BoruCekirdegi.asistan(uygulama).bulutKuyrugu.bak(kimlik))
    }

    @Test
    fun sunucuAyarsizsaGonderKapali() {
        kurulu(SahteKopru(null))
        val a = ac(bekleyen("x"))
        assertFalse(a.findViewById<Button>(R.id.bulut_gonder).isEnabled)
        assertEquals(a.getString(R.string.bulut_ayarsiz), a.findViewById<TextView>(R.id.bulut_hedef).text.toString())
    }

    @Test
    fun geriTusuIstegiSiler() {
        val kimlik = bekleyen("x")
        val kontrol = Robolectric.buildActivity(
            BulutOnizlemeActivity::class.java,
            Intent().putExtra(BulutOnizlemeActivity.EK_KIMLIK, kimlik),
        ).setup()
        idle()
        kontrol.get().finish()
        kontrol.pause().stop().destroy()
        assertNull(BoruCekirdegi.asistan(uygulama).bulutKuyrugu.bak(kimlik))
        assertTrue(kopru.gelenler.isEmpty())
    }
}
