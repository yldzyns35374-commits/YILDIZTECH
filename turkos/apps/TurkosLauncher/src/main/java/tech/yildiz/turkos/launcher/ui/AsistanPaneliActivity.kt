package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.widget.ImageButton
import android.widget.TextView
import tech.yildiz.turkos.launcher.R

/**
 * BÖRÜ asistan paneli: TÜRKOS'ta güç/ana ekran tuşuna uzun basınca (ACTION_ASSIST) ya da
 * kulaklık düğmesiyle (VOICE_COMMAND) ekranın altında açılır.
 *
 * Güvenlik: etkinlik dışa açıktır, yani herhangi bir uygulama onu başlatabilir. Bu yüzden
 * panel mikrofonu kendiliğinden açmaz; dinleme yalnızca kullanıcı mikrofon düğmesine
 * dokununca (ve BoruService'in onay/izin akışından geçerek) başlar. Komut sonucu
 * başlatan uygulamaya dönmez; panel eylemi kendisi, kullanıcının gözü önünde yürütür.
 */
class AsistanPaneliActivity : Activity() {

    private lateinit var oturum: BoruOturumu
    private lateinit var yanit: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.asistan_paneli)
        window.setGravity(Gravity.BOTTOM)
        window.setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.WRAP_CONTENT)

        yanit = findViewById(R.id.panel_yanit)
        oturum = BoruOturumu(
            this,
            object : BoruOturumu.Dinleyici {
                override fun goster(metin: String) {
                    yanit.text = metin
                }

                // Uygulama/saat/çevirici açıldıysa panelin işi bitti.
                override fun eylemBaslatildi() = finish()
            },
        )
        // Sesli komut bağlantı gerektirmez; bağlantı yalnızca onay sonrası yeniden gönderim için.
        oturum.baglan()
        findViewById<ImageButton>(R.id.panel_mikrofon).setOnClickListener { oturum.sesliKomutBaslat() }
        findViewById<Button>(R.id.panel_kapat).setOnClickListener { finish() }
    }

    @Deprecated("Platform Activity API'si; androidx kullanılmadığı için bilinçli.")
    override fun onActivityResult(istek: Int, sonuc: Int, veri: Intent?) {
        super.onActivityResult(istek, sonuc, veri)
        oturum.sonucIsle(istek, sonuc, veri)
    }

    override fun onDestroy() {
        oturum.kapat()
        super.onDestroy()
    }
}
