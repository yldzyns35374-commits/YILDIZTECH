package tech.yildiz.turkos.boru.model

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.komut.Komut
import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import tech.yildiz.turkos.boru.komut.KomutKodu
import kotlin.random.Random

class NiyetModeliTest {
    private val egitimSatirlari = javaClass.getResource("/tech/yildiz/turkos/boru/model/niyet_egitim.tsv")!!.readText().lines()
    private val model = NiyetModeli.yerlesik()!!

    /** Tüm sistem (BoruAsistan ile aynı sıra): önce kurallar, anlaşılmazsa model. */
    private fun sistem(m: YerelModel?, cumle: String): Komut {
        val kural = KomutCozumleyici.coz(cumle, KomutKodu.UYGULAMALAR)
        if (kural != Komut.Anlasilmadi || m == null) return kural
        return AracSozlesmesi.coz(m.aracSec(cumle, AracSozlesmesi.semaMetni()), KomutKodu.UYGULAMALAR)
    }

    /** Cihazda bir şey yapan ya da bilgi veren komut ("desteklenmiyor", "bulunamadı" eylem değildir). */
    private fun Komut.eylemMi() = this is Komut.UygulamaAc || this is Komut.AyarAc || this is Komut.AlarmKur ||
        this is Komut.ZamanlayiciKur || this is Komut.NumaraCevir || this is Komut.Medya || this is Komut.KisiselVeri || this is Komut.TakvimOku ||
        this == Komut.SaatSoyle || this == Komut.TarihSoyle

    /** Eğitim etiketini sistem koduna çevirir (sayı/ad gerektirenler yalnızca niyet düzeyinde karşılaştırılır). */
    private fun niyetKodu(k: Komut): String = when (k) {
        is Komut.UygulamaAc, is Komut.UygulamaBulunamadi -> "uygulama"
        is Komut.AlarmKur -> "alarm"
        is Komut.ZamanlayiciKur -> "zamanlayici"
        is Komut.NumaraCevir -> "numara"
        is Komut.AyarAc -> "ayar:${k.ayar.name}"
        is Komut.Medya -> "medya:${k.islem.name}"
        is Komut.KisiselVeri -> "kisisel:${k.ne}"
        is Komut.TakvimOku -> "kisisel:takvim"
        Komut.SaatSoyle -> "saat"
        Komut.TarihSoyle -> "tarih"
        else -> "anlamadim"
    }

    private data class Cv(val dogru: Int, val toplam: Int, val yanlisEylem: Int, val alanDisi: Int)

    /** Deterministik 5 katlı çapraz doğrulama, yalnızca model (kurallar devre dışı). */
    private fun caprazDogrulama(alfa: Double, esik: Double): Cv {
        val ornekler = NiyetModeli.ayristir(egitimSatirlari)
        var dogru = 0
        var yanlisEylem = 0
        var alanDisi = 0
        for (kat in 0 until 5) {
            val egitim = ornekler.filterIndexed { i, _ -> i % 5 != kat }.map { "${it.first}\t${it.second}" }
            val m = NiyetModeli.egit(egitim, alfa, esik)
            ornekler.filterIndexed { i, _ -> i % 5 == kat }.forEach { (etiket, cumle) ->
                val adli = cumle.replace("[", "").replace("]", "")
                val k = AracSozlesmesi.coz(m.aracSec(adli, ""), KomutKodu.UYGULAMALAR)
                if (niyetKodu(k) == etiket) dogru++
                if (etiket == NiyetModeli.ANLAMADIM) {
                    alanDisi++
                    if (k.eylemMi()) yanlisEylem++
                }
            }
        }
        return Cv(dogru, ornekler.size, yanlisEylem, alanDisi)
    }

    @Test
    fun caprazDogrulamaVeParametreSecimi() {
        // Parametreler YALNIZCA bu tabloya göre seçildi; ayrılmış küme bu seçimde kullanılmadı.
        for (alfa in listOf(0.1, 0.5, 1.0)) for (esik in listOf(0.5, 0.7, 0.9)) {
            val cv = caprazDogrulama(alfa, esik)
            println("ÇD alfa=$alfa eşik=$esik: ${cv.dogru}/${cv.toplam} (%${"%.1f".format(100.0 * cv.dogru / cv.toplam)}), alan dışında yanlış eylem ${cv.yanlisEylem}/${cv.alanDisi}")
        }
        val secili = caprazDogrulama(NiyetModeli.VARSAYILAN_ALFA, NiyetModeli.VARSAYILAN_ESIK)
        assertTrue("çapraz doğrulama doğruluğu düştü: $secili", secili.dogru.toDouble() / secili.toplam >= 0.55)
        assertTrue("alan dışında yanlış eylem arttı: $secili", secili.yanlisEylem.toDouble() / secili.alanDisi <= 0.12)
    }

    @Test
    fun ayrilmisKumedeKuralTekBasinaIleKarsilastirma() {
        val satirlar = javaClass.getResource("/niyet_ayrilmis.tsv")!!.readText().lines()
            .filter { it.isNotBlank() && !it.startsWith("#") }.map { it.split('\t').let { p -> p[0] to p[1] } }
        fun olc(m: YerelModel?): Pair<Int, Int> {
            var dogru = 0
            var yanlisEylem = 0
            for ((cumle, beklenen) in satirlar) {
                val k = sistem(m, cumle)
                val kod = KomutKodu.kodla(k)
                if (kod == beklenen) dogru++ else if (m != null) println("  \"$cumle\": beklenen=$beklenen bulunan=$kod")
                if (beklenen == "anlasilmadi" && k.eylemMi()) yanlisEylem++
            }
            return dogru to yanlisEylem
        }
        val alanDisi = satirlar.count { it.second == "anlasilmadi" }
        val (kural, kuralYanlis) = olc(null)
        val (birlikte, birlikteYanlis) = olc(model)
        println("Ayrılmış küme (${satirlar.size}): yalnız kurallar $kural, kurallar+model $birlikte; " +
            "alan dışında yanlış eylem: kurallar $kuralYanlis/$alanDisi, kurallar+model $birlikteYanlis/$alanDisi")
        // Gerileme bekçileri (ilk ölçüm DURUM.md'de); skor şişirmek için ayarlanmaz
        assertTrue("model kurallara katkı sağlamıyor", birlikte >= kural + 10)
        assertTrue("alan dışında çok fazla yanlış eylem", birlikteYanlis <= 3)
    }

    @Test
    fun ciktiHerZamanSozlesmeyeUyarVeIstisnaYok() {
        val r = Random(42)
        val harfler = "abcçdefgğhıijklmnoöprsştuüvyz0123456789 '\"{}[]:,\\\t\n"
        repeat(5_000) {
            val metin = String(CharArray(r.nextInt(0, 80)) { harfler[r.nextInt(harfler.length)] })
            val cikti = model.aracSec(metin, "")
            assertNotNull("JSON değil: $cikti", cikti?.let(KisitliJson::nesne))
            AracSozlesmesi.coz(cikti, KomutKodu.UYGULAMALAR) // istisna fırlatmamalı
        }
    }

    @Test
    fun sayiCikarilamazsaEylemYok() {
        // Niyet alarm/zamanlayıcı/arama olsa bile sayı yoksa model uydurmaz
        for (c in listOf("beni erkenden uyandır", "biraz süre tut", "şu numarayı tuşla")) {
            val k = AracSozlesmesi.coz(model.aracSec(c, ""), KomutKodu.UYGULAMALAR)
            assertTrue("$c → $k", k !is Komut.AlarmKur && k !is Komut.ZamanlayiciKur && k !is Komut.NumaraCevir)
        }
    }

    @Test
    fun kuruluOlmayanUygulamaBaskasiylaKarismaz() {
        val k = AracSozlesmesi.coz(model.aracSec("tiktoku bir açıver", ""), KomutKodu.UYGULAMALAR)
        assertTrue("$k", k is Komut.UygulamaBulunamadi || k == Komut.Anlasilmadi)
    }

    @Test
    fun yerlesikModelBirKezEgitilir() {
        assertTrue(NiyetModeli.yerlesik() === NiyetModeli.yerlesik())
        assertEquals(NiyetModeli.ANLAMADIM, model.tahmin("").etiket)
    }
}
