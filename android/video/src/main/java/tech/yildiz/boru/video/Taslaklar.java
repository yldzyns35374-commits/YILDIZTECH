package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * 💾 Projeler telefonun uygulama alanına (files/projeler) kendiliğinden kaydedilir. Videoların
 * kendisi kopyalanmaz: yalnızca adresleri ve düzenlemeler saklanır.
 */
final class Taslaklar {
    static final class Ozet {
        String kimlik, ad;
        int klipSayisi;
        long sureMs, degisti;
        Bitmap kapak;
    }

    private Taslaklar() {}

    static File klasor(Context c) {
        File d = new File(c.getFilesDir(), "projeler");
        //noinspection ResultOfMethodCallIgnored
        d.mkdirs();
        return d;
    }

    /** Projeyi kaydeder; ilk kayıtta kimlik verir. Boş proje kaydedilmez. */
    static void kaydet(Context c, Proje p) throws Exception {
        if (p.klipler.isEmpty()) return;
        if (p.kimlik == null) p.kimlik = "p" + System.currentTimeMillis();
        File d = klasor(c);
        File gecici = new File(d, p.kimlik + ".tmp");
        Files.write(gecici.toPath(), p.json().toString().getBytes(StandardCharsets.UTF_8));
        if (!gecici.renameTo(new File(d, p.kimlik + ".json"))) throw new IllegalStateException("kaydedilemedi");
        Bitmap kapak = p.klipler.get(0).kucukResim;
        if (kapak != null) {
            try (FileOutputStream o = new FileOutputStream(new File(d, p.kimlik + ".jpg"))) {
                kapak.compress(Bitmap.CompressFormat.JPEG, 80, o);
            }
        }
    }

    static JSONObject oku(Context c, String kimlik) throws Exception {
        byte[] b = Files.readAllBytes(new File(klasor(c), kimlik + ".json").toPath());
        return new JSONObject(new String(b, StandardCharsets.UTF_8));
    }

    /** En son düzenlenen başta. */
    static List<Ozet> listele(Context c) {
        List<Ozet> l = new ArrayList<>();
        File[] dosyalar = klasor(c).listFiles((dir, ad) -> ad.endsWith(".json"));
        if (dosyalar == null) return l;
        for (File f : dosyalar) {
            try {
                JSONObject j = new JSONObject(new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
                Ozet o = new Ozet();
                o.kimlik = f.getName().replace(".json", "");
                o.ad = j.has("ad") ? j.optString("ad") : null;
                o.klipSayisi = j.optJSONArray("klipler") == null ? 0 : j.optJSONArray("klipler").length();
                o.sureMs = j.optLong("sureMs", 0);
                o.degisti = f.lastModified();
                File kapak = new File(f.getParentFile(), o.kimlik + ".jpg");
                if (kapak.exists()) o.kapak = BitmapFactory.decodeFile(kapak.getAbsolutePath());
                l.add(o);
            } catch (Exception ignored) {
                // bozuk dosya listede gösterilmez
            }
        }
        Collections.sort(l, (a, b) -> Long.compare(b.degisti, a.degisti));
        return l;
    }

    static void sil(Context c, String kimlik) {
        File d = klasor(c);
        //noinspection ResultOfMethodCallIgnored
        new File(d, kimlik + ".json").delete();
        //noinspection ResultOfMethodCallIgnored
        new File(d, kimlik + ".jpg").delete();
    }

    static void yenidenAdlandir(Context c, String kimlik, String ad) throws Exception {
        JSONObject j = oku(c, kimlik);
        if (ad == null || ad.trim().isEmpty()) j.remove("ad");
        else j.put("ad", ad.trim());
        File f = new File(klasor(c), kimlik + ".json");
        long zaman = f.lastModified();
        Files.write(f.toPath(), j.toString().getBytes(StandardCharsets.UTF_8));
        //noinspection ResultOfMethodCallIgnored
        f.setLastModified(zaman);
    }
}
