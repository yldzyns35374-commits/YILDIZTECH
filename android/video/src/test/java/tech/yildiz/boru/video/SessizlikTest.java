package tech.yildiz.boru.video;

import static org.junit.Assert.*;

import android.net.Uri;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35)
public class SessizlikTest {
    /** 10 ms'lik dilimler: konuşma (0.2) ve sessizlik (0.002) bölümleri. */
    private static float[] zarf(long[][] bolumler, long toplamMs) {
        float[] z = new float[(int) (toplamMs / 10)];
        Arrays.fill(z, 0.002f);
        java.util.Random r = new java.util.Random(3);
        for (long[] b : bolumler) for (int i = (int) (b[0] / 10); i < b[1] / 10; i++) z[i] = 0.15f + 0.1f * r.nextFloat();
        for (int i = 0; i < z.length; i++) z[i] *= 0.8f + 0.4f * r.nextFloat();
        return z;
    }

    @Test
    public void duraklamalarBulunurPayBirakilir() {
        // konuşma 0-2 sn, 1 sn duraklama, 3-5 sn, 0.3 sn kısa nefes, 5.3-7 sn, sonda 1 sn sessizlik
        float[] z = zarf(new long[][]{{0, 2000}, {3000, 5000}, {5300, 7000}}, 8000);
        List<long[]> s = Sessizlik.sessizler(z, 10, 600, 120);
        assertEquals(2, s.size());
        assertArrayEquals(new long[]{2120, 2880}, s.get(0));
        assertEquals(7120, s.get(1)[0]);
        assertEquals(8000, s.get(1)[1]);   // sondaki sessizlik sonuna kadar
        // sıkı düzeyde kısa nefes de kesilir
        assertEquals(3, Sessizlik.sessizler(z, 10, 250, 50).size());
    }

    @Test
    public void surekliSesteKesmez() {
        float[] z = new float[500];
        Arrays.fill(z, 0.1f);
        for (int i = 0; i < z.length; i += 7) z[i] = 0.06f;   // müzik gibi: düzey az değişiyor
        assertTrue(Sessizlik.sessizler(z, 10, 350, 70).isEmpty());
        assertTrue(Sessizlik.sessizler(new float[5], 10, 350, 70).isEmpty());
    }

    @Test
    public void korunanParcalar() {
        List<long[]> kes = new ArrayList<>();
        kes.add(new long[]{3000, 4000});
        kes.add(new long[]{1000, 2000});
        kes.add(new long[]{1500, 2100});        // çakışan
        kes.add(new long[]{4100, 4200});        // arada 100 ms'lik parça bırakmaz
        kes.add(new long[]{9800, 12000});       // klibin dışına taşan
        List<long[]> p = Sessizlik.korunanlar(500, 10000, kes);
        assertEquals(3, p.size());
        assertArrayEquals(new long[]{500, 1000}, p.get(0));
        assertArrayEquals(new long[]{2100, 3000}, p.get(1));
        assertArrayEquals(new long[]{4200, 9800}, p.get(2));
        assertEquals(500 + 900 + 5600, Sessizlik.toplam(p));
    }

    @Test
    public void dolguSozcukleri() {
        for (String d : new String[]{"ıı", "Iıı,", "eee", "hımm", "şey", "Şeyy", "hmm", "ehm"}) assertTrue(d, Sessizlik.dolguMu(d));
        for (String d : new String[]{"evet", "hayır", "bir", "şeyler", "merhaba", "ama"}) assertFalse(d, Sessizlik.dolguMu(d));
    }

    private static Klip klip() {
        Klip k = new Klip(Uri.parse("file:///v.mp4"), 20_000, 1920, 1080, true, null);
        k.basMs = 1000;
        k.sonMs = 11_000;
        return k;
    }

    @Test
    public void bolmeYazilariTasir() {
        Klip k = klip();
        k.sesGirisMs = 300;
        k.sesCikisMs = 400;
        k.gecis = "kararma";
        Katman baslik = Katman.yazi("BAŞLIK", "ust");       // tüm klip boyunca
        baslik.giris = "solma";
        k.katmanlar.add(baslik);
        Katman alt = Katman.yazi("selam ıı dostlar", "alt"); // karaoke: 1-3 sn (klip içi)
        alt.altyazi = true;
        alt.karaoke = "vurgu";
        alt.basMs = 1000;
        alt.bitMs = 3000;
        alt.kelimeler = new long[]{1000, 1500, 1600, 2100, 2200, 3000};
        k.katmanlar.add(alt);
        // dolgu kelimesi ("ıı": kaynak 2600-3100) kesilecekler arasında
        List<long[]> dolgu = Sessizlik.dolgular(k);
        assertEquals(1, dolgu.size());
        assertArrayEquals(new long[]{2600, 3100}, dolgu.get(0));
        List<long[]> parca = Sessizlik.korunanlar(k.basMs, k.sonMs, dolgu);
        List<Klip> y = Sessizlik.bol(k, parca);
        assertEquals(2, y.size());
        Klip a = y.get(0), b = y.get(1);
        assertEquals(1000, a.basMs);
        assertEquals(2600, a.sonMs);
        assertEquals(3100, b.basMs);
        assertEquals(300, a.sesGirisMs);
        assertEquals(0, a.sesCikisMs);
        assertEquals("yok", a.gecis);
        assertEquals(0, b.sesGirisMs);
        assertEquals("kararma", b.gecis);
        // başlık iki parçada da; giriş animasyonu yalnız ilkinde
        assertEquals("BAŞLIK", a.katmanlar.get(0).metin);
        assertEquals("solma", a.katmanlar.get(0).giris);
        assertEquals("yok", b.katmanlar.get(0).giris);
        // altyazı: "selam" ilk parçada, "dostlar" ikinci parçada, "ıı" yok
        Katman a2 = a.katmanlar.get(1), b2 = b.katmanlar.get(1);
        assertEquals("selam", a2.metin);
        assertArrayEquals(new long[]{1000, 1500}, a2.kelimeler);
        assertEquals("dostlar", b2.metin);
        assertArrayEquals(new long[]{100, 900}, b2.kelimeler);   // kaynak 3200-4000 → parça içi 100-900
        assertEquals(0, b2.basMs);
        assertEquals(900, b2.bitMs);
        assertEquals("vurgu", b2.karaoke);
    }
}
