package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.provider.ContactsContract.CommonDataKinds.Phone
import android.widget.TextView
import java.util.concurrent.Executors
import tech.yildiz.turkos.boru.BoruAsistan
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.rehber.RehberEslestirme
import tech.yildiz.turkos.boru.rehber.RehberKaydi

/**
 * İsimle arama: "annemi ara". KISISEL_VERI yetkisi burada YENİDEN denetlenir, ardından Android'in
 * rehber izni (READ_CONTACTS) istenir. Rehber yalnızca bu ekranda, yalnızca ad + numara olarak
 * okunur; eşleştirme cihazda yapılır, hiçbir şey saklanmaz veya gönderilmez.
 *
 * "anneme mesaj at …" için de kullanılır: alıcı bulununca mesaj TASLAĞI açılır (gönderen kullanıcıdır).
 *
 * Sonuç: tek eşleşme → çevirici numarayla açılır (ACTION_DIAL; aramayı kullanıcı başlatır),
 * birden çok → kullanıcı listeden seçer, hiç → bilgi. Rehbere yazma YOKTUR.
 */
class RehberActivity : Activity() {
    private val arkaPlan = Executors.newSingleThreadExecutor()
    private var ad: String = ""

    /** null: arama; değilse alıcı bulununca mesaj taslağı açılır (mesajı kullanıcı gönderir). */
    private var mesaj: String? = null
    private var pencere: AlertDialog? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setFinishOnTouchOutside(false)
        setContentView(TextView(this).apply { setText(R.string.rehber_bakiliyor); setPadding(48, 48, 48, 48) })
        ad = intent.getStringExtra(EK_AD)?.take(60)?.takeIf { it.isNotBlank() }
            ?: return bilgi(getString(R.string.rehber_gecersiz))
        mesaj = intent.getStringExtra(EK_MESAJ)
        if ((mesaj?.length ?: 0) > BoruAsistan.MESAJ_SINIRI) return bilgi(getString(R.string.rehber_gecersiz))
        if (savedInstanceState != null) return
        if (!BoruCekirdegi.kapi(this).kontrol(Yetki.KISISEL_VERI, "rehber ekranı: isimle arama")) {
            return bilgi(getString(R.string.rehber_izin_kapali))
        }
        if (checkSelfPermission(Manifest.permission.READ_CONTACTS) == PackageManager.PERMISSION_GRANTED) {
            ara()
        } else {
            requestPermissions(arrayOf(Manifest.permission.READ_CONTACTS), ISTEK_IZIN)
        }
    }

    override fun onRequestPermissionsResult(istek: Int, izinler: Array<out String>, sonuclar: IntArray) {
        super.onRequestPermissionsResult(istek, izinler, sonuclar)
        if (istek != ISTEK_IZIN) return
        if (sonuclar.firstOrNull() == PackageManager.PERMISSION_GRANTED) ara() else bilgi(getString(R.string.rehber_android_izni_yok))
    }

    private fun ara() {
        arkaPlan.execute {
            val bulunan = try {
                RehberEslestirme.bul(ad, oku())
            } catch (e: SecurityException) {
                null
            } catch (e: RuntimeException) {
                null
            }
            runOnUiThread { sonuc(bulunan) }
        }
    }

    /** Yalnızca ad ve numara sütunları okunur. */
    private fun oku(): List<RehberKaydi> {
        val liste = ArrayList<RehberKaydi>()
        contentResolver.query(Phone.CONTENT_URI, arrayOf(Phone.DISPLAY_NAME, Phone.NUMBER), null, null, null)?.use { c ->
            val adS = c.getColumnIndex(Phone.DISPLAY_NAME)
            val noS = c.getColumnIndex(Phone.NUMBER)
            if (adS < 0 || noS < 0) return liste
            while (c.moveToNext() && liste.size < AZAMI_KAYIT) {
                val a = c.getString(adS) ?: continue
                val n = c.getString(noS) ?: continue
                liste += RehberKaydi(a, n)
            }
        }
        return liste
    }

    private fun sonuc(bulunan: List<RehberKaydi>?) {
        if (isFinishing) return
        when {
            bulunan == null -> bilgi(getString(R.string.rehber_okunamadi))
            bulunan.isEmpty() -> bilgi(getString(R.string.rehber_bulunamadi, ad))
            bulunan.size == 1 -> cevir(bulunan[0])
            else -> pencere = AlertDialog.Builder(this)
                .setTitle(getString(if (mesaj == null) R.string.rehber_sec else R.string.rehber_mesaj_sec, ad))
                .setItems(bulunan.map { "${it.ad}  ${it.numara}" }.toTypedArray()) { _, i -> cevir(bulunan[i]) }
                .setNegativeButton(R.string.iptal) { _, _ -> vazgec() }
                .setOnCancelListener { vazgec() }
                .show()
                .also { it.listView?.filterTouchesWhenObscured = true }
        }
    }

    private fun cevir(k: RehberKaydi) = bitir(
        mesaj?.let { Yanit.Yurut(Eylem.MesajTaslagi(k.numara, it), "${k.ad}: mesaj taslağı hazır. Göndermek için gönder tuşuna bas.") }
            ?: if (BoruCekirdegi.kapi(this).izinliMi(Yetki.ARAMA_BASLATMA)) {
                // Arama ekranı yetkiyi yeniden denetler ve geri sayım gösterir
                Yanit.Yurut(Eylem.AramaBaslat(k.numara, k.ad.take(60)), "${k.ad} aranıyor…")
            } else {
                Yanit.Yurut(Eylem.NumaraCevir(k.numara), "${k.ad}: ${k.numara} çeviricide hazır. Aramak için yeşil tuşa bas.")
            },
    )

    private fun bilgi(m: String) = bitir(Yanit.Bilgi(m))

    private fun bitir(y: Yanit) {
        setResult(RESULT_OK, Intent().putExtras(BoruCekirdegi.bundle(y)))
        finish()
    }

    private fun vazgec() {
        setResult(RESULT_CANCELED)
        finish()
    }

    override fun onDestroy() {
        pencere?.dismiss()
        arkaPlan.shutdown()
        super.onDestroy()
    }

    companion object {
        const val EK_AD = "boru.rehber_ad"
        const val EK_MESAJ = "boru.rehber_mesaj"
        private const val ISTEK_IZIN = 1
        private const val AZAMI_KAYIT = 20_000
    }
}
