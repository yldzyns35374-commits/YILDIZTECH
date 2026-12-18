package tech.yildiz.turkos.boru.komut

/**
 * Hafıza komutları:
 *  - "hatırla: annemin doğum günü 5 Mayıs", "unutma: süt al", "not al ...", "... bunu aklında tut"
 *  - "özel olarak hatırla ...", "gizlice hatırla ..." / "... gizli hatırla" → özel (şifreli) hafıza
 *  - "ne hatırlıyorsun", "hafızanı göster"
 *  - "sütü unut", "unut süt" → genel hafızadan eşleşenleri sil; "her şeyi unut" sesle YAPILMAZ
 *
 * İçerik kullanıcının özgün yazımıyla döner (büyük harf, Türkçe karakter korunur).
 * "hatırlat" (zamanlı hatırlatıcı) bilerek hafıza komutu değildir.
 */
internal object HafizaKomutlari {
    private val YAZ_FIILLERI = listOf(listOf("hatirla"), listOf("unutma"), listOf("aklinda", "tut"), listOf("not", "al"))
    private val OZEL_ISARETLERI = listOf(listOf("ozel", "olarak"), listOf("gizlice"), listOf("gizli"), listOf("ozel"))
    private val GOSTER = setOf(
        "ne hatirliyorsun", "neler hatirliyorsun", "hafizani goster", "hafizanda ne var", "hafizada ne var",
        "ne biliyorsun", "neler biliyorsun", "bende ne biliyorsun", "hafizan",
    )
    private val HEPSI = setOf("her seyi unut", "hepsini unut", "hafizani sil", "hafizayi sil", "hafizani temizle")

    fun coz(metin: String, n: String): Komut? {
        if (n in GOSTER) return Komut.HafizaGoster
        if (n in HEPSI) return Komut.HepsiniUnut

        // Özgün sözcükler ve her birinin normalize hali (eşleme normalize, içerik özgün)
        val ham = metin.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }
        val nk = ham.map { KomutCozumleyici.normalize(it) }

        fun basta(kalip: List<String>, i: Int = 0) = nk.size >= i + kalip.size && nk.subList(i, i + kalip.size) == kalip
        fun sonda(kalip: List<String>, son: Int = nk.size) = son >= kalip.size && nk.subList(son - kalip.size, son) == kalip

        // --- Yazma: fiil başta ---
        for (fiil in YAZ_FIILLERI) {
            // "özel olarak hatırla X"
            for (ozel in OZEL_ISARETLERI) {
                if (basta(ozel) && basta(fiil, ozel.size)) return hatirla(ham.drop(ozel.size + fiil.size), true)
            }
            if (basta(fiil)) {
                // "hatırla özel olarak X" / "hatırla gizlice X"
                for (ozel in OZEL_ISARETLERI) {
                    if (basta(ozel, fiil.size)) return hatirla(ham.drop(fiil.size + ozel.size), true)
                }
                return hatirla(ham.drop(fiil.size), false)
            }
        }
        // --- Yazma: fiil sonda ("X bunu gizlice hatırla") ---
        for (fiil in YAZ_FIILLERI) {
            if (fiil == listOf("unutma") || !sonda(fiil)) continue
            var son = nk.size - fiil.size
            var ozelMi = false
            for (ozel in OZEL_ISARETLERI) {
                if (sonda(ozel, son)) {
                    son -= ozel.size
                    ozelMi = true
                    break
                }
            }
            if (son > 0 && nk[son - 1] in setOf("bunu", "sunu", "bunuda")) son--
            return hatirla(ham.take(son), ozelMi)
        }
        // --- Silme ---
        if (basta(listOf("unut"))) return Komut.Unut(sorgu(ham.drop(1)))
        if (sonda(listOf("unut"))) {
            var son = nk.size - 1
            if (son > 0 && nk[son - 1] in setOf("bunu", "sunu")) son--
            return Komut.Unut(sorgu(ham.take(son)))
        }
        return null
    }

    private fun hatirla(sozcukler: List<String>, ozel: Boolean) = Komut.Hatirla(icerik(sozcukler), ozel)

    /** Baştaki/sondaki ":" "," "-" gibi işaretleri atar; yazım korunur. */
    private fun icerik(sozcukler: List<String>): String =
        sozcukler.joinToString(" ").trim().trim(':', ',', '-', '.', ';', ' ', '"', '“', '”')

    /** Silme sorgusu: ayrıca kesme işaretinden sonraki eki atar ("süt'ü" → "süt"). */
    private fun sorgu(sozcukler: List<String>): String =
        icerik(sozcukler.map { it.substringBefore('\'').substringBefore('’') })
}
