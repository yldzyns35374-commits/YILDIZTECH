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
import android.net.Uri;
import android.util.Base64;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * 🔁 Zamanlanmış görevler: zamanı gelince BÖRÜ çekirdeği (gerekirse) başlatılır, yerel sunucuya
 * görevi çalıştırması söylenir ve sonuç bildirim olarak gösterilir. Ardından bir sonraki çalışma
 * zamanına yeni alarm kurulur. Liste telefonda saklanır; telefon açılınca alarmlar yeniden kurulur.
 */
public class Gorev extends BroadcastReceiver {
    static final String KANAL = "boru_gorev";
    private static final String TERCIH = "gorevler";
    private static final String EYLEM = "tech.yildiz.boru.GOREV";
    private static final long GUN_MS = 24L * 60 * 60 * 1000;

    @Override
    public void onReceive(Context c, Intent intent) {
        String a = intent.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            hepsiniKur(c);
            return;
        }
        if (!EYLEM.equals(a)) return;
        final int id = intent.getIntExtra("id", 0);
        final PendingResult sonuc = goAsync();
        final Context app = c.getApplicationContext();
        new Thread(() -> {
            try {
                calistir(app, id);
            } finally {
                sonuc.finish();
            }
        }, "boru-gorev").start();
    }

    /** Görevi yerel sunucuda çalıştırır, bildirir ve sonraki alarmı kurar. */
    private static void calistir(Context c, int id) {
        long sonraki = System.currentTimeMillis() + GUN_MS;  // sunucuya ulaşılamazsa yarın
        try {
            int port = BoruCekirdek.baslat(c);
            String[] k = BoruCekirdek.kimlik(c);
            HttpURLConnection h = (HttpURLConnection) new URL(
                    "http://127.0.0.1:" + port + "/v1/gorevler/" + id + "/calistir").openConnection();
            h.setRequestMethod("POST");
            h.setConnectTimeout(10000);
            h.setReadTimeout(50000);
            h.setDoOutput(true);
            h.setRequestProperty("Content-Type", "application/json");
            String yetki = k[0] + ":" + k[1];
            h.setRequestProperty("Authorization", "Basic "
                    + Base64.encodeToString(yetki.getBytes(StandardCharsets.UTF_8), Base64.NO_WRAP));
            try (OutputStream os = h.getOutputStream()) {
                os.write("{\"zamanli\":true}".getBytes(StandardCharsets.UTF_8));
            }
            int kod = h.getResponseCode();
            if (kod == 404) {  // görev silinmiş
                iptal(c, id);
                return;
            }
            JSONObject j = new JSONObject(oku(kod < 400 ? h.getInputStream() : h.getErrorStream()));
            if (kod >= 400) throw new IllegalStateException("HTTP " + kod);
            sonraki = j.optLong("sonraki_ms", sonraki);
            if (!j.optBoolean("atla", false)) {
                bildir(c, id, j.optString("baslik", "🔁 BÖRÜ"), j.optString("metin", ""),
                        j.has("sohbet") ? j.optInt("sohbet", 0) : 0);
            }
        } catch (Exception e) {
            Log.w("BORU", "Görev çalıştırılamadı", e);
            bildir(c, id, c.getString(R.string.gorev_hata_baslik), c.getString(R.string.gorev_hata), 0);
        }
        kur(c, id, Math.max(sonraki, System.currentTimeMillis() + 60000));
    }

    private static String oku(InputStream in) throws java.io.IOException {
        if (in == null) return "{}";
        try (InputStream i = in; ByteArrayOutputStream b = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = i.read(buf)) > 0) b.write(buf, 0, n);
            return b.toString("UTF-8");
        }
    }

    /** Görevin bir sonraki alarmını kaydeder ve kurar (aynı numaralı varsa yerine geçer). */
    static void kur(Context c, int id, long zamanMs) {
        JSONObject liste = listeyiOku(c);
        try {
            liste.put(String.valueOf(id), zamanMs);
        } catch (JSONException ignored) {
            return;
        }
        yaz(c, liste);
        alarmKur(c, id, zamanMs);
    }

    static void iptal(Context c, int id) {
        JSONObject liste = listeyiOku(c);
        liste.remove(String.valueOf(id));
        yaz(c, liste);
        AlarmManager am = c.getSystemService(AlarmManager.class);
        if (am != null) am.cancel(niyet(c, id));
    }

    /** Sunucudaki etkin görevlerle eşitler: [{id, zaman_ms}]; listede olmayanlar iptal. */
    static void esitle(Context c, String json) {
        try {
            JSONArray yeni = new JSONArray(json);
            List<String> silinecek = new ArrayList<>();
            Iterator<String> it = listeyiOku(c).keys();
            while (it.hasNext()) silinecek.add(it.next());
            for (int i = 0; i < yeni.length(); i++) {
                JSONObject g = yeni.getJSONObject(i);
                silinecek.remove(String.valueOf(g.getInt("id")));
                kur(c, g.getInt("id"), g.getLong("zaman_ms"));
            }
            for (String id : silinecek) iptal(c, Integer.parseInt(id));
        } catch (JSONException | NumberFormatException e) {
            Log.w("BORU", "Görevler eşitlenemedi", e);
        }
    }

    static void hepsiniKur(Context c) {
        JSONObject liste = listeyiOku(c);
        Iterator<String> it = liste.keys();
        long simdi = System.currentTimeMillis();
        while (it.hasNext()) {
            String k = it.next();
            // Telefon kapalıyken zamanı geçen görev açılıştan bir dakika sonra bir kez çalışır
            alarmKur(c, Integer.parseInt(k), Math.max(liste.optLong(k), simdi + 60000));
        }
    }

    private static void alarmKur(Context c, int id, long zamanMs) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        if (am == null) return;
        am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, zamanMs, niyet(c, id));
    }

    private static PendingIntent niyet(Context c, int id) {
        Intent i = new Intent(c, Gorev.class).setAction(EYLEM).putExtra("id", id);
        return PendingIntent.getBroadcast(c, 8000 + id, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void bildir(Context c, int id, String baslik, String metin, int sohbet) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (nm == null) return;
        nm.createNotificationChannel(new NotificationChannel(
                KANAL, c.getString(R.string.gorev_kanal), NotificationManager.IMPORTANCE_DEFAULT));
        Intent ac = new Intent(c, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (sohbet > 0) ac.setData(Uri.parse("boru:sohbet/" + sohbet));
        PendingIntent dokun = PendingIntent.getActivity(c, 8000 + id, ac,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        String yazi = metin.length() > 1500 ? metin.substring(0, 1500) + "…" : metin;
        Notification n = new Notification.Builder(c, KANAL)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle(baslik)
                .setContentText(yazi)
                .setStyle(new Notification.BigTextStyle().bigText(yazi))
                .setContentIntent(dokun)
                .setAutoCancel(true)
                .build();
        try {
            nm.notify(10000 + id, n);
        } catch (SecurityException e) {
            Log.w("BORU", "Bildirim izni yok", e);
        }
    }

    private static SharedPreferences tercihler(Context c) {
        return BoruCekirdek.prefs(c);
    }

    private static JSONObject listeyiOku(Context c) {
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
