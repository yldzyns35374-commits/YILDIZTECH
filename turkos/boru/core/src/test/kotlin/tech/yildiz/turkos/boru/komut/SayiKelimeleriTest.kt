package tech.yildiz.turkos.boru.komut

import org.junit.Assert.assertEquals
import org.junit.Test

class SayiKelimeleriTest {
    private fun r(metin: String) = SayiKelimeleri.rakamla(KomutCozumleyici.normalize(metin).split(' ')).joinToString(" ")

    @Test
    fun birlerVeEkler() {
        assertEquals("sabah 7 de uyandir", r("sabah yedide uyandır"))
        assertEquals("aksam 8 de", r("akşam sekizde"))
        assertEquals("9 a alarm", r("dokuza alarm"))
        assertEquals("6 bucukta", r("altı buçukta"))
    }

    @Test
    fun onlarVeBirlesik() {
        assertEquals("15 dakika", r("on beş dakika"))
        assertEquals("45 te", r("kırk beşte"))
        assertEquals("7 30 da", r("yedi otuzda"))
        assertEquals("60 saniye", r("altmış saniye"))
    }

    @Test
    fun birYalnizcaBirimdenOnceSayidir() {
        assertEquals("1 saat", r("bir saat"))
        assertEquals("1 bucuk dakika", r("bir buçuk dakika"))
        assertEquals("bir alarm kur saat 7 de", r("bir alarm kur saat yedide"))
    }

    @Test
    fun sayiOlmayanKelimelerDokunulmaz() {
        // "beni", "biraz", "onu", "uyandır" sayı kökleriyle başlar ama sayı değildir
        assertEquals("beni biraz onu uyandir", r("beni biraz onu uyandır"))
    }
}
