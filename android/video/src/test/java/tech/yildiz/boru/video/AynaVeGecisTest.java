package tech.yildiz.boru.video;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import android.net.Uri;

import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

/** 0.11.0: aynala / baş aşağı, renk geçişi (renk ana karesi), üst videoda tam ekran geçişi. */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35)
public class AynaVeGecisTest {
    private static final float E = 1e-4f;

    private static Klip klip() {
        return new Klip(Uri.parse("content://x/1"), 10_000, 1920, 1080, true, null);
    }

    @Test
    public void aynaKaydedilirVeKopyalanir() throws Exception {
        Klip k = klip();
        assertFalse(k.aynaVar());
        assertNull(Disari.ayna(k));
        k.aynaYatay = true;
        assertTrue(k.aynaVar());
        assertNotNull(Disari.ayna(k));
        Klip o = klip();
        o.uygula(new JSONObject(k.json().toString()));
        assertTrue(o.aynaYatay);
        assertFalse(o.aynaDikey);
        assertTrue(k.kopya().aynaYatay);
    }

    @Test
    public void renkGecisiAraDegerVerir() throws Exception {
        Klip k = klip();
        assertFalse(k.renkGecisiVar());
        k.ayarSon = k.ayar.clone();
        assertFalse(k.renkGecisiVar());         // aynı değerler: geçiş yok
        k.ayar[2] = -1f;                        // doygunluk: siyah beyazdan
        k.ayarSon[2] = 0.5f;                    // renkliye
        assertTrue(k.renkGecisiVar());
        assertEquals(-1f, k.ayarAni(0f)[2], E);
        assertEquals(-0.25f, k.ayarAni(0.5f)[2], E);
        assertEquals(0.5f, k.ayarAni(2f)[2], E);  // sınırlanır
        // başta ve sonda matrisler farklı
        assertFalse(java.util.Arrays.equals(k.renkMatrisi(0f), k.renkMatrisi(1f)));
        Klip o = klip();
        o.uygula(new JSONObject(k.json().toString()));
        assertNotNull(o.ayarSon);
        assertEquals(0.5f, o.ayarSon[2], E);
        Klip c = k.kopya();
        c.ayarSon[2] = 0f;
        assertEquals(0.5f, k.ayarSon[2], E);    // derin kopya
    }

    @Test
    public void vinyetGecisteSabitKalir() {
        Klip k = klip();
        int v = Renk.AYARLAR.length - 1;
        k.ayar[v] = 0.3f;
        k.ayarSon = k.ayar.clone();
        k.ayarSon[v] = 0.9f;
        assertFalse(k.renkGecisiVar());
        assertEquals(0.3f, k.ayarAni(1f)[v], E);
    }

    @Test
    public void gurultuKaydedilirVeKopyalanir() throws Exception {
        Klip k = klip();
        k.gurultu = "guclu";
        Klip o = klip();
        o.uygula(new JSONObject(k.json().toString()));
        assertEquals("guclu", o.gurultu);
        assertEquals("guclu", k.kopya().gurultu);
        assertEquals(1, Disari.sesZinciri(o.gurultu, "yok", new java.util.ArrayList<>()).size());
        assertEquals(0, Disari.sesZinciri("yok", "yok", new java.util.ArrayList<>()).size());
        SesKlibi s = SesKlibi.oku(new JSONObject("{\"uri\":\"content://x/3\",\"gurultu\":\"hafif\"}"));
        assertEquals("hafif", s.gurultu);
    }

    @Test
    public void tamEkranaBuyuVeKucul() {
        UstKatman u = new UstKatman(Uri.parse("content://x/2"), false, 1280, 720, 5000, true, null);
        u.x = 0.5f;
        u.y = -0.4f;
        u.olcek = 0.35f;
        UstKatman.tamEkranGecisi(u, 1000, 600, true);
        assertArrayEquals(new float[]{0.5f, -0.4f, 0.35f, 0f}, u.durum(500), E);
        assertArrayEquals(new float[]{0f, 0f, 1f, 0f}, u.durum(1600), E);
        float[] orta = u.durum(1300);
        assertTrue(orta[2] > 0.35f && orta[2] < 1f);
        UstKatman.tamEkranGecisi(u, 0, 400, false);
        assertArrayEquals(new float[]{0f, 0f, 1f, 0f}, u.durum(0), E);
        assertArrayEquals(new float[]{0.5f, -0.4f, 0.35f, 0f}, u.durum(400), E);
    }
}
