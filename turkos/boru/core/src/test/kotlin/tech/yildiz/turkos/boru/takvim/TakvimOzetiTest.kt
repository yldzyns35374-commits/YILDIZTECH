package tech.yildiz.turkos.boru.takvim

import java.time.LocalDate
import java.time.LocalDateTime
import java.time.ZoneId
import java.time.ZoneOffset
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TakvimOzetiTest {
    private val ist = ZoneId.of("Europe/Istanbul")
    private val bugun = LocalDate.of(2026, 12, 18)

    private fun saatli(baslik: String, gun: LocalDate, sa: Int, dk: Int, sureDk: Long = 60) =
        LocalDateTime.of(gun.year, gun.month, gun.dayOfMonth, sa, dk).atZone(ist).toInstant().toEpochMilli().let {
            TakvimEtkinligi(baslik, it, it + sureDk * 60_000, false)
        }

    /** Android'deki gibi: UTC gece yarısından UTC gece yarısına. */
    private fun tumGun(baslik: String, gun: LocalDate, gunSayisi: Long = 1) = TakvimEtkinligi(
        baslik,
        gun.atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli(),
        gun.plusDays(gunSayisi).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli(),
        true,
    )

    @Test
    fun bugununEtkinlikleriSiraliVeSaatli() {
        val m = TakvimOzeti.ozet(
            listOf(saatli("Toplantı", bugun, 14, 0), saatli("Diş hekimi", bugun, 9, 30, 30), tumGun("Annemin doğum günü", bugun)),
            bugun, 1, bugun, ist,
        )
        assertEquals(
            "Bugün 3 etkinlik var:\n• tüm gün: Annemin doğum günü\n• 09:30–10:00 Diş hekimi\n• 14:00–15:00 Toplantı",
            m,
        )
    }

    @Test
    fun baskaGunlerSuzulur() {
        val yarin = bugun.plusDays(1)
        val l = listOf(saatli("Dün", bugun.minusDays(1), 23, 0, 30), saatli("Yarın sabah", yarin, 8, 0), tumGun("Dünkü tatil", bugun.minusDays(1)))
        assertEquals("Bugün takviminde etkinlik yok.", TakvimOzeti.ozet(l, bugun, 1, bugun, ist))
        assertEquals("Yarın 1 etkinlik var:\n• 08:00–09:00 Yarın sabah", TakvimOzeti.ozet(l, yarin, 1, bugun, ist))
    }

    @Test
    fun tumGunEtkinligiSaatDilimindenEtkilenmez() {
        // İstanbul UTC+3: UTC gece yarısı yerel 03:00'tür; yine de yalnızca kendi gününde görünmeli
        val e = tumGun("Tatil", bugun)
        assertTrue(TakvimOzeti.gunde(e, bugun, 1, ist))
        assertFalse(TakvimOzeti.gunde(e, bugun.plusDays(1), 1, ist))
        assertFalse(TakvimOzeti.gunde(e, bugun.minusDays(1), 1, ZoneId.of("America/Los_Angeles")))
        // Üç günlük etkinlik ortadaki günde de görünür
        assertTrue(TakvimOzeti.gunde(tumGun("Kamp", bugun.minusDays(1), 3), bugun.plusDays(1), 1, ist))
    }

    @Test
    fun geceYarisiniAsanVeSifirSureli() {
        assertTrue("dün geceden bugüne taşan", TakvimOzeti.gunde(saatli("Nöbet", bugun.minusDays(1), 22, 0, 240), bugun, 1, ist))
        assertTrue("sıfır süreli", TakvimOzeti.gunde(saatli("Hatırlatma", bugun, 0, 0, 0), bugun, 1, ist))
        assertFalse(TakvimOzeti.gunde(saatli("Hatırlatma", bugun.plusDays(1), 0, 0, 0), bugun, 1, ist))
    }

    @Test
    fun cokGunlukOzetGunAdiGosterir() {
        val m = TakvimOzeti.ozet(listOf(saatli("Sınav", bugun.plusDays(3), 10, 0)), bugun, 7, bugun, ist)
        assertEquals("Önümüzdeki 7 günde 1 etkinlik var:\n• 21 Aralık Pazartesi 10:00–11:00 Sınav", m)
    }

    @Test
    fun baslikTemizlenirVeSinirlanir() {
        val l = (1..13).map { saatli("E$it\u202E\u0007", bugun, 8, it) } + saatli("", bugun, 20, 0)
        val m = TakvimOzeti.ozet(l, bugun, 1, bugun, ist)
        assertFalse(m.contains('\u202E') || m.contains('\u0007'))
        assertTrue(m.startsWith("Bugün 14 etkinlik var:"))
        assertEquals(TakvimOzeti.AZAMI_GOSTERIM, m.lines().count { it.startsWith("• ") })
        assertTrue(m.endsWith("… ve 4 etkinlik daha."))
        assertTrue(TakvimOzeti.ozet(listOf(saatli(" ", bugun, 8, 0)), bugun, 1, bugun, ist).contains("(başlıksız)"))
    }
}
