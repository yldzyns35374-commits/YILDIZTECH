package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.content.Intent
import android.net.Uri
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
import org.robolectric.Shadows.shadowOf
import org.robolectric.shadows.ShadowLooper
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.protokol.Protokol
import tech.yildiz.turkos.launcher.R
import tech.yildiz.turkos.launcher.boru.BoruAdresi

/**
 * Başlatıcının BÖRÜ yanıtlarını nasıl yürüttüğünü JVM üzerinde sınar.
 * Sesli komut ekranının döndürdüğü sonuç taklit edilir; servis bağlantısı gerekmez.
 */
@RunWith(RobolectricTestRunner::class)
class AnaEkranActivityTest {

    private val etkinlik: AnaEkranActivity =
        Robolectric.buildActivity(AnaEkranActivity::class.java).setup().get()

    private val yanitAlani get() = etkinlik.findViewById<TextView>(R.id.boru_yanit).text.toString()

    private fun bundle(y: Yanit) = Bundle().apply {
        Protokol.kodla(y).forEach { (k, v) -> putString(Protokol.ONEK + k, v) }
    }

    /** Sonuç bekleyen başlatmayı alır; Robolectric bunu ayrıca genel kuyrukta da tutar, oradan da düşülür. */
    private fun sonucBekleyenBaslatma(): org.robolectric.shadows.ShadowActivity.IntentForResult {
        val acilan = shadowOf(etkinlik).nextStartedActivityForResult
        assertNotNull("sonuç bekleyen bir ekran açılmalı", acilan)
        assertEquals(acilan.intent, shadowOf(etkinlik).nextStartedActivity)
        return acilan
    }

    /** Mikrofona basar, sesli komut ekranının açıldığını doğrular ve verilen sonucu geri döndürür. */
    private fun sesliKomut(sonuc: Int, veri: Intent?) {
        etkinlik.findViewById<ImageButton>(R.id.boru_mikrofon).performClick()
        val acilan = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.SESLI_KOMUT, acilan.intent.component?.className)
        assertEquals(BoruAdresi.PAKET, acilan.intent.component?.packageName)
        assertEquals(BoruOturumu.ISTEK_SES, acilan.requestCode)
        shadowOf(etkinlik).receiveResult(acilan.intent, sonuc, veri)
        ShadowLooper.idleMainLooper()
    }

    private fun sesliYanit(y: Yanit, duyulan: String) =
        sesliKomut(Activity.RESULT_OK, Intent().putExtras(bundle(y)).putExtra(BoruAdresi.EK_METIN, duyulan))

    @Test
    fun alarmSaatUygulamasindaGorunurKurulur() {
        sesliYanit(Yanit.Yurut(Eylem.AlarmKur(7, 30), "Alarm 07:30 için kuruluyor."), "yarın 7 buçukta uyandır")
        val niyet = shadowOf(etkinlik).nextStartedActivity
        assertEquals(AlarmClock.ACTION_SET_ALARM, niyet.action)
        assertEquals(7, niyet.getIntExtra(AlarmClock.EXTRA_HOUR, -1))
        assertEquals(30, niyet.getIntExtra(AlarmClock.EXTRA_MINUTES, -1))
        // Kullanıcı saat uygulamasında alarmı görmeli: sessizce kurulmaz
        assertFalse(niyet.getBooleanExtra(AlarmClock.EXTRA_SKIP_UI, true))
        // BÖRÜ'nün ne duyduğu gösterilir
        assertTrue(yanitAlani, yanitAlani.contains("yarın 7 buçukta uyandır"))
    }

    @Test
    fun zamanlayiciSaniyeIleKurulur() {
        sesliYanit(Yanit.Yurut(Eylem.ZamanlayiciKur(300), "5 dakikalık zamanlayıcı"), "5 dakika say")
        val niyet = shadowOf(etkinlik).nextStartedActivity
        assertEquals(AlarmClock.ACTION_SET_TIMER, niyet.action)
        assertEquals(300, niyet.getIntExtra(AlarmClock.EXTRA_LENGTH, -1))
        assertFalse(niyet.getBooleanExtra(AlarmClock.EXTRA_SKIP_UI, true))
    }

    @Test
    fun aramaYalnizcaNumarayiYazarAramaBaslatmaz() {
        sesliYanit(Yanit.Yurut(Eylem.NumaraCevir("05551234567"), "Numara yazıldı."), "05551234567 ara")
        val niyet = shadowOf(etkinlik).nextStartedActivity
        assertEquals(Intent.ACTION_DIAL, niyet.action)
        assertEquals(Uri.fromParts("tel", "05551234567", null), niyet.data)
        assertNull("başka bir şey başlatılmamalı", shadowOf(etkinlik).nextStartedActivity)
    }

    @Test
    fun hassasYanitOnayEkraniniAcarRetteHicbirSeyYapmaz() {
        sesliYanit(Yanit.OnayGerekli(Yetki.KISISEL_VERI, "Rehber için izin gerekiyor."), "rehberimi göster")
        val onay = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.IZIN_ONAY, onay.intent.component?.className)
        assertEquals("KISISEL_VERI", onay.intent.getStringExtra(BoruAdresi.EK_YETKI))
        assertEquals(BoruOturumu.ISTEK_ONAY, onay.requestCode)

        shadowOf(etkinlik).receiveResult(onay.intent, Activity.RESULT_CANCELED, null)
        ShadowLooper.idleMainLooper()
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.izin_reddedildi)))
        assertNull(shadowOf(etkinlik).nextStartedActivity)
    }

    @Test
    fun sesliKomutIptalindeHicbirSeyOlmaz() {
        val once = yanitAlani
        sesliKomut(Activity.RESULT_CANCELED, null)
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertEquals(once, yanitAlani)
    }

    @Test
    fun bozukYanittaTahminleEylemYapilmaz() {
        // Geçerli bir alarm yanıtı, saati geçersiz değere bozulmuş
        val veri = bundle(Yanit.Yurut(Eylem.AlarmKur(7, 0), "Alarm"))
        veri.putString(Protokol.ONEK + "saat", "99")
        val bozuk = Intent().putExtras(veri)
        sesliKomut(Activity.RESULT_OK, bozuk)
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.yanit_bozuk)))
    }

    @Test
    fun ayarEkraniAcilir() {
        sesliYanit(Yanit.Yurut(Eylem.AyarEkraniAc(tech.yildiz.turkos.boru.komut.Ayar.WIFI), "Wi-Fi ayarları"), "wifi ayarlarını aç")
        assertEquals(android.provider.Settings.ACTION_WIFI_SETTINGS, shadowOf(etkinlik).nextStartedActivity.action)
    }

    @Test
    fun kuruluOlmayanUygulamaIcinAcilamadiDenir() {
        val yok = tech.yildiz.turkos.boru.komut.Uygulama("Hayalet", "com.ornek.yok")
        sesliYanit(Yanit.Yurut(Eylem.UygulamaBaslat(yok), "Hayalet açılıyor."), "hayaleti aç")
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertEquals(etkinlik.getString(R.string.acilamadi), yanitAlani)
    }

    @Test
    fun servisBosBinderVerirseCokmezVeServisYokDer() {
        // Robolectric bağlanmaya boş binder döndürür: gerçek cihazda bozuk/sahte servis durumu.
        etkinlik.findViewById<android.widget.EditText>(R.id.boru_girdi).setText("kamera aç")
        etkinlik.findViewById<android.widget.Button>(R.id.boru_gonder).performClick()
        assertEquals(etkinlik.getString(R.string.servis_yok), yanitAlani)
        assertNull(shadowOf(etkinlik).nextStartedActivity)
    }

    // --- Bulut ---

    private fun bulutOnizlemesiAc(): org.robolectric.shadows.ShadowActivity.IntentForResult {
        sesliYanit(Yanit.BulutOnizleme("0123456789abcdef0123456789abcdef", "Kuantum nedir", "Sorayım mı?"), "Kuantum nedir")
        val acilan = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.BULUT_ONIZLEME, acilan.intent.component?.className)
        assertEquals("0123456789abcdef0123456789abcdef", acilan.intent.getStringExtra(BoruAdresi.EK_BULUT_KIMLIK))
        // Metin istemciden önizlemeye TAŞINMAZ; önizleme BoruService'in kuyruğundan okur
        assertNull(acilan.intent.getStringExtra("boru.gonderilecek"))
        assertEquals(BoruOturumu.ISTEK_BULUT, acilan.requestCode)
        return acilan
    }

    @Test
    fun bulutYanitiYalnizcaMetinOlarakGosterilir() {
        val acilan = bulutOnizlemesiAc()
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, Intent().putExtras(bundle(Yanit.Bilgi("Sunucudaki BÖRÜ: kuantum..."))))
        ShadowLooper.idleMainLooper()
        assertTrue(yanitAlani, yanitAlani.contains("Sunucudaki BÖRÜ"))
    }

    @Test
    fun bulutSonucundaEylemAslaYurutulmez() {
        val acilan = bulutOnizlemesiAc()
        val sahte = Intent().putExtras(bundle(Yanit.Yurut(Eylem.NumaraCevir("05551234567"), "aranıyor")))
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, sahte)
        ShadowLooper.idleMainLooper()
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.yanit_bozuk)))
    }

    @Test
    fun bulutVazgecilinceGonderilmediDenir() {
        val acilan = bulutOnizlemesiAc()
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_CANCELED, null)
        ShadowLooper.idleMainLooper()
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.bulut_gonderilmedi)))
    }

    // --- Görüntü ---

    @Test
    fun goruntuSonucuYalnizcaBilgiOlarakGosterilir() {
        sesliYanit(Yanit.Yurut(Eylem.GoruntuIncele(GoruntuKaynagi.KAMERA), "Kamerayla çek, bakayım."), "karekodu oku")
        val acilan = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.GORUNTU, acilan.intent.component?.className)
        assertEquals("kamera", acilan.intent.getStringExtra(BoruAdresi.EK_GORUNTU_KAYNAGI))
        assertEquals(BoruOturumu.ISTEK_GORUNTU, acilan.requestCode)
        // Eylem içeren bir sonuç (ör. karekoddan gelen bağlantı) asla yürütülmez
        val sahte = Intent().putExtras(bundle(Yanit.Yurut(Eylem.NumaraCevir("05551234567"), "x")))
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, sahte)
        ShadowLooper.idleMainLooper()
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.yanit_bozuk)))

        sesliYanit(Yanit.Yurut(Eylem.GoruntuIncele(GoruntuKaynagi.GALERI), "Bir fotoğraf seç."), "bu resimde ne var")
        val ikinci = sonucBekleyenBaslatma()
        shadowOf(etkinlik).receiveResult(ikinci.intent, Activity.RESULT_OK, Intent().putExtras(bundle(Yanit.Bilgi("Bu karekod şunu içeriyor: “x”."))))
        ShadowLooper.idleMainLooper()
        assertTrue(yanitAlani, yanitAlani.contains("karekod"))
    }

    @Test
    fun goruntudenVazgecilince() {
        sesliYanit(Yanit.Yurut(Eylem.GoruntuIncele(GoruntuKaynagi.KAMERA), "x"), "kamerayla bak")
        val acilan = sonucBekleyenBaslatma()
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_CANCELED, null)
        ShadowLooper.idleMainLooper()
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.goruntu_vazgecildi)))
    }

    // --- Rehber ---

    @Test
    fun rehberdenYalnizcaCeviriciKabulEdilir() {
        sesliYanit(Yanit.Yurut(Eylem.RehberdenAra("annemi"), "Rehberde bakıyorum…"), "annemi ara")
        val acilan = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.REHBER, acilan.intent.component?.className)
        assertEquals("annemi", acilan.intent.getStringExtra(BoruAdresi.EK_REHBER_AD))
        // Çevirici dışında bir eylem (ör. uygulama başlatma) reddedilir
        val sahte = Intent().putExtras(bundle(Yanit.Yurut(Eylem.AyarEkraniAc(tech.yildiz.turkos.boru.komut.Ayar.WIFI), "x")))
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, sahte)
        ShadowLooper.idleMainLooper()
        assertNull(shadowOf(etkinlik).nextStartedActivity)

        sesliYanit(Yanit.Yurut(Eylem.RehberdenAra("annemi"), "x"), "annemi ara")
        val ikinci = sonucBekleyenBaslatma()
        val iyi = Intent().putExtras(bundle(Yanit.Yurut(Eylem.NumaraCevir("05551112233"), "Annem: çeviricide hazır.")))
        shadowOf(etkinlik).receiveResult(ikinci.intent, Activity.RESULT_OK, iyi)
        ShadowLooper.idleMainLooper()
        val cevirici = shadowOf(etkinlik).nextStartedActivity
        assertEquals(Intent.ACTION_DIAL, cevirici.action)
        assertEquals("tel:05551112233", cevirici.data.toString())
    }

    // --- Takvim ---

    @Test
    fun takvimSonucuYalnizcaBilgi() {
        sesliYanit(Yanit.Yurut(Eylem.TakvimOku(1, 1), "Takvime bakıyorum…"), "yarın takvimimde ne var")
        val acilan = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.TAKVIM, acilan.intent.component?.className)
        assertEquals(1, acilan.intent.getIntExtra(BoruAdresi.EK_TAKVIM_ILK_GUN, -1))
        assertEquals(1, acilan.intent.getIntExtra(BoruAdresi.EK_TAKVIM_GUN_SAYISI, -1))
        assertEquals(BoruOturumu.ISTEK_TAKVIM, acilan.requestCode)
        val sahte = Intent().putExtras(bundle(Yanit.Yurut(Eylem.NumaraCevir("05551234567"), "x")))
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, sahte)
        ShadowLooper.idleMainLooper()
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.yanit_bozuk)))

        sesliYanit(Yanit.Yurut(Eylem.TakvimOku(0, 1), "x"), "takvimim")
        val ikinci = sonucBekleyenBaslatma()
        shadowOf(etkinlik).receiveResult(ikinci.intent, Activity.RESULT_OK, Intent().putExtras(bundle(Yanit.Bilgi("Bugün 1 etkinlik var"))))
        ShadowLooper.idleMainLooper()
        assertTrue(yanitAlani, yanitAlani.contains("Bugün 1 etkinlik var"))
    }

    // --- Mesaj taslağı ---

    @Test
    fun mesajTaslagiSmsUygulamasiniAcarGondermez() {
        sesliYanit(Yanit.Yurut(Eylem.MesajTaslagi("05551112233", "Geliyorum"), "x"), "0555 111 22 33'e mesaj at Geliyorum")
        val acilan = shadowOf(etkinlik).nextStartedActivity
        assertEquals(Intent.ACTION_SENDTO, acilan.action)
        assertEquals("smsto:05551112233", acilan.data.toString())
        assertEquals("Geliyorum", acilan.getStringExtra("sms_body"))
    }

    @Test
    fun rehberdenMesajYalnizcaAyniMetinleKabulEdilir() {
        sesliYanit(Yanit.Yurut(Eylem.RehberdenAra("anneme", "Geliyorum"), "Rehberde bakıyorum…"), "anneme mesaj at Geliyorum")
        val acilan = sonucBekleyenBaslatma()
        assertEquals("Geliyorum", acilan.intent.getStringExtra(BoruAdresi.EK_REHBER_MESAJ))
        // Mesaj istendiyse çevirici ya da başka metinli taslak kabul edilmez
        for (sahte in listOf(Eylem.NumaraCevir("05551112233"), Eylem.MesajTaslagi("05551112233", "Başka metin"))) {
            shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, Intent().putExtras(bundle(Yanit.Yurut(sahte, "x"))))
            ShadowLooper.idleMainLooper()
            assertNull(shadowOf(etkinlik).nextStartedActivity)
        }
        val iyi = Intent().putExtras(bundle(Yanit.Yurut(Eylem.MesajTaslagi("05551112233", "Geliyorum"), "Annem: taslak hazır.")))
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, iyi)
        ShadowLooper.idleMainLooper()
        assertEquals("smsto:05551112233", shadowOf(etkinlik).nextStartedActivity.data.toString())

        // Arama istendiyse mesaj taslağı kabul edilmez
        sesliYanit(Yanit.Yurut(Eylem.RehberdenAra("annemi"), "x"), "annemi ara")
        val arama = sonucBekleyenBaslatma()
        assertNull(arama.intent.getStringExtra(BoruAdresi.EK_REHBER_MESAJ))
        shadowOf(etkinlik).receiveResult(arama.intent, Activity.RESULT_OK, Intent().putExtras(bundle(Yanit.Yurut(Eylem.MesajTaslagi("05551112233", ""), "x"))))
        ShadowLooper.idleMainLooper()
        assertNull(shadowOf(etkinlik).nextStartedActivity)
    }

    // --- Doğrudan arama ---

    @Test
    fun dogrudanAramaBoruServiceEkranindanYapilir() {
        sesliYanit(Yanit.Yurut(Eylem.AramaBaslat("05551112233", "Annem"), "Annem aranıyor…"), "annemi ara")
        val acilan = sonucBekleyenBaslatma()
        assertEquals(BoruAdresi.ARAMA, acilan.intent.component?.className)
        assertEquals("05551112233", acilan.intent.getStringExtra(BoruAdresi.EK_ARAMA_NUMARA))
        assertEquals(BoruOturumu.ISTEK_ARAMA, acilan.requestCode)
        // Launcher kendisi ACTION_CALL başlatmaz (telefon izni yok)
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        // Arama olmadıysa başka numarayla çevirici kabul edilmez
        val sahte = Intent().putExtras(bundle(Yanit.Yurut(Eylem.NumaraCevir("09001234567"), "x")))
        shadowOf(etkinlik).receiveResult(acilan.intent, Activity.RESULT_OK, sahte)
        ShadowLooper.idleMainLooper()
        assertNull(shadowOf(etkinlik).nextStartedActivity)
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.yanit_bozuk)))

        sesliYanit(Yanit.Yurut(Eylem.AramaBaslat("05551112233"), "x"), "0555 111 22 33 ara")
        val ikinci = sonucBekleyenBaslatma()
        val ayni = Intent().putExtras(bundle(Yanit.Yurut(Eylem.NumaraCevir("05551112233"), "Telefon izni verilmedi.")))
        shadowOf(etkinlik).receiveResult(ikinci.intent, Activity.RESULT_OK, ayni)
        ShadowLooper.idleMainLooper()
        assertEquals(Intent.ACTION_DIAL, shadowOf(etkinlik).nextStartedActivity.action)
    }

    @Test
    fun rehberdenAramaBaslatKabulEdilir() {
        sesliYanit(Yanit.Yurut(Eylem.RehberdenAra("annemi"), "x"), "annemi ara")
        val rehber = sonucBekleyenBaslatma()
        val sonuc = Intent().putExtras(bundle(Yanit.Yurut(Eylem.AramaBaslat("05551112233", "Annem"), "Annem aranıyor…")))
        shadowOf(etkinlik).receiveResult(rehber.intent, Activity.RESULT_OK, sonuc)
        ShadowLooper.idleMainLooper()
        assertEquals(BoruAdresi.ARAMA, sonucBekleyenBaslatma().intent.component?.className)
    }

    // --- Fener ---

    @Test
    fun fenerArkaFlasiAcipKapatir() {
        val kamera = etkinlik.getSystemService(android.hardware.camera2.CameraManager::class.java)
        fun ozellik(yuz: Int, flas: Boolean) = org.robolectric.shadows.ShadowCameraCharacteristics.newCameraCharacteristics().also {
            val g = shadowOf(it)
            g.set(android.hardware.camera2.CameraCharacteristics.LENS_FACING, yuz)
            g.set(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE, flas)
        }
        shadowOf(kamera).addCamera("0", ozellik(android.hardware.camera2.CameraCharacteristics.LENS_FACING_FRONT, true))
        shadowOf(kamera).addCamera("1", ozellik(android.hardware.camera2.CameraCharacteristics.LENS_FACING_BACK, true))
        sesliYanit(Yanit.Yurut(Eylem.Fener(true), "Fener açılıyor."), "feneri aç")
        assertTrue("arka flaş", shadowOf(kamera).getTorchMode("1"))
        assertNull("kamera uygulaması açılmaz", shadowOf(etkinlik).nextStartedActivity)
        sesliYanit(Yanit.Yurut(Eylem.Fener(false), "Fener kapatılıyor."), "feneri kapat")
        assertTrue(!shadowOf(kamera).getTorchMode("1"))
    }

    @Test
    fun flassizCihazdaBilgi() {
        sesliYanit(Yanit.Yurut(Eylem.Fener(true), "Fener açılıyor."), "feneri aç")
        assertTrue(yanitAlani, yanitAlani.contains(etkinlik.getString(R.string.fener_yok)))
    }
}
