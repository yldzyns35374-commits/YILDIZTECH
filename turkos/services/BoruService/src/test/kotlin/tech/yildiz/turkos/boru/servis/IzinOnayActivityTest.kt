package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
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
import org.robolectric.shadows.ShadowAlertDialog
import org.robolectric.shadows.ShadowLooper
import tech.yildiz.turkos.boru.guvenlik.Yetki

@RunWith(RobolectricTestRunner::class)
class IzinOnayActivityTest {
    @Before
    fun hazirla() = BoruCekirdegi.testIcinSifirla()

    private fun ac(yetki: String?) = Robolectric.buildActivity(
        IzinOnayActivity::class.java,
        Intent(uygulama, IzinOnayActivity::class.java).apply { yetki?.let { putExtra(IzinOnayActivity.EK_YETKI, it) } },
    ).setup().get()

    private fun pencere(): AlertDialog = ShadowAlertDialog.getLatestAlertDialog() as AlertDialog

    @Test
    fun onaylanincaIzinYazilirVeSonucOk() {
        val a = ac("MIKROFON")
        assertTrue(pencere().isShowing)
        assertTrue("tapjacking koruması", pencere().getButton(AlertDialog.BUTTON_POSITIVE).filterTouchesWhenObscured)
        pencere().getButton(AlertDialog.BUTTON_POSITIVE).performClick()
        ShadowLooper.idleMainLooper()
        assertTrue(BoruCekirdegi.kapi(uygulama).izinliMi(Yetki.MIKROFON))
        assertEquals(Activity.RESULT_OK, shadowOf(a).resultCode)
        assertTrue(a.isFinishing)
    }

    @Test
    fun reddedilinceIzinYok() {
        val a = ac("KAMERA")
        pencere().getButton(AlertDialog.BUTTON_NEGATIVE).performClick()
        ShadowLooper.idleMainLooper()
        assertFalse(BoruCekirdegi.kapi(uygulama).izinliMi(Yetki.KAMERA))
        assertTrue("açık ret kaydedilir", BoruCekirdegi.kapi(uygulama).reddedildiMi(Yetki.KAMERA))
        assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
        assertTrue(a.isFinishing)
    }

    @Test
    fun geriTusuIleKapatmaRetSayilir() {
        val a = ac("DOSYA")
        pencere().cancel()
        ShadowLooper.idleMainLooper()
        assertFalse(BoruCekirdegi.kapi(uygulama).izinliMi(Yetki.DOSYA))
        assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
    }

    @Test
    fun gecersizYetkiPencereAcmaz() {
        for (gecersiz in listOf(null, "KOK_YETKISI", "")) {
            ShadowAlertDialog.reset()
            val a = ac(gecersiz)
            assertTrue(a.isFinishing)
            assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
            assertNull(ShadowAlertDialog.getLatestAlertDialog())
        }
    }
}
