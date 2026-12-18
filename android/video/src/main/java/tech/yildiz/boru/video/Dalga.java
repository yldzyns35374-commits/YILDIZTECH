package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.net.Uri;
import android.view.View;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** 〰️ Ses dalgası: dosyanın ses zarfı (bir kez çözülür, bellekte tutulur) ve çizelgedeki çizimi. */
final class Dalga {
    private Dalga() {}

    static final int ADIM_MS = 40;   // dalganın bir çubuğu en az bu kadar sürer

    private static final Map<String, float[]> ONBELLEK = new HashMap<>();
    private static final Set<String> BEKLEYEN = new HashSet<>();

    /** Hazır dalgayı saklar (testler ve önceden hesaplanmış dalgalar için). */
    static synchronized void koy(Uri u, float[] d) {
        ONBELLEK.put(u.toString(), d);
    }

    static synchronized float[] hazir(Uri u) {
        return u == null ? null : ONBELLEK.get(u.toString());
    }

    /** Henüz çözülmediyse ve çözülmekte değilse true döner (çağıran arka planda cozVeSakla çağırır). */
    static synchronized boolean istenmeli(Uri u) {
        if (u == null) return false;
        String k = u.toString();
        if (ONBELLEK.containsKey(k) || BEKLEYEN.contains(k)) return false;
        BEKLEYEN.add(k);
        return true;
    }

    /** Arka planda çağrılır: çözer ve saklar. Ses yoksa boş dizi saklanır (bir daha denenmez). */
    static void cozVeSakla(Context c, Uri u) {
        float[] d;
        try {
            d = kucult(Ritim.zarf(c, u, 0, 0));
        } catch (Exception e) {
            d = new float[0];
        }
        synchronized (Dalga.class) {
            ONBELLEK.put(u.toString(), d);
            BEKLEYEN.remove(u.toString());
        }
    }

    /** 10 ms'lik RMS zarfını ADIM_MS'lik tepe değerlerine indirir ve 0..1'e ölçekler (yumuşak sıkıştırma). */
    static float[] kucult(float[] z) {
        int oran = ADIM_MS / Ritim.ADIM_MS;
        float[] d = new float[(z.length + oran - 1) / oran];
        float enBuyuk = 1e-6f;
        for (int i = 0; i < d.length; i++) {
            float m = 0;
            for (int j = i * oran; j < Math.min(z.length, (i + 1) * oran); j++) m = Math.max(m, z[j]);
            d[i] = m;
            enBuyuk = Math.max(enBuyuk, m);
        }
        for (int i = 0; i < d.length; i++) d[i] = (float) Math.sqrt(d[i] / enBuyuk);   // sessiz yerler de görünsün
        return d;
    }

    /** Dosyanın msBas–msSon aralığındaki en yüksek değer. */
    static float tepe(float[] d, long msBas, long msSon) {
        if (d == null || d.length == 0) return 0f;
        int a = (int) Math.max(0, msBas / ADIM_MS), b = (int) Math.min(d.length - 1, Math.max(msBas, msSon) / ADIM_MS);
        float m = 0;
        for (int i = a; i <= b; i++) m = Math.max(m, d[i]);
        return m;
    }

    /** Çıktı zamanı (parçanın başından, ms) → dosya zamanı (ms). */
    interface Zaman {
        long dosyaMs(long ciktiMs);
    }

    /** Çizelgede dalga: her birkaç pikselde bir yuvarlak uçlu çubuk. */
    static final class Cizgi extends View {
        private final float[] d;
        private final Zaman zaman;
        private final float pxSaniye;
        private final boolean alttan;
        private final float aralik, kalinlik;
        private final Paint kalem = new Paint(Paint.ANTI_ALIAS_FLAG);

        Cizgi(Context c, float[] d, Zaman zaman, float pxSaniye, int renk, boolean alttan, float yogunluk) {
            super(c);
            this.d = d;
            this.zaman = zaman;
            this.pxSaniye = pxSaniye;
            this.alttan = alttan;
            this.kalinlik = Math.max(1f, 2f * yogunluk);
            this.aralik = kalinlik * 1.8f;
            kalem.setColor(renk);
            kalem.setStrokeWidth(kalinlik);
            kalem.setStrokeCap(Paint.Cap.ROUND);
            setClickable(false);
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }

        @Override
        protected void onDraw(Canvas c) {
            ciz(c, getWidth(), getHeight(), d, zaman, pxSaniye, alttan, aralik, kalinlik, kalem);
        }
    }

    static void ciz(Canvas c, float w, float h, float[] d, Zaman zaman, float pxSaniye, boolean alttan,
                    float aralik, float kalinlik, Paint kalem) {
        if (d == null || d.length == 0) return;
        float ms1 = 1000f / pxSaniye;   // bir pikselin süresi
        for (float x = aralik / 2; x < w; x += aralik) {
            long a = zaman.dosyaMs((long) ((x - aralik / 2) * ms1)), b = zaman.dosyaMs((long) ((x + aralik / 2) * ms1));
            float v = tepe(d, Math.min(a, b), Math.max(a, b));
            float yuk = Math.max(kalinlik, v * h * (alttan ? 0.9f : 0.8f));
            if (alttan) c.drawLine(x, h - kalinlik, x, h - yuk, kalem);
            else c.drawLine(x, (h - yuk) / 2, x, (h + yuk) / 2, kalem);
        }
    }

    /** Aynı çizim, bir parçanın arka planı olarak (parça sürüklenince onunla gider). */
    static final class Arka extends android.graphics.drawable.Drawable {
        private final float[] d;
        private final Zaman zaman;
        private final float pxSaniye, aralik, kalinlik;
        private final Paint kalem = new Paint(Paint.ANTI_ALIAS_FLAG);

        Arka(float[] d, Zaman zaman, float pxSaniye, int renk, float yogunluk) {
            this.d = d;
            this.zaman = zaman;
            this.pxSaniye = pxSaniye;
            this.kalinlik = Math.max(1f, 2f * yogunluk);
            this.aralik = kalinlik * 1.8f;
            kalem.setColor(renk);
            kalem.setStrokeWidth(kalinlik);
            kalem.setStrokeCap(Paint.Cap.ROUND);
        }

        @Override
        public void draw(Canvas c) {
            android.graphics.Rect r = getBounds();
            c.save();
            c.translate(r.left, r.top);
            ciz(c, r.width(), r.height(), d, zaman, pxSaniye, false, aralik, kalinlik, kalem);
            c.restore();
        }

        @Override public void setAlpha(int a) { kalem.setAlpha(a); }
        @Override public void setColorFilter(android.graphics.ColorFilter f) { kalem.setColorFilter(f); }
        @Override public int getOpacity() { return android.graphics.PixelFormat.TRANSLUCENT; }
    }
}
