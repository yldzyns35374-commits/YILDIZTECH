package tech.yildiz.boru.video;

import android.app.Activity;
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
        video.setOnPreparedListener(mp -> {
            videoSesi = mp;
            videoHazir = true;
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
        kutu.addView(foto, 0, new FrameLayout.LayoutParams(-1, -1));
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
        long kaynak = Math.min(k.sonMs - 50, k.basMs + (long) (yerelMs * k.hiz));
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

    private void videoBaslat(Klip k) {
        if (videoSesi != null && k.hiz != 1f) {
            try {
                videoSesi.setPlaybackParams(new PlaybackParams().setSpeed(k.hiz));
            } catch (Exception e) {
                Log.w(ETIKET, "hız önizlenemedi", e);
            }
        }
        video.start();
    }

    /** Klibin sesi (kapalı/seviye) ve müzik seviyesi anında uygulanır. */
    private void sesiUygula() {
        Klip k = klip(calan);
        if (videoSesi != null && k != null) {
            float ses = proje.orijinalSes ? Math.min(1f, k.sesSeviyesi()) : 0f;
            try { videoSesi.setVolume(ses, ses); } catch (IllegalStateException ignored) { /* hazırlanıyor */ }
        }
        if (muzik != null && muzikHazir) {
            try { muzik.setVolume(proje.muzikSes, proje.muzikSes); } catch (IllegalStateException ignored) { /* */ }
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
            else sesiUygula();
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
            oyuncu.setComposition(Disari.olustur(p, true), Math.max(0, Math.min(simdiki, toplam - 50)));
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
    }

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
            konum = bas + (long) (Math.max(0, poz - k.basMs) / k.hiz);
            if (poz >= k.sonMs - 30) { sonrakiKlip(); return; }
        } else {
            return;   // video yükleniyor
        }
        if (konum >= bas + k.sureMs()) { sonrakiKlip(); return; }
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
