package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.app.AlertDialog
import android.view.View
import tech.yildiz.turkos.boru.guvenlik.Yetki

/** BÖRÜ'nün hassas yetki onay penceresi. Onayı izin kapısına YALNIZCA bu kod yazar. */
object OnayPenceresi {
    fun goster(
        activity: Activity,
        yetki: Yetki,
        aciklama: String,
        sonuc: (onaylandi: Boolean) -> Unit,
    ): AlertDialog {
        val mesaj = "$aciklama\n\nİstenen: ${yetki.aciklama}\n\n" +
            activity.getString(R.string.izin_geri_alinabilir)
        val pencere = AlertDialog.Builder(activity)
            .setTitle(R.string.izin_baslik)
            .setMessage(mesaj)
            .setPositiveButton(R.string.izin_ver) { _, _ ->
                BoruCekirdegi.kapi(activity).kullaniciOnayladi(yetki)
                sonuc(true)
            }
            .setNegativeButton(R.string.izin_verme) { _, _ ->
                // Açık "hayır" kaydedilir (yetki kapalı kalır). Doğrudan arama gibi bir kez sorulan
                // yetkiler bu kararla bir daha sormaz.
                BoruCekirdegi.kapi(activity).kullaniciReddetti(yetki)
                sonuc(false)
            }
            .setOnCancelListener { sonuc(false) }
            .create()
        pencere.show()
        // Tapjacking: üstte başka bir pencere varken "İzin ver" dokunuşu yok sayılır.
        pencere.getButton(AlertDialog.BUTTON_POSITIVE)?.filterTouchesWhenObscured = true
        pencere.window?.decorView?.filterTouchesWhenObscured = true
        pencere.window?.decorView?.importantForAccessibility = View.IMPORTANT_FOR_ACCESSIBILITY_YES
        return pencere
    }
}
