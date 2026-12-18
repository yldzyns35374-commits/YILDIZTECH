package tech.yildiz.turkos.boru.rehber

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class RehberEslestirmeTest {
    private val rehber = listOf(
        RehberKaydi("Annem", "0555 111 22 33"),
        RehberKaydi("Babam", "+90 (532) 444-55-66"),
        RehberKaydi("Ahmet Yılmaz", "05001112233"),
        RehberKaydi("Ahmet Kaya", "05004445566"),
        RehberKaydi("Ayşe", "05327778899"),
        RehberKaydi("Zeynep Demir", "05551234567"),
        RehberKaydi("Ali Veli", "05559998877"),
        RehberKaydi("Alişan Usta", "05550001122"),
        RehberKaydi("Servis", "*123#"),
    )

    private fun numaralar(s: String) = RehberEslestirme.bul(s, rehber).map { it.numara }

    @Test
    fun turkceEklerCikarilir() {
        assertEquals(listOf("05551112233"), numaralar("annemi"))
        assertEquals(listOf("+905324445566"), numaralar("babamı"))
        assertEquals(listOf("05327778899"), numaralar("ayşeyi"))
        assertEquals(listOf("05327778899"), numaralar("ayse yi")) // "Ayşe'yi" normalize edilince
        assertEquals(listOf("05551234567"), numaralar("zeynebi")) // b → p yumuşaması
    }

    @Test
    fun birdenCokEslesmeHepsiDoner() {
        assertEquals(setOf("05001112233", "05004445566"), numaralar("ahmedi").toSet())
        assertEquals(listOf("05001112233"), numaralar("ahmet yılmazı"))
    }

    @Test
    fun tamEslesmeOnekEslesmesindenOnceGelir() {
        // "ali" tam eşleşmesi "Alişan"ı dışarıda bırakır
        assertEquals(listOf("05559998877"), numaralar("aliyi"))
    }

    @Test
    fun bulunamayanVeTehlikeliNumara() {
        assertTrue(numaralar("mehmedi").isEmpty())
        assertTrue("USSD/MMI kodu çeviriciye gitmez", numaralar("servisi").isEmpty())
        assertNull(RehberEslestirme.numaraTemizle("12"))
        assertNull(RehberEslestirme.numaraTemizle("0555*123"))
        assertEquals("+905551112233", RehberEslestirme.numaraTemizle("+90 555 111 22 33"))
    }

    @Test
    fun bosSorgu() {
        assertTrue(numaralar("").isEmpty())
        assertTrue(numaralar("i").isEmpty())
    }
}
