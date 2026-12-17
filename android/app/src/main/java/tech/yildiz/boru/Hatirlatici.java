package tech.yildiz.boru;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Iterator;

/**
 * Hatırlatıcılar: BÖRÜ'nün kurduğu hatırlatmalar AlarmManager ile zamanında bildirim olur.
 * Liste telefonda saklanır; telefon yeniden açılınca alarmlar yeniden kurulur.
 * (Tam saat izni istemeyen alarm: Android pil tasarrufunda birkaç dakika gecikebilir.)
 */
public class Hatirlatici extends BroadcastReceiver {
    static final String KANAL = "boru_hatirlatici";
    private static final String TERCIH = "hatirlaticilar";
    private static final String EYLEM = "tech.yildiz.boru.HATIRLAT";

    @Override
    public void onReceive(Context c, Intent intent) {
        String a = intent.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            hepsiniKur(c);
            return;
        }
        if (!EYLEM.equals(a)) return;
        int id = intent.getIntExtra("id", 0);
        bildir(c, id, intent.getStringExtra("metin"));
        JSONObject liste = oku(c);
        liste.remove(String.valueOf(id));
        yaz(c, liste);
    }

    /** Hatırlatıcıyı kaydeder ve alarmını kurar (aynı numaralı varsa yerine geçer). */
    static void kur(Context c, int id, long zamanMs, String metin) {
        JSONObject liste = oku(c);
        try {
            liste.put(String.valueOf(id), new JSONObject().put("zaman", zamanMs).put("metin", metin));
        } catch (JSONException ignored) {
            return;
        }
        yaz(c, liste);
        alarmKur(c, id, zamanMs, metin);
    }

    static void iptal(Context c, int id) {
        JSONObject liste = oku(c);
        liste.remove(String.valueOf(id));
        yaz(c, liste);
        AlarmManager am = c.getSystemService(AlarmManager.class);
        if (am != null) am.cancel(niyet(c, id, null));
    }

    /** Sunucudaki bekleyen listeyle eşitler: listede olmayanlar iptal, olanlar kurulur. */
    static void esitle(Context c, String json) {
        try {
            JSONArray yeni = new JSONArray(json);
            JSONObject eski = oku(c);
            Iterator<String> it = eski.keys();
            java.util.List<String> silinecek = new java.util.ArrayList<>();
            while (it.hasNext()) silinecek.add(it.next());
            for (int i = 0; i < yeni.length(); i++) {
                JSONObject h = yeni.getJSONObject(i);
                silinecek.remove(String.valueOf(h.getInt("id")));
                kur(c, h.getInt("id"), h.getLong("zaman_ms"), h.optString("metin", ""));
            }
            for (String id : silinecek) iptal(c, Integer.parseInt(id));
        } catch (JSONException | NumberFormatException e) {
            Log.w("BORU", "Hatırlatıcılar eşitlenemedi", e);
        }
    }

    static void hepsiniKur(Context c) {
        JSONObject liste = oku(c);
        Iterator<String> it = liste.keys();
        long simdi = System.currentTimeMillis();
        while (it.hasNext()) {
            String k = it.next();
            JSONObject h = liste.optJSONObject(k);
            if (h == null) continue;
            // Telefon kapalıyken zamanı geçenler açılışta hemen gösterilir
            alarmKur(c, Integer.parseInt(k), Math.max(h.optLong("zaman"), simdi + 5000), h.optString("metin"));
        }
    }

    private static void alarmKur(Context c, int id, long zamanMs, String metin) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        if (am == null) return;
        am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, zamanMs, niyet(c, id, metin));
    }

    private static PendingIntent niyet(Context c, int id, String metin) {
        Intent i = new Intent(c, Hatirlatici.class).setAction(EYLEM).putExtra("id", id);
        if (metin != null) i.putExtra("metin", metin);
        return PendingIntent.getBroadcast(c, 7000 + id, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void bildir(Context c, int id, String metin) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (nm == null) return;
        nm.createNotificationChannel(new NotificationChannel(
                KANAL, c.getString(R.string.hatirlatici_kanal), NotificationManager.IMPORTANCE_HIGH));
        Intent ac = new Intent(c, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent dokun = PendingIntent.getActivity(c, 0, ac, PendingIntent.FLAG_IMMUTABLE);
        String yazi = metin == null || metin.isEmpty() ? c.getString(R.string.hatirlatici_bos) : metin;
        Notification n = new Notification.Builder(c, KANAL)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle(c.getString(R.string.hatirlatici_baslik))
                .setContentText(yazi)
                .setStyle(new Notification.BigTextStyle().bigText(yazi))
                .setCategory(Notification.CATEGORY_REMINDER)
                .setContentIntent(dokun)
                .setAutoCancel(true)
                .build();
        try {
            nm.notify(9000 + id, n);
        } catch (SecurityException e) {
            Log.w("BORU", "Bildirim izni yok", e);
        }
    }

    private static SharedPreferences tercihler(Context c) {
        return BoruCekirdek.prefs(c);
    }

    private static JSONObject oku(Context c) {
        try {
            return new JSONObject(tercihler(c).getString(TERCIH, "{}"));
        } catch (JSONException e) {
            return new JSONObject();
        }
    }

    private static void yaz(Context c, JSONObject liste) {
        tercihler(c).edit().putString(TERCIH, liste.toString()).apply();
    }
}
