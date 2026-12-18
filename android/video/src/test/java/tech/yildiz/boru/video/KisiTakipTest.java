package tech.yildiz.boru.video;

import static org.junit.Assert.*;

import org.junit.Test;

public class KisiTakipTest {
    private static float[] kutuMaskesi(int n, int x0, int y0, int x1, int y1) {
        float[] m = new float[n * n];
        for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) m[y * n + x] = 1f;
        return m;
    }

    @Test
    public void merkezSagdakiKisiyiBulur() {
        float[] m = kutuMaskesi(256, 180, 64, 240, 256);   // sağda, tepesi 64'te
        float[] c = KisiTakip.merkez(m, 256);
        assertNotNull(c);
        assertEquals((210f / 256) * 2 - 1, c[0], 0.01f);
        // dikey: tepe (64) ile merkez (160) arasının ortası = 112 → yukarı pozitif
        assertEquals(1 - (112.5f / 256) * 2, c[1], 0.02f);
    }

    @Test
    public void kisiYoksaNull() {
        assertNull(KisiTakip.merkez(new float[256 * 256], 256));
        assertNull(KisiTakip.merkez(kutuMaskesi(256, 0, 0, 5, 5), 256));
    }

    @Test
    public void yolBosluklariDoldururVeYumusatir() {
        long[] t = KisiTakip.ornekZamanlari(0, 4000);
        float[][] o = new float[t.length][];
        for (int i = 0; i < t.length; i++) {
            if (i % 5 == 3) continue;                                // ara ara kişi kaybolur
            float hedef = t[i] < 2000 ? -0.6f : 0.6f;                // 2. saniyede sola → sağa
            float gurultu = (i % 2 == 0 ? 0.05f : -0.05f);             // kıpırtı
            o[i] = new float[]{hedef + gurultu, 0.2f, 0.1f};
        }
        float[] yol = KisiTakip.yol(t, o);
        assertNotNull(yol);
        assertEquals(t.length * 3, yol.length);
        float enBuyukAdim = 0;
        for (int i = 1; i < t.length; i++) {
            float adim = Math.abs(yol[i * 3 + 1] - yol[i * 3 - 2]);
            float sn = (yol[i * 3] - yol[i * 3 - 3]) / 1000f;
            enBuyukAdim = Math.max(enBuyukAdim, adim / sn);
        }
        assertTrue("hız sınırı: " + enBuyukAdim, enBuyukAdim <= KisiTakip.EN_HIZLI + 1e-3f);
        assertEquals(-0.6f, KisiTakip.konum(yol, 300)[0], 0.12f);
        assertEquals(0.6f, KisiTakip.konum(yol, 3900)[0], 0.12f);
        assertEquals(0.2f, KisiTakip.konum(yol, 1000)[1], 1e-3f);
        // kıpırtı süzülür: sabit bölümde komşu noktalar arası fark küçük
        assertTrue(Math.abs(KisiTakip.konum(yol, 800)[0] - KisiTakip.konum(yol, 1000)[0]) < 0.03f);
    }

    @Test
    public void hicKisiYoksaYolYok() {
        long[] t = {0, 200, 400};
        assertNull(KisiTakip.yol(t, new float[3][]));
    }

    @Test
    public void konumAraDegerVeUclar() {
        float[] yol = {1000, -1, 0, 2000, 1, 0.5f};
        assertArrayEquals(new float[]{-1, 0}, KisiTakip.konum(yol, 0), 1e-6f);
        assertArrayEquals(new float[]{0, 0.25f}, KisiTakip.konum(yol, 1500), 1e-6f);
        assertArrayEquals(new float[]{1, 0.5f}, KisiTakip.konum(yol, 9000), 1e-6f);
    }

    @Test
    public void kaydirmaKisiyiOrtayaGetirirVeTasmaz() {
        // yatay 16:9 video, 9:16 çıktı: sığdırınca yatayda tam, dikeyde 0.316
        float[] pay = KisiTakip.sigdirmaPayi(1920, 1080, 1080, 1920);
        assertEquals(1f, pay[0], 1e-6f);
        assertEquals(0.316f, pay[1], 0.001f);
        float o = 3f;
        float[] p = KisiTakip.kaydirma(0.3f, 0f, o, pay[0], pay[1], false, false);
        assertEquals(-0.9f, p[0], 1e-5f);                 // kişi (0.3·3 = 0.9) ortaya gelir
        assertEquals(0f, o * 0.3f * pay[0] + p[0], 1e-5f);
        // kenardaki kişi: çerçeve dışına taşmaz (pay = 3·1 − 1 = 2)
        assertEquals(-2f, KisiTakip.kaydirma(0.95f, 0, o, pay[0], pay[1], false, false)[0], 1e-5f);
        // dikeyde doldurmuyor (3·0.316 < 1): kaydırma yok
        assertEquals(0f, KisiTakip.kaydirma(0, 0.8f, o, pay[0], pay[1], false, false)[1], 1e-6f);
        // aynalanmış klipte yön ters
        assertEquals(0.9f, KisiTakip.kaydirma(0.3f, 0, o, pay[0], pay[1], true, false)[0], 1e-5f);
    }

    @Test
    public void ornekZamanlariSinirli() {
        long[] t = KisiTakip.ornekZamanlari(1000, 1000 + 10 * 60_000);
        assertEquals(300, t.length);
        assertEquals(1000, t[0]);
        assertEquals(601_000, t[t.length - 1]);
        assertEquals(2, KisiTakip.ornekZamanlari(0, 50).length);
    }
}
