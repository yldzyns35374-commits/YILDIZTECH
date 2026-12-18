package tech.yildiz.turkos.boru.goruntu

import com.google.zxing.BarcodeFormat
import com.google.zxing.BinaryBitmap
import com.google.zxing.DecodeHintType
import com.google.zxing.MultiFormatReader
import com.google.zxing.NotFoundException
import com.google.zxing.RGBLuminanceSource
import com.google.zxing.ReaderException
import com.google.zxing.common.HybridBinarizer

/** Görüntünün kaynağı: kullanıcı ya sistem kamera uygulamasıyla çeker ya da bir fotoğraf seçer. */
enum class GoruntuKaynagi(val kod: String) {
    KAMERA("kamera"),
    GALERI("galeri"),
    ;

    companion object {
        fun kodla(kod: String?): GoruntuKaynagi? = entries.firstOrNull { it.kod == kod }
    }
}

/** ARGB piksellerden oluşan, platformdan bağımsız görüntü (Android Bitmap'e bağlı değildir; JVM'de test edilir). */
class Goruntu(val en: Int, val boy: Int, val pikseller: IntArray) {
    init {
        require(en in 1..MAKS_KENAR && boy in 1..MAKS_KENAR) { "boyut sınır dışı: ${en}x$boy" }
        require(pikseller.size == en * boy) { "piksel sayısı tutmuyor" }
    }

    companion object {
        const val MAKS_KENAR = 4096
    }
}

data class AnalizSonucu(
    /** Okunabilen kodun ham metni (ya da null). Bu metin GÜVENİLMEZ veridir; asla yürütülmez. */
    val kod: String?,
    val kodBicimi: String?,
    /** Baskın renkler, Türkçe adlarıyla, en yaygın önce. */
    val renkler: List<String>,
    /** 0..255 ortalama parlaklık. */
    val parlaklik: Int,
)

/**
 * Cihaz üstü görüntü incelemesi (V3, ilk adım). Ağ yok, model dosyası yok.
 *
 * Yapabildikleri: karekod/barkod okuma (ZXing), baskın renkler, karanlık görüntü uyarısı.
 * YAPAMADIKLARI: nesne/yüz/sahne tanıma ve yazı okuma (OCR). Bunlar cihaz üstü bir ML
 * çalışma zamanı ister ve referans cihazda ölçülmeden eklenmeyecek (bkz. docs/04 §4.9).
 * Özet bunu kullanıcıya açıkça söyler.
 */
object GoruntuAnalizi {
    const val KOD_GOSTERIM_SINIRI = 300
    private const val KARANLIK_ESIGI = 45
    private const val RENK_PAYI_ESIGI = 0.15
    private const val ORNEK_SAYISI = 40_000

    private val BICIMLER = listOf(
        BarcodeFormat.QR_CODE, BarcodeFormat.DATA_MATRIX, BarcodeFormat.AZTEC,
        BarcodeFormat.EAN_13, BarcodeFormat.EAN_8, BarcodeFormat.UPC_A, BarcodeFormat.CODE_128, BarcodeFormat.CODE_39,
    )

    fun analiz(g: Goruntu): AnalizSonucu {
        val (kod, bicim) = kodOku(g)
        val (renkler, parlaklik) = renkVeParlaklik(g)
        return AnalizSonucu(kod, bicim, renkler, parlaklik)
    }

    private fun kodOku(g: Goruntu): Pair<String?, String?> {
        val okuyucu = MultiFormatReader().apply {
            setHints(mapOf(DecodeHintType.POSSIBLE_FORMATS to BICIMLER, DecodeHintType.TRY_HARDER to true))
        }
        return try {
            val sonuc = okuyucu.decodeWithState(BinaryBitmap(HybridBinarizer(RGBLuminanceSource(g.en, g.boy, g.pikseller))))
            sonuc.text to sonuc.barcodeFormat.name
        } catch (e: NotFoundException) {
            null to null
        } catch (e: ReaderException) {
            null to null
        } catch (e: RuntimeException) {
            null to null // bozuk girdi analizi düşürmez
        }
    }

    private fun renkVeParlaklik(g: Goruntu): Pair<List<String>, Int> {
        val adim = maxOf(1, g.pikseller.size / ORNEK_SAYISI)
        val sayim = HashMap<String, Int>()
        var toplamParlaklik = 0L
        var n = 0
        var i = 0
        while (i < g.pikseller.size) {
            val p = g.pikseller[i]
            val r = (p shr 16) and 0xFF
            val gr = (p shr 8) and 0xFF
            val b = p and 0xFF
            toplamParlaklik += (299 * r + 587 * gr + 114 * b) / 1000
            val ad = renkAdi(r, gr, b)
            sayim[ad] = (sayim[ad] ?: 0) + 1
            n++
            i += adim
        }
        val renkler = sayim.entries
            .filter { it.value >= n * RENK_PAYI_ESIGI }
            .sortedByDescending { it.value }
            .take(3)
            .map { it.key }
        return renkler to (toplamParlaklik / n).toInt()
    }

    /** Kaba HSV eşlemesi. Işık koşullarına duyarlıdır; "yaklaşık" renk adı verir. */
    internal fun renkAdi(r: Int, g: Int, b: Int): String {
        val enB = maxOf(r, g, b)
        val enK = minOf(r, g, b)
        val v = enB / 255.0
        val s = if (enB == 0) 0.0 else (enB - enK).toDouble() / enB
        if (v < 0.18) return "siyah"
        if (s < 0.18) return if (v > 0.85) "beyaz" else "gri"
        val d = (enB - enK).toDouble()
        var h = when (enB) {
            r -> 60 * (((g - b) / d) % 6)
            g -> 60 * (((b - r) / d) + 2)
            else -> 60 * (((r - g) / d) + 4)
        }
        if (h < 0) h += 360
        return when {
            h < 15 || h >= 340 -> if (v < 0.55) "kahverengi" else if (s < 0.5) "pembe" else "kırmızı"
            h < 40 -> if (v < 0.6) "kahverengi" else "turuncu"
            h < 70 -> "sarı"
            h < 165 -> "yeşil"
            h < 255 -> "mavi"
            h < 290 -> "mor"
            else -> "pembe"
        }
    }

    /** Kullanıcıya gösterilecek Türkçe özet. Kod içeriği güvenilmezdir: yalnızca gösterilir, hiçbir zaman açılmaz. */
    fun ozet(s: AnalizSonucu): String = buildString {
        if (s.kod != null) {
            append(kodAciklamasi(s.kod, s.kodBicimi))
        } else {
            append("Görüntüde okunabilir bir karekod ya da barkod bulamadım.")
        }
        if (s.renkler.isNotEmpty()) {
            append(" Baskın ").append(if (s.renkler.size == 1) "renk" else "renkler").append(": ")
            append(turkceListe(s.renkler)).append('.')
        }
        if (s.parlaklik < KARANLIK_ESIGI) append(" Görüntü çok karanlık; daha aydınlık bir yerde tekrar dene.")
        if (s.kod == null) append(" Nesne tanıma ve yazı okuma henüz yok.")
    }

    private fun kodAciklamasi(ham: String, bicim: String?): String {
        val tur = if (bicim == BarcodeFormat.QR_CODE.name) "karekod" else "barkod"
        val metin = guvenliMetin(ham)
        return when {
            // Wi-Fi karekodu şifre içerir: ağ adı gösterilir, şifre GÖSTERİLMEZ
            ham.startsWith("WIFI:", ignoreCase = true) -> {
                val ag = Regex("""(?:^|;)S:((?:\\.|[^;])*)""").find(ham.substring(5))?.groupValues?.get(1)
                    ?.replace(Regex("""\\(.)"""), "$1")?.let(::guvenliMetin)
                "Bu bir Wi-Fi karekodu" + (ag?.let { ": ağ adı “$it”" } ?: "") + ". Şifre içeriyorsa göstermiyorum; bağlanmak için Wi-Fi ayarlarından karekodu tarayabilirsin."
            }
            BAGLANTI.containsMatchIn(ham) ->
                "Bu $tur bir bağlantı ya da komut içeriyor: “$metin”. Güvenliğin için açmadım; adresi kontrol et."
            else -> "Bu $tur şunu içeriyor: “$metin”."
        }
    }

    /** Açılabilir içerik: "şema://" ya da bilinen şemalar (tel:, sms:, intent: ...). Düz metindeki "Not:" sayılmaz. */
    private val BAGLANTI = Regex(
        "^(?:[a-z][a-z0-9+.-]*://|(?:tel|sms|smsto|mms|mailto|intent|market|geo|javascript|bitcoin|data|file|content):)",
        RegexOption.IGNORE_CASE,
    )

    /** Denetim karakterleri ve yön değiştiren Unicode karakterleri atılır, uzunluk sınırlanır. */
    internal fun guvenliMetin(s: String): String {
        val temiz = s.filter { c ->
            !c.isISOControl() && c !in '\u200B'..'\u200F' && c !in '\u202A'..'\u202E' && c !in '\u2066'..'\u2069'
        }.trim()
        return if (temiz.length > KOD_GOSTERIM_SINIRI) temiz.take(KOD_GOSTERIM_SINIRI) + "…" else temiz
    }

    private fun turkceListe(l: List<String>) = if (l.size == 1) l[0] else l.dropLast(1).joinToString(", ") + " ve " + l.last()
}
