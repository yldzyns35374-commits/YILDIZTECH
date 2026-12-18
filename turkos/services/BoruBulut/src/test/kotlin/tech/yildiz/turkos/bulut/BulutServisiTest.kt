package tech.yildiz.turkos.bulut

import android.os.Binder
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import tech.yildiz.turkos.boru.IBoruBulut

@RunWith(RobolectricTestRunner::class)
class BulutServisiTest {
    private val uygulama = RuntimeEnvironment.getApplication()

    private fun baglan(): IBoruBulut =
        IBoruBulut.Stub.asInterface(Robolectric.buildService(BulutServisi::class.java).create().get().onBind(null))

    @Test(expected = SecurityException::class)
    fun izinsizCagiranReddedilir() {
        shadowOf(uygulama).denyPermissions(BulutServisi.IZIN)
        baglan().sor("x")
    }

    @Test(expected = SecurityException::class)
    fun izinliAmaBoruServiceOlmayanReddedilir() {
        // Ör. Launcher aynı anahtarla imzalı olsa bile önizlemeyi atlayıp doğrudan gönderemez
        shadowOf(uygulama).grantPermissions(BulutServisi.IZIN)
        shadowOf(uygulama.packageManager).setPackagesForUid(Binder.getCallingUid(), "tech.yildiz.turkos.launcher")
        baglan().sor("x")
    }

    @Test
    fun boruServiceAyarsizsaHataAlir() {
        shadowOf(uygulama).grantPermissions(BulutServisi.IZIN)
        shadowOf(uygulama.packageManager).setPackagesForUid(Binder.getCallingUid(), BulutServisi.BORU_SERVIS)
        val b = baglan()
        assertNull(b.hedef())
        assertEquals("Sunucu ayarlanmamış.", b.sor("x").getString(BulutServisi.HATA))
    }

    @Test
    fun ayarYalnizcaHttpsKabulEder() {
        val a = BulutAyarlari(uygulama)
        assertEquals(BulutAyarlari.KayitSonucu.ADRES_GECERSIZ, a.kaydet("http://boru.ornek.tr", "u", "s"))
        assertEquals(BulutAyarlari.KayitSonucu.TAMAM, a.kaydet("https://boru.ornek.tr", "u", ""))
        assertEquals("https://boru.ornek.tr/ask", a.adres)
        shadowOf(uygulama).grantPermissions(BulutServisi.IZIN)
        shadowOf(uygulama.packageManager).setPackagesForUid(Binder.getCallingUid(), BulutServisi.BORU_SERVIS)
        assertEquals("boru.ornek.tr", baglan().hedef())
    }
}
