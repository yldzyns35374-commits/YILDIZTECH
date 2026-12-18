package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.app.AlertDialog
import android.app.KeyguardManager
import android.hardware.biometrics.BiometricManager
import android.hardware.biometrics.BiometricPrompt
import android.os.Build
import android.os.Bundle
import android.os.CancellationSignal
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.security.GeneralSecurityException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import tech.yildiz.turkos.boru.hafiza.HafizaKaydi
import tech.yildiz.turkos.boru.hafiza.HibritSifre

/**
 * Özel hafızayı görüntüleme ekranı: BÖRÜ'nün kendisinin bile okuyamadığı kayıtlar burada,
 * yalnızca kullanıcı kimliğini doğruladıktan sonra çözülür.
 *
 *  - Dışa açık değildir; yalnızca "BÖRÜ İzinleri" ekranından açılır.
 *  - FLAG_SECURE: ekran görüntüsü/kaydı ve son uygulamalar önizlemesi engellenir.
 *  - Ekran görünmez olunca çözülmüş metinler silinir ve ekran kapanır.
 */
class OzelHafizaActivity : Activity() {
    private val saatBicimi = SimpleDateFormat("dd.MM.yyyy HH:mm", Locale.forLanguageTag("tr"))
    private lateinit var durum: TextView
    private lateinit var liste: LinearLayout
    private lateinit var kilidiAc: Button
    private lateinit var hepsiniSil: Button
    private var iptal: CancellationSignal? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        setContentView(R.layout.ozel_hafiza)
        durum = findViewById(R.id.ozel_durum)
        liste = findViewById(R.id.ozel_liste)
        kilidiAc = findViewById(R.id.ozel_kilidi_ac)
        hepsiniSil = findViewById(R.id.ozel_hepsini_sil)
        kilidiAc.setOnClickListener { kimlikDogrula() }
        hepsiniSil.setOnClickListener { hepsiniSilOnayi() }
        kilitliGoster()
    }

    private val depo get() = BoruCekirdegi.ozelHafiza(this)

    private fun kilitliGoster() {
        liste.removeAllViews()
        val sayi = depo.sayi()
        durum.text = if (sayi == 0) getString(R.string.ozel_bos) else getString(R.string.ozel_kilitli, sayi)
        kilidiAc.visibility = if (sayi > 0) View.VISIBLE else View.GONE
        hepsiniSil.visibility = if (sayi > 0) View.VISIBLE else View.GONE
    }

    private fun kimlikDogrula() {
        val kilit = getSystemService(KeyguardManager::class.java)
        if (kilit == null || !kilit.isDeviceSecure) {
            durum.setText(R.string.ozel_kilit_yok)
            return
        }
        val pencere = BiometricPrompt.Builder(this)
            .setTitle(getString(R.string.ozel_dogrulama_baslik))
            .setDescription(getString(R.string.ozel_dogrulama_aciklama))
            .apply {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    setAllowedAuthenticators(
                        BiometricManager.Authenticators.BIOMETRIC_STRONG or BiometricManager.Authenticators.DEVICE_CREDENTIAL,
                    )
                } else {
                    @Suppress("DEPRECATION")
                    setDeviceCredentialAllowed(true)
                }
            }
            .build()
        val sinyal = CancellationSignal().also { iptal = it }
        pencere.authenticate(
            sinyal,
            mainExecutor,
            object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(sonuc: BiometricPrompt.AuthenticationResult) = coz()
                override fun onAuthenticationError(kod: Int, mesaj: CharSequence) {
                    durum.text = mesaj
                }
            },
        )
    }

    /** Yalnızca kimlik doğrulama başarılı olduktan sonra çağrılır. */
    private fun coz() {
        val anahtarCoz = try {
            OzelAnahtar.cozucu()
        } catch (e: GeneralSecurityException) {
            durum.setText(R.string.ozel_cozulemedi)
            return
        }
        liste.removeAllViews()
        val sifreliler = depo.sifreliKayitlar()
        var bozuk = 0
        sifreliler.forEachIndexed { indeks, sifreli ->
            val kayit = HibritSifre.coz(sifreli, anahtarCoz)?.let(HibritSifre::kayit)
            if (kayit == null) bozuk++ else liste.addView(satir(indeks, kayit))
        }
        durum.text = if (bozuk == 0) {
            getString(R.string.ozel_acik, sifreliler.size)
        } else {
            getString(R.string.ozel_acik_bozuk, sifreliler.size - bozuk, bozuk)
        }
        kilidiAc.visibility = View.GONE
    }

    private fun satir(indeks: Int, kayit: HafizaKaydi): View =
        layoutInflater.inflate(R.layout.ozel_hafiza_satiri, liste, false).apply {
            findViewById<TextView>(R.id.ozel_metin).text = kayit.metin
            findViewById<TextView>(R.id.ozel_zaman).text = saatBicimi.format(Date(kayit.zaman))
            findViewById<Button>(R.id.ozel_sil).setOnClickListener {
                // Silme indeksle yapılır; liste değiştiği için yeniden kilitlenir.
                depo.sil(indeks)
                kilitliGoster()
            }
        }

    private fun hepsiniSilOnayi() {
        AlertDialog.Builder(this)
            .setTitle(R.string.ozel_hepsini_sil)
            .setMessage(R.string.ozel_hepsini_sil_aciklama)
            .setNegativeButton(R.string.izin_verme, null)
            .setPositiveButton(R.string.sil) { _, _ ->
                depo.temizle()
                kilitliGoster()
            }
            .show()
            .getButton(AlertDialog.BUTTON_POSITIVE).filterTouchesWhenObscured = true
    }

    override fun onStop() {
        super.onStop()
        if (!isChangingConfigurations) {
            // Çözülmüş metin bellekte/ekranda kalmasın
            iptal?.cancel()
            liste.removeAllViews()
            finish()
        }
    }
}
