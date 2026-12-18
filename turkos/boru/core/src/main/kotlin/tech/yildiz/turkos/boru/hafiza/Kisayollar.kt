package tech.yildiz.turkos.boru.hafiza

import java.io.File
import java.io.IOException

/**
 * Kullanıcının öğrettiği kısayol: [tetik] (normalize edilmiş) söylenince [komut] çalışır.
 * Ör. "öğret: iş = slack aç" → "iş" ↦ "slack aç".
 *
 * Kısayol yalnızca METİN genişletmesidir: genişleyen komut kural çözümleyiciden ve izin
 * kapısından olağan şekilde geçer; kısayol hiçbir yetki vermez.
 */
data class Kisayol(val tetik: String, val komut: String)

interface KisayolDeposu {
    fun hepsi(): List<Kisayol>
    fun bul(tetik: String): Kisayol? = hepsi().firstOrNull { it.tetik == tetik }

    /** Aynı tetik varsa değiştirir. false: sınır doldu. */
    fun ekle(k: Kisayol): Boolean
    fun sil(tetik: String): Boolean
    fun temizle()
}

open class BellekKisayolDeposu(private val sinir: Int = 50) : KisayolDeposu {
    protected val liste = mutableListOf<Kisayol>()

    @Synchronized override fun hepsi(): List<Kisayol> = liste.toList()

    @Synchronized
    override fun ekle(k: Kisayol): Boolean {
        val i = liste.indexOfFirst { it.tetik == k.tetik }
        if (i >= 0) {
            liste[i] = k
        } else {
            if (liste.size >= sinir) return false
            liste += k
        }
        degisti()
        return true
    }

    @Synchronized
    override fun sil(tetik: String): Boolean = liste.removeAll { it.tetik == tetik }.also { if (it) degisti() }

    @Synchronized
    override fun temizle() {
        liste.clear()
        degisti()
    }

    protected open fun degisti() = Unit
}

/** Satır başına "tetik<TAB>komut"; sekme ve satır sonu metinden atılır (tek satırlık komutlar). */
class DosyaKisayolDeposu(private val dosya: File, sinir: Int = 50) : BellekKisayolDeposu(sinir) {
    init {
        try {
            if (dosya.exists()) {
                dosya.readLines(Charsets.UTF_8).mapNotNull { satir ->
                    val p = satir.split('\t')
                    if (p.size == 2 && p[0].isNotBlank() && p[1].isNotBlank()) Kisayol(p[0], p[1]) else null
                }.take(sinir).forEach { liste += it }
            }
        } catch (e: IOException) {
            // okunamazsa boş başlar
        }
    }

    override fun degisti() {
        try {
            dosya.parentFile?.mkdirs()
            val gecici = File(dosya.path + ".yeni")
            gecici.writeText(liste.joinToString("") { "${temiz(it.tetik)}\t${temiz(it.komut)}\n" }, Charsets.UTF_8)
            if (!gecici.renameTo(dosya)) {
                dosya.delete()
                gecici.renameTo(dosya)
            }
        } catch (e: IOException) {
            // bellekte kalır
        }
    }

    private fun temiz(s: String) = s.replace('\t', ' ').replace('\n', ' ')
}
