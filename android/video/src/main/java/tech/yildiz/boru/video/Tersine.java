package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RectF;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaFormat;
import android.media.MediaMetadataRetriever;
import android.media.MediaMuxer;
import android.os.Build;
import android.view.Surface;

import java.io.File;
import java.nio.ByteBuffer;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * ⏪ Tersine oynatma (deneysel): klibin kareleri sondan başa okunup telefonun kodlayıcısıyla
 * yeni bir videoya yazılır. Ses ters çevrilmez (ters ses anlaşılmaz), çıkan klip sessizdir.
 * Uzun kliplerde yavaş olmasın diye en çok AZAMI_MS kadarı çevrilir.
 */
final class Tersine {
    static final long AZAMI_MS = 30_000;
    private static final int KISA_KENAR = 720;
    private static final String TUR = MediaFormat.MIMETYPE_VIDEO_AVC;

    interface Ilerleme { void yuzde(int y); }

    private Tersine() {}

    static void olustur(Context c, Klip k, File cikti, Ilerleme il, AtomicBoolean iptal) throws Exception {
        long bas = k.basMs, son = Math.min(k.sonMs, k.basMs + AZAMI_MS);
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        MediaCodec kodlayici = null;
        MediaMuxer yazici = null;
        Surface yuzey = null;
        boolean yaziciBasladi = false;
        try {
            r.setDataSource(c, k.uri);
            // kaynak kare sayısı → kare hızı (en çok 30)
            int kareSayisi = 0;
            if (Build.VERSION.SDK_INT >= 28) {
                String fc = r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_FRAME_COUNT);
                kareSayisi = fc == null ? 0 : Integer.parseInt(fc);
            }
            double fps = kareSayisi > 0 ? kareSayisi * 1000.0 / Math.max(1, k.kaynakSureMs) : 30;
            int adim = fps > 32 ? (int) Math.round(fps / 30) : 1;
            double ciktiFps = fps / adim;
            boolean dizin = Build.VERSION.SDK_INT >= 28 && kareSayisi > 0;
            // kaynak kareleri (sondan başa) ya da zamanları
            int i0 = (int) (bas * fps / 1000), i1 = (int) Math.min(kareSayisi - 1, son * fps / 1000);
            int toplam = dizin ? Math.max(1, (i1 - i0) / adim + 1) : (int) Math.max(1, (son - bas) * 30 / 1000);
            long araUs = (long) (1_000_000 / (dizin ? ciktiFps : 30));

            Bitmap ilk = dizin ? r.getFrameAtIndex(i1) : r.getFrameAtTime(son * 1000, MediaMetadataRetriever.OPTION_CLOSEST);
            if (ilk == null) throw new IllegalStateException("Videodan kare okunamadı");
            boolean dikey = k.en < k.boy, kareDikey = ilk.getWidth() < ilk.getHeight();
            int yon = dikey != kareDikey && k.en != k.boy ? 90 : 0;   // kare döndürülmemiş geldiyse
            int en = yon == 0 ? ilk.getWidth() : ilk.getHeight(), boy = yon == 0 ? ilk.getHeight() : ilk.getWidth();
            float o = Math.min(1f, KISA_KENAR / (float) Math.min(en, boy));
            int w = Math.max(16, Math.round(en * o / 16f) * 16), h = Math.max(16, Math.round(boy * o / 16f) * 16);

            MediaFormat bicim = MediaFormat.createVideoFormat(TUR, w, h);
            bicim.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface);
            bicim.setInteger(MediaFormat.KEY_BIT_RATE, Math.max(1_000_000, w * h * 5));
            bicim.setInteger(MediaFormat.KEY_FRAME_RATE, (int) Math.round(dizin ? ciktiFps : 30));
            bicim.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL, 1);
            if (Build.VERSION.SDK_INT >= 29) bicim.setInteger(MediaFormat.KEY_MAX_B_FRAMES, 0);
            kodlayici = MediaCodec.createEncoderByType(TUR);
            kodlayici.configure(bicim, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            yuzey = kodlayici.createInputSurface();
            kodlayici.start();
            yazici = new MediaMuxer(cikti.getAbsolutePath(), MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);

            Paint boya = new Paint(Paint.FILTER_BITMAP_FLAG);
            RectF hedef = new RectF(0, 0, w, h);
            int[] iz = {-1};
            long[] cikan = {0};
            int yazilan = 0;
            if (dizin) {
                // sondan başa, küçük gruplar halinde (her grup ileri doğru hızlı çözülür)
                int grup = 8 * adim;
                for (int ust = i1; ust >= i0 && !iptal.get(); ust -= grup) {
                    int alt = Math.max(i0, ust - grup + 1);
                    List<Bitmap> kareler = r.getFramesAtIndex(alt, ust - alt + 1);
                    for (int j = kareler.size() - 1; j >= 0 && !iptal.get(); j--) {
                        if ((ust - (alt + j)) % adim != 0) continue;
                        ciz(yuzey, kareler.get(j), yon, hedef, boya);
                        bosalt(kodlayici, yazici, iz, cikan, araUs, false, yaziciBasladi);
                        yaziciBasladi = iz[0] >= 0;
                        il.yuzde(Math.min(99, ++yazilan * 100 / toplam));
                    }
                    for (Bitmap b : kareler) b.recycle();
                }
            } else {
                for (int n = toplam - 1; n >= 0 && !iptal.get(); n--) {
                    Bitmap b = r.getFrameAtTime((bas + n * 1000L / 30) * 1000, MediaMetadataRetriever.OPTION_CLOSEST);
                    if (b == null) continue;
                    ciz(yuzey, b, yon, hedef, boya);
                    b.recycle();
                    bosalt(kodlayici, yazici, iz, cikan, araUs, false, yaziciBasladi);
                    yaziciBasladi = iz[0] >= 0;
                    il.yuzde(Math.min(99, ++yazilan * 100 / toplam));
                }
            }
            if (iptal.get()) throw new InterruptedException("iptal");
            kodlayici.signalEndOfInputStream();
            bosalt(kodlayici, yazici, iz, cikan, araUs, true, yaziciBasladi);
            if (iz[0] < 0) throw new IllegalStateException("Kodlayıcı çıktı vermedi");
            yaziciBasladi = true;
        } finally {
            try { r.release(); } catch (Exception ignored) { /* */ }
            if (kodlayici != null) {
                try { kodlayici.stop(); } catch (Exception ignored) { /* */ }
                kodlayici.release();
            }
            if (yuzey != null) yuzey.release();
            if (yazici != null) {
                try { if (yaziciBasladi) yazici.stop(); } catch (Exception ignored) { /* */ }
                try { yazici.release(); } catch (Exception ignored) { /* */ }
            }
        }
    }

    private static void ciz(Surface yuzey, Bitmap b, int yon, RectF hedef, Paint boya) {
        Canvas cv = Build.VERSION.SDK_INT >= 23 ? yuzey.lockHardwareCanvas() : yuzey.lockCanvas(null);
        try {
            cv.drawColor(Color.BLACK);
            if (yon == 0) {
                cv.drawBitmap(b, null, hedef, boya);
            } else {
                Matrix m = new Matrix();
                m.postRotate(yon);
                m.postTranslate(b.getHeight(), 0);
                m.postScale(hedef.width() / b.getHeight(), hedef.height() / b.getWidth());
                cv.drawBitmap(b, m, boya);
            }
        } finally {
            yuzey.unlockCanvasAndPost(cv);
        }
    }

    /**
     * Kodlayıcının çıktısını dosyaya yazar. Zaman damgaları sırayla yeniden verilir (yüzeyden
     * gelen saat zamanı yerine), böylece video sabit kare hızında olur.
     */
    private static void bosalt(MediaCodec k, MediaMuxer y, int[] iz, long[] cikan, long araUs,
                               boolean sonuna, boolean basladi) {
        MediaCodec.BufferInfo bilgi = new MediaCodec.BufferInfo();
        long sinir = System.currentTimeMillis() + 10_000;
        while (true) {
            int d = k.dequeueOutputBuffer(bilgi, sonuna ? 10_000 : 0);
            if (d == MediaCodec.INFO_TRY_AGAIN_LATER) {
                if (!sonuna || System.currentTimeMillis() > sinir) return;
            } else if (d == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                iz[0] = y.addTrack(k.getOutputFormat());
                y.start();
            } else if (d >= 0) {
                ByteBuffer veri = k.getOutputBuffer(d);
                boolean ayar = (bilgi.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) != 0;
                if (!ayar && bilgi.size > 0 && veri != null && iz[0] >= 0) {
                    bilgi.presentationTimeUs = cikan[0]++ * araUs;
                    veri.position(bilgi.offset);
                    veri.limit(bilgi.offset + bilgi.size);
                    y.writeSampleData(iz[0], veri, bilgi);
                }
                k.releaseOutputBuffer(d, false);
                if ((bilgi.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) return;
            }
        }
    }
}
