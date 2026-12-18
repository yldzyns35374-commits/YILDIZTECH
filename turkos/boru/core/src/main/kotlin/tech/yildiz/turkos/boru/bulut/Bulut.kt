package tech.yildiz.turkos.boru.bulut

import tech.yildiz.turkos.boru.model.KisitliJson
import java.net.URI
import java.net.URISyntaxException
import java.security.SecureRandom

/**
 * İsteğe bağlı bulut bağlantısının saf (ağ kullanmayan) kısmı.
 *
 * "Bulut" burada kullanıcının KENDİ BÖRÜ sunucusudur (depodaki Python BÖRÜ, `POST /ask`).
 * Asıl ağ isteğini yalnızca internet izni olan ayrı BoruBulut uygulaması yapar; BoruService'in
 * internet izni yoktur.
 */
object BulutSozlesmesi {
    const val AZAMI_METIN = 500
    const val AZAMI_YANIT = 2_000

    /** Sunucu yanıt gövdesinin üst sınırı (karakter); fazlası okunmaz. */
    const val AZAMI_GOVDE = 16_000

    /**
     * Yalnızca https; kullanıcı adı/şifre adreste olamaz (ayrı saklanır); yol "/ask" ile biter
     * ya da eklenir. Geçersizse null.
     */
    fun istekAdresi(taban: String): String? {
        val t = taban.trim().trimEnd('/')
        if (t.isEmpty() || t.length > 200) return null
        val uri = try {
            URI(t)
        } catch (e: URISyntaxException) {
            return null
        }
        if (uri.scheme?.lowercase() != "https" || uri.host.isNullOrEmpty() || uri.userInfo != null) return null
        if (uri.query != null || uri.fragment != null) return null
        return if (t.endsWith("/ask")) t else "$t/ask"
    }

    /** Ekranda gösterilecek hedef: yalnızca sunucu adı. */
    fun hedefAdi(adres: String): String? = try {
        URI(adres).host
    } catch (e: URISyntaxException) {
        null
    }

    /** {"text": "..."}: Python BÖRÜ hem "q" hem "text" kabul eder. */
    fun istekGovdesi(metin: String): String = "{\"text\":\"${jsonKacis(metin)}\"}"

    /** {"reply": "..."} ya da {"answer": "..."}; başka alanlar yok sayılır. Bozuksa null. */
    fun yanitCoz(govde: String): String? {
        val n = KisitliJson.nesne(govde, AZAMI_GOVDE) ?: return null
        val y = (n["reply"] as? String) ?: (n["answer"] as? String) ?: return null
        return y.trim().take(AZAMI_YANIT).ifEmpty { null }
    }

    internal fun jsonKacis(s: String): String = buildString {
        for (c in s) {
            when {
                c == '"' -> append("\\\"")
                c == '\\' -> append("\\\\")
                c == '\n' -> append("\\n")
                c == '\r' -> append("\\r")
                c == '\t' -> append("\\t")
                c < ' ' -> append("\\u%04x".format(c.code))
                else -> append(c)
            }
        }
    }
}

/**
 * Göndermeden önce kullanıcıyı uyarır: metin kişisel bilgi içeriyor olabilir mi?
 * Engellemez; kararı kullanıcı verir. Kaba bir denetimdir, her şeyi yakalamaz.
 */
object KisiselBilgiDenetimi {
    private val EPOSTA = Regex("[\\w.+-]+@[\\w-]+\\.[\\w.]+")
    private val IBAN = Regex("\\bTR\\s?\\d{2}(\\s?\\d{4}){5}\\s?\\d{2}\\b", RegexOption.IGNORE_CASE)
    private val UZUN_SAYI = Regex("\\d[\\d ]{8,}\\d")

    fun uyarilar(metin: String): List<String> {
        val u = mutableListOf<String>()
        if (EPOSTA.containsMatchIn(metin)) u += "e-posta adresi"
        if (IBAN.containsMatchIn(metin)) {
            u += "IBAN"
        } else {
            UZUN_SAYI.findAll(metin).map { it.value.filter(Char::isDigit) }.forEach { rakam ->
                when {
                    rakam.length == 11 && rakam[0] != '0' -> u += "T.C. kimlik numarası"
                    rakam.length in 10..13 -> u += "telefon numarası"
                }
            }
        }
        return u.distinct()
    }
}

/**
 * Gönderilmeyi bekleyen bulut istekleri. İstemci (Launcher) yalnızca [kimlik]i görür; metni
 * değiştiremez: önizleme ekranı metni buradan okur ve gönderilen tam olarak gösterilendir.
 * Her istek tek kullanımlıktır ve [omurMs] sonra düşer.
 */
class BulutKuyrugu(
    private val saat: () -> Long = System::currentTimeMillis,
    private val omurMs: Long = 5 * 60_000,
    private val sinir: Int = 5,
) {
    private data class Bekleyen(val metin: String, val zaman: Long)

    private val bekleyenler = LinkedHashMap<String, Bekleyen>()
    private val rastgele = SecureRandom()

    @Synchronized
    fun ekle(metin: String): String {
        temizle()
        while (bekleyenler.size >= sinir) bekleyenler.remove(bekleyenler.keys.first())
        val kimlik = ByteArray(16).also(rastgele::nextBytes).joinToString("") { "%02x".format(it) }
        bekleyenler[kimlik] = Bekleyen(metin, saat())
        return kimlik
    }

    /** Göstermek için bakar, silmez. */
    @Synchronized
    fun bak(kimlik: String): String? {
        temizle()
        return bekleyenler[kimlik]?.metin
    }

    /** Gönderirken ya da vazgeçerken alır ve siler (tek kullanım). */
    @Synchronized
    fun al(kimlik: String): String? {
        temizle()
        return bekleyenler.remove(kimlik)?.metin
    }

    private fun temizle() {
        val simdi = saat()
        bekleyenler.entries.removeAll { simdi - it.value.zaman > omurMs }
    }
}
