package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.content.ContentUris
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.provider.CalendarContract.Instances
import android.widget.TextView
import java.time.LocalDate
import java.time.ZoneId
import java.util.concurrent.Executors
import tech.yildiz.turkos.boru.BoruAsistan
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.takvim.TakvimEtkinligi
import tech.yildiz.turkos.boru.takvim.TakvimOzeti

/**
 * Takvim okuma: "bugün takvimimde ne var". KISISEL_VERI yetkisi burada YENİDEN denetlenir, ardından
 * Android'in takvim izni (READ_CALENDAR) istenir. Yalnızca başlık, başlangıç, bitiş ve tüm gün
 * sütunları okunur (konum, katılımcı, açıklama OKUNMAZ). Hiçbir şey saklanmaz veya gönderilmez;
 * sonuç yalnızca bilgidir. Takvime yazma YOKTUR.
 */
class TakvimActivity : Activity() {
    private val arkaPlan = Executors.newSingleThreadExecutor()
    private var ilkGun = 0
    private var gunSayisi = 1

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setFinishOnTouchOutside(false)
        setContentView(TextView(this).apply { setText(R.string.takvim_bakiliyor); setPadding(48, 48, 48, 48) })
        ilkGun = intent.getIntExtra(EK_ILK_GUN, -1)
        gunSayisi = intent.getIntExtra(EK_GUN_SAYISI, -1)
        if (ilkGun !in 0..BoruAsistan.TAKVIM_AZAMI_ILK_GUN || gunSayisi !in 1..BoruAsistan.TAKVIM_AZAMI_GUN) {
            return bilgi(getString(R.string.takvim_gecersiz))
        }
        if (savedInstanceState != null) return
        if (!BoruCekirdegi.kapi(this).kontrol(Yetki.KISISEL_VERI, "takvim ekranı: takvim okuma")) {
            return bilgi(getString(R.string.rehber_izin_kapali))
        }
        if (checkSelfPermission(Manifest.permission.READ_CALENDAR) == PackageManager.PERMISSION_GRANTED) {
            oku()
        } else {
            requestPermissions(arrayOf(Manifest.permission.READ_CALENDAR), ISTEK_IZIN)
        }
    }

    override fun onRequestPermissionsResult(istek: Int, izinler: Array<out String>, sonuclar: IntArray) {
        super.onRequestPermissionsResult(istek, izinler, sonuclar)
        if (istek != ISTEK_IZIN) return
        if (sonuclar.firstOrNull() == PackageManager.PERMISSION_GRANTED) oku() else bilgi(getString(R.string.takvim_android_izni_yok))
    }

    private fun oku() {
        arkaPlan.execute {
            val bolge = ZoneId.systemDefault()
            val bugun = LocalDate.now(bolge)
            val ilk = bugun.plusDays(ilkGun.toLong())
            val metin = try {
                TakvimOzeti.ozet(sorgula(TakvimOzeti.sorguAraligi(ilk, gunSayisi, bolge)), ilk, gunSayisi, bugun, bolge)
            } catch (e: SecurityException) {
                null
            } catch (e: RuntimeException) {
                null
            }
            runOnUiThread { if (!isFinishing) bilgi(metin ?: getString(R.string.takvim_okunamadi)) }
        }
    }

    private fun sorgula(aralik: LongRange): List<TakvimEtkinligi> {
        val adres = Instances.CONTENT_URI.buildUpon().also {
            ContentUris.appendId(it, aralik.first)
            ContentUris.appendId(it, aralik.last)
        }.build()
        val liste = ArrayList<TakvimEtkinligi>()
        contentResolver.query(adres, SUTUNLAR, null, null, "${Instances.BEGIN} ASC")?.use { c ->
            val b = c.getColumnIndex(Instances.TITLE)
            val bas = c.getColumnIndex(Instances.BEGIN)
            val son = c.getColumnIndex(Instances.END)
            val tum = c.getColumnIndex(Instances.ALL_DAY)
            if (b < 0 || bas < 0 || son < 0 || tum < 0) return liste
            while (c.moveToNext() && liste.size < AZAMI_KAYIT) {
                liste += TakvimEtkinligi(c.getString(b) ?: "", c.getLong(bas), c.getLong(son), c.getInt(tum) == 1)
            }
        }
        return liste
    }

    private fun bilgi(m: String) {
        setResult(RESULT_OK, Intent().putExtras(BoruCekirdegi.bundle(Yanit.Bilgi(m))))
        finish()
    }

    override fun onDestroy() {
        arkaPlan.shutdown()
        super.onDestroy()
    }

    companion object {
        const val EK_ILK_GUN = "boru.takvim_ilk_gun"
        const val EK_GUN_SAYISI = "boru.takvim_gun_sayisi"
        private const val ISTEK_IZIN = 1
        private const val AZAMI_KAYIT = 1000
        val SUTUNLAR = arrayOf(Instances.TITLE, Instances.BEGIN, Instances.END, Instances.ALL_DAY)
    }
}
