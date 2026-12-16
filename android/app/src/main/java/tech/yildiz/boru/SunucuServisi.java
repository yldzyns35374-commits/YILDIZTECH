package tech.yildiz.boru;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

import com.chaquo.python.Python;

/**
 * Sunucu modu: BÖRÜ'yü telefon kilitliyken de çalışır tutar ve yalnızca Tailscale
 * adresinde (100.x.y.z:8000) uzak erişime açar. Tailscale kapanırsa uzak erişim
 * kapanır, açılınca kendiliğinden geri gelir. Bildirimdeki "Durdur" ile kapanır.
 */
public class SunucuServisi extends Service {
    private static final String TAG = "BORU";
    private static final String KANAL = "sunucu";
    private static final int BILDIRIM = 1;
    private static final String DURDUR = "tech.yildiz.boru.DURDUR";
    private static final long BEKLE_MS = 10_000;
    private static final long DENETLE_MS = 30_000;

    /** Açık uzak adres (ör. http://100.101.102.103:8000) ya da null: ekran okur. */
    static volatile String adres;

    private volatile boolean calisiyor;
    private Thread dongu;
    private PowerManager.WakeLock kilit;
    private String sonMetin;

    static void baslat(Context c) {
        c.startForegroundService(new Intent(c, SunucuServisi.class));
    }

    static void durdur(Context c) {
        c.stopService(new Intent(c, SunucuServisi.class));
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        kanalOlustur();
        Notification n = bildirim(getString(R.string.server_starting));
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(BILDIRIM, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(BILDIRIM, n);
        }
        if (intent != null && DURDUR.equals(intent.getAction())) {
            BoruCekirdek.prefs(this).edit().putBoolean(BoruCekirdek.SUNUCU_MODU, false).apply();
            stopSelf();
            return START_NOT_STICKY;
        }
        if (kilit == null) {
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            kilit = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "boru:sunucu");
            kilit.setReferenceCounted(false);
            kilit.acquire();  // ekran kapalıyken de cevap verebilmek için
        }
        if (dongu == null) {
            calisiyor = true;
            dongu = new Thread(this::calis, "boru-sunucu");
            dongu.start();
        }
        return START_STICKY;
    }

    private void calis() {
        try {
            BoruCekirdek.baslat(this);
        } catch (Throwable t) {
            Log.e(TAG, "Sunucu başlatılamadı", t);
            guncelle(getString(R.string.server_failed, String.valueOf(t.getMessage())));
            return;
        }
        String acik = null;
        while (calisiyor) {
            String ip = BoruCekirdek.tailscaleAdresi();
            try {
                if (ip == null) {
                    if (acik != null) BoruCekirdek.kopru().callAttr("sunucu_kapat");
                    acik = null;
                    adres = null;
                    guncelle(getString(R.string.server_waiting));
                } else {
                    String a = BoruCekirdek.kopru()
                            .callAttr("sunucu_ac", ip, BoruCekirdek.SUNUCU_PORTU).toString();
                    acik = a;
                    adres = a;
                    guncelle(getString(R.string.server_open, a + "/c"));
                }
            } catch (Throwable t) {
                Log.e(TAG, "Uzak erişim açılamadı", t);
                acik = null;
                adres = null;
                guncelle(getString(R.string.server_failed, String.valueOf(t.getMessage())));
            }
            try {
                Thread.sleep(acik == null ? BEKLE_MS : DENETLE_MS);
            } catch (InterruptedException e) {
                break;
            }
        }
    }

    @Override
    public void onDestroy() {
        calisiyor = false;
        if (dongu != null) dongu.interrupt();
        adres = null;
        new Thread(() -> {
            try {
                if (Python.isStarted()) BoruCekirdek.kopru().callAttr("sunucu_kapat");
            } catch (Throwable t) {
                Log.w(TAG, "Uzak erişim kapatılamadı", t);
            }
        }, "boru-sunucu-kapat").start();
        if (kilit != null && kilit.isHeld()) kilit.release();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    // ------------------------------------------------------------ bildirim

    private void kanalOlustur() {
        NotificationChannel ch = new NotificationChannel(
                KANAL, getString(R.string.server_channel), NotificationManager.IMPORTANCE_LOW);
        ch.setShowBadge(false);
        getSystemService(NotificationManager.class).createNotificationChannel(ch);
    }

    private Notification bildirim(String metin) {
        PendingIntent ac = PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        PendingIntent durdur = PendingIntent.getService(this, 1,
                new Intent(this, SunucuServisi.class).setAction(DURDUR),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        return new Notification.Builder(this, KANAL)
                .setSmallIcon(R.drawable.ic_sunucu)
                .setContentTitle(getString(R.string.server_title))
                .setContentText(metin)
                .setStyle(new Notification.BigTextStyle().bigText(metin))
                .setContentIntent(ac)
                .setOngoing(true)
                .addAction(new Notification.Action.Builder(null, getString(R.string.server_stop), durdur).build())
                .build();
    }

    private void guncelle(String metin) {
        if (metin.equals(sonMetin)) return;
        sonMetin = metin;
        getSystemService(NotificationManager.class).notify(BILDIRIM, bildirim(metin));
    }
}
