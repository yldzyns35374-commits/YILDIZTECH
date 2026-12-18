package tech.yildiz.turkos.launcher.ui

import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import tech.yildiz.turkos.boru.komut.Uygulama

/**
 * Ana ekran arama kutusu: Türkçe karakter ve büyük/küçük harf duyarsız.
 * "sa" → "Saat", "Ayarlar" değil; "hes mak" → "Hesap Makinesi".
 * Sıralama: etiketin başı eşleşenler, sonra bir kelimesinin başı eşleşenler, sonra içinde geçenler.
 */
object UygulamaFiltresi {
    fun filtrele(uygulamalar: List<Uygulama>, sorgu: String): List<Uygulama> {
        val parcalar = KomutCozumleyici.normalize(sorgu).split(' ').filter { it.isNotEmpty() }
        if (parcalar.isEmpty()) return uygulamalar
        return uygulamalar
            .mapNotNull { u -> puan(KomutCozumleyici.normalize(u.etiket), parcalar)?.let { u to it } }
            .sortedWith(compareBy({ it.second }, { it.first.etiket.lowercase() }))
            .map { it.first }
    }

    /** null = eşleşmedi. Küçük puan = daha iyi. */
    private fun puan(etiket: String, parcalar: List<String>): Int? {
        val kelimeler = etiket.split(' ')
        // Her sorgu parçası etiketin bir kelimesinin başıyla eşleşmeli (sırası serbest)
        if (parcalar.all { p -> kelimeler.any { it.startsWith(p) } }) {
            return if (etiket.startsWith(parcalar.first())) 0 else 1
        }
        if (etiket.replace(" ", "").contains(parcalar.joinToString(""))) return 2
        return null
    }
}
