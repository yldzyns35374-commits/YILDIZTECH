package tech.yildiz.turkos.boru.guvenlik

import java.io.File
import java.io.IOException

/** Denetim kayıtlarının saklandığı yer. En eski kayıtlar [sinir] aşılınca atılır. */
interface DenetimDeposu {
    val sinir: Int
    fun ekle(kayit: DenetimKaydi)
    fun hepsi(): List<DenetimKaydi>
}

/** Süreç belleğinde; süreç ölünce silinir. Testler ve yedek için. */
class BellekDenetimDeposu(override val sinir: Int = 200) : DenetimDeposu {
    private val kayitlar = ArrayDeque<DenetimKaydi>()

    override fun ekle(kayit: DenetimKaydi) {
        kayitlar.addLast(kayit)
        while (kayitlar.size > sinir) kayitlar.removeFirst()
    }

    override fun hepsi(): List<DenetimKaydi> = kayitlar.toList()
}

/**
 * Uygulamanın özel dizininde, satır başına bir kayıt tutan kalıcı depo.
 *
 * - Ekleme dosyanın sonuna yazılır (hızlı); satır sayısı 2×[sinir]'i geçince
 *   dosya son [sinir] kayıtla yeniden yazılır (sıkıştırma). Böylece dosya sınırsız büyümez.
 * - Alan ayracı ve satır sonu kaçışlanır; bozuk satırlar okunurken atlanır.
 * - Disk hatası BÖRÜ'yü durdurmaz: kayıt bellekte kalır, yazılamadığı not edilir.
 */
class DosyaDenetimDeposu(private val dosya: File, override val sinir: Int = 500) : DenetimDeposu {
    private val bellek = BellekDenetimDeposu(sinir)
    private var dosyadakiSatir = 0

    /** Son yazma denemesi başarısız olduysa true. */
    var yazmaHatasi = false
        private set

    init {
        val satirlar = try {
            if (dosya.exists()) dosya.readLines(Charsets.UTF_8) else emptyList()
        } catch (e: IOException) {
            yazmaHatasi = true
            emptyList()
        }
        satirlar.mapNotNull(::coz).forEach(bellek::ekle)
        dosyadakiSatir = satirlar.size
        if (dosyadakiSatir > 2 * sinir) sikistir()
    }

    override fun ekle(kayit: DenetimKaydi) {
        bellek.ekle(kayit)
        try {
            dosya.parentFile?.mkdirs()
            dosya.appendText(kodla(kayit) + "\n", Charsets.UTF_8)
            dosyadakiSatir++
            yazmaHatasi = false
            if (dosyadakiSatir > 2 * sinir) sikistir()
        } catch (e: IOException) {
            yazmaHatasi = true
        }
    }

    override fun hepsi(): List<DenetimKaydi> = bellek.hepsi()

    private fun sikistir() {
        val gecici = File(dosya.path + ".yeni")
        try {
            gecici.writeText(bellek.hepsi().joinToString("") { kodla(it) + "\n" }, Charsets.UTF_8)
            // Atomik değiştirme: yarıda kalan yazma eski dosyayı bozmaz.
            if (!gecici.renameTo(dosya)) {
                dosya.delete()
                gecici.renameTo(dosya)
            }
            dosyadakiSatir = bellek.hepsi().size
        } catch (e: IOException) {
            yazmaHatasi = true
        }
    }

    companion object {
        private const val AYRAC = '\t'

        fun kodla(k: DenetimKaydi): String =
            listOf(k.zamanMs.toString(), k.yetki.name, kacis(k.sonuc), kacis(k.neden)).joinToString(AYRAC.toString())

        fun coz(satir: String): DenetimKaydi? {
            val p = satir.split(AYRAC)
            if (p.size != 4) return null
            val zaman = p[0].toLongOrNull() ?: return null
            val yetki = Yetki.entries.firstOrNull { it.name == p[1] } ?: return null
            return DenetimKaydi(zaman, yetki, geriKacis(p[2]), geriKacis(p[3]))
        }

        private fun kacis(s: String) = s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "")

        private fun geriKacis(s: String): String {
            val sb = StringBuilder()
            var i = 0
            while (i < s.length) {
                val c = s[i]
                if (c == '\\' && i + 1 < s.length) {
                    when (s[i + 1]) {
                        't' -> sb.append('\t')
                        'n' -> sb.append('\n')
                        else -> sb.append(s[i + 1])
                    }
                    i += 2
                } else {
                    sb.append(c)
                    i++
                }
            }
            return sb.toString()
        }
    }
}
