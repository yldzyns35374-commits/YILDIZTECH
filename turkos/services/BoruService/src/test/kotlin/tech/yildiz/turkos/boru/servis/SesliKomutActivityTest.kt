package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.pm.PackageManager
import android.os.Bundle
import android.speech.RecognitionSupport
import android.speech.SpeechRecognizer
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.android.controller.ActivityController
import org.robolectric.annotation.Config
import org.robolectric.shadows.ShadowAlertDialog
import org.robolectric.shadows.ShadowLooper
import org.robolectric.shadows.ShadowSpeechRecognizer
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.ses.SesTanima

/**
 * Sesli komut akışının JVM üzerindeki uçtan uca testi. Gerçek mikrofon yok:
 * konuşma tanıyıcı Robolectric gölgesiyle taklit edilir.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class SesliKomutActivityTest {

    @Before
    fun hazirla() {
        BoruCekirdegi.testIcinSifirla()
        ShadowSpeechRecognizer.reset()
        ShadowAlertDialog.reset()
        sahteUygulamaEkle("Kamera", "com.android.camera2")
        tanimaHizmetiEkle()
    }

    private val kapi get() = BoruCekirdegi.kapi(uygulama)

    private fun androidIzni(var_: Boolean) {
        if (var_) {
            shadowOf(uygulama).grantPermissions(Manifest.permission.RECORD_AUDIO)
        } else {
            shadowOf(uygulama).denyPermissions(Manifest.permission.RECORD_AUDIO)
        }
    }

    private fun ac(): ActivityController<SesliKomutActivity> =
        Robolectric.buildActivity(SesliKomutActivity::class.java).setup().also { ShadowLooper.idleMainLooper() }

    private fun enSonTanici() = shadowOf(ShadowSpeechRecognizer.getLatestSpeechRecognizer())

    /** API 33+: geçici tanıyıcıya "kurulu diller" yanıtı verir. */
    private fun cihazUstuDilleri(vararg diller: String) {
        val destek = RecognitionSupport.Builder().apply { diller.forEach { addInstalledOnDeviceLanguage(it) } }.build()
        enSonTanici().triggerSupportResult(destek)
        ShadowLooper.idleMainLooper()
    }

    private fun sonuc(vararg adaylar: String) = Bundle().apply {
        putStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION, arrayListOf(*adaylar))
    }

    private fun pencere() = ShadowAlertDialog.getLatestAlertDialog() as AlertDialog?

    private fun yanitVeMetin(a: Activity): Pair<Yanit?, String?> {
        val s = shadowOf(a)
        assertEquals(Activity.RESULT_OK, s.resultCode)
        return s.resultIntent.extras!!.yanit() to s.resultIntent.getStringExtra(SesliKomutActivity.EK_METIN)
    }

    @Test
    fun boruOnayiYoksaOnceOnaySorulurVeMikrofonAcilmaz() {
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(false)
        val a = ac().get()
        val p = pencere()
        assertNotNull("önce BÖRÜ onayı sorulmalı", p)
        p!!
        assertTrue(p.isShowing)
        p.getButton(AlertDialog.BUTTON_NEGATIVE).performClick()
        ShadowLooper.idleMainLooper()
        assertTrue(a.isFinishing)
        assertEquals(Activity.RESULT_CANCELED, shadowOf(a).resultCode)
        assertEquals(false, kapi.izinliMi(Yetki.MIKROFON))
        // Hiç dinleme başlatılmadı
        assertEquals(null, ShadowSpeechRecognizer.getLatestSpeechRecognizer())
    }

    @Test
    fun cihazUstuTurkceIleKomutCalisir() {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(true)
        val a = ac().get()
        cihazUstuDilleri("en-US", "tr-TR")

        val tanici = enSonTanici()
        val niyet = tanici.lastRecognizerIntent
        assertEquals(SesTanima.DIL, niyet.getStringExtra("android.speech.extra.LANGUAGE"))
        tanici.triggerOnResults(sonuc("kamerayı aç"))
        ShadowLooper.idleMainLooper()

        val (yanit, metin) = yanitVeMetin(a)
        assertEquals("kamerayı aç", metin)
        val eylem = (yanit as Yanit.Yurut).eylem as Eylem.UygulamaBaslat
        assertEquals("com.android.camera2", eylem.uygulama.paket)
        // Ağ tanıma onayı hiç istenmedi
        assertEquals(null, pencere())
    }

    @Test
    fun cihazUstuTurkceYoksaAgIcinAyriOnayIstenir() {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(true)
        val a = ac().get()
        cihazUstuDilleri("en-US")

        val p = pencere()!!
        assertTrue(p.isShowing)
        p.getButton(AlertDialog.BUTTON_POSITIVE).performClick()
        ShadowLooper.idleMainLooper()
        assertTrue(kapi.izinliMi(Yetki.AG_SES_TANIMA))

        enSonTanici().triggerOnResults(sonuc("saat kaç"))
        ShadowLooper.idleMainLooper()
        val (yanit, metin) = yanitVeMetin(a)
        assertEquals("saat kaç", metin)
        assertTrue(yanit is Yanit.Bilgi)
    }

    @Test
    fun cihazUstuDilHatasindaAgOnayinaGecilir() {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(true)
        ac()
        cihazUstuDilleri("tr-TR")
        enSonTanici().triggerOnError(SesTanima.HATA_DIL_KULLANILAMIYOR)
        ShadowLooper.idleMainLooper()
        assertTrue("ağ onayı sorulmalı", pencere()?.isShowing == true)
        assertEquals(false, kapi.izinliMi(Yetki.AG_SES_TANIMA))
    }

    @Test
    fun androidIzniReddedilirseBilgiDoner() {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        androidIzni(false)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(false)
        val a = ac().get()
        val istek = shadowOf(a).lastRequestedPermission
        assertTrue(istek.requestedPermissions.contains(Manifest.permission.RECORD_AUDIO))
        a.onRequestPermissionsResult(
            istek.requestCode,
            arrayOf(Manifest.permission.RECORD_AUDIO),
            intArrayOf(PackageManager.PERMISSION_DENIED),
        )
        val (yanit, metin) = yanitVeMetin(a)
        assertEquals(null, metin)
        assertTrue(yanit is Yanit.Bilgi)
    }

    @Test
    fun ekranGizlenirseDinlemeIptalEdilir() {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        kapi.kullaniciOnayladi(Yetki.AG_SES_TANIMA)
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(false)
        val kontrol = ac()
        val tanici = ShadowSpeechRecognizer.getLatestSpeechRecognizer()
        assertNotNull("dinleme başlamış olmalı", tanici)
        kontrol.pause().stop()
        assertTrue(kontrol.get().isFinishing)
        assertEquals(Activity.RESULT_CANCELED, shadowOf(kontrol.get()).resultCode)
        kontrol.destroy()
        assertTrue("tanıyıcı kapatılmalı", shadowOf(tanici).isDestroyed)
    }

    @Test
    fun tanimaHatasiKullaniciyaAnlasilirMesajVerir() {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        kapi.kullaniciOnayladi(Yetki.AG_SES_TANIMA)
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(false)
        val a = ac().get()
        enSonTanici().triggerOnError(SesTanima.HATA_ESLESME_YOK)
        ShadowLooper.idleMainLooper()
        val (yanit, _) = yanitVeMetin(a)
        assertTrue((yanit as Yanit.Bilgi).mesaj.startsWith(SesTanima.hataMesaji(SesTanima.HATA_ESLESME_YOK)))
    }

    private fun agModundaAc(): Activity {
        kapi.kullaniciOnayladi(Yetki.MIKROFON)
        kapi.kullaniciOnayladi(Yetki.AG_SES_TANIMA)
        androidIzni(true)
        ShadowSpeechRecognizer.setIsOnDeviceRecognitionAvailable(false)
        return ac().get()
    }

    /** Vivo V50 Lite: varsayılan hizmet ağ hatası verdi. Diğer kurulu hizmet (Google) sırayla denenmeli. */
    @Test
    fun hizmetAgHatasiVerirseSonrakiHizmetDenenir() {
        tanimaHizmetiEkle("com.google.android.tts", "com.google.android.apps.speech.tts.googletts.service.GoogleTTSRecognitionService")
        val a = agModundaAc()
        val ilk = ShadowSpeechRecognizer.getLatestSpeechRecognizer()
        shadowOf(ilk).triggerOnError(SesTanima.HATA_AG)
        ShadowLooper.idleMainLooper()
        assertTrue("ilk hatada bitmemeli", !a.isFinishing)
        val ikinci = ShadowSpeechRecognizer.getLatestSpeechRecognizer()
        assertTrue("yeni tanıyıcı oluşturulmalı", ikinci !== ilk)
        assertTrue("eskisi kapatılmalı", shadowOf(ilk).isDestroyed)
        shadowOf(ikinci).triggerOnResults(sonuc("kamerayı aç"))
        ShadowLooper.idleMainLooper()
        assertTrue(yanitVeMetin(a).first is Yanit.Yurut)
    }

    @Test
    fun butunHizmetlerBasarisizsaTeknikBilgiVerilir() {
        val a = agModundaAc() // varsayılan + com.ornek.tanima
        repeat(2) {
            shadowOf(ShadowSpeechRecognizer.getLatestSpeechRecognizer()).triggerOnError(SesTanima.HATA_SUNUCU)
            ShadowLooper.idleMainLooper()
        }
        val m = (yanitVeMetin(a).first as Yanit.Bilgi).mesaj
        assertTrue(m, m.startsWith(SesTanima.hataMesaji(SesTanima.HATA_SUNUCU)))
        assertTrue(m, m.contains("hata 4") && m.contains("varsayılan") && m.contains("com.ornek.tanima"))
    }

    @Test
    fun duyulmadiysaBaskaHizmetDenenmez() {
        tanimaHizmetiEkle("com.google.android.tts")
        val a = agModundaAc()
        enSonTanici().triggerOnError(SesTanima.HATA_KONUSMA_ZAMAN_ASIMI)
        ShadowLooper.idleMainLooper()
        assertTrue(a.isFinishing)
    }
}
