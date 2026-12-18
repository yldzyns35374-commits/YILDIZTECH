package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.provider.MediaStore
import com.google.zxing.BarcodeFormat
import com.google.zxing.qrcode.QRCodeWriter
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
import org.robolectric.annotation.GraphicsMode
import org.robolectric.shadows.ShadowLooper
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.FileNotFoundException

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class GoruntuActivityTest {
    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
    }

    private fun ac(kaynak: String?) = Robolectric.buildActivity(
        GoruntuActivity::class.java,
        Intent().apply { kaynak?.let { putExtra(GoruntuActivity.EK_KAYNAK, it) } },
    ).setup().get()

    private fun bekle() = repeat(20) {
        ShadowLooper.idleMainLooper()
        Thread.sleep(25)
    }

    private fun bilgi(a: Activity): String {
        assertEquals(Activity.RESULT_OK, shadowOf(a).resultCode)
        return (shadowOf(a).resultIntent.extras!!.yanit() as Yanit.Bilgi).mesaj
    }

    /** Gerçek bir karekod içeren PNG baytları. */
    private fun karekodPng(metin: String): ByteArray {
        val m = QRCodeWriter().encode(metin, BarcodeFormat.QR_CODE, 300, 300)
        val bmp = Bitmap.createBitmap(m.width, m.height, Bitmap.Config.ARGB_8888)
        for (y in 0 until m.height) for (x in 0 until m.width) bmp.setPixel(x, y, if (m.get(x, y)) -0x1000000 else -0x1)
        return ByteArrayOutputStream().also { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
    }

    @Test
    fun gecersizKaynakReddedilir() {
        val a = ac("ekran")
        assertTrue(bilgi(a).contains("geçersiz"))
        assertNull(shadowOf(a).nextStartedActivity)
    }

    @Test
    fun yetkiKapaliysaKameraAcilmazVeKaydaGecer() {
        val a = ac("kamera")
        assertTrue(bilgi(a), bilgi(a).contains("izni kapalı"))
        assertNull(shadowOf(a).nextStartedActivity)
        assertTrue(BoruCekirdegi.kapi(a).denetimKaydi().last().let { it.yetki == Yetki.KAMERA && it.sonuc == "reddedildi" })
    }

    @Test
    fun kameraYetkisiGaleriyiAcmaz() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KAMERA)
        val a = ac("galeri")
        assertTrue(bilgi(a).contains("izni kapalı"))
    }

    @Test
    fun kameraIleKarekodCihazdaOkunurVeDosyaSilinir() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KAMERA)
        val a = ac("kamera")
        val niyet = shadowOf(a).nextStartedActivityForResult.intent
        assertEquals(MediaStore.ACTION_IMAGE_CAPTURE, niyet.action)
        @Suppress("DEPRECATION")
        assertEquals(GoruntuSaglayici.URI, niyet.getParcelableExtra<Uri>(MediaStore.EXTRA_OUTPUT))
        assertTrue(niyet.flags and Intent.FLAG_GRANT_WRITE_URI_PERMISSION != 0)

        // Kamera uygulaması dosyayı sağlayıcı üzerinden yazar
        uygulama.contentResolver.openOutputStream(GoruntuSaglayici.URI)!!.use { it.write(karekodPng("Merhaba TÜRKOS")) }
        assertTrue(GoruntuSaglayici.dosya(uygulama).exists())

        shadowOf(a).receiveResult(niyet, Activity.RESULT_OK, null)
        bekle()
        val m = bilgi(a)
        assertTrue(m, m.contains("“Merhaba TÜRKOS”"))
        assertFalse("görüntü saklanmamalı", GoruntuSaglayici.dosya(uygulama).exists())
    }

    @Test
    fun galeridenSecilenFotograftakiBaglantiAcilmaz() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.DOSYA)
        val a = ac("galeri")
        val niyet = shadowOf(a).nextStartedActivityForResult.intent
        assertEquals(MediaStore.ACTION_PICK_IMAGES, niyet.action)
        assertEquals(niyet, shadowOf(a).nextStartedActivity) // seçici; kuyruktan düş
        val secilen = Uri.parse("content://media/picker/0/1")
        shadowOf(uygulama.contentResolver).registerInputStreamSupplier(secilen) { ByteArrayInputStream(karekodPng("https://ornek.com/x")) }
        shadowOf(a).receiveResult(niyet, Activity.RESULT_OK, Intent().setData(secilen))
        bekle()
        val m = bilgi(a)
        assertTrue(m, m.contains("açmadım"))
        assertNull("bağlantı açılmamalı", shadowOf(a).nextStartedActivity)
    }

    @Test
    fun bozukGoruntuCokertmez() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.DOSYA)
        val a = ac("galeri")
        val niyet = shadowOf(a).nextStartedActivityForResult.intent
        val secilen = Uri.parse("content://media/picker/0/2")
        shadowOf(uygulama.contentResolver).registerInputStreamSupplier(secilen) { ByteArrayInputStream(byteArrayOf(1, 2, 3)) }
        shadowOf(a).receiveResult(niyet, Activity.RESULT_OK, Intent().setData(secilen))
        bekle()
        assertTrue(bilgi(a).contains("okunamadı"))
    }

    @Test
    fun vazgecilinceDosyaSilinir() {
        BoruCekirdegi.kapi(uygulama).kullaniciOnayladi(Yetki.KAMERA)
        val a = ac(GoruntuKaynagi.KAMERA.kod)
        val niyet = shadowOf(a).nextStartedActivityForResult.intent
        GoruntuSaglayici.dosya(uygulama).apply { parentFile!!.mkdirs(); writeText("x") }
        shadowOf(a).receiveResult(niyet, Activity.RESULT_CANCELED, null)
        assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
        assertFalse(GoruntuSaglayici.dosya(uygulama).exists())
    }

    @Test(expected = FileNotFoundException::class)
    fun saglayiciBaskaDosyaVermez() {
        uygulama.contentResolver.openInputStream(Uri.parse("content://${GoruntuSaglayici.YETKI}/../shared_prefs/x.xml"))
    }
}
