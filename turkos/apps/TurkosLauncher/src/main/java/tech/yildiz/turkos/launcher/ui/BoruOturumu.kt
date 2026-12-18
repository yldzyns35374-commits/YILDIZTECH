package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.net.Uri
import android.provider.AlarmClock
import android.provider.Settings
import android.view.KeyEvent
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.launcher.R
import tech.yildiz.turkos.launcher.boru.BoruAdresi
import tech.yildiz.turkos.launcher.boru.BoruIstemcisi
import tech.yildiz.turkos.launcher.boru.Seslendirici
import tech.yildiz.turkos.launcher.boru.boruYanit

/**
 * Bir ekranın BÖRÜ ile konuşmasını yönetir. Ana ekran ve asistan paneli aynı sınıfı
 * kullanır; böylece güvenlik davranışı (onay akışı, bozuk yanıtta eylemsizlik, ön planda
 * yürütme) tek yerde tanımlıdır.
 *
 *  - metni BoruService'e gönderir, sesli komut ekranını açar,
 *  - onay gerekiyorsa BoruService'in onay ekranını açar (onayı kendisi VEREMEZ),
 *  - servisin önerdiği eylemi ön planda, kullanıcı görürken yürütür.
 *
 * Etkinlik, onActivityResult'u [sonucIsle]'ye iletmelidir.
 */
class BoruOturumu(
    private val etkinlik: Activity,
    private val dinleyici: Dinleyici,
) {
    /** Oturumun etkinliğe bildirdiği olaylar. */
    interface Dinleyici {
        /** Yanıt alanında gösterilecek metin. */
        fun goster(metin: String)

        /** Başka bir ekran başlatan bir eylem yürütüldü (ör. panel kapanabilir). */
        fun eylemBaslatildi() = Unit

        /** Kullanıcı sesli komut ekranını iptal etti. */
        fun sesliIptal() = Unit
    }

    private val boru = BoruIstemcisi(etkinlik)
    private val seslendirici = Seslendirici(etkinlik)

    /** Onay bekleyen komut: onay gelince yeniden gönderilir. */
    private var bekleyenMetin: String? = null
    private var bekleyenSesli = false

    /** Rehber ekranına gönderilen mesaj metni (null: arama). Dönen sonuç bununla eşleşmelidir. */
    private var rehberMesaji: String? = null

    /** Onay bekleyen yetki: doğrudan arama reddedilirse komut yeniden gönderilir (çevirici açılır). */
    private var bekleyenYetki: Yetki? = null

    /** Arama ekranına gönderilen numara: yalnızca bu numarayla çevirici sonucu kabul edilir. */
    private var aramaNumarasi: String? = null

    /** Son sesli komutta tanınan cümle; kullanıcı BÖRÜ'nün ne duyduğunu görsün. */
    private var sonSesliMetin: String? = null

    /** false: BoruService kurulu değil veya bu uygulamanın BÖRÜ izni yok. */
    fun baglan(): Boolean = boru.baglan()

    fun kapat() {
        boru.kapat()
        seslendirici.kapat()
    }

    fun sus() = seslendirici.sus()

    fun gonder(metin: String, sesli: Boolean) {
        if (!boru.bagli) {
            dinleyici.goster(etkinlik.getString(R.string.servis_yok))
            return
        }
        boru.isle(metin) { yanit -> isle(yanit, metin, sesli) }
    }

    fun sesliKomutBaslat() {
        seslendirici.sus()
        baslatSonuclu(BoruAdresi.sesliKomut(), ISTEK_SES)
    }

    /** true: istek bu oturuma aitti ve işlendi. */
    fun sonucIsle(istek: Int, sonuc: Int, veri: Intent?): Boolean {
        when (istek) {
            ISTEK_ONAY -> {
                val metin = bekleyenMetin
                bekleyenMetin = null
                val yetki = bekleyenYetki
                bekleyenYetki = null
                if (sonuc == Activity.RESULT_OK && metin != null) {
                    gonder(metin, bekleyenSesli)
                } else if (yetki == Yetki.ARAMA_BASLATMA && metin != null) {
                    // "İzin verme" kaydedildi; aynı komut bu kez çeviriciyi açar
                    gonder(metin, bekleyenSesli)
                } else {
                    goster(etkinlik.getString(R.string.izin_reddedildi), bekleyenSesli)
                }
            }
            ISTEK_SES -> {
                if (sonuc != Activity.RESULT_OK || veri == null) {
                    dinleyici.sesliIptal()
                    return true
                }
                val metin = veri.getStringExtra(BoruAdresi.EK_METIN)
                sonSesliMetin = metin
                isle(veri.extras?.boruYanit(), metin ?: "", sesli = true)
            }
            ISTEK_REHBER -> {
                val yanit = if (sonuc == Activity.RESULT_OK) veri?.extras?.boruYanit() else null
                when {
                    sonuc != Activity.RESULT_OK -> goster(
                        etkinlik.getString(if (rehberMesaji == null) R.string.rehber_vazgecildi else R.string.mesaj_vazgecildi),
                        bekleyenSesli,
                    )
                    yanit is Yanit.Bilgi -> goster(yanit.mesaj, bekleyenSesli)
                    // Rehber ekranından YALNIZCA istenen türde eylem kabul edilir: arama istendiyse çevirici,
                    // mesaj istendiyse AYNI metinle mesaj taslağı (aramayı/göndermeyi kullanıcı yapar)
                    yanit is Yanit.Yurut && rehberSonucuUygun(yanit.eylem) -> {
                        goster(yanit.mesaj, bekleyenSesli)
                        yurut(yanit.eylem)
                    }
                    else -> goster(etkinlik.getString(R.string.yanit_bozuk), bekleyenSesli)
                }
            }
            ISTEK_ARAMA -> {
                val yanit = if (sonuc == Activity.RESULT_OK) veri?.extras?.boruYanit() else null
                val no = aramaNumarasi
                aramaNumarasi = null
                when {
                    sonuc != Activity.RESULT_OK -> goster(etkinlik.getString(R.string.rehber_vazgecildi), bekleyenSesli)
                    yanit is Yanit.Bilgi -> goster(yanit.mesaj, bekleyenSesli)
                    // Arama olmadıysa yalnızca AYNI numarayla çevirici kabul edilir
                    yanit is Yanit.Yurut && yanit.eylem is Eylem.NumaraCevir && (yanit.eylem as Eylem.NumaraCevir).numara == no -> {
                        goster(yanit.mesaj, bekleyenSesli)
                        yurut(yanit.eylem)
                    }
                    else -> goster(etkinlik.getString(R.string.yanit_bozuk), bekleyenSesli)
                }
            }
            ISTEK_BULUT, ISTEK_GORUNTU, ISTEK_TAKVIM -> {
                val yanit = if (sonuc == Activity.RESULT_OK) veri?.extras?.boruYanit() else null
                when {
                    sonuc != Activity.RESULT_OK -> goster(
                        etkinlik.getString(
                            when (istek) {
                                ISTEK_BULUT -> R.string.bulut_gonderilmedi
                                ISTEK_TAKVIM -> R.string.takvim_vazgecildi
                                else -> R.string.goruntu_vazgecildi
                            },
                        ),
                        bekleyenSesli,
                    )
                    // Bulut, görüntü ve takvim sonuçları YALNIZCA bilgidir; eylem içeren bir yanıt asla yürütülmez
                    // (ör. karekoddaki bir bağlantı ya da ele geçirilmiş bir sunucu cihazda işlem yaptıramaz).
                    yanit is Yanit.Bilgi -> goster(yanit.mesaj, bekleyenSesli)
                    else -> goster(etkinlik.getString(R.string.yanit_bozuk), bekleyenSesli)
                }
            }
            else -> return false
        }
        return true
    }

    private fun isle(yanit: Yanit?, metin: String, sesli: Boolean) {
        when (yanit) {
            null -> goster(etkinlik.getString(R.string.yanit_bozuk), sesli)
            is Yanit.Bilgi -> goster(yanit.mesaj, sesli)
            is Yanit.Yurut -> {
                bekleyenSesli = sesli
                goster(yanit.mesaj, sesli && yanit.eylem != Eylem.SesliDinlemeBaslat)
                yurut(yanit.eylem)
            }
            // Gönderilecek metni Launcher değil, BoruService'in önizleme ekranı gösterir ve gönderir.
            is Yanit.BulutOnizleme -> {
                bekleyenSesli = sesli
                goster(yanit.mesaj, sesli)
                baslatSonuclu(BoruAdresi.bulutOnizleme(yanit.kimlik), ISTEK_BULUT)
            }
            is Yanit.OnayGerekli -> {
                bekleyenMetin = metin
                bekleyenSesli = sesli
                bekleyenYetki = yanit.yetki
                goster(yanit.mesaj, sesli)
                baslatSonuclu(BoruAdresi.izinOnay(yanit.yetki.name), ISTEK_ONAY)
            }
        }
    }

    private fun goster(mesaj: String, sesli: Boolean) {
        val duyulan = sonSesliMetin
        dinleyici.goster(if (sesli && !duyulan.isNullOrBlank()) "“$duyulan”\n$mesaj" else mesaj)
        if (!sesli) sonSesliMetin = null
        if (sesli) seslendirici.konus(mesaj)
    }

    private fun rehberSonucuUygun(e: Eylem): Boolean {
        val istenen = rehberMesaji
        return if (istenen == null) e is Eylem.NumaraCevir || e is Eylem.AramaBaslat else e is Eylem.MesajTaslagi && e.metin == istenen
    }

    private fun baslatSonuclu(niyet: Intent, istek: Int) {
        try {
            etkinlik.startActivityForResult(niyet, istek)
        } catch (e: ActivityNotFoundException) {
            dinleyici.goster(etkinlik.getString(R.string.servis_yok))
        } catch (e: SecurityException) {
            dinleyici.goster(etkinlik.getString(R.string.servis_yok))
        }
    }

    // --- Eylem yürütme (ön planda, kullanıcı görürken) ---

    fun yurut(eylem: Eylem) {
        if (eylem == Eylem.SesliDinlemeBaslat) {
            sesliKomutBaslat()
            return
        }
        if (eylem is Eylem.Fener) {
            fener(eylem.acik)
            return
        }
        if (eylem is Eylem.MedyaKontrol) {
            medya(eylem.islem)
            return
        }
        if (eylem is Eylem.RehberdenAra) {
            rehberMesaji = eylem.mesaj
            baslatSonuclu(BoruAdresi.rehber(eylem.ad, eylem.mesaj), ISTEK_REHBER)
            return
        }
        if (eylem is Eylem.AramaBaslat) {
            aramaNumarasi = eylem.numara
            baslatSonuclu(BoruAdresi.arama(eylem.numara, eylem.ad), ISTEK_ARAMA)
            return
        }
        if (eylem is Eylem.TakvimOku) {
            baslatSonuclu(BoruAdresi.takvim(eylem.ilkGun, eylem.gunSayisi), ISTEK_TAKVIM)
            return
        }
        if (eylem is Eylem.GoruntuIncele) {
            baslatSonuclu(BoruAdresi.goruntu(eylem.kaynak), ISTEK_GORUNTU)
            return
        }
        val niyet: Intent? = when (eylem) {
            is Eylem.UygulamaBaslat -> etkinlik.packageManager.getLaunchIntentForPackage(eylem.uygulama.paket)
            is Eylem.AyarEkraniAc -> Intent(ayarEylemi(eylem.ayar))
            // EXTRA_SKIP_UI=false: saat uygulaması açılır, kullanıcı alarmı görür.
            is Eylem.AlarmKur -> Intent(AlarmClock.ACTION_SET_ALARM)
                .putExtra(AlarmClock.EXTRA_HOUR, eylem.saat)
                .putExtra(AlarmClock.EXTRA_MINUTES, eylem.dakika)
                .putExtra(AlarmClock.EXTRA_MESSAGE, "BÖRÜ")
                .putExtra(AlarmClock.EXTRA_SKIP_UI, false)
            is Eylem.ZamanlayiciKur -> Intent(AlarmClock.ACTION_SET_TIMER)
                .putExtra(AlarmClock.EXTRA_LENGTH, eylem.saniye)
                .putExtra(AlarmClock.EXTRA_MESSAGE, "BÖRÜ")
                .putExtra(AlarmClock.EXTRA_SKIP_UI, false)
            // ACTION_DIAL: yalnızca numara yazılır, aramayı kullanıcı başlatır. CALL_PHONE izni yok.
            is Eylem.NumaraCevir -> Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", eylem.numara, null))
            // ACTION_SENDTO: mesaj uygulaması taslakla açılır, göndermeyi kullanıcı yapar. SEND_SMS izni yok.
            is Eylem.MesajTaslagi -> Intent(Intent.ACTION_SENDTO, Uri.fromParts("smsto", eylem.numara, null))
                .putExtra("sms_body", eylem.metin)
            Eylem.SesliDinlemeBaslat, is Eylem.MedyaKontrol, is Eylem.GoruntuIncele, is Eylem.RehberdenAra,
            is Eylem.TakvimOku, is Eylem.AramaBaslat,
            is Eylem.Fener -> null
        }
        try {
            if (niyet == null) throw ActivityNotFoundException()
            etkinlik.startActivity(niyet.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            dinleyici.eylemBaslatildi()
        } catch (e: ActivityNotFoundException) {
            dinleyici.goster(etkinlik.getString(R.string.acilamadi))
        }
    }

    /** Medya tuşu olayı ve ses düzeyi: izin gerektirmez, sistem ses arayüzünü gösterir. */
    /** Arka kameranın flaşı el feneri olarak. CAMERA izni gerekmez; kamera açılmaz, görüntü alınmaz. */
    private fun fener(acik: Boolean) {
        val kamera = etkinlik.getSystemService(CameraManager::class.java)
        val kimlik = try {
            kamera?.cameraIdList?.firstOrNull { id ->
                val o = kamera.getCameraCharacteristics(id)
                o.get(CameraCharacteristics.FLASH_INFO_AVAILABLE) == true &&
                    o.get(CameraCharacteristics.LENS_FACING) == CameraCharacteristics.LENS_FACING_BACK
            } ?: kamera?.cameraIdList?.firstOrNull { kamera.getCameraCharacteristics(it).get(CameraCharacteristics.FLASH_INFO_AVAILABLE) == true }
        } catch (e: CameraAccessException) {
            null
        }
        if (kamera == null || kimlik == null) {
            dinleyici.goster(etkinlik.getString(R.string.fener_yok))
            return
        }
        try {
            kamera.setTorchMode(kimlik, acik)
        } catch (e: CameraAccessException) {
            // Kamera başka bir uygulamada kullanılıyorsa fener açılamaz
            dinleyici.goster(etkinlik.getString(R.string.fener_acilamadi))
        } catch (e: IllegalArgumentException) {
            dinleyici.goster(etkinlik.getString(R.string.fener_yok))
        }
    }

    private fun medya(islem: MedyaIslem) {
        val ses = etkinlik.getSystemService(AudioManager::class.java) ?: return
        fun tus(kod: Int) {
            ses.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, kod))
            ses.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, kod))
        }
        fun duzey(yon: Int) = try {
            ses.adjustStreamVolume(AudioManager.STREAM_MUSIC, yon, AudioManager.FLAG_SHOW_UI)
        } catch (e: SecurityException) {
            // Rahatsız Etmeyin açıkken bazı cihazlar sessize almayı reddeder
            dinleyici.goster(etkinlik.getString(R.string.acilamadi))
        }
        when (islem) {
            MedyaIslem.OYNAT -> tus(KeyEvent.KEYCODE_MEDIA_PLAY)
            MedyaIslem.DURAKLAT -> tus(KeyEvent.KEYCODE_MEDIA_PAUSE)
            MedyaIslem.SONRAKI -> tus(KeyEvent.KEYCODE_MEDIA_NEXT)
            MedyaIslem.ONCEKI -> tus(KeyEvent.KEYCODE_MEDIA_PREVIOUS)
            MedyaIslem.SES_ARTIR -> duzey(AudioManager.ADJUST_RAISE)
            MedyaIslem.SES_AZALT -> duzey(AudioManager.ADJUST_LOWER)
            MedyaIslem.SESSIZ -> duzey(AudioManager.ADJUST_MUTE)
        }
    }

    private fun ayarEylemi(ayar: Ayar): String = when (ayar) {
        Ayar.WIFI -> Settings.ACTION_WIFI_SETTINGS
        Ayar.BLUETOOTH -> Settings.ACTION_BLUETOOTH_SETTINGS
        Ayar.EKRAN -> Settings.ACTION_DISPLAY_SETTINGS
        Ayar.SES -> Settings.ACTION_SOUND_SETTINGS
        Ayar.PIL -> Settings.ACTION_BATTERY_SAVER_SETTINGS
        Ayar.KONUM -> Settings.ACTION_LOCATION_SOURCE_SETTINGS
        Ayar.GENEL -> Settings.ACTION_SETTINGS
    }

    companion object {
        const val ISTEK_ONAY = 10
        const val ISTEK_SES = 11
        const val ISTEK_BULUT = 12
        const val ISTEK_GORUNTU = 13
        const val ISTEK_REHBER = 14
        const val ISTEK_TAKVIM = 15
        const val ISTEK_ARAMA = 16
    }
}
