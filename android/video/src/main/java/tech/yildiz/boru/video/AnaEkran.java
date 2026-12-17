package tech.yildiz.boru.video;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaMetadataRetriever;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.util.Log;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;
import android.widget.VideoView;

import androidx.media3.transformer.Composition;
import androidx.media3.transformer.ExportException;
import androidx.media3.transformer.ExportResult;
import androidx.media3.transformer.ProgressHolder;
import androidx.media3.transformer.Transformer;

import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * BÖRÜ Video: üstte önizleme, ortada klip şeridi (zaman çizelgesi), altta araçlar.
 * Tüm işlem telefonda yapılır; video hiçbir yere gönderilmez.
 */
public class AnaEkran extends Activity {
    static final String DUZENLE = "tech.yildiz.boru.video.DUZENLE";
    private static final String ETIKET = "BORU_VIDEO";
    private static final int REQ_VIDEO = 1, REQ_MUZIK = 2;

    // BÖRÜ renkleri
    static final int ARKA = 0xFF050B1C, KART = 0xFF0A1631, MAVI = 0xFF2F8CFF, SOLUK = 0xFF9FB3D9,
            CIZGI = 0x734996FF;

    private final Proje proje = new Proje();
    private final ExecutorService arka = Executors.newSingleThreadExecutor();
    private final Handler ana = new Handler(Looper.getMainLooper());
    private int secili = -1;
    private String aracAdi;
    private JSONObject bekleyenAyar;

    private VideoView video;
    private MediaPlayer oynatici;
    private TextView bosYazi, rozetler, onizlemeYazi, zamanYazi;
    private Button oynatDugme, disaDugme;
    private SeekBar konum;
    private LinearLayout serit, aracPaneli, araclar;
    private boolean konumSurukleniyor;

    // ------------------------------------------------------------ kurulum

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(ARKA);
        getWindow().setNavigationBarColor(ARKA);
        setContentView(arayuz());
        ana.post(this::zamanlayici);
        gelenIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        gelenIntent(i);
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (video.isPlaying()) video.pause();
        oynatDugme.setText("▶");
    }

    @Override
    protected void onDestroy() {
        arka.shutdownNow();
        super.onDestroy();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (proje.klipler.isEmpty()) {
            super.onBackPressed();
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("Çıkılsın mı?")
                .setMessage("Dışa aktarılmamış düzenlemeler kaybolur.")
                .setPositiveButton("Çık", (d, w) -> finish())
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    private View arayuz() {
        LinearLayout kok = new LinearLayout(this);
        kok.setOrientation(LinearLayout.VERTICAL);
        kok.setBackgroundColor(ARKA);
        kok.setOnApplyWindowInsetsListener((v, ic) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets s = ic.getInsets(WindowInsets.Type.systemBars());
                v.setPadding(s.left, s.top, s.right, s.bottom);
            } else {
                v.setPadding(ic.getSystemWindowInsetLeft(), ic.getSystemWindowInsetTop(),
                        ic.getSystemWindowInsetRight(), ic.getSystemWindowInsetBottom());
            }
            return ic;
        });

        // Üst çubuk
        LinearLayout ust = satir();
        ust.setPadding(dp(14), dp(10), dp(10), dp(10));
        ImageView ikon = new ImageView(this);
        ikon.setImageResource(R.drawable.ic_launcher_on);
        GradientDrawable ikonArka = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF0A1A44, 0xFF1E6BEA});
        ikonArka.setCornerRadius(dp(10));
        ikon.setBackground(ikonArka);
        ust.addView(ikon, new LinearLayout.LayoutParams(dp(36), dp(36)));
        LinearLayout baslik = new LinearLayout(this);
        baslik.setOrientation(LinearLayout.VERTICAL);
        baslik.setPadding(dp(10), 0, 0, 0);
        baslik.addView(yazi("BÖRÜ Video", 19, Color.WHITE, true));
        baslik.addView(yazi("Telefonunda düzenle, hiçbir yere gönderilmez", 11, SOLUK, false));
        ust.addView(baslik, new LinearLayout.LayoutParams(0, -2, 1));
        disaDugme = hapDugme("⬆️ Dışa aktar", true);
        disaDugme.setOnClickListener(v -> disaAktarSor());
        ust.addView(disaDugme);
        kok.addView(ust);

        // Önizleme
        FrameLayout onizleme = new FrameLayout(this);
        onizleme.setBackgroundColor(Color.BLACK);
        video = new VideoView(this);
        onizleme.addView(video, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        bosYazi = yazi("🎬\nVideo eklemek için dokun", 16, SOLUK, false);
        bosYazi.setGravity(Gravity.CENTER);
        bosYazi.setOnClickListener(v -> videoSec());
        onizleme.addView(bosYazi, new FrameLayout.LayoutParams(-1, -1));
        onizlemeYazi = yazi("", 18, Color.WHITE, true);
        onizlemeYazi.setBackgroundColor(0x99000000);
        onizlemeYazi.setPadding(dp(8), dp(2), dp(8), dp(2));
        onizlemeYazi.setVisibility(View.GONE);
        onizleme.addView(onizlemeYazi, new FrameLayout.LayoutParams(-2, -2,
                Gravity.CENTER_HORIZONTAL | Gravity.BOTTOM));
        rozetler = yazi("", 12, Color.WHITE, false);
        rozetler.setPadding(dp(8), dp(4), dp(8), dp(4));
        rozetler.setBackground(yuvarlak(0x99000000, dp(10), 0));
        rozetler.setVisibility(View.GONE);
        FrameLayout.LayoutParams rp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START);
        rp.setMargins(dp(8), dp(8), dp(8), dp(8));
        onizleme.addView(rozetler, rp);
        kok.addView(onizleme, new LinearLayout.LayoutParams(-1, 0, 1));

        video.setOnPreparedListener(mp -> {
            oynatici = mp;
            oynaticiAyarla();
            Klip k = seciliKlip();
            if (k != null) video.seekTo((int) k.basMs);
        });
        video.setOnCompletionListener(mp -> oynatDugme.setText("▶"));
        video.setOnErrorListener((mp, w, e) -> {
            Toast.makeText(this, "Bu video önizlenemiyor (dışa aktarma yine denenebilir)", Toast.LENGTH_SHORT).show();
            return true;
        });

        // Oynatma satırı
        LinearLayout oynat = satir();
        oynat.setPadding(dp(10), dp(6), dp(10), dp(2));
        oynatDugme = hapDugme("▶", false);
        oynatDugme.setOnClickListener(v -> oynatDurdur());
        oynat.addView(oynatDugme);
        konum = new SeekBar(this);
        konum.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean kullanici) {
                Klip k = seciliKlip();
                if (kullanici && k != null) video.seekTo((int) (k.basMs + p));
            }
            @Override public void onStartTrackingTouch(SeekBar s) { konumSurukleniyor = true; }
            @Override public void onStopTrackingTouch(SeekBar s) { konumSurukleniyor = false; }
        });
        oynat.addView(konum, new LinearLayout.LayoutParams(0, -2, 1));
        zamanYazi = yazi("0:00 / 0:00", 12, SOLUK, false);
        oynat.addView(zamanYazi);
        kok.addView(oynat);

        // Klip şeridi (zaman çizelgesi)
        HorizontalScrollView seritKaydir = new HorizontalScrollView(this);
        seritKaydir.setHorizontalScrollBarEnabled(false);
        serit = satir();
        serit.setPadding(dp(8), dp(6), dp(8), dp(6));
        seritKaydir.addView(serit);
        kok.addView(seritKaydir);

        // Seçili aracın paneli
        aracPaneli = new LinearLayout(this);
        aracPaneli.setOrientation(LinearLayout.VERTICAL);
        aracPaneli.setPadding(dp(14), dp(8), dp(14), dp(8));
        aracPaneli.setBackgroundColor(KART);
        kok.addView(aracPaneli, new LinearLayout.LayoutParams(-1, -2));

        // Araç çubuğu
        HorizontalScrollView aracKaydir = new HorizontalScrollView(this);
        aracKaydir.setHorizontalScrollBarEnabled(false);
        aracKaydir.setBackgroundColor(ARKA);
        araclar = satir();
        araclar.setPadding(dp(4), dp(6), dp(4), dp(6));
        arac("✂️", "Kırp", "kirp");
        arac("🔪", "Böl", "bol");
        arac("⚡", "Hız", "hiz");
        arac("🔇", "Ses", "ses");
        arac("🔄", "Döndür", "dondur");
        arac("🎨", "Filtre", "filtre");
        arac("🔤", "Yazı", "yazi");
        arac("📐", "Oran", "oran");
        arac("🎵", "Müzik", "muzik");
        arac("⧉", "Çoğalt", "cogalt");
        arac("◀", "Sola al", "sola");
        arac("▶", "Sağa al", "saga");
        arac("🗑️", "Sil", "sil");
        aracKaydir.addView(araclar);
        kok.addView(aracKaydir);

        yenile();
        return kok;
    }

    // ------------------------------------------------------------ gelen istekler

    private void gelenIntent(Intent i) {
        if (i == null) return;
        String eylem = i.getAction();
        List<Uri> uriler = new ArrayList<>();
        if (DUZENLE.equals(eylem)) {
            try {
                bekleyenAyar = new JSONObject(i.getStringExtra("ayar") == null ? "{}" : i.getStringExtra("ayar"));
            } catch (Exception e) {
                bekleyenAyar = new JSONObject();
            }
            if (i.getData() != null) uriler.add(i.getData());
            if (uriler.isEmpty() && proje.klipler.isEmpty()) {
                ana.postDelayed(this::videoSec, 300);
            } else if (uriler.isEmpty()) {
                ayarlariUygula(proje.klipler);
            }
        } else if (Intent.ACTION_SEND.equals(eylem)) {
            Uri u = i.getParcelableExtra(Intent.EXTRA_STREAM);
            if (u != null) uriler.add(u);
        } else if (Intent.ACTION_SEND_MULTIPLE.equals(eylem)) {
            ArrayList<Uri> l = i.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
            if (l != null) uriler.addAll(l);
        } else if ((Intent.ACTION_EDIT.equals(eylem) || Intent.ACTION_VIEW.equals(eylem)) && i.getData() != null) {
            uriler.add(i.getData());
        }
        if (!uriler.isEmpty()) klipleriEkle(uriler);
    }

    /** BÖRÜ'den gelen ayarları (sözle düzenleme) yeni kliplere uygular. */
    private void ayarlariUygula(List<Klip> yeniler) {
        JSONObject a = bekleyenAyar;
        bekleyenAyar = null;
        if (a == null || a.length() == 0) return;
        for (Klip k : yeniler) {
            long sure = k.kaynakSureMs;
            if (a.has("bas_sn")) k.basMs = sinirla((long) (a.optDouble("bas_sn") * 1000), 0, sure - 500);
            if (a.has("son_sn")) k.sonMs = sinirla((long) (a.optDouble("son_sn") * 1000), k.basMs + 500, sure);
            if (a.has("sondan_sn")) k.sonMs = sinirla(sure - (long) (a.optDouble("sondan_sn") * 1000), k.basMs + 500, sure);
            if (a.has("son_kalan_sn")) k.basMs = sinirla(sure - (long) (a.optDouble("son_kalan_sn") * 1000), 0, k.sonMs - 500);
            if (a.optBoolean("sessiz", false)) k.sessiz = true;
            if (a.has("hiz")) k.hiz = (float) Math.max(0.25, Math.min(4, a.optDouble("hiz", 1)));
            if (a.has("dondur")) k.dondur = ((a.optInt("dondur") % 360) + 360) % 360 / 90 * 90;
            if (a.has("filtre")) k.filtre = a.optString("filtre", "yok");
            if (a.has("yazi")) {
                k.yazi = a.optString("yazi", "");
                k.yaziKonum = a.optString("yazi_konum", "alt");
            }
        }
        if (a.has("oran")) proje.oran = a.optString("oran", "orijinal");
        if (a.has("kalite")) proje.kalite = a.optInt("kalite", 0);
        Toast.makeText(this, "✅ BÖRÜ'nün ayarları uygulandı; önizlemede kontrol et", Toast.LENGTH_LONG).show();
    }

    private static long sinirla(long d, long alt, long ust) {
        return Math.max(alt, Math.min(ust, d));
    }

    // ------------------------------------------------------------ dosya seçme

    private void videoSec() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("video/*")
                .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        try {
            startActivityForResult(i, REQ_VIDEO);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Dosya seçici bulunamadı", Toast.LENGTH_SHORT).show();
        }
    }

    private void muzikSec() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("audio/*");
        try {
            startActivityForResult(i, REQ_MUZIK);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Dosya seçici bulunamadı", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onActivityResult(int istek, int sonuc, Intent veri) {
        super.onActivityResult(istek, sonuc, veri);
        if (sonuc != RESULT_OK || veri == null) {
            if (istek == REQ_VIDEO) bekleyenAyar = null;
            return;
        }
        List<Uri> uriler = new ArrayList<>();
        if (veri.getClipData() != null) {
            for (int n = 0; n < veri.getClipData().getItemCount(); n++) uriler.add(veri.getClipData().getItemAt(n).getUri());
        } else if (veri.getData() != null) {
            uriler.add(veri.getData());
        }
        for (Uri u : uriler) {
            try {
                getContentResolver().takePersistableUriPermission(u, Intent.FLAG_GRANT_READ_URI_PERMISSION);
            } catch (SecurityException ignored) {
                // kalıcı izin verilmeyen kaynaklar: bu oturumda yine okunur
            }
        }
        if (istek == REQ_VIDEO) klipleriEkle(uriler);
        else if (istek == REQ_MUZIK && !uriler.isEmpty()) {
            proje.muzik = uriler.get(0);
            proje.muzikAdi = dosyaAdi(uriler.get(0));
            aracGoster("muzik");
        }
    }

    private void klipleriEkle(List<Uri> uriler) {
        Toast.makeText(this, "Video yükleniyor…", Toast.LENGTH_SHORT).show();
        arka.execute(() -> {
            List<Klip> yeniler = new ArrayList<>();
            List<String> hatalar = new ArrayList<>();
            for (Uri u : uriler) {
                try {
                    yeniler.add(klipOku(u));
                } catch (Exception e) {
                    Log.w(ETIKET, "klip okunamadı", e);
                    hatalar.add(dosyaAdi(u));
                }
            }
            ana.post(() -> {
                if (yeniler.isEmpty() && !hatalar.isEmpty()) {
                    Toast.makeText(this, "Video okunamadı: " + String.join(", ", hatalar), Toast.LENGTH_LONG).show();
                    return;
                }
                if (!hatalar.isEmpty()) {
                    Toast.makeText(this, "Okunamayanlar atlandı: " + String.join(", ", hatalar), Toast.LENGTH_LONG).show();
                }
                ayarlariUygula(yeniler);
                int ilk = proje.klipler.size();
                proje.klipler.addAll(yeniler);
                sec(ilk);
            });
        });
    }

    private Klip klipOku(Uri u) throws Exception {
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(this, u);
            long sure = Long.parseLong(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION));
            int en = sayi(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));
            int boy = sayi(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
            int aci = sayi(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION));
            if (en <= 0 || boy <= 0 || sure <= 0) throw new IllegalArgumentException("video değil");
            if (aci % 180 != 0) { int t = en; en = boy; boy = t; }
            boolean ses = "yes".equals(r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_HAS_AUDIO));
            Bitmap kare = r.getFrameAtTime(Math.min(sure, 1000) * 1000, MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
            if (kare != null) {
                int h = dp(64);
                kare = Bitmap.createScaledBitmap(kare, Math.max(1, kare.getWidth() * h / kare.getHeight()), h, true);
            }
            return new Klip(u, sure, en, boy, ses, kare);
        } finally {
            r.release();
        }
    }

    private static int sayi(String s) {
        try { return s == null ? 0 : Integer.parseInt(s); } catch (NumberFormatException e) { return 0; }
    }

    private String dosyaAdi(Uri u) {
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) return c.getString(0);
        } catch (Exception ignored) {
            // ad okunamazsa son yol parçası kullanılır
        }
        String s = u.getLastPathSegment();
        return s == null ? "dosya" : s;
    }

    // ------------------------------------------------------------ önizleme

    private Klip seciliKlip() {
        return secili >= 0 && secili < proje.klipler.size() ? proje.klipler.get(secili) : null;
    }

    private void sec(int n) {
        secili = proje.klipler.isEmpty() ? -1 : Math.max(0, Math.min(n, proje.klipler.size() - 1));
        Klip k = seciliKlip();
        oynatDugme.setText("▶");
        if (k != null) {
            oynatici = null;
            video.setVideoURI(k.uri);
        } else {
            video.stopPlayback();
        }
        yenile();
    }

    private void oynaticiAyarla() {
        Klip k = seciliKlip();
        if (oynatici == null || k == null) return;
        try {
            float ses = (k.sessiz || !proje.orijinalSes) ? 0f : 1f;
            oynatici.setVolume(ses, ses);
            if (Build.VERSION.SDK_INT >= 23 && video.isPlaying()) {
                oynatici.setPlaybackParams(oynatici.getPlaybackParams().setSpeed(k.hiz));
            }
        } catch (Exception e) {
            Log.w(ETIKET, "önizleme ayarı", e);
        }
    }

    private void oynatDurdur() {
        Klip k = seciliKlip();
        if (k == null) { videoSec(); return; }
        if (video.isPlaying()) {
            video.pause();
            oynatDugme.setText("▶");
            return;
        }
        int poz = video.getCurrentPosition();
        if (poz < k.basMs || poz >= k.sonMs - 100) video.seekTo((int) k.basMs);
        video.start();
        oynatDugme.setText("⏸");
        ana.postDelayed(this::oynaticiAyarla, 150);
    }

    /** Önizleme kırpma aralığında kalsın; konum çubuğu ve süre yazısı güncellensin. */
    private void zamanlayici() {
        Klip k = seciliKlip();
        if (k != null) {
            int poz = video.getCurrentPosition();
            if (video.isPlaying() && poz >= k.sonMs) {
                video.pause();
                video.seekTo((int) k.basMs);
                oynatDugme.setText("▶");
            }
            long goreli = Math.max(0, Math.min(k.sonMs - k.basMs, poz - k.basMs));
            if (!konumSurukleniyor) {
                konum.setMax((int) (k.sonMs - k.basMs));
                konum.setProgress((int) goreli);
            }
            zamanYazi.setText(sure((long) (goreli / k.hiz)) + " / " + sure(k.sureMs()));
        }
        ana.postDelayed(this::zamanlayici, 100);
    }

    // ------------------------------------------------------------ çizim

    private void yenile() {
        boolean bos = proje.klipler.isEmpty();
        bosYazi.setVisibility(bos ? View.VISIBLE : View.GONE);
        video.setVisibility(bos ? View.INVISIBLE : View.VISIBLE);
        disaDugme.setEnabled(!bos);
        disaDugme.setAlpha(bos ? 0.5f : 1f);
        if (bos) zamanYazi.setText("0:00 / 0:00");
        seridiCiz();
        rozetleriCiz();
        aracGoster(aracAdi);
    }

    private void seridiCiz() {
        serit.removeAllViews();
        for (int n = 0; n < proje.klipler.size(); n++) {
            Klip k = proje.klipler.get(n);
            final int sira = n;
            FrameLayout kart = new FrameLayout(this);
            kart.setPadding(dp(2), dp(2), dp(2), dp(2));
            kart.setBackground(yuvarlak(KART, dp(10), n == secili ? MAVI : CIZGI));
            ImageView resim = new ImageView(this);
            resim.setScaleType(ImageView.ScaleType.CENTER_CROP);
            if (k.kucukResim != null) resim.setImageBitmap(k.kucukResim);
            kart.addView(resim, new FrameLayout.LayoutParams(dp(88), dp(60)));
            TextView sureYazi = yazi(sure(k.sureMs()) + (k.hiz != 1f ? " ⚡" : "") + (k.sessiz ? " 🔇" : ""), 11, Color.WHITE, true);
            sureYazi.setBackgroundColor(0x99000000);
            sureYazi.setPadding(dp(4), 0, dp(4), 0);
            kart.addView(sureYazi, new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.END));
            TextView no = yazi(String.valueOf(n + 1), 11, Color.WHITE, true);
            no.setBackgroundColor(0x99000000);
            no.setPadding(dp(4), 0, dp(4), 0);
            kart.addView(no, new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START));
            kart.setOnClickListener(v -> sec(sira));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, dp(6), 0);
            serit.addView(kart, lp);
        }
        TextView ekle = yazi("＋", 26, Color.WHITE, true);
        ekle.setGravity(Gravity.CENTER);
        ekle.setBackground(yuvarlak(0x332F8CFF, dp(10), MAVI));
        ekle.setOnClickListener(v -> videoSec());
        serit.addView(ekle, new LinearLayout.LayoutParams(dp(60), dp(64)));
        TextView toplam = yazi(bosMu() ? "" : "  Toplam " + sure(proje.toplamSureMs()), 12, SOLUK, false);
        serit.addView(toplam);
    }

    private boolean bosMu() { return proje.klipler.isEmpty(); }

    private void rozetleriCiz() {
        Klip k = seciliKlip();
        onizlemeYazi.setVisibility(View.GONE);
        if (k == null) { rozetler.setVisibility(View.GONE); return; }
        List<String> r = new ArrayList<>();
        if (k.basMs > 0 || k.sonMs < k.kaynakSureMs) r.add("✂️ " + sure(k.basMs) + "–" + sure(k.sonMs));
        if (k.hiz != 1f) r.add("⚡ " + hizYazi(k.hiz));
        if (k.sessiz || !proje.orijinalSes) r.add("🔇");
        if (k.dondur != 0) r.add("🔄 " + k.dondur + "°");
        if (!"yok".equals(k.filtre)) r.add("🎨 " + filtreAdi(k.filtre));
        if (!"orijinal".equals(proje.oran)) r.add("📐 " + proje.oran);
        if (proje.muzik != null) r.add("🎵");
        rozetler.setText(String.join("  ", r));
        rozetler.setVisibility(r.isEmpty() ? View.GONE : View.VISIBLE);
        if (!k.yazi.isEmpty()) {
            onizlemeYazi.setText(k.yazi);
            FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) onizlemeYazi.getLayoutParams();
            lp.gravity = Gravity.CENTER_HORIZONTAL | ("ust".equals(k.yaziKonum) ? Gravity.TOP
                    : "orta".equals(k.yaziKonum) ? Gravity.CENTER_VERTICAL : Gravity.BOTTOM);
            lp.setMargins(dp(8), dp(36), dp(8), dp(16));
            onizlemeYazi.setLayoutParams(lp);
            onizlemeYazi.setVisibility(View.VISIBLE);
        }
    }

    // ------------------------------------------------------------ araçlar

    private void arac(String ikon, String ad, String kimlik) {
        LinearLayout d = new LinearLayout(this);
        d.setOrientation(LinearLayout.VERTICAL);
        d.setGravity(Gravity.CENTER);
        d.setPadding(dp(10), dp(4), dp(10), dp(4));
        d.addView(yazi(ikon, 20, Color.WHITE, false));
        d.addView(yazi(ad, 11, SOLUK, false));
        d.setTag(kimlik);
        d.setOnClickListener(v -> aracSecildi(kimlik));
        araclar.addView(d);
    }

    private void aracSecildi(String kimlik) {
        Klip k = seciliKlip();
        if (k == null && !"oran".equals(kimlik) && !"muzik".equals(kimlik)) {
            Toast.makeText(this, "Önce bir video ekle", Toast.LENGTH_SHORT).show();
            videoSec();
            return;
        }
        switch (kimlik) {
            case "bol": bol(); return;
            case "cogalt":
                proje.klipler.add(secili + 1, k.kopya());
                sec(secili + 1);
                return;
            case "sola":
                if (secili > 0) { proje.klipler.add(secili - 1, proje.klipler.remove(secili)); secili--; yenile(); }
                return;
            case "saga":
                if (secili < proje.klipler.size() - 1) { proje.klipler.add(secili + 1, proje.klipler.remove(secili)); secili++; yenile(); }
                return;
            case "sil":
                proje.klipler.remove(secili);
                sec(secili);
                return;
            default:
                aracGoster(kimlik);
        }
    }

    private void bol() {
        Klip k = seciliKlip();
        long poz = video.getCurrentPosition();
        if (poz <= k.basMs + 300 || poz >= k.sonMs - 300) {
            Toast.makeText(this, "Bölmek için önizlemede klibin ortasında bir yere git", Toast.LENGTH_LONG).show();
            return;
        }
        Klip ikinci = k.kopya();
        k.sonMs = poz;
        ikinci.basMs = poz;
        proje.klipler.add(secili + 1, ikinci);
        Toast.makeText(this, "🔪 " + sure(poz - k.basMs) + " noktasından ikiye bölündü", Toast.LENGTH_SHORT).show();
        yenile();
    }

    private void aracGoster(String kimlik) {
        aracAdi = kimlik;
        for (int n = 0; n < araclar.getChildCount(); n++) {
            View v = araclar.getChildAt(n);
            v.setBackground(kimlik != null && kimlik.equals(v.getTag()) ? yuvarlak(0x332F8CFF, dp(10), 0) : null);
        }
        aracPaneli.removeAllViews();
        Klip k = seciliKlip();
        if (kimlik == null || (k == null && !"oran".equals(kimlik) && !"muzik".equals(kimlik))) {
            aracPaneli.addView(yazi(bosMu()
                    ? "➕ Video ekle, sonra aşağıdaki araçlarla düzenle. Birden çok video eklersen sırayla birleştirilir."
                    : "Bir klip seç ve aşağıdan bir araç seç. Klipler soldan sağa sırayla birleştirilir.", 13, SOLUK, false));
            return;
        }
        switch (kimlik) {
            case "kirp": kirpPaneli(k); break;
            case "hiz":
                secenekler("⚡ Hız", new String[]{"0.25x", "0.5x", "1x", "1.5x", "2x", "3x", "4x"},
                        hizYazi(k.hiz), s -> { k.hiz = Float.parseFloat(s.replace("x", "")); oynaticiAyarla(); yenile(); });
                break;
            case "ses":
                secenekler("🔊 Bu klibin sesi" + (k.sesVar ? "" : " (bu videoda ses yok)"), new String[]{"Açık", "Kapalı"},
                        k.sessiz ? "Kapalı" : "Açık", s -> { k.sessiz = "Kapalı".equals(s); oynaticiAyarla(); yenile(); });
                break;
            case "dondur":
                secenekler("🔄 Döndür (saat yönünde)", new String[]{"0°", "90°", "180°", "270°"},
                        k.dondur + "°", s -> { k.dondur = Integer.parseInt(s.replace("°", "")); yenile(); });
                aracPaneli.addView(yazi("Önizleme döndürülmez; sonuç dışa aktarırken döner.", 11, SOLUK, false));
                break;
            case "filtre":
                String[] adlar = {"Yok", "Siyah beyaz", "Canlı", "Soluk", "Parlak", "Kontrast", "Negatif"};
                secenekler("🎨 Filtre", adlar, filtreAdi(k.filtre), s -> { k.filtre = filtreKimligi(s); yenile(); });
                aracPaneli.addView(yazi("Filtre dışa aktarırken uygulanır.", 11, SOLUK, false));
                break;
            case "yazi": yaziPaneli(k); break;
            case "oran":
                secenekler("📐 Oran (tüm video)", new String[]{"Orijinal", "9:16", "16:9", "1:1"},
                        "orijinal".equals(proje.oran) ? "Orijinal" : proje.oran,
                        s -> { proje.oran = "Orijinal".equals(s) ? "orijinal" : s; yenile(); });
                aracPaneli.addView(yazi("9:16 dikey (kısa video), 16:9 yatay, 1:1 kare. Boşluklar siyah doldurulur.", 11, SOLUK, false));
                break;
            case "muzik": muzikPaneli(); break;
            default: break;
        }
    }

    private void kirpPaneli(Klip k) {
        aracPaneli.addView(yazi("✂️ Kırp: " + sure(k.basMs) + " – " + sure(k.sonMs) + " (kaynak " + sure(k.kaynakSureMs) + ")", 13, Color.WHITE, true));
        SeekBar bas = new SeekBar(this), son = new SeekBar(this);
        bas.setMax((int) k.kaynakSureMs);
        son.setMax((int) k.kaynakSureMs);
        bas.setProgress((int) k.basMs);
        son.setProgress((int) k.sonMs);
        TextView basYazi = yazi("Başlangıç", 11, SOLUK, false), sonYazi = yazi("Bitiş", 11, SOLUK, false);
        bas.setOnSeekBarChangeListener(new SeekBarDinleyici(p -> {
            k.basMs = Math.min(p, k.sonMs - 300);
            video.seekTo((int) k.basMs);
            basYazi.setText("Başlangıç " + sure(k.basMs));
        }, this::yenile));
        son.setOnSeekBarChangeListener(new SeekBarDinleyici(p -> {
            k.sonMs = Math.max(p, k.basMs + 300);
            video.seekTo((int) Math.max(k.basMs, k.sonMs - 500));
            sonYazi.setText("Bitiş " + sure(k.sonMs));
        }, this::yenile));
        aracPaneli.addView(basYazi);
        aracPaneli.addView(bas);
        aracPaneli.addView(sonYazi);
        aracPaneli.addView(son);
    }

    private void yaziPaneli(Klip k) {
        aracPaneli.addView(yazi("🔤 Yazı (bu klip boyunca görünür)", 13, Color.WHITE, true));
        LinearLayout s = satir();
        EditText giris = new EditText(this);
        giris.setText(k.yazi);
        giris.setHint("ör. Tatil 2026 ☀️");
        giris.setTextColor(Color.WHITE);
        giris.setHintTextColor(SOLUK);
        giris.setSingleLine(true);
        giris.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        s.addView(giris, new LinearLayout.LayoutParams(0, -2, 1));
        Button tamam = hapDugme("Uygula", true);
        tamam.setOnClickListener(v -> { k.yazi = giris.getText().toString().trim(); yenile(); });
        s.addView(tamam);
        aracPaneli.addView(s);
        secenekler(null, new String[]{"Üst", "Orta", "Alt"},
                "ust".equals(k.yaziKonum) ? "Üst" : "orta".equals(k.yaziKonum) ? "Orta" : "Alt",
                x -> { k.yaziKonum = "Üst".equals(x) ? "ust" : "Orta".equals(x) ? "orta" : "alt"; k.yazi = giris.getText().toString().trim(); yenile(); });
    }

    private void muzikPaneli() {
        aracPaneli.addView(yazi("🎵 Arka plan müziği" + (proje.muzik == null ? "" : ": " + proje.muzikAdi), 13, Color.WHITE, true));
        LinearLayout s = satir();
        Button sec = hapDugme(proje.muzik == null ? "Müzik seç" : "Değiştir", true);
        sec.setOnClickListener(v -> muzikSec());
        s.addView(sec);
        if (proje.muzik != null) {
            Button kaldir = hapDugme("Kaldır", false);
            kaldir.setOnClickListener(v -> { proje.muzik = null; proje.muzikAdi = null; yenile(); });
            s.addView(kaldir);
        }
        aracPaneli.addView(s);
        secenekler("Videoların kendi sesi", new String[]{"Açık", "Kapalı"}, proje.orijinalSes ? "Açık" : "Kapalı",
                x -> { proje.orijinalSes = "Açık".equals(x); oynaticiAyarla(); yenile(); });
        aracPaneli.addView(yazi("Müzik video boyunca tekrarlanır. Önizlemede çalmaz, dışa aktarınca eklenir.", 11, SOLUK, false));
    }

    interface Secim { void sec(String s); }

    private void secenekler(String baslik, String[] secenekler, String secili, Secim secim) {
        if (baslik != null) aracPaneli.addView(yazi(baslik, 13, Color.WHITE, true));
        HorizontalScrollView kaydir = new HorizontalScrollView(this);
        kaydir.setHorizontalScrollBarEnabled(false);
        LinearLayout s = satir();
        s.setPadding(0, dp(6), 0, dp(4));
        for (String x : secenekler) {
            Button d = hapDugme(x, x.equals(secili));
            d.setOnClickListener(v -> secim.sec(x));
            s.addView(d);
        }
        kaydir.addView(s);
        aracPaneli.addView(kaydir);
    }

    static String filtreAdi(String k) {
        switch (k) {
            case "siyah_beyaz": return "Siyah beyaz";
            case "canli": return "Canlı";
            case "soluk": return "Soluk";
            case "parlak": return "Parlak";
            case "kontrast": return "Kontrast";
            case "negatif": return "Negatif";
            default: return "Yok";
        }
    }

    static String filtreKimligi(String ad) {
        switch (ad) {
            case "Siyah beyaz": return "siyah_beyaz";
            case "Canlı": return "canli";
            case "Soluk": return "soluk";
            case "Parlak": return "parlak";
            case "Kontrast": return "kontrast";
            case "Negatif": return "negatif";
            default: return "yok";
        }
    }

    static String hizYazi(float h) {
        String s = h == (int) h ? String.valueOf((int) h) : String.valueOf(h);
        return s + "x";
    }

    // ------------------------------------------------------------ dışa aktarma

    private void disaAktarSor() {
        if (bosMu()) return;
        if (video.isPlaying()) { video.pause(); oynatDugme.setText("▶"); }
        String[] adlar = {"Otomatik (en çok 1080p)", "1080p", "720p (WhatsApp için iyi)", "480p (en küçük)"};
        int[] degerler = {0, 1080, 720, 480};
        int secim = 0;
        for (int n = 0; n < degerler.length; n++) if (degerler[n] == proje.kalite) secim = n;
        final int[] s = {secim};
        new AlertDialog.Builder(this)
                .setTitle("⬆️ Dışa aktar · " + sure(proje.toplamSureMs()))
                .setSingleChoiceItems(adlar, secim, (d, w) -> s[0] = w)
                .setPositiveButton("Dışa aktar", (d, w) -> { proje.kalite = degerler[s[0]]; disaAktar(); })
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    private void disaAktar() {
        File cikti = new File(getCacheDir(), "boru-video-cikti.mp4");
        //noinspection ResultOfMethodCallIgnored
        cikti.delete();
        Composition c;
        try {
            c = Disari.olustur(proje);
        } catch (Exception e) {
            hataGoster("Proje hazırlanamadı", e);
            return;
        }
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(dp(20), dp(16), dp(20), dp(8));
        ProgressBar cubuk = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        cubuk.setMax(100);
        TextView yuzde = new TextView(this);
        yuzde.setText("Hazırlanıyor…");
        kutu.addView(cubuk);
        kutu.addView(yuzde);
        final Transformer[] t = new Transformer[1];
        AlertDialog pencere = new AlertDialog.Builder(this)
                .setTitle("⬆️ Video hazırlanıyor")
                .setView(kutu)
                .setCancelable(false)
                .setNegativeButton("İptal", (d, w) -> { if (t[0] != null) t[0].cancel(); })
                .show();
        long bas = System.currentTimeMillis();
        t[0] = new Transformer.Builder(this)
                .addListener(new Transformer.Listener() {
                    @Override
                    public void onCompleted(Composition comp, ExportResult r) {
                        pencere.dismiss();
                        kaydet(cikti, (System.currentTimeMillis() - bas) / 1000);
                    }

                    @Override
                    public void onError(Composition comp, ExportResult r, ExportException e) {
                        pencere.dismiss();
                        hataGoster("Video oluşturulamadı (" + e.getErrorCodeName() + ")", e);
                    }
                })
                .build();
        ProgressHolder ph = new ProgressHolder();
        Runnable ilerleme = new Runnable() {
            @Override public void run() {
                if (!pencere.isShowing()) return;
                if (t[0].getProgress(ph) == Transformer.PROGRESS_STATE_AVAILABLE) {
                    cubuk.setProgress(ph.progress);
                    yuzde.setText("%" + ph.progress);
                }
                ana.postDelayed(this, 300);
            }
        };
        try {
            t[0].start(c, cikti.getAbsolutePath());
            ana.post(ilerleme);
        } catch (Exception e) {
            pencere.dismiss();
            hataGoster("Video oluşturulamadı", e);
        }
    }

    private void kaydet(File cikti, long saniye) {
        arka.execute(() -> {
            Uri hedef = null;
            String hata = null;
            try {
                String ad = "BORU-Video-" + new java.text.SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US)
                        .format(new java.util.Date()) + ".mp4";
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.MediaColumns.DISPLAY_NAME, ad);
                cv.put(MediaStore.MediaColumns.MIME_TYPE, "video/mp4");
                if (Build.VERSION.SDK_INT >= 29) {
                    cv.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_MOVIES + "/BÖRÜ Video");
                    cv.put(MediaStore.MediaColumns.IS_PENDING, 1);
                    hedef = getContentResolver().insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, cv);
                } else {
                    File klasor = new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MOVIES), "BÖRÜ Video");
                    //noinspection ResultOfMethodCallIgnored
                    klasor.mkdirs();
                    File f = new File(klasor, ad);
                    cv.put(MediaStore.MediaColumns.DATA, f.getAbsolutePath());
                    hedef = getContentResolver().insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, cv);
                }
                if (hedef == null) throw new IllegalStateException("Galeri kaydı oluşturulamadı");
                try (InputStream in = new FileInputStream(cikti); OutputStream out = getContentResolver().openOutputStream(hedef)) {
                    byte[] tampon = new byte[1 << 16];
                    int n;
                    while ((n = in.read(tampon)) > 0) out.write(tampon, 0, n);
                }
                if (Build.VERSION.SDK_INT >= 29) {
                    ContentValues bitti = new ContentValues();
                    bitti.put(MediaStore.MediaColumns.IS_PENDING, 0);
                    getContentResolver().update(hedef, bitti, null, null);
                }
            } catch (Exception e) {
                Log.w(ETIKET, "kaydedilemedi", e);
                hata = e.getMessage();
            }
            final Uri sonuc = hedef;
            final String h = hata;
            long boyutMb = cikti.length() / (1024 * 1024);
            ana.post(() -> {
                if (h != null) {
                    new AlertDialog.Builder(this).setTitle("Kaydedilemedi").setMessage(h).setPositiveButton("Tamam", null).show();
                    return;
                }
                new AlertDialog.Builder(this)
                        .setTitle("✅ Video hazır")
                        .setMessage("Galeri → Filmler/BÖRÜ Video klasörüne kaydedildi (" + Math.max(1, boyutMb) + " MB, " + saniye + " sn sürdü).")
                        .setPositiveButton("Paylaş", (d, w) -> paylas(sonuc))
                        .setNeutralButton("Aç", (d, w) -> ac(sonuc))
                        .setNegativeButton("Tamam", null)
                        .show();
            });
        });
    }

    private void paylas(Uri u) {
        Intent i = new Intent(Intent.ACTION_SEND).setType("video/mp4").putExtra(Intent.EXTRA_STREAM, u)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        startActivity(Intent.createChooser(i, "Videoyu paylaş"));
    }

    private void ac(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW).setDataAndType(u, "video/mp4")
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Video oynatıcı bulunamadı", Toast.LENGTH_SHORT).show();
        }
    }

    private void hataGoster(String baslik, Exception e) {
        Log.w(ETIKET, baslik, e);
        String ayrinti = e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage();
        new AlertDialog.Builder(this)
                .setTitle(baslik)
                .setMessage(ayrinti + "\n\nKaliteyi düşürmeyi ya da müziği/filtreyi kaldırmayı dene.")
                .setPositiveButton("Tamam", null)
                .show();
    }

    // ------------------------------------------------------------ yardımcılar

    static String sure(long ms) {
        long sn = Math.max(0, ms) / 1000;
        return String.format(Locale.US, "%d:%02d", sn / 60, sn % 60);
    }

    private int dp(int d) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, d, getResources().getDisplayMetrics());
    }

    private LinearLayout satir() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.HORIZONTAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }

    private TextView yazi(String metin, int sp, int renk, boolean kalin) {
        TextView t = new TextView(this);
        t.setText(metin);
        t.setTextSize(sp);
        t.setTextColor(renk);
        if (kalin) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private Button hapDugme(String metin, boolean birincil) {
        Button b = new Button(this);
        b.setText(metin);
        b.setAllCaps(false);
        b.setTextColor(Color.WHITE);
        b.setTextSize(13);
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        b.setPadding(dp(14), dp(6), dp(14), dp(6));
        b.setBackground(yuvarlak(birincil ? MAVI : KART, dp(18), birincil ? 0 : CIZGI));
        b.setStateListAnimator(null);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMargins(dp(3), 0, dp(3), 0);
        b.setLayoutParams(lp);
        return b;
    }

    private GradientDrawable yuvarlak(int renk, int yaricap, int kenar) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(renk);
        g.setCornerRadius(yaricap);
        if (kenar != 0) g.setStroke(dp(2), kenar);
        return g;
    }

    /** SeekBar: sürüklerken anlık, bırakınca son güncelleme. */
    static final class SeekBarDinleyici implements SeekBar.OnSeekBarChangeListener {
        interface Deger { void degisti(int p); }
        private final Deger deger;
        private final Runnable birakinca;
        SeekBarDinleyici(Deger deger, Runnable birakinca) { this.deger = deger; this.birakinca = birakinca; }
        @Override public void onProgressChanged(SeekBar s, int p, boolean k) { if (k) deger.degisti(p); }
        @Override public void onStartTrackingTouch(SeekBar s) {}
        @Override public void onStopTrackingTouch(SeekBar s) { birakinca.run(); }
    }
}
