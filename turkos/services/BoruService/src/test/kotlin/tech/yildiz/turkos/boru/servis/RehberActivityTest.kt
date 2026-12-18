package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.ContentProvider
import android.content.ContentValues
import android.content.Intent
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.provider.ContactsContract
import android.provider.ContactsContract.CommonDataKinds.Phone
import org.junit.Assert.assertEquals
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
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki

@RunWith(RobolectricTestRunner::class)
class RehberActivityTest {
    /** Sahte rehber: istenen sütunlar dışında bir şey istenmediğini de kaydeder. */
    class SahteRehber : ContentProvider() {
        override fun onCreate() = true
        override fun query(uri: Uri, p: Array<out String>?, s: String?, a: Array<out String>?, o: String?): Cursor {
            sonSutunlar = p?.toList()
            sorguSayisi++
            return MatrixCursor(arrayOf(Phone.DISPLAY_NAME, Phone.NUMBER)).apply {
                addRow(arrayOf("Annem", "0555 111 22 33"))
                addRow(arrayOf("Ahmet Yılmaz", "05001112233"))
                addRow(arrayOf("Ahmet Kaya", "+90 500 444 55 66"))
            }
        }
        override fun getType(uri: Uri): String? = null
        override fun insert(uri: Uri, v: ContentValues?): Uri? = null
        override fun delete(uri: Uri, s: String?, a: Array<out String>?) = 0
        override fun update(uri: Uri, v: ContentValues?, s: String?, a: Array<out String>?) = 0

        companion object {
            var sonSutunlar: List<String>? = null
            var sorguSayisi = 0
        }
    }

    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
        ShadowAlertDialog.reset()
        SahteRehber.sorguSayisi = 0
        Robolectric.setupContentProvider(SahteRehber::class.java, ContactsContract.AUTHORITY)
    }

    private fun ac(ad: String) = Robolectric.buildActivity(RehberActivity::class.java, Intent().putExtra(RehberActivity.EK_AD, ad))
        .setup().get().also { bekle() }

    private fun bekle() = repeat(10) {
        ShadowLooper.idleMainLooper()
        Thread.sleep(20)
    }

    private fun yanit(a: Activity) = shadowOf(a).resultIntent.extras!!.yanit()

    @Test
    fun kisiselVeriOnayiYoksaRehberOkunmaz() {
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CONTACTS)
        val a = ac("annemi")
        assertTrue((yanit(a) as Yanit.Bilgi).mesaj.contains("izni kapalı"))
        assertEquals(0, SahteRehber.sorguSayisi)
    }

    @Test
    fun androidIzniReddedilirseRehberOkunmaz() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).denyPermissions(Manifest.permission.READ_CONTACTS)
        val a = ac("annemi")
        val istek = shadowOf(a).lastRequestedPermission
        assertEquals(Manifest.permission.READ_CONTACTS, istek.requestedPermissions[0])
        a.onRequestPermissionsResult(istek.requestCode, istek.requestedPermissions, intArrayOf(-1))
        bekle()
        assertTrue((yanit(a) as Yanit.Bilgi).mesaj.contains("Rehber izni verilmedi"))
        assertEquals(0, SahteRehber.sorguSayisi)
    }

    @Test
    fun tekEslesmeCeviriciyiNumarayla() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CONTACTS)
        val a = ac("annemi")
        assertEquals(Eylem.NumaraCevir("05551112233"), (yanit(a) as Yanit.Yurut).eylem)
        assertEquals("yalnızca ad ve numara okunur", listOf(Phone.DISPLAY_NAME, Phone.NUMBER), SahteRehber.sonSutunlar)
        assertTrue(BoruCekirdegi.kapi(uygulama).denetimKaydi().any { it.neden.contains("rehber ekranı") })
    }

    @Test
    fun birdenCokEslesmedeKullaniciSecer() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CONTACTS)
        val a = ac("ahmedi")
        assertNull("seçmeden sonuç yok", shadowOf(a).resultIntent)
        val p = ShadowAlertDialog.getLatestAlertDialog() as AlertDialog
        assertEquals(2, p.listView.adapter.count)
        shadowOf(p).clickOnItem(1)
        bekle()
        assertEquals(Eylem.NumaraCevir("+905004445566"), (yanit(a) as Yanit.Yurut).eylem)
    }

    @Test
    fun bulunamazsaBilgi() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CONTACTS)
        val a = ac("mehmedi")
        assertTrue((yanit(a) as Yanit.Bilgi).mesaj.contains("bulamadım"))
    }

    @Test
    fun mesajIcinTaslakDoner() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CONTACTS)
        val a = Robolectric.buildActivity(
            RehberActivity::class.java,
            Intent().putExtra(RehberActivity.EK_AD, "anneme").putExtra(RehberActivity.EK_MESAJ, "Geliyorum"),
        ).setup().get().also { bekle() }
        assertEquals(Eylem.MesajTaslagi("05551112233", "Geliyorum"), (yanit(a) as Yanit.Yurut).eylem)
    }

    @Test
    fun dogrudanAramaIzniVarsaAramaBaslat() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KISISEL_VERI)
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.ARAMA_BASLATMA)
        shadowOf(uygulama).grantPermissions(Manifest.permission.READ_CONTACTS)
        assertEquals(Eylem.AramaBaslat("05551112233", "Annem"), (yanit(ac("annemi")) as Yanit.Yurut).eylem)
    }
}
