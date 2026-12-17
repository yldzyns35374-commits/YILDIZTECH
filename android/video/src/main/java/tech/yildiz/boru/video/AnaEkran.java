package tech.yildiz.boru.video;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaMetadataRetriever;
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
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * BÖRÜ Video: üstte canlı önizleme, ortada zaman çizelgesi (klip şeridi), altta araçlar.
 * Tüm işlem telefonda yapılır; video hiçbir yere gönderilmez.
 */
public class AnaEkran extends Activity implements Onizleyici.Dinleyici {
    static final String DUZENLE = "tech.yildiz.boru.video.DUZENLE";
    private static final String ETIKET = "BORU_VIDEO";
    private static final int REQ_VIDEO = 1, REQ_MUZIK = 2;

    // BÖRÜ renkleri
    static final int ARKA = 0xFF050B1C, KART = 0xFF0C1836, KART2 = 0xFF13224A, MAVI = 0xFF2F8CFF,
            SOLUK = 0xFF9FB3D9, CIZGI = 0x404996FF;

    private final Proje proje = new Proje();
    private final Deque<Proje> gecmis = new ArrayDeque<>();
    private final ExecutorService arka = Executors.newSingleThreadExecutor();
    private final Handler ana = new Handler(Looper.getMainLooper());
    private final Runnable onizlemeYenile = this::onizlemeyiYenile;
    private int secili = -1;
    private String aracAdi;
    private JSONObject bekleyenAyar;

    private Onizleyici onizleyici;
    private FrameLayout onizlemeKutu;
    private LinearLayout bosDurum, serit, aracPaneli, aracIcerik, araclar;
    private TextView altBaslik, zamanYazi, basitRozet, onizlemeYazi, aracBaslik;
    private ImageView oynatIkon, geriAlIkon;
    private View disaDugme;
    private SeekBar konum;
    private boolean konumSurukleniyor;

    // ------------------------------------------------------------ yaşam döngüsü

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(ARKA);
        getWindow().setNavigationBarColor(ARKA);
        setContentView(arayuz());
        onizleyici = new Onizleyici(this, onizlemeKutu, this);
        yenile();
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
        onizleyici.durdur();
    }

    @Override
    protected void onDestroy() {
        onizleyici.birak();
        arka.shutdownNow();
        super.onDestroy();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (aracAdi != null) { aracGoster(null); return; }
        if (proje.klipler.isEmpty()) { super.onBackPressed(); return; }
        new AlertDialog.Builder(this)
                .setTitle("Çıkmak istediğine emin misin?")
                .setMessage("Dışa aktarmadığın düzenlemeler kaybolacak.")
                .setPositiveButton("Çık", (d, w) -> finish())
                .setNegativeButton("Düzenlemeye dön", null)
                .show();
    }

    @Override
    public void oynamaDegisti(boolean oynuyor) {
        oynatIkon.setImageResource(oynuyor ? R.drawable.ic_durdur : R.drawable.ic_oynat);
    }

    @Override
    public void basitModaGecildi(String neden) {
        basitRozet.setVisibility(View.VISIBLE);
        Toast.makeText(this, neden + ". Basit önizlemeye geçtim; dışa aktarılan video yine tüm efektleri içerir.", Toast.LENGTH_LONG).show();
        yenile();
    }

    // ------------------------------------------------------------ arayüz

    private View arayuz() {
        LinearLayout kok = new LinearLayout(this);
        kok.setOrientation(LinearLayout.VERTICAL);
        kok.setBackgroundColor(ARKA);
        kok.setOnApplyWindowInsetsListener((v, ic) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets s = ic.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                v.setPadding(s.left, s.top, s.right, s.bottom);
            } else {
                v.setPadding(ic.getSystemWindowInsetLeft(), ic.getSystemWindowInsetTop(),
                        ic.getSystemWindowInsetRight(), ic.getSystemWindowInsetBottom());
            }
            return ic;
        });

        // Üst çubuk
        LinearLayout ust = satir();
        ust.setPadding(dp(16), dp(10), dp(12), dp(8));
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.ic_launcher_on);
        GradientDrawable logoArka = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{0xFF0A1A44, 0xFF1E6BEA});
        logoArka.setCornerRadius(dp(11));
        logo.setBackground(logoArka);
        ust.addView(logo, new LinearLayout.LayoutParams(dp(38), dp(38)));
        LinearLayout baslik = new LinearLayout(this);
        baslik.setOrientation(LinearLayout.VERTICAL);
        baslik.setPadding(dp(12), 0, 0, 0);
        TextView ad = yazi("BÖRÜ Video", 18, Color.WHITE, true);
        ad.setLetterSpacing(0.02f);
        baslik.addView(ad);
        altBaslik = yazi("", 12, SOLUK, false);
        altBaslik.setSingleLine(true);
        altBaslik.setEllipsize(android.text.TextUtils.TruncateAt.END);
        baslik.addView(altBaslik);
        ust.addView(baslik, new LinearLayout.LayoutParams(0, -2, 1));
        geriAlIkon = ikonDugme(R.drawable.ic_geri, "Geri al", v -> geriAl());
        ust.addView(geriAlIkon);
        disaDugme = hapIkonlu(R.drawable.ic_disa, "Dışa aktar", true);
        disaDugme.setOnClickListener(v -> disaAktarSor());
        ust.addView(disaDugme);
        kok.addView(ust);

        // Önizleme kartı
        onizlemeKutu = new FrameLayout(this);
        onizlemeKutu.setBackground(yuvarlak(Color.BLACK, dp(18), 0));
        Onizleyici.yuvarlat(onizlemeKutu, dp(18));
        bosDurum = new LinearLayout(this);
        bosDurum.setOrientation(LinearLayout.VERTICAL);
        bosDurum.setGravity(Gravity.CENTER);
        ImageView ekleDaire = new ImageView(this);
        ekleDaire.setImageResource(R.drawable.ic_ekle);
        ekleDaire.setPadding(dp(18), dp(18), dp(18), dp(18));
        ekleDaire.setBackground(yuvarlak(MAVI, dp(36), 0));
        bosDurum.addView(ekleDaire, new LinearLayout.LayoutParams(dp(72), dp(72)));
        TextView b1 = yazi("Video ekle", 17, Color.WHITE, true);
        b1.setPadding(0, dp(14), 0, dp(4));
        b1.setGravity(Gravity.CENTER);
        bosDurum.addView(b1);
        TextView b2 = yazi("Birden çok video seçebilirsin; sırayla birleştirilir.", 13, SOLUK, false);
        b2.setGravity(Gravity.CENTER);
        b2.setPadding(dp(24), 0, dp(24), 0);
        bosDurum.addView(b2);
        bosDurum.setOnClickListener(v -> videoSec());
        onizlemeKutu.addView(bosDurum, new FrameLayout.LayoutParams(-1, -1));
        onizlemeYazi = yazi("", 17, Color.WHITE, true);
        onizlemeYazi.setBackground(yuvarlak(0x99000000, dp(6), 0));
        onizlemeYazi.setPadding(dp(8), dp(2), dp(8), dp(2));
        onizlemeYazi.setVisibility(View.GONE);
        onizlemeKutu.addView(onizlemeYazi, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER_HORIZONTAL | Gravity.BOTTOM));
        basitRozet = yazi("Basit önizleme", 11, Color.WHITE, false);
        basitRozet.setBackground(yuvarlak(0x99000000, dp(10), 0));
        basitRozet.setPadding(dp(8), dp(3), dp(8), dp(3));
        basitRozet.setVisibility(View.GONE);
        FrameLayout.LayoutParams rp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.END);
        rp.setMargins(dp(10), dp(10), dp(10), dp(10));
        onizlemeKutu.addView(basitRozet, rp);
        LinearLayout.LayoutParams op = new LinearLayout.LayoutParams(-1, 0, 1);
        op.setMargins(dp(12), dp(2), dp(12), dp(6));
        kok.addView(onizlemeKutu, op);
        onizlemeKutu.addOnLayoutChangeListener((v, l, t, r, bt, ol, ot, or, ob) -> {
            if (onizleyici != null && (r - l != or - ol || bt - t != ob - ot)) onizleyici.boyutla();
        });

        // Oynatma satırı
        LinearLayout oynat = satir();
        oynat.setPadding(dp(14), dp(2), dp(14), dp(2));
        oynatIkon = new ImageView(this);
        oynatIkon.setImageResource(R.drawable.ic_oynat);
        oynatIkon.setPadding(dp(10), dp(10), dp(10), dp(10));
        oynatIkon.setBackground(yuvarlak(KART2, dp(22), 0));
        oynatIkon.setContentDescription("Oynat / durdur");
        oynatIkon.setOnClickListener(v -> { if (proje.klipler.isEmpty()) videoSec(); else onizleyici.oynatDurdur(); });
        oynat.addView(oynatIkon, new LinearLayout.LayoutParams(dp(44), dp(44)));
        konum = new SeekBar(this);
        konum.setProgressTintList(ColorStateList.valueOf(MAVI));
        konum.setThumbTintList(ColorStateList.valueOf(Color.WHITE));
        konum.setProgressBackgroundTintList(ColorStateList.valueOf(0x553D5A99));
        konum.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean kullanici) { if (kullanici) onizleyici.git(p); }
            @Override public void onStartTrackingTouch(SeekBar s) { konumSurukleniyor = true; }
            @Override public void onStopTrackingTouch(SeekBar s) { konumSurukleniyor = false; }
        });
        oynat.addView(konum, new LinearLayout.LayoutParams(0, -2, 1));
        zamanYazi = yazi("0:00 / 0:00", 12, SOLUK, false);
        zamanYazi.setFontFeatureSettings("tnum");
        oynat.addView(zamanYazi);
        kok.addView(oynat);

        // Zaman çizelgesi
        HorizontalScrollView seritKaydir = new HorizontalScrollView(this);
        seritKaydir.setHorizontalScrollBarEnabled(false);
        serit = satir();
        serit.setPadding(dp(12), dp(8), dp(12), dp(8));
        seritKaydir.addView(serit);
        kok.addView(seritKaydir);

        // Araç paneli (başlıklı alt sayfa)
        aracPaneli = new LinearLayout(this);
        aracPaneli.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable sayfa = new GradientDrawable();
        sayfa.setColor(KART);
        sayfa.setCornerRadii(new float[]{dp(20), dp(20), dp(20), dp(20), 0, 0, 0, 0});
        aracPaneli.setBackground(sayfa);
        aracPaneli.setPadding(dp(16), dp(10), dp(10), dp(12));
        LinearLayout baslikSatiri = satir();
        aracBaslik = yazi("", 14, Color.WHITE, true);
        baslikSatiri.addView(aracBaslik, new LinearLayout.LayoutParams(0, -2, 1));
        baslikSatiri.addView(ikonDugme(R.drawable.ic_kapat, "Kapat", v -> aracGoster(null)));
        aracPaneli.addView(baslikSatiri);
        aracIcerik = new LinearLayout(this);
        aracIcerik.setOrientation(LinearLayout.VERTICAL);
        aracPaneli.addView(aracIcerik);
        aracPaneli.setVisibility(View.GONE);
        kok.addView(aracPaneli, new LinearLayout.LayoutParams(-1, -2));

        // Araç çubuğu
        HorizontalScrollView aracKaydir = new HorizontalScrollView(this);
        aracKaydir.setHorizontalScrollBarEnabled(false);
        aracKaydir.setBackgroundColor(KART);
        araclar = satir();
        araclar.setPadding(dp(6), dp(8), dp(6), dp(8));
        arac(R.drawable.ic_kirp, "Kırp", "kirp");
        arac(R.drawable.ic_bol, "Böl", "bol");
        arac(R.drawable.ic_hiz, "Hız", "hiz");
        arac(R.drawable.ic_ses, "Ses", "ses");
        arac(R.drawable.ic_efekt, "Efekt", "efekt");
        arac(R.drawable.ic_filtre, "Filtre", "filtre");
        arac(R.drawable.ic_yazi, "Yazı", "yazi");
        arac(R.drawable.ic_gecis, "Geçiş", "gecis");
        arac(R.drawable.ic_dondur, "Döndür", "dondur");
        arac(R.drawable.ic_oran, "Oran", "oran");
        arac(R.drawable.ic_muzik, "Müzik", "muzik");
        arac(R.drawable.ic_cogalt, "Çoğalt", "cogalt");
        arac(R.drawable.ic_sol, "Sola", "sola");
        arac(R.drawable.ic_sag, "Sağa", "saga");
        arac(R.drawable.ic_sil, "Sil", "sil");
        aracKaydir.addView(araclar);
        kok.addView(aracKaydir);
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
            if (a.has("efekt")) k.efekt = a.optString("efekt", "yok");
            if (a.has("yazi")) {
                k.yazi = a.optString("yazi", "");
                k.yaziKonum = a.optString("yazi_konum", "alt");
            }
        }
        if (a.has("oran")) proje.oran = a.optString("oran", "orijinal");
        if (a.has("kalite")) proje.kalite = a.optInt("kalite", 0);
        if (a.has("gecis")) proje.gecis = a.optString("gecis", "yok");
        Toast.makeText(this, "BÖRÜ'nün hazırladığı ayarlar uygulandı. Önizlemeden kontrol edebilirsin.", Toast.LENGTH_LONG).show();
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
            gecmiseKaydet();
            proje.muzik = uriler.get(0);
            proje.muzikAdi = dosyaAdi(uriler.get(0));
            projeDegisti();
        }
    }

    private void klipleriEkle(List<Uri> uriler) {
        Toast.makeText(this, "Videolar hazırlanıyor…", Toast.LENGTH_SHORT).show();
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
                    Toast.makeText(this, "Bu dosya açılamadı: " + String.join(", ", hatalar), Toast.LENGTH_LONG).show();
                    return;
                }
                if (!hatalar.isEmpty()) {
                    Toast.makeText(this, "Bazı dosyalar açılamadı, onları atladım: " + String.join(", ", hatalar), Toast.LENGTH_LONG).show();
                }
                gecmiseKaydet();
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
                int h = dp(72);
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

    // ------------------------------------------------------------ geri al ve güncelleme

    /** Değişiklikten önce çağrılır: geri alınabilsin. */
    private void gecmiseKaydet() {
        gecmis.push(proje.kopya());
        while (gecmis.size() > 40) gecmis.removeLast();
    }

    private void geriAl() {
        if (gecmis.isEmpty()) {
            Toast.makeText(this, "Geri alınacak bir şey yok", Toast.LENGTH_SHORT).show();
            return;
        }
        proje.yukle(gecmis.pop());
        secili = Math.min(secili, proje.klipler.size() - 1);
        if (secili < 0 && !proje.klipler.isEmpty()) secili = 0;
        projeDegisti();
    }

    /** Proje değişti: arayüzü hemen, önizlemeyi kısa bir beklemeyle yenile. */
    private void projeDegisti() {
        yenile();
        ana.removeCallbacks(onizlemeYenile);
        ana.postDelayed(onizlemeYenile, 250);
    }

    private void onizlemeyiYenile() {
        onizleyici.guncelle(proje, secili);
    }

    private Klip seciliKlip() {
        return secili >= 0 && secili < proje.klipler.size() ? proje.klipler.get(secili) : null;
    }

    /** Klibi seç ve başına git. */
    private void sec(int n) {
        secili = proje.klipler.isEmpty() ? -1 : Math.max(0, Math.min(n, proje.klipler.size() - 1));
        onizleyici.guncelle(proje, secili);
        if (secili >= 0) onizleyici.git(proje.baslangicMs(secili));
        yenile();
    }

    /** Çıktı konumundaki klip ve o klibin kaynak zamanı: {klip, kaynakMs}. */
    private long[] konumdakiKlip(long ms) {
        long t = 0;
        for (int i = 0; i < proje.klipler.size(); i++) {
            Klip k = proje.klipler.get(i);
            if (ms < t + k.sureMs() || i == proje.klipler.size() - 1) {
                long yerel = Math.max(0, Math.min(k.sureMs(), ms - t));
                return new long[]{i, k.basMs + (long) (yerel * k.hiz)};
            }
            t += k.sureMs();
        }
        return new long[]{-1, 0};
    }

    private void zamanlayici() {
        onizleyici.tik();
        if (!proje.klipler.isEmpty()) {
            long poz = onizleyici.konumMs(), toplam = proje.toplamSureMs();
            if (!konumSurukleniyor) {
                konum.setMax((int) toplam);
                konum.setProgress((int) poz);
            }
            zamanYazi.setText(sure(poz) + " / " + sure(toplam));
            // oynarken çalan klip seçili görünsün
            if (onizleyici.oynuyor() && !onizleyici.basitMi()) {
                int i = (int) konumdakiKlip(poz)[0];
                if (i >= 0 && i != secili) {
                    secili = i;
                    seridiCiz();
                    if (aracAdi != null) aracGoster(aracAdi);
                }
            }
        }
        ana.postDelayed(this::zamanlayici, 100);
    }

    // ------------------------------------------------------------ çizim

    private void yenile() {
        boolean bos = proje.klipler.isEmpty();
        bosDurum.setVisibility(bos ? View.VISIBLE : View.GONE);
        disaDugme.setEnabled(!bos);
        disaDugme.setAlpha(bos ? 0.45f : 1f);
        geriAlIkon.setAlpha(gecmis.isEmpty() ? 0.35f : 1f);
        altBaslik.setText(bos ? "İnternetsiz, telefonda düzenle"
                : proje.klipler.size() + " klip · " + sure(proje.toplamSureMs())
                + ("orijinal".equals(proje.oran) ? "" : " · " + proje.oran));
        if (bos) {
            zamanYazi.setText("0:00 / 0:00");
            konum.setProgress(0);
        }
        seridiCiz();
        onizlemeYazisi();
        aracGoster(aracAdi);
    }

    private void seridiCiz() {
        serit.removeAllViews();
        for (int n = 0; n < proje.klipler.size(); n++) {
            Klip k = proje.klipler.get(n);
            final int sira = n;
            if (n > 0 && !"yok".equals(proje.gecis)) {
                ImageView g = new ImageView(this);
                g.setImageResource(R.drawable.ic_gecis);
                g.setPadding(dp(4), dp(4), dp(4), dp(4));
                g.setBackground(yuvarlak(MAVI, dp(11), 0));
                g.setOnClickListener(v -> aracSecildi("gecis"));
                LinearLayout.LayoutParams gp = new LinearLayout.LayoutParams(dp(22), dp(22));
                gp.setMargins(dp(-14), 0, dp(-8), 0);
                g.setElevation(dp(2));
                serit.addView(g, gp);
            }
            FrameLayout kart = new FrameLayout(this);
            boolean sec = n == secili;
            kart.setBackground(yuvarlak(KART2, dp(10), sec ? Color.WHITE : 0));
            kart.setPadding(dp(sec ? 2 : 0), dp(sec ? 2 : 0), dp(sec ? 2 : 0), dp(sec ? 2 : 0));
            ImageView resim = new ImageView(this);
            resim.setScaleType(ImageView.ScaleType.CENTER_CROP);
            if (k.kucukResim != null) resim.setImageBitmap(k.kucukResim);
            Onizleyici.yuvarlat(resim, dp(8));
            int genislik = (int) Math.max(dp(64), Math.min(dp(220), dp(16) * (k.sureMs() / 1000f)));
            kart.addView(resim, new FrameLayout.LayoutParams(genislik, dp(56)));
            StringBuilder bilgi = new StringBuilder(sure(k.sureMs()));
            if (k.hiz != 1f) bilgi.append(" · ").append(hizYazi(k.hiz));
            TextView sureYazi = yazi(bilgi.toString(), 10, Color.WHITE, true);
            sureYazi.setBackground(yuvarlak(0xAA000000, dp(6), 0));
            sureYazi.setPadding(dp(5), dp(1), dp(5), dp(1));
            FrameLayout.LayoutParams sp = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.END);
            sp.setMargins(0, 0, dp(4), dp(4));
            kart.addView(sureYazi, sp);
            LinearLayout isaretler = satir();
            if (k.sessiz) isaretler.addView(kucukIkon(R.drawable.ic_sessiz));
            if (!"yok".equals(k.efekt)) isaretler.addView(kucukIkon(R.drawable.ic_efekt));
            if (!"yok".equals(k.filtre)) isaretler.addView(kucukIkon(R.drawable.ic_filtre));
            if (!k.yazi.isEmpty()) isaretler.addView(kucukIkon(R.drawable.ic_yazi));
            FrameLayout.LayoutParams ip = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START);
            ip.setMargins(dp(4), dp(4), 0, 0);
            kart.addView(isaretler, ip);
            kart.setOnClickListener(v -> sec(sira));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, dp(6), 0);
            serit.addView(kart, lp);
        }
        ImageView ekle = new ImageView(this);
        ekle.setImageResource(R.drawable.ic_ekle);
        ekle.setPadding(dp(16), dp(16), dp(16), dp(16));
        ekle.setBackground(yuvarlak(0x222F8CFF, dp(10), CIZGI));
        ekle.setContentDescription("Video ekle");
        ekle.setOnClickListener(v -> videoSec());
        serit.addView(ekle, new LinearLayout.LayoutParams(dp(56), dp(56)));
        if (proje.muzik != null) {
            LinearLayout m = satir();
            m.setPadding(dp(10), dp(6), dp(12), dp(6));
            m.setBackground(yuvarlak(0x332F8CFF, dp(10), 0));
            m.addView(kucukIkon(R.drawable.ic_muzik));
            TextView mad = yazi(" " + kisalt(proje.muzikAdi, 18), 11, Color.WHITE, false);
            m.addView(mad);
            m.setOnClickListener(v -> aracSecildi("muzik"));
            LinearLayout.LayoutParams mp = new LinearLayout.LayoutParams(-2, -2);
            mp.setMargins(dp(8), 0, 0, 0);
            serit.addView(m, mp);
        }
    }

    /** Basit önizlemede yazı katmanı (gelişmiş modda yazı videonun içinde görünür). */
    private void onizlemeYazisi() {
        Klip k = seciliKlip();
        if (k == null || k.yazi.isEmpty() || !onizleyici.basitMi()) {
            onizlemeYazi.setVisibility(View.GONE);
            return;
        }
        onizlemeYazi.setText(k.yazi);
        FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) onizlemeYazi.getLayoutParams();
        lp.gravity = Gravity.CENTER_HORIZONTAL | ("ust".equals(k.yaziKonum) ? Gravity.TOP
                : "orta".equals(k.yaziKonum) ? Gravity.CENTER_VERTICAL : Gravity.BOTTOM);
        lp.setMargins(dp(10), dp(16), dp(10), dp(16));
        onizlemeYazi.setLayoutParams(lp);
        onizlemeYazi.setVisibility(View.VISIBLE);
    }

    // ------------------------------------------------------------ araçlar

    private void arac(int ikon, String ad, String kimlik) {
        LinearLayout d = new LinearLayout(this);
        d.setOrientation(LinearLayout.VERTICAL);
        d.setGravity(Gravity.CENTER);
        d.setPadding(dp(12), dp(6), dp(12), dp(6));
        ImageView i = new ImageView(this);
        i.setImageResource(ikon);
        i.setImageTintList(ColorStateList.valueOf(Color.WHITE));
        d.addView(i, new LinearLayout.LayoutParams(dp(24), dp(24)));
        TextView t = yazi(ad, 11, SOLUK, false);
        t.setPadding(0, dp(4), 0, 0);
        t.setSingleLine(true);
        d.addView(t, new LinearLayout.LayoutParams(-2, -2));
        d.setTag(kimlik);
        d.setContentDescription(ad);
        d.setOnClickListener(v -> aracSecildi(kimlik));
        araclar.addView(d);
    }

    private void aracSecildi(String kimlik) {
        Klip k = seciliKlip();
        boolean projeAraci = "oran".equals(kimlik) || "muzik".equals(kimlik) || "gecis".equals(kimlik);
        if (k == null && !projeAraci) {
            Toast.makeText(this, "Önce bir video ekleyelim", Toast.LENGTH_SHORT).show();
            videoSec();
            return;
        }
        switch (kimlik) {
            case "bol": bol(); return;
            case "cogalt":
                gecmiseKaydet();
                proje.klipler.add(secili + 1, k.kopya());
                secili++;
                projeDegisti();
                Toast.makeText(this, "Klip çoğaltıldı", Toast.LENGTH_SHORT).show();
                return;
            case "sola":
                if (secili > 0) { gecmiseKaydet(); proje.klipler.add(secili - 1, proje.klipler.remove(secili)); secili--; projeDegisti(); }
                return;
            case "saga":
                if (secili < proje.klipler.size() - 1) { gecmiseKaydet(); proje.klipler.add(secili + 1, proje.klipler.remove(secili)); secili++; projeDegisti(); }
                return;
            case "sil":
                gecmiseKaydet();
                proje.klipler.remove(secili);
                secili = Math.min(secili, proje.klipler.size() - 1);
                projeDegisti();
                Toast.makeText(this, "Klip silindi (↶ ile geri alabilirsin)", Toast.LENGTH_SHORT).show();
                return;
            default:
                aracGoster(kimlik.equals(aracAdi) ? null : kimlik);
        }
    }

    private void bol() {
        long[] yer = konumdakiKlip(onizleyici.konumMs());
        int i = (int) yer[0];
        if (i < 0) return;
        Klip k = proje.klipler.get(i);
        long kaynak = yer[1];
        if (kaynak <= k.basMs + 300 || kaynak >= k.sonMs - 300) {
            Toast.makeText(this, "Bölmek istediğin ana git, sonra Böl'e dokun", Toast.LENGTH_LONG).show();
            return;
        }
        gecmiseKaydet();
        Klip ikinci = k.kopya();
        k.sonMs = kaynak;
        ikinci.basMs = kaynak;
        proje.klipler.add(i + 1, ikinci);
        secili = i + 1;
        projeDegisti();
        Toast.makeText(this, "Klip ikiye bölündü", Toast.LENGTH_SHORT).show();
    }

    private void aracGoster(String kimlik) {
        aracAdi = kimlik;
        for (int n = 0; n < araclar.getChildCount(); n++) {
            LinearLayout v = (LinearLayout) araclar.getChildAt(n);
            boolean aktif = kimlik != null && kimlik.equals(v.getTag());
            v.setBackground(aktif ? yuvarlak(0x262F8CFF, dp(12), 0) : null);
            ((ImageView) v.getChildAt(0)).setImageTintList(ColorStateList.valueOf(aktif ? MAVI : Color.WHITE));
            ((TextView) v.getChildAt(1)).setTextColor(aktif ? Color.WHITE : SOLUK);
        }
        aracIcerik.removeAllViews();
        Klip k = seciliKlip();
        boolean projeAraci = "oran".equals(kimlik) || "muzik".equals(kimlik) || "gecis".equals(kimlik);
        if (kimlik == null || (k == null && !projeAraci)) {
            aracPaneli.setVisibility(View.GONE);
            return;
        }
        aracPaneli.setVisibility(View.VISIBLE);
        switch (kimlik) {
            case "kirp":
                aracBaslik.setText("Kırp");
                kirpPaneli(k);
                break;
            case "hiz":
                aracBaslik.setText("Hız");
                secenekler(new String[]{"0.25x", "0.5x", "0.75x", "1x", "1.5x", "2x", "3x", "4x"}, hizYazi(k.hiz),
                        s -> { gecmiseKaydet(); k.hiz = Float.parseFloat(s.replace("x", "")); projeDegisti(); });
                not("Hız değişince ses tonu korunur.");
                break;
            case "ses":
                aracBaslik.setText("Bu klibin sesi");
                secenekler(new String[]{"Açık", "Kapalı"}, k.sessiz ? "Kapalı" : "Açık",
                        s -> { gecmiseKaydet(); k.sessiz = "Kapalı".equals(s); projeDegisti(); });
                if (!k.sesVar) not("Bu videoda ses kaydı yok.");
                break;
            case "efekt":
                aracBaslik.setText("Efekt");
                secenekler(Efektler.EFEKT_ADLARI, Efektler.ad(Efektler.EFEKTLER, Efektler.EFEKT_ADLARI, k.efekt),
                        s -> { gecmiseKaydet(); k.efekt = Efektler.kimlik(Efektler.EFEKTLER, Efektler.EFEKT_ADLARI, s); projeDegisti(); });
                not("Yakınlaş/Uzaklaş: yavaş kamera hareketi · Nabız: ritimli büyüme · Sarsıntı: el kamerası · Ayna: yatay çevirme · Rüya: yumuşak bulanıklık · Işık: ritimli parlama");
                break;
            case "filtre":
                aracBaslik.setText("Filtre");
                secenekler(FILTRE_ADLARI, filtreAdi(k.filtre), s -> { gecmiseKaydet(); k.filtre = filtreKimligi(s); projeDegisti(); });
                break;
            case "yazi":
                aracBaslik.setText("Yazı");
                yaziPaneli(k);
                break;
            case "gecis":
                aracBaslik.setText("Klipler arası geçiş");
                secenekler(Efektler.GECIS_ADLARI, Efektler.ad(Efektler.GECISLER, Efektler.GECIS_ADLARI, proje.gecis),
                        s -> { gecmiseKaydet(); proje.gecis = Efektler.kimlik(Efektler.GECISLER, Efektler.GECIS_ADLARI, s); projeDegisti(); });
                not("Tüm klip geçişlerine uygulanır. Kararma videonun başına ve sonuna da yumuşak giriş/çıkış ekler.");
                break;
            case "dondur":
                aracBaslik.setText("Döndür");
                secenekler(new String[]{"0°", "90°", "180°", "270°"}, k.dondur + "°",
                        s -> { gecmiseKaydet(); k.dondur = Integer.parseInt(s.replace("°", "")); projeDegisti(); });
                not("Saat yönünde döndürür.");
                break;
            case "oran":
                aracBaslik.setText("En-boy oranı");
                secenekler(new String[]{"Orijinal", "9:16", "16:9", "1:1"}, "orijinal".equals(proje.oran) ? "Orijinal" : proje.oran,
                        s -> { gecmiseKaydet(); proje.oran = "Orijinal".equals(s) ? "orijinal" : s; projeDegisti(); });
                not("9:16 dikey (kısa video) · 16:9 yatay · 1:1 kare. Boş kalan yerler siyah olur.");
                break;
            case "muzik":
                aracBaslik.setText("Müzik");
                muzikPaneli();
                break;
            default: break;
        }
    }

    private void kirpPaneli(Klip k) {
        TextView aralik = yazi(sure(k.basMs) + " – " + sure(k.sonMs) + "   (video " + sure(k.kaynakSureMs) + ")", 13, SOLUK, false);
        aracIcerik.addView(aralik);
        SeekBar bas = kaydirici((int) k.kaynakSureMs, (int) k.basMs), son = kaydirici((int) k.kaynakSureMs, (int) k.sonMs);
        bas.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            k.basMs = Math.min(p, k.sonMs - 300);
            aralik.setText(sure(k.basMs) + " – " + sure(k.sonMs) + "   (video " + sure(k.kaynakSureMs) + ")");
        }, () -> { projeDegisti(); ana.postDelayed(() -> onizleyici.git(proje.baslangicMs(secili)), 300); }));
        son.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            k.sonMs = Math.max(p, k.basMs + 300);
            aralik.setText(sure(k.basMs) + " – " + sure(k.sonMs) + "   (video " + sure(k.kaynakSureMs) + ")");
        }, () -> { projeDegisti(); ana.postDelayed(() -> onizleyici.git(proje.baslangicMs(secili) + Math.max(0, k.sureMs() - 1500)), 300); }));
        aracIcerik.addView(yazi("Başlangıç", 11, SOLUK, false));
        aracIcerik.addView(bas);
        aracIcerik.addView(yazi("Bitiş", 11, SOLUK, false));
        aracIcerik.addView(son);
    }

    private void yaziPaneli(Klip k) {
        LinearLayout s = satir();
        EditText giris = new EditText(this);
        giris.setText(k.yazi);
        giris.setHint("Yazını buraya yaz");
        giris.setTextColor(Color.WHITE);
        giris.setHintTextColor(SOLUK);
        giris.setBackgroundTintList(ColorStateList.valueOf(MAVI));
        giris.setSingleLine(true);
        giris.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        s.addView(giris, new LinearLayout.LayoutParams(0, -2, 1));
        Button tamam = hapDugme("Uygula", true);
        tamam.setOnClickListener(v -> { gecmiseKaydet(); k.yazi = giris.getText().toString().trim(); projeDegisti(); });
        s.addView(tamam);
        aracIcerik.addView(s);
        secenekler(new String[]{"Üstte", "Ortada", "Altta"},
                "ust".equals(k.yaziKonum) ? "Üstte" : "orta".equals(k.yaziKonum) ? "Ortada" : "Altta",
                x -> {
                    gecmiseKaydet();
                    k.yaziKonum = "Üstte".equals(x) ? "ust" : "Ortada".equals(x) ? "orta" : "alt";
                    k.yazi = giris.getText().toString().trim();
                    projeDegisti();
                });
    }

    private void muzikPaneli() {
        LinearLayout s = satir();
        s.addView(yazi(proje.muzik == null ? "Henüz müzik yok" : kisalt(proje.muzikAdi, 28), 13, Color.WHITE, false),
                new LinearLayout.LayoutParams(0, -2, 1));
        Button sec = hapDugme(proje.muzik == null ? "Müzik seç" : "Değiştir", true);
        sec.setOnClickListener(v -> muzikSec());
        s.addView(sec);
        if (proje.muzik != null) {
            Button kaldir = hapDugme("Kaldır", false);
            kaldir.setOnClickListener(v -> { gecmiseKaydet(); proje.muzik = null; proje.muzikAdi = null; projeDegisti(); });
            s.addView(kaldir);
        }
        aracIcerik.addView(s);
        aracIcerik.addView(yazi("Videoların kendi sesi", 12, SOLUK, false));
        secenekler(new String[]{"Açık", "Kapalı"}, proje.orijinalSes ? "Açık" : "Kapalı",
                x -> { gecmiseKaydet(); proje.orijinalSes = "Açık".equals(x); projeDegisti(); });
        not("Müzik video boyunca tekrarlanır.");
    }

    interface Secim { void sec(String s); }

    private void secenekler(String[] secenekler, String secili, Secim secim) {
        HorizontalScrollView kaydir = new HorizontalScrollView(this);
        kaydir.setHorizontalScrollBarEnabled(false);
        LinearLayout s = satir();
        s.setPadding(0, dp(8), 0, dp(6));
        for (String x : secenekler) {
            Button d = hapDugme(x, x.equals(secili));
            d.setOnClickListener(v -> secim.sec(x));
            s.addView(d);
        }
        kaydir.addView(s);
        aracIcerik.addView(kaydir);
    }

    private void not(String metin) {
        TextView t = yazi(metin, 11, SOLUK, false);
        t.setPadding(0, dp(2), 0, 0);
        aracIcerik.addView(t);
    }

    static final String[] FILTRELER = {"yok", "siyah_beyaz", "sepya", "sicak", "soguk", "canli", "soluk", "parlak", "kontrast", "negatif"};
    static final String[] FILTRE_ADLARI = {"Yok", "Siyah beyaz", "Sepya", "Sıcak", "Soğuk", "Canlı", "Soluk", "Parlak", "Kontrast", "Negatif"};

    static String filtreAdi(String k) { return Efektler.ad(FILTRELER, FILTRE_ADLARI, k); }

    static String filtreKimligi(String ad) { return Efektler.kimlik(FILTRELER, FILTRE_ADLARI, ad); }

    static String hizYazi(float h) {
        return (h == (int) h ? String.valueOf((int) h) : String.valueOf(h)) + "x";
    }

    // ------------------------------------------------------------ dışa aktarma

    private void disaAktarSor() {
        if (proje.klipler.isEmpty()) return;
        onizleyici.durdur();
        String[] adlar = {"Otomatik (en çok 1080p)", "1080p · yüksek kalite", "720p · WhatsApp için ideal", "480p · en küçük dosya"};
        int[] degerler = {0, 1080, 720, 480};
        int secim = 0;
        for (int n = 0; n < degerler.length; n++) if (degerler[n] == proje.kalite) secim = n;
        final int[] s = {secim};
        new AlertDialog.Builder(this)
                .setTitle("Dışa aktar · " + sure(proje.toplamSureMs()))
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
                .setTitle("Videon hazırlanıyor")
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
                        .setTitle("Videon hazır 🎉")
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
                .setMessage(ayrinti + "\n\nKaliteyi düşürmeyi ya da müziği/efekti kaldırmayı deneyebilirsin.")
                .setPositiveButton("Tamam", null)
                .show();
    }

    // ------------------------------------------------------------ yardımcılar

    static String sure(long ms) {
        long sn = Math.max(0, ms) / 1000;
        return String.format(Locale.US, "%d:%02d", sn / 60, sn % 60);
    }

    private static String kisalt(String s, int n) {
        if (s == null) return "";
        return s.length() <= n ? s : s.substring(0, n - 1) + "…";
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
        t.setTypeface(Typeface.create(kalin ? "sans-serif-medium" : "sans-serif", Typeface.NORMAL));
        return t;
    }

    private Button hapDugme(String metin, boolean birincil) {
        Button b = new Button(this);
        b.setText(metin);
        b.setAllCaps(false);
        b.setTextColor(birincil ? Color.WHITE : 0xFFDCE6FF);
        b.setTextSize(13);
        b.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        b.setPadding(dp(16), dp(8), dp(16), dp(8));
        b.setBackground(yuvarlak(birincil ? MAVI : KART2, dp(20), birincil ? 0 : CIZGI));
        b.setStateListAnimator(null);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMargins(dp(3), 0, dp(3), 0);
        b.setLayoutParams(lp);
        return b;
    }

    private LinearLayout hapIkonlu(int ikon, String metin, boolean birincil) {
        LinearLayout l = satir();
        l.setPadding(dp(12), dp(8), dp(16), dp(8));
        l.setBackground(yuvarlak(birincil ? MAVI : KART2, dp(20), 0));
        ImageView i = new ImageView(this);
        i.setImageResource(ikon);
        l.addView(i, new LinearLayout.LayoutParams(dp(18), dp(18)));
        TextView t = yazi(metin, 13, Color.WHITE, true);
        t.setPadding(dp(6), 0, 0, 0);
        l.addView(t);
        l.setContentDescription(metin);
        return l;
    }

    private ImageView ikonDugme(int ikon, String aciklama, View.OnClickListener tik) {
        ImageView i = new ImageView(this);
        i.setImageResource(ikon);
        i.setPadding(dp(10), dp(10), dp(10), dp(10));
        i.setContentDescription(aciklama);
        i.setOnClickListener(tik);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(44), dp(44));
        lp.setMargins(0, 0, dp(4), 0);
        i.setLayoutParams(lp);
        return i;
    }

    private ImageView kucukIkon(int ikon) {
        ImageView i = new ImageView(this);
        i.setImageResource(ikon);
        i.setPadding(dp(2), dp(2), dp(2), dp(2));
        i.setBackground(yuvarlak(0xAA000000, dp(6), 0));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(16), dp(16));
        lp.setMargins(0, 0, dp(3), 0);
        i.setLayoutParams(lp);
        return i;
    }

    private SeekBar kaydirici(int max, int deger) {
        SeekBar s = new SeekBar(this);
        s.setMax(max);
        s.setProgress(deger);
        s.setProgressTintList(ColorStateList.valueOf(MAVI));
        s.setThumbTintList(ColorStateList.valueOf(Color.WHITE));
        return s;
    }

    private GradientDrawable yuvarlak(int renk, int yaricap, int kenar) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(renk);
        g.setCornerRadius(yaricap);
        if (kenar != 0) g.setStroke(dp(2), kenar);
        return g;
    }

    /** SeekBar: dokununca geçmişe kaydet, sürüklerken anlık, bırakınca son güncelleme. */
    static final class SeekBarDinleyici implements SeekBar.OnSeekBarChangeListener {
        interface Deger { void degisti(int p); }
        private final Runnable basta, birakinca;
        private final Deger deger;
        SeekBarDinleyici(Runnable basta, Deger deger, Runnable birakinca) {
            this.basta = basta;
            this.deger = deger;
            this.birakinca = birakinca;
        }
        @Override public void onProgressChanged(SeekBar s, int p, boolean k) { if (k) deger.degisti(p); }
        @Override public void onStartTrackingTouch(SeekBar s) { basta.run(); }
        @Override public void onStopTrackingTouch(SeekBar s) { birakinca.run(); }
    }
}
