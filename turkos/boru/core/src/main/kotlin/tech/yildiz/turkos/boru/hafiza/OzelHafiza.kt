package tech.yildiz.turkos.boru.hafiza

import java.io.File
import java.io.IOException
import java.nio.ByteBuffer
import java.security.GeneralSecurityException
import java.security.PublicKey
import java.security.SecureRandom
import java.security.spec.MGF1ParameterSpec
import java.util.Base64
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.spec.GCMParameterSpec
import javax.crypto.spec.OAEPParameterSpec
import javax.crypto.spec.PSource

/**
 * Özel hafıza için hibrit şifreleme: her kayıt rastgele bir AES-256-GCM anahtarıyla
 * şifrelenir, o anahtar da RSA-OAEP ile kullanıcının **açık** anahtarına sarılır.
 *
 * Neden açık anahtar: BÖRÜ yeni bir özel bilgiyi kimlik doğrulaması olmadan YAZABİLİR, ama
 * OKUYAMAZ. Özel anahtar Android Keystore'dadır ve yalnızca kullanıcının kimlik doğrulamasından
 * sonra kullanılabilir. BÖRÜ çekirdeği özel anahtara hiç erişmez.
 *
 * Biçim: [SURUM:1][sarılı anahtar uzunluğu:2][sarılı anahtar][IV:12][şifreli metin + GCM etiketi:16]
 * Düz metin: "<zaman>\n<metin>" (UTF-8). Zaman da şifrelidir.
 */
object HibritSifre {
    const val SURUM: Byte = 1
    private const val IV_BOYU = 12
    private const val ETIKET_BITI = 128

    /**
     * OAEP SHA-256, MGF1 SHA-1. Android Keystore, RSA-OAEP'te MGF1 için varsayılan olarak
     * yalnızca SHA-1 destekler; iki uç aynı parametreyi açıkça kullanmazsa çözme başarısız olur.
     */
    val OAEP: OAEPParameterSpec = OAEPParameterSpec("SHA-256", "MGF1", MGF1ParameterSpec.SHA1, PSource.PSpecified.DEFAULT)
    const val RSA_DONUSUMU = "RSA/ECB/OAEPWithSHA-256AndMGF1Padding"

    fun sifrele(acik: ByteArray, anahtar: PublicKey, rastgele: SecureRandom = SecureRandom()): ByteArray {
        val aes = KeyGenerator.getInstance("AES").apply { init(256, rastgele) }.generateKey()
        val iv = ByteArray(IV_BOYU).also(rastgele::nextBytes)
        val sifreli = Cipher.getInstance("AES/GCM/NoPadding").run {
            init(Cipher.ENCRYPT_MODE, aes, GCMParameterSpec(ETIKET_BITI, iv))
            doFinal(acik)
        }
        val sarili = Cipher.getInstance(RSA_DONUSUMU).run {
            init(Cipher.ENCRYPT_MODE, anahtar, OAEP)
            doFinal(aes.encoded)
        }
        return ByteBuffer.allocate(1 + 2 + sarili.size + IV_BOYU + sifreli.size)
            .put(SURUM).putShort(sarili.size.toShort()).put(sarili).put(iv).put(sifreli).array()
    }

    /**
     * [anahtarCoz]: sarılı AES anahtarını çözen işlev (Keystore özel anahtarıyla başlatılmış
     * bir RSA Cipher'ı saran). Bozuk/oynanmış veri → null (GCM etiketi değişikliği yakalar).
     */
    fun coz(veri: ByteArray, anahtarCoz: (ByteArray) -> ByteArray): ByteArray? = try {
        val b = ByteBuffer.wrap(veri)
        if (b.get() != SURUM) {
            null
        } else {
            val uzunluk = b.short.toInt() and 0xFFFF
            if (uzunluk == 0 || uzunluk > b.remaining() - IV_BOYU - ETIKET_BITI / 8) {
                null
            } else {
                val sarili = ByteArray(uzunluk).also { b.get(it) }
                val iv = ByteArray(IV_BOYU).also { b.get(it) }
                val sifreli = ByteArray(b.remaining()).also { b.get(it) }
                val aes = javax.crypto.spec.SecretKeySpec(anahtarCoz(sarili), "AES")
                Cipher.getInstance("AES/GCM/NoPadding").run {
                    init(Cipher.DECRYPT_MODE, aes, GCMParameterSpec(ETIKET_BITI, iv))
                    doFinal(sifreli)
                }
            }
        }
    } catch (e: GeneralSecurityException) {
        null
    } catch (e: RuntimeException) {
        null // BufferUnderflow, IllegalArgument: bozuk veri
    }

    fun duzMetin(kayit: HafizaKaydi): ByteArray = "${kayit.zaman}\n${kayit.metin}".toByteArray(Charsets.UTF_8)

    fun kayit(duz: ByteArray): HafizaKaydi? {
        val s = String(duz, Charsets.UTF_8)
        val ayrac = s.indexOf('\n')
        if (ayrac <= 0) return null
        return HafizaKaydi(s.substring(0, ayrac).toLongOrNull() ?: return null, s.substring(ayrac + 1))
    }
}

/**
 * BÖRÜ çekirdeğinin özel hafızayı gördüğü TEK yüz: yazabilir ve sayabilir, okuyamaz.
 * Tür düzeyinde bir sınır: BoruAsistan şifreli veriye bile erişmez.
 */
interface OzelHafizaYazici {
    /** false: özel hafıza kullanılamıyor (ör. ekran kilidi yok, anahtar üretilemedi). */
    fun ekle(kayit: HafizaKaydi): Boolean
    fun sayi(): Int
}

/**
 * Şifreli kayıtları satır başına Base64 olarak saklar. Okuma ([sifreliKayitlar]) yalnızca
 * kullanıcının kimlik doğrulaması yaptığı ekranda, çözme anahtarıyla birlikte kullanılır.
 *
 * [acikAnahtar]: null dönerse (anahtar yok/üretilemedi) yazma reddedilir.
 */
class OzelHafizaDeposu(
    private val dosya: File,
    private val acikAnahtar: () -> PublicKey?,
    private val sinir: Int = 500,
) : OzelHafizaYazici {

    @Synchronized
    override fun ekle(kayit: HafizaKaydi): Boolean {
        val anahtar = try {
            acikAnahtar()
        } catch (e: GeneralSecurityException) {
            null
        } ?: return false
        if (sayi() >= sinir) return false
        return try {
            val satir = Base64.getEncoder().encodeToString(HibritSifre.sifrele(HibritSifre.duzMetin(kayit), anahtar))
            dosya.parentFile?.mkdirs()
            dosya.appendText(satir + "\n", Charsets.UTF_8)
            true
        } catch (e: GeneralSecurityException) {
            false
        } catch (e: IOException) {
            false
        }
    }

    @Synchronized
    override fun sayi(): Int = satirlar().size

    /** Şifreli kayıtlar (en eskiden yeniye). Çözülemeyen satırlar çağıranda atlanır. */
    @Synchronized
    fun sifreliKayitlar(): List<ByteArray> = satirlar().mapNotNull {
        try {
            Base64.getDecoder().decode(it)
        } catch (e: IllegalArgumentException) {
            null
        }
    }

    /** [indeks]: [sifreliKayitlar] sırasındaki kayıt. */
    @Synchronized
    fun sil(indeks: Int): Boolean {
        val s = satirlar().toMutableList()
        if (indeks !in s.indices) return false
        s.removeAt(indeks)
        return yaz(s)
    }

    @Synchronized
    fun temizle(): Boolean = yaz(emptyList())

    private fun satirlar(): List<String> = try {
        if (dosya.exists()) dosya.readLines(Charsets.UTF_8).filter { it.isNotBlank() } else emptyList()
    } catch (e: IOException) {
        emptyList()
    }

    private fun yaz(satirlar: List<String>): Boolean = try {
        val gecici = File(dosya.path + ".yeni")
        gecici.writeText(satirlar.joinToString("") { "$it\n" }, Charsets.UTF_8)
        if (!gecici.renameTo(dosya)) {
            dosya.delete()
            gecici.renameTo(dosya)
        }
        true
    } catch (e: IOException) {
        false
    }
}
