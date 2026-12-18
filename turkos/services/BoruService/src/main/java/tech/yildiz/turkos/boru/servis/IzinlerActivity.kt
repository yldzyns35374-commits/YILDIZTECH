package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.os.Bundle
import android.widget.Button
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
        findViewById<Button>(R.id.ozel_hafizayi_ac).setOnClickListener {
            startActivity(Intent(this, OzelHafizaActivity::class.java))
        }
        findViewById<Button>(R.id.genel_hafizayi_sil).setOnClickListener { genelHafizayiSilOnayi() }
        findViewById<Button>(R.id.kisayollari_sil).setOnClickListener { kisayollariSilOnayi() }
        findViewById<Button>(R.id.bulut_sunucu_ayarlari).apply {
            visibility = if (BoruCekirdegi.bulutKurulu(this@IzinlerActivity)) android.view.View.VISIBLE else android.view.View.GONE
            setOnClickListener { startActivity(BoruCekirdegi.bulutAyarNiyeti()) }
        }
    }

    private fun kisayollariGoster() {
        val liste = BoruCekirdegi.kisayollar(this).hepsi()
        findViewById<TextView>(R.id.kisayollar).text = if (liste.isEmpty()) {
            getString(R.string.kisayol_yok)
        } else {
            liste.joinToString("\n") { "• ${it.tetik} → ${it.komut}" }
        }
        findViewById<Button>(R.id.kisayollari_sil).isEnabled = liste.isNotEmpty()
    }

    private fun kisayollariSilOnayi() {
        AlertDialog.Builder(this)
            .setTitle(R.string.kisayollari_sil)
            .setMessage(R.string.kisayollari_sil_aciklama)
            .setNegativeButton(R.string.izin_verme, null)
            .setPositiveButton(R.string.sil) { _, _ ->
                BoruCekirdegi.kisayollar(this).temizle()
                kisayollariGoster()
            }
            .show()
            .getButton(AlertDialog.BUTTON_POSITIVE).filterTouchesWhenObscured = true
    }

    private fun genelHafizaGoster() {
        val kayitlar = BoruCekirdegi.hafiza(this).hepsi().asReversed()
        findViewById<TextView>(R.id.genel_hafiza).text = if (kayitlar.isEmpty()) {
            getString(R.string.genel_hafiza_bos)
        } else {
            kayitlar.joinToString("\n") { "• ${it.metin}" }
        }
        findViewById<Button>(R.id.genel_hafizayi_sil).isEnabled = kayitlar.isNotEmpty()
    }

    private fun genelHafizayiSilOnayi() {
        AlertDialog.Builder(this)
            .setTitle(R.string.genel_hafizayi_sil)
            .setMessage(R.string.genel_hafizayi_sil_aciklama)
            .setNegativeButton(R.string.izin_verme, null)
            .setPositiveButton(R.string.sil) { _, _ ->
                BoruCekirdegi.hafiza(this).temizle()
                genelHafizaGoster()
            }
            .show()
            .getButton(AlertDialog.BUTTON_POSITIVE).filterTouchesWhenObscured = true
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
        genelHafizaGoster()
        kisayollariGoster()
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
