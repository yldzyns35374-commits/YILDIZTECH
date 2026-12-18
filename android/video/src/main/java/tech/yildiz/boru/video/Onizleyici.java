package tech.yildiz.boru.video;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.RenderEffect;
import android.graphics.Shader;
import android.os.Build;
import android.graphics.Outline;
import android.media.MediaPlayer;
import android.media.PlaybackParams;
import android.net.Uri;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.SurfaceView;
import android.view.View;
import android.view.ViewOutlineProvider;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.VideoView;

import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.transformer.CompositionPlayer;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

/**
 * Önizleme. Gelişmiş modda tüm proje (efekt, filtre, yazı, müzik dahil) Media3 CompositionPlayer
 * ile canlı oynatılır. Telefon bunu desteklemezse basit moda geçilir: klipler (video ve
 * fotoğraf) sırayla oynatılır, müzik seçilen bölümüyle birlikte çalar; efekt ve filtreler
 * yalnızca dışa aktarılan videoda görünür.
 */
final class Onizleyici {
    interface Dinleyici {
        void oynamaDegisti(boolean oynuyor);
        void basitModaGecildi(String neden);
        void katmanlarOnizlenemedi();
    }

    private static final String ETIKET = "BORU_VIDEO";
    private final Activity etkinlik;
    private final FrameLayout kutu;
    private final Dinleyici dinleyici;
    private Proje proje;
    private int secili = -1;

    // gelişmiş
    private SurfaceView yuzey;
    private CompositionPlayer oyuncu;
    private boolean hazir;
    private boolean katmansiz;              // bulanık arka / resim içinde resim canlı önizlenemedi
    private boolean sonKatmanli;
    private boolean sessizMod;              // seslendirme kaydı sırasında önizleme sessiz

    // basit
    private boolean basit;
    private String basitNeden;
    private VideoView video;
    private ImageView foto;
    private MediaPlayer videoSesi;          // VideoView'in oynatıcısı (ses seviyesi, hız)
    private boolean videoHazir;
    private Uri videoUri, fotoUri;
    private long bekleyenKonumMs = -1;      // video hazır olunca gidilecek kaynak zamanı
    private int calan = -1;                 // basit modda yüklü klip
    private long konum;                     // basit modda proje zamanı (ms)
    private long sonTik;
    private boolean basitOynuyor;
    private MediaPlayer muzik;
    private Uri muzikUri;
    private boolean muzikHazir;
    private ImageView arka;                 // bulanık arka plan (klibin küçük resmi)
    private FrameLayout ustKutu;            // resim içinde resim (küçük resim olarak)
    private View vinyetGorunum;             // basit önizlemede vinyet (radyal geçiş)
    private float sonVinyet = 0f;
    private final Map<SesKlibi, MediaPlayer> sesCalarlar = new HashMap<>();
    private final Map<SesKlibi, Boolean> sesHazir = new HashMap<>();

    Onizleyici(Activity etkinlik, FrameLayout kutu, Dinleyici dinleyici) {
        this.etkinlik = etkinlik;
        this.kutu = kutu;
        this.dinleyici = dinleyici;
        try {
            gelismisKur();
        } catch (Throwable t) {
            Log.w(ETIKET, "gelişmiş önizleme kurulamadı", t);
            basitKur("Bu telefonda canlı önizleme açılamadı: " + neden(t));
        }
    }

    boolean basitMi() { return basit; }

    /** Basit önizlemeye neden geçildiği (kullanıcı rozete dokununca gösterilir). */
    String basitNeden() { return basitNeden; }

    private static String neden(Throwable t) {
        String m = t.getMessage();
        return t.getClass().getSimpleName() + (m == null ? "" : " – " + m);
    }

    // ------------------------------------------------------------ gelişmiş

    private void gelismisKur() {
        yuzey = new SurfaceView(etkinlik);
        kutu.addView(yuzey, 0, new FrameLayout.LayoutParams(1, 1, Gravity.CENTER));
        oyuncu = new CompositionPlayer.Builder(etkinlik).build();
        oyuncu.setVideoSurfaceView(yuzey);
        oyuncu.addListener(new Player.Listener() {
            @Override public void onIsPlayingChanged(boolean oynuyor) { dinleyici.oynamaDegisti(oynuyor); }

            @Override public void onPlaybackStateChanged(int durum) {
                if (durum == Player.STATE_ENDED && oyuncu != null) {
                    oyuncu.pause();
                    oyuncu.seekTo(0);
                }
            }

            @Override public void onPlayerError(PlaybackException e) {
                Log.w(ETIKET, "önizleme hatası", e);
                if (sonKatmanli && !katmansiz && proje != null) {
                    // önce katmanlar olmadan dene: önizleme yine canlı kalsın
                    katmansiz = true;
                    hazir = false;
                    try {
                        oyuncu.stop();
                        guncelle(proje, secili);
                        dinleyici.katmanlarOnizlenemedi();
                        return;
                    } catch (Throwable t) {
                        Log.w(ETIKET, "katmansız önizleme de açılamadı", t);
                    }
                }
                Throwable kok = e.getCause() != null ? e.getCause() : e;
                basitKur("Canlı önizleme bu videoda çalışmadı (" + e.getErrorCodeName() + "): " + neden(kok));
            }
        });
    }

    // ------------------------------------------------------------ basit

    private void basitKur(String neden) {
        if (oyuncu != null) {
            try { oyuncu.release(); } catch (Throwable ignored) { /* zaten kapanmış */ }
            oyuncu = null;
        }
        if (yuzey != null) {
            kutu.removeView(yuzey);
            yuzey = null;
        }
        basit = true;
        basitNeden = neden;
        video = new VideoView(etkinlik);
        kutu.addView(video, 0, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        arka = new ImageView(etkinlik);
        arka.setScaleType(ImageView.ScaleType.CENTER_CROP);
        arka.setVisibility(View.GONE);
        if (Build.VERSION.SDK_INT >= 31) arka.setRenderEffect(RenderEffect.createBlurEffect(40f, 40f, Shader.TileMode.CLAMP));
        arka.setColorFilter(0x55000000);
        kutu.addView(arka, 0, new FrameLayout.LayoutParams(-1, -1));
        vinyetGorunum = new View(etkinlik);
        vinyetGorunum.setVisibility(View.GONE);
        kutu.addView(vinyetGorunum, kutu.indexOfChild(video) + 1, new FrameLayout.LayoutParams(-1, -1));
        ustKutu = new FrameLayout(etkinlik);
        kutu.addView(ustKutu, kutu.indexOfChild(vinyetGorunum) + 1, new FrameLayout.LayoutParams(-1, -1));
        video.setOnPreparedListener(mp -> {
            videoSesi = mp;
            videoHazir = true;
            sonHiz = 1f;
            sonPerde = 1f;
            sesiUygula();
            Klip k = klip(calan);
            long hedef = bekleyenKonumMs >= 0 ? bekleyenKonumMs : (k == null ? 0 : k.basMs);
            bekleyenKonumMs = -1;
            video.seekTo((int) hedef);
            if (basitOynuyor && k != null && !k.resim) videoBaslat(k);
        });
        video.setOnCompletionListener(mp -> { if (basitOynuyor) sonrakiKlip(); });
        video.setOnErrorListener((mp, a, b) -> {
            Log.w(ETIKET, "basit önizleme videosu açılamadı: " + a + "/" + b);
            if (basitOynuyor) sonrakiKlip();
            return true;
        });
        foto = new ImageView(etkinlik);
        foto.setScaleType(ImageView.ScaleType.FIT_CENTER);
        foto.setVisibility(View.GONE);
        kutu.addView(foto, kutu.indexOfChild(arka) + 1, new FrameLayout.LayoutParams(-1, -1));
        if (proje != null) guncelle(proje, secili);
        dinleyici.basitModaGecildi(neden);
    }

    private Klip klip(int i) {
        return proje != null && i >= 0 && i < proje.klipler.size() ? proje.klipler.get(i) : null;
    }

    /** i. klibi göster; yerelMs: klibin içindeki çıktı zamanı. */
    private void yukle(int i, long yerelMs) {
        Klip k = klip(i);
        calan = i;
        if (k == null) return;
        arkaGoster(k);
        gorunumUygula(k);
        if (k.resim) {
            if (video.isPlaying()) video.pause();
            video.setVisibility(View.INVISIBLE);
            foto.setVisibility(View.VISIBLE);
            if (!k.uri.equals(fotoUri)) {
                fotoUri = k.uri;
                foto.setImageURI(k.uri);
            }
            return;
        }
        foto.setVisibility(View.GONE);
        video.setVisibility(View.VISIBLE);
        long kaynak = Math.min(k.sonMs - 50, k.basMs + k.ciktidanKaynak(yerelMs));
        if (!k.uri.equals(videoUri)) {
            videoUri = k.uri;
            videoHazir = false;
            videoSesi = null;
            bekleyenKonumMs = kaynak;
            video.setVideoURI(k.uri);
        } else if (videoHazir) {
            sesiUygula();
            video.seekTo((int) kaynak);
            if (basitOynuyor) videoBaslat(k);
        } else {
            bekleyenKonumMs = kaynak;
        }
    }

    private float sonHiz = 1f, sonPerde = 1f;

    /**
     * 🎨 Basit önizlemede renk (filtre + ayarlar) ve kadraj. Renk fotoğraflarda görünür (video
     * yüzeyine renk süzgeci uygulanamaz); kadraj ikisinde de.
     */
    private void gorunumUygula(Klip k) {
        if (foto == null || video == null || k == null) return;
        renkUygula(k, 0f);
        for (View v : new View[]{foto, video}) {
            v.setScaleX(k.kadrajOlcek * (k.aynaYatay ? -1 : 1));
            v.setScaleY(k.kadrajOlcek * (k.aynaDikey ? -1 : 1));
            v.setTranslationX(k.kadrajX / 2f * Math.max(1, v.getWidth()));
            v.setTranslationY(-k.kadrajY / 2f * Math.max(1, v.getHeight()));
        }
        vinyetGoster(k.vinyet());
        if (k.takipVar()) takipGoster(k, k.basMs + (video != null && videoHazir ? Math.max(0, video.getCurrentPosition() - k.basMs) : 0));
    }

    /** 🎯 Otomatik kadraj önizlemede: kaynak anındaki kaydırmayı uygular. */
    private void takipGoster(Klip k, long kaynakMs) {
        if (foto == null || video == null || !k.takipVar()) return;
        int[] c = proje.ciktiBoyutu();
        float[] pay = KisiTakip.sigdirmaPayi(k.gorunenEn(), k.gorunenBoy(), c[0], c[1]);
        float[] yer = KisiTakip.konum(k.takip, k.resim ? 0 : kaynakMs);
        float[] p = KisiTakip.kaydirma(yer[0], yer[1], k.kadrajOlcek, pay[0], pay[1], k.aynaYatay, k.aynaDikey);
        for (View v : new View[]{foto, video}) {
            v.setTranslationX(p[0] / 2f * Math.max(1, v.getWidth()));
            v.setTranslationY(-p[1] / 2f * Math.max(1, v.getHeight()));
        }
    }

    /** Fotoğrafa o anın renk matrisini uygular (renk geçişinde oynatırken de güncellenir). */
    private void renkUygula(Klip k, float oran) {
        if (foto == null) return;
        float[] m = k.renkMatrisi(oran);
        if (Renk.birimMi(m)) foto.clearColorFilter();
        else foto.setColorFilter(new android.graphics.ColorMatrixColorFilter(Renk.androidMatrisi(m)));
    }

    /** Vinyet: kenarlara doğru koyulaşan (eksi değerde açılan) radyal geçiş. */
    private void vinyetGoster(float v) {
        if (vinyetGorunum == null) return;
        int[] a = alan();
        if (Math.abs(v) < 0.01f || a == null) {
            vinyetGorunum.setVisibility(View.GONE);
            sonVinyet = 0f;
            return;
        }
        if (vinyetGorunum.getVisibility() == View.VISIBLE && v == sonVinyet) return;
        sonVinyet = v;
        int guc = Math.round(Math.min(1f, Math.abs(v)) * 235);
        int kenar = v > 0 ? (guc << 24) : ((guc << 24) | 0xFFFFFF);
        int orta = v > 0 ? 0x00000000 : 0x00FFFFFF;
        android.graphics.drawable.GradientDrawable g = new android.graphics.drawable.GradientDrawable();
        g.setGradientType(android.graphics.drawable.GradientDrawable.RADIAL_GRADIENT);
        g.setColors(new int[]{orta, orta, kenar});
        g.setGradientRadius((float) Math.hypot(a[2], a[3]) * 0.55f);
        vinyetGorunum.setBackground(g);
        vinyetGorunum.setLayoutParams(new FrameLayout.LayoutParams(a[2], a[3], Gravity.CENTER));
        vinyetGorunum.setVisibility(View.VISIBLE);
    }

    private void videoBaslat(Klip k) {
        hizAyarla(k, Math.max(0, video.getCurrentPosition() - k.basMs), true);
        video.start();
    }

    /** Hız eğrisinde oynatma hızını kaynağın o anki parçasına göre ayarlar. */
    private void hizAyarla(Klip k, long kaynakOfset, boolean zorla) {
        float h = k.anlikHiz(kaynakOfset);
        float pp = SesDegistir.perde(k.sesEfekti);   // 🎤 ses değiştiricinin perdesi önizlemede de duyulur
        if (videoSesi == null || (!zorla && Math.abs(h - sonHiz) < 0.01f && pp == sonPerde)) return;
        if (zorla && h == 1f && sonHiz == 1f && pp == sonPerde) return;
        try {
            videoSesi.setPlaybackParams(new PlaybackParams().setSpeed(h).setPitch(pp));
            sonHiz = h;
            sonPerde = pp;
        } catch (Exception e) {
            Log.w(ETIKET, "hız önizlenemedi", e);
        }
    }

    /** Basit önizlemede bulanık arka plan: klibin küçük resmi, kareyi doldurur. */
    private void arkaGoster(Klip k) {
        if (arka == null) return;
        boolean goster = proje != null && proje.bulanikMi() && k.kucukResim != null;
        arka.setVisibility(goster ? View.VISIBLE : View.GONE);
        if (goster) {
            int[] a = alan();
            if (a != null) arka.setLayoutParams(new FrameLayout.LayoutParams(a[2], a[3], Gravity.CENTER));
            arka.setImageBitmap(k.kucukResim);
        }
    }

    /** Basit önizlemede resim içinde resim: o anda görünen katmanların küçük resimleri. */
    private void ustleriGoster() {
        if (ustKutu == null || proje == null) return;
        int[] a = alan();
        int gorunen = 0;
        for (UstKatman u : proje.ustler) if (konum >= u.konumMs && konum < u.bitisMs()) gorunen++;
        if (a == null || gorunen == 0) {
            if (ustKutu.getChildCount() > 0) ustKutu.removeAllViews();
            return;
        }
        if (ustKutu.getTag() instanceof Integer && (Integer) ustKutu.getTag() == ustImza(a)) return;
        ustKutu.setTag(ustImza(a));
        ustKutu.removeAllViews();
        int[] cikti = proje.ciktiBoyutu();
        for (UstKatman u : proje.ustler) {
            if (konum < u.konumMs || konum >= u.bitisMs() || u.kucukResim == null) continue;
            float[] d = u.durum(konum - u.konumMs);
            int[] b = Disari.ustBoyutu(u, cikti[0], d[2]);
            int w = Math.round(b[0] * (float) a[2] / cikti[0]), h = Math.round(b[1] * (float) a[3] / cikti[1]);
            ImageView i = new ImageView(etkinlik);
            i.setScaleType(ImageView.ScaleType.FIT_XY);
            i.setImageBitmap(sekilliResim(u.kucukResim, w, h, u.sekil, u.kenarRengi));
            i.setRotation(d[3]);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w, h);
            lp.leftMargin = Math.round(a[0] + (d[0] + 1) / 2 * a[2] - w / 2f);
            lp.topMargin = Math.round(a[1] + (1 - d[1]) / 2 * a[3] - h / 2f);
            ustKutu.addView(i, lp);
        }
    }

    /** Küçük resmi kareyi dolduracak biçimde kırpar; şekil (yuvarlak köşe / daire) ve kenar çizer. */
    static Bitmap sekilliResim(Bitmap kaynak, int w, int h, int sekil, int kenarRengi) {
        w = Math.max(2, w);
        h = Math.max(2, h);
        Bitmap b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        android.graphics.Canvas c = new android.graphics.Canvas(b);
        android.graphics.Path yol = new android.graphics.Path();
        android.graphics.RectF r = new android.graphics.RectF(0, 0, w, h);
        float kose = Math.min(w, h) * 0.18f;
        if (sekil == Golge.SEKIL_DAIRE) yol.addOval(r, android.graphics.Path.Direction.CW);
        else if (sekil == Golge.SEKIL_YUVARLAK) yol.addRoundRect(r, kose, kose, android.graphics.Path.Direction.CW);
        else yol.addRect(r, android.graphics.Path.Direction.CW);
        c.save();
        c.clipPath(yol);
        float o = Math.max(w / (float) kaynak.getWidth(), h / (float) kaynak.getHeight());
        float kw = kaynak.getWidth() * o, kh = kaynak.getHeight() * o;
        android.graphics.Paint p = new android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG | android.graphics.Paint.ANTI_ALIAS_FLAG);
        c.drawBitmap(kaynak, null, new android.graphics.RectF((w - kw) / 2, (h - kh) / 2, (w + kw) / 2, (h + kh) / 2), p);
        c.restore();
        if (kenarRengi != 0) {
            float k = Math.max(2f, Math.min(w, h) * 0.03f);
            android.graphics.Paint kp = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
            kp.setStyle(android.graphics.Paint.Style.STROKE);
            kp.setStrokeWidth(k * 2);   // yarısı şeklin dışında kalır, kırpılır
            kp.setColor(kenarRengi);
            c.save();
            c.clipPath(yol);
            c.drawPath(yol, kp);
            c.restore();
        }
        return b;
    }

    private int ustImza(int[] a) {
        int h = a[2] * 31 + a[3];
        for (UstKatman u : proje.ustler) {
            boolean g = konum >= u.konumMs && konum < u.bitisMs();
            h = h * 31 + (g ? 1 : 0) + Float.floatToIntBits(u.x) * 7 + Float.floatToIntBits(u.y) * 13 + Float.floatToIntBits(u.olcek);
            h = h * 31 + u.sekil * 3 + u.kenarRengi + Float.floatToIntBits(u.aci) + u.anaKareler.size();
            if (g && u.anaKareler.size() >= 2) h = h * 31 + (int) ((konum - u.konumMs) / 40);
        }
        return h;
    }

    // ------------------------------------------------------------ ses klipleri (basit mod)

    private void sesleriHazirla() {
        Iterator<Map.Entry<SesKlibi, MediaPlayer>> it = sesCalarlar.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<SesKlibi, MediaPlayer> e = it.next();
            if (!proje.sesler.contains(e.getKey())) {
                e.getValue().release();
                sesHazir.remove(e.getKey());
                it.remove();
            }
        }
        for (SesKlibi s : proje.sesler) {
            if (sesCalarlar.containsKey(s)) continue;
            try {
                MediaPlayer m = new MediaPlayer();
                m.setDataSource(etkinlik, s.uri);
                m.setOnPreparedListener(mp -> sesHazir.put(s, true));
                m.setOnErrorListener((mp, a, b) -> { sesHazir.remove(s); return true; });
                m.prepareAsync();
                sesCalarlar.put(s, m);
            } catch (Exception e) {
                Log.w(ETIKET, "ses önizlenemedi", e);
            }
        }
    }

    /** Konuma göre ses kliplerini başlat/durdur. */
    private void sesleriZamanla(boolean oynuyor) {
        for (Map.Entry<SesKlibi, MediaPlayer> e : sesCalarlar.entrySet()) {
            SesKlibi s = e.getKey();
            MediaPlayer m = e.getValue();
            if (!Boolean.TRUE.equals(sesHazir.get(s))) continue;
            try {
                boolean icinde = oynuyor && konum >= s.konumMs && konum < s.bitisMs();
                if (icinde && !m.isPlaying()) {
                    float v = sessizMod ? 0f : Math.min(1f, s.ses);
                    m.setVolume(v, v);
                    m.seekTo((int) (konum - s.konumMs));
                    float pp = SesDegistir.perde(s.sesEfekti);
                    if (pp != 1f) {
                        try { m.setPlaybackParams(new PlaybackParams().setPitch(pp).setSpeed(1f)); } catch (Exception ignored) { }
                    }
                    m.start();
                } else if (!icinde && m.isPlaying()) {
                    m.pause();
                }
            } catch (IllegalStateException ignored) { /* hazırlanıyor */ }
        }
    }

    /** Klibin sesi (kapalı/seviye) ve müzik seviyesi anında uygulanır. */
    private void sesiUygula() {
        Klip k = klip(calan);
        if (videoSesi != null && k != null) {
            float ses = proje.orijinalSes && !sessizMod ? Math.min(1f, k.sesSeviyesi()) : 0f;
            try { videoSesi.setVolume(ses, ses); } catch (IllegalStateException ignored) { /* hazırlanıyor */ }
        }
        if (muzik != null && muzikHazir) {
            float m = sessizMod ? 0f : proje.muzikSes
                    * Disari.muzikZarfi(proje, Disari.kismaAraliklari(proje), konum * 1000, proje.toplamSureMs() * 1000);
            try { muzik.setVolume(m, m); } catch (IllegalStateException ignored) { /* */ }
        }
    }

    private void sonrakiKlip() {
        if (calan + 1 < proje.klipler.size()) {
            konum = proje.baslangicMs(calan + 1);
            yukle(calan + 1, 0);
        } else {
            basitDurdur();
            konum = 0;
            yukle(0, 0);
            muzikGit();
        }
    }

    // ------------------------------------------------------------ müzik (basit mod)

    private void muzikHazirla() {
        Uri hedef = proje == null ? null : proje.muzik;
        if (hedef == null ? muzikUri == null : hedef.equals(muzikUri)) return;
        if (muzik != null) {
            muzik.release();
            muzik = null;
        }
        muzikUri = hedef;
        muzikHazir = false;
        if (hedef == null) return;
        try {
            MediaPlayer m = new MediaPlayer();
            m.setDataSource(etkinlik, hedef);
            m.setOnPreparedListener(mp -> {
                muzikHazir = true;
                sesiUygula();
                muzikGit();
                if (basitOynuyor) mp.start();
            });
            m.setOnErrorListener((mp, a, b) -> { muzikHazir = false; return true; });
            m.prepareAsync();
            muzik = m;
        } catch (Exception e) {
            Log.w(ETIKET, "müzik önizlenemedi", e);
        }
    }

    /** Müziği proje konumuna denk gelen yere götürür (seçilen bölüm tekrarlanır). */
    private void muzikGit() {
        if (muzik == null || !muzikHazir) return;
        long bas = proje.muzikBasMs, son = proje.muzikSonMs(muzik.getDuration());
        long aralik = Math.max(500, son - bas);
        try { muzik.seekTo((int) (bas + konum % aralik)); } catch (IllegalStateException ignored) { /* */ }
    }

    private void basitOynat() {
        if (proje.klipler.isEmpty()) return;
        if (konum >= proje.toplamSureMs() - 100) git(0);
        basitOynuyor = true;
        sonTik = SystemClock.uptimeMillis();
        Klip k = klip(calan);
        if (k != null && !k.resim && videoHazir) videoBaslat(k);
        if (muzik != null && muzikHazir) { muzikGit(); muzik.start(); }
        dinleyici.oynamaDegisti(true);
    }

    private void basitDurdur() {
        basitOynuyor = false;
        if (video.isPlaying()) video.pause();
        if (muzik != null && muzikHazir && muzik.isPlaying()) muzik.pause();
        sesleriZamanla(false);
        dinleyici.oynamaDegisti(false);
    }

    // ------------------------------------------------------------ ortak

    /** Proje değişti: önizlemeyi yeniden kur, konumu koru. */
    void guncelle(Proje p, int seciliKlip) {
        proje = p;
        secili = seciliKlip;
        boolean bos = p.klipler.isEmpty();
        if (basit) {
            muzikHazirla();
            sesleriHazirla();
            ustKutu.setTag(null);
            if (bos) {
                basitDurdur();
                video.setVisibility(View.INVISIBLE);
                foto.setVisibility(View.GONE);
                konum = 0;
                calan = -1;
                return;
            }
            konum = Math.max(0, Math.min(konum, p.toplamSureMs() - 1));
            long[] yer = yerBul(konum);
            Klip k = klip((int) yer[0]);
            boolean degisti = calan != yer[0] || k == null
                    || !k.uri.equals(k.resim ? fotoUri : videoUri)
                    || (k.resim ? video.getVisibility() == View.VISIBLE : foto.getVisibility() == View.VISIBLE);
            if (degisti) yukle((int) yer[0], yer[1]);
            else { sesiUygula(); arkaGoster(k); gorunumUygula(k); }
            ustleriGoster();
            return;
        }
        yuzey.setVisibility(bos ? View.INVISIBLE : View.VISIBLE);
        if (bos) {
            if (hazir) oyuncu.pause();
            return;
        }
        try {
            boolean caliyor = oyuncu.isPlaying();
            long simdiki = hazir ? oyuncu.getCurrentPosition() : 0;
            long toplam = p.toplamSureMs();
            sonKatmanli = !katmansiz && Disari.katmanliMi(p);
            oyuncu.setComposition(Disari.olustur(p, true, !katmansiz), Math.max(0, Math.min(simdiki, toplam - 50)));
            oyuncu.setVolume(sessizMod ? 0f : 1f);
            if (!hazir) {
                oyuncu.prepare();
                hazir = true;
            }
            boyutla();
            if (caliyor) oyuncu.play();
        } catch (Throwable t) {
            Log.w(ETIKET, "önizleme güncellenemedi", t);
            basitKur("Canlı önizleme açılamadı: " + neden(t));
        }
    }

    /** Proje zamanı → {klip, klibin içindeki çıktı zamanı}. */
    private long[] yerBul(long ms) {
        long t = 0;
        for (int i = 0; i < proje.klipler.size(); i++) {
            long s = proje.klipler.get(i).sureMs();
            if (ms < t + s || i == proje.klipler.size() - 1) return new long[]{i, Math.max(0, Math.min(s, ms - t))};
            t += s;
        }
        return new long[]{-1, 0};
    }

    /** Çıktı karesinin kutu içindeki yeri: {sol, üst, en, boy} (katman tutamakları için). */
    int[] alan() {
        if (proje == null || proje.klipler.isEmpty() || kutu.getWidth() == 0) return null;
        int[] b = proje.ciktiBoyutu();
        int kw = kutu.getWidth(), kh = kutu.getHeight();
        float o = (float) b[0] / b[1];
        int w = kw, h = Math.round(kw / o);
        if (h > kh) { h = kh; w = Math.round(kh * o); }
        return new int[]{(kw - w) / 2, (kh - h) / 2, w, h};
    }

    /** Yüzeyi çıktı oranına göre kutuya sığdırır. */
    void boyutla() {
        View hedef = basit ? null : yuzey;
        if (hedef == null || proje == null || proje.klipler.isEmpty()) return;
        kutu.post(() -> {
            int[] a = alan();
            if (a == null) return;
            hedef.setLayoutParams(new FrameLayout.LayoutParams(a[2], a[3], Gravity.CENTER));
        });
    }

    boolean oynuyor() {
        return basit ? basitOynuyor : oyuncu != null && oyuncu.isPlaying();
    }

    void oynatDurdur() {
        if (proje == null || proje.klipler.isEmpty()) return;
        if (basit) {
            if (basitOynuyor) basitDurdur();
            else basitOynat();
            return;
        }
        if (oyuncu.isPlaying()) oyuncu.pause();
        else {
            if (oyuncu.getCurrentPosition() >= proje.toplamSureMs() - 100) oyuncu.seekTo(0);
            oyuncu.play();
        }
    }

    void durdur() {
        if (basit) basitDurdur();
        else if (oyuncu != null) {
            oyuncu.pause();
            dinleyici.oynamaDegisti(false);
        }
    }

    /** Projenin başından itibaren konum (ms, çıktı zamanı). */
    long konumMs() {
        if (proje == null || proje.klipler.isEmpty()) return 0;
        return basit ? konum : oyuncu.getCurrentPosition();
    }

    /** Projede bir konuma git. */
    void git(long ms) {
        if (proje == null || proje.klipler.isEmpty()) return;
        if (!basit) { oyuncu.seekTo(Math.max(0, ms)); return; }
        konum = Math.max(0, Math.min(ms, proje.toplamSureMs() - 1));
        long[] yer = yerBul(konum);
        yukle((int) yer[0], yer[1]);
        muzikGit();
        for (MediaPlayer m : sesCalarlar.values()) {
            try { if (m.isPlaying()) m.pause(); } catch (IllegalStateException ignored) { /* */ }
        }
        ustleriGoster();
    }

    /** Seslendirme kaydı sırasında önizlemenin sesini kapat / aç. */
    void sessizOynat(boolean sessiz) {
        sessizMod = sessiz;
        if (basit) sesiUygula();
        else if (oyuncu != null) oyuncu.setVolume(sessiz ? 0f : 1f);
    }

    /** Katmanlar (bulanık arka plan, resim içinde resim) canlı önizlenebiliyor mu. */
    boolean katmanlarGorunur() { return !basit && !katmansiz; }

    /** Basit modda zamanı ilerletir, klip bitince sıradakine geçer (100 ms'de bir çağrılır). */
    void tik() {
        if (!basit || !basitOynuyor || proje == null) return;
        long simdi = SystemClock.uptimeMillis();
        long gecen = simdi - sonTik;
        sonTik = simdi;
        Klip k = klip(calan);
        if (k == null) { basitDurdur(); return; }
        long bas = proje.baslangicMs(calan);
        if (k.resim) {
            konum += gecen;
        } else if (videoHazir && video.isPlaying()) {
            int poz = video.getCurrentPosition();
            konum = bas + k.kaynaktanCikti(Math.max(0, poz - k.basMs));
            if (poz >= k.sonMs - 30) { sonrakiKlip(); return; }
            if (k.egriVar()) hizAyarla(k, poz - k.basMs, false);
            if (k.takipVar()) takipGoster(k, poz);
        } else {
            return;   // video yükleniyor
        }
        if (konum >= bas + k.sureMs()) { sonrakiKlip(); return; }
        if (k.resim && k.renkGecisiVar()) renkUygula(k, (konum - bas) / (float) Math.max(1, k.sureMs()));
        sesleriZamanla(true);
        ustleriGoster();
        if (proje.muzikGirisMs > 0 || proje.muzikCikisMs > 0 || (proje.kisma && !proje.sesler.isEmpty())) sesiUygula();
        // müzik seçilen bölümün sonuna gelince başa sarsın
        if (muzik != null && muzikHazir && muzik.isPlaying()
                && muzik.getCurrentPosition() >= proje.muzikSonMs(muzik.getDuration())) {
            muzik.seekTo((int) proje.muzikBasMs);
        }
    }

    void birak() {
        if (oyuncu != null) {
            oyuncu.release();
            oyuncu = null;
        }
        if (video != null) video.stopPlayback();
        if (muzik != null) {
            muzik.release();
            muzik = null;
        }
        for (MediaPlayer m : sesCalarlar.values()) m.release();
        sesCalarlar.clear();
        sesHazir.clear();
    }

    static void yuvarlat(View v, float yaricap) {
        v.setOutlineProvider(new ViewOutlineProvider() {
            @Override public void getOutline(View view, Outline o) {
                o.setRoundRect(0, 0, view.getWidth(), view.getHeight(), yaricap);
            }
        });
        v.setClipToOutline(true);
    }
}
