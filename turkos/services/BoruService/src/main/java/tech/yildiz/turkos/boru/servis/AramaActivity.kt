package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki

/**
 * Doğrudan arama: "annemi ara". ARAMA_BASLATMA yetkisi burada YENİDEN denetlenir, Android'in
 * telefon izni (CALL_PHONE) istenir, ardından [GERI_SAYIM_SN] saniyelik geri sayım gösterilir:
 * yanlış duyulan bir komutun yanlış kişiyi araması kullanıcı "İptal" diyerek önlenebilir.
 *
 * Yetki ya da izin yoksa çevirici numarayla açılır (aramayı kullanıcı başlatır). Numara yalnızca
 * rakamdır (baştaki + serbest): USSD/MMI kodları (*, #) buradan çalıştırılamaz. Acil numaralarda
 * Android ACTION_CALL yerine çeviriciyi açar.
 */
class AramaActivity : Activity() {
    private val zamanlayici = Handler(Looper.getMainLooper())
    private lateinit var numara: String
    private var gosterilen: String = ""
    private var kalan = GERI_SAYIM_SN
    private lateinit var yazi: TextView
    private var bitti = false

    private val tik = object : Runnable {
        override fun run() {
            if (bitti) return
            kalan--
            if (kalan <= 0) ara() else {
                guncelle()
                zamanlayici.postDelayed(this, 1000)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setFinishOnTouchOutside(false)
        numara = intent.getStringExtra(EK_NUMARA)?.takeIf { NUMARA.matches(it) }
            ?: return bitir(Yanit.Bilgi(getString(R.string.rehber_gecersiz)))
        gosterilen = intent.getStringExtra(EK_AD)?.take(60)?.takeIf { it.isNotBlank() }?.let { "$it ($numara)" } ?: numara
        yazi = TextView(this).apply { textSize = 20f; gravity = Gravity.CENTER; setPadding(48, 48, 48, 24) }
        val iptal = Button(this).apply {
            setText(R.string.iptal)
            textSize = 18f
            setOnClickListener { vazgec() }
        }
        setContentView(
            LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(24, 24, 24, 24)
                addView(yazi)
                addView(iptal)
            },
        )
        if (!BoruCekirdegi.kapi(this).kontrol(Yetki.ARAMA_BASLATMA, "arama ekranı: doğrudan arama")) {
            return cevirici(getString(R.string.arama_yetki_kapali))
        }
        if (checkSelfPermission(Manifest.permission.CALL_PHONE) == PackageManager.PERMISSION_GRANTED) {
            geriSay()
        } else {
            requestPermissions(arrayOf(Manifest.permission.CALL_PHONE), ISTEK_IZIN)
        }
    }

    override fun onRequestPermissionsResult(istek: Int, izinler: Array<out String>, sonuclar: IntArray) {
        super.onRequestPermissionsResult(istek, izinler, sonuclar)
        if (istek != ISTEK_IZIN) return
        if (sonuclar.firstOrNull() == PackageManager.PERMISSION_GRANTED) geriSay() else cevirici(getString(R.string.arama_android_izni_yok))
    }

    private fun geriSay() {
        kalan = GERI_SAYIM_SN
        guncelle()
        zamanlayici.postDelayed(tik, 1000)
    }

    private fun guncelle() {
        yazi.text = getString(R.string.arama_geri_sayim, gosterilen, kalan)
    }

    private fun ara() {
        if (bitti) return
        try {
            startActivity(Intent(Intent.ACTION_CALL, Uri.fromParts("tel", numara, null)))
            bitir(Yanit.Bilgi(getString(R.string.arama_basladi, gosterilen)))
        } catch (e: ActivityNotFoundException) {
            cevirici(getString(R.string.arama_baslatilamadi))
        } catch (e: SecurityException) {
            cevirici(getString(R.string.arama_baslatilamadi))
        }
    }

    /** Doğrudan arama olmadı: çevirici numarayla açılır (aramayı kullanıcı başlatır). */
    private fun cevirici(neden: String) = bitir(Yanit.Yurut(Eylem.NumaraCevir(numara), "$neden $numara çeviricide hazır."))

    private fun bitir(y: Yanit) {
        bitti = true
        zamanlayici.removeCallbacks(tik)
        setResult(RESULT_OK, Intent().putExtras(BoruCekirdegi.bundle(y)))
        finish()
    }

    private fun vazgec() {
        bitti = true
        zamanlayici.removeCallbacks(tik)
        setResult(RESULT_CANCELED)
        finish()
    }

    // Kullanıcı başka yere geçerse (ana tuş, gelen arama) arama başlamaz
    override fun onPause() {
        super.onPause()
        if (!bitti && !isChangingConfigurations && zamanlayici.hasCallbacks(tik)) vazgec()
    }

    override fun onDestroy() {
        zamanlayici.removeCallbacks(tik)
        super.onDestroy()
    }

    companion object {
        const val EK_NUMARA = "boru.arama_numara"
        const val EK_AD = "boru.arama_ad"
        const val GERI_SAYIM_SN = 3
        private const val ISTEK_IZIN = 1
        private val NUMARA = Regex("\\+?[0-9]{3,15}")
    }
}
