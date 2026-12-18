package tech.yildiz.turkos.boru.model

/**
 * Model çıktısı için bilerek KISITLI bir JSON ayrıştırıcı. Dış bağımlılık yoktur, böylece aynı
 * kod JVM testlerinde ve AOSP'de değişmeden çalışır.
 *
 * Desteklenenler: nesne, dize, tam sayı, true/false/null. Dizi ve ondalık sayı YOKTUR
 * (araç sözleşmesinde gerekmez). Ayrıca:
 *  - Uzunluk ([AZAMI_UZUNLUK]) ve iç içelik ([AZAMI_DERINLIK]) sınırı vardır.
 *  - Aynı anahtarın iki kez geçmesi reddedilir (belirsizlik saldırısı).
 *  - Nesneden sonra boşluk dışında bir şey gelirse reddedilir.
 *
 * Hata durumunda istisna fırlatmaz, null döner.
 */
object KisitliJson {
    const val AZAMI_UZUNLUK = 2_000
    const val AZAMI_DERINLIK = 4

    /** Kök değer bir nesne olmalıdır. Değerler: String, Long, Boolean, null veya iç içe Map. */
    fun nesne(metin: String, azamiUzunluk: Int = AZAMI_UZUNLUK): Map<String, Any?>? {
        if (metin.length > azamiUzunluk) return null
        return try {
            val o = Okuyucu(metin)
            o.bosluk()
            val kok = o.nesneOku(1)
            o.bosluk()
            if (o.bitti()) kok else null
        } catch (e: Hata) {
            null
        }
    }

    private class Hata : Exception() {
        // Yığın izi gereksiz; ayrıştırma hatası olağan bir sonuçtur.
        override fun fillInStackTrace(): Throwable = this
    }

    private class Okuyucu(private val s: String) {
        private var i = 0

        fun bitti() = i == s.length

        fun bosluk() {
            while (i < s.length && s[i] in " \t\n\r") i++
        }

        private fun bekle(c: Char) {
            if (i >= s.length || s[i] != c) throw Hata()
            i++
        }

        fun nesneOku(derinlik: Int): Map<String, Any?> {
            if (derinlik > AZAMI_DERINLIK) throw Hata()
            bekle('{')
            val sonuc = LinkedHashMap<String, Any?>()
            bosluk()
            if (i < s.length && s[i] == '}') {
                i++
                return sonuc
            }
            while (true) {
                bosluk()
                val anahtar = dizeOku()
                if (anahtar in sonuc) throw Hata()
                bosluk()
                bekle(':')
                bosluk()
                sonuc[anahtar] = degerOku(derinlik)
                bosluk()
                if (i >= s.length) throw Hata()
                when (s[i++]) {
                    ',' -> continue
                    '}' -> return sonuc
                    else -> throw Hata()
                }
            }
        }

        private fun degerOku(derinlik: Int): Any? {
            if (i >= s.length) throw Hata()
            return when (val c = s[i]) {
                '{' -> nesneOku(derinlik + 1)
                '"' -> dizeOku()
                't' -> sabit("true", true)
                'f' -> sabit("false", false)
                'n' -> sabit("null", null)
                else -> if (c == '-' || c in '0'..'9') sayiOku() else throw Hata()
            }
        }

        private fun sabit(yazi: String, deger: Any?): Any? {
            if (!s.startsWith(yazi, i)) throw Hata()
            i += yazi.length
            return deger
        }

        private fun sayiOku(): Long {
            val bas = i
            if (s[i] == '-') i++
            val rakamBas = i
            while (i < s.length && s[i] in '0'..'9') i++
            val rakamlar = i - rakamBas
            // JSON: baştaki sıfıra izin yok ("012"); 18 haneden uzun sayı reddedilir (taşma yok)
            if (rakamlar == 0 || rakamlar > 18 || (rakamlar > 1 && s[rakamBas] == '0')) throw Hata()
            if (i < s.length && s[i] in ".eE") throw Hata() // ondalık desteklenmez
            return s.substring(bas, i).toLong()
        }

        private fun dizeOku(): String {
            bekle('"')
            val sb = StringBuilder()
            while (true) {
                if (i >= s.length) throw Hata()
                val c = s[i++]
                when {
                    c == '"' -> return sb.toString()
                    c == '\\' -> {
                        if (i >= s.length) throw Hata()
                        when (s[i++]) {
                            '"' -> sb.append('"')
                            '\\' -> sb.append('\\')
                            '/' -> sb.append('/')
                            'n' -> sb.append('\n')
                            't' -> sb.append('\t')
                            'r' -> sb.append('\r')
                            'b' -> sb.append('\b')
                            'f' -> sb.append('\u000C')
                            'u' -> {
                                if (i + 4 > s.length) throw Hata()
                                val kod = s.substring(i, i + 4).toIntOrNull(16) ?: throw Hata()
                                sb.append(kod.toChar())
                                i += 4
                            }
                            else -> throw Hata()
                        }
                    }
                    c < ' ' -> throw Hata() // kaçışsız denetim karakteri
                    else -> sb.append(c)
                }
            }
        }
    }
}
