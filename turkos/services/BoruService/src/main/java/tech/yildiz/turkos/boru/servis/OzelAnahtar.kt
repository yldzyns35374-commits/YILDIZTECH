package tech.yildiz.turkos.boru.servis

import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Log
import java.security.GeneralSecurityException
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.PrivateKey
import java.security.ProviderException
import java.security.PublicKey
import java.security.spec.X509EncodedKeySpec
import javax.crypto.Cipher
import tech.yildiz.turkos.boru.hafiza.HibritSifre

/**
 * Özel hafızanın Android Keystore'daki RSA anahtar çifti.
 *
 *  - Açık anahtar serbestçe kullanılır: BÖRÜ yeni özel kayıtları kimlik doğrulaması olmadan şifreler.
 *  - Özel anahtar donanım destekli Keystore'dadır, dışarı çıkarılamaz ve yalnızca kullanıcı
 *    kimliğini doğruladıktan sonraki [DOGRULAMA_SURESI_SN] saniye içinde kullanılabilir
 *    (parmak izi/yüz ya da cihaz PIN/deseni).
 *  - Ekran kilidi yoksa anahtar üretilemez → özel hafıza kullanılamaz (null döner).
 *
 * Bilinen sınır: süre sınırlı Keystore anahtarlarında telefonun kilidini açmak da kimlik
 * doğrulaması sayılır. Bu yüzden ÇÖZME kodu yalnızca [OzelHafizaActivity]'de, BÖRÜ'nün kendi
 * kimlik doğrulama penceresi başarılı olduktan sonra çalışır. BÖRÜ çekirdeği özel anahtara
 * hiçbir yoldan erişmez (yalnızca [tech.yildiz.turkos.boru.hafiza.OzelHafizaYazici] görür).
 *
 * CİHAZDA DOĞRULANMADI: Robolectric Keystore'u taklit etmez.
 */
object OzelAnahtar {
    private const val ETIKET = "BoruOzelAnahtar"
    private const val DEPO = "AndroidKeyStore"
    const val TAKMA_AD = "boru_ozel_hafiza_v1"
    const val DOGRULAMA_SURESI_SN = 30

    private fun depo(): KeyStore = KeyStore.getInstance(DEPO).apply { load(null) }

    /** Açık anahtar (yoksa üretilir). Keystore yoksa ya da ekran kilidi yoksa null. */
    @Synchronized
    fun acikAnahtar(): PublicKey? = try {
        val ks = depo()
        val sertifika = ks.getCertificate(TAKMA_AD) ?: run {
            uret()
            ks.getCertificate(TAKMA_AD)
        }
        // Keystore nesnesi yerine yazılım kopyası: şifreleme Keystore kısıtlarına takılmaz
        sertifika?.publicKey?.let { KeyFactory.getInstance("RSA").generatePublic(X509EncodedKeySpec(it.encoded)) }
    } catch (e: GeneralSecurityException) {
        Log.w(ETIKET, "Özel hafıza anahtarı kullanılamıyor", e)
        null
    } catch (e: ProviderException) {
        Log.w(ETIKET, "Keystore hatası", e)
        null
    } catch (e: IllegalStateException) {
        // Ekran kilidi yokken kimlik doğrulamalı anahtar üretilemez
        Log.w(ETIKET, "Ekran kilidi yok", e)
        null
    }

    private fun uret() {
        val ozellik = KeyGenParameterSpec.Builder(TAKMA_AD, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setKeySize(2048)
            .setDigests(KeyProperties.DIGEST_SHA256)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_RSA_OAEP)
            .setUserAuthenticationRequired(true)
            // Yeni parmak izi eklenince anahtar silinmesin (veri kaybı); PIN zaten geçerli bir yol.
            .setInvalidatedByBiometricEnrollment(false)
            .apply {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    setUserAuthenticationParameters(
                        DOGRULAMA_SURESI_SN,
                        KeyProperties.AUTH_BIOMETRIC_STRONG or KeyProperties.AUTH_DEVICE_CREDENTIAL,
                    )
                } else {
                    @Suppress("DEPRECATION")
                    setUserAuthenticationValidityDurationSeconds(DOGRULAMA_SURESI_SN)
                }
            }
            .build()
        KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_RSA, DEPO).apply { initialize(ozellik) }.generateKeyPair()
    }

    /**
     * Sarılı AES anahtarını çözen işlev. Kimlik doğrulama süresi dışında çağrılırsa
     * Keystore `UserNotAuthenticatedException` fırlatır. YALNIZCA [OzelHafizaActivity] kullanır.
     */
    internal fun cozucu(): (ByteArray) -> ByteArray {
        val anahtar = depo().getKey(TAKMA_AD, null) as? PrivateKey ?: throw GeneralSecurityException("anahtar yok")
        val cipher = Cipher.getInstance(HibritSifre.RSA_DONUSUMU)
        cipher.init(Cipher.DECRYPT_MODE, anahtar, HibritSifre.OAEP)
        return { sarili -> cipher.doFinal(sarili) }
    }
}
