package tech.yildiz.turkos.bulut

import android.annotation.SuppressLint
import android.content.Context
import java.io.IOException
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URL
import java.util.Base64
import tech.yildiz.turkos.boru.bulut.BulutSozlesmesi

/** Sunucu ayarı: BoruBulut'un özel SharedPreferences dosyasında (yedeğe girmez). */
class BulutAyarlari(context: Context) {
    private val t = context.getSharedPreferences("bulut", Context.MODE_PRIVATE)

    val adres: String? get() = t.getString("adres", null)?.let(BulutSozlesmesi::istekAdresi)
    val kullanici: String? get() = t.getString("kullanici", null)?.takeIf { it.isNotEmpty() }
    val sifre: String? get() = t.getString("sifre", null)?.takeIf { it.isNotEmpty() }

    /** false: adres geçersiz (yalnızca https). */
    @SuppressLint("ApplySharedPref") // ayar hemen yazılsın
    fun kaydet(adres: String, kullanici: String, sifre: String): Boolean {
        val gecerli = BulutSozlesmesi.istekAdresi(adres) ?: return false
        t.edit().putString("adres", gecerli).putString("kullanici", kullanici.trim()).putString("sifre", sifre).commit()
        return true
    }

    @SuppressLint("ApplySharedPref")
    fun sil() {
        t.edit().clear().commit()
    }

    fun istemci(): BulutIstemcisi? = adres?.let { BulutIstemcisi(it, kullanici, sifre) }
}

/** Ağ isteğinin sonucu. */
sealed class BulutSonucu {
    data class Yanit(val metin: String) : BulutSonucu()
    data class Hata(val mesaj: String) : BulutSonucu()
}

/**
 * Tek bir POST /ask isteği. Ana iş parçacığından çağrılmaz.
 *  - Yalnızca https (adres [BulutSozlesmesi.istekAdresi] ile doğrulanır; testlerde [httpIzni]).
 *  - Yönlendirme izlenmez: sunucu başka bir adrese yönlendirerek metni oraya taşıyamaz.
 *  - Yanıt gövdesi sınırlı okunur; yanıt yalnızca METİNDİR, hiçbir zaman eylem olarak yürütülmez.
 */
class BulutIstemcisi(
    private val adres: String,
    private val kullanici: String?,
    private val sifre: String?,
    private val zamanAsimiMs: Int = 10_000,
    private val httpIzni: Boolean = false,
) {
    fun sor(metin: String): BulutSonucu {
        val m = metin.trim().take(BulutSozlesmesi.AZAMI_METIN)
        if (m.isEmpty()) return BulutSonucu.Hata("Boş metin gönderilmez.")
        if (!httpIzni && BulutSozlesmesi.istekAdresi(adres) == null) return BulutSonucu.Hata("Sunucu adresi geçersiz.")
        val baglanti = try {
            URL(adres).openConnection() as HttpURLConnection
        } catch (e: IOException) {
            return BulutSonucu.Hata("Sunucu adresi açılamadı.")
        }
        return try {
            baglanti.requestMethod = "POST"
            baglanti.instanceFollowRedirects = false
            baglanti.connectTimeout = zamanAsimiMs
            baglanti.readTimeout = zamanAsimiMs
            baglanti.doOutput = true
            baglanti.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            baglanti.setRequestProperty("User-Agent", "turkos-boru-bulut/0.3")
            if (kullanici != null && sifre != null) {
                val kimlik = Base64.getEncoder().encodeToString("$kullanici:$sifre".toByteArray(Charsets.UTF_8))
                baglanti.setRequestProperty("Authorization", "Basic $kimlik")
            }
            baglanti.outputStream.use { it.write(BulutSozlesmesi.istekGovdesi(m).toByteArray(Charsets.UTF_8)) }
            when (val kod = baglanti.responseCode) {
                200 -> {
                    val govde = sinirliOku(baglanti.inputStream)
                    govde?.let(BulutSozlesmesi::yanitCoz)?.let { BulutSonucu.Yanit(it) }
                        ?: BulutSonucu.Hata("Sunucunun yanıtı anlaşılamadı.")
                }
                401, 403 -> BulutSonucu.Hata("Sunucu kullanıcı adı/şifreyi kabul etmedi.")
                429 -> BulutSonucu.Hata("Sunucuya çok fazla istek gönderildi; biraz bekle.")
                in 300..399 -> BulutSonucu.Hata("Sunucu başka bir adrese yönlendirdi; güvenlik için izlenmedi.")
                else -> BulutSonucu.Hata("Sunucu hata döndürdü (kod $kod).")
            }
        } catch (e: SocketTimeoutException) {
            BulutSonucu.Hata("Sunucu zamanında yanıt vermedi.")
        } catch (e: IOException) {
            BulutSonucu.Hata("Sunucuya bağlanılamadı.")
        } finally {
            baglanti.disconnect()
        }
    }

    /** En fazla AZAMI_GOVDE*4 bayt (UTF-8) okunur; fazlası varsa null. */
    private fun sinirliOku(akis: InputStream): String? = akis.use {
        // readNBytes API 33+; minSdk 29 için elle okunur
        val sinir = BulutSozlesmesi.AZAMI_GOVDE * 4
        val cikis = java.io.ByteArrayOutputStream()
        val tampon = ByteArray(8192)
        while (true) {
            val n = it.read(tampon)
            if (n < 0) break
            cikis.write(tampon, 0, n)
            if (cikis.size() > sinir) return null
        }
        String(cikis.toByteArray(), Charsets.UTF_8)
    }
}
