package tech.yildiz.boru.video;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;

import org.junit.Assume;
import org.junit.BeforeClass;
import org.junit.Test;

/**
 * Saf Java kişi ayırma ağı: çıktısı, aynı girişte TensorFlow Lite'ın (LiteRT) resmi çalıştırıcısının
 * çıktısıyla karşılaştırılır (referans: araclar/model_donustur.py ile aynı modelden üretildi).
 */
public class SinirTest {
    private static Sinir ag;

    @BeforeClass
    public static void yukle() throws Exception {
        try (InputStream in = new FileInputStream("src/main/assets/kisi_ayir.bnn")) {
            ag = Sinir.oku(in);
        }
    }

    /** Python tarafındaki formülün aynısı. */
    static float[] yapayGiris() {
        float[] g = new float[256 * 256 * 3];
        for (int y = 0; y < 256; y++)
            for (int x = 0; x < 256; x++)
                for (int c = 0; c < 3; c++)
                    g[(y * 256 + x) * 3 + c] = (float) (0.5 + 0.5 * Math.sin(0.045 * x + 1.3 * c) * Math.cos(0.031 * y - 0.7 * c));
        return g;
    }

    private static float[] okuF32(File f) throws Exception {
        ByteBuffer b = ByteBuffer.wrap(Files.readAllBytes(f.toPath())).order(ByteOrder.LITTLE_ENDIAN);
        float[] v = new float[b.remaining() / 4];
        b.asFloatBuffer().get(v);
        return v;
    }

    @Test
    public void sekiller() {
        assertArrayEquals(new int[]{1, 256, 256, 3}, ag.sekil(ag.giris));
        assertArrayEquals(new int[]{1, 256, 256, 1}, ag.sekil(ag.cikis));
    }

    @Test
    public void yarimDuyarlik() {
        assertEquals(1f, Sinir.yarim(0x3C00), 0);
        assertEquals(-2f, Sinir.yarim(0xC000), 0);
        assertEquals(65504f, Sinir.yarim(0x7BFF), 0);
        assertEquals(5.9604645e-8f, Sinir.yarim(0x0001), 1e-12);
    }

    @Test
    public void tfliteIleAyniSonuc() throws Exception {
        float[] ref = okuF32(new File("src/test/resources/kisi_ayir_ref.bin"));  // 64×64, her 4. piksel
        long t0 = System.nanoTime();
        float[] m = ag.calistir(yapayGiris());
        long ms = (System.nanoTime() - t0) / 1_000_000;
        double enBuyuk = 0;
        for (int y = 0; y < 64; y++)
            for (int x = 0; x < 64; x++)
                enBuyuk = Math.max(enBuyuk, Math.abs(m[(y * 4) * 256 + x * 4] - ref[y * 64 + x]));
        System.out.printf("kişi ayırma: en büyük fark=%.2e, süre=%d ms%n", enBuyuk, ms);
        assertTrue("TFLite ile fark çok büyük: " + enBuyuk, enBuyuk < 2e-3);
    }

    /** Yerel kontrol: geliştirici bilgisayarında gerçek bir portre varsa onu da karşılaştırır. */
    @Test
    public void portre() throws Exception {
        String dizin = System.getProperty("boru.portre", System.getenv("BORU_PORTRE"));
        Assume.assumeTrue(dizin != null && new File(dizin, "portre_giris.bin").exists());
        float[] ref = okuF32(new File(dizin, "portre_ref.bin"));
        float[] m = ag.calistir(okuF32(new File(dizin, "portre_giris.bin")));
        double enBuyuk = 0;
        int ayni = 0;
        for (int i = 0; i < ref.length; i++) {
            enBuyuk = Math.max(enBuyuk, Math.abs(m[i] - ref[i]));
            if ((m[i] > 0.5f) == (ref[i] > 0.5f)) ayni++;
        }
        System.out.printf("portre: en büyük fark=%.2e, aynı karar=%.4f%n", enBuyuk, ayni / (double) ref.length);
        assertTrue(enBuyuk < 5e-3);
    }
}
