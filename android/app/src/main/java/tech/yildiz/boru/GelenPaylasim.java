package tech.yildiz.boru;

import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * 📥 Başka uygulamalardan "Paylaş → BÖRÜ" ile gelen yazı, fotoğraf ve belgeler.
 * Sonuç, sohbet sayfasının okuyacağı JSON'dur. Fotoğraflar telefonda küçültülür;
 * hiçbir şey diske yazılmaz.
 */
final class GelenPaylasim {
    private static final String TAG = "BoruPaylasim";
    static final int AZAMI_DOSYA = 5;
    static final long AZAMI_BAYT = 15L * 1024 * 1024;
    static final int AZAMI_METIN = 20000;
    private static final int RESIM_KENAR = 1600;

    private GelenPaylasim() {
    }

    static boolean paylasimMi(Intent i) {
        String a = i == null ? null : i.getAction();
        return Intent.ACTION_SEND.equals(a) || Intent.ACTION_SEND_MULTIPLE.equals(a);
    }

    /** Arka planda çağrılır (dosya okur). Paylaşılacak bir şey yoksa null. */
    static String coz(Context c, Intent i) {
        try {
            String metin = i.getStringExtra(Intent.EXTRA_TEXT);
            String konu = i.getStringExtra(Intent.EXTRA_SUBJECT);
            if (metin != null && konu != null && !metin.contains(konu)) metin = konu + "\n" + metin;
            if (metin != null && metin.length() > AZAMI_METIN) metin = metin.substring(0, AZAMI_METIN);
            List<Uri> adresler = adresler(i);
            if (adresler.isEmpty()) {
                if (metin == null || metin.trim().isEmpty()) return null;
                return new JSONObject().put("tur", "metin").put("metin", metin).toString();
            }
            JSONArray dosyalar = new JSONArray();
            int atlanan = Math.max(0, adresler.size() - AZAMI_DOSYA);
            for (Uri u : adresler.subList(0, Math.min(AZAMI_DOSYA, adresler.size()))) {
                JSONObject d = dosya(c, u, null);
                if (d == null) atlanan++; else dosyalar.put(d);
            }
            JSONObject sonuc = new JSONObject().put("tur", "dosyalar").put("dosyalar", dosyalar)
                    .put("atlanan", atlanan);
            if (metin != null && !metin.trim().isEmpty()) sonuc.put("metin", metin);
            return sonuc.toString();
        } catch (Exception e) {
            Log.w(TAG, "Paylaşılan içerik okunamadı", e);
            return null;
        }
    }

    /** 📸 Kısayoldan çekilen fotoğraf. */
    static String fotograf(File f) {
        try (InputStream in = new FileInputStream(f)) {
            JSONObject d = resim(oku(in), "kamera.jpg");
            if (d == null) return null;
            return new JSONObject().put("tur", "dosyalar")
                    .put("dosyalar", new JSONArray().put(d)).put("atlanan", 0).toString();
        } catch (Exception e) {
            Log.w(TAG, "Kamera fotoğrafı okunamadı", e);
            return null;
        }
    }

    @SuppressWarnings("deprecation")
    private static List<Uri> adresler(Intent i) {
        List<Uri> l = new ArrayList<>();
        if (Intent.ACTION_SEND_MULTIPLE.equals(i.getAction())) {
            ArrayList<Uri> coklu = i.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
            if (coklu != null) for (Uri u : coklu) if (u != null) l.add(u);
        } else {
            Uri u = i.getParcelableExtra(Intent.EXTRA_STREAM);
            if (u != null) l.add(u);
        }
        ClipData cd = i.getClipData();
        if (l.isEmpty() && cd != null) {
            for (int k = 0; k < cd.getItemCount(); k++) {
                Uri u = cd.getItemAt(k).getUri();
                if (u != null) l.add(u);
            }
        }
        return l;
    }

    private static String ad(Context c, Uri u) {
        try (Cursor cur = c.getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cur != null && cur.moveToFirst() && !cur.isNull(0)) return cur.getString(0);
        } catch (Exception ignored) {
        }
        String son = u.getLastPathSegment();
        return son == null ? "dosya" : son;
    }

    private static String uzanti(String mime) {
        switch (mime) {
            case "application/pdf": return ".pdf";
            case "application/vnd.openxmlformats-officedocument.wordprocessingml.document": return ".docx";
            case "text/markdown": return ".md";
            case "text/csv": case "text/comma-separated-values": return ".csv";
            case "text/tab-separated-values": return ".tsv";
            case "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": return ".xlsx";
            default: return mime.startsWith("text/") ? ".txt" : "";
        }
    }

    private static JSONObject dosya(Context c, Uri u, String mime) throws Exception {
        if (mime == null) mime = c.getContentResolver().getType(u);
        String ad = ad(c, u);
        String kucuk = ad.toLowerCase(Locale.ROOT);
        if (mime == null || "application/octet-stream".equals(mime)) {
            if (kucuk.endsWith(".pdf")) mime = "application/pdf";
            else if (kucuk.endsWith(".xlsx")) mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
            else if (kucuk.endsWith(".docx")) mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
            else if (kucuk.endsWith(".txt") || kucuk.endsWith(".md") || kucuk.endsWith(".csv")) mime = "text/plain";
            else if (kucuk.matches(".*\\.(jpe?g|png|webp|heic)$")) mime = "image/jpeg";
            else return null;
        }
        byte[] bayt;
        try (InputStream in = c.getContentResolver().openInputStream(u)) {
            if (in == null) return null;
            bayt = oku(in);
        }
        if (bayt == null || bayt.length == 0) return null;
        if (mime.startsWith("image/")) return resim(bayt, ad);
        String ext = uzanti(mime);
        if (ext.isEmpty()) return null;  // video, ses ve diğer türler desteklenmiyor
        if (!kucuk.endsWith(ext) && !(ext.equals(".txt") && kucuk.matches(".*\\.(md|csv|tsv|txt)$"))) ad = ad + ext;
        return new JSONObject().put("ad", ad).put("mime", mime)
                .put("veri", Base64.encodeToString(bayt, Base64.NO_WRAP));
    }

    private static byte[] oku(InputStream in) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] tampon = new byte[64 * 1024];
        long toplam = 0;
        int n;
        while ((n = in.read(tampon)) > 0) {
            toplam += n;
            if (toplam > AZAMI_BAYT) return null;
            out.write(tampon, 0, n);
        }
        return out.toByteArray();
    }

    /** Fotoğrafı en uzun kenarı 1600 px olacak şekilde JPEG'e küçültür. */
    private static JSONObject resim(byte[] bayt, String ad) throws Exception {
        if (bayt == null) return null;
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        BitmapFactory.decodeByteArray(bayt, 0, bayt.length, o);
        if (o.outWidth <= 0 || o.outHeight <= 0) return null;
        int ornek = 1;
        while (Math.max(o.outWidth, o.outHeight) / (ornek * 2) >= RESIM_KENAR) ornek *= 2;
        BitmapFactory.Options o2 = new BitmapFactory.Options();
        o2.inSampleSize = ornek;
        Bitmap bmp = BitmapFactory.decodeByteArray(bayt, 0, bayt.length, o2);
        if (bmp == null) return null;
        float oran = Math.min(1f, (float) RESIM_KENAR / Math.max(bmp.getWidth(), bmp.getHeight()));
        if (oran < 1f) {
            Bitmap k = Bitmap.createScaledBitmap(bmp, Math.round(bmp.getWidth() * oran), Math.round(bmp.getHeight() * oran), true);
            bmp.recycle();
            bmp = k;
        }
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        bmp.compress(Bitmap.CompressFormat.JPEG, 88, out);
        bmp.recycle();
        String jpgAd = ad.replaceAll("\\.[A-Za-z0-9]{1,5}$", "") + ".jpg";
        return new JSONObject().put("ad", jpgAd).put("mime", "image/jpeg")
                .put("veri", Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP));
    }
}
