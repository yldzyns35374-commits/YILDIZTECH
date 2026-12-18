package tech.yildiz.turkos.boru.bulut

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.model.KisitliJson

class BulutTest {
    @Test
    fun adresYalnizcaHttps() {
        assertEquals("https://boru.ornek.tr/ask", BulutSozlesmesi.istekAdresi("https://boru.ornek.tr/"))
        assertEquals("https://boru.ornek.tr:8443/ask", BulutSozlesmesi.istekAdresi(" https://boru.ornek.tr:8443/ask "))
        for (gecersiz in listOf(
            "", "http://boru.ornek.tr", "ftp://x.tr", "boru.ornek.tr", "https://", "https://kullanici:sifre@boru.ornek.tr",
            "https://boru.ornek.tr/?q=1", "https://boru.ornek.tr/#x", "javascript:alert(1)", "https://" + "a".repeat(300) + ".tr",
        )) {
            assertNull("reddedilmeliydi: $gecersiz", BulutSozlesmesi.istekAdresi(gecersiz))
        }
        assertEquals("boru.ornek.tr", BulutSozlesmesi.hedefAdi("https://boru.ornek.tr:8443/ask"))
    }

    @Test
    fun istekGovdesiGecerliJson() {
        val metin = "Ali \"dedi\" ki: \\ yol\nyeni satır\u0001"
        val n = KisitliJson.nesne(BulutSozlesmesi.istekGovdesi(metin))!!
        assertEquals(metin, n["text"])
        assertEquals(1, n.size)
    }

    @Test
    fun yanitCozumu() {
        assertEquals("Merhaba!", BulutSozlesmesi.yanitCoz("""{"answer":"Merhaba!","reply":"Merhaba!"}"""))
        assertEquals("x", BulutSozlesmesi.yanitCoz("""{"reply":" x "}"""))
        // Python BÖRÜ yanıtı iki alanda tekrarlar; uzun yanıt reddedilmez, kırpılır
        val uzun = "a".repeat(3000)
        assertEquals(BulutSozlesmesi.AZAMI_YANIT, BulutSozlesmesi.yanitCoz("{\"answer\":\"$uzun\",\"reply\":\"$uzun\"}")!!.length)
        for (g in listOf("", "<html>", """{"reply":5}""", """{"reply":""}""", """{"baska":"x"}""")) {
            assertNull(g, BulutSozlesmesi.yanitCoz(g))
        }
    }

    @Test
    fun kisiselBilgiUyarilari() {
        assertEquals(listOf("telefon numarası"), KisiselBilgiDenetimi.uyarilar("beni 0555 123 45 67 numarasından ara"))
        assertEquals(listOf("e-posta adresi"), KisiselBilgiDenetimi.uyarilar("ali.veli@ornek.com adresine yaz"))
        assertEquals(listOf("T.C. kimlik numarası"), KisiselBilgiDenetimi.uyarilar("kimlik no 12345678901"))
        assertEquals(listOf("IBAN"), KisiselBilgiDenetimi.uyarilar("TR12 0006 1005 1978 6457 8413 26 hesabına"))
        assertTrue(KisiselBilgiDenetimi.uyarilar("İstanbul'un nüfusu ne kadar").isEmpty())
        assertTrue(KisiselBilgiDenetimi.uyarilar("2026 yılında ne oldu").isEmpty())
    }

    @Test
    fun kuyrukTekKullanimlikVeSureli() {
        var simdi = 0L
        val k = BulutKuyrugu(saat = { simdi }, omurMs = 1000, sinir = 2)
        val a = k.ekle("birinci")
        assertTrue(Regex("[0-9a-f]{32}").matches(a))
        assertEquals("birinci", k.bak(a))
        assertEquals("birinci", k.al(a))
        assertNull("ikinci kez alınamaz", k.al(a))
        val b = k.ekle("iki")
        simdi = 2000
        assertNull("süresi doldu", k.bak(b))
        val c1 = k.ekle("c1")
        val c2 = k.ekle("c2")
        val c3 = k.ekle("c3")
        assertNull("sınır aşılınca en eski düşer", k.bak(c1))
        assertEquals("c2", k.bak(c2))
        assertEquals("c3", k.bak(c3))
        assertNotEquals(c2, c3)
        assertNull(k.bak("ffffffffffffffffffffffffffffffff"))
    }
}
