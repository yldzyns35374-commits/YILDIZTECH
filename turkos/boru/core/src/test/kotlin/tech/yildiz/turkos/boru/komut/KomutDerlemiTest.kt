package tech.yildiz.turkos.boru.komut

import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * V2 çıkış ölçütünün çözümleyici tarafı: Türkçe komut derleminde doğruluk ≥ %95.
 * (Asıl ölçüt referans cihazda, gerçek konuşma tanıma çıktısıyla ölçülecek; bu test
 * yalnızca metin → komut adımını ölçer.)
 */
class KomutDerlemiTest {
    private val uygulamalar = listOf(
        "Kamera" to "com.android.camera2", "WhatsApp" to "com.whatsapp", "YouTube" to "com.google.android.youtube",
        "Haritalar" to "com.google.android.apps.maps", "Hesap Makinesi" to "com.android.calculator2",
        "Spotify" to "com.spotify.music", "Instagram" to "com.instagram.android", "Galeri" to "com.android.gallery3d",
        "Chrome" to "com.android.chrome", "Saat" to "com.android.deskclock", "Telefon" to "com.android.dialer",
        "Mesajlar" to "com.android.messaging",
    ).map { (etiket, paket) -> Uygulama(etiket, paket) }

    private fun kodla(k: Komut): String = when (k) {
        is Komut.UygulamaAc -> "uygulama:${k.uygulama.etiket}"
        is Komut.UygulamaBulunamadi -> "bulunamadi"
        is Komut.AyarAc -> "ayar:${k.ayar.name}"
        Komut.SaatSoyle -> "saat"
        Komut.TarihSoyle -> "tarih"
        is Komut.KisiselVeri -> "kisisel:${k.ne}"
        Komut.SesliDinleme -> "dinle"
        is Komut.AlarmKur -> "alarm:%02d:%02d".format(k.saat, k.dakika)
        Komut.AlarmSaatiEksik -> "alarm-eksik"
        is Komut.ZamanlayiciKur -> "zamanlayici:${k.saniye}"
        Komut.ZamanlayiciSuresiEksik -> "zamanlayici-eksik"
        is Komut.NumaraCevir -> "numara:${k.numara}"
        is Komut.Medya -> "medya:${k.islem.name}"
        is Komut.IsimleArama -> "isimle:${k.ad}"
        is Komut.Hatirla -> (if (k.ozel) "ozel-hatirla:" else "hatirla:") + k.metin
        Komut.HafizaGoster -> "hafiza-goster"
        is Komut.Unut -> "unut:${k.sorgu}"
        Komut.HepsiniUnut -> "hepsini-unut"
        is Komut.Ogret -> "ogret:${k.tetik}=${k.komut}"
        Komut.KisayollariGoster -> "kisayol-goster"
        is Komut.KisayolSil -> "kisayol-sil:${k.tetik}"
        is Komut.Desteklenmiyor -> "desteklenmiyor"
        Komut.Bos -> "bos"
        Komut.Anlasilmadi -> "anlasilmadi"
    }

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
