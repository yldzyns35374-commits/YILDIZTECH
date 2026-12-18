package tech.yildiz.turkos.boru

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.guvenlik.BellekIzinDeposu
import tech.yildiz.turkos.boru.guvenlik.IzinKapisi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Komut
import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import tech.yildiz.turkos.boru.komut.Uygulama
import tech.yildiz.turkos.boru.protokol.Protokol
import java.time.LocalDateTime
import kotlin.random.Random

/**
 * Bulanık (rastgele girdi) sağlamlık testi. Sabit tohum: başarısızlık her zaman tekrarlanabilir.
 *
 * Özellikler:
 *  1. Hiçbir girdi istisna fırlatmaz.
 *  2. Aynı girdi her zaman aynı sonucu verir (deterministik).
 *  3. Her yanıt protokolden bozulmadan geçer.
 *  4. Hassas yetkiler onaysızken hiçbir girdi onları "izin verildi" yapamaz.
 */
class SaglamlikTest {
    private val rastgele = Random(20261218)
    private val uygulamalar = listOf(
        Uygulama("Kamera", "com.android.camera2"),
        Uygulama("WhatsApp", "com.whatsapp"),
        Uygulama("Hesap Makinesi", "com.android.calculator2"),
        Uygulama("", "bos.etiket"),
        Uygulama("ç", "tek.harf"),
    )
    private val kelimeler = listOf(
        "aç", "kapat", "alarm", "zamanlayıcı", "ara", "saat", "kaç", "müziği", "durdur", "sesi",
        "kıs", "wifi", "rehber", "dinle", "buçuk", "akşam", "25", "0", "99999999999999999999",
        "'", "’", "İ", "ı", "ğ", "😀", "\u0000", "\n", "\t", "  ", "*#06#", "112", "dakika", "saniye",
    )

    private fun rastgeleMetin(): String = when (rastgele.nextInt(3)) {
        0 -> List(rastgele.nextInt(0, 8)) { kelimeler.random(rastgele) }.joinToString(" ")
        1 -> String(CharArray(rastgele.nextInt(0, 60)) { rastgele.nextInt(0, 0xD7FF).toChar() })
        else -> String(CharArray(rastgele.nextInt(0, 30)) { "aç 0123456789'ıİşŞğ:.,".random(rastgele) })
    }

    @Test
    fun rastgeleGirdilerGuvenli() {
        val kapi = IzinKapisi(BellekIzinDeposu())
        val asistan = BoruAsistan(kapi, simdi = { LocalDateTime.of(2026, 1, 1, 0, 0) })
        repeat(5_000) {
            val metin = rastgeleMetin()
            val y1 = asistan.isle(metin, uygulamalar)
            val y2 = asistan.isle(metin, uygulamalar)
            assertEquals("deterministik olmalı: \"$metin\"", y1, y2)
            assertEquals("protokol: \"$metin\"", y1, Protokol.coz(Protokol.kodla(y1)))
        }
        val hassasIzinVerilen = kapi.denetimKaydi()
            .filter { it.yetki.hassas && it.sonuc == "izin verildi" }
        assertTrue("onaysız hassas yetki verildi: $hassasIzinVerilen", hassasIzinVerilen.isEmpty())
        assertTrue(Yetki.entries.filter { it.hassas }.none { kapi.izinliMi(it) })
    }

    @Test
    fun bulunanHatalarinRegresyonu() {
        // Bulanık testin bulduğu çökme: Int'e sığmayan sayı
        assertEquals(Komut.AlarmSaatiEksik, KomutCozumleyici.coz("99999999999999999999'a alarm kur", uygulamalar))
        // Başka yazı sistemlerinin rakamları sayı sayılmaz
        assertEquals(Komut.AlarmSaatiEksik, KomutCozumleyici.coz("٧ alarm", uygulamalar))
        assertEquals(Komut.IsimleArama("٣٣٣"), KomutCozumleyici.coz("٣٣٣ ara", uygulamalar))
        // Toplam taşmaz: 7 × 99999 saat sınır dışı
        assertEquals(Komut.ZamanlayiciSuresiEksik, KomutCozumleyici.coz("99999 saat ".repeat(7) + "zamanlayıcı", uygulamalar))
    }

    @Test
    fun cokUzunGirdi() {
        val uzun = "kamera aç ".repeat(20_000)
        // Servis 500 karakterle sınırlar; çekirdek yine de çökmeden cevap vermeli
        KomutCozumleyici.coz(uzun, uygulamalar)
        KomutCozumleyici.coz("9".repeat(100_000) + " ara", uygulamalar)
        KomutCozumleyici.coz("9".repeat(100_000) + " dakika zamanlayıcı", uygulamalar)
    }
}
