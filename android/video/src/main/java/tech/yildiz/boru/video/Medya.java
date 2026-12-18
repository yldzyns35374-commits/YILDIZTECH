package tech.yildiz.boru.video;

import android.content.Context;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.provider.OpenableColumns;

import java.io.InputStream;

/** Seçilen dosyayı (video ya da fotoğraf) klibe çevirir. */
final class Medya {
    private Medya() {}

    static boolean resimMi(Context c, Uri u) {
        String tur = c.getContentResolver().getType(u);
        if (tur != null) return tur.startsWith("image/");
        String s = u.toString().toLowerCase(java.util.Locale.ROOT);
        return s.endsWith(".jpg") || s.endsWith(".jpeg") || s.endsWith(".png") || s.endsWith(".webp") || s.endsWith(".heic");
    }

    static Klip klipOku(Context c, Uri u, int kucukBoy) throws Exception {
        return resimMi(c, u) ? resimOku(c, u, kucukBoy) : videoOku(c, u, kucukBoy);
    }

    private static Klip videoOku(Context c, Uri u, int h) throws Exception {
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(c, u);
            long sure = Long.parseLong(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION));
            int en = sayi(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));
            int boy = sayi(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
            int aci = sayi(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION));
            if (en <= 0 || boy <= 0 || sure <= 0) throw new IllegalArgumentException("video değil");
            if (aci % 180 != 0) { int t = en; en = boy; boy = t; }
            boolean ses = "yes".equals(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_HAS_AUDIO));
            Bitmap kare = r.getFrameAtTime(Math.min(sure, 1000) * 1000, MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
            return new Klip(u, sure, en, boy, ses, kucult(kare, h));
        } finally {
            r.release();
        }
    }

    private static Klip resimOku(Context c, Uri u, int h) throws Exception {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        try (InputStream in = c.getContentResolver().openInputStream(u)) {
            BitmapFactory.decodeStream(in, null, o);
        }
        int en = o.outWidth, boy = o.outHeight;
        if (en <= 0 || boy <= 0) throw new IllegalArgumentException("fotoğraf değil");
        int aci = 0;
        try (InputStream in = c.getContentResolver().openInputStream(u)) {
            int yon = new ExifInterface(in).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
            aci = yon == ExifInterface.ORIENTATION_ROTATE_90 ? 90 : yon == ExifInterface.ORIENTATION_ROTATE_180 ? 180
                    : yon == ExifInterface.ORIENTATION_ROTATE_270 ? 270 : 0;
        } catch (Exception ignored) {
            // EXIF yoksa döndürme yok
        }
        BitmapFactory.Options k = new BitmapFactory.Options();
        k.inSampleSize = Math.max(1, Math.min(en, boy) / Math.max(1, h * 2));
        Bitmap kare;
        try (InputStream in = c.getContentResolver().openInputStream(u)) {
            kare = BitmapFactory.decodeStream(in, null, k);
        }
        if (kare != null && aci != 0) {
            Matrix m = new Matrix();
            m.postRotate(aci);
            kare = Bitmap.createBitmap(kare, 0, 0, kare.getWidth(), kare.getHeight(), m, true);
        }
        if (aci % 180 != 0) { int t = en; en = boy; boy = t; }
        return new Klip(u, Klip.FOTO_AZAMI_MS, en, boy, false, kucult(kare, h), true);
    }

    /** 🎞️ Film şeridi: videonun tamamına eşit aralıklarla yayılmış küçük kareler. */
    static java.util.List<Bitmap> kareler(Context c, Klip k, int h) {
        java.util.List<Bitmap> l = new java.util.ArrayList<>();
        if (k.resim) {
            if (k.kucukResim != null) l.add(k.kucukResim);
            return l;
        }
        int n = (int) Math.max(2, Math.min(16, k.kaynakSureMs / 1500));
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(c, k.uri);
            for (int i = 0; i < n; i++) {
                long t = k.kaynakSureMs * 1000L * (2 * i + 1) / (2L * n);
                Bitmap b = android.os.Build.VERSION.SDK_INT >= 27
                        ? r.getScaledFrameAtTime(t, MediaMetadataRetriever.OPTION_CLOSEST_SYNC, h * 2, h)
                        : r.getFrameAtTime(t, MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
                if (b != null) l.add(kucult(b, h));
            }
        } catch (Exception ignored) {
            // kareler alınamazsa küçük resim tekrarlanır
        } finally {
            try { r.release(); } catch (Exception ignored) { /* */ }
        }
        if (l.isEmpty() && k.kucukResim != null) l.add(k.kucukResim);
        return l;
    }

    /** Ses dosyasının süresi (ms); okunamazsa 0. */
    static long sure(Context c, Uri u) {
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(c, u);
            String d = r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION);
            return d == null ? 0 : Long.parseLong(d);
        } catch (Exception e) {
            return 0;
        } finally {
            try { r.release(); } catch (Exception ignored) { /* */ }
        }
    }

    /** Videonun belli bir anındaki kare (tam boy, döndürme uygulanmış). */
    static Bitmap kare(Context c, Uri u, long kaynakMs) throws Exception {
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(c, u);
            Bitmap b = r.getFrameAtTime(kaynakMs * 1000, MediaMetadataRetriever.OPTION_CLOSEST);
            if (b == null) throw new IllegalStateException("kare alınamadı");
            return b;
        } finally {
            r.release();
        }
    }

    static Bitmap kucult(Bitmap kare, int h) {
        if (kare == null || kare.getHeight() == 0) return kare;
        return Bitmap.createScaledBitmap(kare, Math.max(1, kare.getWidth() * h / kare.getHeight()), h, true);
    }

    static String dosyaAdi(Context c, Uri u) {
        try (Cursor cur = c.getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cur != null && cur.moveToFirst()) return cur.getString(0);
        } catch (Exception ignored) {
            // ad okunamazsa son yol parçası kullanılır
        }
        String s = u.getLastPathSegment();
        return s == null ? "dosya" : s;
    }

    private static int sayi(String s) {
        try { return s == null ? 0 : Integer.parseInt(s); } catch (NumberFormatException e) { return 0; }
    }
}
