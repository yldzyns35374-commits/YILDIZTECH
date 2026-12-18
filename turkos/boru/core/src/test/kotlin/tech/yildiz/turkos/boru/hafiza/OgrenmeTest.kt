package tech.yildiz.turkos.boru.hafiza

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import tech.yildiz.turkos.boru.komut.Komut
import tech.yildiz.turkos.boru.komut.KomutCozumleyici

class OgrenmeTest {
    @get:Rule val klasor = TemporaryFolder()

    private val kayitlar = listOf(
        HafizaKaydi(1, "Annemin doğum günü 5 Mayıs"),
        HafizaKaydi(2, "arabayı B2 katına park ettim"),
        HafizaKaydi(3, "Wi-Fi şifresi kapının arkasında yazıyor"),
        HafizaKaydi(4, "babamın doğum günü 12 Ekim"),
    )

    @Test
    fun soruAlgilama() {
        assertTrue(HafizaArama.soruMu("annemin doğum günü ne zaman"))
        assertTrue(HafizaArama.soruMu("arabam nerede?"))
        assertFalse(HafizaArama.soruMu("kamera aç"))
    }

    @Test
    fun hafizadanDogruKayitBulunur() {
        assertEquals(listOf("Annemin doğum günü 5 Mayıs"), HafizaArama.ara("annemin doğum günü ne zaman", kayitlar).map { it.metin })
        assertEquals(listOf("arabayı B2 katına park ettim"), HafizaArama.ara("arabam nerede", kayitlar).map { it.metin })
        assertEquals(listOf("Wi-Fi şifresi kapının arkasında yazıyor"), HafizaArama.ara("wifi şifresi neydi", kayitlar).map { it.metin })
    }

    @Test
    fun ilgisizSorudaUydurmaYok() {
        assertEquals(2, HafizaArama.ara("doğum günü ne zaman", kayitlar).size) // belirsiz: ikisi de gösterilir
        assertTrue(HafizaArama.ara("kardeşimin adı ne", kayitlar).isEmpty())
        assertTrue(HafizaArama.ara("ne", kayitlar).isEmpty())
    }

    @Test
    fun ekTolerasliBenzerlik() {
        assertTrue(HafizaArama.benzer("arabam", "arabayi"))
        assertTrue(HafizaArama.benzer("ali", "alinin"))
        assertFalse(HafizaArama.benzer("dogum", "dogal"))
        assertFalse(HafizaArama.benzer("dogum", "dolap"))
    }

    @Test
    fun ogretKaliplari() {
        fun c(m: String) = KomutCozumleyici.coz(m, emptyList())
        assertEquals(Komut.Ogret("is", "slack aç"), c("öğret: iş = slack aç"))
        assertEquals(Komut.Ogret("uyku modu", "sessize al"), c("öğret uyku modu demek sessize al"))
        assertEquals(Komut.Ogret("gunaydin", "hava durumu uygulamasını aç"), c("günaydın dediğimde hava durumu uygulamasını aç"))
        assertEquals(Komut.Ogret("", ""), c("öğret"))
        assertEquals(Komut.Ogret("sil", "her şeyi unut"), c("öğret: sil = her şeyi unut"))
        assertEquals(Komut.Hatirla("annem dediğimde annemi kastediyorum", false), c("hatırla annem dediğimde annemi kastediyorum"))
        assertEquals(Komut.KisayollariGoster, c("kısayolları göster"))
        assertEquals(Komut.KisayolSil("is"), c("kısayolu sil iş"))
        assertEquals(Komut.KisayolSil("uyku modu"), c("uyku modu kısayolunu sil"))
    }

    @Test
    fun kisayolDosyadaKalir() {
        val dosya = klasor.newFile("kisayol.txt")
        DosyaKisayolDeposu(dosya).apply {
            ekle(Kisayol("is", "slack aç"))
            ekle(Kisayol("is", "teams aç")) // aynı tetik değişir
            ekle(Kisayol("uyku", "sessize al"))
        }
        assertEquals(listOf(Kisayol("is", "teams aç"), Kisayol("uyku", "sessize al")), DosyaKisayolDeposu(dosya).hepsi())
    }

    @Test
    fun kisayolSiniri() {
        val d = BellekKisayolDeposu(sinir = 2)
        assertTrue(d.ekle(Kisayol("a", "x")))
        assertTrue(d.ekle(Kisayol("b", "x")))
        assertFalse(d.ekle(Kisayol("c", "x")))
        assertTrue(d.ekle(Kisayol("a", "y"))) // değiştirme sınırı aşmaz
    }
}
