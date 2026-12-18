package tech.yildiz.turkos.bulut

import android.app.Service
import android.content.Intent
import android.os.Binder
import android.os.Bundle
import android.os.IBinder
import tech.yildiz.turkos.boru.IBoruBulut
import tech.yildiz.turkos.boru.bulut.BulutSozlesmesi

/**
 * BoruService'in bulut köprüsü. İki kat denetim:
 *  1. Manifest: BORU_BULUT "signature" izni (yalnızca aynı anahtarla imzalı uygulamalar).
 *  2. Burada: çağıran YALNIZCA BoruService paketi olabilir (Launcher bile doğrudan gönderemez;
 *     her gönderim BoruService'in önizleme ekranından geçmelidir).
 */
class BulutServisi : Service() {

    private val baglayici = object : IBoruBulut.Stub() {
        override fun hedef(): String? {
            denetle()
            return BulutAyarlari(this@BulutServisi).adres?.let(BulutSozlesmesi::hedefAdi)
        }

        override fun sor(metin: String?): Bundle {
            denetle()
            val istemci = BulutAyarlari(this@BulutServisi).istemci()
                ?: return Bundle().apply { putString(HATA, "Sunucu ayarlanmamış.") }
            return when (val s = istemci.sor(metin.orEmpty())) {
                is BulutSonucu.Yanit -> Bundle().apply { putString(YANIT, s.metin) }
                is BulutSonucu.Hata -> Bundle().apply { putString(HATA, s.mesaj) }
            }
        }
    }

    private fun denetle() {
        enforceCallingPermission(IZIN, "BÖRÜ bulut izni yok")
        val paketler = packageManager.getPackagesForUid(Binder.getCallingUid()).orEmpty()
        if (BORU_SERVIS !in paketler) throw SecurityException("Yalnızca BoruService çağırabilir")
    }

    override fun onBind(intent: Intent?): IBinder = baglayici

    companion object {
        const val IZIN = "tech.yildiz.turkos.permission.BORU_BULUT"
        const val BORU_SERVIS = "tech.yildiz.turkos.boru"
        const val YANIT = "yanit"
        const val HATA = "hata"
    }
}
