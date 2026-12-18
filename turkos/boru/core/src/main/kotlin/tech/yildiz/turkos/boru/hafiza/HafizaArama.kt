package tech.yildiz.turkos.boru.hafiza

import tech.yildiz.turkos.boru.komut.KomutCozumleyici

/**
 * Genel hafızadan soru yanıtlama: "annemin doğum günü ne zaman?" → "annemin doğum günü 5 Mayıs".
 *
 * Yalnızca soru biçimindeki cümlelerde ve yalnızca GENEL hafızada arar (özel hafıza BÖRÜ için
 * okunamaz). Basit ve açıklanabilir: sorunun içerik kelimelerinin yarısından fazlası kayıtta
 * (Türkçe ek toleransıyla) geçmelidir. Uydurma yoktur; eşleşme yoksa sonuç boştur.
 */
object HafizaArama {
    private val SORU_KELIMELERI = setOf(
        "ne", "neydi", "nedir", "nerede", "neredeydi", "nereye", "zaman", "kac", "kim", "kimdi", "hangi",
        "nasil", "mi", "mu", "misin", "musun", "miydi", "muydu",
    )
    private val DOLGU = SORU_KELIMELERI + setOf(
        "benim", "bana", "acaba", "soyle", "soyler", "hatirliyor", "hatirliyorsun", "biliyor", "biliyorsun",
        "idi", "bir", "bu", "su", "o", "ve", "ile", "da", "de",
    )

    fun soruMu(metin: String): Boolean {
        if (metin.trim().endsWith("?")) return true
        return KomutCozumleyici.normalize(metin).split(' ').any { it in SORU_KELIMELERI }
    }

    /**
     * Yalnızca EN YÜKSEK puanı alan kayıtlar (en yeni önce, en fazla [sinir]): "annemin doğum günü"
     * sorusuna "babamın doğum günü" de eklenmez. Eşleşme yoksa boş liste.
     */
    fun ara(soru: String, kayitlar: List<HafizaKaydi>, sinir: Int = 3): List<HafizaKaydi> {
        val icerik = KomutCozumleyici.normalize(soru).split(' ').filter { it.length >= 2 && it !in DOLGU }
        if (icerik.isEmpty()) return emptyList()
        val gereken = icerik.size / 2 + 1
        return kayitlar
            .map { k ->
                val tek = KomutCozumleyici.normalize(k.metin).split(' ')
                // Bitişik çiftler de denenir: "Wi-Fi" → "wi fi" ↔ sorudaki "wifi"
                val kelimeler = tek + tek.zipWithNext { a, b -> a + b }
                k to icerik.count { s -> kelimeler.any { benzer(s, it) } }
            }
            .filter { (_, puan) -> puan >= gereken }
            .let { adaylar ->
                val enIyi = adaylar.maxOfOrNull { it.second } ?: return emptyList()
                adaylar.filter { it.second == enIyi }.sortedByDescending { it.first.zaman }
            }
            .take(sinir)
            .map { it.first }
    }

    /**
     * Türkçe ek toleransı: "arabam" ~ "arabayı" (ortak gövde "araba"), "ali" ~ "alinin".
     * Bilinen sınır: kısa kelime uzununun başıysa ek sayılır ("kar" ~ "kardeş").
     */
    internal fun benzer(a: String, b: String): Boolean {
        if (a == b) return true
        val kisa = minOf(a.length, b.length)
        if (kisa < 3) return false
        val ortak = a.zip(b).takeWhile { (x, y) -> x == y }.size
        return ortak == kisa || (ortak >= 4 && ortak >= kisa - 2)
    }
}
