package tech.yildiz.boru;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.os.Build;
import android.os.CancellationSignal;
import android.os.SystemClock;

/**
 * 🔒 Uygulama kilidi: telefonun kendi kilidiyle (parmak izi, yüz, PIN, desen) açılır.
 * BÖRÜ hiçbir biyometrik veri görmez ya da saklamaz; doğrulamayı Android yapar.
 */
final class Kilit {
    static final String ANAHTAR = "uygulama_kilidi";
    static final long ARKA_PLAN_SINIRI_MS = 30_000;
    static final int REQ_KILIT = 45;

    interface Sonuc {
        void acildi();
    }

    private final Activity etkinlik;
    private final SharedPreferences prefs;
    private long arkaPlanaGecis = -1;  // -1: ilk açılış
    private boolean disaridanDondu;

    Kilit(Activity etkinlik, SharedPreferences prefs) {
        this.etkinlik = etkinlik;
        this.prefs = prefs;
    }

    boolean acikMi() {
        return prefs.getBoolean(ANAHTAR, false);
    }

    boolean telefonKilitli() {
        KeyguardManager km = (KeyguardManager) etkinlik.getSystemService(Context.KEYGUARD_SERVICE);
        return km != null && km.isDeviceSecure();
    }

    /** Kilidi açar/kapatır; telefonda ekran kilidi yoksa açılamaz. */
    String ayarla(boolean acik) {
        if (acik && !telefonKilitli()) return "guvenli_degil";
        prefs.edit().putBoolean(ANAHTAR, acik).apply();
        return "tamam";
    }

    /** Doğrulama başarılı: süre yeniden başlar (hemen tekrar kilitlenmez). */
    void acildi() {
        arkaPlanaGecis = SystemClock.elapsedRealtime();
    }

    void arkaPlanaGecti() {
        arkaPlanaGecis = SystemClock.elapsedRealtime();
    }

    /** Kamera, dosya seçici gibi kendi açtığımız ekranlardan dönüş kilitlemez. */
    void sonucDondu() {
        disaridanDondu = true;
    }

    boolean kilitlenmeli() {
        boolean disaridan = disaridanDondu;
        disaridanDondu = false;
        if (!acikMi() || !telefonKilitli()) return false;
        if (arkaPlanaGecis < 0) return true;
        if (disaridan) return false;
        return SystemClock.elapsedRealtime() - arkaPlanaGecis > ARKA_PLAN_SINIRI_MS;
    }

    @SuppressWarnings("deprecation")
    void dogrula(Sonuc sonuc) {
        String baslik = etkinlik.getString(R.string.kilit_baslik);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            BiometricPrompt.Builder b = new BiometricPrompt.Builder(etkinlik).setTitle(baslik)
                    .setSubtitle(etkinlik.getString(R.string.kilit_alt));
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                b.setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_WEAK
                        | BiometricManager.Authenticators.DEVICE_CREDENTIAL);
            } else {
                b.setDeviceCredentialAllowed(true);
            }
            b.build().authenticate(new CancellationSignal(), etkinlik.getMainExecutor(),
                    new BiometricPrompt.AuthenticationCallback() {
                        @Override
                        public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r) {
                            sonuc.acildi();
                        }
                    });
            return;
        }
        KeyguardManager km = (KeyguardManager) etkinlik.getSystemService(Context.KEYGUARD_SERVICE);
        Intent i = km == null ? null : km.createConfirmDeviceCredentialIntent(baslik, null);
        if (i == null) {
            sonuc.acildi();  // kilit yok: açık bırak
        } else {
            etkinlik.startActivityForResult(i, REQ_KILIT);
        }
    }
}
