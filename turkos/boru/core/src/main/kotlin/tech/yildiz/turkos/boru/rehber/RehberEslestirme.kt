package tech.yildiz.turkos.boru.rehber

import tech.yildiz.turkos.boru.komut.KomutCozumleyici

/** Rehberdeki bir telefon kaydı. Yalnızca eşleştirme için bellekte tutulur, saklanmaz. */
data class RehberKaydi(val ad: String, val numara: String)

/**
 * "annemi ara", "Ahmet'i ara", "Zeynep Yılmaz'ı ara" → rehberdeki kişi(ler).
 *
 * Türkçe belirtme durumu ekleri çıkarılarak aday kökler üretilir ("annemi" → "annem",
 * "ahmedi" → "ahmet", "ayşeyi" → "ayşe"). Yalnızca en iyi puanlı eşleşmeler döner; tek eşleşme
 * yoksa kullanıcı listeden seçer. Saf Kotlin: Android'e bağlı değildir, JVM'de test edilir.
 */
object RehberEslestirme {
    const val AZAMI_SONUC = 10

    /** Kesme işaretinden sonra ayrı kelime olarak kalan ekler ("ahmet'i" → "ahmet i"). */
    private val AYRIK_EKLER = setOf("i", "u", "yi", "yu", "ni", "nu", "e", "a", "ye", "ya", "ne", "na", "le", "la", "yle", "yla")

    /** Bitişik belirtme/yönelme ekleri, uzundan kısaya. */
    private val EKLER = listOf("yi", "yu", "ni", "nu", "ye", "ya", "i", "u", "e", "a")

    /** Ünsüz yumuşamasının tersi: "ahmedi" → "ahmet", "zeynebi" → "zeynep", "melegi" → "melek". */
    private val YUMUSAMA = mapOf('d' to 't', 'b' to 'p', 'g' to 'k', 'c' to 'c')

    /** Sorgunun kelimeleri; son kelime için olası kökler. */
    fun kokler(sorgu: String): List<List<String>> {
        val k = KomutCozumleyici.normalize(sorgu).split(' ').filter { it.isNotEmpty() }
            .dropLastWhile { it in AYRIK_EKLER }
        if (k.isEmpty()) return emptyList()
        val son = k.last()
        val adaylar = linkedSetOf(son)
        for (ek in EKLER) {
            if (son.length - ek.length >= 2 && son.endsWith(ek)) {
                val kok = son.dropLast(ek.length)
                adaylar += kok
                YUMUSAMA[kok.last()]?.let { adaylar += kok.dropLast(1) + it }
            }
        }
        return adaylar.map { k.dropLast(1) + it }
    }

    /** Numarayı çevirici için temizler: boşluk/tire/parantez atılır; yalnızca baştaki "+" ve 3–15 rakam kalır. */
    fun numaraTemizle(ham: String): String? {
        val t = ham.trim()
        val arti = t.startsWith("+")
        val rakam = t.filter { it in '0'..'9' }
        if (t.any { it == '*' || it == '#' || it.isLetter() } || rakam.length !in 3..15) return null
        return (if (arti) "+" else "") + rakam
    }

    fun bul(sorgu: String, kayitlar: List<RehberKaydi>): List<RehberKaydi> {
        val adaylar = kokler(sorgu)
        if (adaylar.isEmpty()) return emptyList()
        val puanli = kayitlar.mapNotNull { kayit ->
            val numara = numaraTemizle(kayit.numara) ?: return@mapNotNull null
            val ad = KomutCozumleyici.normalize(kayit.ad).split(' ').filter { it.isNotEmpty() }
            val p = adaylar.maxOf { puan(it, ad) }
            if (p > 0) Triple(kayit.copy(numara = numara), p, ad) else null
        }
        val enIyi = puanli.maxOfOrNull { it.second } ?: return emptyList()
        return puanli.filter { it.second == enIyi }.map { it.first }.distinctBy { it.numara }.take(AZAMI_SONUC)
    }

    /**
     * 4: ad tamamen aynı; 3: her sorgu kelimesi bir ad kelimesine eşit; 2: her sorgu kelimesi bir ad
     * kelimesinin başı (en az 3 harf); 1: ad kelimesi sorgu kelimesinin başı ("annem" → "Anne").
     */
    private fun puan(sorgu: List<String>, ad: List<String>): Int {
        if (ad.isEmpty()) return 0
        if (sorgu == ad) return 4
        if (sorgu.all { s -> ad.any { it == s } }) return 3
        if (sorgu.all { s -> s.length >= 3 && ad.any { it.startsWith(s) } }) return 2
        if (sorgu.size == 1 && ad.any { it.length >= 3 && sorgu[0].startsWith(it) && sorgu[0].length - it.length <= 2 }) return 1
        return 0
    }
}
