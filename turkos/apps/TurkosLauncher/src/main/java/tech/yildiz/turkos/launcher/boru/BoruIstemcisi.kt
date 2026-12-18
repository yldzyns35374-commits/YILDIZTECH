package tech.yildiz.turkos.launcher.boru

import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.RemoteException
import android.util.Log
import tech.yildiz.turkos.boru.IBoruService
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi
import tech.yildiz.turkos.boru.protokol.Protokol
import java.util.concurrent.Executors

/** BoruService'in adresleri. */
object BoruAdresi {
    const val PAKET = "tech.yildiz.turkos.boru"
    const val BAGLAN = "tech.yildiz.turkos.boru.BAGLAN"
    const val IZIN_ONAY = "tech.yildiz.turkos.boru.servis.IzinOnayActivity"
    const val SESLI_KOMUT = "tech.yildiz.turkos.boru.servis.SesliKomutActivity"
    const val EK_YETKI = "boru.yetki"
    const val EK_METIN = "boru.taninan_metin"

    fun izinOnay(yetki: String) = Intent().setClassName(PAKET, IZIN_ONAY).putExtra(EK_YETKI, yetki)
    fun sesliKomut() = Intent().setClassName(PAKET, SESLI_KOMUT)
    const val BULUT_ONIZLEME = "tech.yildiz.turkos.boru.servis.BulutOnizlemeActivity"
    const val EK_BULUT_KIMLIK = "boru.bulut_kimlik"
    const val GORUNTU = "tech.yildiz.turkos.boru.servis.GoruntuActivity"
    const val EK_GORUNTU_KAYNAGI = "boru.goruntu_kaynagi"
    fun goruntu(kaynak: GoruntuKaynagi) = Intent().setClassName(PAKET, GORUNTU).putExtra(EK_GORUNTU_KAYNAGI, kaynak.kod)
    const val REHBER = "tech.yildiz.turkos.boru.servis.RehberActivity"
    const val EK_REHBER_AD = "boru.rehber_ad"
    const val EK_REHBER_MESAJ = "boru.rehber_mesaj"
    fun rehber(ad: String, mesaj: String? = null) = Intent().setClassName(PAKET, REHBER).putExtra(EK_REHBER_AD, ad)
        .apply { if (mesaj != null) putExtra(EK_REHBER_MESAJ, mesaj) }
    const val ARAMA = "tech.yildiz.turkos.boru.servis.AramaActivity"
    const val EK_ARAMA_NUMARA = "boru.arama_numara"
    const val EK_ARAMA_AD = "boru.arama_ad"
    fun arama(numara: String, ad: String?) = Intent().setClassName(PAKET, ARAMA).putExtra(EK_ARAMA_NUMARA, numara)
        .apply { if (ad != null) putExtra(EK_ARAMA_AD, ad) }
    const val TAKVIM = "tech.yildiz.turkos.boru.servis.TakvimActivity"
    const val EK_TAKVIM_ILK_GUN = "boru.takvim_ilk_gun"
    const val EK_TAKVIM_GUN_SAYISI = "boru.takvim_gun_sayisi"
    fun takvim(ilkGun: Int, gunSayisi: Int) = Intent().setClassName(PAKET, TAKVIM)
        .putExtra(EK_TAKVIM_ILK_GUN, ilkGun).putExtra(EK_TAKVIM_GUN_SAYISI, gunSayisi)
    fun bulutOnizleme(kimlik: String) = Intent().setClassName(PAKET, BULUT_ONIZLEME).putExtra(EK_BULUT_KIMLIK, kimlik)
}

/** Bundle → Yanit. Bozuk/eksik yanıt null döner; istemci tahminle eylem yapmaz. */
fun Bundle.boruYanit(): Yanit? {
    val harita = keySet().filter { it.startsWith(Protokol.ONEK) }
        .mapNotNull { k -> getString(k)?.let { k.removePrefix(Protokol.ONEK) to it } }
        .toMap()
    return Protokol.coz(harita)
}

/**
 * BoruService bağlantısı. Binder çağrıları arka plan iş parçacığında yapılır,
 * sonuç ana iş parçacığına döner.
 */
class BoruIstemcisi(private val context: Context) {
    @Volatile private var servis: IBoruService? = null
    private val arkaPlan = Executors.newSingleThreadExecutor()
    private val ana = Handler(Looper.getMainLooper())
    var durumDegisti: (bagli: Boolean) -> Unit = {}

    val bagli: Boolean get() = servis != null

    private val baglanti = object : ServiceConnection {
        override fun onServiceConnected(ad: ComponentName?, binder: IBinder?) {
            // Binder boş gelebilir (servis onBind'de null döndü ya da başka bir uygulama
            // aynı eylemi taklit ediyor): bağlantı kurulmamış sayılır, çökülmez.
            val s: IBoruService? = binder?.let { IBoruService.Stub.asInterface(it) }
            val uyumlu = try {
                s != null && s.protokolSurumu() == Protokol.SURUM
            } catch (e: RemoteException) {
                false
            } catch (e: SecurityException) {
                Log.w(ETIKET, "BÖRÜ izni yok", e)
                false
            }
            servis = if (uyumlu) s else null
            durumDegisti(servis != null)
        }

        override fun onNullBinding(ad: ComponentName?) {
            servis = null
            durumDegisti(false)
        }

        override fun onServiceDisconnected(ad: ComponentName?) {
            servis = null
            durumDegisti(false)
        }
    }

    /** false: BoruService kurulu değil veya bu uygulamanın BÖRÜ izni yok. */
    fun baglan(): Boolean = try {
        context.bindService(
            Intent(BoruAdresi.BAGLAN).setPackage(BoruAdresi.PAKET),
            baglanti,
            Context.BIND_AUTO_CREATE,
        )
    } catch (e: SecurityException) {
        Log.w(ETIKET, "BoruService'e bağlanılamadı", e)
        false
    }

    fun ayril() {
        try {
            context.unbindService(baglanti)
        } catch (e: IllegalArgumentException) {
            // zaten bağlı değildi
        }
        servis = null
    }

    fun kapat() {
        ayril()
        arkaPlan.shutdown()
    }

    /** [sonuc] ana iş parçacığında çağrılır; null = servis yok ya da yanıt bozuk. */
    fun isle(metin: String, sonuc: (Yanit?) -> Unit) {
        val s = servis ?: return sonuc(null)
        if (arkaPlan.isShutdown) return sonuc(null)
        arkaPlan.execute {
            val yanit = try {
                s.isle(metin)?.boruYanit()
            } catch (e: RemoteException) {
                Log.w(ETIKET, "BÖRÜ çağrısı başarısız", e)
                null
            } catch (e: SecurityException) {
                Log.w(ETIKET, "BÖRÜ izni reddedildi", e)
                null
            }
            ana.post { sonuc(yanit) }
        }
    }

    private companion object {
        const val ETIKET = "TurkosBoru"
    }
}
