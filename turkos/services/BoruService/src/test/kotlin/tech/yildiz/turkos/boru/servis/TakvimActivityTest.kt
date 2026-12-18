package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.content.ContentProvider
import android.content.ContentValues
import android.content.Intent
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.provider.CalendarContract
import android.provider.CalendarContract.Instances
import java.time.LocalDate
import java.time.ZoneId
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.shadows.ShadowLooper
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki

@RunWith(RobolectricTestRunner::class)
class TakvimActivityTest {
    /** Sahte takvim: istenen sütunları ve adresi kaydeder; bugün 10:00'da bir etkinlik döndürür. */
    class SahteTakvim : ContentProvider() {
        override fun onCreate() = true
        override fun query(uri: Uri, p: Array<out String>?, s: String?, a: Array<out String>?, o: String?): Cursor {
            sonSutunlar = p?.toList()
            sonAdres = uri
            sorguSayisi++
            val bas = LocalDate.now().atTime(10, 0).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
            return MatrixCursor(arrayOf(Instances.TITLE, Instances.BEGIN, Instances.END, Instances.ALL_DAY)).apply {
                addRow(arrayOf<Any?>("Diş hekimi", bas, bas + 1_800_000, 0))
            }
        }
        override fun getType(uri: Uri): String? = null
        override fun insert(uri: Uri, v: ContentValues?): Uri? = null
        override fun delete(uri: Uri, s: String?, a: Array<out String>?) = 0
        override fun update(uri: Uri, v: ContentValues?, s: String?, a: Array<out String>?) = 0

        companion object {
            var sonSutunlar: List<String>? = null
            var sonAdres: Uri? = null
            var sorguSayisi = 0
        }
    }

    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
        SahteTakvim.sorguSayisi = 0
        Robolectric.setupContentProvider(SahteTakvim::class.java, CalendarContract.AUTHORITY)
    }

    private fun ac(ilk: Int, gun: Int) = Robolectric.buildActivity(
        TakvimActivity::class.java,
        Intent().putExtra(TakvimActivity.EK_ILK_GUN, ilk).putExtra(TakvimActivity.EK_GUN_SAYISI, gun),
    ).setup().get().also { bekle() }

    private fun bekle() = repeat(10) {
        ShadowLooper.idleMainLooper()
        Thread.sleep(20)
    }

    private fun mesaj(a: Activity) = (shadowOf(a).resultIntent.extras!!.yanit() as Yanit.Bilgi).mesaj

    @Test
    fun kisiselVeriOnayiYoksaTakvimOkunmaz() {
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CALENDAR)
        assertTrue(mesaj(ac(0, 1)).contains("izni kapalı"))
        assertEquals(0, SahteTakvim.sorguSayisi)
    }

    @Test
    fun androidIzniReddedilirseTakvimOkunmaz() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).denyPermissions(Manifest.permission.READ_CALENDAR)
        val a = ac(0, 1)
        val istek = shadowOf(a).lastRequestedPermission
        assertEquals(Manifest.permission.READ_CALENDAR, istek.requestedPermissions[0])
        a.onRequestPermissionsResult(istek.requestCode, istek.requestedPermissions, intArrayOf(-1))
        bekle()
        assertTrue(mesaj(a).contains("Takvim izni verilmedi"))
        assertEquals(0, SahteTakvim.sorguSayisi)
    }

    @Test
    fun bugununEtkinligiYalnizcaGerekliSutunlarla() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CALENDAR)
        val a = ac(0, 1)
        assertEquals("Bugün 1 etkinlik var:\n• 10:00–10:30 Diş hekimi", mesaj(a))
        assertEquals(listOf(Instances.TITLE, Instances.BEGIN, Instances.END, Instances.ALL_DAY), SahteTakvim.sonSutunlar)
        assertTrue(SahteTakvim.sonAdres.toString().startsWith(Instances.CONTENT_URI.toString()))
        assertTrue(BoruCekirdegi.kapi(uygulama).denetimKaydi().any { it.neden.contains("takvim ekranı") })
    }

    @Test
    fun yarinBugununEtkinliginiGostermez() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CALENDAR)
        assertEquals("Yarın takviminde etkinlik yok.", mesaj(ac(1, 1)))
    }

    @Test
    fun gecersizAralikReddedilir() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CALENDAR)
        assertTrue(mesaj(ac(0, 30)).contains("geçersiz"))
        assertTrue(mesaj(ac(-1, 1)).contains("geçersiz"))
        assertEquals(0, SahteTakvim.sorguSayisi)
    }
}
