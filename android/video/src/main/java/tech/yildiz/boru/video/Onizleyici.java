package tech.yildiz.boru.video;

import android.app.Activity;
import android.graphics.Outline;
import android.util.Log;
import android.view.Gravity;
import android.view.SurfaceView;
import android.view.View;
import android.view.ViewOutlineProvider;
import android.widget.FrameLayout;
import android.widget.VideoView;

import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.transformer.CompositionPlayer;

/**
 * Önizleme. Gelişmiş modda tüm proje (efekt, filtre, yazı, müzik dahil) Media3 CompositionPlayer
 * ile canlı oynatılır. Telefon bunu desteklemezse seçili klibi oynatan basit moda geçilir.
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

    private SurfaceView yuzey;
    private CompositionPlayer oyuncu;
    private boolean hazir;

    private VideoView video;
    private android.widget.ImageView foto;
    private boolean basit;
    private android.media.MediaPlayer basitOynatici;   // ses seviyesini sonradan değiştirmek için
    private android.net.Uri basitUri;

    Onizleyici(Activity etkinlik, FrameLayout kutu, Dinleyici dinleyici) {
        this.etkinlik = etkinlik;
        this.kutu = kutu;
        this.dinleyici = dinleyici;
        try {
            gelismisKur();
        } catch (Throwable t) {
            Log.w(ETIKET, "gelişmiş önizleme kurulamadı", t);
            basitKur("Bu telefonda canlı önizleme açılamadı");
        }
    }

    boolean basitMi() { return basit; }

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
                basitKur("Canlı önizleme bu videoda çalışmadı (" + e.getErrorCodeName() + ")");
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
        video = new VideoView(etkinlik);
        kutu.addView(video, 0, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        video.setOnPreparedListener(mp -> {
            basitOynatici = mp;
            Klip k = seciliKlip();
            if (k == null) return;
            sesiUygula();
            video.seekTo((int) k.basMs);
        });
        video.setOnCompletionListener(mp -> dinleyici.oynamaDegisti(false));
        video.setOnErrorListener((mp, a, b) -> true);
        foto = new android.widget.ImageView(etkinlik);
        foto.setScaleType(android.widget.ImageView.ScaleType.FIT_CENTER);
        foto.setVisibility(View.GONE);
        kutu.addView(foto, 0, new FrameLayout.LayoutParams(-1, -1));
        if (proje != null) guncelle(proje, secili);
        dinleyici.basitModaGecildi(neden);
    }

    /** Basit önizlemede klibin sesi (kapalı/seviye) anında uygulanır. */
    private void sesiUygula() {
        Klip k = seciliKlip();
        if (basitOynatici == null || k == null) return;
        float ses = proje.orijinalSes ? Math.min(1f, k.sesSeviyesi()) : 0f;
        try {
            basitOynatici.setVolume(ses, ses);
        } catch (IllegalStateException ignored) {
            // oynatıcı yeniden hazırlanıyor; hazır olunca onPrepared yine uygular
        }
    }

    private Klip seciliKlip() {
        return proje != null && secili >= 0 && secili < proje.klipler.size() ? proje.klipler.get(secili) : null;
    }

    // ------------------------------------------------------------ ortak

    /** Proje değişti: önizlemeyi yeniden kur, konumu koru. */
    void guncelle(Proje p, int seciliKlip) {
        proje = p;
        secili = seciliKlip;
        boolean bos = p.klipler.isEmpty();
        if (basit) {
            Klip k = seciliKlip();
            boolean resim = k != null && k.resim;
            video.setVisibility(bos || resim ? View.INVISIBLE : View.VISIBLE);
            foto.setVisibility(resim ? View.VISIBLE : View.GONE);
            if (resim) {
                if (!k.uri.equals(basitUri)) {
                    basitUri = k.uri;
                    if (video.isPlaying()) video.pause();
                    foto.setImageURI(k.uri);
                }
                return;
            }
            if (k != null && !k.uri.equals(basitUri)) {
                basitOynatici = null;
                basitUri = k.uri;
                video.setVideoURI(k.uri);
            } else if (k != null) {
                sesiUygula();
                video.seekTo((int) Math.max(k.basMs, Math.min(k.sonMs - 100, video.getCurrentPosition())));
            }
            return;
        }
        yuzey.setVisibility(bos ? View.INVISIBLE : View.VISIBLE);
        if (bos) {
            if (hazir) oyuncu.pause();
            return;
        }
        try {
            boolean caliyor = oyuncu.isPlaying();
            long konum = hazir ? oyuncu.getCurrentPosition() : 0;
            long toplam = p.toplamSureMs();
            oyuncu.setComposition(Disari.olustur(p, true), Math.max(0, Math.min(konum, toplam - 50)));
            if (!hazir) {
                oyuncu.prepare();
                hazir = true;
            }
            boyutla();
            if (caliyor) oyuncu.play();
        } catch (Throwable t) {
            Log.w(ETIKET, "önizleme güncellenemedi", t);
            basitKur("Canlı önizleme açılamadı");
        }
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
            int[] b = proje.ciktiBoyutu();
            int kw = kutu.getWidth(), kh = kutu.getHeight();
            if (kw == 0 || kh == 0) return;
            float o = (float) b[0] / b[1];
            int w = kw, h = Math.round(kw / o);
            if (h > kh) { h = kh; w = Math.round(kh * o); }
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w, h, Gravity.CENTER);
            hedef.setLayoutParams(lp);
        });
    }

    boolean oynuyor() {
        return basit ? video.isPlaying() : oyuncu != null && oyuncu.isPlaying();
    }

    void oynatDurdur() {
        if (proje == null || proje.klipler.isEmpty()) return;
        if (basit) {
            Klip k = seciliKlip();
            if (k == null || k.resim) return;
            if (video.isPlaying()) { video.pause(); dinleyici.oynamaDegisti(false); return; }
            int poz = video.getCurrentPosition();
            if (poz < k.basMs || poz >= k.sonMs - 100) video.seekTo((int) k.basMs);
            video.start();
            dinleyici.oynamaDegisti(true);
            return;
        }
        if (oyuncu.isPlaying()) oyuncu.pause();
        else {
            if (oyuncu.getCurrentPosition() >= proje.toplamSureMs() - 100) oyuncu.seekTo(0);
            oyuncu.play();
        }
    }

    void durdur() {
        if (basit) { if (video.isPlaying()) video.pause(); }
        else if (oyuncu != null) oyuncu.pause();
        dinleyici.oynamaDegisti(false);
    }

    /** Projenin başından itibaren konum (ms, çıktı zamanı). */
    long konumMs() {
        if (proje == null || proje.klipler.isEmpty()) return 0;
        if (!basit) return oyuncu.getCurrentPosition();
        Klip k = seciliKlip();
        if (k == null) return 0;
        if (k.resim) return proje.baslangicMs(secili);
        long yerel = (long) (Math.max(0, video.getCurrentPosition() - k.basMs) / k.hiz);
        return proje.baslangicMs(secili) + Math.min(yerel, k.sureMs());
    }

    /** Projede bir konuma git (basit modda yalnızca seçili klibin içinde). */
    void git(long ms) {
        if (proje == null || proje.klipler.isEmpty()) return;
        if (!basit) { oyuncu.seekTo(Math.max(0, ms)); return; }
        Klip k = seciliKlip();
        if (k == null || k.resim) return;
        long yerel = Math.max(0, ms - proje.baslangicMs(secili));
        video.seekTo((int) Math.min(k.sonMs, k.basMs + (long) (yerel * k.hiz)));
    }

    /** Basit modda kırpma aralığı dışına taşmasın. */
    void tik() {
        if (!basit) return;
        Klip k = seciliKlip();
        if (k != null && !k.resim && video.isPlaying() && video.getCurrentPosition() >= k.sonMs) {
            video.pause();
            video.seekTo((int) k.basMs);
            dinleyici.oynamaDegisti(false);
        }
    }

    void birak() {
        if (oyuncu != null) {
            oyuncu.release();
            oyuncu = null;
        }
        if (video != null) video.stopPlayback();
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
