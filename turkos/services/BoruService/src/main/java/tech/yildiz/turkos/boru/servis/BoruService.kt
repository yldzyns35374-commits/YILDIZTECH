package tech.yildiz.turkos.boru.servis

import android.app.Service
import android.content.Intent
import android.os.Binder
import android.os.Bundle
import android.os.IBinder
import tech.yildiz.turkos.boru.IBoruService
import tech.yildiz.turkos.boru.protokol.Protokol

/**
 * BÖRÜ sistem servisi. Manifestte tech.yildiz.turkos.permission.BORU ile korunur;
 * yine de her çağrıda izin yeniden denetlenir (derinlemesine savunma).
 */
class BoruService : Service() {

    private val baglayici = object : IBoruService.Stub() {
        override fun protokolSurumu(): Int = Protokol.SURUM

        override fun isle(metin: String?): Bundle {
            val cagiran = denetle()
            val kirpilmis = (metin ?: "").take(AZAMI_UZUNLUK)
            return BoruCekirdegi.bundle(BoruCekirdegi.isle(this@BoruService, kirpilmis, cagiran))
        }

        override fun denetimKaydi(sinir: Int): List<String> {
            denetle()
            return BoruCekirdegi.kapi(this@BoruService).denetimKaydi()
                .takeLast(sinir.coerceIn(0, 200))
                .map { "${it.zamanMs}|${it.yetki.name}|${it.sonuc}|${it.neden}" }
        }
    }

    /** Çağıranın iznini doğrular ve denetim kaydı için paket adını döndürür. */
    private fun denetle(): String {
        enforceCallingPermission(BoruCekirdegi.IZIN_BORU, "BÖRÜ'ye bağlanma izni yok")
        val uid = Binder.getCallingUid()
        return packageManager.getNameForUid(uid) ?: "uid:$uid"
    }

    override fun onBind(intent: Intent?): IBinder = baglayici

    companion object {
        /** Bir komutun en fazla uzunluğu; aşırı uzun girdiyle bellek tüketimini önler. */
        const val AZAMI_UZUNLUK = 500
    }
}
