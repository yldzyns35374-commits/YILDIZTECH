package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.widget.Button
import android.widget.LinearLayout
import java.time.Duration
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import android.os.Looper
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki

@RunWith(RobolectricTestRunner::class)
class AramaActivityTest {
    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
    }

    private fun ac(numara: String, ad: String? = "Annem") = Robolectric.buildActivity(
        AramaActivity::class.java,
        Intent().putExtra(AramaActivity.EK_NUMARA, numara).apply { if (ad != null) putExtra(AramaActivity.EK_AD, ad) },
    ).setup()

    private fun yanit(a: Activity) = shadowOf(a).resultIntent.extras!!.yanit()

    private fun izinler() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.ARAMA_BASLATMA)
        shadowOf(uygulama).grantPermissions(Manifest.permission.CALL_PHONE)
    }

    @Test
    fun geriSayimdanSonraArar() {
        izinler()
        val a = ac("05551112233").get()
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofMillis(2_500))
        assertNull("geri sayım bitmeden arama yok", shadowOf(a).nextStartedActivity)
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofMillis(600))
        val arama = shadowOf(a).nextStartedActivity
        assertEquals(Intent.ACTION_CALL, arama.action)
        assertEquals("tel:05551112233", arama.data.toString())
        assertTrue((yanit(a) as Yanit.Bilgi).mesaj.contains("Annem"))
        assertTrue(BoruCekirdegi.kapi(uygulama).denetimKaydi().any { it.neden.contains("arama ekranı") })
    }

    @Test
    fun iptalEdilinceAramaz() {
        izinler()
        val a = ac("05551112233").get()
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofMillis(1_000))
        val kok = (a.findViewById<android.view.View>(android.R.id.content) as android.view.ViewGroup).getChildAt(0) as LinearLayout
        (kok.getChildAt(1) as Button).performClick()
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(5))
        assertNull(shadowOf(a).nextStartedActivity)
        assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
    }

    @Test
    fun ekrandanCikilincaAramaz() {
        izinler()
        val k = ac("05551112233")
        k.pause()
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(5))
        assertNull(shadowOf(k.get()).nextStartedActivity)
        assertEquals(Activity.RESULT_CANCELED, shadowOf(k.get()).resultCode)
    }

    @Test
    fun yetkiYoksaCeviriciyeDuser() {
        shadowOf(uygulama).grantPermissions(Manifest.permission.CALL_PHONE)
        val a = ac("05551112233").get()
        shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(5))
        assertNull(shadowOf(a).nextStartedActivity)
        assertEquals(Eylem.NumaraCevir("05551112233"), (yanit(a) as Yanit.Yurut).eylem)
    }

    @Test
    fun telefonIzniReddedilirseCeviriciyeDuser() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.ARAMA_BASLATMA)
        shadowOf(uygulama).denyPermissions(Manifest.permission.CALL_PHONE)
        val a = ac("05551112233").get()
        val istek = shadowOf(a).lastRequestedPermission
        assertEquals(Manifest.permission.CALL_PHONE, istek.requestedPermissions[0])
        a.onRequestPermissionsResult(istek.requestCode, istek.requestedPermissions, intArrayOf(-1))
        assertEquals(Eylem.NumaraCevir("05551112233"), (yanit(a) as Yanit.Yurut).eylem)
    }

    @Test
    fun ussdKoduReddedilir() {
        izinler()
        for (kotu in listOf("*#06#", "112#", "tel:112", "")) {
            val a = ac(kotu).get()
            shadowOf(Looper.getMainLooper()).idleFor(Duration.ofSeconds(5))
            assertNull(kotu, shadowOf(a).nextStartedActivity)
            assertTrue(kotu, yanit(a) is Yanit.Bilgi)
        }
    }
}
