package tech.yildiz.turkos.launcher.boru

import java.util.Locale

/** Cihazda kurulu, başlatılabilir bir uygulama. */
data class Uygulama(val etiket: String, val paket: String)

/** TÜRKOS'un açabildiği sistem ayar ekranları. */
enum class Ayar(val ad: String) {
    WIFI("Wi-Fi"),
    BLUETOOTH("Bluetooth"),
    EKRAN("Ekran ve parlaklık"),
    SES("Ses"),
    PIL("Pil"),
    KONUM("Konum"),
    GENEL("Ayarlar"),
}

/** Bir Türkçe komutun çözümlenmiş hali. Henüz hiçbir şey ÇALIŞTIRILMAMIŞTIR. */
sealed class Komut {
    data class UygulamaAc(val uygulama: Uygulama) : Komut()
    data class UygulamaBulunamadi(val ad: String) : Komut()
    data class AyarAc(val ayar: Ayar) : Komut()
    data object SaatSoyle : Komut()
    data object TarihSoyle : Komut()
    data class KisiselVeri(val ne: String) : Komut()
    data object SesliDinleme : Komut()
    data class Desteklenmiyor(val neden: String) : Komut()
    data object Bos : Komut()
    data object Anlasilmadi : Komut()
}

/**
 * Kural tabanlı Türkçe komut çözümleyici (TÜRKOS V1 prototipi).
 *
 * Bilerek basit ve deterministiktir: sistem eylemleri olasılıksal bir modele
 * bırakılmaz. V3'te yerel model yalnızca burada anlaşılamayan cümleler için devreye girer.
 */
object KomutCozumleyici {
    private val TR = Locale.forLanguageTag("tr")

    private val ACMA_FIILLERI = listOf("ac", "acar misin", "acsana", "baslat", "calistir")
    private val KAPATMA_FIILLERI = listOf("kapat", "durdur", "sonlandir")
    private val DOLGU = setOf("uygulamasini", "uygulamasi", "uygulamayi", "uygulama", "lutfen", "bana", "bi", "bir")

    private val AYAR_ANAHTARLARI: List<Pair<List<String>, Ayar>> = listOf(
        listOf("wifi", "wi fi", "kablosuz", "internet ayar") to Ayar.WIFI,
        listOf("bluetooth", "bluetut") to Ayar.BLUETOOTH,
        // "parlakl": ünsüz yumuşaması (parlaklık → parlaklığı) yüzünden gövde kullanılır
        listOf("parlakl", "ekran ayar") to Ayar.EKRAN,
        listOf("ses ayar", "ses seviye", "zil sesi") to Ayar.SES,
        listOf("pil", "batarya", "sarj") to Ayar.PIL,
        listOf("konum", "gps") to Ayar.KONUM,
    )

    private val KISISEL = listOf(
        "rehber" to "rehber", "kisilerim" to "kişiler", "kisiler" to "kişiler",
        "mesajlarim" to "mesajlar", "fotograflarim" to "fotoğraflar", "takvimim" to "takvim",
    )

    /** Türkçe küçük harf + noktalama temizliği + ASCII'ye katlama ("Şarjı" → "sarji"). */
    fun normalize(metin: String): String {
        val kucuk = metin.lowercase(TR)
        val katli = buildString {
            for (c in kucuk) {
                append(
                    when (c) {
                        'ç' -> 'c'; 'ğ' -> 'g'; 'ı' -> 'i'; 'ö' -> 'o'; 'ş' -> 's'; 'ü' -> 'u'
                        'â' -> 'a'; 'î' -> 'i'; 'û' -> 'u'
                        '\'', '’', '`' -> ' '
                        else -> if (c.isLetterOrDigit() || c == ' ') c else ' '
                    },
                )
            }
        }
        return katli.split(' ').filter { it.isNotBlank() }.joinToString(" ")
    }

    fun coz(metin: String, uygulamalar: List<Uygulama>): Komut {
        val n = normalize(metin)
        if (n.isEmpty()) return Komut.Bos

        if ("saat" in n && (" kac" in " $n" || "soyle" in n)) return Komut.SaatSoyle
        if ("tarih" in n || "ayin kaci" in n || "bugun gunlerden" in n) return Komut.TarihSoyle
        if ("dinle" in n || "sesli komut" in n) return Komut.SesliDinleme

        KISISEL.firstOrNull { (anahtar, _) -> kelimeIceriyor(n, anahtar) }?.let {
            return Komut.KisiselVeri(it.second)
        }

        if (KAPATMA_FIILLERI.any { n.endsWith(it) }) {
            return Komut.Desteklenmiyor(
                "Android'de sıradan bir uygulama başka uygulamaları kapatamaz. " +
                    "Bu yetenek V4'te izinli bir sistem servisiyle gelecek.",
            )
        }

        AYAR_ANAHTARLARI.firstOrNull { (anahtarlar, _) ->
            anahtarlar.any { if (' ' in it) it in n else kelimeIceriyor(n, it) }
        }?.let {
            return Komut.AyarAc(it.second)
        }

        val fiil = ACMA_FIILLERI.firstOrNull { n == it || n.endsWith(" $it") }
        if (fiil != null) {
            val ad = n.removeSuffix(fiil).trim().split(' ').filter { it !in DOLGU }.joinToString(" ")
            if (ad.isEmpty()) return Komut.Anlasilmadi
            if (ad == "ayarlar" || ad == "ayarlari") return Komut.AyarAc(Ayar.GENEL)
            return uygulamaBul(ad, uygulamalar)?.let { Komut.UygulamaAc(it) }
                ?: Komut.UygulamaBulunamadi(ad)
        }
        if (n == "ayarlar") return Komut.AyarAc(Ayar.GENEL)
        return Komut.Anlasilmadi
    }

    /**
     * "whatsappi" → WhatsApp (ek toleransı: aranan ad etiketle başlar),
     * "hesap" → Hesap Makinesi (etiket aranan adla başlar, en az 3 harf).
     * Birden çok eşleşmede en uzun (en belirgin) etiket kazanır.
     */
    fun uygulamaBul(ad: String, uygulamalar: List<Uygulama>): Uygulama? {
        val aranan = ad.replace(" ", "")
        return uygulamalar
            .map { it to normalize(it.etiket).replace(" ", "") }
            .filter { (_, etiket) ->
                etiket.isNotEmpty() &&
                    (aranan.startsWith(etiket) || (aranan.length >= 3 && etiket.startsWith(aranan)))
            }
            .maxByOrNull { (_, etiket) -> if (aranan.startsWith(etiket)) etiket.length + 1000 else etiket.length }
            ?.first
    }

    private fun kelimeIceriyor(n: String, kelime: String) = n.split(' ').any { it.startsWith(kelime) }
}
