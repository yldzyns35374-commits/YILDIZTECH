package tech.yildiz.turkos.bulut

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import java.security.GeneralSecurityException
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Sunucu şifresini depolamadan önce şifreleyen kasa. */
interface SifreKasasi {
    /** @return [IV(12) | şifreli metin + etiket] ya da hata durumunda null. */
    fun sifrele(acik: ByteArray): ByteArray?
    fun coz(kapali: ByteArray): ByteArray?
}

/**
 * Android Keystore'da tutulan AES-256-GCM anahtarı. Anahtar cihazdan çıkarılamaz (destekleyen
 * cihazlarda donanım destekli). Kullanıcı kimlik doğrulaması İSTENMEZ: şifre her bulut isteğinde
 * kullanıcı ekranda değilken de gerekir. Koruma hedefi, uygulama verisinin (yedek, kök erişimi
 * olmayan kopyalama) düz metin şifre içermemesidir.
 */
class KeystoreKasasi private constructor(private val anahtar: SecretKey) : SifreKasasi {
    override fun sifrele(acik: ByteArray): ByteArray? = try {
        val c = Cipher.getInstance(DONUSUM).apply { init(Cipher.ENCRYPT_MODE, anahtar) }
        c.iv + c.doFinal(acik)
    } catch (e: GeneralSecurityException) {
        null
    }

    override fun coz(kapali: ByteArray): ByteArray? = try {
        if (kapali.size <= IV) {
            null
        } else {
            Cipher.getInstance(DONUSUM)
                .apply { init(Cipher.DECRYPT_MODE, anahtar, GCMParameterSpec(128, kapali, 0, IV)) }
                .doFinal(kapali, IV, kapali.size - IV)
        }
    } catch (e: GeneralSecurityException) {
        null
    }

    companion object {
        private const val TAKMA_AD = "boru_bulut_sifre"
        private const val DONUSUM = "AES/GCM/NoPadding"
        private const val IV = 12

        /** Keystore yoksa (ör. JVM testi) ya da anahtar üretilemezse null: şifre o zaman HİÇ saklanmaz. */
        fun olustur(): KeystoreKasasi? = try {
            val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
            val anahtar = (ks.getKey(TAKMA_AD, null) as? SecretKey) ?: KeyGenerator
                .getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
                .apply {
                    init(
                        KeyGenParameterSpec.Builder(TAKMA_AD, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                            .setKeySize(256)
                            .build(),
                    )
                }.generateKey()
            KeystoreKasasi(anahtar)
        } catch (e: Exception) {
            null
        }
    }
}
