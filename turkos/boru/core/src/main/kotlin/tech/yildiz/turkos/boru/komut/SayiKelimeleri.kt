package tech.yildiz.turkos.boru.komut

/**
 * Yazıyla söylenen Türkçe sayıları rakama çevirir ("yedide" → "7 de", "on beş" → "15").
 * Yalnızca alarm/zamanlayıcı bağlamında kullanılır: "bir", "on" gibi kelimeler başka
 * cümlelerde sayı değildir ("bir şarkı çal", "onu ara").
 *
 * Girdi [KomutCozumleyici.normalize] edilmiş kelimelerdir (ASCII'ye katlanmış).
 */
internal object SayiKelimeleri {
    private val BIRLER = mapOf(
        "sifir" to 0, "bir" to 1, "iki" to 2, "uc" to 3, "dort" to 4,
        "bes" to 5, "alti" to 6, "yedi" to 7, "sekiz" to 8, "dokuz" to 9,
    )
    private val ONLAR = mapOf(
        "on" to 10, "yirmi" to 20, "otuz" to 30, "kirk" to 40, "elli" to 50,
        "altmis" to 60, "yetmis" to 70, "seksen" to 80, "doksan" to 90,
    )

    /**
     * Sayıya eklenebilen hâl ekleri (ASCII'ye katlanmış; ünlü uyumunun tüm biçimleri).
     * Belirtme hâli (-ı/-u/-yı) bilerek yok: "onu" bir zamirdir, alarm/zamanlayıcıda
     * sayılar bu hâlde pek söylenmez.
     */
    private val EKLER = setOf(
        "", "de", "da", "te", "ta", "e", "a", "ye", "ya",
        "den", "dan", "ten", "tan", "yle", "yla",
    )

    /** "bir" yalın hâliyle ancak ardından birim gelirse sayıdır ("bir saat", "bir buçuk"). */
    private val BIRIMLER = listOf("saat", "dakika", "saniye", "dk", "sn", "bucuk")

    private data class Parca(val deger: Int, val onlar: Boolean, val ek: String)

    private fun coz(kelime: String): Parca? {
        for ((kok, deger) in ONLAR) {
            val ek = kelime.removePrefix(kok)
            if (kelime.startsWith(kok) && ek in EKLER) return Parca(deger, true, ek)
        }
        for ((kok, deger) in BIRLER) {
            val ek = kelime.removePrefix(kok)
            if (kelime.startsWith(kok) && ek in EKLER) return Parca(deger, false, ek)
        }
        return null
    }

    fun rakamla(kelimeler: List<String>): List<String> {
        val sonuc = mutableListOf<String>()
        var i = 0
        while (i < kelimeler.size) {
            val p = coz(kelimeler[i])
            val sonraki = kelimeler.getOrNull(i + 1)
            if (p == null || (kelimeler[i] == "bir" && BIRIMLER.none { sonraki?.startsWith(it) == true })) {
                sonuc += kelimeler[i]
                i++
                continue
            }
            var deger = p.deger
            var ek = p.ek
            // "on beş", "kırk beşte": onlar + birler (ek yalnızca sonda olabilir)
            val ikinci = sonraki?.let(::coz)
            if (p.onlar && p.ek.isEmpty() && ikinci != null && !ikinci.onlar && ikinci.deger > 0) {
                deger += ikinci.deger
                ek = ikinci.ek
                i++
            }
            sonuc += deger.toString()
            if (ek.isNotEmpty()) sonuc += ek
            i++
        }
        return sonuc
    }
}
