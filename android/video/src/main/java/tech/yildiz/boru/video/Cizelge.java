package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.view.View;

import java.util.List;

/** Zaman çizelgesinin çizilen parçaları: saniye cetveli ve klibin film şeridi. */
final class Cizelge {
    private Cizelge() {}

    /** Saniye cetveli: yakınlaştırmaya göre 1/2/5/10/30/60 saniyede bir etiket. */
    static final class Cetvel extends View {
        private final Paint cizgi = new Paint(Paint.ANTI_ALIAS_FLAG), yazi = new Paint(Paint.ANTI_ALIAS_FLAG);
        private float pxSaniye = 1, kenar;
        private long toplamMs;

        Cetvel(Context c) {
            super(c);
            float d = c.getResources().getDisplayMetrics().density;
            cizgi.setColor(0x669FB3D9);
            cizgi.setStrokeWidth(d);
            yazi.setColor(0xFF9FB3D9);
            yazi.setTextSize(10 * d);
            yazi.setTextAlign(Paint.Align.CENTER);
            yazi.setFontFeatureSettings("tnum");
        }

        void ayarla(float pxSaniye, float kenar, long toplamMs) {
            this.pxSaniye = pxSaniye;
            this.kenar = kenar;
            this.toplamMs = toplamMs;
            invalidate();
        }

        static int adim(float pxSaniye, float enAz) {
            int[] adimlar = {1, 2, 5, 10, 15, 30, 60, 120, 300};
            for (int a : adimlar) if (a * pxSaniye >= enAz) return a;
            return 600;
        }

        @Override
        protected void onDraw(Canvas c) {
            float d = getResources().getDisplayMetrics().density;
            int a = adim(pxSaniye, 56 * d);
            long son = toplamMs / 1000 + a;
            float h = getHeight();
            for (long s = 0; s <= son; s += a) {
                float x = kenar + s * pxSaniye;
                c.drawText(AnaEkran.sure(s * 1000), x, h - 7 * d, yazi);
                c.drawLine(x, h - 4 * d, x, h, cizgi);
                float ara = x + a * pxSaniye / 2;
                if (s + a <= son) c.drawCircle(ara, h - 2 * d, 1.2f * d, cizgi);
            }
        }
    }

    /** 🎞️ Klibin kareleri, kartın genişliğince ve gerçek zamanlarına göre dizilir. */
    static final class FilmSeridi extends View {
        private final Paint boya = new Paint(Paint.FILTER_BITMAP_FLAG);
        private final Paint ayrac = new Paint();
        private Klip klip;
        private float pxSaniye = 1;
        private final Rect kaynak = new Rect();
        private final RectF hedef = new RectF();

        FilmSeridi(Context c) {
            super(c);
            ayrac.setColor(0x33000000);
        }

        void ayarla(Klip k, float pxSaniye) {
            this.klip = k;
            this.pxSaniye = pxSaniye;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            if (klip == null) return;
            List<Bitmap> kareler = klip.kareler;
            Bitmap tek = klip.kucukResim;
            if ((kareler == null || kareler.isEmpty()) && tek == null) return;
            int h = getHeight(), w = getWidth();
            Bitmap ornek = kareler != null && !kareler.isEmpty() ? kareler.get(0) : tek;
            float kareEn = Math.max(h * 0.5f, h * (float) ornek.getWidth() / Math.max(1, ornek.getHeight()));
            for (float x = 0; x < w; x += kareEn) {
                Bitmap b = tek;
                if (kareler != null && !kareler.isEmpty()) {
                    // karenin ortasındaki çıktı zamanı → kaynak zamanı → en yakın kare
                    long cikti = (long) ((x + kareEn / 2) / pxSaniye * 1000);
                    long kaynakMs = klip.basMs + klip.ciktidanKaynak(cikti);
                    int i = (int) (kaynakMs * kareler.size() / Math.max(1, klip.kaynakSureMs));
                    b = kareler.get(Math.max(0, Math.min(kareler.size() - 1, i)));
                }
                if (b == null || b.isRecycled()) continue;
                // ortadan kırp (CENTER_CROP)
                float oran = kareEn / h, bo = (float) b.getWidth() / b.getHeight();
                if (bo > oran) {
                    int kw = Math.round(b.getHeight() * oran);
                    kaynak.set((b.getWidth() - kw) / 2, 0, (b.getWidth() + kw) / 2, b.getHeight());
                } else {
                    int kh = Math.round(b.getWidth() / oran);
                    kaynak.set(0, (b.getHeight() - kh) / 2, b.getWidth(), (b.getHeight() + kh) / 2);
                }
                hedef.set(x, 0, x + kareEn, h);
                c.drawBitmap(b, kaynak, hedef, boya);
                c.drawRect(x + kareEn - 1, 0, x + kareEn, h, ayrac);
            }
        }
    }
}
