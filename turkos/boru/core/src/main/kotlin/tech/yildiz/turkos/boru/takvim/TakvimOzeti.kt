package tech.yildiz.turkos.boru.takvim

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale
import tech.yildiz.turkos.boru.goruntu.GoruntuAnalizi

/** Takvimden okunan tek bir etkinlik örneği. Yalnızca başlık ve zaman; konum, katılımcı, not OKUNMAZ. */
data class TakvimEtkinligi(val baslik: String, val baslangicMs: Long, val bitisMs: Long, val tumGun: Boolean)

/**
 * İstenen günlerin etkinliklerini Türkçe tek bir metne çevirir. Android'e bağlı değildir.
 *
 * Tüm gün etkinlikleri Android'de UTC gece yarısıyla saklanır; bu yüzden tarihleri UTC'de,
 * saatli etkinlikler ise cihazın saat diliminde değerlendirilir.
 */
object TakvimOzeti {
    const val AZAMI_GOSTERIM = 10
    const val AZAMI_GUN = 7
    private const val BASLIK_SINIRI = 80
    private val TR = Locale.forLanguageTag("tr")
    private val SAAT = DateTimeFormatter.ofPattern("HH:mm")
    private val GUN = DateTimeFormatter.ofPattern("d MMMM EEEE", TR)

    /** Sorgu aralığı: tüm gün etkinlikleri kaçmasın diye iki yana birer gün payla. Asıl süzme [gunde]. */
    fun sorguAraligi(ilkGun: LocalDate, gunSayisi: Int, bolge: ZoneId): LongRange {
        val bas = ilkGun.minusDays(1).atStartOfDay(bolge).toInstant().toEpochMilli()
        val son = ilkGun.plusDays(gunSayisi + 1L).atStartOfDay(bolge).toInstant().toEpochMilli()
        return bas..son
    }

    /** Etkinlik [ilkGun, ilkGun + gunSayisi) günleriyle kesişiyor mu? */
    fun gunde(e: TakvimEtkinligi, ilkGun: LocalDate, gunSayisi: Int, bolge: ZoneId): Boolean {
        val sonGun = ilkGun.plusDays(gunSayisi.toLong())
        return if (e.tumGun) {
            val b = Instant.ofEpochMilli(e.baslangicMs).atZone(ZoneOffset.UTC).toLocalDate()
            // Bitiş, ertesi günün UTC gece yarısıdır (hariç); bozuk kayıtta en az bir gün sayılır
            val s = Instant.ofEpochMilli(e.bitisMs).atZone(ZoneOffset.UTC).toLocalDate().let { if (it > b) it else b.plusDays(1) }
            b < sonGun && s > ilkGun
        } else {
            val bas = ilkGun.atStartOfDay(bolge).toInstant().toEpochMilli()
            val son = sonGun.atStartOfDay(bolge).toInstant().toEpochMilli()
            // Sıfır süreli etkinlik (hatırlatma) başlangıç anında sayılır
            e.baslangicMs < son && maxOf(e.bitisMs, e.baslangicMs + 1) > bas
        }
    }

    fun ozet(hepsi: List<TakvimEtkinligi>, ilkGun: LocalDate, gunSayisi: Int, bugun: LocalDate, bolge: ZoneId): String {
        val etiket = donemEtiketi(ilkGun, gunSayisi, bugun)
        val secilen = hepsi.filter { gunde(it, ilkGun, gunSayisi, bolge) }
            .sortedWith(compareBy({ siralamaAni(it, bolge) }, { !it.tumGun }, { it.baslik }))
        if (secilen.isEmpty()) return "$etiket takviminde etkinlik yok."
        val satirlar = secilen.take(AZAMI_GOSTERIM).map { satir(it, gunSayisi > 1, bolge) }
        val ek = if (secilen.size > AZAMI_GOSTERIM) "\n… ve ${secilen.size - AZAMI_GOSTERIM} etkinlik daha." else ""
        return "$etiket ${secilen.size} etkinlik var:\n" + satirlar.joinToString("\n") { "• $it" } + ek
    }

    private fun donemEtiketi(ilkGun: LocalDate, gunSayisi: Int, bugun: LocalDate): String = when {
        gunSayisi > 1 && ilkGun == bugun -> "Önümüzdeki $gunSayisi günde"
        gunSayisi > 1 -> "${ilkGun.format(GUN)} gününden başlayarak $gunSayisi günde"
        ilkGun == bugun -> "Bugün"
        ilkGun == bugun.plusDays(1) -> "Yarın"
        else -> ilkGun.format(GUN).replaceFirstChar { it.titlecase(TR) } + " günü"
    }

    private fun siralamaAni(e: TakvimEtkinligi, bolge: ZoneId): Long =
        if (e.tumGun) {
            Instant.ofEpochMilli(e.baslangicMs).atZone(ZoneOffset.UTC).toLocalDate().atStartOfDay(bolge).toInstant().toEpochMilli()
        } else {
            e.baslangicMs
        }

    private fun satir(e: TakvimEtkinligi, gunGoster: Boolean, bolge: ZoneId): String {
        val baslik = GoruntuAnalizi.guvenliMetin(e.baslik).take(BASLIK_SINIRI).ifBlank { "(başlıksız)" }
        if (e.tumGun) {
            val gun = Instant.ofEpochMilli(e.baslangicMs).atZone(ZoneOffset.UTC).toLocalDate()
            return (if (gunGoster) gun.format(GUN) + ", " else "") + "tüm gün: $baslik"
        }
        val b = Instant.ofEpochMilli(e.baslangicMs).atZone(bolge)
        val s = Instant.ofEpochMilli(e.bitisMs).atZone(bolge)
        val zaman = if (e.bitisMs > e.baslangicMs && s.toLocalDate() == b.toLocalDate()) {
            "${b.format(SAAT)}–${s.format(SAAT)}"
        } else {
            b.format(SAAT)
        }
        return (if (gunGoster) b.format(GUN) + " " else "") + "$zaman $baslik"
    }
}
