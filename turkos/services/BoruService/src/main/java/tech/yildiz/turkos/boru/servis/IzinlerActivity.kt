package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.os.Bundle
import android.widget.LinearLayout
import android.widget.Switch
import android.widget.TextView
import tech.yildiz.turkos.boru.guvenlik.Yetki
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Kullanıcının BÖRÜ yetkilerini gördüğü, açıp kapattığı ve denetim kaydını okuduğu ekran.
 * Buradaki her değişiklik kullanıcının kendi dokunuşudur ve denetim kaydına yazılır.
 */
class IzinlerActivity : Activity() {
    private val saatBicimi = SimpleDateFormat("dd.MM HH:mm:ss", Locale.forLanguageTag("tr"))

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.izinler)
    }

    override fun onResume() {
        super.onResume()
        yenile()
    }

    private fun yenile() {
        val kapi = BoruCekirdegi.kapi(this)
        val liste = findViewById<LinearLayout>(R.id.izin_listesi)
        liste.removeAllViews()
        for (yetki in Yetki.entries) {
            val anahtar = Switch(this).apply {
                text = if (yetki.hassas) "${yetki.aciklama} (${getString(R.string.hassas)})" else yetki.aciklama
                textSize = 16f
                minHeight = (48 * resources.displayMetrics.density).toInt()
                isChecked = kapi.izinliMi(yetki)
                filterTouchesWhenObscured = true
                setOnCheckedChangeListener { _, acik ->
                    if (acik) kapi.kullaniciOnayladi(yetki) else kapi.geriAl(yetki)
                    kayitlariGoster()
                }
            }
            liste.addView(anahtar)
        }
        kayitlariGoster()
    }

    private fun kayitlariGoster() {
        val kayitlar = BoruCekirdegi.kapi(this).denetimKaydi().takeLast(100).asReversed()
        findViewById<TextView>(R.id.kayitlar).text = if (kayitlar.isEmpty()) {
            getString(R.string.kayit_yok)
        } else {
            kayitlar.joinToString("\n") {
                "${saatBicimi.format(Date(it.zamanMs))}  ${it.yetki.name}  ${it.sonuc}\n    ${it.neden}"
            }
        }
    }
}
