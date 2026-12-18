package tech.yildiz.boru.video;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.text.TextPaint;

/**
 * 🔤 Yazı ve çıkartmayı bir resme çizer: yazı tipi, kutu, kenar çizgisi ve gölge. Aynı resim hem
 * dışa aktarılan videoda hem basit önizlemede kullanılır, yani ekranda gördüğün videoda çıkar.
 */
final class YaziCizer {
    private YaziCizer() {}

    static Typeface yaziTipi(Katman y) {
        String aile = y.aile();
        boolean kalin = !aile.equals("cursive") && !aile.equals("casual") && !aile.equals("sans-serif-black");
        return Typeface.create(aile, kalin ? Typeface.BOLD : Typeface.NORMAL);
    }

    /** metin: gösterilecek kısım (daktilo için kesilmiş olabilir); piksel: yazı boyutu. */
    static Bitmap ciz(Katman y, String metin, float piksel) {
        return ciz(y, metin, piksel, -2);
    }

    /**
     * etkin: 🎤 karaoke'de konuşulan kelimenin sırası (-1: henüz başlamadı, -2: karaoke yok).
     * "vurgu"da yalnız o kelime, "dolum"da o ana kadar söylenenler vurgu rengindedir.
     */
    static Bitmap ciz(Katman y, String metin, float piksel, int etkin) {
        String[] satirlar = (metin == null || metin.isEmpty() ? " " : metin).split("\n", -1);
        TextPaint dolgu = new TextPaint(Paint.ANTI_ALIAS_FLAG);
        dolgu.setTextSize(Math.max(4f, piksel));
        dolgu.setTypeface(y.cikartmaMi() ? Typeface.DEFAULT : yaziTipi(y));
        Paint.FontMetrics fm = dolgu.getFontMetrics();
        float satirBoyu = fm.descent - fm.ascent;
        float enGenis = 0;
        for (String s : satirlar) enGenis = Math.max(enGenis, dolgu.measureText(s));

        boolean kutu = !y.cikartmaMi() && ("kutu".equals(y.stil) || "renkli".equals(y.stil));
        float yatay = kutu ? piksel * 0.38f : piksel * 0.08f;
        float dikey = kutu ? piksel * 0.16f : piksel * 0.04f;
        float kenarKalin = y.kenar != 0 ? Math.max(1.5f, piksel * 0.11f) : 0f;
        float golgePay = y.golge ? piksel * 0.22f : 0f;
        float pay = kenarKalin + golgePay;
        int w = (int) Math.ceil(enGenis + 2 * yatay + 2 * pay);
        int h = (int) Math.ceil(satirBoyu * satirlar.length + 2 * dikey + 2 * pay);
        Bitmap b = Bitmap.createBitmap(Math.max(2, w), Math.max(2, h), Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);

        int yaziRengi = y.renk;
        if (kutu) {
            Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
            if ("renkli".equals(y.stil)) {
                p.setColor(y.renk);
                yaziRengi = Disari.acikMi(y.renk) ? 0xFF111111 : Color.WHITE;
            } else {
                p.setColor(0x99000000);
            }
            if (y.golge) p.setShadowLayer(piksel * 0.18f, 0, piksel * 0.06f, 0x66000000);
            RectF r = new RectF(pay, pay, w - pay, h - pay);
            float yaricap = piksel * 0.22f;
            c.drawRoundRect(r, yaricap, yaricap, p);
        }
        dolgu.setColor(yaziRengi);
        if (y.golge && !kutu) dolgu.setShadowLayer(piksel * 0.16f, 0, piksel * 0.07f, 0xAA000000);
        TextPaint cizgi = null;
        if (kenarKalin > 0) {
            cizgi = new TextPaint(dolgu);
            cizgi.setStyle(Paint.Style.STROKE);
            cizgi.setStrokeJoin(Paint.Join.ROUND);
            cizgi.setStrokeWidth(kenarKalin * 2);
            cizgi.setColor(y.kenar);
            if (y.golge && !kutu) cizgi.setShadowLayer(piksel * 0.16f, 0, piksel * 0.07f, 0xAA000000);
            dolgu.clearShadowLayer();
        }
        float ust = pay + dikey - fm.ascent;
        boolean karaoke = etkin > -2 && ("vurgu".equals(y.karaoke) || "dolum".equals(y.karaoke));
        int vurgu = Karaoke.vurguRengi(yaziRengi);
        int sira = 0;
        float bosluk = dolgu.measureText(" ");
        for (int i = 0; i < satirlar.length; i++) {
            String s = satirlar[i];
            float x = (w - dolgu.measureText(s)) / 2f;
            float yy = ust + i * satirBoyu;
            if (!karaoke) {
                if (cizgi != null) c.drawText(s, x, yy, cizgi);
                c.drawText(s, x, yy, dolgu);
                continue;
            }
            // kelime kelime: her kelime kendi renginde
            for (String k : s.split(" ", -1)) {
                if (!k.isEmpty()) {
                    boolean renkli = "vurgu".equals(y.karaoke) ? sira == etkin : sira <= etkin;
                    dolgu.setColor(renkli ? vurgu : yaziRengi);
                    if (cizgi != null) c.drawText(k, x, yy, cizgi);
                    c.drawText(k, x, yy, dolgu);
                    sira++;
                }
                x += dolgu.measureText(k) + bosluk;
            }
        }
        dolgu.setColor(yaziRengi);
        return b;
    }
}
