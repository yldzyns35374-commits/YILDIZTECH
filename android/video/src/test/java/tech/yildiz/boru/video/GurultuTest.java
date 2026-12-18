package tech.yildiz.boru.video;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;
import static tech.yildiz.boru.video.GurultuTestYardim.G;
import static tech.yildiz.boru.video.GurultuTestYardim.HZ;
import static tech.yildiz.boru.video.GurultuTestYardim.db;
import static tech.yildiz.boru.video.GurultuTestYardim.rms;

import java.util.Random;

import org.junit.Test;

/** 0.12.0: spektral gürültü azaltma. Saf JVM testi; konuşmaya benzer heceler + beyaz gürültü. */
public class GurultuTest {

    @Test
    public void fftGeriDonusumuAsliniVerir() {
        Random r = new Random(1);
        float[] re = new float[512], im = new float[512], asil = new float[512];
        for (int i = 0; i < 512; i++) asil[i] = re[i] = (float) r.nextGaussian();
        Gurultu.Azaltici.fft(re, im, false);
        Gurultu.Azaltici.fft(re, im, true);
        for (int i = 0; i < 512; i++) assertEquals(asil[i], re[i], 1e-4);
    }

    @Test
    public void gurultuKisilirSesKorunur() {
        for (boolean guclu : new boolean[]{false, true}) {
            for (long tohum : new long[]{7, 11}) {
                float[][] o = GurultuTestYardim.ornek(tohum);
                float[] karisim = new float[o[0].length];
                for (int i = 0; i < karisim.length; i++) karisim[i] = o[0][i] + o[1][i];
                float[] y = GurultuTestYardim.isle(new Gurultu.Azaltici(guclu), karisim);
                double[] d = GurultuTestYardim.olcumler(o[0], karisim, y);
                System.out.printf("güçlü=%s gürültü=%.1f ara=%.1f sesSNR=%.1f (giriş %.1f) ses düzeyi=%.2f dB%n",
                        guclu, d[0], d[1], d[2], d[3], d[4]);
                assertTrue("yalnız gürültü kısılmadı: " + d[0], d[0] > (guclu ? 12 : 7.5));
                assertTrue("hece arası kısılmadı: " + d[1], d[1] > (guclu ? 13 : 8.5));
                assertTrue("ses temizlenmedi: " + d[2] + " <= " + d[3], d[2] > d[3] + 1.5);
                assertTrue("ses düzeyi değişti: " + d[4], Math.abs(d[4]) < 1.5);
            }
        }
    }

    @Test
    public void sessizlikteSessizKalir() {
        float[] y = GurultuTestYardim.isle(new Gurultu.Azaltici(true), new float[HZ]);
        assertTrue(rms(y, 0, HZ) < 1e-6);
    }

    @Test
    public void temizSesNeredeyseAynenGecer() {
        float[] ton = GurultuTestYardim.ornek(3)[0];
        float[] y = GurultuTestYardim.isle(new Gurultu.Azaltici(false), ton);
        float[] ref = GurultuTestYardim.hp(ton);
        double hata = 0, guc = 0;
        for (int i = HZ + HZ / 2; i < 3 * HZ - G; i++) {
            hata += Math.pow(y[i + G] - ref[i], 2);
            guc += ref[i] * ref[i];
        }
        double snr = 10 * Math.log10(guc / hata);
        System.out.printf("temiz ses SNR=%.1f dB%n", snr);
        assertTrue("temiz ses bozuldu: " + snr, snr > 25);
        assertTrue(Math.abs(db(rms(y, HZ + G, 3 * HZ), rms(ref, HZ, 3 * HZ - G))) < 0.5);
    }

    @Test
    public void duzeyler() {
        assertTrue(Gurultu.etkisiz(null));
        assertTrue(Gurultu.etkisiz("yok"));
        assertTrue(Gurultu.etkisiz("abc"));
        assertTrue(Gurultu.islemciler("yok").isEmpty());
        assertEquals(1, Gurultu.islemciler("hafif").size());
        assertEquals(1, Gurultu.islemciler("guclu").size());
    }
}
