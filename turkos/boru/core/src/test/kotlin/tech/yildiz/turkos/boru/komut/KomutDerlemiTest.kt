package tech.yildiz.turkos.boru.komut

import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * V2 çıkış ölçütünün çözümleyici tarafı: Türkçe komut derleminde doğruluk ≥ %95.
 * (Asıl ölçüt referans cihazda, gerçek konuşma tanıma çıktısıyla ölçülecek; bu test
 * yalnızca metin → komut adımını ölçer.)
 */
class KomutDerlemiTest {
    private val uygulamalar = KomutKodu.UYGULAMALAR
    private fun kodla(k: Komut) = KomutKodu.kodla(k)

    private fun olc(dosya: String): Pair<Int, List<String>> {
        val satirlar = javaClass.getResource(dosya)!!.readText().lines()
            .filter { it.isNotBlank() && !it.startsWith("#") }
            .map { it.split('\t').also { p -> require(p.size == 2) { "bozuk satır: $it" } } }
        val hatalar = satirlar.mapNotNull { (cumle, beklenen) ->
            val bulunan = kodla(KomutCozumleyici.coz(cumle, uygulamalar))
            if (bulunan == beklenen) null else "  \"$cumle\": beklenen=$beklenen bulunan=$bulunan"
        }
        val dogruluk = 1.0 - hatalar.size.toDouble() / satirlar.size
        println("$dosya: ${satirlar.size - hatalar.size}/${satirlar.size} doğru (%${"%.1f".format(dogruluk * 100)})")
        hatalar.forEach(::println)
        return satirlar.size to hatalar
    }

    @Test
    fun derlemdeDogrulukYuzdeDoksanBesUstunde() {
        val (toplam, hatalar) = olc("/komut_derlemi.tsv")
        assertTrue("en az 30 komut olmalı", toplam >= 30)
        assertTrue("doğruluk %95'in altında:\n" + hatalar.joinToString("\n"), 1.0 - hatalar.size.toDouble() / toplam >= 0.95)
    }

    /** Ayarlanmamış kümede genelleme. Eşik daha düşük: amaç gerilemeyi yakalamak, skor şişirmek değil. */
    @Test
    fun ayrilmisKumedeDogrulukYuzdeSeksenUstunde() {
        val (toplam, hatalar) = olc("/komut_derlemi_ayrilmis.tsv")
        assertTrue("doğruluk %80'in altında:\n" + hatalar.joinToString("\n"), 1.0 - hatalar.size.toDouble() / toplam >= 0.80)
    }
}
