package tech.yildiz.boru;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.util.Log;

/** Telefon açılınca veya uygulama güncellenince, sunucu modu açıksa yeniden başlatır. */
public class AcilisAlicisi extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        String a = intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(a) && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            return;
        }
        if (!BoruCekirdek.prefs(context).getBoolean(BoruCekirdek.SUNUCU_MODU, false)) return;
        try {
            SunucuServisi.baslat(context);
        } catch (RuntimeException e) {
            // Android arka plandan başlatmaya izin vermediyse uygulama açılınca başlar
            Log.w("BORU", "Sunucu modu açılışta başlatılamadı", e);
        }
    }
}
