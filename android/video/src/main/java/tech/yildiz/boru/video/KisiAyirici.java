package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.net.Uri;

import java.io.IOException;
import java.io.InputStream;

/**
 * ✂️ Arka plan silme: kareyi 256×256'ya küçültür, kişi ayırma ağını ({@link Sinir}) çalıştırır,
 * kişi olasılık maskesini (0..1) verir. Hem dışa aktarma (GPU efekti {@link ArkaSil}) hem de
 * önizleme ({@link #birlestir}) bunu kullanır. Telefonda, internetsiz çalışır.
 */
final class KisiAyirici {
    static final int BOYUT = 256;
    /** Arka plan türleri: kimlik ve görünen adlar. "saydam" yalnız üst videoda anlamlıdır. */
    static final String[] TURLER = {"yok", "bulanik", "siyah", "beyaz", "yesil", "mavi", "resim", "saydam"};
    static final String[] ADLAR = {"Kapalı", "🌫️ Bulanık", "⬛ Siyah", "⬜ Beyaz", "🟩 Yeşil perde", "🟦 Mavi",
            "🖼️ Fotoğraf", "✨ Saydam"};

    private final Sinir ag;
    private final float[] giris = new float[BOYUT * BOYUT * 3];
    private float[] onceki;

    KisiAyirici(Sinir ag) {
        this.ag = ag;
    }

    static KisiAyirici yukle(Context c) throws IOException {
        try (InputStream in = c.getAssets().open("kisi_ayir.bnn")) {
            return new KisiAyirici(Sinir.oku(in));
        }
    }

    static boolean etkisiz(String tur) {
        return tur == null || "yok".equals(tur) || !java.util.Arrays.asList(TURLER).contains(tur);
    }

    /** Düz renkli arka planlar (ARGB); renk olmayanlar için 0. */
    static int renk(String tur) {
        switch (tur == null ? "" : tur) {
            case "siyah": return 0xFF000000;
            case "beyaz": return 0xFFFFFFFF;
            case "yesil": return 0xFF00B140;
            case "mavi": return 0xFF0047BB;
            default: return 0;
        }
    }

    /**
     * RGBA bayt dizisinden (en×boy) kişi maskesi: 256×256, üst satır önce, 0..1.
     * alttanUste: glReadPixels gibi alt satır önce gelen veriler için.
     * yumusat: önceki maskeyle karıştır (videoda titremeyi azaltır).
     */
    float[] maske(byte[] rgba, int en, int boy, boolean alttanUste, boolean yumusat) {
        for (int y = 0; y < BOYUT; y++) {
            float fy = (y + 0.5f) * boy / BOYUT - 0.5f;
            int y0 = Math.max(0, Math.min(boy - 1, (int) Math.floor(fy))), y1 = Math.min(boy - 1, y0 + 1);
            float ay = Math.max(0f, Math.min(1f, fy - y0));
            int sy0 = alttanUste ? boy - 1 - y0 : y0, sy1 = alttanUste ? boy - 1 - y1 : y1;
            for (int x = 0; x < BOYUT; x++) {
                float fx = (x + 0.5f) * en / BOYUT - 0.5f;
                int x0 = Math.max(0, Math.min(en - 1, (int) Math.floor(fx))), x1 = Math.min(en - 1, x0 + 1);
                float ax = Math.max(0f, Math.min(1f, fx - x0));
                for (int c = 0; c < 3; c++) {
                    float a = (rgba[(sy0 * en + x0) * 4 + c] & 0xFF), b = (rgba[(sy0 * en + x1) * 4 + c] & 0xFF);
                    float d = (rgba[(sy1 * en + x0) * 4 + c] & 0xFF), e = (rgba[(sy1 * en + x1) * 4 + c] & 0xFF);
                    float v = (a * (1 - ax) + b * ax) * (1 - ay) + (d * (1 - ax) + e * ax) * ay;
                    giris[(y * BOYUT + x) * 3 + c] = v / 255f;
                }
            }
        }
        float[] m = ag.calistir(giris).clone();
        if (yumusat && onceki != null) {
            for (int i = 0; i < m.length; i++) m[i] = 0.65f * m[i] + 0.35f * onceki[i];
        }
        onceki = m;
        return m;
    }

    float[] maske(Bitmap b) {
        int en = b.getWidth(), boy = b.getHeight();
        int[] p = new int[en * boy];
        b.getPixels(p, 0, en, 0, 0, en, boy);
        byte[] rgba = new byte[en * boy * 4];
        for (int i = 0; i < p.length; i++) {
            rgba[i * 4] = (byte) Color.red(p[i]);
            rgba[i * 4 + 1] = (byte) Color.green(p[i]);
            rgba[i * 4 + 2] = (byte) Color.blue(p[i]);
            rgba[i * 4 + 3] = (byte) 0xFF;
        }
        return maske(rgba, en, boy, false, false);
    }

    /** Maske değeri → görünürlük: kenar yumuşak geçişli (gölgelendiricideki smoothstep'in aynısı). */
    static float gorunurluk(float m) {
        float t = Math.max(0f, Math.min(1f, (m - 0.25f) / 0.5f));
        return t * t * (3 - 2 * t);
    }

    /** Maskedeki (u, v ∈ 0..1, v üstten) değer, çift doğrusal. */
    static float ornek(float[] maske, float u, float v) {
        float fx = u * BOYUT - 0.5f, fy = v * BOYUT - 0.5f;
        int x0 = Math.max(0, Math.min(BOYUT - 1, (int) Math.floor(fx))), y0 = Math.max(0, Math.min(BOYUT - 1, (int) Math.floor(fy)));
        int x1 = Math.min(BOYUT - 1, x0 + 1), y1 = Math.min(BOYUT - 1, y0 + 1);
        float ax = Math.max(0f, Math.min(1f, fx - x0)), ay = Math.max(0f, Math.min(1f, fy - y0));
        return (maske[y0 * BOYUT + x0] * (1 - ax) + maske[y0 * BOYUT + x1] * ax) * (1 - ay)
                + (maske[y1 * BOYUT + x0] * (1 - ax) + maske[y1 * BOYUT + x1] * ax) * ay;
    }

    /** Önizleme: kişiyi seçilen arka planla birleştirir (saydamda dama tahtası gösterilir). */
    static Bitmap birlestir(Bitmap kare, float[] maske, String tur, Bitmap arkaResim) {
        int en = kare.getWidth(), boy = kare.getHeight();
        int[] p = new int[en * boy];
        kare.getPixels(p, 0, en, 0, 0, en, boy);
        int[] arka = null;
        if ("bulanik".equals(tur)) {
            Bitmap k = Bitmap.createScaledBitmap(kare, Math.max(1, en / 24), Math.max(1, boy / 24), true);
            Bitmap b = Bitmap.createScaledBitmap(k, en, boy, true);
            arka = new int[en * boy];
            b.getPixels(arka, 0, en, 0, 0, en, boy);
        } else if ("resim".equals(tur) && arkaResim != null) {
            Bitmap b = kapla(arkaResim, en, boy);
            arka = new int[en * boy];
            b.getPixels(arka, 0, en, 0, 0, en, boy);
        }
        int duz = renk(tur);
        for (int y = 0; y < boy; y++) {
            for (int x = 0; x < en; x++) {
                int i = y * en + x;
                float a = gorunurluk(ornek(maske, (x + 0.5f) / en, (y + 0.5f) / boy));
                int ark;
                if (arka != null) ark = arka[i];
                else if (duz != 0) ark = duz;
                else ark = ((x / 16 + y / 16) & 1) == 0 ? 0xFF3A3A3A : 0xFF5A5A5A;  // saydam: dama
                int c = p[i];
                p[i] = Color.rgb(
                        Math.round(Color.red(ark) * (1 - a) + Color.red(c) * a),
                        Math.round(Color.green(ark) * (1 - a) + Color.green(c) * a),
                        Math.round(Color.blue(ark) * (1 - a) + Color.blue(c) * a));
            }
        }
        return Bitmap.createBitmap(p, en, boy, Bitmap.Config.ARGB_8888);
    }

    /** Resmi en×boy alanı kaplayacak şekilde ölçekleyip ortadan kırpar. */
    static Bitmap kapla(Bitmap r, int en, int boy) {
        float o = Math.max(en / (float) r.getWidth(), boy / (float) r.getHeight());
        int w = Math.max(en, Math.round(r.getWidth() * o)), h = Math.max(boy, Math.round(r.getHeight() * o));
        Bitmap s = Bitmap.createScaledBitmap(r, w, h, true);
        return Bitmap.createBitmap(s, (w - en) / 2, (h - boy) / 2, en, boy);
    }

    /** Arka plan fotoğrafını belleği zorlamadan yükler (uzun kenar en çok azami piksel). */
    static Bitmap resimYukle(Context c, Uri u, int azami) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        try (InputStream in = c.getContentResolver().openInputStream(u)) {
            BitmapFactory.decodeStream(in, null, o);
        }
        int kat = 1;
        while (Math.max(o.outWidth, o.outHeight) / (kat * 2) >= azami) kat *= 2;
        BitmapFactory.Options o2 = new BitmapFactory.Options();
        o2.inSampleSize = kat;
        try (InputStream in = c.getContentResolver().openInputStream(u)) {
            Bitmap b = BitmapFactory.decodeStream(in, null, o2);
            if (b == null) throw new IOException("fotoğraf açılamadı");
            return b;
        }
    }
}
