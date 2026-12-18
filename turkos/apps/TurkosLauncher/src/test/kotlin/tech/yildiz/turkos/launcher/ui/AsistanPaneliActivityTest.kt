package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.provider.AlarmClock
import android.widget.ImageButton
import android.widget.TextView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.shadows.ShadowLooper
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.protokol.Protokol
import tech.yildiz.turkos.launcher.R
import tech.yildiz.turkos.launcher.boru.BoruAdresi

@RunWith(RobolectricTestRunner::class)
class AsistanPaneliActivityTest {

    private val panel: AsistanPaneliActivity =
        Robolectric.buildActivity(AsistanPaneliActivity::class.java, Intent(Intent.ACTION_ASSIST)).setup().get()

    private val mikrofon get() = panel.findViewById<ImageButton>(R.id.panel_mikrofon)
    private val yanit get() = panel.findViewById<TextView>(R.id.panel_yanit).text.toString()

    private fun sesliSonuc(sonuc: Int, y: Yanit?) {
        mikrofon.performClick()
        val acilan = shadowOf(panel).nextStartedActivityForResult
        assertNotNull(acilan)
        assertEquals(BoruAdresi.SESLI_KOMUT, acilan.intent.component?.className)
        assertEquals(acilan.intent, shadowOf(panel).nextStartedActivity)
        val veri = y?.let { yanitim ->
            Intent().putExtras(
                Bundle().apply { Protokol.kodla(yanitim).forEach { (k, v) -> putString(Protokol.ONEK + k, v) } },
            )
        }
        shadowOf(panel).receiveResult(acilan.intent, sonuc, veri)
        ShadowLooper.idleMainLooper()
    }

    @Test
    fun androidAsistanNiyetiPaneleYonlenir() {
        val uygulama = RuntimeEnvironment.getApplication()
        for (eylem in listOf(Intent.ACTION_ASSIST, Intent.ACTION_VOICE_COMMAND)) {
            val bulunan = uygulama.packageManager.queryIntentActivities(Intent(eylem).setPackage(uygulama.packageName), 0)
            assertEquals(eylem, AsistanPaneliActivity::class.java.name, bulunan.single().activityInfo.name)
        }
    }

    @Test
    fun panelMikrofonuKendiligindenAcmaz() {
        // Dışa açık etkinlik: başka bir uygulama başlatsa bile dinleme başlamamalı.
        assertNull(shadowOf(panel).nextStartedActivity)
        assertFalse(panel.isFinishing)
        assertEquals(panel.getString(R.string.panel_ipucu), yanit)
    }

    @Test
    fun mikrofonDugmesiTapjackingeKarsiKorunur() {
        assertTrue(mikrofon.filterTouchesWhenObscured)
    }

    @Test
    fun eylemYurutulunceUygulamaAcilirVePanelKapanir() {
        sesliSonuc(Activity.RESULT_OK, Yanit.Yurut(Eylem.AlarmKur(6, 45), "Alarm 06:45"))
        assertEquals(AlarmClock.ACTION_SET_ALARM, shadowOf(panel).nextStartedActivity.action)
        assertTrue(panel.isFinishing)
    }

    @Test
    fun bilgiYanitiPaneldeGosterilirPanelAcikKalir() {
        sesliSonuc(Activity.RESULT_OK, Yanit.Bilgi("Saat 14:05."))
        assertTrue(yanit, yanit.contains("Saat 14:05."))
        assertFalse(panel.isFinishing)
    }

    @Test
    fun sesliIptaldePanelAcikKalirHicbirSeyYapilmaz() {
        sesliSonuc(Activity.RESULT_CANCELED, null)
        assertNull(shadowOf(panel).nextStartedActivity)
        assertFalse(panel.isFinishing)
    }

    @Test
    fun kapatDugmesiPaneliKapatir() {
        panel.findViewById<android.widget.Button>(R.id.panel_kapat).performClick()
        assertTrue(panel.isFinishing)
    }
}
