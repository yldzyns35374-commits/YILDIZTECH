package tech.yildiz.boru.video;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

import java.util.HashSet;
import java.util.Set;

/** 〰️ Ses dalgası, 🔁 sürekli çıkartma hareketi, ↔️ klip sıralama. */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35)
public class DalgaVeCikartmaTest {
    private static final float E = 1e-4f;

    @Test
    public void dalgaKucultulurVeOlceklenir() {
        float[] z = new float[20];   // 10 ms'lik 20 dilim → 40 ms'lik 5 çubuk
        z[1] = 0.25f;
        z[10] = 1f;
        float[] d = Dalga.kucult(z);
        assertEquals(5, d.length);
        assertEquals(0.5f, d[0], E);   // karekök sıkıştırma: 0,25 → 0,5
        assertEquals(1f, d[2], E);
        assertEquals(0f, d[4], E);
        assertEquals(1f, Dalga.tepe(d, 0, 100), E);
        assertEquals(0.5f, Dalga.tepe(d, 0, 39), E);
        assertEquals(0f, Dalga.tepe(new float[0], 0, 100), E);
    }

    @Test
    public void surekliHareket() throws Exception {
        Katman c = Katman.cikartma("❤️");
        assertEquals(0f, c.anim(500, 5000)[4], E);
        c.surekli = "donme";
        assertEquals(90f, c.anim(600, 5000)[4], 0.5f);   // 2,4 sn'de bir tur
        c.surekli = "nabiz";
        assertTrue(c.anim(200, 5000)[1] > 1.05f);
        c.surekli = "hoplama";
        assertTrue(c.anim(275, 5000)[2] > 0.04f);
        assertTrue(c.animVar());
        Katman k = Katman.oku(c.json());
        assertEquals("hoplama", k.surekli);
        assertEquals("hoplama", c.kopya().surekli);
    }

    @Test
    public void cikartmaGruplari() {
        Set<String> hepsi = new HashSet<>();
        for (String[] g : Katman.CIKARTMA_GRUPLARI) {
            assertTrue(g[0], g.length >= 12);
            for (int i = 1; i < g.length; i++) hepsi.add(g[i]);
        }
        assertTrue(hepsi.size() >= 150);
        for (String e : Katman.CIKARTMALAR) assertTrue(e, hepsi.contains(e));
        assertEquals(Katman.SUREKLILER.length, Katman.SUREKLI_ADLARI.length);
    }

    @Test
    public void klipSiralama() {
        long[] s = {1000, 2000, 1000, 3000};   // ortalar: 500, 2000, 3500, 5500
        assertEquals(0, AnaEkran.yeniSira(s, 2, 100));     // en başa
        assertEquals(1, AnaEkran.yeniSira(s, 0, 2500));    // 2. klibin ortasını geçti
        assertEquals(3, AnaEkran.yeniSira(s, 0, 9000));    // en sona
        assertEquals(2, AnaEkran.yeniSira(s, 2, 3400));    // yerinde kalır
    }
}
