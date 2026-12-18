package tech.yildiz.turkos.boru.servis

import android.view.View
import android.view.WindowManager
import android.widget.TextView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import tech.yildiz.turkos.boru.IBoruService
import tech.yildiz.turkos.boru.Yanit

/**
 * Hafızanın servis tarafı. Robolectric'te Android Keystore YOKTUR: bu, "anahtar üretilemeyen
 * cihaz" durumunu sınar (özel hafıza güvenli biçimde devre dışı kalmalı). Keystore'lu gerçek
 * davranış cihazda doğrulanmalıdır (docs/05, V3 elle testleri).
 */
@RunWith(RobolectricTestRunner::class)
class HafizaServisTest {
    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
        shadowOf(uygulama).grantPermissions(BoruCekirdegi.IZIN_BORU)
    }

    private fun baglan(): IBoruService =
        IBoruService.Stub.asInterface(Robolectric.buildService(BoruService::class.java).create().get().onBind(null))

    private fun IBoruService.soyle(m: String) = (isle(m).yanit() as Yanit.Bilgi).mesaj

    @Test
    fun genelHafizaSurecYenidenBasladigindaKalir() {
        baglan().soyle("hatırla: arabayı B2 katına park ettim")
        BoruCekirdegi.testIcinSifirla() // süreç yeniden başlamış gibi
        assertTrue(baglan().soyle("ne hatırlıyorsun").contains("arabayı B2 katına park ettim"))
    }

    @Test
    fun keystoreYoksaOzelKayitYazilmazVeCokmez() {
        val y = baglan().soyle("özel olarak hatırla kapı şifresi 4512")
        assertTrue(y, y.contains("kullanılamıyor"))
        assertEquals(0, BoruCekirdegi.ozelHafiza(uygulama).sayi())
        assertFalse("özel içerik genel hafızaya düşmemeli", BoruCekirdegi.hafiza(uygulama).hepsi().any { "4512" in it.metin })
    }

    @Test
    fun ozelHafizaEkraniGuvenliPencereVeBosDurum() {
        val ekran = Robolectric.buildActivity(OzelHafizaActivity::class.java).setup().get()
        assertTrue(
            "FLAG_SECURE olmalı (ekran görüntüsü yok)",
            ekran.window.attributes.flags and WindowManager.LayoutParams.FLAG_SECURE != 0,
        )
        assertEquals(ekran.getString(R.string.ozel_bos), ekran.findViewById<TextView>(R.id.ozel_durum).text.toString())
        assertEquals(View.GONE, ekran.findViewById<View>(R.id.ozel_kilidi_ac).visibility)
    }

    @Test
    fun ozelHafizaEkraniDisaAcikDegil() {
        val bilgi = uygulama.packageManager.getActivityInfo(
            android.content.ComponentName(uygulama, OzelHafizaActivity::class.java),
            0,
        )
        assertFalse(bilgi.exported)
    }

    @Test
    fun izinlerEkraniGenelHafizayiGosterir() {
        BoruCekirdegi.hafiza(uygulama).ekle(tech.yildiz.turkos.boru.hafiza.HafizaKaydi(1, "süt al"))
        val ekran = Robolectric.buildActivity(IzinlerActivity::class.java).setup().get()
        assertTrue(ekran.findViewById<TextView>(R.id.genel_hafiza).text.contains("süt al"))
    }

    @Test
    fun kisayolKaliciVeIzinlerEkranindaGorunur() {
        sahteUygulamaEkle("Kamera", "com.android.camera2")
        assertTrue(baglan().soyle("öğret: foto = kamera aç").startsWith("Öğrendim"))
        BoruCekirdegi.testIcinSifirla()
        assertTrue(baglan().isle("foto").yanit() is Yanit.Yurut)
        val ekran = Robolectric.buildActivity(IzinlerActivity::class.java).setup().get()
        assertTrue(ekran.findViewById<TextView>(R.id.kisayollar).text.contains("foto → kamera aç"))
    }

    @Test
    fun hafizadanSoruServisUzerindenYanitlanir() {
        val boru = baglan()
        boru.soyle("hatırla: arabayı B2 katına park ettim")
        assertTrue(boru.soyle("arabam nerede").contains("B2"))
    }
}
