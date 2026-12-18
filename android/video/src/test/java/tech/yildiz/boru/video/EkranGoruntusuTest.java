package tech.yildiz.boru.video;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Shader;
import android.net.Uri;
import android.view.View;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.Robolectric;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import org.robolectric.annotation.GraphicsMode;
import org.robolectric.shadows.ShadowLooper;

import java.io.File;
import java.io.FileOutputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Method;

/** Arayüzün ekran görüntüsünü üretir (cihaz/emülatör olmadan göz kontrolü için). */
@RunWith(RobolectricTestRunner.class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = 35, qualifiers = "w360dp-h800dp-port-xxhdpi")
public class EkranGoruntusuTest {

    static void kaydet(android.app.Activity a, String ad) throws Exception {
        ShadowLooper.idleMainLooper();
        ShadowLooper.idleMainLooper(300, java.util.concurrent.TimeUnit.MILLISECONDS);   // gecikmeli önizleme yenilemesi
        View kok = a.getWindow().getDecorView();
        int en = 1080, boy = 2400;
        kok.measure(View.MeasureSpec.makeMeasureSpec(en, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(boy, View.MeasureSpec.EXACTLY));
        kok.layout(0, 0, en, boy);
        Bitmap bmp = Bitmap.createBitmap(en, boy, Bitmap.Config.ARGB_8888);
        kok.draw(new Canvas(bmp));
        File d = new File(System.getProperty("ekranDizini", "build/ekran"));
        d.mkdirs();
        try (FileOutputStream o = new FileOutputStream(new File(d, ad + ".png"))) {
            bmp.compress(Bitmap.CompressFormat.PNG, 100, o);
        }
    }

    static Bitmap kare(int a, int b) {
        Bitmap bmp = Bitmap.createBitmap(160, 96, Bitmap.Config.ARGB_8888);
        Paint p = new Paint();
        p.setShader(new LinearGradient(0, 0, 160, 96, a, b, Shader.TileMode.CLAMP));
        new Canvas(bmp).drawRect(0, 0, 160, 96, p);
        return bmp;
    }

    static Object alan(Object o, String ad) throws Exception {
        Field f = o.getClass().getDeclaredField(ad);
        f.setAccessible(true);
        return f.get(o);
    }

    static void cagir(Object o, String ad, Class<?>[] t, Object... a) throws Exception {
        Method m = o.getClass().getDeclaredMethod(ad, t);
        m.setAccessible(true);
        m.invoke(o, a);
    }

    @Test
    public void bos() throws Exception {
        AnaEkran a = Robolectric.buildActivity(AnaEkran.class).setup().get();
        kaydet(a, "1-bos");
    }

    @Test
    public void dolu() throws Exception {
        AnaEkran a = Robolectric.buildActivity(AnaEkran.class).setup().get();
        Proje p = (Proje) alan(a, "proje");
        Klip k1 = new Klip(Uri.parse("content://x/1"), 8000, 1080, 1920, true, kare(0xFF1E3C72, 0xFFFF7E5F));
        Klip k2 = new Klip(Uri.parse("content://x/2"), 4500, 1080, 1920, true, kare(0xFF134E5E, 0xFF71B280));
        Klip k3 = new Klip(Uri.parse("content://x/3"), 12000, 1080, 1920, true, kare(0xFF41295A, 0xFF2F0743));
        k1.efekt = "yakinlas"; k2.filtre = "sepya";
        Katman y = Katman.yazi("Merhaba", "alt");
        y.renk = Katman.RENKLER[1];
        k1.katmanlar.add(y);
        k1.katmanlar.add(Katman.cikartma("🐺"));
        p.klipler.add(k1); p.klipler.add(k2); p.klipler.add(k3);
        p.gecis = "kararma";
        cagir(a, "sec", new Class<?>[]{int.class}, 0);
        cagir(a, "projeDegisti", new Class<?>[]{});
        kaydet(a, "2-dolu");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "efekt");
        kaydet(a, "3-efekt");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "filtre");
        kaydet(a, "4-filtre");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "gecis");
        kaydet(a, "5-gecis");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "yazi");
        kaydet(a, "6-yazi");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "cikartma");
        kaydet(a, "7-cikartma");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "ses");
        kaydet(a, "8-ses");
        p.muzik = Uri.parse("content://x/muzik.mp3");
        p.muzikAdi = "Yaz akşamı.mp3";
        p.muzikSureMs = 200_000;
        p.muzikBasMs = 42_000;
        p.muzikBitisMs = 66_000;
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "muzik");
        kaydet(a, "10-muzik");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "efekt");
        kaydet(a, "11-efekt");
        // 0.5.0: ses satırı, üst video, hız eğrisi, yazı zamanlaması, yeni araçlar
        SesKlibi kayit = new SesKlibi(Uri.parse("content://x/k.m4a"), SesKlibi.KAYIT, "Seslendirme 1", 1500, 4000);
        SesKlibi ding = new SesKlibi(Uri.parse("content://x/d.wav"), SesKlibi.EFEKT, "Ding", 9000, 1200);
        p.sesler.add(kayit);
        p.sesler.add(ding);
        UstKatman u = new UstKatman(Uri.parse("content://x/5"), true, 1080, 1080, 0, false, kare(0xFFEE0979, 0xFFFF6A00));
        u.konumMs = 3000;
        p.ustler.add(u);
        k3.hizEgri = "montaj";
        p.oran = "9:16";
        p.arkaPlan = "bulanik";
        cagir(a, "projeDegisti", new Class<?>[]{});
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "hiz");
        kaydet(a, "12-hiz-egrisi");
        cagir(a, "aracSecildi", new Class<?>[]{String.class}, "yazi");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "yazi");
        kaydet(a, "13-yazi-zaman");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "sesefekti");
        kaydet(a, "14-ses-efekti");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "kayit");
        kaydet(a, "15-seslendir");
        alan(a, "seciliUst");
        java.lang.reflect.Field f = AnaEkran.class.getDeclaredField("seciliUst");
        f.setAccessible(true);
        f.setInt(a, 0);
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "ust");
        kaydet(a, "16-ust-video");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "sablon");
        kaydet(a, "17-sablon");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "altyazi");
        kaydet(a, "18-altyazi");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "arka");
        kaydet(a, "19-arka-plan");
        // şablon uygulanmış hâli
        cagir(a, "sablonUygula", new Class<?>[]{Sablonlar.Sablon.class}, Sablonlar.bul("dogum_gunu"));
        cagir(a, "aracGoster", new Class<?>[]{String.class}, (Object) null);
        kaydet(a, "20-sablonlu");
        // 0.6.0: renk ayarı, kadraj, klip başına geçiş, yazı tipi/kenar/ana kare
        java.lang.reflect.Field sf = AnaEkran.class.getDeclaredField("secili");
        sf.setAccessible(true);
        sf.setInt(a, 0);
        Klip ilk = p.klipler.get(0);
        ilk.ayar[1] = 0.2f;
        ilk.ayar[2] = 0.3f;
        cagir(a, "projeDegisti", new Class<?>[]{});
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "ayarla");
        kaydet(a, "21-ayarla");
        ilk.kadrajOlcek = 1.5f;
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "kadraj");
        kaydet(a, "22-kadraj");
        java.lang.reflect.Field gf = AnaEkran.class.getDeclaredField("gecisSinir");
        gf.setAccessible(true);
        gf.setInt(a, 0);
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "gecis");
        kaydet(a, "23-gecis");
        Katman baslik = null;
        for (Katman x : ilk.katmanlar) if (!x.cikartmaMi()) baslik = x;
        java.lang.reflect.Field kf = AnaEkran.class.getDeclaredField("seciliKatman");
        kf.setAccessible(true);
        kf.setInt(a, ilk.katmanlar.indexOf(baslik));
        baslik.kenar = 0xFF000000;
        baslik.golge = true;
        baslik.yaziTipi = "kalin";
        baslik.aci = -8f;
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "yazi");
        kaydet(a, "24-yazi-tipi");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "muzik");
        kaydet(a, "25-muzik-yumusak");
        // 0.7.0: üst videoda şekil/kenar/yeşil perde, vinyet, ses yumuşatma
        u.sekil = Golge.SEKIL_DAIRE;
        u.kenarRengi = 0xFFFFFFFF;
        u.perde = true;
        u.aci = 10f;
        u.konumMs = 0;
        cagir(a, "projeDegisti", new Class<?>[]{});
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "ust");
        kaydet(a, "26-ust-sekil");
        ilk.ayar[Renk.AYARLAR.length - 1] = 0.6f;
        cagir(a, "projeDegisti", new Class<?>[]{});
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "ayarla");
        kaydet(a, "27-vinyet");
        java.lang.reflect.Field ssf = AnaEkran.class.getDeclaredField("seciliSes");
        ssf.setAccessible(true);
        ssf.setInt(a, 0);
        kayit.girisMs = 500;
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "sesklibi");
        kaydet(a, "28-ses-yumusak");
        // 0.8.0: ritim (vuruşlar çizelgede), ritme göre kes
        long[] vur = new long[160];
        for (int i = 0; i < vur.length; i++) vur[i] = 120 + i * 469L;   // ≈128 BPM
        p.vuruslar = vur;
        p.vurusKaynagi = p.muzik.toString();
        p.bpm = 128;
        cagir(a, "projeDegisti", new Class<?>[]{});
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "muzik");
        kaydet(a, "29-ritim");
        // 0.9.0: ses dalgası, kategorili ve hareketli çıkartmalar
        float[] dalga = new float[2000];
        for (int i = 0; i < dalga.length; i++) dalga[i] = (float) (0.35 + 0.3 * Math.abs(Math.sin(i / 7.0)) + 0.35 * ((i % 12) == 0 ? 1 : 0));
        Dalga.koy(p.muzik, dalga);
        Dalga.koy(kayit.uri, dalga);
        Katman kalp = Katman.cikartma("❤️");
        kalp.surekli = "nabiz";
        ilk.katmanlar.add(kalp);
        kf.setInt(a, ilk.katmanlar.size() - 1);
        java.lang.reflect.Field cg = AnaEkran.class.getDeclaredField("cikartmaGrubu");
        cg.setAccessible(true);
        cg.setInt(a, 2);
        cagir(a, "projeDegisti", new Class<?>[]{});
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "cikartma");
        kaydet(a, "30-cikartma");
        // 0.10.0: ses değiştirici, yazıyı seslendir
        kayit.sesEfekti = "robot";
        ssf.setInt(a, 0);
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "sesklibi");
        kaydet(a, "31-ses-degistir");
        java.lang.reflect.Field om = AnaEkran.class.getDeclaredField("okuMetni");
        om.setAccessible(true);
        om.set(a, "Merhaba arkadaşlar, bugün sizlere BÖRÜ Video'yu tanıtıyorum!");
        cagir(a, "aracGoster", new Class<?>[]{String.class}, "oku");
        kaydet(a, "32-oku");
        Taslaklar.kaydet(a, p);
        Proje p2 = new Proje();
        p2.klipler.add(new Klip(Uri.parse("content://x/4"), 0, 1080, 1350, false, kare(0xFFF7971E, 0xFFFFD200), true));
        p2.ad = "Doğum günü";
        Taslaklar.kaydet(a, p2);
        cagir(a, "yeniProje", new Class<?>[]{});
        kaydet(a, "9-projeler");
    }
}
