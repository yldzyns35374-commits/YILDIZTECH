package tech.yildiz.turkos.bulut

import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import tech.yildiz.turkos.boru.model.KisitliJson
import java.util.Base64

/** Gerçek bir yerel HTTP sunucusuna karşı (Python BÖRÜ /ask sözleşmesi taklit edilir). */
@RunWith(RobolectricTestRunner::class)
class BulutIstemcisiTest {
    private lateinit var sunucu: MiniSunucu
    private var sonGovde = ""
    private var sonYetki: String? = null
    private var kod = 200
    private var yanit = """{"answer":"Merhaba, ben sunucudaki BÖRÜ.","reply":"Merhaba, ben sunucudaki BÖRÜ."}"""
    private var bekleMs = 0L

    @Before
    fun baslat() {
        sunucu = MiniSunucu { govde, basliklar ->
            sonGovde = govde
            sonYetki = basliklar["authorization"]
            if (bekleMs > 0) Thread.sleep(bekleMs)
            val ek = if (kod in 300..399) mapOf("Location" to "http://baska.ornek/ask") else emptyMap()
            Triple(kod, ek, yanit)
        }
    }

    @After
    fun durdur() = sunucu.kapat()

    private fun istemci(kullanici: String? = "yunus", sifre: String? = "gizli", zaman: Int = 2000) =
        BulutIstemcisi("http://127.0.0.1:${sunucu.port}/ask", kullanici, sifre, zaman, httpIzni = true)

    @Test
    fun basariliIstekVeSozlesme() {
        val s = istemci().sor("Kuantum bilgisayar nedir")
        assertEquals(BulutSonucu.Yanit("Merhaba, ben sunucudaki BÖRÜ."), s)
        assertEquals(mapOf("text" to "Kuantum bilgisayar nedir"), KisitliJson.nesne(sonGovde))
        assertEquals("Basic " + Base64.getEncoder().encodeToString("yunus:gizli".toByteArray()), sonYetki)
    }

    @Test
    fun kimlikBilgisiYoksaBaslikGonderilmez() {
        istemci(null, null).sor("x")
        assertEquals(null, sonYetki)
    }

    @Test
    fun hataKodlariAnlasilirMesajaDoner() {
        for ((k, beklenen) in listOf(401 to "kabul etmedi", 429 to "çok fazla", 500 to "kod 500", 302 to "yönlendirdi")) {
            kod = k
            val s = istemci().sor("x") as BulutSonucu.Hata
            assertTrue("$k: ${s.mesaj}", s.mesaj.contains(beklenen))
        }
    }

    @Test
    fun bozukVeAsiriBuyukYanitReddedilir() {
        yanit = "<html>bakım</html>"
        assertTrue(istemci().sor("x") is BulutSonucu.Hata)
        yanit = "{\"reply\":\"" + "a".repeat(70_000) + "\"}"
        assertTrue(istemci().sor("x") is BulutSonucu.Hata)
    }

    @Test
    fun zamanAsimi() {
        bekleMs = 1500
        val s = istemci(zaman = 300).sor("x") as BulutSonucu.Hata
        assertTrue(s.mesaj, s.mesaj.contains("zamanında"))
    }

    @Test
    fun httpsOlmayanAdresTestDisindaReddedilir() {
        val s = BulutIstemcisi("http://127.0.0.1:${sunucu.port}/ask", null, null).sor("x")
        assertTrue(s is BulutSonucu.Hata)
        assertEquals("sunucuya hiç istek gitmemeli", "", sonGovde)
    }

    @Test
    fun metinSinirlanir() {
        istemci().sor("ş".repeat(5000))
        assertEquals(500, (KisitliJson.nesne(sonGovde, 20_000)!!["text"] as String).length)
    }
}
