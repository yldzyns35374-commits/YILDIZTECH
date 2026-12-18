package tech.yildiz.turkos.boru.hafiza

import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import java.io.File
import java.io.IOException

/** Kullanıcının BÖRÜ'ye "hatırla" dediği bir bilgi. */
data class HafizaKaydi(val zaman: Long, val metin: String)

/**
 * Genel hafıza: kullanıcının öğrettiği, özel olmayan bilgiler. BÖRÜ okuyabilir ve kullanıcıya
 * gösterebilir. Kullanıcı istediği kaydı silebilir. Özel bilgiler burada DEĞİL,
 * [OzelHafizaDeposu]'nda şifreli tutulur.
 */
interface GenelHafiza {
    fun ekle(kayit: HafizaKaydi)
    fun hepsi(): List<HafizaKaydi>

    /** Sorguyla eşleşen kayıtları siler; silinen sayısını döner. */
    fun unut(sorgu: String): Int
    fun temizle()
}

/** Sorgunun her kelimesi kaydın bir kelimesiyle eşleşmeli ("sütü" ↔ "süt": ek toleransı). */
internal fun eslesir(kayit: String, sorgu: String): Boolean {
    val kayitKelimeleri = KomutCozumleyici.normalize(kayit).split(' ').filter { it.isNotEmpty() }
    val sorguKelimeleri = KomutCozumleyici.normalize(sorgu).split(' ').filter { it.isNotEmpty() }
    if (sorguKelimeleri.isEmpty()) return false
    return sorguKelimeleri.all { s ->
        kayitKelimeleri.any { k -> k == s || (k.length >= 3 && s.startsWith(k)) || (s.length >= 3 && k.startsWith(s)) }
    }
}

open class BellekGenelHafiza(private val sinir: Int = 200) : GenelHafiza {
    protected val kayitlar = ArrayDeque<HafizaKaydi>()

    @Synchronized
    override fun ekle(kayit: HafizaKaydi) {
        kayitlar.addLast(kayit)
        while (kayitlar.size > sinir) kayitlar.removeFirst()
        degisti()
    }

    @Synchronized
    override fun hepsi(): List<HafizaKaydi> = kayitlar.toList()

    @Synchronized
    override fun unut(sorgu: String): Int {
        val once = kayitlar.size
        kayitlar.removeAll { eslesir(it.metin, sorgu) }
        val silinen = once - kayitlar.size
        if (silinen > 0) degisti()
        return silinen
    }

    @Synchronized
    override fun temizle() {
        kayitlar.clear()
        degisti()
    }

    protected open fun degisti() = Unit
}

/**
 * Uygulamanın özel dizininde düz metin dosyası (Android'in dosya tabanlı şifrelemesiyle
 * korunur). Her değişiklikte dosya atomik olarak yeniden yazılır (kayıt sayısı küçüktür).
 */
class DosyaGenelHafiza(private val dosya: File, sinir: Int = 200) : BellekGenelHafiza(sinir) {
    var yazmaHatasi = false
        private set

    init {
        try {
            if (dosya.exists()) {
                dosya.readLines(Charsets.UTF_8).mapNotNull(::coz).forEach { kayitlar.addLast(it) }
                while (kayitlar.size > sinir) kayitlar.removeFirst()
            }
        } catch (e: IOException) {
            yazmaHatasi = true
        }
    }

    override fun degisti() {
        val gecici = File(dosya.path + ".yeni")
        try {
            dosya.parentFile?.mkdirs()
            gecici.writeText(kayitlar.joinToString("") { "${it.zaman}\t${kacisla(it.metin)}\n" }, Charsets.UTF_8)
            if (!gecici.renameTo(dosya)) {
                dosya.delete()
                gecici.renameTo(dosya)
            }
            yazmaHatasi = false
        } catch (e: IOException) {
            yazmaHatasi = true
        }
    }

    private fun kacisla(s: String) = s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")

    private fun coz(satir: String): HafizaKaydi? {
        val ayrac = satir.indexOf('\t')
        if (ayrac <= 0) return null
        val zaman = satir.substring(0, ayrac).toLongOrNull() ?: return null
        val sb = StringBuilder()
        var i = ayrac + 1
        while (i < satir.length) {
            val c = satir[i]
            if (c == '\\' && i + 1 < satir.length) {
                sb.append(
                    when (satir[i + 1]) {
                        't' -> '\t'
                        'n' -> '\n'
                        else -> satir[i + 1]
                    },
                )
                i += 2
            } else {
                sb.append(c)
                i++
            }
        }
        return HafizaKaydi(zaman, sb.toString())
    }
}
