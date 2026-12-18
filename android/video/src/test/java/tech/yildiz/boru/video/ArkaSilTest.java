package tech.yildiz.boru.video;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;

import java.io.FileInputStream;
import java.io.InputStream;

import org.json.JSONObject;
import org.junit.BeforeClass;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;

/** 0.13.0: arka plan silme (kişi ayırma) — model alanları, maske hazırlığı, önizleme birleştirmesi. */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = 35)
public class ArkaSilTest {
    private static Sinir ag;

    @BeforeClass
    public static void yukle() throws Exception {
        try (InputStream in = new FileInputStream("src/main/assets/kisi_ayir.bnn")) {
            ag = Sinir.oku(in);
        }
    }

    private static byte[] rgba(float[] giris, boolean alttanUste) {
        byte[] b = new byte[256 * 256 * 4];
        for (int y = 0; y < 256; y++) {
            int sy = alttanUste ? 255 - y : y;
            for (int x = 0; x < 256; x++) {
                for (int c = 0; c < 3; c++) b[(sy * 256 + x) * 4 + c] = (byte) Math.round(giris[(y * 256 + x) * 3 + c] * 255);
                b[(sy * 256 + x) * 4 + 3] = (byte) 0xFF;
            }
        }
        return b;
    }

    @Test
    public void klipVeUstKaydedilir() throws Exception {
        Klip k = new Klip(Uri.parse("content://x/1"), 10_000, 1080, 1920, true, null);
        k.arkaSil = "resim";
        k.arkaResim = "content://x/arka.jpg";
        Klip o = new Klip(Uri.parse("content://x/1"), 10_000, 1080, 1920, true, null);
        o.uygula(new JSONObject(k.json().toString()));
        assertEquals("resim", o.arkaSil);
        assertEquals("content://x/arka.jpg", o.arkaResim);
        assertEquals("resim", k.kopya().arkaSil);

        UstKatman u = new UstKatman(Uri.parse("content://x/2"), false, 720, 1280, 5000, true, null);
        u.arkaSil = "saydam";
        UstKatman v = new UstKatman(Uri.parse("content://x/2"), false, 720, 1280, 5000, true, null);
        v.uygula(new JSONObject(u.json().toString()));
        assertEquals("saydam", v.arkaSil);
        assertEquals("saydam", u.kopya().arkaSil);
    }

    @Test
    public void efektSecimi() {
        assertNull(ArkaSil.yap("yok", null));
        assertNull(ArkaSil.yap("bilinmeyen", null));
        ArkaSil a = ArkaSil.yap("resim", "content://x/a.jpg");
        assertNotNull(a);
        assertEquals(Uri.parse("content://x/a.jpg"), a.resim);
        assertNull(ArkaSil.yap("bulanik", "").resim);
        assertEquals(3f, ArkaSil.kod("saydam", false), 0);
        assertEquals(2f, ArkaSil.kod("resim", true), 0);
        assertEquals(1f, ArkaSil.kod("resim", false), 0);   // fotoğraf açılamazsa bulanık
        assertEquals(0f, ArkaSil.kod("yesil", false), 0);
        assertEquals(0xFF00B140, KisiAyirici.renk("yesil"));
        assertEquals(KisiAyirici.TURLER.length, KisiAyirici.ADLAR.length);
    }

    @Test
    public void maskeHazirligiAgaBirebirGider() {
        float[] g = SinirTest.yapayGiris();
        // 0..255'e yuvarlanmış giriş: ağın doğrudan çıktısıyla karşılaştırmak için aynısını ver
        float[] yuvarlak = new float[g.length];
        for (int i = 0; i < g.length; i++) yuvarlak[i] = Math.round(g[i] * 255) / 255f;
        float[] dogrudan = ag.calistir(yuvarlak).clone();
        KisiAyirici a = new KisiAyirici(ag);
        assertArrayEquals(dogrudan, a.maske(rgba(g, false), 256, 256, false, false), 1e-6f);
        // glReadPixels gibi alttan üste gelen veri çevrilir
        assertArrayEquals(dogrudan, a.maske(rgba(g, true), 256, 256, true, false), 1e-6f);
    }

    @Test
    public void zamanlaYumusatma() {
        KisiAyirici a = new KisiAyirici(ag);
        float[] g = SinirTest.yapayGiris();
        float[] ilk = a.maske(rgba(g, false), 256, 256, false, false);
        float[] ikinci = a.maske(rgba(g, false), 256, 256, false, true);
        assertArrayEquals(ilk, ikinci, 1e-5f);   // aynı kare: yumuşatma değeri değiştirmez
    }

    @Test
    public void gorunurlukKenarYumusak() {
        assertEquals(0f, KisiAyirici.gorunurluk(0.1f), 0);
        assertEquals(0.5f, KisiAyirici.gorunurluk(0.5f), 1e-6);
        assertEquals(1f, KisiAyirici.gorunurluk(0.9f), 0);
    }

    @Test
    public void birlestirmeArkaPlaniDegistirir() {
        // sol yarı "kişi" (maske 1), sağ yarı arka plan (maske 0)
        float[] m = new float[256 * 256];
        for (int y = 0; y < 256; y++) for (int x = 0; x < 128; x++) m[y * 256 + x] = 1f;
        Bitmap kare = Bitmap.createBitmap(100, 60, Bitmap.Config.ARGB_8888);
        kare.eraseColor(Color.rgb(200, 30, 40));
        Bitmap b = KisiAyirici.birlestir(kare, m, "beyaz", null);
        assertEquals(Color.rgb(200, 30, 40), b.getPixel(10, 30));   // kişi aynen kalır
        assertEquals(Color.WHITE, b.getPixel(90, 30));              // arka plan beyaz
        Bitmap s = KisiAyirici.birlestir(kare, m, "saydam", null);  // önizlemede dama tahtası
        int p = s.getPixel(90, 30);
        assertTrue(p == 0xFF3A3A3A || p == 0xFF5A5A5A);
        Bitmap r = Bitmap.createBitmap(10, 10, Bitmap.Config.ARGB_8888);
        r.eraseColor(Color.BLUE);
        assertEquals(Color.BLUE, KisiAyirici.birlestir(kare, m, "resim", r).getPixel(95, 5));
        assertEquals(100, KisiAyirici.kapla(r, 100, 60).getWidth());
        assertEquals(60, KisiAyirici.kapla(r, 100, 60).getHeight());
    }

    @Test
    public void hizOlcumu() {
        KisiAyirici a = new KisiAyirici(ag);
        byte[] g = rgba(SinirTest.yapayGiris(), false);
        a.maske(g, 256, 256, false, false);   // ısınma
        long t0 = System.nanoTime();
        for (int i = 0; i < 5; i++) a.maske(g, 256, 256, false, false);
        System.out.printf("maske: %d ms/kare%n", (System.nanoTime() - t0) / 5_000_000);
    }
}
