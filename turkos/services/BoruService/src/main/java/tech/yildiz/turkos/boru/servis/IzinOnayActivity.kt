package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.app.AlertDialog
import android.os.Bundle
import tech.yildiz.turkos.boru.guvenlik.Yetki

/**
 * İstemci (ör. Launcher) bir OnayGerekli yanıtı aldığında bu ekranı
 * startActivityForResult ile açar. Sonuç: RESULT_OK = kullanıcı onayladı.
 */
class IzinOnayActivity : Activity() {
    private var pencere: AlertDialog? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val yetki = intent.getStringExtra(EK_YETKI)?.let { ad -> Yetki.entries.firstOrNull { it.name == ad } }
        if (yetki == null) {
            setResult(RESULT_CANCELED)
            finish()
            return
        }
        val isteyen = callingPackage ?: "bir uygulama"
        pencere = OnayPenceresi.goster(this, yetki, "BÖRÜ, $isteyen üzerinden verdiğin komut için iznini istiyor.") {
            setResult(if (it) RESULT_OK else RESULT_CANCELED)
            finish()
        }
    }

    override fun onDestroy() {
        // Döndürmede pencere sızmasın; yeni örnek onCreate'te yeniden gösterir.
        pencere?.setOnCancelListener(null)
        pencere?.dismiss()
        super.onDestroy()
    }

    companion object {
        const val EK_YETKI = "boru.yetki"
    }
}
