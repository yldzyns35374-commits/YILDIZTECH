package tech.yildiz.turkos.boru.komut

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class HafizaKomutlariTest {
    private fun c(m: String) = KomutCozumleyici.coz(m, emptyList())

    @Test
    fun hatirlaKaliplariVeOzgunYazim() {
        assertEquals(Komut.Hatirla("annemin doğum günü 5 Mayıs", false), c("hatırla: annemin doğum günü 5 Mayıs"))
        assertEquals(Komut.Hatirla("süt al", false), c("Unutma: süt al"))
        assertEquals(Komut.Hatirla("arabayı B2 katına park ettim", false), c("arabayı B2 katına park ettim, bunu aklında tut"))
        assertEquals(Komut.Hatirla("toplantı 3'te", false), c("not al toplantı 3'te"))
    }

    @Test
    fun ozelIsaretiSifreliHafizayaYonlendirir() {
        assertEquals(Komut.Hatirla("kapı şifresi 4512", true), c("özel olarak hatırla kapı şifresi 4512"))
        assertEquals(Komut.Hatirla("doktor randevusu salı", true), c("hatırla gizlice doktor randevusu salı"))
        assertEquals(Komut.Hatirla("kapı kodu 1234", true), c("kapı kodu 1234 bunu gizli hatırla"))
    }

    @Test
    fun gosterVeUnut() {
        assertEquals(Komut.HafizaGoster, c("Ne hatırlıyorsun?"))
        assertEquals(Komut.HafizaGoster, c("hafızanı göster"))
        assertEquals(Komut.Unut("süt"), c("süt'ü unut"))
        assertEquals(Komut.Unut("toplantı"), c("unut toplantı"))
        assertEquals(Komut.HepsiniUnut, c("her şeyi unut"))
    }

    @Test
    fun hafizaOlmayanCumlelerEtkilenmez() {
        // "hatırlat" zamanlı hatırlatıcıdır, hafıza değil; "alarm" komutları bozulmaz
        assertFalse(c("yarın beni hatırlat") is Komut.Hatirla)
        assertEquals(Komut.AlarmKur(7, 0), c("7'de alarm kur"))
        assertEquals(Komut.SaatSoyle, c("saat kaç"))
    }
}
