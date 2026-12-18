package tech.yildiz.boru.video;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.graphics.Bitmap;
import android.net.Uri;

import org.json.JSONObject;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;

/** 0.6.0 mantığı: renk matrisi, ana kareler, kayıt, kadraj, müzik zarfı, yazı çizimi. */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = 35)
public class RenkVeAnaKareTest {
    private static final float E = 1e-4f;

    /** Sütun sıralı matrisi (r, g, b, 1) rengine uygular. */
    private static float[] uygula(float[] m, float r, float g, float b) {
        float[] v = {r, g, b, 1};
        float[] c = new float[3];
        for (int sat = 0; sat < 3; sat++) {
            float t = 0;
            for (int k = 0; k < 4; k++) t += m[k * 4 + sat] * v[k];
            c[sat] = t;
        }
        return c;
    }

    private static Klip klip() {
        return new Klip(Uri.parse("content://x/1"), 10_000, 1920, 1080, true, null);
    }

    @Test
    public void ayarsizMatrisBirimdir() {
        assertTrue(Renk.birimMi(Renk.matris("yok", 1f, new float[6])));
        assertTrue(Renk.birimMi(Renk.matris("sepya", 0f, new float[6])));   // yoğunluk 0
        assertTrue(Renk.efekt(Renk.birim()) == null);
    }

    @Test
    public void siyahBeyazGriYapar() {
        float[] c = uygula(Renk.matris("siyah_beyaz", 1f, null), 1f, 0f, 0f);
        assertEquals(c[0], c[1], E);
        assertEquals(c[1], c[2], E);
        assertEquals(0.2126f, c[0], E);
        // yarı yoğunlukta kırmızı hâlâ baskın
        float[] y = uygula(Renk.matris("siyah_beyaz", 0.5f, null), 1f, 0f, 0f);
        assertTrue(y[0] > y[1]);
    }

    @Test
    public void parlaklikVeNegatif() {
        float[] ayar = new float[6];
        ayar[0] = 1f;
        float[] c = uygula(Renk.matris("yok", 1f, ayar), 0.2f, 0.2f, 0.2f);
        assertEquals(0.5f, c[0], E);
        float[] n = uygula(Renk.matris("negatif", 1f, null), 0.25f, 0.5f, 1f);
        assertEquals(0.75f, n[0], E);
        assertEquals(0.5f, n[1], E);
        assertEquals(0f, n[2], E);
    }

    @Test
    public void androidMatrisiAyniSonucuVerir() {
        float[] ayar = {0.2f, 0.3f, -0.4f, 0.5f, 0.1f, 0f};
        float[] m = Renk.matris("sinema", 0.8f, ayar);
        float[] a = Renk.androidMatrisi(m).getArray();
        float r = 0.3f, g = 0.6f, b = 0.9f;
        float[] bek = uygula(m, r, g, b);
        for (int sat = 0; sat < 3; sat++) {
            float t = a[sat * 5] * r * 255 + a[sat * 5 + 1] * g * 255 + a[sat * 5 + 2] * b * 255 + a[sat * 5 + 4];
            assertEquals(bek[sat] * 255, t, 0.01f);
        }
    }

    @Test
    public void anaKarelerArasindaYumusakGecis() {
        Katman y = Katman.yazi("Merhaba", "alt");
        y.x = -0.5f;
        y.anaKareEkle(0);
        y.x = 0.5f;
        y.boyut = 2f;
        y.aci = 90f;
        y.anaKareEkle(1000);
        assertEquals(-0.5f, y.durum(-100)[0], E);
        assertEquals(0f, y.durum(500)[0], E);        // ortada tam yarı yol
        assertEquals(1.5f, y.durum(500)[2], E);
        assertEquals(45f, y.durum(500)[3], E);
        assertEquals(0.5f, y.durum(5000)[0], E);
        assertTrue(y.durum(250)[0] < -0.25f);        // başta yavaş (yumuşak eğri)
        // aynı ana yakın ekleme günceller, yenisini eklemez
        y.x = 0.2f;
        y.anaKareEkle(1050);
        assertEquals(2, y.anaKareler.size());
        assertTrue(y.animVar());
    }

    @Test
    public void katmanKayitGidipGelir() throws Exception {
        Katman y = Katman.yazi("Selam", "ust");
        y.yaziTipi = "el";
        y.kenar = 0xFF000000;
        y.golge = true;
        y.aci = -15f;
        y.anaKareEkle(0);
        y.x = 0.3f;
        y.anaKareEkle(800);
        Katman o = Katman.oku(new JSONObject(y.json().toString()));
        assertEquals("el", o.yaziTipi);
        assertEquals(0xFF000000, o.kenar);
        assertTrue(o.golge);
        assertEquals(-15f, o.aci, E);
        assertEquals(2, o.anaKareler.size());
        assertEquals(0.3f, o.durum(800)[0], E);
        assertEquals("cursive", o.aile());
    }

    @Test
    public void klipKayitVeKadraj() throws Exception {
        Klip k = klip();
        k.filtre = "altin";
        k.filtreGuc = 0.6f;
        k.ayar[1] = 0.25f;
        k.gecis = "donme";
        k.kadrajOlcek = 2f;
        k.kadrajX = 5f;          // sınır dışı: düzeltilir
        k.kadrajSinirla();
        assertEquals(1f, k.kadrajX, E);
        Klip o = klip();
        o.uygula(new JSONObject(k.json().toString()));
        assertEquals("altin", o.filtre);
        assertEquals(0.6f, o.filtreGuc, E);
        assertEquals(0.25f, o.ayar[1], E);
        assertEquals("donme", o.gecis);
        assertEquals(2f, o.kadrajOlcek, E);
        assertTrue(o.kadrajVar() && o.ayarVar());
        Klip kopya = k.kopya();
        kopya.ayar[1] = 0f;
        assertEquals(0.25f, k.ayar[1], E);   // kopya ayrı dizi
    }

    @Test
    public void gecisSecimiVeProjeKaydi() throws Exception {
        Proje p = new Proje();
        p.klipler.add(klip());
        p.klipler.add(klip());
        p.gecis = "kararma";
        assertEquals("kararma", p.gecisSonra(0));
        p.klipler.get(0).gecis = "kayma";
        assertEquals("kayma", p.gecisSonra(0));
        assertEquals("yok", p.gecisSonra(5));
        p.muzikGirisMs = 2000;
        p.kareHizi = 24;
        p.kisma = false;
        Proje o = new Proje();
        o.ayarlariOku(new JSONObject(p.json().toString()));
        assertEquals(2000, o.muzikGirisMs);
        assertEquals(24, o.kareHizi);
        assertTrue(!o.kisma);
        assertEquals(2000, p.kopya().muzikGirisMs);
    }

    @Test
    public void muzikZarfiYumusakVeKisma() {
        Proje p = new Proje();
        p.muzikGirisMs = 2000;
        p.muzikCikisMs = 1000;
        p.sesler.add(new SesKlibi(Uri.parse("content://x/k"), SesKlibi.KAYIT, "Kayıt", 5000, 2000));
        long toplam = 10_000_000;
        java.util.List<long[]> k = Disari.kismaAraliklari(p);
        assertEquals(0f, Disari.muzikZarfi(p, k, 0, toplam), E);
        assertEquals(0.5f, Disari.muzikZarfi(p, k, 1_000_000, toplam), E);
        assertEquals(1f, Disari.muzikZarfi(p, k, 3_000_000, toplam), E);
        assertEquals(Disari.KISMA_SEVIYESI, Disari.muzikZarfi(p, k, 6_000_000, toplam), E);
        assertEquals(0.5f, Disari.muzikZarfi(p, k, 9_500_000, toplam), E);
        p.kisma = false;
        assertEquals(1f, Disari.muzikZarfi(p, k, 6_000_000, toplam), E);
    }

    @Test
    public void yaziCizerKenarVeSatirlar() {
        Katman y = Katman.yazi("BÖRÜ", "alt");
        y.stil = "sade";
        Bitmap sade = YaziCizer.ciz(y, "BÖRÜ", 60f);
        y.kenar = 0xFF000000;
        y.golge = true;
        Bitmap kenarli = YaziCizer.ciz(y, "BÖRÜ", 60f);
        assertTrue(kenarli.getWidth() > sade.getWidth());
        Bitmap iki = YaziCizer.ciz(y, "BÖRÜ\nVideo", 60f);
        assertTrue(iki.getHeight() > kenarli.getHeight() * 1.5f);
    }

    @Test
    public void bitHiziMakul() {
        int b = AnaEkran.bitHizi(1080, 1920, 30, false);
        assertTrue(b > 4_000_000 && b < 9_000_000);
        assertEquals(2 * b, AnaEkran.bitHizi(1080, 1920, 30, true));
    }

    @Test
    public void ustKatmanJsonVeAnaKare() throws Exception {
        UstKatman u = new UstKatman(android.net.Uri.parse("content://x/1"), true, 1000, 1000, 5000, false, null);
        u.sekil = Golge.SEKIL_DAIRE;
        u.kenarRengi = 0xFFFFFFFF;
        u.perde = true;
        u.perdeRengi = 0xFF2F6BFF;
        u.perdeEsik = 0.3f;
        u.aci = 30;
        u.x = -0.5f; u.olcek = 0.3f;
        u.anaKareEkle(0);
        u.x = 0.5f; u.olcek = 0.6f;
        u.anaKareEkle(2000);
        float[] d = u.durum(1000);
        assertEquals(0f, d[0], E);
        assertEquals(0.45f, d[2], E);
        assertEquals(0.6f, u.enBuyukOlcek(), E);
        UstKatman k = new UstKatman(android.net.Uri.parse("content://x/1"), true, 1000, 1000, 5000, false, null);
        k.uygula(u.json());
        assertEquals(Golge.SEKIL_DAIRE, k.sekil);
        assertEquals(0xFFFFFFFF, k.kenarRengi);
        assertTrue(k.perde);
        assertEquals(0xFF2F6BFF, k.perdeRengi);
        assertEquals(0.3f, k.perdeEsik, E);
        assertEquals(30f, k.aci, E);
        assertEquals(2, k.anaKareler.size());
        assertEquals(0.45f, k.durum(1000)[2], E);
        assertTrue(k.golge() != null);
        UstKatman sade = new UstKatman(android.net.Uri.parse("content://x/2"), true, 100, 100, 5000, false, null);
        assertTrue(sade.golge() == null);
    }

    @Test
    public void perdeRenkFarki() {
        float[] yesil = Golge.cbcr(0xFF00B140);
        float[] mavi = Golge.cbcr(0xFF2F6BFF);
        float[] gri = Golge.cbcr(0xFF808080);
        assertTrue(yesil[0] < 0 && yesil[1] < 0);   // yeşil: iki fark da eksi
        assertTrue(mavi[0] > 0);                    // mavi: Cb artı
        assertEquals(0f, gri[0], 0.01f);            // gri: renksiz
        assertEquals(0f, gri[1], 0.01f);
    }

    @Test
    public void yumusatmaAdlari() {
        assertEquals("Yok", AnaEkran.yumusakAdi(0));
        assertEquals("0,5 sn", AnaEkran.yumusakAdi(500));
        assertEquals("2 sn", AnaEkran.yumusakAdi(2000));
        assertEquals(500, AnaEkran.yumusakMs("0,5 sn"));
        assertEquals(3000, AnaEkran.yumusakMs("3 sn"));
        assertEquals(0, AnaEkran.yumusakMs("Yok"));
    }

    @Test
    public void hazirYaziStilleri() throws Exception {
        assertTrue(Katman.HAZIR_STILLER.length >= 8);
        Katman y = Katman.yazi("Merhaba", "alt");
        Katman.Hazir neon = Katman.hazir("neon");
        neon.uygula(y);
        assertTrue(neon.uyar(y));
        Katman k = Katman.oku(y.json());
        assertEquals(y.yaziTipi, k.yaziTipi);
        assertEquals(y.kenar, k.kenar);
        for (Katman.Hazir h : Katman.HAZIR_STILLER) {
            Katman o = Katman.yazi("Aa", "alt");
            h.uygula(o);
            assertTrue(h.ad, YaziCizer.ciz(o, h.ad, 40f).getWidth() > 10);
        }
    }

    @Test
    public void onizlemeSekilliResim() {
        Bitmap k = Bitmap.createBitmap(40, 20, Bitmap.Config.ARGB_8888);
        k.eraseColor(0xFFFF0000);
        Bitmap daire = Onizleyici.sekilliResim(k, 100, 100, Golge.SEKIL_DAIRE, 0xFFFFFFFF);
        assertEquals(0, android.graphics.Color.alpha(daire.getPixel(2, 2)));          // köşe saydam
        assertEquals(0xFFFF0000, daire.getPixel(50, 50));                             // orta resim
        assertEquals(0xFFFFFFFF, daire.getPixel(50, 1));                              // kenar beyaz
        Bitmap kare = Onizleyici.sekilliResim(k, 100, 60, Golge.SEKIL_YOK, 0);
        assertEquals(0xFFFF0000, kare.getPixel(1, 1));
    }
}
