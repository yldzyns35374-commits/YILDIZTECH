package tech.yildiz.boru;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.SocketException;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * BÖRÜ çekirdeğini (Python + yerel web sunucusu) başlatır. Hem ekran (MainActivity)
 * hem sunucu servisi kullanır: hangisi önce gelirse başlatır, diğeri aynı sunucuyu alır.
 */
final class BoruCekirdek {
    static final String PREFS = "boru";
    static final String SUNUCU_MODU = "sunucu_modu";
    /** Uzak erişim portu (yalnızca Tailscale adresinde). */
    static final int SUNUCU_PORTU = 8000;
    private static final String ASSET_ROOT = "boru";

    private static int port = -1;

    private BoruCekirdek() {
    }

    static SharedPreferences prefs(Context c) {
        return c.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** Yerel sunucu için cihaza özgü rastgele şifre: diğer uygulamalar BÖRÜ'ye erişemez. */
    static synchronized String[] kimlik(Context c) {
        SharedPreferences p = prefs(c);
        String user = p.getString("user", null);
        String pass = p.getString("pass", null);
        if (user == null || pass == null) {
            byte[] b = new byte[24];
            new SecureRandom().nextBytes(b);
            StringBuilder sb = new StringBuilder();
            for (byte x : b) sb.append(String.format("%02x", x));
            user = "boru";
            pass = sb.toString();
            p.edit().putString("user", user).putString("pass", pass).apply();
        }
        return new String[]{user, pass};
    }

    /** Çekirdeği başlatır (zaten çalışıyorsa dokunmaz) ve yerel portu döndürür. */
    static synchronized int baslat(Context c) throws Exception {
        if (port > 0) return port;
        Context app = c.getApplicationContext();
        String[] k = kimlik(app);
        File base = new File(app.getFilesDir(), ASSET_ROOT);
        installAssets(app, base);
        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(app));
        }
        port = kopru().callAttr("start", base.getAbsolutePath(), k[0], k[1],
                prefs(app).getString("groq_key", ""), BuildConfig.DAGITIM,
                BuildConfig.BILDIRIM_FORMU).toInt();
        kopru().callAttr("set_resim_anahtari", prefs(app).getString("resim_key", ""));
        kopru().callAttr("set_github_anahtari", prefs(app).getString("github_key", ""));
        return port;
    }

    static PyObject kopru() {
        return Python.getInstance().getModule("boru_android");
    }

    /**
     * Tailscale'in telefona verdiği IPv4 adresi (100.64.0.0/10), yoksa null.
     * Yalnızca VPN (tun) arayüzlerine bakılır: bazı operatörler de mobil veride
     * 100.64.x.x adresi verir ve BÖRÜ o ağa asla açılmamalı.
     */
    static String tailscaleAdresi() {
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || !ni.getName().startsWith("tun")) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                    if (!(a instanceof Inet4Address)) continue;
                    byte[] b = a.getAddress();
                    int ikinci = b[1] & 0xff;
                    if ((b[0] & 0xff) == 100 && ikinci >= 64 && ikinci <= 127) {
                        return a.getHostAddress();
                    }
                }
            }
        } catch (SocketException | NullPointerException ignored) {
        }
        return null;
    }

    /**
     * BÖRÜ kodunu APK'dan yazılabilir klasöre kopyalar. Kod her güncellemede
     * yenilenir; database/ içindeki dosyalar yalnızca yoksa yazılır (hafıza korunur).
     */
    private static void installAssets(Context c, File base)
            throws IOException, PackageManager.NameNotFoundException {
        SharedPreferences p = prefs(c);
        long stamp = c.getPackageManager().getPackageInfo(c.getPackageName(), 0).lastUpdateTime;
        if (p.getLong("assets_stamp", -1) == stamp && new File(base, "server").isDirectory()) {
            return;
        }
        deleteRecursive(new File(base, "server"));
        for (String rel : readAssetList(c)) {
            File out = new File(base, rel);
            if (rel.startsWith("database/") && out.exists()) continue;
            File parent = out.getParentFile();
            if (parent != null && !parent.isDirectory() && !parent.mkdirs()) {
                throw new IOException("Klasör oluşturulamadı: " + parent);
            }
            try (InputStream in = c.getAssets().open(ASSET_ROOT + "/" + rel);
                 OutputStream os = new FileOutputStream(out)) {
                byte[] buf = new byte[16384];
                int n;
                while ((n = in.read(buf)) > 0) os.write(buf, 0, n);
            }
        }
        // Yeni kurulumda boş veri klasörleri
        for (String d : new String[]{"database/memory", "database/knowledge", "database/model", "database/eval"}) {
            //noinspection ResultOfMethodCallIgnored
            new File(base, d).mkdirs();
        }
        p.edit().putLong("assets_stamp", stamp).apply();
    }

    private static List<String> readAssetList(Context c) throws IOException {
        List<String> list = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                c.getAssets().open(ASSET_ROOT + "/files.txt"), StandardCharsets.UTF_8))) {
            String line;
            while ((line = r.readLine()) != null) {
                line = line.trim();
                if (!line.isEmpty()) list.add(line);
            }
        }
        return list;
    }

    private static void deleteRecursive(File f) {
        File[] kids = f.listFiles();
        if (kids != null) for (File k : kids) deleteRecursive(k);
        //noinspection ResultOfMethodCallIgnored
        f.delete();
    }
}
