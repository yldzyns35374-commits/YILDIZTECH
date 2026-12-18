package tech.yildiz.boru.video;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.net.Uri;

import androidx.media3.common.C;
import androidx.media3.common.audio.AudioProcessor;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** 🎤 Ses değiştirici: perdeler, süzgeçler, yankı ve Media3 işlemcisi. */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35)
public class SesDegistirTest {

    private static float[] sinus(double hz, int ornekHz, int n) {
        float[] x = new float[n];
        for (int i = 0; i < n; i++) x[i] = (float) (0.5 * Math.sin(2 * Math.PI * hz * i / ornekHz));
        return x;
    }

    private static float guc(SesDegistir.Dsp d, float[] x, int atla) {
        double t = 0;
        for (int i = 0; i < x.length; i++) {
            float y = d.ornek(x[i], 0);
            if (i >= atla) t += y * y;
        }
        return (float) Math.sqrt(t / (x.length - atla));
    }

    @Test
    public void perdeler() {
        assertEquals(1f, SesDegistir.perde("yok"), 0);
        assertTrue(SesDegistir.perde("kalin") < 1f && SesDegistir.perde("ince") > 1f);
        assertTrue(SesDegistir.perde("sincap") > SesDegistir.perde("ince"));
        assertEquals(SesDegistir.EFEKTLER.length, SesDegistir.ADLAR.length);
        assertEquals(0, SesDegistir.islemciler("yok").size());
        assertEquals(1, SesDegistir.islemciler("kalin").size());   // yalnız perde
        assertEquals(1, SesDegistir.islemciler("yanki").size());   // yalnız yankı
        assertEquals(2, SesDegistir.islemciler("robot").size());   // perde + robot
    }

    @Test
    public void telefonBantGecirir() {
        SesDegistir.Dsp t = SesDegistir.dsp("telefon");
        t.hazirla(44100, 1);
        float orta = guc(t, sinus(1000, 44100, 8820), 2000);
        t.hazirla(44100, 1);
        float bas = guc(t, sinus(80, 44100, 8820), 2000);
        t.hazirla(44100, 1);
        float tiz = guc(t, sinus(9000, 44100, 8820), 2000);
        assertTrue("orta " + orta + " bas " + bas, orta > bas * 4);
        assertTrue("orta " + orta + " tiz " + tiz, orta > tiz * 4);
    }

    @Test
    public void yankiGecikmeli() {
        SesDegistir.Dsp y = SesDegistir.dsp("yanki");
        y.hazirla(1000, 1);   // 1 kHz: gecikme 230 örnek
        float[] cikti = new float[600];
        for (int i = 0; i < 600; i++) cikti[i] = y.ornek(i == 0 ? 1f : 0f, 0);
        assertEquals(0.8f, cikti[0], 1e-4);
        assertEquals(0f, cikti[100], 1e-4);
        assertEquals(0.5f, cikti[230], 1e-4);
        assertEquals(0.5f * 0.42f, cikti[460], 1e-4);
    }

    @Test
    public void islemciPcmIsler() throws Exception {
        AudioProcessor p = SesDegistir.islemciler("yanki").get(0);
        AudioProcessor.AudioFormat f = new AudioProcessor.AudioFormat(1000, 2, C.ENCODING_PCM_16BIT);
        assertEquals(f.sampleRate, p.configure(f).sampleRate);
        p.flush();
        ByteBuffer b = ByteBuffer.allocateDirect(4 * 300).order(ByteOrder.nativeOrder());
        for (int i = 0; i < 300; i++) {
            short v = (short) (i == 0 ? 16384 : 0);
            b.putShort(v).putShort(v);
        }
        b.flip();
        p.queueInput(b);
        ByteBuffer o = p.getOutput().order(ByteOrder.nativeOrder());
        assertEquals(1200, o.remaining());
        short ilk = o.getShort(0);
        short yanki = o.getShort(230 * 4);
        assertEquals(Math.round(0.5f * 0.8f * 32767), ilk, 2);
        assertEquals(Math.round(0.5f * 0.5f * 32767), yanki, 2);
    }

    @Test
    public void sesEfektiKaydedilir() throws Exception {
        Klip k = new Klip(Uri.parse("content://x/v"), 5000, 1080, 1920, true, null, false);
        k.sesEfekti = "robot";
        Klip k2 = new Klip(Uri.parse("content://x/v"), 5000, 1080, 1920, true, null, false);
        k2.uygula(k.json());
        assertEquals("robot", k2.sesEfekti);
        assertEquals("robot", k.kopya().sesEfekti);
        SesKlibi s = new SesKlibi(Uri.parse("content://x/s"), SesKlibi.KAYIT, "a", 0, 1000);
        s.sesEfekti = "sincap";
        assertEquals("sincap", SesKlibi.oku(s.json()).sesEfekti);
        assertEquals("sincap", s.kopya().sesEfekti);
    }
}
