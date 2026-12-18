package tech.yildiz.boru.video;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.net.Uri;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Random;

/** 🥁 Ritim: vuruş bulma, ritme göre kesme, mıknatıs. */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35)
public class RitimTest {

    /** bpm temposunda, ilk vuruşu ilkMs'de olan, gürültülü sentetik enerji zarfı. */
    private static float[] davul(int bpm, long ilkMs, long sureMs, long seed) {
        int n = (int) (sureMs / Ritim.ADIM_MS);
        float[] e = new float[n];
        Random r = new Random(seed);
        for (int i = 0; i < n; i++) e[i] = 0.05f + r.nextFloat() * 0.02f;
        double periyot = 60_000.0 / bpm;
        for (double t = ilkMs; t < sureMs; t += periyot) {
            int i = (int) Math.round(t / Ritim.ADIM_MS);
            for (int k = 0; k < 8 && i + k < n; k++) e[i + k] += (float) (0.6 * Math.exp(-k / 2.5));
        }
        return e;
    }

    @Test
    public void tempoVeVuruslarBulunur() {
        for (int bpm : new int[]{90, 120, 128, 150}) {
            Ritim.Sonuc s = Ritim.vuruslar(davul(bpm, 230, 30_000, bpm));
            assertTrue("bpm " + bpm + " → " + s.bpm, Math.abs(s.bpm - bpm) <= 3);
            double periyot = 60_000.0 / bpm;
            int iyi = 0;
            for (long v : s.vuruslar) {
                double faz = ((v - 230) % periyot + periyot) % periyot;
                if (Math.min(faz, periyot - faz) <= 30) iyi++;
            }
            assertTrue("isabet " + iyi + "/" + s.vuruslar.length, iyi >= s.vuruslar.length * 0.9);
            assertTrue(s.vuruslar.length >= 30_000 / periyot * 0.9);
        }
    }

    @Test
    public void kisaSesteVurusYok() {
        assertEquals(0, Ritim.vuruslar(new float[50]).vuruslar.length);
    }

    @Test
    public void toplayiciPcmdenEnerji() {
        Ritim.Toplayici t = new Ritim.Toplayici(1000, 0);   // 1 kHz, dilim = 10 örnek
        ByteBuffer b = ByteBuffer.allocate(2 * 2 * 40).order(ByteOrder.nativeOrder());
        for (int i = 0; i < 40; i++) {
            short v = (short) (i < 20 ? 0 : 16384);   // ikinci yarı 0,5 genlik
            b.putShort(v).putShort(v);                  // stereo
        }
        b.flip();
        t.ekle(b, 2, false, 0);
        float[] z = t.sonuc();
        assertEquals(4, z.length);
        assertEquals(0f, z[0], 1e-4);
        assertEquals(0.5f, z[3], 1e-3);
        assertEquals(40, t.sonMs());
    }

    private static Proje fotolu(int adet, long sureMs) {
        Proje p = new Proje();
        for (int i = 0; i < adet; i++) {
            Klip k = new Klip(Uri.parse("content://x/" + i), 0, 1080, 1920, false, null, true);
            k.sonMs = sureMs;
            p.klipler.add(k);
        }
        return p;
    }

    @Test
    public void ritmeGoreKesFotolar() {
        Proje p = fotolu(4, 3000);
        long[] v = new long[60];
        for (int i = 0; i < v.length; i++) v[i] = 250 + i * 500L;   // 120 BPM, ilk vuruş 250 ms
        int n = Ritim.ritmeGoreKes(p, v, 2, 400);
        assertTrue(n >= 1);   // zaten vuruşa denk gelen klip değişmez
        long t = 0;
        for (Klip k : p.klipler) {
            t += k.sureMs();
            assertEquals("bitiş " + t, 0, (t - 250) % 1000);   // her bitiş 2 vuruşluk ızgarada
        }
    }

    @Test
    public void ritmeGoreKesVideoKaynakSiniri() {
        Proje p = new Proje();
        Klip k = new Klip(Uri.parse("content://x/v"), 1800, 1080, 1920, true, null, false);   // 1,8 sn video
        p.klipler.add(k);
        long[] v = {500, 1000, 1500, 2000, 2500};
        Ritim.ritmeGoreKes(p, v, 1, 400);
        assertEquals(1500, k.sureMs());   // 2000'e uzayamaz: kaynak 1800
        k.hiz = 2f;                        // 2x: 1800 ms kaynak = 900 ms çıktı
        k.sonMs = 1800;
        Ritim.ritmeGoreKes(p, v, 1, 400);
        assertEquals(500, k.sureMs());
        assertEquals(1000, k.sonMs);
    }

    @Test
    public void videoVuruslariTekrarlanir() {
        Proje p = fotolu(1, 3000);
        p.muzik = Uri.parse("content://m/1");
        p.vurusKaynagi = p.muzik.toString();
        p.vuruslar = new long[]{1000, 1500, 2000, 2500, 3500};
        p.muzikBasMs = 1000;
        p.muzikBitisMs = 3000;   // 2 sn'lik bölüm tekrarlanır
        assertArrayEquals(new long[]{0, 500, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500},
                Ritim.videoVuruslari(p, 5000));
        p.vurusKaynagi = "content://m/baska";
        assertEquals(0, Ritim.videoVuruslari(p, 5000).length);
    }

    @Test
    public void miknatis() {
        long[] h = {0, 1000, 2000};
        assertEquals(1000, Ritim.miknatis(1060, h, 80));
        assertEquals(1100, Ritim.miknatis(1100, h, 80));
        assertEquals(2000, Ritim.miknatis(1960, h, 80));
    }

    @Test
    public void vuruslarKaydedilir() throws Exception {
        Proje p = fotolu(1, 3000);
        p.muzik = Uri.parse("content://m/1");
        p.vurusKaynagi = p.muzik.toString();
        p.vuruslar = new long[]{100, 600, 1100};
        p.bpm = 120;
        Proje q = new Proje();
        q.ayarlariOku(p.json());
        assertArrayEquals(p.vuruslar, q.vuruslar);
        assertEquals(120, q.bpm);
        assertEquals(3, Ritim.videoVuruslari(q, 5000).length);
        assertEquals(3, p.kopya().vuruslar.length);
    }
}
