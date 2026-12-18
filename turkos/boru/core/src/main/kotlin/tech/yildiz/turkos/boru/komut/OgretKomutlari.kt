package tech.yildiz.turkos.boru.komut

/**
 * Kısayol öğretme komutları:
 *  - "öğret: iş = slack aç", "öğret iş demek slack aç", "iş dediğimde slack aç"
 *  - "kısayolları göster", "neler öğrettim"
 *  - "kısayolu sil iş", "iş kısayolunu sil"
 */
internal object OgretKomutlari {
    private val AYRACLAR = setOf("demek", "dedigimde", "deyince", "dersem", "denince")
    private val GOSTER = setOf("kisayollari goster", "kisayollarimi goster", "neler ogrettim", "ne ogrettim", "kisayollar")

    fun coz(metin: String, n: String): Komut? {
        if (n in GOSTER) return Komut.KisayollariGoster
        val nk = n.split(' ')
        if (nk.size >= 3 && nk[0] == "kisayolu" && nk[1] == "sil") return Komut.KisayolSil(nk.drop(2).joinToString(" "))
        if (nk.size >= 3 && nk.last() == "sil" && nk[nk.size - 2].startsWith("kisayol")) {
            return Komut.KisayolSil(nk.dropLast(2).joinToString(" "))
        }

        val ham = metin.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }
        val ogretBasta = ham.isNotEmpty() && KomutCozumleyici.normalize(ham[0]) == "ogret"
        val govde = if (ogretBasta) ham.drop(1) else ham
        val govdeMetni = govde.joinToString(" ").trim().trimStart(':').trim()

        // "öğret: X = Y"
        if (ogretBasta && '=' in govdeMetni) {
            val (x, y) = govdeMetni.split('=', limit = 2)
            return ogret(x, y)
        }
        // "X demek Y" / "X dediğimde Y"
        val gk = govde.map { KomutCozumleyici.normalize(it) }
        val i = gk.indexOfFirst { it in AYRACLAR }
        val hafizaCumlesi = gk.firstOrNull() in setOf("hatirla", "unutma", "not")
        if (i > 0 && i < govde.size - 1 && !hafizaCumlesi && (ogretBasta || gk[i] != "demek")) {
            return ogret(govde.take(i).joinToString(" "), govde.drop(i + 1).joinToString(" "))
        }
        return if (ogretBasta) Komut.Ogret("", "") else null
    }

    private fun ogret(x: String, y: String) =
        Komut.Ogret(KomutCozumleyici.normalize(x), y.trim().trim(':', ',', '"', '“', '”').trim())
}
