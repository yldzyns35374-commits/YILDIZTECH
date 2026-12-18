package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.os.Bundle
import android.os.IBinder
import android.os.RemoteException
import android.view.View
import android.widget.Button
import android.widget.TextView
import java.util.concurrent.Executors
import tech.yildiz.turkos.boru.IBoruBulut
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.bulut.KisiselBilgiDenetimi
import tech.yildiz.turkos.boru.guvenlik.Yetki

/**
 * Bulut gönderim önizlemesi. İstemci yalnızca [EK_KIMLIK] verir; gönderilecek metin
 * BoruService'in kuyruğundan okunur. Böylece gösterilen ile gönderilen AYNIDIR.
 *
 * "Gönder"e basılınca: BULUT yetkisi YENİDEN denetlenir (bu arada kapatılmış olabilir),
 * istek kuyruktan alınır (tek kullanım), BoruBulut'a verilir. Sonuç her zaman [Yanit.Bilgi]'dir:
 * sunucu yanıtı hiçbir koşulda eyleme dönüşmez.
 */
class BulutOnizlemeActivity : Activity() {
    private val arkaPlan = Executors.newSingleThreadExecutor()
    private var kopru: IBoruBulut? = null
    private var hedef: String? = null
    private var kimlik: String? = null
    private var bagli = false

    private val baglanti = object : ServiceConnection {
        override fun onServiceConnected(ad: ComponentName?, binder: IBinder?) {
            val k = binder?.let { IBoruBulut.Stub.asInterface(it) } ?: return ayarsiz()
            kopru = k
            arkaPlan.execute {
                val h = try {
                    k.hedef()
                } catch (e: RemoteException) {
                    null
                } catch (e: SecurityException) {
                    null
                }
                runOnUiThread { hedefGeldi(h) }
            }
        }

        override fun onServiceDisconnected(ad: ComponentName?) {
            kopru = null
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setFinishOnTouchOutside(false)
        val k = intent.getStringExtra(EK_KIMLIK)
        val metin = k?.let { BoruCekirdegi.asistan(this).bulutKuyrugu.bak(it) }
        if (k == null || metin == null) {
            sonuc(Yanit.Bilgi(getString(R.string.bulut_suresi_doldu)))
            return
        }
        kimlik = k
        setContentView(R.layout.bulut_onizleme)
        findViewById<TextView>(R.id.bulut_metin).text = metin
        KisiselBilgiDenetimi.uyarilar(metin).takeIf { it.isNotEmpty() }?.let {
            findViewById<TextView>(R.id.bulut_uyari).apply {
                text = "Dikkat: metin ${it.joinToString(", ")} içeriyor olabilir."
                visibility = View.VISIBLE
            }
        }
        findViewById<Button>(R.id.bulut_gonderme).setOnClickListener { vazgec() }
        findViewById<Button>(R.id.bulut_gonder).setOnClickListener { gonder() }
        findViewById<Button>(R.id.bulut_ayarlar).setOnClickListener {
            startActivity(BoruCekirdegi.bulutAyarNiyeti())
            vazgec()
        }
        bagli = try {
            bindService(BoruCekirdegi.bulutNiyeti(), baglanti, Context.BIND_AUTO_CREATE)
        } catch (e: SecurityException) {
            false
        }
        if (!bagli) ayarsiz()
    }

    private fun hedefGeldi(h: String?) {
        if (isFinishing) return
        if (h == null) return ayarsiz()
        hedef = h
        findViewById<TextView>(R.id.bulut_hedef).text = getString(R.string.bulut_hedef, h)
        findViewById<Button>(R.id.bulut_gonder).isEnabled = true
    }

    private fun ayarsiz() {
        if (isFinishing) return
        findViewById<TextView>(R.id.bulut_hedef).setText(R.string.bulut_ayarsiz)
        findViewById<Button>(R.id.bulut_gonder).isEnabled = false
        if (BoruCekirdegi.bulutKurulu(this)) findViewById<Button>(R.id.bulut_ayarlar).visibility = View.VISIBLE
    }

    private fun gonder() {
        val k = kopru ?: return ayarsiz()
        val h = hedef ?: return ayarsiz()
        val metin = kimlik?.let { BoruCekirdegi.asistan(this).bulutKuyrugu.al(it) }
            ?: return sonuc(Yanit.Bilgi(getString(R.string.bulut_suresi_doldu)))
        // Yetki bu arada geri alınmış olabilir; gönderim de denetim kaydına yazılır.
        if (!BoruCekirdegi.kapi(this).kontrol(Yetki.BULUT, "bulut gönderimi: $h")) {
            return sonuc(Yanit.Bilgi("Bulut izni kapalı; hiçbir şey göndermedim."))
        }
        findViewById<Button>(R.id.bulut_gonder).isEnabled = false
        findViewById<TextView>(R.id.bulut_hedef).setText(R.string.bulut_gonderiliyor)
        arkaPlan.execute {
            val y = try {
                val b = k.sor(metin)
                b.getString(YANIT)?.let { Yanit.Bilgi("Sunucudaki BÖRÜ ($h): $it") }
                    ?: Yanit.Bilgi("Sunucuya soramadım: ${b.getString(HATA) ?: "bilinmeyen hata"}")
            } catch (e: RemoteException) {
                Yanit.Bilgi("Bulut köprüsüne ulaşılamadı.")
            } catch (e: SecurityException) {
                Yanit.Bilgi("Bulut köprüsü isteği reddetti.")
            }
            runOnUiThread { sonuc(y) }
        }
    }

    private fun vazgec() {
        kimlik?.let { BoruCekirdegi.asistan(this).bulutKuyrugu.al(it) }
        setResult(RESULT_CANCELED)
        finish()
    }

    private fun sonuc(y: Yanit.Bilgi) {
        setResult(RESULT_OK, Intent().putExtras(BoruCekirdegi.bundle(y)))
        finish()
    }

    override fun onDestroy() {
        // Geri tuşu vb. ile kapanınca istek kuyrukta beklemesin (döndürmede ise korunur).
        if (isFinishing) kimlik?.let { BoruCekirdegi.asistan(this).bulutKuyrugu.al(it) }
        if (bagli) unbindService(baglanti)
        arkaPlan.shutdownNow()
        super.onDestroy()
    }

    companion object {
        const val EK_KIMLIK = "boru.bulut_kimlik"
        private const val YANIT = "yanit"
        private const val HATA = "hata"
    }
}
