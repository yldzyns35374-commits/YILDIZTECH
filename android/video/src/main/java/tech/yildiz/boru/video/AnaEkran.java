package tech.yildiz.boru.video;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.Manifest;
import android.content.ClipData;
import android.content.pm.PackageManager;
import android.media.MediaPlayer;
import android.media.MediaMetadataRetriever;
import android.media.MediaRecorder;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.widget.ScrollView;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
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
import androidx.media3.transformer.DefaultEncoderFactory;
import androidx.media3.transformer.VideoEncoderSettings;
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
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * BÖRÜ Video: üstte canlı önizleme, ortada zaman çizelgesi (klip şeridi), altta araçlar.
 * Tüm işlem telefonda yapılır; video hiçbir yere gönderilmez.
 */
public class AnaEkran extends Activity implements Onizleyici.Dinleyici {
    static final String DUZENLE = "tech.yildiz.boru.video.DUZENLE";
    private static final String ETIKET = "BORU_VIDEO";
    private static final int REQ_VIDEO = 1, REQ_MUZIK = 2, REQ_FOTO = 3, REQ_UST = 4, REQ_SES = 5,
            REQ_ALTYAZI = 6, REQ_MIKROFON = 7, REQ_ARKA_RESIM = 8;
    static final String ALTYAZI_EYLEMI = "tech.yildiz.boru.ALTYAZI", BORU_PAKETI = "tech.yildiz.boru";

    // BÖRÜ renkleri
    static final int ARKA = 0xFF050B1C, KART = 0xFF0C1836, KART2 = 0xFF13224A, MAVI = 0xFF2F8CFF,
            SOLUK = 0xFF9FB3D9, CIZGI = 0x404996FF;

    private final Proje proje = new Proje();
    private final Deque<Proje> gecmis = new ArrayDeque<>();
    private final Deque<Proje> yinelenecek = new ArrayDeque<>();
    /** Geçiş panelinde düzenlenen sınır: bu klipten sonrakine geçiş (-1 = tüm geçişler). */
    private int gecisSinir = -1;
    private final ExecutorService arka = Executors.newSingleThreadExecutor();
    private final Handler ana = new Handler(Looper.getMainLooper());
    private final Runnable onizlemeYenile = this::onizlemeyiYenile;
    private final Runnable otomatikKayit = this::kaydetSessiz;
    private int secili = -1;
    private String aracAdi;
    private int seciliKatman = -1;
    private JSONObject bekleyenAyar;

    private Onizleyici onizleyici;
    private FrameLayout onizlemeKutu;
    private FrameLayout katmanKutu;
    private LinearLayout bosDurum, projelerListesi, serit, aracPaneli, aracIcerik, araclar;
    private TextView altBaslik, zamanYazi, basitRozet, aracBaslik;
    private ImageView oynatIkon, geriAlIkon, yineleIkon;
    private View disaDugme;
    // zaman çizelgesi
    private FrameLayout zamanKutu, cizelge;
    private View cizgi;
    private HorizontalScrollView zamanKaydir;
    private TextView kirpEtiketi;
    private float pxSaniye;
    private int kenar;
    private boolean otomatikKaydirma, dokunuluyor;
    private long sonKullaniciKaydirma, sonGit;
    private ScaleGestureDetector yakinlastirma;
    private final Map<Uri, List<Bitmap>> kareOnbellek = new HashMap<>();
    private int seciliSes = -1, seciliUst = -1;
    private String bekleyenSablon;
    /** 🎤 Yeni otomatik altyazıların karaoke türü (son seçilen; ilk kez "vurgu"). */
    private String karaokeTuru = "vurgu";
    // seslendirme
    private MediaRecorder kaydedici;
    private File kayitDosyasi;
    private long kayitBasMs, kayitBasZaman;
    private MediaPlayer denemeCalar;

    // ------------------------------------------------------------ yaşam döngüsü

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(ARKA);
        getWindow().setNavigationBarColor(ARKA);
        pxSaniye = dp(56);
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
    protected void onResume() {
        super.onResume();
        if (internettenDonus) {
            internettenDonus = false;
            ana.postDelayed(() -> new AlertDialog.Builder(this)
                    .setTitle("İndirdiğin sesi ekleyelim mi?")
                    .setMessage("İndirilenler klasöründen seçebilirsin.")
                    .setPositiveButton("Seç", (d, w) -> muzikSec())
                    .setNegativeButton("Sonra", null)
                    .show(), 300);
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (kaydedici != null) kayitBitir(true);
        onizleyici.durdur();
        if (dinleyiciCalar != null) dinlemeyiBitir();
        kaydetSessiz();
    }

    @Override
    protected void onDestroy() {
        if (kaydedici != null) kayitBitir(false);
        if (denemeCalar != null) denemeCalar.release();
        onizleyici.birak();
        if (okuyucu != null) okuyucu.shutdown();
        arka.shutdownNow();
        super.onDestroy();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (aracAdi != null) { aracGoster(null); return; }
        if (proje.klipler.isEmpty()) { super.onBackPressed(); return; }
        // Proje kendiliğinden kaydedilir; geri tuşu projeler ekranına döner
        kaydetSessiz();
        yeniProje();
        Toast.makeText(this, "Proje kaydedildi", Toast.LENGTH_SHORT).show();
    }

    @Override
    public void oynamaDegisti(boolean oynuyor) {
        oynatIkon.setImageResource(oynuyor ? R.drawable.ic_durdur : R.drawable.ic_oynat);
    }

    @Override
    public void katmanlarOnizlenemedi() {
        Toast.makeText(this, "Bulanık arka plan ve üst video bu telefonda canlı önizlenemiyor; dışa aktarılan videoda olacak.",
                Toast.LENGTH_LONG).show();
    }

    @Override
    public void basitModaGecildi(String neden) {
        basitRozet.setVisibility(View.VISIBLE);
        Toast.makeText(this, "Basit önizlemeye geçtim (nedeni için rozete dokun). Dışa aktarılan video yine tüm efektleri içerir.", Toast.LENGTH_LONG).show();
        yenile();
    }

    // ------------------------------------------------------------ projeler (taslaklar)

    /** Değişiklikten bir saniye sonra arka planda kaydet. */
    private void kaydetSessiz() {
        ana.removeCallbacks(otomatikKayit);
        if (proje.klipler.isEmpty()) return;
        try {
            Taslaklar.kaydet(this, proje);
        } catch (Exception e) {
            Log.w(ETIKET, "proje kaydedilemedi", e);
        }
    }

    private void yeniProje() {
        onizleyici.durdur();
        proje.temizle();
        gecmis.clear();
        yinelenecek.clear();
        seciliKatman = -1;
        aracAdi = null;
        sec(-1);
    }

    private String projeAdi(Taslaklar.Ozet o) {
        if (o.ad != null && !o.ad.isEmpty()) return o.ad;
        return "Proje · " + new java.text.SimpleDateFormat("d MMM HH:mm", new Locale("tr")).format(new java.util.Date(o.degisti));
    }

    private void projelerPenceresi() {
        kaydetSessiz();
        List<Taslaklar.Ozet> l = Taslaklar.listele(this);
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(dp(12), dp(8), dp(12), dp(4));
        android.widget.ScrollView kaydir = new android.widget.ScrollView(this);
        kaydir.addView(kutu);
        AlertDialog pencere = new AlertDialog.Builder(this)
                .setTitle("Projelerim")
                .setView(kaydir)
                .setPositiveButton("＋ Yeni proje", (d, w) -> { yeniProje(); videoSec(); })
                .setNegativeButton("Kapat", null)
                .create();
        if (l.isEmpty()) {
            TextView t = yazi("Henüz kayıtlı proje yok. Düzenlediğin videolar burada kendiliğinden saklanır.", 13, SOLUK, false);
            t.setPadding(dp(8), dp(8), dp(8), dp(8));
            kutu.addView(t);
        }
        for (Taslaklar.Ozet o : l) kutu.addView(projeSatiri(o, pencere));
        pencere.show();
    }

    /** Projeler listesindeki bir satır: kapak, ad, süre; dokun → aç, uzun bas → yeniden adlandır / sil. */
    private View projeSatiri(Taslaklar.Ozet o, AlertDialog pencere) {
        LinearLayout r = satir();
        r.setPadding(dp(8), dp(8), dp(8), dp(8));
        r.setBackground(yuvarlak(KART2, dp(12), 0));
        ImageView kapak = new ImageView(this);
        kapak.setScaleType(ImageView.ScaleType.CENTER_CROP);
        if (o.kapak != null) kapak.setImageBitmap(o.kapak);
        else kapak.setImageResource(R.drawable.ic_resim);
        kapak.setBackground(yuvarlak(KART, dp(8), 0));
        Onizleyici.yuvarlat(kapak, dp(8));
        r.addView(kapak, new LinearLayout.LayoutParams(dp(56), dp(40)));
        LinearLayout metin = new LinearLayout(this);
        metin.setOrientation(LinearLayout.VERTICAL);
        metin.setPadding(dp(12), 0, 0, 0);
        TextView ad = yazi(projeAdi(o), 14, Color.WHITE, true);
        ad.setSingleLine(true);
        ad.setEllipsize(android.text.TextUtils.TruncateAt.END);
        metin.addView(ad);
        metin.addView(yazi(o.klipSayisi + " klip · " + sure(o.sureMs), 12, SOLUK, false));
        r.addView(metin, new LinearLayout.LayoutParams(0, -2, 1));
        r.setOnClickListener(v -> { if (pencere != null) pencere.dismiss(); projeAc(o.kimlik); });
        r.setOnLongClickListener(v -> { projeSecenekleri(o, pencere); return true; });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(4), 0, dp(4));
        r.setLayoutParams(lp);
        return r;
    }

    private void projeSecenekleri(Taslaklar.Ozet o, AlertDialog pencere) {
        new AlertDialog.Builder(this)
                .setTitle(projeAdi(o))
                .setItems(new String[]{"Aç", "Yeniden adlandır", "Sil"}, (d, w) -> {
                    if (w == 0) { if (pencere != null) pencere.dismiss(); projeAc(o.kimlik); }
                    else if (w == 1) yenidenAdlandir(o, pencere);
                    else new AlertDialog.Builder(this)
                            .setTitle("Proje silinsin mi?")
                            .setMessage("Yalnızca düzenleme kaydı silinir; galerideki videoların ve dışa aktardıkların yerinde kalır.")
                            .setPositiveButton("Sil", (d2, w2) -> {
                                Taslaklar.sil(this, o.kimlik);
                                if (o.kimlik.equals(proje.kimlik)) proje.kimlik = null;
                                if (pencere != null) pencere.dismiss();
                                projeleriListele();
                                Toast.makeText(this, "Proje silindi", Toast.LENGTH_SHORT).show();
                            })
                            .setNegativeButton("Vazgeç", null)
                            .show();
                })
                .show();
    }

    private void yenidenAdlandir(Taslaklar.Ozet o, AlertDialog pencere) {
        EditText giris = new EditText(this);
        giris.setText(o.ad == null ? "" : o.ad);
        giris.setSingleLine(true);
        giris.setHint("Proje adı");
        FrameLayout f = new FrameLayout(this);
        f.setPadding(dp(20), dp(8), dp(20), 0);
        f.addView(giris);
        new AlertDialog.Builder(this)
                .setTitle("Yeniden adlandır")
                .setView(f)
                .setPositiveButton("Kaydet", (d, w) -> {
                    String ad = giris.getText().toString().trim();
                    try {
                        Taslaklar.yenidenAdlandir(this, o.kimlik, ad);
                        if (o.kimlik.equals(proje.kimlik)) proje.ad = ad.isEmpty() ? null : ad;
                    } catch (Exception e) {
                        Log.w(ETIKET, "ad değiştirilemedi", e);
                    }
                    if (pencere != null) pencere.dismiss();
                    projeleriListele();
                })
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    /** Kayıtlı projeyi açar: dosyalar yeniden okunur, düzenlemeler üstüne uygulanır. */
    private void projeAc(String kimlik) {
        if (kimlik.equals(proje.kimlik) && !proje.klipler.isEmpty()) return;
        kaydetSessiz();
        Toast.makeText(this, "Proje açılıyor…", Toast.LENGTH_SHORT).show();
        arka.execute(() -> {
            Proje yeni = new Proje();
            int kayip = 0;
            try {
                org.json.JSONObject j = Taslaklar.oku(this, kimlik);
                yeni.ayarlariOku(j);
                org.json.JSONArray k = j.optJSONArray("klipler");
                for (int i = 0; k != null && i < k.length(); i++) {
                    org.json.JSONObject kj = k.getJSONObject(i);
                    try {
                        Klip x = Medya.klipOku(this, Uri.parse(kj.getString("uri")), dp(72));
                        x.uygula(kj);
                        yeni.klipler.add(x);
                    } catch (Exception e) {
                        kayip++;
                    }
                }
                org.json.JSONArray u = j.optJSONArray("ustler");
                for (int i = 0; u != null && i < u.length(); i++) {
                    org.json.JSONObject uj = u.getJSONObject(i);
                    try {
                        UstKatman x = UstKatman.klipten(Medya.klipOku(this, Uri.parse(uj.getString("uri")), dp(72)));
                        x.uygula(uj);
                        yeni.ustler.add(x);
                    } catch (Exception e) {
                        kayip++;
                    }
                }
            } catch (Exception e) {
                Log.w(ETIKET, "proje açılamadı", e);
            }
            yeni.kimlik = kimlik;
            final int kayipSayi = kayip;
            ana.post(() -> {
                if (yeni.klipler.isEmpty()) {
                    new AlertDialog.Builder(this).setTitle("Proje açılamadı")
                            .setMessage("Bu projedeki videolara artık erişilemiyor (silinmiş ya da taşınmış olabilir).")
                            .setPositiveButton("Tamam", null).show();
                    return;
                }
                onizleyici.durdur();
                proje.yukle(yeni);
                gecmis.clear();
                yinelenecek.clear();
                seciliKatman = -1;
                seciliSes = -1;
                seciliUst = -1;
                sec(0);
                kareleriYukle(proje.klipler);
                if (kayipSayi > 0) Toast.makeText(this, kayipSayi + " dosyaya artık erişilemiyor, onları atladım", Toast.LENGTH_LONG).show();
            });
        });
    }

    /** Boş ekrandaki "Son projeler" listesi. */
    private void projeleriListele() {
        if (projelerListesi == null) return;
        projelerListesi.removeAllViews();
        if (!proje.klipler.isEmpty()) return;
        List<Taslaklar.Ozet> l = Taslaklar.listele(this);
        if (l.isEmpty()) return;
        LinearLayout bas = satir();
        ImageView klasor = new ImageView(this);
        klasor.setImageResource(R.drawable.ic_proje);
        klasor.setImageTintList(ColorStateList.valueOf(SOLUK));
        bas.addView(klasor, new LinearLayout.LayoutParams(dp(18), dp(18)));
        TextView baslik = yazi("  Son projeler", 13, Color.WHITE, true);
        bas.addView(baslik, new LinearLayout.LayoutParams(0, -2, 1));
        TextView tumu = yazi(l.size() > 3 ? "Tümü (" + l.size() + ")" : "Tümü", 13, MAVI, true);
        tumu.setPadding(dp(8), dp(4), dp(4), dp(4));
        tumu.setOnClickListener(v -> projelerPenceresi());
        bas.addView(tumu);
        projelerListesi.addView(bas);
        for (int i = 0; i < Math.min(3, l.size()); i++) projelerListesi.addView(projeSatiri(l.get(i), null));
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
        ust.setPadding(dp(14), dp(10), dp(12), dp(8));
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.ic_launcher_on);
        GradientDrawable logoArka = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{0xFF0A1A44, 0xFF1E6BEA});
        logoArka.setCornerRadius(dp(11));
        logo.setBackground(logoArka);
        logo.setContentDescription("Projelerim");
        logo.setOnClickListener(v -> projelerPenceresi());
        ust.addView(logo, new LinearLayout.LayoutParams(dp(36), dp(36)));
        LinearLayout baslik = new LinearLayout(this);
        baslik.setOrientation(LinearLayout.VERTICAL);
        baslik.setPadding(dp(10), 0, 0, 0);
        TextView ad = yazi("BÖRÜ Video", 16, Color.WHITE, true);
        ad.setSingleLine(true);
        ad.setLetterSpacing(0.02f);
        baslik.addView(ad);
        altBaslik = yazi("", 12, SOLUK, false);
        altBaslik.setSingleLine(true);
        altBaslik.setEllipsize(android.text.TextUtils.TruncateAt.END);
        baslik.addView(altBaslik);
        ust.addView(baslik, new LinearLayout.LayoutParams(0, -2, 1));
        geriAlIkon = ikonDugme(R.drawable.ic_geri, "Geri al", v -> geriAl());
        geriAlIkon.setPadding(dp(7), dp(7), dp(7), dp(7));
        geriAlIkon.setLayoutParams(new LinearLayout.LayoutParams(dp(34), dp(34)));
        ust.addView(geriAlIkon);
        yineleIkon = ikonDugme(R.drawable.ic_yinele, "Yinele", v -> yinele());
        yineleIkon.setPadding(dp(7), dp(7), dp(7), dp(7));
        LinearLayout.LayoutParams yp = new LinearLayout.LayoutParams(dp(34), dp(34));
        yp.setMargins(0, 0, dp(6), 0);
        yineleIkon.setLayoutParams(yp);
        ust.addView(yineleIkon);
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
        TextView b2 = yazi("Video ve fotoğrafları birlikte seçebilirsin; sırayla birleştirilir.", 13, SOLUK, false);
        b2.setGravity(Gravity.CENTER);
        b2.setPadding(dp(24), 0, dp(24), dp(10));
        bosDurum.addView(b2);
        LinearLayout baslat = satir();
        baslat.setGravity(Gravity.CENTER);
        View slayt = hapIkonlu(R.drawable.ic_resim, "Fotoğraflardan", false);
        slayt.setOnClickListener(v -> medyaSec(true));
        baslat.addView(slayt, new LinearLayout.LayoutParams(-2, -2));
        View sablon = hapIkonlu(R.drawable.ic_sablon, "Şablonla başla", false);
        sablon.setOnClickListener(v -> sablonSec());
        LinearLayout.LayoutParams sp0 = new LinearLayout.LayoutParams(-2, -2);
        sp0.setMargins(dp(8), 0, 0, 0);
        baslat.addView(sablon, sp0);
        bosDurum.addView(baslat, new LinearLayout.LayoutParams(-2, -2));
        projelerListesi = new LinearLayout(this);
        projelerListesi.setOrientation(LinearLayout.VERTICAL);
        projelerListesi.setPadding(dp(16), dp(18), dp(16), 0);
        bosDurum.addView(projelerListesi, new LinearLayout.LayoutParams(-1, -2));
        TextView imza = yazi("BÖRÜ Video · Geliştirici: Yunex Teknoloji\nGeleceği geliştiriyoruz", 11, 0x889FB3D9, false);
        imza.setGravity(Gravity.CENTER);
        imza.setPadding(0, dp(18), 0, 0);
        bosDurum.addView(imza, new LinearLayout.LayoutParams(-1, -2));
        ekleDaire.setOnClickListener(v -> videoSec());
        b1.setOnClickListener(v -> videoSec());
        onizlemeKutu.addView(bosDurum, new FrameLayout.LayoutParams(-1, -1));
        katmanKutu = new FrameLayout(this);
        onizlemeKutu.addView(katmanKutu, new FrameLayout.LayoutParams(-1, -1));
        basitRozet = yazi("Basit önizleme", 11, Color.WHITE, false);
        basitRozet.setBackground(yuvarlak(0x99000000, dp(10), 0));
        basitRozet.setPadding(dp(8), dp(3), dp(8), dp(3));
        basitRozet.setVisibility(View.GONE);
        basitRozet.setOnClickListener(v -> new AlertDialog.Builder(this)
                .setTitle("Basit önizleme")
                .setMessage("Bu telefonda canlı önizleme açılamadı; klipler ve müzik yine sırayla oynar, "
                        + "efekt ve filtreler yalnızca dışa aktarılan videoda görünür.\n\nNeden: "
                        + onizleyici.basitNeden())
                .setPositiveButton("Kopyala", (d, w) -> {
                    android.content.ClipboardManager pano = (android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                    pano.setPrimaryClip(android.content.ClipData.newPlainText("BÖRÜ Video", "BÖRÜ Video önizleme: " + onizleyici.basitNeden()));
                    Toast.makeText(this, "Kopyalandı", Toast.LENGTH_SHORT).show();
                })
                .setNegativeButton("Tamam", null)
                .show());
        FrameLayout.LayoutParams rp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.END);
        rp.setMargins(dp(10), dp(10), dp(10), dp(10));
        onizlemeKutu.addView(basitRozet, rp);
        LinearLayout.LayoutParams op = new LinearLayout.LayoutParams(-1, 0, 1);
        op.setMargins(dp(12), dp(2), dp(12), dp(6));
        kok.addView(onizlemeKutu, op);
        onizlemeKutu.addOnLayoutChangeListener((v, l, t, r, bt, ol, ot, or, ob) -> {
            if (onizleyici != null && (r - l != or - ol || bt - t != ob - ot)) {
                onizleyici.boyutla();
                v.post(this::katmanlariCiz);
            }
        });

        // Oynatma satırı: süre · oynat · sığdır
        LinearLayout oynat = satir();
        oynat.setPadding(dp(16), dp(2), dp(12), dp(2));
        zamanYazi = yazi("0:00 / 0:00", 12, SOLUK, false);
        zamanYazi.setFontFeatureSettings("tnum");
        oynat.addView(zamanYazi, new LinearLayout.LayoutParams(0, -2, 1));
        oynatIkon = new ImageView(this);
        oynatIkon.setImageResource(R.drawable.ic_oynat);
        oynatIkon.setPadding(dp(10), dp(10), dp(10), dp(10));
        oynatIkon.setBackground(yuvarlak(KART2, dp(22), 0));
        oynatIkon.setContentDescription("Oynat / durdur");
        oynatIkon.setOnClickListener(v -> {
            if (proje.klipler.isEmpty()) { videoSec(); return; }
            if (kaydedici != null) { kayitBitir(true); return; }
            onizleyici.oynatDurdur();
        });
        oynat.addView(oynatIkon, new LinearLayout.LayoutParams(dp(44), dp(44)));
        LinearLayout sag = satir();
        sag.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        TextView sigdir = yazi("Sığdır", 12, Color.WHITE, false);
        sigdir.setPadding(dp(10), dp(5), dp(10), dp(5));
        sigdir.setBackground(yuvarlak(KART2, dp(12), 0));
        sigdir.setContentDescription("Zaman çizelgesini ekrana sığdır");
        sigdir.setOnClickListener(v -> cizelgeyiSigdir());
        sag.addView(sigdir);
        oynat.addView(sag, new LinearLayout.LayoutParams(0, -2, 1));
        kok.addView(oynat);

        // Zaman çizelgesi: ortada sabit oynatma çizgisi, altından kayan çizelge
        zamanKutu = new FrameLayout(this);
        zamanKaydir = new HorizontalScrollView(this);
        zamanKaydir.setHorizontalScrollBarEnabled(false);
        zamanKaydir.setOverScrollMode(View.OVER_SCROLL_NEVER);
        cizelge = new FrameLayout(this);
        cizelge.setClipChildren(false);
        zamanKaydir.addView(cizelge, new FrameLayout.LayoutParams(-2, -2));
        zamanKutu.addView(zamanKaydir, new FrameLayout.LayoutParams(-1, -2));
        cizgi = new View(this);
        cizgi.setBackgroundColor(Color.WHITE);
        cizgi.setElevation(dp(3));
        zamanKutu.addView(cizgi, new FrameLayout.LayoutParams(dp(2), dp(CETVEL_DP + KART_DP), Gravity.CENTER_HORIZONTAL));
        View cizgiBas = new View(this);
        cizgiBas.setBackground(yuvarlak(Color.WHITE, dp(5), 0));
        cizgiBas.setElevation(dp(3));
        zamanKutu.addView(cizgiBas, new FrameLayout.LayoutParams(dp(10), dp(10), Gravity.CENTER_HORIZONTAL | Gravity.TOP));
        kirpEtiketi = yazi("", 12, Color.WHITE, true);
        kirpEtiketi.setBackground(yuvarlak(0xE6000000, dp(8), 0));
        kirpEtiketi.setPadding(dp(8), dp(3), dp(8), dp(3));
        kirpEtiketi.setVisibility(View.GONE);
        kirpEtiketi.setElevation(dp(4));
        zamanKutu.addView(kirpEtiketi, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER_HORIZONTAL | Gravity.BOTTOM));
        ImageView ekle = new ImageView(this);
        ekle.setImageResource(R.drawable.ic_ekle);
        ekle.setPadding(dp(9), dp(9), dp(9), dp(9));
        ekle.setBackground(yuvarlak(MAVI, dp(12), 0));
        ekle.setElevation(dp(4));
        ekle.setContentDescription("Video ya da fotoğraf ekle");
        ekle.setOnClickListener(v -> videoSec());
        FrameLayout.LayoutParams ep = new FrameLayout.LayoutParams(dp(40), dp(40), Gravity.END | Gravity.TOP);
        ep.setMargins(0, dp(CETVEL_DP) + dp(10), dp(10), 0);
        zamanKutu.addView(ekle, ep);
        kok.addView(zamanKutu, new LinearLayout.LayoutParams(-1, -2));
        zamanKutu.addOnLayoutChangeListener((v, l, t, r, bt, ol, ot, or, ob) -> {
            if (r - l != or - ol) {
                kenar = (r - l) / 2;
                seridiCiz();
                long konum = onizleyici == null ? 0 : onizleyici.konumMs();
                zamanKaydir.post(() -> otomatikKaydir(konum));
            }
        });
        yakinlastirma = new ScaleGestureDetector(this, new ScaleGestureDetector.SimpleOnScaleGestureListener() {
            @Override public boolean onScale(ScaleGestureDetector d) {
                long t = cizgiZamani();
                pxSaniye = Math.max(dp(10), Math.min(dp(400), pxSaniye * d.getScaleFactor()));
                seridiCiz();
                zamanKaydir.post(() -> otomatikKaydir(t));
                return true;
            }
        });
        zamanKaydir.setOnTouchListener((v, e) -> {
            yakinlastirma.onTouchEvent(e);
            int eylem = e.getActionMasked();
            if (eylem == MotionEvent.ACTION_DOWN) {
                dokunuluyor = true;
                if (onizleyici.oynuyor() && kaydedici == null) onizleyici.durdur();
            } else if (eylem == MotionEvent.ACTION_UP || eylem == MotionEvent.ACTION_CANCEL) {
                dokunuluyor = false;
                sonKullaniciKaydirma = SystemClock.uptimeMillis();
            }
            return yakinlastirma.isInProgress() || e.getPointerCount() > 1;
        });
        zamanKaydir.setOnScrollChangeListener((v, x, y, ox, oy) -> {
            if (otomatikKaydirma || proje.klipler.isEmpty()) return;
            long simdi = SystemClock.uptimeMillis();
            sonKullaniciKaydirma = simdi;
            long t = Math.max(0, Math.min(proje.toplamSureMs(), (long) (x / pxSaniye * 1000)));
            zamanYazi.setText(sureOndalik(t) + " / " + sure(proje.toplamSureMs()));
            ana.removeCallbacks(gecikmeliGit);
            if (simdi - sonGit > 70) {
                sonGit = simdi;
                onizleyici.git(t);
            }
            ana.postDelayed(gecikmeliGit, 90);
        });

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
        // uzun paneller kaydırılır; önizleme küçülüp kaybolmasın
        ScrollView aracKaydirma = new ScrollView(this) {
            @Override protected void onMeasure(int w, int h) {
                super.onMeasure(w, View.MeasureSpec.makeMeasureSpec(dp(250), View.MeasureSpec.AT_MOST));
            }
        };
        aracKaydirma.addView(aracIcerik);
        aracPaneli.addView(aracKaydirma);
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
        arac(R.drawable.ic_bosluk, "Boşlukları kes", "bosluk");
        arac(R.drawable.ic_hiz, "Hız", "hiz");
        arac(R.drawable.ic_ses, "Ses", "ses");
        arac(R.drawable.ic_mikrofon, "Seslendir", "kayit");
        arac(R.drawable.ic_oku, "Oku", "oku");
        arac(R.drawable.ic_zil, "Ses efekti", "sesefekti");
        arac(R.drawable.ic_efekt, "Efekt", "efekt");
        arac(R.drawable.ic_filtre, "Filtre", "filtre");
        arac(R.drawable.ic_ayarla, "Ayarla", "ayarla");
        arac(R.drawable.ic_kadraj, "Kadraj", "kadraj");
        arac(R.drawable.ic_yazi, "Yazı", "yazi");
        arac(R.drawable.ic_cikartma, "Çıkartma", "cikartma");
        arac(R.drawable.ic_altyazi, "Altyazı", "altyazi");
        arac(R.drawable.ic_sablon, "Şablon", "sablon");
        arac(R.drawable.ic_gecis, "Geçiş", "gecis");
        arac(R.drawable.ic_pip, "Üst video", "ust");
        arac(R.drawable.ic_arka, "Arka plan", "arka");
        arac(R.drawable.ic_kisi, "Arkayı sil", "arkasil");
        arac(R.drawable.ic_kar, "Donuk kare", "donuk");
        arac(R.drawable.ic_ters, "Ters", "ters");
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
            boolean slayt = bekleyenAyar.optBoolean("slayt", false);
            if (uriler.isEmpty() && proje.klipler.isEmpty()) {
                ana.postDelayed(() -> medyaSec(slayt), 300);
            } else if (uriler.isEmpty()) {
                // açık bir proje var: BÖRÜ'nün ayarları ona mı, yeni projeye mi?
                JSONObject ayar = bekleyenAyar;
                new AlertDialog.Builder(this)
                        .setTitle("BÖRÜ'nün ayarları")
                        .setMessage("Açık projene mi uygulayayım, yoksa yeni bir proje mi başlatalım? (Açık proje kaydedildi.)")
                        .setPositiveButton("Yeni proje", (d, w) -> {
                            kaydetSessiz();
                            yeniProje();
                            bekleyenAyar = ayar;
                            medyaSec(slayt);
                        })
                        .setNegativeButton("Açık projeye", (d, w) -> {
                            gecmiseKaydet();
                            bekleyenAyar = ayar;
                            ayarlariUygula(proje.klipler);
                            bekleyenSablonuUygula();
                            projeDegisti();
                        })
                        .show();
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
            if (a.has("ses")) k.ses = (float) Math.max(0, Math.min(2, a.optDouble("ses", 100) / 100));
            if (k.resim && a.has("foto_sn")) k.sonMs = sinirla((long) (a.optDouble("foto_sn") * 1000), 1000, Klip.FOTO_AZAMI_MS);
            if (a.has("hiz")) k.hiz = (float) Math.max(0.25, Math.min(4, a.optDouble("hiz", 1)));
            if (a.has("dondur")) k.dondur = ((a.optInt("dondur") % 360) + 360) % 360 / 90 * 90;
            if ("yatay".equals(a.optString("ayna"))) k.aynaYatay = true;
            if ("dikey".equals(a.optString("ayna"))) k.aynaDikey = true;
            String rg = a.optString("renk_gecisi");
            if ("sb_renkli".equals(rg)) {
                k.ayarSon = k.ayar.clone();
                k.ayar[2] = -1f;   // başta renksiz, sonda renkli
                k.ayarSon[2] = Math.max(0f, k.ayarSon[2]);
            } else if ("aksam".equals(rg)) {
                k.ayarSon = k.ayar.clone();
                k.ayarSon[0] = k.ayar[0] - 0.25f;
                k.ayarSon[3] = Math.min(1f, k.ayar[3] + 0.6f);
            }
            if (a.has("filtre")) k.filtre = a.optString("filtre", "yok");
            if (a.has("efekt")) k.efekt = a.optString("efekt", "yok");
            if (a.has("egri") && !k.resim) k.hizEgri = a.optString("egri", "yok");
            JSONObject ayar = a.optJSONObject("ayar");
            if (ayar != null) {
                for (int i = 0; i < Renk.AYARLAR.length; i++) {
                    if (ayar.has(Renk.AYARLAR[i])) k.ayar[i] = (float) Math.max(-1, Math.min(1, ayar.optDouble(Renk.AYARLAR[i]) / 100));
                }
            }
            if ("doldur".equals(a.optString("kadraj"))) k.kadrajOlcek = doldurmaOlcegi(k);
            if (a.has("ses_efekti") && java.util.Arrays.asList(SesDegistir.EFEKTLER).contains(a.optString("ses_efekti"))) {
                k.sesEfekti = a.optString("ses_efekti");
            }
            if (a.has("gurultu") && java.util.Arrays.asList(Gurultu.DUZEYLER).contains(a.optString("gurultu"))) {
                k.gurultu = a.optString("gurultu");
            }
            String as = a.optString("arka_sil");
            if (!as.isEmpty() && !"saydam".equals(as) && !"resim".equals(as)
                    && java.util.Arrays.asList(KisiAyirici.TURLER).contains(as)) {
                k.arkaSil = as;
            }
            if (a.has("cikartma") && k == yeniler.get(0)) {
                Katman c = Katman.cikartma(a.optString("cikartma", "⭐"));
                c.x = 0.6f;
                c.y = 0.6f;
                String h = a.optString("cikartma_hareket", "yok");
                if (java.util.Arrays.asList(Katman.SUREKLILER).contains(h)) c.surekli = h;
                k.katmanlar.add(c);
            }
            if (a.has("yazi") && k == yeniler.get(0)) {
                // yazı yalnızca ilk klibe (videonun başına) eklenir
                Katman y = Katman.yazi(a.optString("yazi", ""), a.optString("yazi_konum", "alt"));
                if (a.has("yazi_renk")) y.renk = Katman.renkAdi(a.optString("yazi_renk"));
                if (a.has("yazi_tipi")) y.yaziTipi = a.optString("yazi_tipi", "modern");
                if (a.has("yazi_kenar")) { y.kenar = Katman.renkAdi(a.optString("yazi_kenar")); y.stil = "sade"; }
                Katman.Hazir hz = Katman.hazir(a.optString("yazi_stil", ""));
                if (hz != null) hz.uygula(y);
                if (a.optBoolean("yazi_golge", false)) y.golge = true;
                k.katmanlar.add(y);
            }
        }
        if (a.has("muzik_ses")) proje.muzikSes = (float) Math.max(0, Math.min(1, a.optDouble("muzik_ses", 80) / 100));
        if (a.has("oran")) proje.oran = a.optString("oran", "orijinal");
        if (a.has("kalite")) proje.kalite = a.optInt("kalite", 0);
        if (a.has("gecis")) proje.gecis = a.optString("gecis", "yok");
        if (a.has("gecis_sn")) proje.gecisMs = sinirla((long) (a.optDouble("gecis_sn") * 1000), 100, 1500);
        if (a.has("arka")) proje.arkaPlan = a.optString("arka", "siyah");
        if (a.has("muzik_giris_sn")) proje.muzikGirisMs = sinirla((long) (a.optDouble("muzik_giris_sn") * 1000), 0, 10000);
        if (a.has("muzik_cikis_sn")) proje.muzikCikisMs = sinirla((long) (a.optDouble("muzik_cikis_sn") * 1000), 0, 10000);
        if (a.has("kare_hizi")) proje.kareHizi = a.optInt("kare_hizi", 0);
        if (a.has("sablon")) bekleyenSablon = a.optString("sablon");
        if (a.has("karaoke") && java.util.Arrays.asList(Karaoke.TURLER).contains(a.optString("karaoke"))) {
            karaokeTuru = a.optString("karaoke");
            int n = 0;
            for (Klip k : proje.klipler) for (Katman y : k.katmanlar) if (y.altyazi) { y.karaoke = karaokeTuru; n++; }
            if (n == 0 && !"yok".equals(karaokeTuru)) {
                ana.postDelayed(() -> Toast.makeText(this, "🎤 Karaoke hazır: Altyazı → “BÖRÜ ile otomatik” ile altyazı ekle", Toast.LENGTH_LONG).show(), 800);
            }
        }
        if (a.has("bosluk_kes") && java.util.Arrays.asList(Sessizlik.DUZEYLER).contains(a.optString("bosluk_kes"))) {
            String d = a.optString("bosluk_kes");
            ana.postDelayed(() -> boslukKes(new ArrayList<>(proje.klipler), d, true), 700);
        }
        if (a.optBoolean("oto_kadraj", false)) ana.postDelayed(() -> otoKadraj(new ArrayList<>(proje.klipler), true), 700);
        if (a.has("oku") && !a.optString("oku", "").trim().isEmpty()) {
            String m = a.optString("oku").trim();
            okuMetni = m;
            ana.postDelayed(() -> metniSeslendir(m, 0), 900);
        }
        if (a.has("ritim")) {
            int adim = Math.max(1, Math.min(4, a.optInt("ritim", 1)));
            if (proje.muzik != null) ana.postDelayed(() -> ritmeGoreKes(adim), 800);
            else {
                bekleyenRitim = adim;
                Toast.makeText(this, "🥁 Ritme göre kesmek için bir müzik seç", Toast.LENGTH_LONG).show();
                ana.postDelayed(this::muzikSec, 1200);
            }
        }
        Toast.makeText(this, "BÖRÜ'nün hazırladığı ayarlar uygulandı. Önizlemeden kontrol edebilirsin.", Toast.LENGTH_LONG).show();
    }

    private static long sinirla(long d, long alt, long ust) {
        return Math.max(alt, Math.min(ust, d));
    }

    // ------------------------------------------------------------ dosya seçme

    private void videoSec() {
        medyaSec(false);
    }

    /** Video ve fotoğraf seçici; yalnizFoto: fotoğraflardan video (slayt gösterisi). */
    private void medyaSec(boolean yalnizFoto) {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        if (yalnizFoto) i.setType("image/*");
        else i.setType("*/*").putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"video/*", "image/*"});
        try {
            startActivityForResult(i, yalnizFoto ? REQ_FOTO : REQ_VIDEO);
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
            if (istek == REQ_VIDEO || istek == REQ_FOTO) { bekleyenAyar = null; bekleyenSablon = null; }
            if (istek == REQ_ALTYAZI) {
                String h = veri == null ? null : veri.getStringExtra("hata");
                if (h != null) new AlertDialog.Builder(this).setTitle("Altyazı yapılamadı").setMessage(h).setPositiveButton("Tamam", null).show();
            }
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
        if (istek == REQ_ALTYAZI) { altyazilariUygula(veri); return; }
        if (istek == REQ_ARKA_RESIM && !uriler.isEmpty() && bekleyenArkaResim != null) {
            gecmiseKaydet();
            bekleyenArkaResim.accept(uriler.get(0).toString());
            bekleyenArkaResim = null;
            projeDegisti();
            aracGoster(sonArkaAraci);
            return;
        }
        if (istek == REQ_VIDEO || istek == REQ_FOTO) klipleriEkle(uriler);
        else if (istek == REQ_UST && !uriler.isEmpty()) ustEkle(uriler.get(0));
        else if (istek == REQ_SES && !uriler.isEmpty()) {
            Uri u = uriler.get(0);
            long sure = Medya.sure(this, u);
            if (sure <= 0) { Toast.makeText(this, "Bu ses dosyası açılamadı", Toast.LENGTH_SHORT).show(); return; }
            sesEkle(new SesKlibi(u, SesKlibi.DOSYA, kisalt(dosyaAdi(u), 24), onizleyici.konumMs(), sure), true);
        } else if (istek == REQ_MUZIK && !uriler.isEmpty()) {
            gecmiseKaydet();
            proje.muzik = uriler.get(0);
            proje.muzikAdi = dosyaAdi(uriler.get(0));
            proje.muzikBasMs = 0;
            proje.muzikBitisMs = 0;
            proje.muzikSureMs = 0;
            muzikSuresiniOku();
            projeDegisti();
            aracGoster("muzik");
            Toast.makeText(this, "Müzik eklendi. Hangi bölümünü kullanacağını aşağıdan seçebilirsin.", Toast.LENGTH_LONG).show();
            // 🥁 vuruşlar arka planda bulunur (çizelgede görünür, mıknatıs kullanır)
            int r = bekleyenRitim;
            bekleyenRitim = 0;
            ana.postDelayed(() -> ritmiBul(r > 0 ? () -> ritmeGoreKes(r) : null), 1500);
        }
    }

    private void klipleriEkle(List<Uri> uriler) {
        Toast.makeText(this, "Hazırlanıyor…", Toast.LENGTH_SHORT).show();
        arka.execute(() -> {
            List<Klip> yeniler = new ArrayList<>();
            List<String> hatalar = new ArrayList<>();
            for (Uri u : uriler) {
                try {
                    yeniler.add(Medya.klipOku(this, u, dp(72)));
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
                kareleriYukle(yeniler);
                bekleyenSablonuUygula();
            });
        });
    }

    private void ustEkle(Uri u) {
        long konum = onizleyici.konumMs();
        arka.execute(() -> {
            try {
                UstKatman x = UstKatman.klipten(Medya.klipOku(this, u, dp(72)));
                ana.post(() -> {
                    x.konumMs = Math.max(0, Math.min(konum, proje.toplamSureMs() - 500));
                    long kalan = proje.toplamSureMs() - x.konumMs;
                    if (!x.resim && x.sureMs() > kalan) x.sonMs = x.basMs + Math.max(500, kalan);
                    if (x.resim) x.sonMs = Math.min(Klip.FOTO_SURE_MS, Math.max(500, kalan));
                    gecmiseKaydet();
                    proje.ustler.add(x);
                    seciliUst = proje.ustler.size() - 1;
                    projeDegisti();
                    aracGoster("ust");
                });
            } catch (Exception e) {
                ana.post(() -> Toast.makeText(this, "Bu dosya açılamadı", Toast.LENGTH_SHORT).show());
            }
        });
    }

    /** Film şeridi karelerini arka planda hazırla (aynı dosyanın kareleri bir kez çıkarılır). */
    private void kareleriYukle(List<Klip> klipler) {
        for (Klip k : klipler) {
            if (k.kareler != null || kareOnbellek.containsKey(k.uri)) continue;
            arka.execute(() -> {
                if (kareOnbellek.containsKey(k.uri)) return;
                List<Bitmap> l = Medya.kareler(this, k, dp(KART_DP));
                ana.post(() -> {
                    kareOnbellek.put(k.uri, l);
                    for (Klip x : proje.klipler) if (x.uri.equals(k.uri)) x.kareler = l;
                    seridiCiz();
                });
            });
        }
    }

    /** 〰️ Dosyanın ses dalgası henüz yoksa arka planda çözülür; bitince çizelge yeniden çizilir. */
    private void dalgaIste(Uri u) {
        if (!Dalga.istenmeli(u)) return;
        arka.execute(() -> {
            Dalga.cozVeSakla(this, u);
            ana.post(this::seridiCiz);
        });
    }

    private String dosyaAdi(Uri u) {
        return Medya.dosyaAdi(this, u);
    }

    // ------------------------------------------------------------ geri al ve güncelleme

    /** Değişiklikten önce çağrılır: geri alınabilsin. */
    private void gecmiseKaydet() {
        gecmis.push(proje.kopya());
        while (gecmis.size() > 40) gecmis.removeLast();
        yinelenecek.clear();
    }

    /** ↷ Geri alınanı yeniden uygula. */
    private void yinele() {
        if (yinelenecek.isEmpty()) {
            Toast.makeText(this, "Yinelenecek bir şey yok", Toast.LENGTH_SHORT).show();
            return;
        }
        gecmis.push(proje.kopya());
        proje.yukle(yinelenecek.pop());
        seciliKatman = -1;
        secili = Math.min(Math.max(0, secili), proje.klipler.size() - 1);
        projeDegisti();
    }

    private void geriAl() {
        if (gecmis.isEmpty()) {
            Toast.makeText(this, "Geri alınacak bir şey yok", Toast.LENGTH_SHORT).show();
            return;
        }
        yinelenecek.push(proje.kopya());
        proje.yukle(gecmis.pop());
        seciliKatman = -1;
        secili = Math.min(secili, proje.klipler.size() - 1);
        if (secili < 0 && !proje.klipler.isEmpty()) secili = 0;
        projeDegisti();
    }

    /** Proje değişti: arayüzü hemen, önizlemeyi kısa bir beklemeyle yenile. */
    private void projeDegisti() {
        yenile();
        ana.removeCallbacks(onizlemeYenile);
        ana.postDelayed(onizlemeYenile, 250);
        ana.removeCallbacks(otomatikKayit);
        ana.postDelayed(otomatikKayit, 1000);
    }

    private void onizlemeyiYenile() {
        onizleyici.guncelle(proje, secili);
    }

    private Klip seciliKlip() {
        return secili >= 0 && secili < proje.klipler.size() ? proje.klipler.get(secili) : null;
    }

    /** Klibi seç ve başına git. */
    private void sec(int n) {
        int once = secili;
        secili = proje.klipler.isEmpty() ? -1 : Math.max(0, Math.min(n, proje.klipler.size() - 1));
        if (secili != once) seciliKatman = -1;
        onizleyici.guncelle(proje, secili);
        if (secili >= 0) {
            // oynatma çizgisi zaten bu klipteyse yerinde kalsın
            long b = proje.baslangicMs(secili), poz = onizleyici.konumMs();
            if (poz < b || poz >= b + proje.klipler.get(secili).sureMs()) {
                onizleyici.git(b);
                zamanKaydir.post(() -> otomatikKaydir(b));
            }
        }
        yenile();
    }

    /** Çıktı konumundaki klip ve o klibin kaynak zamanı: {klip, kaynakMs}. */
    private long[] konumdakiKlip(long ms) {
        long t = 0;
        for (int i = 0; i < proje.klipler.size(); i++) {
            Klip k = proje.klipler.get(i);
            if (ms < t + k.sureMs() || i == proje.klipler.size() - 1) {
                long yerel = Math.max(0, Math.min(k.sureMs(), ms - t));
                return new long[]{i, k.basMs + k.ciktidanKaynak(yerel)};
            }
            t += k.sureMs();
        }
        return new long[]{-1, 0};
    }

    private final Runnable gecikmeliGit = () -> {
        if (proje.klipler.isEmpty()) return;
        onizleyici.git(cizgiZamani());
        katmanlariCiz();
    };

    /** Oynatma çizgisinin gösterdiği an (ms). */
    private long cizgiZamani() {
        return Math.max(0, Math.min(proje.toplamSureMs(), (long) (zamanKaydir.getScrollX() / pxSaniye * 1000)));
    }

    /** Çizelgeyi, verilen an oynatma çizgisinin altına gelecek şekilde kaydırır. */
    private void otomatikKaydir(long ms) {
        otomatikKaydirma = true;
        zamanKaydir.scrollTo(Math.round(ms * pxSaniye / 1000), 0);
        otomatikKaydirma = false;
    }

    private void cizelgeyiSigdir() {
        long t = proje.toplamSureMs();
        if (t <= 0) return;
        long konum = onizleyici.konumMs();
        pxSaniye = Math.max(dp(10), Math.min(dp(400), (zamanKutu.getWidth() - dp(90)) / (t / 1000f)));
        seridiCiz();
        zamanKaydir.post(() -> otomatikKaydir(konum));
    }

    private int px(long ms) {
        return Math.round(ms * pxSaniye / 1000);
    }

    private void zamanlayici() {
        onizleyici.tik();
        if (!proje.klipler.isEmpty()) {
            long poz = onizleyici.konumMs(), toplam = proje.toplamSureMs();
            boolean kullanici = dokunuluyor || SystemClock.uptimeMillis() - sonKullaniciKaydirma < 450;
            if (!kullanici) {
                otomatikKaydir(poz);
                zamanYazi.setText(sureOndalik(poz) + " / " + sure(toplam));
            }
            // oynarken çalan klip seçili görünsün
            if (onizleyici.oynuyor()) {
                int i = (int) konumdakiKlip(poz)[0];
                if (i >= 0 && i != secili) {
                    secili = i;
                    seciliKatman = -1;
                    seridiCiz();
                    katmanlariCiz();
                    if (aracAdi != null && !"muzik".equals(aracAdi) && !"kayit".equals(aracAdi)) aracGoster(aracAdi);
                }
            }
            katmanZamanla(poz);
            if (kaydedici != null) {
                long gecen = SystemClock.uptimeMillis() - kayitBasZaman;
                if (kayitYazi != null) kayitYazi.setText("● Kaydediliyor  " + sureOndalik(gecen));
                if (poz >= toplam - 150 || (!onizleyici.oynuyor() && gecen > 1500)) kayitBitir(true);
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
        yineleIkon.setAlpha(yinelenecek.isEmpty() ? 0.35f : 1f);
        altBaslik.setText(bos ? "İnternetsiz, telefonda düzenle"
                : proje.klipler.size() + " klip · " + sure(proje.toplamSureMs())
                + ("orijinal".equals(proje.oran) ? "" : " · " + proje.oran));
        if (bos) zamanYazi.setText("0:00 / 0:00");
        seridiCiz();
        projeleriListele();
        aracGoster(aracAdi);
        katmanlariCiz();
    }

    static final int CETVEL_DP = 20, KART_DP = 56, SATIR_DP = 28;

    /** Zaman çizelgesi: cetvel, klipler (film şeridi), üst videolar, sesler, müzik. */
    /** Çizelgenin boyunu ayarlar; oynatma çizgisi de aynı boya uzar (ekranın geri kalanını yutmasın). */
    private void cizelgeBoyu(int genislik, int boy) {
        cizelge.setLayoutParams(new FrameLayout.LayoutParams(genislik, boy));
        if (cizgi != null) {
            FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) cizgi.getLayoutParams();
            lp.height = boy;
            cizgi.setLayoutParams(lp);
        }
    }

    private void seridiCiz() {
        if (cizelge == null) return;
        cizelge.removeAllViews();
        if (kenar == 0) kenar = getResources().getDisplayMetrics().widthPixels / 2;
        long toplam = proje.toplamSureMs();
        int genislik = kenar * 2 + px(toplam);
        Cizelge.Cetvel cetvel = new Cizelge.Cetvel(this);
        cetvel.ayarla(pxSaniye, kenar, toplam);
        cizelge.addView(cetvel, yer(0, 0, genislik, dp(CETVEL_DP)));
        int y = dp(CETVEL_DP) + dp(4);
        if (proje.klipler.isEmpty()) {
            TextView ipucu = yazi("Video ya da fotoğraf eklediğinde burada zaman çizelgesi görünür", 12, SOLUK, false);
            cizelge.addView(ipucu, yer(kenar - dp(150), y + dp(18), dp(300), -2));
            ipucu.setGravity(Gravity.CENTER);
            cizelgeBoyu(genislik, y + dp(KART_DP));
            return;
        }
        for (int n = 0; n < proje.klipler.size(); n++) {
            Klip k = proje.klipler.get(n);
            if (k.kareler == null && kareOnbellek.containsKey(k.uri)) k.kareler = kareOnbellek.get(k.uri);
            final int sira = n;
            int sol = kenar + px(proje.baslangicMs(n)), en = Math.max(dp(4), px(k.sureMs()) - dp(2));
            FrameLayout kart = new FrameLayout(this);
            kart.setBackground(yuvarlak(KART2, dp(8), 0));
            Onizleyici.yuvarlat(kart, dp(8));
            Cizelge.FilmSeridi film = new Cizelge.FilmSeridi(this);
            film.ayarla(k, pxSaniye);
            kart.addView(film, new FrameLayout.LayoutParams(-1, -1));
            if (!k.resim && k.sesVar && !k.sessiz) {
                // 〰️ klibin kendi sesi: kartın altında dalga
                float[] dd = Dalga.hazir(k.uri);
                if (dd == null) dalgaIste(k.uri);
                else if (dd.length > 0) {
                    Dalga.Cizgi dc = new Dalga.Cizgi(this, dd, o -> k.basMs + k.ciktidanKaynak(o), pxSaniye, 0xB3FFFFFF, true, dp(1));
                    kart.addView(dc, new FrameLayout.LayoutParams(-1, dp(KART_DP) * 2 / 5, Gravity.BOTTOM));
                }
            }
            if (en > dp(70)) {
                StringBuilder bilgi = new StringBuilder(sure(k.sureMs()));
                if (k.egriVar()) bilgi.append(" · 📈");
                else if (k.hiz != 1f) bilgi.append(" · ").append(hizYazi(k.hiz));
                TextView sureYazi = yazi(bilgi.toString(), 10, Color.WHITE, true);
                sureYazi.setBackground(yuvarlak(0xAA000000, dp(6), 0));
                sureYazi.setPadding(dp(5), dp(1), dp(5), dp(1));
                FrameLayout.LayoutParams sp = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.END);
                sp.setMargins(0, 0, dp(4), dp(4));
                kart.addView(sureYazi, sp);
            }
            if (en > dp(40)) {
                LinearLayout isaretler = satir();
                if (k.sessiz) isaretler.addView(kucukIkon(R.drawable.ic_sessiz));
                if (!"yok".equals(k.efekt)) isaretler.addView(kucukIkon(R.drawable.ic_efekt));
                if (!"yok".equals(k.filtre)) isaretler.addView(kucukIkon(R.drawable.ic_filtre));
                if (k.resim) isaretler.addView(kucukIkon(R.drawable.ic_resim));
                if (k.yaziVar()) isaretler.addView(kucukIkon(R.drawable.ic_yazi));
                FrameLayout.LayoutParams ip = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START);
                ip.setMargins(dp(4), dp(4), 0, 0);
                kart.addView(isaretler, ip);
            }
            if (n == secili) {
                GradientDrawable cerceve = new GradientDrawable();
                cerceve.setStroke(dp(2), Color.WHITE);
                cerceve.setCornerRadius(dp(8));
                kart.setForeground(cerceve);
            }
            kart.setContentDescription("Klip " + (n + 1) + ", " + sure(k.sureMs()));
            kart.setOnClickListener(v -> sec(sira));   // erişilebilirlik (TalkBack) için
            kart.setOnTouchListener(new KlipSurukle(sira, y));
            cizelge.addView(kart, yer(sol, y, en, dp(KART_DP)));
            if (n > 0) {
                // her klip sınırında geçiş düğmesi: doluysa geçiş var, soluksa eklemek için dokun
                boolean var = !"yok".equals(proje.gecisSonra(n - 1));
                ImageView g = new ImageView(this);
                g.setImageResource(var ? R.drawable.ic_gecis : R.drawable.ic_ekle);
                g.setPadding(dp(var ? 4 : 5), dp(var ? 4 : 5), dp(var ? 4 : 5), dp(var ? 4 : 5));
                g.setBackground(var ? yuvarlak(MAVI, dp(11), 0) : yuvarlak(0xE60B1530, dp(11), 0x88FFFFFF));
                g.setElevation(dp(2));
                g.setContentDescription(var ? "Geçiş: " + Efektler.ad(Efektler.GECISLER, Efektler.GECIS_ADLARI, proje.gecisSonra(n - 1))
                        : "Geçiş ekle");
                int onceki = n - 1;
                g.setOnClickListener(v -> { gecisSinir = onceki; secili = onceki; aracGoster("gecis"); yenile(); });
                cizelge.addView(g, yer(sol - dp(11), y + dp(KART_DP) / 2 - dp(11), dp(22), dp(22)));
            }
            if (n == secili) kirpTutamaklari(k, n, kart, sol, en, y);
        }
        y += dp(KART_DP) + dp(6);
        // 🖼️ Üst videolar
        if (!proje.ustler.isEmpty()) {
            for (int i = 0; i < proje.ustler.size(); i++) {
                UstKatman u = proje.ustler.get(i);
                final int sira = i;
                LinearLayout c = parca(u.resim ? "🖼️ Üst fotoğraf" : "🎬 Üst video", 0xFF7048E8, i == seciliUst && "ust".equals(aracAdi));
                if (u.kucukResim != null) {
                    ImageView r = new ImageView(this);
                    r.setImageBitmap(u.kucukResim);
                    r.setScaleType(ImageView.ScaleType.CENTER_CROP);
                    c.addView(r, 0, new LinearLayout.LayoutParams(dp(20), dp(20)));
                }
                c.setOnTouchListener(new Tasi(new Tasi.Hedef() {
                    @Override public long konum() { return u.konumMs; }
                    @Override public void konum(long ms) { u.konumMs = ms; }
                    @Override public void tik() { seciliUst = sira; aracGoster("ust"); seridiCiz(); }
                    @Override public long uzunluk() { return u.sureMs(); }
                    @Override public Object nesne() { return u; }
                }));
                cizelge.addView(c, yer(kenar + px(u.konumMs), y, Math.max(dp(28), px(u.sureMs())), dp(SATIR_DP)));
            }
            y += dp(SATIR_DP) + dp(4);
        }
        // 🎙️ Seslendirmeler ve ses efektleri
        if (proje.sesler.isEmpty()) {
            LinearLayout c = parca("＋ Ses ekle", 0x3312B886, false);
            c.setOnClickListener(v -> aracSecildi("sesefekti"));
            cizelge.addView(c, yer(kenar, y, -2, dp(SATIR_DP)));
        } else {
            for (int i = 0; i < proje.sesler.size(); i++) {
                SesKlibi x = proje.sesler.get(i);
                final int sira = i;
                int renk = SesKlibi.KAYIT.equals(x.tip) ? 0xFF12B886 : SesKlibi.DOSYA.equals(x.tip) ? 0xFF1C7ED6 : 0xFFE8590C;
                String ikon = SesKlibi.KAYIT.equals(x.tip) ? "🎙️ " : SesKlibi.DOSYA.equals(x.tip) ? "🎵 " : "🔔 ";
                LinearLayout c = parca(ikon + x.ad, renk, i == seciliSes && "sesklibi".equals(aracAdi));
                c.setOnTouchListener(new Tasi(new Tasi.Hedef() {
                    @Override public long konum() { return x.konumMs; }
                    @Override public void konum(long ms) { x.konumMs = ms; }
                    @Override public void tik() { seciliSes = sira; aracGoster("sesklibi"); seridiCiz(); }
                    @Override public long uzunluk() { return x.sureMs; }
                    @Override public Object nesne() { return x; }
                }));
                float[] sd = Dalga.hazir(x.uri);
                if (sd == null) dalgaIste(x.uri);
                else if (sd.length > 0) {
                    c.setBackground(new android.graphics.drawable.LayerDrawable(new android.graphics.drawable.Drawable[]{
                            c.getBackground(), new Dalga.Arka(sd, o -> o, pxSaniye, 0x40FFFFFF, dp(1))}));
                }
                cizelge.addView(c, yer(kenar + px(x.konumMs), y, Math.max(dp(28), px(x.sureMs)), dp(SATIR_DP)));
            }
        }
        y += dp(SATIR_DP) + dp(4);
        // 🎵 Müzik (video boyunca)
        if (proje.muzik != null) {
            LinearLayout m = parca("🎵 " + kisalt(proje.muzikAdi, 28), 0xFF2F8CFF, "muzik".equals(aracAdi));
            m.setOnClickListener(v -> aracSecildi("muzik"));
            cizelge.addView(m, yer(kenar, y, Math.max(dp(60), px(toplam)), dp(SATIR_DP)));
            float[] md = Dalga.hazir(proje.muzik);
            if (md == null) dalgaIste(proje.muzik);
            else if (md.length > 0) {
                long mb = proje.muzikBasMs;
                long ms = proje.muzikBitisMs > mb ? proje.muzikBitisMs : (proje.muzikSureMs > mb ? proje.muzikSureMs : 0);
                long uz = ms > mb ? ms - mb : Long.MAX_VALUE;
                m.setBackground(new android.graphics.drawable.LayerDrawable(new android.graphics.drawable.Drawable[]{
                        m.getBackground(), new Dalga.Arka(md, o -> mb + (o % uz), pxSaniye, 0x40FFFFFF, dp(1))}));
            }
            long[] vur = Ritim.videoVuruslari(proje, toplam);
            if (vur.length > 0) {
                VurusCizgileri vc = new VurusCizgileri(this, vur, pxSaniye, dp(1));
                cizelge.addView(vc, yer(kenar, y, Math.max(dp(60), px(toplam)), dp(SATIR_DP)));
            }
        } else {
            LinearLayout m = parca("＋ Müzik ekle", 0x332F8CFF, false);
            m.setOnClickListener(v -> muzikSec());
            cizelge.addView(m, yer(kenar, y, -2, dp(SATIR_DP)));
        }
        y += dp(SATIR_DP) + dp(4);
        cizelgeBoyu(genislik, y);
    }

    /** 🥁 Müzik satırındaki vuruş çizgileri (her 4. vuruş, ölçü başı, daha uzun). */
    static final class VurusCizgileri extends View {
        private final long[] vurus;
        private final float pxSaniye;
        private final android.graphics.Paint kalem = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);

        VurusCizgileri(android.content.Context c, long[] vurus, float pxSaniye, int kalinlik) {
            super(c);
            this.vurus = vurus;
            this.pxSaniye = pxSaniye;
            kalem.setStrokeWidth(Math.max(1, kalinlik));
            kalem.setStrokeCap(android.graphics.Paint.Cap.ROUND);
            setClickable(false);
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }

        @Override
        protected void onDraw(android.graphics.Canvas c) {
            float h = getHeight();
            float aralik = vurus.length > 1 ? (vurus[1] - vurus[0]) * pxSaniye / 1000f : 99;
            boolean hepsi = aralik >= kalem.getStrokeWidth() * 4;   // sıkışınca yalnız ölçü başları
            for (int i = 0; i < vurus.length; i++) {
                boolean olcu = i % 4 == 0;
                if (!olcu && !hepsi) continue;
                float x = vurus[i] * pxSaniye / 1000f;
                kalem.setColor(olcu ? 0xE6FFFFFF : 0x80FFFFFF);
                c.drawLine(x, olcu ? h * 0.55f : h * 0.72f, x, h - kalem.getStrokeWidth() * 2, kalem);
            }
        }
    }

    private static FrameLayout.LayoutParams yer(int sol, int ust, int en, int boy) {
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(en, boy);
        lp.leftMargin = sol;
        lp.topMargin = ust;
        return lp;
    }

    /** Ses/üst video satırındaki renkli parça. */
    private LinearLayout parca(String metin, int renk, boolean secili) {
        LinearLayout c = satir();
        c.setPadding(dp(6), 0, dp(8), 0);
        c.setBackground(yuvarlak(renk, dp(6), secili ? Color.WHITE : 0));
        TextView t = yazi(" " + metin, 11, Color.WHITE, true);
        t.setSingleLine(true);
        t.setEllipsize(android.text.TextUtils.TruncateAt.END);
        c.addView(t, new LinearLayout.LayoutParams(-2, -2));
        c.setContentDescription(metin);
        return c;
    }

    /** Seçili klibin kenarlarındaki kırpma tutamakları (fotoğrafta yalnızca sağdaki: süre). */
    private void kirpTutamaklari(Klip k, int sira, View kart, int sol, int en, int y) {
        View solT = null;
        if (!k.resim) {
            solT = tutamak();
            cizelge.addView(solT, yer(sol - dp(14), y, dp(14), dp(KART_DP)));
        }
        View sagT = tutamak();
        cizelge.addView(sagT, yer(sol + en, y, dp(14), dp(KART_DP)));
        if (solT != null) solT.setOnTouchListener(new Kirp(true, sira, kart, solT, sagT));
        sagT.setOnTouchListener(new Kirp(false, sira, kart, solT, sagT));
    }

    private View tutamak() {
        View v = new View(this);
        GradientDrawable g = new GradientDrawable();
        g.setColor(Color.WHITE);
        g.setCornerRadius(dp(4));
        v.setBackground(g);
        v.setElevation(dp(3));
        v.setContentDescription("Kırpma tutamağı");
        return v;
    }

    /** Tutamağı sürükleyerek kırpma: sol başlangıcı, sağ bitişi (fotoğrafta süreyi) değiştirir. */
    private final class Kirp implements View.OnTouchListener {
        private final boolean sol;
        private final int sira;
        private final View kart, solT, sagT;
        private float x0;
        private long bas0, son0, sure0, cekilen = -1;
        private long[] hedefler;
        private int sol0;
        private boolean basladi;

        Kirp(boolean sol, int sira, View kart, View solT, View sagT) {
            this.sol = sol;
            this.sira = sira;
            this.kart = kart;
            this.solT = solT;
            this.sagT = sagT;
        }

        @Override
        public boolean onTouch(View v, MotionEvent e) {
            if (sira >= proje.klipler.size()) return false;
            Klip k = proje.klipler.get(sira);
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    v.getParent().requestDisallowInterceptTouchEvent(true);
                    x0 = e.getRawX();
                    bas0 = k.basMs;
                    son0 = k.sonMs;
                    sure0 = k.sureMs();
                    hedefler = miknatisHedefleri(k);
                    cekilen = -1;
                    sol0 = ((FrameLayout.LayoutParams) kart.getLayoutParams()).leftMargin;
                    basladi = false;
                    if (onizleyici.oynuyor()) onizleyici.durdur();
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dx = e.getRawX() - x0;
                    if (!basladi && Math.abs(dx) < dp(3)) return true;
                    if (!basladi) { basladi = true; gecmiseKaydet(); }
                    double oran = (son0 - bas0) / (double) Math.max(1, sure0);   // kaynak / çıktı
                    long dk = (long) (dx / pxSaniye * 1000 * oran);
                    if (sol) k.basMs = sinirla(bas0 + dk, 0, son0 - 300);
                    else k.sonMs = sinirla(son0 + dk, k.basMs + 300, k.kaynakSureMs);
                    boolean cekti = false;
                    if (!sol) {
                        // 🧲 klibin bitişi vuruşa / oynatma çizgisine çekilir
                        long basla = proje.baslangicMs(sira);
                        long bitis = basla + k.sureMs();
                        long c = Ritim.miknatis(bitis, hedefler, miknatisEsigi());
                        if (c != bitis && c - basla > 300) {
                            long uzun = Math.round((c - basla) * oran);
                            long yeniSon = sinirla(k.basMs + uzun, k.basMs + 300, k.kaynakSureMs);
                            if (yeniSon != k.sonMs) { k.sonMs = yeniSon; cekti = true; }
                        }
                        if (cekti && c != cekilen) v.performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK);
                        cekilen = cekti ? c : -1;
                    }
                    long yeni = k.sureMs();
                    FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) kart.getLayoutParams();
                    if (sol) lp.leftMargin = sol0 + px(sure0 - yeni);
                    lp.width = Math.max(dp(4), px(yeni) - dp(2));
                    kart.setLayoutParams(lp);
                    kart.invalidate();
                    if (kart instanceof FrameLayout && ((FrameLayout) kart).getChildAt(0) != null) ((FrameLayout) kart).getChildAt(0).invalidate();
                    if (solT != null) solT.setX(lp.leftMargin - dp(14));
                    sagT.setX(lp.leftMargin + lp.width);
                    kirpEtiketi.setText((cekti ? "🧲 " : "") + (sol ? "Başlangıç " + sureOndalik(k.basMs) : "Bitiş " + sureOndalik(k.sonMs))
                            + " · " + sureOndalik(yeni));
                    kirpEtiketi.setVisibility(View.VISIBLE);
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    v.getParent().requestDisallowInterceptTouchEvent(false);
                    kirpEtiketi.setVisibility(View.GONE);
                    if (basladi) {
                        projeDegisti();
                        long hedef = sol ? proje.baslangicMs(sira) : proje.baslangicMs(sira) + Math.max(0, k.sureMs() - 100);
                        ana.postDelayed(() -> { onizleyici.git(hedef); otomatikKaydir(hedef); }, 300);
                    }
                    return true;
                default:
                    return false;
            }
        }
    }

    /** ↔️ Sürükleyip bırakılan klibin yeni sırası: ortası bırakılan noktadan önce kalan diğer kliplerin sayısı. */
    static int yeniSira(long[] sureler, int kaynak, long merkezMs) {
        int once = 0;
        long t = 0;
        for (int j = 0; j < sureler.length; j++) {
            if (j != kaynak && t + sureler[j] / 2 < merkezMs) once++;
            t += sureler[j];
        }
        return once;
    }

    /** Klip kartı: dokununca seç, basılı tutup sürükleyince sırasını değiştir. */
    private final class KlipSurukle implements View.OnTouchListener {
        private final int sira, satirY;
        private float x0, vx0;
        private boolean aktif, tasindi;
        private int hedef = -1;
        private View gorunum, imlec;
        private final Runnable uzunBasma = () -> {
            if (proje.klipler.size() < 2) return;
            aktif = true;
            gorunum.getParent().requestDisallowInterceptTouchEvent(true);
            gorunum.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
            gorunum.setElevation(dp(8));
            gorunum.animate().scaleX(1.04f).scaleY(1.08f).alpha(0.9f).setDuration(120).start();
            kirpEtiketi.setText("↔️ Sürükle, yeni yerine bırak");
            kirpEtiketi.setVisibility(View.VISIBLE);
        };

        KlipSurukle(int sira, int satirY) {
            this.sira = sira;
            this.satirY = satirY;
        }

        @Override
        public boolean onTouch(View v, MotionEvent e) {
            gorunum = v;
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    x0 = e.getRawX();
                    vx0 = v.getX();
                    aktif = false;
                    tasindi = false;
                    hedef = -1;
                    ana.postDelayed(uzunBasma, 350);
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dx = e.getRawX() - x0;
                    if (!aktif) {
                        if (Math.abs(dx) > dp(8)) ana.removeCallbacks(uzunBasma);
                        return false;
                    }
                    tasindi = true;
                    v.setX(vx0 + dx);
                    long[] s = new long[proje.klipler.size()];
                    for (int i = 0; i < s.length; i++) s[i] = proje.klipler.get(i).sureMs();
                    long merkez = proje.baslangicMs(sira) + s[sira] / 2 + (long) (dx / pxSaniye * 1000);
                    int h = yeniSira(s, sira, merkez);
                    if (h != hedef) {
                        hedef = h;
                        v.performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK);
                        imleciGoster(s, h);
                        kirpEtiketi.setText("↔️ " + (h + 1) + ". sıraya");
                    }
                    return true;
                }
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    ana.removeCallbacks(uzunBasma);
                    kirpEtiketi.setVisibility(View.GONE);
                    if (imlec != null) { cizelge.removeView(imlec); imlec = null; }
                    if (aktif) {
                        v.animate().scaleX(1f).scaleY(1f).alpha(1f).setDuration(120).start();
                        v.setElevation(0);
                        if (tasindi && hedef >= 0 && hedef != sira) {
                            gecmiseKaydet();
                            proje.klipler.add(hedef, proje.klipler.remove(sira));
                            secili = hedef;
                            projeDegisti();
                            Toast.makeText(AnaEkran.this, "Klip " + (hedef + 1) + ". sıraya taşındı", Toast.LENGTH_SHORT).show();
                        } else {
                            v.setX(vx0);
                        }
                    } else if (e.getActionMasked() == MotionEvent.ACTION_UP && Math.abs(e.getRawX() - x0) < dp(8)) {
                        sec(sira);
                    }
                    return true;
                default:
                    return false;
            }
        }

        /** Bırakılacak yerde mavi dikey çizgi: diğer kliplerden h.'nin başında (ya da en sonda). */
        private void imleciGoster(long[] s, int h) {
            long yer = proje.toplamSureMs();
            int gecen = 0;
            for (int j = 0; j < s.length; j++) {
                if (j == sira) continue;
                if (gecen == h) { yer = proje.baslangicMs(j); break; }
                gecen++;
            }
            if (imlec == null) {
                imlec = new View(AnaEkran.this);
                imlec.setBackground(yuvarlak(MAVI, dp(2), 0));
                imlec.setElevation(dp(9));
                cizelge.addView(imlec, yer(0, satirY - dp(4), dp(4), dp(KART_DP) + dp(8)));
            }
            FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) imlec.getLayoutParams();
            lp.leftMargin = kenar + px(yer) - dp(2);
            imlec.setLayoutParams(lp);
        }
    }

    /**
     * Ses ve üst video parçalarını taşıma: basılı tut, sonra sürükle (kısa dokunuş seçer).
     * Basılı tutma şartı, çizelgeyi kaydırmak isteyen parmağın yanlışlıkla parça taşımasını önler.
     */
    private final class Tasi implements View.OnTouchListener {
        interface Hedef {
            long konum();
            void konum(long ms);
            void tik();
            long uzunluk();
            Object nesne();
        }

        private final Hedef hedef;
        private float x0, vx0;
        private long k0, cekilen = -1;
        private long[] hedefler;
        private boolean aktif, tasindi;
        private View gorunum;
        private final Runnable uzunBasma = () -> {
            aktif = true;
            gorunum.getParent().requestDisallowInterceptTouchEvent(true);
            gorunum.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
            gorunum.animate().scaleY(1.15f).setDuration(120).start();
        };

        Tasi(Hedef hedef) { this.hedef = hedef; }

        @Override
        public boolean onTouch(View v, MotionEvent e) {
            gorunum = v;
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    x0 = e.getRawX();
                    vx0 = v.getX();
                    k0 = hedef.konum();
                    hedefler = miknatisHedefleri(hedef.nesne());
                    cekilen = -1;
                    aktif = false;
                    tasindi = false;
                    ana.postDelayed(uzunBasma, 300);
                    return true;
                case MotionEvent.ACTION_MOVE: {
                    float dx = e.getRawX() - x0;
                    if (!aktif) {
                        if (Math.abs(dx) > dp(8)) ana.removeCallbacks(uzunBasma);
                        return false;
                    }
                    if (!tasindi) { tasindi = true; gecmiseKaydet(); }
                    long yeni = Math.max(0, Math.min(proje.toplamSureMs() - 100, k0 + (long) (dx / pxSaniye * 1000)));
                    // 🧲 baş ya da son, yakındaki hedefe çekilir
                    long esik = miknatisEsigi(), uz = hedef.uzunluk();
                    long bas = Ritim.miknatis(yeni, hedefler, esik);
                    long hedefNokta = -1;
                    if (bas != yeni) hedefNokta = bas;
                    else {
                        long son = Ritim.miknatis(yeni + uz, hedefler, esik);
                        if (son != yeni + uz && son - uz >= 0) { hedefNokta = son; bas = son - uz; }
                    }
                    yeni = bas;
                    if (hedefNokta >= 0 && hedefNokta != cekilen) v.performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK);
                    cekilen = hedefNokta;
                    hedef.konum(yeni);
                    v.setX(vx0 + px(yeni - k0));
                    kirpEtiketi.setText((hedefNokta >= 0 ? "🧲 " : "") + sureOndalik(yeni));
                    kirpEtiketi.setVisibility(View.VISIBLE);
                    return true;
                }
                case MotionEvent.ACTION_UP:
                    ana.removeCallbacks(uzunBasma);
                    v.animate().scaleY(1f).setDuration(120).start();
                    kirpEtiketi.setVisibility(View.GONE);
                    if (tasindi) projeDegisti();
                    else if (!aktif || Math.abs(e.getRawX() - x0) < dp(8)) hedef.tik();
                    return true;
                case MotionEvent.ACTION_CANCEL:
                    ana.removeCallbacks(uzunBasma);
                    v.animate().scaleY(1f).setDuration(120).start();
                    kirpEtiketi.setVisibility(View.GONE);
                    if (tasindi) projeDegisti();
                    return true;
                default:
                    return false;
            }
        }
    }

    /**
     * Önizlemenin üstündeki yazı/çıkartma tutamakları. Gelişmiş önizlemede yazı videonun içinde
     * çizilir; burada yalnızca seçili katmanın çerçevesi görünür ve sürüklenebilir. Basit
     * önizlemede katmanların kendisi de burada gösterilir.
     */
    private void katmanlariCiz() {
        if (katmanKutu == null) return;
        katmanKutu.removeAllViews();
        int[] alan = onizleyici == null ? null : onizleyici.alan();
        if (alan == null) return;
        int[] cikti = proje.ciktiBoyutu();
        // 🖼️ seçili üst videonun çerçevesi: sürükleyerek yerini değiştir
        if ("ust".equals(aracAdi) && seciliUst >= 0 && seciliUst < proje.ustler.size()) {
            UstKatman u = proje.ustler.get(seciliUst);
            float[] ud = u.durum(sinirla(onizleyici.konumMs() - u.konumMs, 0, u.sureMs()));
            int[] b = Disari.ustBoyutu(u, cikti[0], ud[2]);
            int w = Math.round(b[0] * (float) alan[2] / cikti[0]), h = Math.round(b[1] * (float) alan[3] / cikti[1]);
            View c = new View(this);
            GradientDrawable g = new GradientDrawable();
            g.setStroke(dp(2), Color.WHITE, dp(6), dp(4));
            g.setColor(0x22FFFFFF);
            g.setCornerRadius(dp(4));
            c.setBackground(g);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w, h);
            lp.leftMargin = Math.round(alan[0] + (ud[0] + 1) / 2 * alan[2] - w / 2f);
            lp.topMargin = Math.round(alan[1] + (1 - ud[1]) / 2 * alan[3] - h / 2f);
            c.setRotation(ud[3]);
            if (u.sekil == Golge.SEKIL_DAIRE) g.setShape(GradientDrawable.OVAL);
            c.setOnTouchListener(new Surukle(alan, (mx, my, tasindi) -> {
                if (!tasindi) return;
                gecmiseKaydet();
                float nx = Katman.sinir((mx - alan[0]) / alan[2] * 2 - 1);
                float ny = Katman.sinir(1 - (my - alan[1]) / alan[3] * 2);
                if (u.anaKareler.isEmpty()) {
                    u.x = nx;
                    u.y = ny;
                } else {
                    long yerel = sinirla(onizleyici.konumMs() - u.konumMs, 0, u.sureMs());
                    float[] d = u.durum(yerel);
                    float bx = u.x, by = u.y, bo = u.olcek, ba = u.aci;
                    u.x = nx;
                    u.y = ny;
                    u.olcek = d[2];
                    u.aci = d[3];
                    u.anaKareEkle(yerel);
                    u.x = bx;
                    u.y = by;
                    u.olcek = bo;
                    u.aci = ba;
                }
                projeDegisti();
            }));
            katmanKutu.addView(c, lp);
        }
        Klip k = seciliKlip();
        if (k == null) return;
        boolean panelAcik = "yazi".equals(aracAdi) || "cikartma".equals(aracAdi);
        boolean basit = onizleyici.basitMi();
        float olcek = (float) alan[3] / cikti[1];
        for (int i = 0; i < k.katmanlar.size(); i++) {
            Katman y = k.katmanlar.get(i);
            if (y.metin.trim().isEmpty()) continue;
            boolean sec = panelAcik && i == seciliKatman;
            if (!basit && !sec && !panelAcik) continue;
            // 🔤 yazı, dışa aktarılan videodaki resmin aynısı (YaziCizer); gelişmiş önizlemede
            // videonun içindeki yazı görünür, burada yalnızca tutamak çerçevesi kalır
            float piksel = Disari.katmanPiksel(y, cikti[1]) * olcek;
            Bitmap resim = YaziCizer.ciz(y, y.metin.trim(), piksel);
            ImageView t = new ImageView(this);
            if (basit) t.setImageBitmap(resim);
            if (sec) {
                GradientDrawable g = new GradientDrawable();
                g.setStroke(dp(2), Color.WHITE, dp(6), dp(4));
                g.setCornerRadius(dp(6));
                t.setBackground(g);
            } else if (panelAcik && !basit) {
                GradientDrawable g = new GradientDrawable();
                g.setStroke(dp(1), 0x88FFFFFF, dp(4), dp(4));
                g.setCornerRadius(dp(6));
                t.setBackground(g);
            }
            t.setPadding(dp(2), dp(2), dp(2), dp(2));
            int w = resim.getWidth() + dp(4), h = resim.getHeight() + dp(4);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w, h);
            lp.leftMargin = Math.round(alan[0] + (y.x + 1) / 2 * alan[2] - w / 2f);
            lp.topMargin = Math.round(alan[1] + (1 - y.y) / 2 * alan[3] - h / 2f);
            final int sira = i;
            t.setTag(i);
            // basit önizlemede yazı her zaman kaydırılabilir; gelişmişte panel açıkken
            if (panelAcik || basit) t.setOnTouchListener(new Surukle(alan, (mx, my, tasindi) -> katmanBirakildi(sira, mx, my, tasindi)));
            katmanKutu.addView(t, lp);
        }
        katmanZamanla(onizleyici.konumMs());
    }

    private void katmanBirakildi(int sira, float mx, float my, boolean tasindi) {
        Klip k = seciliKlip();
        int[] alan = onizleyici.alan();
        if (k == null || alan == null || sira >= k.katmanlar.size()) return;
        // dokunulan katmanın paneli açılsın (yazı ya da çıkartma)
        String panel = k.katmanlar.get(sira).cikartmaMi() ? "cikartma" : "yazi";
        if (!tasindi) {
            seciliKatman = sira;
            aracGoster(panel);
            katmanlariCiz();
            return;
        }
        aracAdi = panel;
        gecmiseKaydet();
        Katman y = k.katmanlar.get(sira);
        float yx = Katman.sinir((mx - alan[0]) / alan[2] * 2 - 1);
        float yy = Katman.sinir(1 - (my - alan[1]) / alan[3] * 2);
        if (!y.anaKareler.isEmpty()) {
            // ana kareli yazı: bırakılan yer bu anın ana karesi olur (diğerleri kalır)
            long yerel = sinirla(onizleyici.konumMs() - proje.baslangicMs(secili), 0, k.sureMs());
            float[] d = y.durum(yerel);
            float bx = y.x, by = y.y, bb = y.boyut, ba = y.aci;
            // görünümün merkezi taban konumdan kaydırılmış olarak çizildi; farkı ekle
            y.x = yx;
            y.y = yy;
            y.boyut = d[2];
            y.aci = d[3];
            y.anaKareEkle(yerel);
            y.x = bx;
            y.y = by;
            y.boyut = bb;
            y.aci = ba;
        } else {
            y.x = yx;
            y.y = yy;
        }
        seciliKatman = sira;
        projeDegisti();
    }

    /**
     * Basit önizlemede yazıların zamanlaması ve animasyonu: görünme aralığı dışında gizlenir,
     * giriş/çıkış sırasında saydamlık, ölçek ve kayma uygulanır. (Gelişmiş önizlemede videonun
     * içinde çizildiği için burada yalnızca tutamak vardır.)
     */
    private void katmanZamanla(long poz) {
        Klip k = seciliKlip();
        if (k == null || katmanKutu == null || onizleyici == null) return;
        boolean basit = onizleyici.basitMi();
        int[] alan = onizleyici.alan();
        if (alan == null) return;
        long yerel = poz - proje.baslangicMs(secili), sure = k.sureMs();
        boolean panelAcik = "yazi".equals(aracAdi) || "cikartma".equals(aracAdi);
        for (int n = 0; n < katmanKutu.getChildCount(); n++) {
            View v = katmanKutu.getChildAt(n);
            if (!(v.getTag() instanceof Integer)) continue;
            int i = (Integer) v.getTag();
            if (i >= k.katmanlar.size()) continue;
            Katman y = k.katmanlar.get(i);
            long an = Math.max(0, Math.min(sure, yerel));
            float[] d = y.durum(an);
            float olcekOrani = d[2] / Math.max(0.05f, y.boyut);
            boolean duzenleniyor = panelAcik && i == seciliKatman;
            float[] a = duzenleniyor ? new float[]{1f, 1f, 0f, 1f, 0f} : y.anim(yerel, sure);
            boolean gorunur = duzenleniyor || (yerel >= 0 && yerel < sure && y.gorunur(yerel, sure));
            if (basit || duzenleniyor) v.setAlpha(gorunur ? Math.max(0f, Math.min(1f, a[0])) : 0f);
            v.setScaleX(a[1] * olcekOrani);
            v.setScaleY(a[1] * olcekOrani);
            v.setRotation(d[3] + a[4]);
            v.setTranslationX((d[0] - y.x) / 2f * alan[2]);
            v.setTranslationY(-(d[1] - y.y) / 2f * alan[3] - a[2] * alan[3] / 2f);
        }
    }

    /** Ana karesi olan katman değişince (taşıma, boyut, açı) o andaki ana kare güncellenir. */
    private void anaKareGuncelle(Katman y) {
        Klip k = seciliKlip();
        if (y.anaKareler.isEmpty() || k == null) return;
        long yerel = sinirla(onizleyici.konumMs() - proje.baslangicMs(secili), 0, Math.max(0, k.sureMs()));
        float[] d = y.durum(yerel);
        float bx = y.x, by = y.y;
        y.x = d[0];
        y.y = d[1];
        y.anaKareEkle(yerel);
        y.x = bx;
        y.y = by;
    }

    interface Birak { void birak(float mx, float my, boolean tasindi); }

    /** Önizlemedeki bir öğeyi parmakla taşı; bırakınca merkez noktası bildirilir. */
    private static final class Surukle implements View.OnTouchListener {
        private final Birak birak;
        private float dx, dy, x0, y0;
        private boolean tasindi;

        Surukle(int[] alan, Birak birak) {
            this.birak = birak;
        }

        @Override
        public boolean onTouch(View v, MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    dx = v.getX() - e.getRawX();
                    dy = v.getY() - e.getRawY();
                    x0 = e.getRawX();
                    y0 = e.getRawY();
                    tasindi = false;
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (!tasindi && Math.hypot(e.getRawX() - x0, e.getRawY() - y0) < 8) return true;
                    v.setX(e.getRawX() + dx);
                    v.setY(e.getRawY() + dy);
                    tasindi = true;
                    return true;
                case MotionEvent.ACTION_UP:
                    birak.birak(v.getX() + v.getWidth() / 2f, v.getY() + v.getHeight() / 2f, tasindi);
                    return true;
                default:
                    return false;
            }
        }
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

    /** Klip seçmeden çalışan (projenin tamamına ait) araçlar. */
    private static boolean projeAraci(String kimlik) {
        switch (kimlik) {
            case "oran": case "muzik": case "gecis": case "arka": case "sablon": case "kayit": case "sesefekti": case "oku":
            case "sesklibi": case "ust": case "altyazi": case "bosluk":
                return true;
            default:
                return false;
        }
    }

    private void aracSecildi(String kimlik) {
        Klip k = seciliKlip();
        if ("sablon".equals(kimlik) && proje.klipler.isEmpty()) { sablonSec(); return; }
        if ((k == null && !projeAraci(kimlik)) || (proje.klipler.isEmpty() && !"muzik".equals(kimlik)
                && !"oran".equals(kimlik) && !"gecis".equals(kimlik))) {
            Toast.makeText(this, "Önce bir video ekleyelim", Toast.LENGTH_SHORT).show();
            videoSec();
            return;
        }
        switch (kimlik) {
            case "bol": bol(); return;
            case "donuk": donukKare(); return;
            case "ters": tersCevir(); return;
            case "kayit":
                if (Build.VERSION.SDK_INT >= 23 && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                    requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_MIKROFON);
                    return;
                }
                aracGoster("kayit".equals(aracAdi) && kaydedici == null ? null : "kayit");
                return;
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
        if (!"muzik".equals(kimlik) && dinleyiciCalar != null) {
            ana.removeCallbacks(dinlemeKontrol);
            dinleyiciCalar.release();
            dinleyiciCalar = null;
        }
        String onceki = aracAdi;
        aracAdi = kimlik;
        for (int n = 0; n < araclar.getChildCount(); n++) {
            LinearLayout v = (LinearLayout) araclar.getChildAt(n);
            boolean aktif = kimlik != null && kimlik.equals(v.getTag());
            v.setBackground(aktif ? yuvarlak(0x262F8CFF, dp(12), 0) : null);
            ((ImageView) v.getChildAt(0)).setImageTintList(ColorStateList.valueOf(aktif ? MAVI : Color.WHITE));
            ((TextView) v.getChildAt(1)).setTextColor(aktif ? Color.WHITE : SOLUK);
        }
        aracIcerik.removeAllViews();
        if (katmanKutu != null) katmanKutu.post(this::katmanlariCiz);
        if (cizelge != null && ("ust".equals(kimlik) || "sesklibi".equals(kimlik) || "muzik".equals(kimlik)
                || "ust".equals(onceki) || "sesklibi".equals(onceki) || "muzik".equals(onceki))) {
            cizelge.post(this::seridiCiz);
        }
        Klip k = seciliKlip();
        if (kimlik == null || (k == null && !projeAraci(kimlik))) {
            aracPaneli.setVisibility(View.GONE);
            return;
        }
        aracPaneli.setVisibility(View.VISIBLE);
        switch (kimlik) {
            case "kirp":
                aracBaslik.setText(k.resim ? "Fotoğrafın süresi" : "Kırp");
                if (k.resim) fotoSuresiPaneli(k);
                else kirpPaneli(k);
                break;
            case "hiz":
                aracBaslik.setText("Hız");
                if (k.resim) { not("Fotoğraflarda hız yok; ne kadar görüneceğini Kırp'tan ayarlayabilirsin."); break; }
                secenekler(new String[]{"0.25x", "0.5x", "0.75x", "1x", "1.5x", "2x", "3x", "4x"}, hizYazi(k.hiz),
                        s -> { gecmiseKaydet(); k.hiz = Float.parseFloat(s.replace("x", "")); projeDegisti(); });
                not("Hız değişince ses tonu korunur.");
                TextView egriBaslik = yazi("📈 Hız eğrisi", 12, Color.WHITE, true);
                egriBaslik.setPadding(0, dp(8), 0, 0);
                aracIcerik.addView(egriBaslik);
                secenekler(Klip.EGRI_ADLARI, Efektler.ad(Klip.EGRILER, Klip.EGRI_ADLARI, k.hizEgri),
                        s -> { gecmiseKaydet(); k.hizEgri = Efektler.kimlik(Klip.EGRILER, Klip.EGRI_ADLARI, s); projeDegisti(); });
                not("Eğri klibin hızını parça parça değiştirir (ör. yavaş-hızlı-yavaş). Yukarıdaki hızla birlikte çalışır."
                        + (k.egriVar() ? " Klip artık " + sure(k.sureMs()) + "." : ""));
                break;
            case "ses":
                aracBaslik.setText("Ses");
                if (!k.sesVar) not(k.resim ? "Fotoğrafların sesi yok; aşağıdan müzik ya da ses ekleyebilirsin." : "Bu videoda ses kaydı yok.");
                else sesPaneli(k);
                sesEkleBolumu();
                break;
            case "kayit":
                aracBaslik.setText("🎙️ Seslendirme");
                kayitPaneli();
                break;
            case "oku":
                aracBaslik.setText("🗣️ Yazıyı seslendir");
                okuPaneli();
                break;
            case "sesefekti":
                aracBaslik.setText("🔔 Ses efektleri");
                sesEfektiPaneli();
                break;
            case "sesklibi":
                aracBaslik.setText("Ses");
                sesKlibiPaneli();
                break;
            case "ust":
                aracBaslik.setText("🖼️ Üst video (resim içinde resim)");
                ustPaneli();
                break;
            case "arka":
                aracBaslik.setText("Arka plan");
                secenekler(new String[]{"Siyah", "Bulanık"}, proje.bulanikMi() ? "Bulanık" : "Siyah",
                        x -> { gecmiseKaydet(); proje.arkaPlan = "Bulanık".equals(x) ? "bulanik" : "siyah"; projeDegisti(); });
                not("Bulanık: oran dışında kalan boşluklar (ör. yatay videoyu 9:16 yapınca) videonun bulanık hâliyle dolar.");
                if ("orijinal".equals(proje.oran)) {
                    Button oran916 = hapDugme("9:16 yap", false);
                    oran916.setOnClickListener(v -> { gecmiseKaydet(); proje.oran = "9:16"; proje.arkaPlan = "bulanik"; projeDegisti(); });
                    aracIcerik.addView(oran916);
                }
                if (!onizleyici.katmanlarGorunur()) not("Bu telefonda önizlemede küçük resimle gösterilir; dışa aktarılan videoda gerçek bulanık video olur.");
                break;
            case "bosluk":
                aracBaslik.setText("🔇 Boşlukları kes");
                boslukPaneli();
                break;
            case "altyazi":
                aracBaslik.setText("📝 Altyazı");
                altyaziPaneli();
                break;
            case "sablon":
                aracBaslik.setText("🧩 Şablonlar");
                sablonPaneli();
                break;
            case "efekt":
                aracBaslik.setText("Efekt");
                secenekler(Efektler.EFEKT_ADLARI, Efektler.ad(Efektler.EFEKTLER, Efektler.EFEKT_ADLARI, k.efekt),
                        s -> { gecmiseKaydet(); k.efekt = Efektler.kimlik(Efektler.EFEKTLER, Efektler.EFEKT_ADLARI, s); projeDegisti(); });
                for (int i = 1; i < Efektler.EFEKTLER.length; i++) {
                    if (Efektler.EFEKTLER[i].equals(k.efekt)) not("✨ " + Efektler.EFEKT_ADLARI[i] + ": " + Efektler.EFEKT_ACIKLAMALARI[i]);
                }
                if (onizleyici.basitMi()) not("Bu telefonda efektler önizlemede görünmez; dışa aktarılan videoda vardır.");
                Button hepsine = hapDugme("Tüm kliplere uygula", false);
                hepsine.setOnClickListener(v -> {
                    gecmiseKaydet();
                    for (Klip x : proje.klipler) x.efekt = k.efekt;
                    projeDegisti();
                    Toast.makeText(this, "Efekt tüm kliplere uygulandı", Toast.LENGTH_SHORT).show();
                });
                aracIcerik.addView(hepsine);
                break;
            case "filtre":
                aracBaslik.setText("Filtre");
                secenekler(FILTRE_ADLARI, filtreAdi(k.filtre), s -> { gecmiseKaydet(); k.filtre = filtreKimligi(s); projeDegisti(); });
                if (!"yok".equals(k.filtre)) {
                    yuzdeKaydirici("Yoğunluk", Math.round(k.filtreGuc * 100), 0, 100, v -> k.filtreGuc = v / 100f);
                }
                if (onizleyici.basitMi()) not("Bu telefonda renkler önizlemede yalnızca fotoğraflarda görünür; dışa aktarılan videoda hepsi vardır.");
                Button filtreHepsine = hapDugme("Tüm kliplere uygula", false);
                filtreHepsine.setOnClickListener(v -> {
                    gecmiseKaydet();
                    for (Klip x : proje.klipler) { x.filtre = k.filtre; x.filtreGuc = k.filtreGuc; }
                    projeDegisti();
                    Toast.makeText(this, "Filtre tüm kliplere uygulandı", Toast.LENGTH_SHORT).show();
                });
                aracIcerik.addView(filtreHepsine);
                break;
            case "ayarla":
                aracBaslik.setText("🎨 Ayarla");
                ayarPaneli(k);
                break;
            case "kadraj":
                aracBaslik.setText("✂️ Kadraj");
                kadrajPaneli(k);
                break;
            case "yazi":
                aracBaslik.setText("Yazı");
                katmanPaneli(k, false);
                break;
            case "cikartma":
                aracBaslik.setText("Çıkartma");
                katmanPaneli(k, true);
                break;
            case "gecis":
                aracBaslik.setText("Geçiş");
                gecisPaneli();
                break;
            case "dondur":
                aracBaslik.setText("Döndür");
                secenekler(new String[]{"0°", "90°", "180°", "270°"}, k.dondur + "°",
                        s -> { gecmiseKaydet(); k.dondur = Integer.parseInt(s.replace("°", "")); projeDegisti(); });
                not("Saat yönünde döndürür.");
                aynaBolumu(k);
                break;
            case "arkasil":
                aracBaslik.setText("Arka planı sil");
                arkaSilPaneli(k);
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

    /** 🔀 Geçiş: tek bir klip sınırı ya da tümü; tür ve süre. */
    private void gecisPaneli() {
        int n = proje.klipler.size();
        if (gecisSinir >= n - 1) gecisSinir = -1;
        LinearLayout kapsam = satir();
        Button tum = hapDugme("Tüm geçişler", gecisSinir < 0);
        tum.setOnClickListener(v -> { gecisSinir = -1; aracGoster("gecis"); });
        kapsam.addView(tum);
        if (n > 1) {
            int sinir = gecisSinir >= 0 ? gecisSinir : Math.max(0, Math.min(secili, n - 2));
            Button bu = hapDugme("Klip " + (sinir + 1) + " → " + (sinir + 2), gecisSinir >= 0);
            bu.setOnClickListener(v -> { gecisSinir = sinir; aracGoster("gecis"); });
            kapsam.addView(bu);
        }
        aracIcerik.addView(kapsam);
        String simdiki = gecisSinir >= 0 ? proje.gecisSonra(gecisSinir) : proje.gecis;
        secenekler(Efektler.GECIS_ADLARI, Efektler.ad(Efektler.GECISLER, Efektler.GECIS_ADLARI, simdiki), x -> {
            gecmiseKaydet();
            String g = Efektler.kimlik(Efektler.GECISLER, Efektler.GECIS_ADLARI, x);
            if (gecisSinir >= 0) {
                proje.klipler.get(gecisSinir).gecis = g;
            } else {
                proje.gecis = g;
                for (Klip k : proje.klipler) k.gecis = "";   // tümü: klip başına seçimler sıfırlanır
            }
            projeDegisti();
            aracGoster("gecis");
            if (gecisSinir >= 0) onizleyici.git(Math.max(0, proje.baslangicMs(gecisSinir + 1) - 1200));
        });
        aracIcerik.addView(yazi("Süre", 11, SOLUK, false));
        String[] sureler = new String[Efektler.GECIS_SURELERI.length];
        for (int i = 0; i < sureler.length; i++) {
            long d = Efektler.GECIS_SURELERI[i];
            sureler[i] = (d % 1000 == 0 ? String.valueOf(d / 1000) : String.valueOf(d / 1000f).replace('.', ',')) + " sn";
        }
        long en = Efektler.GECIS_SURELERI[0];
        for (long d : Efektler.GECIS_SURELERI) if (Math.abs(d - proje.gecisMs) < Math.abs(en - proje.gecisMs)) en = d;
        String secSure = sureler[0];
        for (int i = 0; i < sureler.length; i++) if (Efektler.GECIS_SURELERI[i] == en) secSure = sureler[i];
        secenekler(sureler, secSure, x -> {
            gecmiseKaydet();
            for (int i = 0; i < sureler.length; i++) if (sureler[i].equals(x)) proje.gecisMs = Efektler.GECIS_SURELERI[i];
            projeDegisti();
        });
        not(gecisSinir >= 0 ? "Yalnızca bu iki klip arasındaki geçiş değişir. Zaman çizelgesinde klipler arasındaki düğmelerle başka bir sınırı seç."
                : "Tüm klip sınırlarına uygulanır. Kararma videonun başına ve sonuna da yumuşak giriş/çıkış ekler.");
    }

    interface YuzdeDegeri { void ata(int v); }

    /** Etiketli kaydırıcı: ad + anlık değer; bırakınca proje güncellenir (geri alınabilir). */
    private SeekBar yuzdeKaydirici(String ad, int deger, int alt, int ust, YuzdeDegeri ata) {
        LinearLayout r = satir();
        r.setPadding(0, dp(2), 0, 0);
        TextView a = yazi(ad, 12, SOLUK, false);
        r.addView(a, new LinearLayout.LayoutParams(dp(84), -2));
        SeekBar sb = kaydirici(ust - alt, deger - alt);
        r.addView(sb, new LinearLayout.LayoutParams(0, -2, 1));
        TextView d = yazi(isaretli(deger, alt), 12, Color.WHITE, true);
        d.setGravity(Gravity.END);
        r.addView(d, new LinearLayout.LayoutParams(dp(40), -2));
        sb.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            ata.ata(p + alt);
            d.setText(isaretli(p + alt, alt));
            if (onizleyici != null && onizleyici.basitMi()) onizleyici.guncelle(proje, secili);
        }, this::projeDegisti));
        aracIcerik.addView(r);
        return sb;
    }

    private static String isaretli(int v, int alt) {
        return alt < 0 && v > 0 ? "+" + v : String.valueOf(v);
    }

    /** 🎨 Renk ince ayarları: parlaklık, kontrast, doygunluk, sıcaklık, ton, solgunluk. */
    /** ↔️ / ↕️ Aynala: döndürmeyle birlikte kullanılabilir, efekt yuvasını işgal etmez. */
    private void aynaBolumu(Klip k) {
        LinearLayout r = satir();
        r.setPadding(0, dp(8), 0, 0);
        Button yatay = hapDugme("↔️ Aynala", k.aynaYatay);
        yatay.setOnClickListener(v -> { gecmiseKaydet(); k.aynaYatay = !k.aynaYatay; projeDegisti(); aracGoster("dondur"); });
        r.addView(yatay);
        Button dikey = hapDugme("↕️ Baş aşağı", k.aynaDikey);
        dikey.setOnClickListener(v -> { gecmiseKaydet(); k.aynaDikey = !k.aynaDikey; projeDegisti(); aracGoster("dondur"); });
        r.addView(dikey);
        Button hepsi = hapDugme("Tüm kliplere uygula", false);
        hepsi.setOnClickListener(v -> {
            gecmiseKaydet();
            for (Klip x : proje.klipler) { x.aynaYatay = k.aynaYatay; x.aynaDikey = k.aynaDikey; }
            projeDegisti();
            Toast.makeText(this, "Aynalama tüm kliplere uygulandı", Toast.LENGTH_SHORT).show();
        });
        r.addView(hepsi);
        aracIcerik.addView(r);
        not("Aynala sağ ile solu, baş aşağı yukarı ile aşağıyı değiştirir (ön kamera videoları için).");
    }

    /** ◆ Ayarla panelinde kaydırıcılar başlangıç mı, bitiş (renk geçişi) mi değiştiriyor. */
    private boolean ayarSonDuzenleniyor;

    private void ayarPaneli(Klip k) {
        if (k.ayar.length < Renk.AYARLAR.length) k.ayar = java.util.Arrays.copyOf(k.ayar, Renk.AYARLAR.length);
        if (k.ayarSon == null) ayarSonDuzenleniyor = false;
        renkGecisiBolumu(k);
        float[] hedef = ayarSonDuzenleniyor ? k.ayarSon : k.ayar;
        int adet = ayarSonDuzenleniyor ? Renk.AYARLAR.length - 1 : Renk.AYARLAR.length;  // vinyet geçişsiz
        for (int i = 0; i < adet; i++) {
            int sira = i;
            yuzdeKaydirici(Renk.AYAR_ADLARI[i], Math.round(hedef[i] * 100), -100, 100, v -> hedef[sira] = v / 100f);
        }
        LinearLayout r = satir();
        r.setPadding(0, dp(6), 0, 0);
        Button sifir = hapDugme("Sıfırla", false);
        sifir.setOnClickListener(v -> {
            gecmiseKaydet();
            k.ayar = new float[Renk.AYARLAR.length];
            k.ayarSon = null;
            ayarSonDuzenleniyor = false;
            projeDegisti();
            aracGoster("ayarla");
        });
        r.addView(sifir);
        Button oto = hapDugme("✨ Otomatik iyileştir", true);
        oto.setOnClickListener(v -> {
            gecmiseKaydet();
            // dengeli bir başlangıç: biraz kontrast ve canlılık, hafif sıcaklık
            k.ayar = new float[]{0.04f, 0.18f, 0.22f, 0.08f, 0f, 0f, 0.15f};
            projeDegisti();
            aracGoster("ayarla");
        });
        r.addView(oto);
        Button hepsi = hapDugme("Tüm kliplere uygula", false);
        hepsi.setOnClickListener(v -> {
            gecmiseKaydet();
            for (Klip x : proje.klipler) {
                x.ayar = k.ayar.clone();
                x.ayarSon = k.ayarSon == null ? null : k.ayarSon.clone();
            }
            projeDegisti();
            Toast.makeText(this, "Ayarlar tüm kliplere uygulandı", Toast.LENGTH_SHORT).show();
        });
        r.addView(hepsi);
        HorizontalScrollView rk = new HorizontalScrollView(this);
        rk.setHorizontalScrollBarEnabled(false);
        rk.addView(r);
        aracIcerik.addView(rk);
        if (onizleyici.basitMi()) not("Bu telefonda renk ayarları önizlemede yalnızca fotoğraflarda görünür; dışa aktarılan videoda hepsi vardır.");
    }

    /**
     * ◆ Renk geçişi: klibin başındaki ve sonundaki ayarlar ayrı; arası yumuşakça kayar
     * (ör. siyah beyazdan renkliye, gündüzden akşama).
     */
    private void renkGecisiBolumu(Klip k) {
        LinearLayout r = satir();
        r.setPadding(0, 0, 0, dp(4));
        if (k.ayarSon == null) {
            Button ac = hapDugme("◆ Renk geçişi ekle", false);
            ac.setOnClickListener(v -> {
                gecmiseKaydet();
                k.ayarSon = k.ayar.clone();
                ayarSonDuzenleniyor = true;
                projeDegisti();
                aracGoster("ayarla");
                Toast.makeText(this, "Şimdi klibin SONUNDAKİ rengi ayarla; başlangıçtan oraya yumuşakça geçer", Toast.LENGTH_LONG).show();
            });
            r.addView(ac);
            Button hazir = hapDugme("⚫→🌈 Siyah beyazdan renkliye", false);
            hazir.setOnClickListener(v -> {
                gecmiseKaydet();
                k.ayarSon = k.ayar.clone();
                k.ayar[2] = -1f;   // doygunluk: başta renksiz
                k.ayarSon[2] = Math.max(0f, k.ayarSon[2]);
                ayarSonDuzenleniyor = false;
                projeDegisti();
                aracGoster("ayarla");
            });
            r.addView(hazir);
            Button aksam = hapDugme("🌅 Akşama doğru", false);
            aksam.setOnClickListener(v -> {
                gecmiseKaydet();
                k.ayarSon = k.ayar.clone();
                k.ayarSon[0] = k.ayar[0] - 0.25f;   // parlaklık
                k.ayarSon[3] = Math.min(1f, k.ayar[3] + 0.6f);   // sıcaklık
                ayarSonDuzenleniyor = false;
                projeDegisti();
                aracGoster("ayarla");
            });
            r.addView(aksam);
        } else {
            Button bas = hapDugme("◆ Başlangıç", !ayarSonDuzenleniyor);
            bas.setOnClickListener(v -> { ayarSonDuzenleniyor = false; aracGoster("ayarla"); });
            r.addView(bas);
            Button son = hapDugme("◆ Bitiş", ayarSonDuzenleniyor);
            son.setOnClickListener(v -> { ayarSonDuzenleniyor = true; aracGoster("ayarla"); });
            r.addView(son);
            Button kaldir = hapDugme("Geçişi kaldır", false);
            kaldir.setOnClickListener(v -> {
                gecmiseKaydet();
                k.ayarSon = null;
                ayarSonDuzenleniyor = false;
                projeDegisti();
                aracGoster("ayarla");
            });
            r.addView(kaldir);
        }
        HorizontalScrollView rk = new HorizontalScrollView(this);
        rk.setHorizontalScrollBarEnabled(false);
        rk.addView(r);
        aracIcerik.addView(rk);
        if (k.ayarSon != null) {
            not(ayarSonDuzenleniyor ? "Klibin SONUNDAKİ renk ayarlanıyor; renk başlangıçtan buraya yumuşakça kayar."
                    : "Klibin BAŞINDAKİ renk ayarlanıyor. Bitiş rengi için ◆ Bitiş'e dokun.");
        }
    }

    /** ✂️ Kadraj: yakınlaştır ve görüntüyü kaydır (çerçeve dışına taşmaz). */
    private void kadrajPaneli(Klip k) {
        LinearLayout ot = satir();
        Button takip = hapDugme(k.takipVar() ? "🎯 Kişi takip ediliyor ✓" : "🎯 Kişiyi takip et", k.takipVar());
        takip.setOnClickListener(v -> otoKadraj(java.util.Collections.singletonList(k), false));
        ot.addView(takip);
        Button dikey = hapDugme("📱 Akıllı dikey video", false);
        dikey.setOnClickListener(v -> otoKadraj(new ArrayList<>(proje.klipler), true));
        ot.addView(dikey);
        if (k.takip != null) {
            Button kapat = hapDugme("Takibi kapat", false);
            kapat.setOnClickListener(v -> { gecmiseKaydet(); k.takip = null; projeDegisti(); aracGoster("kadraj"); });
            ot.addView(kapat);
        }
        HorizontalScrollView otk = new HorizontalScrollView(this);
        otk.setHorizontalScrollBarEnabled(false);
        otk.addView(ot);
        aracIcerik.addView(otk);
        if (k.dondur != 0) not("Döndürülmüş klipte kişi takibi çalışmaz; önce döndürmeyi kaldır.");
        yuzdeKaydirici("Yakınlık %", Math.round(k.kadrajOlcek * 100), 100, 300, v -> { k.kadrajOlcek = v / 100f; k.kadrajSinirla(); });
        yuzdeKaydirici("Yatay", Math.round(k.kadrajX * 100), -200, 200, v -> { k.takip = null; k.kadrajX = v / 100f; k.kadrajSinirla(); });
        yuzdeKaydirici("Dikey", Math.round(k.kadrajY * 100), -200, 200, v -> { k.takip = null; k.kadrajY = v / 100f; k.kadrajSinirla(); });
        LinearLayout r = satir();
        r.setPadding(0, dp(6), 0, 0);
        String[] adlar = {"Sığdır", "Doldur", "Yakın", "Çok yakın"};
        float[] olcekler = {1f, 0f, 1.5f, 2.2f};
        for (int i = 0; i < adlar.length; i++) {
            float o = olcekler[i];
            Button b = hapDugme(adlar[i], false);
            b.setOnClickListener(v -> {
                gecmiseKaydet();
                k.kadrajOlcek = o > 0 ? o : doldurmaOlcegi(k);
                k.kadrajX = 0;
                k.kadrajY = 0;
                k.kadrajSinirla();
                projeDegisti();
                aracGoster("kadraj");
            });
            r.addView(b);
        }
        Button hepsi = hapDugme("Tüm kliplere uygula", false);
        hepsi.setOnClickListener(v -> {
            gecmiseKaydet();
            for (Klip x : proje.klipler) { x.kadrajOlcek = k.kadrajOlcek; x.kadrajX = k.kadrajX; x.kadrajY = k.kadrajY; x.kadrajSinirla(); }
            projeDegisti();
        });
        r.addView(hepsi);
        HorizontalScrollView rk = new HorizontalScrollView(this);
        rk.setHorizontalScrollBarEnabled(false);
        rk.addView(r);
        aracIcerik.addView(rk);
        not("Doldur: oran dışında kalan siyah boşluk kalmayacak kadar yakınlaştırır (ör. yatay videoyu 9:16'da tam ekran yapar). Kaydırarak görüntünün hangi kısmının görüneceğini seç.");
    }

    /**
     * 🎯 Otomatik kadraj: kliplerdeki kişiyi bulur, kadrajı onu ortada tutacak biçimde
     * yumuşakça kaydırır. dikey: proje oranı "orijinal" ise 9:16 yapılır (akıllı dikey video).
     * Telefonda, internetsiz çalışır (arka plan silmedeki kişi ayırma modeli).
     */
    private void otoKadraj(List<Klip> klipler, boolean dikey) {
        List<Klip> hedef = new ArrayList<>();
        for (Klip k : klipler) if (k.dondur == 0) hedef.add(k);
        if (hedef.isEmpty()) { Toast.makeText(this, "Döndürülmüş klipte kişi takibi çalışmaz", Toast.LENGTH_SHORT).show(); return; }
        onizleyici.durdur();
        AtomicBoolean iptal = new AtomicBoolean();
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(dp(20), dp(16), dp(20), dp(8));
        TextView bilgi = yazi("Kişi aranıyor…", 13, SOLUK, false);
        kutu.addView(bilgi);
        ProgressBar cubuk = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        cubuk.setMax(1000);
        kutu.addView(cubuk);
        AlertDialog pencere = new AlertDialog.Builder(this).setTitle("🎯 Otomatik kadraj").setView(kutu).setCancelable(false)
                .setNegativeButton("İptal", (d, w) -> iptal.set(true)).show();
        new Thread(() -> {
            List<float[]> yollar = new ArrayList<>();
            int bulunamayan = 0;
            try {
                KisiAyirici ay = KisiAyirici.yukle(this);
                for (int i = 0; i < hedef.size() && !iptal.get(); i++) {
                    Klip k = hedef.get(i);
                    int sira = i;
                    float[] yol;
                    if (k.resim) {
                        float[] m = KisiTakip.merkez(ay.maske(KisiAyirici.resimYukle(this, k.uri, 512)), KisiAyirici.BOYUT);
                        yol = m == null ? null : new float[]{0, m[0], m[1]};
                    } else {
                        long[] zaman = KisiTakip.ornekZamanlari(k.basMs, k.sonMs);
                        float[][] olcum = new float[zaman.length][];
                        MediaMetadataRetriever r = new MediaMetadataRetriever();
                        try {
                            r.setDataSource(this, k.uri);
                            for (int j = 0; j < zaman.length && !iptal.get(); j++) {
                                Bitmap b = android.os.Build.VERSION.SDK_INT >= 27
                                        ? r.getScaledFrameAtTime(zaman[j] * 1000, MediaMetadataRetriever.OPTION_CLOSEST, 320, 320)
                                        : r.getFrameAtTime(zaman[j] * 1000, MediaMetadataRetriever.OPTION_CLOSEST);
                                if (b != null) {
                                    olcum[j] = KisiTakip.merkez(ay.maske(b), KisiAyirici.BOYUT);
                                    b.recycle();
                                }
                                int yuzde = (int) (1000L * (sira * zaman.length + j + 1) / ((long) hedef.size() * zaman.length));
                                String yazi = "Klip " + (sira + 1) + "/" + hedef.size() + ": kişi aranıyor…";
                                ana.post(() -> { cubuk.setProgress(yuzde); bilgi.setText(yazi); });
                            }
                        } finally {
                            r.release();
                        }
                        yol = KisiTakip.yol(zaman, olcum);
                    }
                    if (yol == null) bulunamayan++;
                    yollar.add(yol);
                }
            } catch (Exception e) {
                ana.post(() -> { pencere.dismiss(); if (!iptal.get()) hataGoster("Kişi takibi yapılamadı", e); });
                return;
            }
            int bulunmayan = bulunamayan;
            ana.post(() -> {
                pencere.dismiss();
                if (iptal.get()) return;
                gecmiseKaydet();
                if (dikey && "orijinal".equals(proje.oran)) proje.oran = "9:16";
                int uygulanan = 0;
                for (int i = 0; i < yollar.size(); i++) {
                    Klip k = hedef.get(i);
                    if (yollar.get(i) == null || !proje.klipler.contains(k)) continue;
                    k.takip = yollar.get(i);
                    k.kadrajX = 0;
                    k.kadrajY = 0;
                    // çıktı ile kaynak aynı yöndeyse (ör. dikey video 9:16'da) takip için biraz yakınlaş
                    k.kadrajOlcek = Math.max(doldurmaOlcegi(k), Math.max(k.kadrajOlcek, 1.35f));
                    k.kadrajOlcek = Math.min(3f, k.kadrajOlcek);
                    uygulanan++;
                }
                projeDegisti();
                aracGoster("kadraj");
                String m = uygulanan == 0 ? "Videoda kişi bulunamadı"
                        : "🎯 " + uygulanan + " klipte kişi ortada tutulacak"
                        + (bulunmayan > 0 ? " (" + bulunmayan + " klipte kişi yok)" : "");
                Toast.makeText(this, m, Toast.LENGTH_LONG).show();
            });
        }, "takip").start();
    }

    /** Oran boşluğu kalmayacak yakınlaştırma: çıktı oranı / kaynağın oranı. */
    private float doldurmaOlcegi(Klip k) {
        int[] c = proje.ciktiBoyutu();
        float cikti = c[0] / (float) c[1], kaynak = k.gorunenEn() / (float) Math.max(1, k.gorunenBoy());
        return Math.max(1f, Math.min(3f, Math.max(cikti / kaynak, kaynak / cikti)));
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

    private void fotoSuresiPaneli(Klip k) {
        TextView deger = yazi(saniyeYazi(k.sonMs), 13, Color.WHITE, true);
        aracIcerik.addView(deger);
        SeekBar s = kaydirici((int) (Klip.FOTO_AZAMI_MS - 1000) / 500, (int) (k.sonMs - 1000) / 500);
        s.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            k.sonMs = 1000 + p * 500L;
            deger.setText(saniyeYazi(k.sonMs));
        }, this::projeDegisti));
        aracIcerik.addView(s);
        secenekler(new String[]{"2 sn", "3 sn", "5 sn", "10 sn"}, (k.sonMs / 1000) + " sn", x -> {
            gecmiseKaydet();
            k.sonMs = Long.parseLong(x.replace(" sn", "")) * 1000;
            projeDegisti();
        });
        Button hepsi = hapDugme("Tüm fotoğraflara uygula", false);
        hepsi.setOnClickListener(v -> {
            gecmiseKaydet();
            for (Klip x : proje.klipler) if (x.resim) x.sonMs = k.sonMs;
            projeDegisti();
            Toast.makeText(this, "Tüm fotoğraflar " + saniyeYazi(k.sonMs), Toast.LENGTH_SHORT).show();
        });
        aracIcerik.addView(hepsi);
        not("İpucu: Efekt → Yakınlaş ile fotoğraf canlı görünür.");
    }

    private static String saniyeYazi(long ms) {
        float sn = ms / 1000f;
        return (sn == (int) sn ? String.valueOf((int) sn) : String.format(Locale.US, "%.1f", sn).replace('.', ',')) + " saniye";
    }

    private void sesPaneli(Klip k) {
        LinearLayout s = satir();
        TextView deger = yazi("", 13, Color.WHITE, true);
        Runnable yaz = () -> deger.setText(k.sessiz ? "Sessiz" : "%" + Math.round(k.ses * 100));
        yaz.run();
        SeekBar kay = kaydirici(200, k.sessiz ? 0 : Math.round(k.ses * 100));
        kay.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            k.ses = p / 100f;
            k.sessiz = p == 0;
            yaz.run();
        }, this::projeDegisti));
        s.addView(kay, new LinearLayout.LayoutParams(0, -2, 1));
        s.addView(deger, new LinearLayout.LayoutParams(dp(56), -2));
        aracIcerik.addView(s);
        secenekler(new String[]{"Sessiz", "%50", "%100", "%150", "%200"}, k.sessiz ? "Sessiz" : "%" + Math.round(k.ses * 100), x -> {
            gecmiseKaydet();
            k.sessiz = "Sessiz".equals(x);
            if (!k.sessiz) k.ses = Integer.parseInt(x.substring(1)) / 100f;
            projeDegisti();
        });
        yumusakSecici(k.sesGirisMs, k.sesCikisMs, v -> k.sesGirisMs = v, v -> k.sesCikisMs = v);
        gurultuSecici(k.gurultu, v -> k.gurultu = v, v -> { for (Klip x : proje.klipler) x.gurultu = v; });
        sesDegistirSecici(k.sesEfekti, v -> k.sesEfekti = v);
        not("%100 üstü sesi yükseltir; çok yükseltmek cızırtı yapabilir. Yumuşak başla/bitir sesi kesik değil, "
                + "yavaşça açıp kapatır (dışa aktarılan videoda).");
    }

    /** Yazı ya da çıkartma katmanları: listele, ekle, düzenle, sil. */
    private void katmanPaneli(Klip k, boolean cikartma) {
        List<Integer> bunlar = new ArrayList<>();
        for (int i = 0; i < k.katmanlar.size(); i++) if (k.katmanlar.get(i).cikartmaMi() == cikartma) bunlar.add(i);
        if (seciliKatman >= 0 && (seciliKatman >= k.katmanlar.size() || k.katmanlar.get(seciliKatman).cikartmaMi() != cikartma)) {
            seciliKatman = -1;
        }
        if (seciliKatman < 0 && !bunlar.isEmpty()) seciliKatman = bunlar.get(bunlar.size() - 1);

        // Katman seçimi + yeni
        HorizontalScrollView kaydir = new HorizontalScrollView(this);
        kaydir.setHorizontalScrollBarEnabled(false);
        LinearLayout sira = satir();
        sira.setPadding(0, dp(6), 0, dp(6));
        for (int n = 0; n < bunlar.size(); n++) {
            int i = bunlar.get(n);
            Katman y = k.katmanlar.get(i);
            String ad = cikartma ? y.metin : kisalt(y.metin.isEmpty() ? "Yazı " + (n + 1) : y.metin, 12);
            Button b = hapDugme(ad, i == seciliKatman);
            b.setOnClickListener(v -> { seciliKatman = i; aracGoster(aracAdi); katmanlariCiz(); });
            sira.addView(b);
        }
        if (!cikartma) {
            Button yeni = hapDugme("＋ Yeni yazı", false);
            yeni.setOnClickListener(v -> {
                gecmiseKaydet();
                Katman y = Katman.yazi("", bunlar.isEmpty() ? "alt" : "orta");
                k.katmanlar.add(y);
                seciliKatman = k.katmanlar.size() - 1;
                aracGoster(aracAdi);
            });
            sira.addView(yeni);
        }
        kaydir.addView(sira);
        aracIcerik.addView(kaydir);

        if (cikartma) {
            // Çıkartma seçimi: dokun → ekle (seçili varsa onu değiştirmek için uzun bas)
            String[] gadlar = new String[Katman.CIKARTMA_GRUPLARI.length];
            for (int g = 0; g < gadlar.length; g++) gadlar[g] = Katman.CIKARTMA_GRUPLARI[g][0];
            cikartmaGrubu = Math.max(0, Math.min(gadlar.length - 1, cikartmaGrubu));
            secenekler(gadlar, gadlar[cikartmaGrubu], x -> {
                for (int g = 0; g < gadlar.length; g++) if (gadlar[g].equals(x)) cikartmaGrubu = g;
                aracGoster(aracAdi);
            });
            String[] grup = Katman.CIKARTMA_GRUPLARI[cikartmaGrubu];
            HorizontalScrollView ek = new HorizontalScrollView(this);
            ek.setHorizontalScrollBarEnabled(false);
            LinearLayout iki = new LinearLayout(this);
            iki.setOrientation(LinearLayout.VERTICAL);
            LinearLayout ust = satir(), alt = satir();
            iki.addView(ust);
            iki.addView(alt);
            for (int n = 1; n < grup.length; n++) {
                String e = grup[n];
                LinearLayout emoji = n % 2 == 1 ? ust : alt;
                TextView t = yazi(e, 26, Color.WHITE, false);
                t.setPadding(dp(6), dp(2), dp(6), dp(2));
                t.setOnClickListener(v -> {
                    gecmiseKaydet();
                    Katman y = Katman.cikartma(e);
                    y.x = Katman.sinir((float) (Math.random() * 0.8 - 0.4));
                    k.katmanlar.add(y);
                    seciliKatman = k.katmanlar.size() - 1;
                    projeDegisti();
                });
                emoji.addView(t);
            }
            ek.addView(iki);
            aracIcerik.addView(ek);
        }

        Katman y = seciliKatman >= 0 ? k.katmanlar.get(seciliKatman) : null;
        if (y == null) {
            not(cikartma ? "Bir çıkartmaya dokun; videoya eklenir. Önizlemede sürükleyerek taşıyabilirsin."
                    : "＋ Yeni yazı ile başla.");
            return;
        }
        if (!cikartma) {
            LinearLayout s = satir();
            EditText giris = new EditText(this);
            giris.setText(y.metin);
            giris.setHint("Yazını buraya yaz");
            giris.setTextColor(Color.WHITE);
            giris.setHintTextColor(SOLUK);
            giris.setBackgroundTintList(ColorStateList.valueOf(MAVI));
            giris.setSingleLine(true);
            giris.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
            s.addView(giris, new LinearLayout.LayoutParams(0, -2, 1));
            Button tamam = hapDugme("Uygula", true);
            tamam.setOnClickListener(v -> { gecmiseKaydet(); y.metin = giris.getText().toString().trim(); projeDegisti(); });
            s.addView(tamam);
            aracIcerik.addView(s);
            Button okut = hapDugme("🗣️ Bu yazıyı seslendir", false);
            okut.setOnClickListener(v -> {
                String m = giris.getText().toString().trim();
                if (m.isEmpty()) { Toast.makeText(this, "Önce yazıyı gir", Toast.LENGTH_SHORT).show(); return; }
                okuMetni = m;
                metniSeslendir(m, proje.baslangicMs(secili) + y.basMs);
            });
            aracIcerik.addView(okut);
            // ✨ Hazır stiller: her biri kendi görünüşüyle
            aracIcerik.addView(yazi("Hazır stiller", 11, SOLUK, false));
            HorizontalScrollView hk = new HorizontalScrollView(this);
            hk.setHorizontalScrollBarEnabled(false);
            LinearLayout hs = satir();
            hs.setPadding(0, dp(4), 0, dp(4));
            for (Katman.Hazir h : Katman.HAZIR_STILLER) {
                Katman ornek = y.kopya();
                h.uygula(ornek);
                ImageView iv = new ImageView(this);
                iv.setImageBitmap(YaziCizer.ciz(ornek, h.ad, dp(15)));
                iv.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
                iv.setPadding(dp(8), dp(6), dp(8), dp(6));
                iv.setBackground(yuvarlak(0xFF3A3F4B, dp(10), h.uyar(y) ? MAVI : 0x22FFFFFF));
                iv.setContentDescription("Hazır stil: " + h.ad);
                iv.setOnClickListener(v -> {
                    gecmiseKaydet();
                    h.uygula(y);
                    y.metin = giris.getText().toString().trim();
                    projeDegisti();
                });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, dp(44));
                lp.setMargins(0, 0, dp(6), 0);
                hs.addView(iv, lp);
            }
            hk.addView(hs);
            aracIcerik.addView(hk);
            // Renk
            HorizontalScrollView rk = new HorizontalScrollView(this);
            rk.setHorizontalScrollBarEnabled(false);
            LinearLayout renkler = satir();
            renkler.setPadding(0, dp(8), 0, dp(4));
            for (int i = 0; i < Katman.RENKLER.length; i++) {
                int renk = Katman.RENKLER[i];
                View d = new View(this);
                d.setBackground(yuvarlak(renk, dp(14), renk == y.renk ? MAVI : 0x55FFFFFF));
                d.setContentDescription(Katman.RENK_ADLARI[i]);
                d.setOnClickListener(v -> { gecmiseKaydet(); y.renk = renk; y.metin = giris.getText().toString().trim(); projeDegisti(); });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(28), dp(28));
                lp.setMargins(dp(4), 0, dp(4), 0);
                renkler.addView(d, lp);
            }
            rk.addView(renkler);
            aracIcerik.addView(rk);
            secenekler(Katman.STIL_ADLARI, Efektler.ad(Katman.STILLER, Katman.STIL_ADLARI, y.stil), x -> {
                gecmiseKaydet();
                y.stil = Efektler.kimlik(Katman.STILLER, Katman.STIL_ADLARI, x);
                y.metin = giris.getText().toString().trim();
                projeDegisti();
            });
            // 🔤 Yazı tipi: her seçenek kendi yazı tipiyle görünür
            aracIcerik.addView(yazi("Yazı tipi", 11, SOLUK, false));
            HorizontalScrollView ytk = new HorizontalScrollView(this);
            ytk.setHorizontalScrollBarEnabled(false);
            LinearLayout yts = satir();
            for (int i = 0; i < Katman.YAZI_TIPLERI.length; i++) {
                String kim = Katman.YAZI_TIPLERI[i];
                Button d = hapDugme(Katman.YAZI_TIPI_ADLARI[i], kim.equals(y.yaziTipi));
                Katman ornek = y.kopya();
                ornek.yaziTipi = kim;
                d.setTypeface(YaziCizer.yaziTipi(ornek));
                d.setOnClickListener(v -> {
                    gecmiseKaydet();
                    y.yaziTipi = kim;
                    y.metin = giris.getText().toString().trim();
                    projeDegisti();
                });
                yts.addView(d);
            }
            ytk.addView(yts);
            aracIcerik.addView(ytk);
            // Kenar çizgisi + gölge
            LinearLayout kg = satir();
            kg.setPadding(0, dp(6), 0, dp(2));
            kg.addView(yazi("Kenar", 11, SOLUK, false), new LinearLayout.LayoutParams(dp(48), -2));
            for (int kr : Katman.KENAR_RENKLERI) {
                View d = new View(this);
                boolean sec = kr == y.kenar;
                if (kr == 0) {
                    GradientDrawable g = new GradientDrawable();
                    g.setShape(GradientDrawable.OVAL);
                    g.setColor(0x22FFFFFF);
                    g.setStroke(dp(2), sec ? MAVI : 0x55FFFFFF, dp(3), dp(2));
                    d.setBackground(g);
                    d.setContentDescription("Kenar yok");
                } else {
                    d.setBackground(yuvarlak(kr, dp(12), sec ? MAVI : 0x55FFFFFF));
                }
                d.setOnClickListener(v -> { gecmiseKaydet(); y.kenar = kr; y.metin = giris.getText().toString().trim(); projeDegisti(); });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(24), dp(24));
                lp.setMargins(dp(4), 0, dp(4), 0);
                kg.addView(d, lp);
            }
            View kgb = new View(this);
            kg.addView(kgb, new LinearLayout.LayoutParams(0, 1, 1));
            Button golge = hapDugme(y.golge ? "✓ Gölge" : "Gölge", y.golge);
            golge.setOnClickListener(v -> { gecmiseKaydet(); y.golge = !y.golge; y.metin = giris.getText().toString().trim(); projeDegisti(); });
            kg.addView(golge);
            aracIcerik.addView(kg);
        }
        // Boyut + konum + sil
        LinearLayout b = satir();
        b.addView(yazi("Boyut", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(48), -2));
        SeekBar boyut = kaydirici(25, Math.round((y.boyut - 0.5f) * 10));
        boyut.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            y.boyut = 0.5f + p / 10f;
            katmanlariCiz();
        }, () -> { anaKareGuncelle(y); projeDegisti(); }));
        b.addView(boyut, new LinearLayout.LayoutParams(0, -2, 1));
        aracIcerik.addView(b);
        LinearLayout ac = satir();
        TextView aciYazi = yazi("Açı " + Math.round(y.aci) + "°", 12, SOLUK, false);
        ac.addView(aciYazi, new LinearLayout.LayoutParams(dp(64), -2));
        SeekBar aci = kaydirici(72, Math.round((y.aci + 180) / 5));
        aci.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            y.aci = p * 5 - 180;
            aciYazi.setText("Açı " + Math.round(y.aci) + "°");
            katmanlariCiz();
        }, () -> { anaKareGuncelle(y); projeDegisti(); }));
        ac.addView(aci, new LinearLayout.LayoutParams(0, -2, 1));
        aracIcerik.addView(ac);
        LinearLayout alt = satir();
        String[] konumlar = {"Üst", "Orta", "Alt"};
        float[] yler = {0.75f, 0f, -0.75f};
        for (int i = 0; i < 3; i++) {
            float hedef = yler[i];
            Button d = hapDugme(konumlar[i], Math.abs(y.y - hedef) < 0.05f && Math.abs(y.x) < 0.05f);
            d.setOnClickListener(v -> { gecmiseKaydet(); y.x = 0; y.y = hedef; projeDegisti(); });
            alt.addView(d);
        }
        View bosluk = new View(this);
        alt.addView(bosluk, new LinearLayout.LayoutParams(0, 1, 1));
        Button sil = hapDugme("Sil", false);
        sil.setOnClickListener(v -> {
            gecmiseKaydet();
            k.katmanlar.remove(seciliKatman);
            seciliKatman = -1;
            projeDegisti();
        });
        alt.addView(sil);
        LinearLayout.LayoutParams ap = new LinearLayout.LayoutParams(-1, -2);
        ap.setMargins(0, dp(4), 0, 0);
        aracIcerik.addView(alt, ap);
        katmanZamanBolumu(k, y);
        anaKareBolumu(k, y);
        not("Önizlemede sürükleyerek istediğin yere taşıyabilirsin.");
    }

    /**
     * ◆ Ana kareler: oynatma çizgisini bir ana getir, yazıyı yerleştir, ana kare ekle; başka bir
     * anda yeniden yerleştirip bir tane daha ekle. Yazı aradaki yolu kendiliğinden izler.
     */
    private void anaKareBolumu(Klip k, Katman y) {
        TextView b = yazi("◆ Hareket (ana kare)" + (y.anaKareler.isEmpty() ? "" : " · " + y.anaKareler.size() + " ana kare"),
                12, Color.WHITE, true);
        b.setPadding(0, dp(10), 0, dp(2));
        aracIcerik.addView(b);
        LinearLayout z = satir();
        Button ekle = hapDugme("◆ Bu ana ekle", true);
        ekle.setOnClickListener(v -> {
            gecmiseKaydet();
            long yerel = sinirla(onizleyici.konumMs() - proje.baslangicMs(secili), 0, k.sureMs());
            if (y.anaKareler.isEmpty() && yerel > 300) y.anaKareEkle(0);   // başlangıç da sabitlensin
            y.anaKareEkle(yerel);
            projeDegisti();
            Toast.makeText(this, y.anaKareler.size() < 2 ? "Şimdi oynatma çizgisini ilerlet, yazıyı taşı ve bir ana kare daha ekle"
                    : "Ana kare eklendi: yazı " + sureOndalik(yerel) + " anında burada olacak", Toast.LENGTH_LONG).show();
        });
        z.addView(ekle);
        for (Katman.AnaKare a : y.anaKareler) {
            Button git = hapDugme("◆ " + sureOndalik(a.ms), false);
            git.setOnClickListener(v -> onizleyici.git(proje.baslangicMs(secili) + a.ms));
            z.addView(git);
        }
        if (!y.anaKareler.isEmpty()) {
            Button temizle = hapDugme("Temizle", false);
            temizle.setOnClickListener(v -> { gecmiseKaydet(); y.anaKareler.clear(); projeDegisti(); });
            z.addView(temizle);
        }
        HorizontalScrollView zk = new HorizontalScrollView(this);
        zk.setHorizontalScrollBarEnabled(false);
        zk.addView(z);
        aracIcerik.addView(zk);
        not(y.anaKareVar() ? "Yazı ana kareler arasında konumunu, boyutunu ve açısını yumuşakça değiştirir. Aynı anda yeniden eklersen o ana kare güncellenir."
                : "Oynatma çizgisini bir ana getir, yazıyı yerleştir ve ◆'ye dokun; sonra başka bir anda tekrarla. Yazı aradaki yolu izler.");
    }

    /** ⏱️ Yazının görünme aralığı ve giriş/çıkış animasyonu. */
    private void katmanZamanBolumu(Klip k, Katman y) {
        long sure = k.sureMs();
        TextView aralik = yazi("⏱️ Görünme: " + sureOndalik(y.basMs) + " – " + sureOndalik(y.bitis(sure))
                + (y.basMs == 0 && y.bitMs == 0 ? " (tüm klip)" : ""), 12, Color.WHITE, true);
        aralik.setPadding(0, dp(10), 0, dp(2));
        aracIcerik.addView(aralik);
        LinearLayout z = satir();
        Button bas = hapDugme("Başı: şimdi", false);
        bas.setOnClickListener(v -> {
            gecmiseKaydet();
            y.basMs = sinirla(onizleyici.konumMs() - proje.baslangicMs(secili), 0, Math.max(0, sure - 200));
            if (y.bitMs > 0 && y.bitMs <= y.basMs + 100) y.bitMs = 0;
            projeDegisti();
        });
        z.addView(bas);
        Button bit = hapDugme("Sonu: şimdi", false);
        bit.setOnClickListener(v -> {
            gecmiseKaydet();
            y.bitMs = sinirla(onizleyici.konumMs() - proje.baslangicMs(secili), y.basMs + 200, sure);
            if (y.bitMs >= sure - 50) y.bitMs = 0;
            projeDegisti();
        });
        z.addView(bit);
        Button tum = hapDugme("Tüm klip", y.basMs == 0 && y.bitMs == 0);
        tum.setOnClickListener(v -> { gecmiseKaydet(); y.basMs = 0; y.bitMs = 0; projeDegisti(); });
        z.addView(tum);
        HorizontalScrollView zk = new HorizontalScrollView(this);
        zk.setHorizontalScrollBarEnabled(false);
        zk.addView(z);
        aracIcerik.addView(zk);
        not("Oynatma çizgisini istediğin ana getir, sonra Başı/Sonu'na dokun.");
        aracIcerik.addView(yazi("Giriş animasyonu", 11, SOLUK, false));
        secenekler(Katman.GIRIS_ADLARI, Efektler.ad(Katman.GIRISLER, Katman.GIRIS_ADLARI, y.giris),
                x -> { gecmiseKaydet(); y.giris = Efektler.kimlik(Katman.GIRISLER, Katman.GIRIS_ADLARI, x); projeDegisti(); });
        aracIcerik.addView(yazi("Çıkış animasyonu", 11, SOLUK, false));
        secenekler(Katman.CIKIS_ADLARI, Efektler.ad(Katman.CIKISLAR, Katman.CIKIS_ADLARI, y.cikis),
                x -> { gecmiseKaydet(); y.cikis = Efektler.kimlik(Katman.CIKISLAR, Katman.CIKIS_ADLARI, x); projeDegisti(); });
        aracIcerik.addView(yazi("🔁 Sürekli hareket", 11, SOLUK, false));
        secenekler(Katman.SUREKLI_ADLARI, Efektler.ad(Katman.SUREKLILER, Katman.SUREKLI_ADLARI, y.surekli),
                x -> { gecmiseKaydet(); y.surekli = Efektler.kimlik(Katman.SUREKLILER, Katman.SUREKLI_ADLARI, x); projeDegisti(); });
    }

    /** Müzik / ses ekle: cihazdan seç ya da internette ücretsiz ses kütüphanelerinde bul. */
    private void sesEkleBolumu() {
        TextView b = yazi(proje.muzik == null ? "Ses ekle (müzik, ses efekti)" : "Eklenen ses: " + kisalt(proje.muzikAdi, 24), 12, SOLUK, false);
        b.setPadding(0, dp(10), 0, dp(2));
        aracIcerik.addView(b);
        LinearLayout s = satir();
        s.setPadding(0, dp(4), 0, dp(4));
        Button cihaz = hapDugme("📱 Cihazdan", true);
        cihaz.setOnClickListener(v -> muzikSec());
        s.addView(cihaz);
        Button internet = hapDugme("🌐 İnternetten", false);
        internet.setOnClickListener(v -> internettenSes());
        s.addView(internet);
        Button kayit = hapDugme("🎙️ Seslendir", false);
        kayit.setOnClickListener(v -> aracSecildi("kayit"));
        s.addView(kayit);
        Button efekt = hapDugme("🔔 Ses efekti", false);
        efekt.setOnClickListener(v -> aracSecildi("sesefekti"));
        s.addView(efekt);
        if (proje.muzik != null) {
            Button ayar = hapDugme("Ayarla", false);
            ayar.setOnClickListener(v -> aracGoster("muzik"));
            s.addView(ayar);
        }
        HorizontalScrollView sk = new HorizontalScrollView(this);
        sk.setHorizontalScrollBarEnabled(false);
        sk.addView(s);
        aracIcerik.addView(sk);
    }

    private boolean internettenDonus;

    /**
     * BÖRÜ Video'nun internet izni yok (video telefondan çıkmaz). İnternetten ses için ücretsiz
     * kütüphaneler tarayıcıda açılır; indirilen dosya dönünce "Cihazdan" ile eklenir.
     */
    private void internettenSes() {
        String[] adlar = {"🎵 Pixabay — ücretsiz müzik", "🔔 Pixabay — ses efektleri",
                "🎼 Free Music Archive — müzik", "🔊 Freesound — ses efektleri"};
        String[] adresler = {"https://pixabay.com/music/", "https://pixabay.com/sound-effects/",
                "https://freemusicarchive.org/", "https://freesound.org/"};
        new AlertDialog.Builder(this)
                .setTitle("İnternetten ses bul")
                .setItems(adlar, (d, w) -> {
                    try {
                        internettenDonus = true;
                        startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(adresler[w])));
                        Toast.makeText(this, "Sesi indir, sonra BÖRÜ Video'ya dön", Toast.LENGTH_LONG).show();
                    } catch (ActivityNotFoundException e) {
                        internettenDonus = false;
                        Toast.makeText(this, "Tarayıcı bulunamadı", Toast.LENGTH_SHORT).show();
                    }
                })
                .setNegativeButton("Vazgeç", null)
                .show();
        not("İndirdiğin sesin lisansına (ör. kaynak gösterme şartı) uymayı unutma.");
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
        Button internet = hapDugme("🌐 İnternetten ses bul", false);
        internet.setOnClickListener(v -> internettenSes());
        aracIcerik.addView(internet);
        if (proje.muzik != null) {
            muzikBolumu();
            ritimBolumu();
            LinearLayout ms = satir();
            ms.setPadding(0, dp(6), 0, 0);
            ms.addView(yazi("Müzik sesi", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(76), -2));
            TextView deger = yazi("%" + Math.round(proje.muzikSes * 100), 12, Color.WHITE, true);
            SeekBar kay = kaydirici(100, Math.round(proje.muzikSes * 100));
            kay.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
                proje.muzikSes = p / 100f;
                deger.setText("%" + p);
            }, this::projeDegisti));
            ms.addView(kay, new LinearLayout.LayoutParams(0, -2, 1));
            ms.addView(deger, new LinearLayout.LayoutParams(dp(44), -2));
            aracIcerik.addView(ms);
            // 🌊 yumuşak başla / bitir
            String[] yumusak = {"Yok", "1 sn", "2 sn", "3 sn", "5 sn"};
            aracIcerik.addView(yazi("Yumuşak başla", 11, SOLUK, false));
            secenekler(yumusak, yumusakAdi(proje.muzikGirisMs), x -> { gecmiseKaydet(); proje.muzikGirisMs = yumusakMs(x); projeDegisti(); });
            aracIcerik.addView(yazi("Yumuşak bitir", 11, SOLUK, false));
            secenekler(yumusak, yumusakAdi(proje.muzikCikisMs), x -> { gecmiseKaydet(); proje.muzikCikisMs = yumusakMs(x); projeDegisti(); });
            Button kis = hapDugme(proje.kisma ? "✓ Konuşurken müziği kıs" : "Konuşurken müziği kıs", proje.kisma);
            kis.setOnClickListener(v -> { gecmiseKaydet(); proje.kisma = !proje.kisma; projeDegisti(); aracGoster("muzik"); });
            aracIcerik.addView(kis);
            not("Seslendirme (🎙️) çalarken müzik kendiliğinden %" + Math.round(Disari.KISMA_SEVIYESI * 100)
                    + "'e iner, bitince yavaşça geri gelir.");
        }
        aracIcerik.addView(yazi("Videoların kendi sesi", 12, SOLUK, false));
        secenekler(new String[]{"Açık", "Kapalı"}, proje.orijinalSes ? "Açık" : "Kapalı",
                x -> { gecmiseKaydet(); proje.orijinalSes = "Açık".equals(x); projeDegisti(); });
        not("Seçtiğin bölüm video boyunca tekrarlanır.");
    }

    // ------------------------------------------------------------ 🥁 ritim

    private boolean ritimCozuluyor;
    private int cikartmaGrubu;
    private int bekleyenRitim;      // BÖRÜ "ritme göre kes" dedi ama müzik yoktu

    private boolean vurusVar() {
        return proje.muzik != null && proje.vuruslar != null && proje.vuruslar.length > 0
                && proje.muzik.toString().equals(proje.vurusKaynagi);
    }

    /** Müzik panelinde ritim: bul, ritme göre kes, mıknatıs. */
    private void ritimBolumu() {
        TextView b = yazi("🥁 Ritim" + (vurusVar() ? " · ≈ " + proje.bpm + " BPM · " + proje.vuruslar.length + " vuruş" : ""),
                12, Color.WHITE, true);
        b.setPadding(0, dp(10), 0, dp(2));
        aracIcerik.addView(b);
        if (!vurusVar()) {
            Button bul = hapDugme(ritimCozuluyor ? "Ritim dinleniyor…" : "🥁 Ritmi bul", !ritimCozuluyor);
            bul.setEnabled(!ritimCozuluyor);
            bul.setOnClickListener(v -> ritmiBul(null));
            aracIcerik.addView(bul);
            not("Müziği telefonda dinleyip vuruşlarını bulur (internet gerekmez). Sonra klipleri tek dokunuşla vuruşlara oturtabilirsin.");
            return;
        }
        aracIcerik.addView(yazi("Ritme göre kes", 11, SOLUK, false));
        secenekler(new String[]{"Her vuruşta", "2 vuruşta bir", "4 vuruşta bir"}, "", x ->
                ritmeGoreKes(x.startsWith("2") ? 2 : x.startsWith("4") ? 4 : 1));
        not("Çizelgedeki müzik satırında beyaz çizgiler vuruşları gösterir. Taşırken ve kırparken 🧲 mıknatıs "
                + "parçaları vuruşlara, oynatma çizgisine ve klip sınırlarına çeker.");
    }

    /** Arka planda ritmi bulur; bitince sonra çalıştırır (null olabilir). */
    private void ritmiBul(Runnable sonra) {
        if (proje.muzik == null || ritimCozuluyor) return;
        ritimCozuluyor = true;
        if ("muzik".equals(aracAdi)) aracGoster("muzik");
        Toast.makeText(this, "🥁 Ritim dinleniyor…", Toast.LENGTH_SHORT).show();
        Uri m = proje.muzik;
        new Thread(() -> {
            Ritim.Sonuc r = null;
            String hata = null;
            try {
                r = Ritim.coz(this, m, 0, 0);
            } catch (Exception e) {
                Log.w(ETIKET, "ritim bulunamadı", e);
                hata = e.getMessage();
            }
            Ritim.Sonuc sonuc = r;
            String h = hata;
            ana.post(() -> {
                ritimCozuluyor = false;
                if (sonuc == null || sonuc.vuruslar.length < 4) {
                    Toast.makeText(this, "Bu müzikte belirgin bir ritim bulunamadı" + (h == null ? "" : " (" + h + ")"),
                            Toast.LENGTH_LONG).show();
                } else if (m.equals(proje.muzik)) {
                    proje.vuruslar = sonuc.vuruslar;
                    proje.vurusKaynagi = m.toString();
                    proje.bpm = sonuc.bpm;
                    Toast.makeText(this, "🥁 ≈ " + sonuc.bpm + " BPM, " + sonuc.vuruslar.length + " vuruş bulundu",
                            Toast.LENGTH_SHORT).show();
                    if (sonra != null) sonra.run();
                }
                projeDegisti();
                if ("muzik".equals(aracAdi)) aracGoster("muzik");
            });
        }).start();
    }

    private void ritmeGoreKes(int adim) {
        if (!vurusVar()) { ritmiBul(() -> ritmeGoreKes(adim)); return; }
        gecmiseKaydet();
        long[] v = Ritim.videoVuruslari(proje, Math.max(proje.toplamSureMs(), 1) * 4);
        int n = Ritim.ritmeGoreKes(proje, v, adim, adim == 1 ? 400 : 300);
        projeDegisti();
        Toast.makeText(this, n == 0 ? "Klipler zaten ritimde" : "🥁 " + n + " klip ritme oturtuldu", Toast.LENGTH_SHORT).show();
    }

    // ------------------------------------------------------------ 🧲 mıknatıs

    /** Mıknatıs hedefleri: oynatma çizgisi, klip sınırları, vuruşlar, diğer parçaların uçları. */
    private long[] miknatisHedefleri(Object haric) {
        List<Long> h = new ArrayList<>();
        h.add(onizleyici.konumMs());
        long t = 0;
        h.add(0L);
        for (Klip k : proje.klipler) {
            if (k == haric) break;            // kırpılan klipten sonraki sınırlar kırptıkça kayar
            t += k.sureMs();
            h.add(t);
        }
        for (SesKlibi x : proje.sesler) if (x != haric) { h.add(x.konumMs); h.add(x.bitisMs()); }
        for (UstKatman u : proje.ustler) if (u != haric) { h.add(u.konumMs); h.add(u.bitisMs()); }
        for (long b : Ritim.videoVuruslari(proje, proje.toplamSureMs() * 2 + 60_000)) h.add(b);
        long[] r = new long[h.size()];
        for (int i = 0; i < r.length; i++) r[i] = h.get(i);
        return r;
    }

    private long miknatisEsigi() {
        return Math.max(40, (long) (dp(10) / pxSaniye * 1000));
    }

        static String yumusakAdi(long ms) {
        if (ms <= 0) return "Yok";
        if (ms % 1000 == 0) return (ms / 1000) + " sn";
        return String.valueOf(ms / 1000f).replace('.', ',') + " sn";
    }

    static long yumusakMs(String ad) {
        if ("Yok".equals(ad)) return 0;
        return Math.round(Double.parseDouble(ad.replace(" sn", "").replace(',', '.')) * 1000);
    }

    // ------------------------------------------------------------ ✂️ arka plan silme

    private java.util.function.Consumer<String> bekleyenArkaResim;
    private String sonArkaAraci = "arkasil";
    private KisiAyirici ayirici;   // önizleme için (ilk kullanımda yüklenir)

    private void arkaSilPaneli(Klip k) {
        arkaSilBolumu(k.arkaSil, k.arkaResim, false, v -> k.arkaSil = v, v -> k.arkaResim = v,
                () -> { for (Klip x : proje.klipler) { x.arkaSil = k.arkaSil; x.arkaResim = k.arkaResim; } },
                "arkasil", () -> klipKaresi(k));
    }

    /**
     * Arka plan silme seçenekleri (klip ve üst video ortak). saydamOlur: yalnız üst videoda "Saydam".
     * kare: önizleme için o anki kareyi (arka planda) veren işlev.
     */
    private void arkaSilBolumu(String simdiki, String resim, boolean saydamOlur,
                               java.util.function.Consumer<String> ata, java.util.function.Consumer<String> resimAta,
                               Runnable hepsine, String aracKimligi, java.util.concurrent.Callable<Bitmap> kare) {
        aracIcerik.addView(yazi("✂️ Arka planı sil · kişiyi yapay zekâ ayırır (telefonda, internetsiz)", 11, SOLUK, false));
        List<String> adlar = new ArrayList<>(), kimlikler = new ArrayList<>();
        for (int i = 0; i < KisiAyirici.TURLER.length; i++) {
            if (!saydamOlur && "saydam".equals(KisiAyirici.TURLER[i])) continue;
            adlar.add(KisiAyirici.ADLAR[i]);
            kimlikler.add(KisiAyirici.TURLER[i]);
        }
        String[] ad = adlar.toArray(new String[0]), kim = kimlikler.toArray(new String[0]);
        secenekler(ad, Efektler.ad(kim, ad, simdiki), x -> {
            gecmiseKaydet();
            String t = Efektler.kimlik(kim, ad, x);
            ata.accept(t);
            projeDegisti();
            if ("resim".equals(t) && (resim == null || resim.isEmpty())) arkaResmiSec(resimAta, aracKimligi);
            else aracGoster(aracKimligi);
        });
        if (KisiAyirici.etkisiz(simdiki)) {
            not(saydamOlur ? "“✨ Saydam” seçersen üst videoda yalnız kişi kalır, arkasında ana video görünür."
                    : "Videodaki kişinin arkasını bulanıklaştırır, düz renk ya da kendi fotoğrafınla değiştirir.");
            return;
        }
        LinearLayout s = satir();
        s.setPadding(0, dp(6), 0, 0);
        Button bak = hapDugme("👁️ Bu kareyi önizle", true);
        bak.setOnClickListener(v -> arkaSilOnizle(kare, simdiki, resim));
        s.addView(bak);
        if ("resim".equals(simdiki)) {
            Button sec = hapDugme("🖼️ Fotoğrafı değiştir", false);
            sec.setOnClickListener(v -> arkaResmiSec(resimAta, aracKimligi));
            s.addView(sec);
        }
        if (hepsine != null) {
            Button tum = hapDugme("Tüm kliplere uygula", false);
            tum.setOnClickListener(v -> {
                gecmiseKaydet();
                hepsine.run();
                projeDegisti();
                Toast.makeText(this, "Arka plan silme tüm kliplere uygulandı", Toast.LENGTH_SHORT).show();
            });
            s.addView(tum);
        }
        HorizontalScrollView kaydir = new HorizontalScrollView(this);
        kaydir.setHorizontalScrollBarEnabled(false);
        kaydir.addView(s);
        aracIcerik.addView(kaydir);
        not("Dışa aktarılan videoda uygulanır; oynatırken görünmez, “Bu kareyi önizle” ile bakabilirsin. "
                + "Dışa aktarma biraz uzar. En iyi sonuç: tek ya da birkaç kişi, belden yukarısı görünen çekimler.");
    }

    private void arkaResmiSec(java.util.function.Consumer<String> resimAta, String aracKimligi) {
        bekleyenArkaResim = resimAta;
        sonArkaAraci = aracKimligi;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*");
        try {
            startActivityForResult(i, REQ_ARKA_RESIM);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Dosya seçici bulunamadı", Toast.LENGTH_SHORT).show();
        }
    }

    /** Klibin oynatma çizgisindeki karesi (çizgi klipte değilse ilk saniyesi). */
    private Bitmap klipKaresi(Klip k) throws Exception {
        if (k.resim) return KisiAyirici.resimYukle(this, k.uri, 1280);
        long kaynak = k.basMs + Math.min(1000, k.sonMs - k.basMs - 1);
        int i = proje.klipler.indexOf(k);
        long[] kk = konumdakiKlip(onizleyici.konumMs());
        if (kk != null && kk[0] == i) kaynak = kk[1];
        return Medya.kare(this, k.uri, kaynak);
    }

    private Bitmap ustKaresi(UstKatman u) throws Exception {
        if (u.resim) return KisiAyirici.resimYukle(this, u.uri, 1280);
        long ic = onizleyici.konumMs() - u.konumMs;
        long kaynak = u.basMs + Math.max(0, Math.min(u.sureMs() - 1, ic >= 0 && ic < u.sureMs() ? ic : 1000));
        return Medya.kare(this, u.uri, kaynak);
    }

    private void arkaSilOnizle(java.util.concurrent.Callable<Bitmap> kare, String tur, String resim) {
        Toast.makeText(this, "Kişi ayrılıyor…", Toast.LENGTH_SHORT).show();
        arka.execute(() -> {
            try {
                Bitmap b = kare.call();
                int uzun = Math.max(b.getWidth(), b.getHeight());
                if (uzun > 720) b = Bitmap.createScaledBitmap(b, b.getWidth() * 720 / uzun, b.getHeight() * 720 / uzun, true);
                if (ayirici == null) ayirici = KisiAyirici.yukle(this);
                long t0 = System.currentTimeMillis();
                float[] m = ayirici.maske(b);
                long sure = System.currentTimeMillis() - t0;
                Bitmap arkaR = "resim".equals(tur) && resim != null && !resim.isEmpty()
                        ? KisiAyirici.resimYukle(this, Uri.parse(resim), 1280) : null;
                Bitmap sonuc = KisiAyirici.birlestir(b, m, tur, arkaR);
                ana.post(() -> {
                    ImageView iv = new ImageView(this);
                    iv.setAdjustViewBounds(true);
                    iv.setImageBitmap(sonuc);
                    iv.setPadding(dp(8), dp(8), dp(8), dp(8));
                    new AlertDialog.Builder(this)
                            .setTitle("✂️ Önizleme")
                            .setMessage("Kişi " + sure + " ms'de ayrıldı. Dışa aktarılan videoda her kare böyle olur.")
                            .setView(iv)
                            .setPositiveButton("Tamam", null)
                            .show();
                });
            } catch (Exception e) {
                Log.w(ETIKET, "arka plan önizlemesi", e);
                ana.post(() -> Toast.makeText(this, "Önizleme yapılamadı: " + e.getMessage(), Toast.LENGTH_LONG).show());
            }
        });
    }

    /** 🧹 Gürültü azaltma seçimi; hepsine null değilse "Tüm kliplere" düğmesi çıkar. */
    private void gurultuSecici(String simdiki, java.util.function.Consumer<String> ata,
                               java.util.function.Consumer<String> hepsine) {
        aracIcerik.addView(yazi("🧹 Gürültü azalt (uğultu, cızırtı, rüzgâr, fan)", 11, SOLUK, false));
        String[] secili = {simdiki == null ? "yok" : simdiki};
        secenekler(Gurultu.ADLAR, Efektler.ad(Gurultu.DUZEYLER, Gurultu.ADLAR, secili[0]), x -> {
            gecmiseKaydet();
            secili[0] = Efektler.kimlik(Gurultu.DUZEYLER, Gurultu.ADLAR, x);
            ata.accept(secili[0]);
            projeDegisti();
        });
        if (hepsine != null) {
            Button tum = hapDugme("Tüm kliplere uygula", false);
            tum.setOnClickListener(v -> {
                gecmiseKaydet();
                hepsine.accept(secili[0]);
                projeDegisti();
                Toast.makeText(this, Gurultu.etkisiz(secili[0]) ? "Gürültü azaltma tüm kliplerde kapatıldı" : "Gürültü azaltma tüm kliplere uygulandı", Toast.LENGTH_SHORT).show();
            });
            aracIcerik.addView(tum);
        }
        not("Dışa aktarılan videoda uygulanır; önizlemede duyulmaz. Konuşma korunur, sürekli arka plan sesi kısılır.");
    }

    /** 🎤 Ses değiştirici seçimi (klip sesi ve ses klipleri). */
    private void sesDegistirSecici(String simdiki, java.util.function.Consumer<String> ata) {
        aracIcerik.addView(yazi("🎤 Ses değiştirici", 11, SOLUK, false));
        secenekler(SesDegistir.ADLAR, Efektler.ad(SesDegistir.EFEKTLER, SesDegistir.ADLAR, simdiki), x -> {
            gecmiseKaydet();
            ata.accept(Efektler.kimlik(SesDegistir.EFEKTLER, SesDegistir.ADLAR, x));
            projeDegisti();
        });
    }

    private static final String[] KISA_YUMUSAK = {"Yok", "0,5 sn", "1 sn", "2 sn", "3 sn"};

    /** 🌊 Klip ya da ses klibi için yumuşak başla / bitir seçicileri. */
    private void yumusakSecici(long giris, long cikis, java.util.function.LongConsumer girisAta, java.util.function.LongConsumer cikisAta) {
        LinearLayout r = satir();
        r.addView(yazi("Yumuşak başla", 11, SOLUK, false));
        aracIcerik.addView(r);
        secenekler(KISA_YUMUSAK, yumusakAdi(giris), x -> { gecmiseKaydet(); girisAta.accept(yumusakMs(x)); projeDegisti(); });
        aracIcerik.addView(yazi("Yumuşak bitir", 11, SOLUK, false));
        secenekler(KISA_YUMUSAK, yumusakAdi(cikis), x -> { gecmiseKaydet(); cikisAta.accept(yumusakMs(x)); projeDegisti(); });
    }

    private MediaPlayer dinleyiciCalar;
    private final Runnable dinlemeKontrol = new Runnable() {
        @Override public void run() {
            if (dinleyiciCalar == null) return;
            try {
                long son = proje.muzikSonMs(dinleyiciCalar.getDuration());
                if (!dinleyiciCalar.isPlaying() || dinleyiciCalar.getCurrentPosition() >= son) { dinlemeyiBitir(); return; }
            } catch (IllegalStateException e) {
                dinlemeyiBitir();
                return;
            }
            ana.postDelayed(this, 100);
        }
    };

    private void dinlemeyiBitir() {
        ana.removeCallbacks(dinlemeKontrol);
        if (dinleyiciCalar != null) {
            try { dinleyiciCalar.release(); } catch (Exception ignored) { /* */ }
            dinleyiciCalar = null;
        }
        if ("muzik".equals(aracAdi)) aracGoster("muzik");
    }

    /** Seçilen bölümü tek başına çal. */
    private void bolumuDinle() {
        if (dinleyiciCalar != null) { dinlemeyiBitir(); return; }
        onizleyici.durdur();
        try {
            MediaPlayer m = new MediaPlayer();
            m.setDataSource(this, proje.muzik);
            m.setOnPreparedListener(mp -> {
                mp.seekTo((int) proje.muzikBasMs);
                mp.start();
                ana.postDelayed(dinlemeKontrol, 100);
            });
            m.setOnErrorListener((mp, a, b) -> { dinlemeyiBitir(); return true; });
            m.prepareAsync();
            dinleyiciCalar = m;
            aracGoster("muzik");
        } catch (Exception e) {
            Toast.makeText(this, "Müzik çalınamadı", Toast.LENGTH_SHORT).show();
        }
    }

    private void muzikSuresiniOku() {
        Uri u = proje.muzik;
        if (u == null) return;
        arka.execute(() -> {
            long sure = 0;
            MediaMetadataRetriever r = new MediaMetadataRetriever();
            try {
                r.setDataSource(this, u);
                String d = r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION);
                sure = d == null ? 0 : Long.parseLong(d);
            } catch (Exception e) {
                Log.w(ETIKET, "müzik süresi okunamadı", e);
            } finally {
                try { r.release(); } catch (Exception ignored) { /* */ }
            }
            long s = sure;
            ana.post(() -> {
                if (!u.equals(proje.muzik) || s <= 0) return;
                proje.muzikSureMs = s;
                if ("muzik".equals(aracAdi)) aracGoster("muzik");
            });
        });
    }

    /** 🎚️ Müziğin hangi bölümü kullanılacak: başlangıç, bitiş, dinle, videoya sığdır. */
    private void muzikBolumu() {
        long tam = proje.muzikSureMs;
        if (tam <= 0) {
            not("Müziğin süresi okunuyor…");
            muzikSuresiniOku();
            return;
        }
        long son = proje.muzikSonMs(tam);
        TextView aralik = yazi("", 13, Color.WHITE, true);
        Runnable yaz = () -> aralik.setText("🎚️ Kullanılan bölüm: " + sure(proje.muzikBasMs) + " – "
                + sure(proje.muzikSonMs(tam)) + "  (" + sure(proje.muzikSonMs(tam) - proje.muzikBasMs) + ", müzik " + sure(tam) + ")");
        yaz.run();
        aralik.setPadding(0, dp(8), 0, dp(2));
        aracIcerik.addView(aralik);
        int adim = 100;   // 0,1 sn
        SeekBar bas = kaydirici((int) (tam / adim), (int) (proje.muzikBasMs / adim));
        SeekBar bit = kaydirici((int) (tam / adim), (int) (son / adim));
        bas.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            proje.muzikBasMs = Math.min((long) p * adim, proje.muzikSonMs(tam) - 1000);
            yaz.run();
        }, () -> { projeDegisti(); if (dinleyiciCalar != null) { dinlemeyiBitir(); bolumuDinle(); } }));
        bit.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            long b = Math.max((long) p * adim, proje.muzikBasMs + 1000);
            proje.muzikBitisMs = b >= tam - adim ? 0 : b;
            yaz.run();
        }, this::projeDegisti));
        LinearLayout s1 = satir();
        s1.addView(yazi("Başlangıç", 11, SOLUK, false), new LinearLayout.LayoutParams(dp(64), -2));
        s1.addView(bas, new LinearLayout.LayoutParams(0, -2, 1));
        aracIcerik.addView(s1);
        LinearLayout s2 = satir();
        s2.addView(yazi("Bitiş", 11, SOLUK, false), new LinearLayout.LayoutParams(dp(64), -2));
        s2.addView(bit, new LinearLayout.LayoutParams(0, -2, 1));
        aracIcerik.addView(s2);
        LinearLayout d = satir();
        d.setPadding(0, dp(4), 0, dp(4));
        Button dinle = hapDugme(dinleyiciCalar != null ? "⏸ Durdur" : "▶ Bu bölümü dinle", true);
        dinle.setOnClickListener(v -> bolumuDinle());
        d.addView(dinle);
        Button sigdir = hapDugme("Videoya sığdır", false);
        sigdir.setOnClickListener(v -> {
            gecmiseKaydet();
            long b = proje.muzikBasMs + proje.toplamSureMs();
            proje.muzikBitisMs = b >= tam ? 0 : b;
            if (b > tam) proje.muzikBasMs = Math.max(0, tam - proje.toplamSureMs());
            projeDegisti();
            Toast.makeText(this, "Müzik video kadar: " + sure(proje.muzikSonMs(tam) - proje.muzikBasMs), Toast.LENGTH_SHORT).show();
        });
        d.addView(sigdir);
        Button sifirla = hapDugme("Tamamı", false);
        sifirla.setOnClickListener(v -> { gecmiseKaydet(); proje.muzikBasMs = 0; proje.muzikBitisMs = 0; projeDegisti(); });
        d.addView(sifirla);
        HorizontalScrollView dk = new HorizontalScrollView(this);
        dk.setHorizontalScrollBarEnabled(false);
        dk.addView(d);
        aracIcerik.addView(dk);
    }

    // ------------------------------------------------------------ 🎙️ seslendirme

    private TextView kayitYazi;

    private void kayitPaneli() {
        kayitYazi = yazi(kaydedici != null ? "● Kaydediliyor" : "Oynatma çizgisinden başlayarak, video oynarken konuş.",
                13, kaydedici != null ? 0xFFFF6B6B : Color.WHITE, kaydedici != null);
        aracIcerik.addView(kayitYazi);
        LinearLayout s = satir();
        s.setPadding(0, dp(8), 0, dp(4));
        Button d = hapDugme(kaydedici != null ? "■ Kaydı bitir" : "● Kaydı başlat", true);
        if (kaydedici == null) d.setBackground(yuvarlak(0xFFE03131, dp(20), 0));
        d.setOnClickListener(v -> { if (kaydedici != null) kayitBitir(true); else kayitBaslat(); });
        s.addView(d);
        if (kaydedici != null) {
            Button vazgec = hapDugme("Vazgeç", false);
            vazgec.setOnClickListener(v -> kayitBitir(false));
            s.addView(vazgec);
        }
        aracIcerik.addView(s);
        not("Kayıt sırasında videonun ve müziğin sesi kısılır (mikrofona karışmasın). Video bitince kayıt kendiliğinden durur. "
                + "Kayıtlar zaman çizelgesinde yeşil görünür; basılı tutup sürükleyerek taşıyabilirsin.");
    }

    // ------------------------------------------------------------ 🗣️ yazıyı seslendir (metin okuma)

    private android.speech.tts.TextToSpeech okuyucu;
    private boolean okuyucuHazir, okuyucuTurkce;
    private String okuMetni = "";
    private float okuHiz = 1f, okuPerde = 1f;
    private final java.util.Map<String, Object[]> okumalar = new java.util.HashMap<>();

    static final String[] OKU_HIZLARI = {"Yavaş", "Normal", "Hızlı"};
    static final float[] OKU_HIZ = {0.8f, 1f, 1.25f};
    static final String[] OKU_SESLERI = {"Kalın", "Normal", "İnce"};
    static final float[] OKU_PERDE = {0.8f, 1f, 1.2f};

    private void okuPaneli() {
        EditText g = new EditText(this);
        g.setText(okuMetni);
        g.setHint("Okunacak yazı (ör. Bugün sizlere…)");
        g.setTextColor(Color.WHITE);
        g.setHintTextColor(SOLUK);
        g.setBackgroundTintList(ColorStateList.valueOf(MAVI));
        g.setMinLines(2);
        g.setMaxLines(4);
        g.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        g.addTextChangedListener(new android.text.TextWatcher() {
            @Override public void beforeTextChanged(CharSequence c, int a, int b, int d) { }
            @Override public void onTextChanged(CharSequence c, int a, int b, int d) { okuMetni = c.toString(); }
            @Override public void afterTextChanged(android.text.Editable e) { }
        });
        aracIcerik.addView(g);
        Klip k = seciliKlip();
        if (k != null) {
            Katman ilkYazi = null;
            for (Katman y : k.katmanlar) if (!y.cikartmaMi() && !y.metin.isEmpty()) { ilkYazi = y; break; }
            if (ilkYazi != null) {
                Katman yz = ilkYazi;
                Button al = hapDugme("🔤 Klipteki yazıyı al: " + kisalt(yz.metin, 18), false);
                al.setOnClickListener(v -> { okuMetni = yz.metin; aracGoster("oku"); });
                aracIcerik.addView(al);
            }
        }
        aracIcerik.addView(yazi("Hız", 11, SOLUK, false));
        secenekler(OKU_HIZLARI, OKU_HIZLARI[enYakin(OKU_HIZ, okuHiz)], x -> {
            for (int i = 0; i < OKU_HIZLARI.length; i++) if (OKU_HIZLARI[i].equals(x)) okuHiz = OKU_HIZ[i];
        });
        aracIcerik.addView(yazi("Ses", 11, SOLUK, false));
        secenekler(OKU_SESLERI, OKU_SESLERI[enYakin(OKU_PERDE, okuPerde)], x -> {
            for (int i = 0; i < OKU_SESLERI.length; i++) if (OKU_SESLERI[i].equals(x)) okuPerde = OKU_PERDE[i];
        });
        LinearLayout s = satir();
        s.setPadding(0, dp(8), 0, dp(4));
        Button ekle = hapDugme("🗣️ Seslendir ve ekle", true);
        ekle.setOnClickListener(v -> {
            String m = okuMetni.trim();
            if (m.isEmpty()) { Toast.makeText(this, "Önce okunacak yazıyı gir", Toast.LENGTH_SHORT).show(); return; }
            metniSeslendir(m, onizleyici.konumMs());
        });
        s.addView(ekle);
        aracIcerik.addView(s);
        not("Telefonun kendi metin okuma motoru kullanılır; internet gerekmez. Ses, oynatma çizgisinden başlayarak "
                + "yeşil ses klibi olarak eklenir. Türkçe ses yoksa telefonun Ayarlar › Metin okuma bölümünden indirebilirsin.");
    }

    private static int enYakin(float[] dizi, float v) {
        int en = 0;
        for (int i = 1; i < dizi.length; i++) if (Math.abs(dizi[i] - v) < Math.abs(dizi[en] - v)) en = i;
        return en;
    }

    /** Yazıyı WAV'a okutur ve hazır olunca ses klibi olarak ekler. */
    private void metniSeslendir(String metin, long konumMs) {
        if (okuyucu == null) {
            Toast.makeText(this, "🗣️ Metin okuma hazırlanıyor…", Toast.LENGTH_SHORT).show();
            okuyucu = new android.speech.tts.TextToSpeech(this, durum -> ana.post(() -> {
                if (durum != android.speech.tts.TextToSpeech.SUCCESS) {
                    Toast.makeText(this, "Bu telefonda metin okuma motoru bulunamadı", Toast.LENGTH_LONG).show();
                    okuyucu = null;
                    return;
                }
                int dil = okuyucu.setLanguage(new java.util.Locale("tr", "TR"));
                okuyucuTurkce = dil != android.speech.tts.TextToSpeech.LANG_MISSING_DATA
                        && dil != android.speech.tts.TextToSpeech.LANG_NOT_SUPPORTED;
                if (!okuyucuTurkce) {
                    Toast.makeText(this, "Türkçe ses paketi yok; telefonun varsayılan dili kullanılacak", Toast.LENGTH_LONG).show();
                }
                okuyucu.setOnUtteranceProgressListener(new android.speech.tts.UtteranceProgressListener() {
                    @Override public void onStart(String id) { }
                    @Override public void onDone(String id) { ana.post(() -> okumaBitti(id, true)); }
                    @Override public void onError(String id) { ana.post(() -> okumaBitti(id, false)); }
                });
                okuyucuHazir = true;
                metniSeslendir(metin, konumMs);
            }));
            return;
        }
        if (!okuyucuHazir) return;
        File dizin = new File(getFilesDir(), "okuma");
        //noinspection ResultOfMethodCallIgnored
        dizin.mkdirs();
        String id = "oku-" + System.currentTimeMillis();
        File f = new File(dizin, id + ".wav");
        okuyucu.setSpeechRate(okuHiz);
        okuyucu.setPitch(okuPerde);
        okumalar.put(id, new Object[]{f, metin, konumMs});
        int r = okuyucu.synthesizeToFile(metin, new Bundle(), f, id);
        if (r != android.speech.tts.TextToSpeech.SUCCESS) okumaBitti(id, false);
        else Toast.makeText(this, "🗣️ Seslendiriliyor…", Toast.LENGTH_SHORT).show();
    }

    private void okumaBitti(String id, boolean basarili) {
        Object[] o = okumalar.remove(id);
        if (o == null) return;
        File f = (File) o[0];
        long sure = basarili && f.length() > 44 ? Medya.sure(this, Uri.fromFile(f)) : 0;
        if (sure <= 0) {
            //noinspection ResultOfMethodCallIgnored
            f.delete();
            Toast.makeText(this, "Seslendirme yapılamadı", Toast.LENGTH_SHORT).show();
            return;
        }
        String metin = (String) o[1];
        SesKlibi s = new SesKlibi(Uri.fromFile(f), SesKlibi.KAYIT, "🗣️ " + kisalt(metin, 16), (Long) o[2], sure);
        sesEkle(s, false);
        Toast.makeText(this, "🗣️ Seslendirme eklendi (" + sureOndalik(sure) + ")", Toast.LENGTH_SHORT).show();
    }

    private void kayitBaslat() {
        try {
            File klasor = new File(getFilesDir(), "sesler");
            //noinspection ResultOfMethodCallIgnored
            klasor.mkdirs();
            kayitDosyasi = new File(klasor, "kayit-" + System.currentTimeMillis() + ".m4a");
            MediaRecorder r = Build.VERSION.SDK_INT >= 31 ? new MediaRecorder(this) : new MediaRecorder();
            r.setAudioSource(MediaRecorder.AudioSource.MIC);
            r.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4);
            r.setAudioEncoder(MediaRecorder.AudioEncoder.AAC);
            r.setAudioEncodingBitRate(128_000);
            r.setAudioSamplingRate(44_100);
            r.setAudioChannels(1);
            r.setOutputFile(kayitDosyasi.getAbsolutePath());
            r.prepare();
            long poz = onizleyici.konumMs();
            if (poz >= proje.toplamSureMs() - 500) {
                poz = 0;
                onizleyici.git(0);
            }
            r.start();
            kaydedici = r;
            kayitBasMs = poz;
            kayitBasZaman = SystemClock.uptimeMillis();
            onizleyici.sessizOynat(true);
            if (!onizleyici.oynuyor()) onizleyici.oynatDurdur();
            aracGoster("kayit");
        } catch (Exception e) {
            kaydedici = null;
            hataGoster("Mikrofon açılamadı", e);
        }
    }

    /** Kaydı bitir; sakla: zaman çizelgesine ekle (yoksa dosyayı sil). */
    private void kayitBitir(boolean sakla) {
        MediaRecorder r = kaydedici;
        if (r == null) return;
        kaydedici = null;
        long sure = SystemClock.uptimeMillis() - kayitBasZaman;
        boolean tamam = true;
        try {
            r.stop();
        } catch (Exception e) {
            tamam = false;   // çok kısa kayıt
        }
        r.release();
        onizleyici.durdur();
        onizleyici.sessizOynat(false);
        File f = kayitDosyasi;
        if (!sakla || !tamam || sure < 400 || f == null || !f.exists()) {
            if (f != null) //noinspection ResultOfMethodCallIgnored
                f.delete();
            if (sakla) Toast.makeText(this, "Kayıt çok kısa, eklenmedi", Toast.LENGTH_SHORT).show();
            aracGoster("kayit");
            return;
        }
        Uri u = Uri.fromFile(f);
        long gercek = Medya.sure(this, u);
        int no = 1;
        for (SesKlibi x : proje.sesler) if (SesKlibi.KAYIT.equals(x.tip)) no++;
        SesKlibi s = new SesKlibi(u, SesKlibi.KAYIT, "Seslendirme " + no, kayitBasMs, gercek > 0 ? gercek : sure);
        gecmiseKaydet();
        proje.sesler.add(s);
        seciliSes = proje.sesler.size() - 1;
        projeDegisti();
        aracGoster("sesklibi");
        Toast.makeText(this, "Seslendirme eklendi (" + sureOndalik(s.sureMs) + ")", Toast.LENGTH_SHORT).show();
    }

    @Override
    public void onRequestPermissionsResult(int istek, String[] izinler, int[] sonuclar) {
        super.onRequestPermissionsResult(istek, izinler, sonuclar);
        if (istek != REQ_MIKROFON) return;
        if (sonuclar.length > 0 && sonuclar[0] == PackageManager.PERMISSION_GRANTED) aracGoster("kayit");
        else Toast.makeText(this, "Seslendirme için mikrofon izni gerekiyor", Toast.LENGTH_LONG).show();
    }

    // ------------------------------------------------------------ 🔔 ses efektleri ve ses klipleri

    private void sesEfektiPaneli() {
        not("Bir sese dokun: dinlersin ve oynatma çizgisinin olduğu yere eklenir.");
        LinearLayout s1 = satir(), s2 = satir();
        s1.setPadding(0, dp(6), 0, dp(2));
        s2.setPadding(0, dp(2), 0, dp(6));
        for (int i = 0; i < SesKlibi.HAZIR.length; i++) {
            String ad = SesKlibi.HAZIR[i], baslik = SesKlibi.HAZIR_ADLARI[i];
            Button b = hapDugme(baslik, false);
            b.setOnClickListener(v -> hazirSesEkle(ad, baslik));
            (i < 5 ? s1 : s2).addView(b);
        }
        LinearLayout ikisi = new LinearLayout(this);
        ikisi.setOrientation(LinearLayout.VERTICAL);
        ikisi.addView(s1);
        ikisi.addView(s2);
        HorizontalScrollView k = new HorizontalScrollView(this);
        k.setHorizontalScrollBarEnabled(false);
        k.addView(ikisi);
        aracIcerik.addView(k);
        LinearLayout d = satir();
        Button cihaz = hapDugme("📱 Cihazdan ses ekle", true);
        cihaz.setOnClickListener(v -> sesDosyasiSec());
        d.addView(cihaz);
        Button internet = hapDugme("🌐 İnternetten", false);
        internet.setOnClickListener(v -> internettenSes());
        d.addView(internet);
        aracIcerik.addView(d);
        not("Cihazdan eklenen ses müzikten ayrıdır: tek sefer, seçtiğin yerde çalar.");
    }

    private void hazirSesEkle(String ad, String baslik) {
        Uri u = SesKlibi.hazirUri(getPackageName(), ad);
        dene(u);
        long sure = Medya.sure(this, u);
        sesEkle(new SesKlibi(u, SesKlibi.EFEKT, baslik.substring(baslik.indexOf(' ') + 1), onizleyici.konumMs(),
                sure > 0 ? sure : 1000), false);
    }

    private void sesEkle(SesKlibi s, boolean paneliAc) {
        long toplam = proje.toplamSureMs();
        if (s.konumMs >= toplam - 100) s.konumMs = Math.max(0, toplam - s.sureMs);
        gecmiseKaydet();
        proje.sesler.add(s);
        seciliSes = proje.sesler.size() - 1;
        projeDegisti();
        if (paneliAc) aracGoster("sesklibi");
        Toast.makeText(this, s.ad + " eklendi · " + sureOndalik(s.konumMs), Toast.LENGTH_SHORT).show();
    }

    /** Bir sesi tek başına dinlet. */
    private void dene(Uri u) {
        try {
            if (denemeCalar != null) denemeCalar.release();
            MediaPlayer m = new MediaPlayer();
            m.setDataSource(this, u);
            m.setOnPreparedListener(MediaPlayer::start);
            m.setOnCompletionListener(mp -> { mp.release(); if (denemeCalar == mp) denemeCalar = null; });
            m.prepareAsync();
            denemeCalar = m;
        } catch (Exception e) {
            Log.w(ETIKET, "ses çalınamadı", e);
        }
    }

    private void sesDosyasiSec() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*");
        try {
            startActivityForResult(i, REQ_SES);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Dosya seçici bulunamadı", Toast.LENGTH_SHORT).show();
        }
    }

    private void sesKlibiPaneli() {
        if (seciliSes < 0 || seciliSes >= proje.sesler.size()) {
            not("Zaman çizelgesindeki bir sese dokun.");
            return;
        }
        SesKlibi x = proje.sesler.get(seciliSes);
        aracBaslik.setText((SesKlibi.KAYIT.equals(x.tip) ? "🎙️ " : SesKlibi.DOSYA.equals(x.tip) ? "🎵 " : "🔔 ") + x.ad);
        aracIcerik.addView(yazi("Başlangıç " + sureOndalik(x.konumMs) + " · uzunluk " + sureOndalik(x.sureMs), 12, SOLUK, false));
        LinearLayout s = satir();
        s.addView(yazi("Ses", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(56), -2));
        TextView deger = yazi("%" + Math.round(x.ses * 100), 12, Color.WHITE, true);
        SeekBar kay = kaydirici(200, Math.round(x.ses * 100));
        kay.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            x.ses = p / 100f;
            deger.setText("%" + p);
        }, this::projeDegisti));
        s.addView(kay, new LinearLayout.LayoutParams(0, -2, 1));
        s.addView(deger, new LinearLayout.LayoutParams(dp(48), -2));
        aracIcerik.addView(s);
        if (x.kaynakSureMs > 300) {
            LinearLayout u = satir();
            u.addView(yazi("Uzunluk", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(56), -2));
            TextView ud = yazi(sureOndalik(x.sureMs), 12, Color.WHITE, true);
            SeekBar uk = kaydirici((int) (x.kaynakSureMs / 100), (int) (x.sureMs / 100));
            uk.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
                x.sureMs = Math.max(100, p * 100L);
                ud.setText(sureOndalik(x.sureMs));
            }, this::projeDegisti));
            u.addView(uk, new LinearLayout.LayoutParams(0, -2, 1));
            u.addView(ud, new LinearLayout.LayoutParams(dp(48), -2));
            aracIcerik.addView(u);
        }
        yumusakSecici(x.girisMs, x.cikisMs, v -> x.girisMs = v, v -> x.cikisMs = v);
        gurultuSecici(x.gurultu, v -> x.gurultu = v, null);
        sesDegistirSecici(x.sesEfekti, v -> x.sesEfekti = v);
        LinearLayout d = satir();
        d.setPadding(0, dp(6), 0, 0);
        Button dinle = hapDugme("▶ Dinle", true);
        dinle.setOnClickListener(v -> dene(x.uri));
        d.addView(dinle);
        Button tasi = hapDugme("Çizgiye taşı", false);
        tasi.setOnClickListener(v -> { gecmiseKaydet(); x.konumMs = onizleyici.konumMs(); projeDegisti(); });
        d.addView(tasi);
        Button cog = hapDugme("Çoğalt", false);
        cog.setOnClickListener(v -> {
            SesKlibi y = x.kopya();
            y.konumMs = x.bitisMs();
            sesEkle(y, true);
        });
        d.addView(cog);
        Button sil = hapDugme("Sil", false);
        sil.setOnClickListener(v -> {
            gecmiseKaydet();
            proje.sesler.remove(x);
            seciliSes = -1;
            projeDegisti();
            aracGoster(null);
        });
        d.addView(sil);
        HorizontalScrollView dk = new HorizontalScrollView(this);
        dk.setHorizontalScrollBarEnabled(false);
        dk.addView(d);
        aracIcerik.addView(dk);
        not("Zaman çizelgesinde basılı tutup sürükleyerek taşıyabilirsin.");
    }

    // ------------------------------------------------------------ 🖼️ üst video

    private void ustPaneli() {
        LinearLayout ust = satir();
        ust.setPadding(0, 0, 0, dp(4));
        Button ekle = hapDugme("＋ Video / fotoğraf ekle", true);
        ekle.setOnClickListener(v -> {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("*/*").putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"video/*", "image/*"});
            try {
                startActivityForResult(i, REQ_UST);
            } catch (ActivityNotFoundException e) {
                Toast.makeText(this, "Dosya seçici bulunamadı", Toast.LENGTH_SHORT).show();
            }
        });
        ust.addView(ekle);
        for (int n = 0; n < proje.ustler.size(); n++) {
            int i = n;
            Button b = hapDugme((proje.ustler.get(n).resim ? "🖼️ " : "🎬 ") + (n + 1), n == seciliUst);
            b.setOnClickListener(v -> { seciliUst = i; aracGoster("ust"); });
            ust.addView(b);
        }
        HorizontalScrollView uk = new HorizontalScrollView(this);
        uk.setHorizontalScrollBarEnabled(false);
        uk.addView(ust);
        aracIcerik.addView(uk);
        if (seciliUst >= proje.ustler.size()) seciliUst = proje.ustler.size() - 1;
        if (seciliUst < 0 && !proje.ustler.isEmpty()) seciliUst = proje.ustler.size() - 1;
        if (seciliUst < 0) {
            not("Ana videonun üstünde küçük pencerede ikinci bir video ya da fotoğraf gösterir (ör. tepki videosu, logo, harita).");
            return;
        }
        UstKatman u = proje.ustler.get(seciliUst);
        aracIcerik.addView(yazi(sureOndalik(u.konumMs) + " – " + sureOndalik(u.bitisMs()), 12, SOLUK, false));
        LinearLayout b = satir();
        b.addView(yazi("Boyut", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(56), -2));
        SeekBar boyut = kaydirici(85, Math.round(u.olcek * 100) - 15);
        boyut.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            u.olcek = (15 + p) / 100f;
            katmanlariCiz();
        }, () -> { ustAnaKareGuncelle(u); projeDegisti(); }));
        b.addView(boyut, new LinearLayout.LayoutParams(0, -2, 1));
        aracIcerik.addView(b);
        LinearLayout uz = satir();
        uz.addView(yazi("Uzunluk", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(56), -2));
        TextView ud = yazi(sureOndalik(u.sureMs()), 12, Color.WHITE, true);
        long azami = u.kaynakSureMs - u.basMs;
        SeekBar us = kaydirici((int) Math.max(1, (azami - 500) / 100), (int) Math.max(0, (u.sureMs() - 500) / 100));
        us.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            u.sonMs = u.basMs + 500 + p * 100L;
            ud.setText(sureOndalik(u.sureMs()));
        }, this::projeDegisti));
        uz.addView(us, new LinearLayout.LayoutParams(0, -2, 1));
        uz.addView(ud, new LinearLayout.LayoutParams(dp(48), -2));
        aracIcerik.addView(uz);
        if (u.sesVar) {
            LinearLayout ss = satir();
            ss.addView(yazi("Ses", 12, SOLUK, false), new LinearLayout.LayoutParams(dp(56), -2));
            SeekBar sk = kaydirici(200, Math.round(u.ses * 100));
            sk.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> u.ses = p / 100f, this::projeDegisti));
            ss.addView(sk, new LinearLayout.LayoutParams(0, -2, 1));
            aracIcerik.addView(ss);
        }
        String[] yerler = {"Sağ üst", "Sol üst", "Sağ alt", "Sol alt", "Orta"};
        float[][] xy = {{0.55f, 0.55f}, {-0.55f, 0.55f}, {0.55f, -0.55f}, {-0.55f, -0.55f}, {0f, 0f}};
        String simdiki = null;
        for (int n = 0; n < xy.length; n++) if (Math.abs(u.x - xy[n][0]) < 0.02f && Math.abs(u.y - xy[n][1]) < 0.02f) simdiki = yerler[n];
        secenekler(yerler, simdiki, x -> {
            for (int n = 0; n < yerler.length; n++) if (yerler[n].equals(x)) { gecmiseKaydet(); u.x = xy[n][0]; u.y = xy[n][1]; projeDegisti(); }
        });
        // Şekil + kenar
        aracIcerik.addView(yazi("Şekil", 11, SOLUK, false));
        secenekler(UstKatman.SEKIL_ADLARI, UstKatman.SEKIL_ADLARI[u.sekil], x -> {
            gecmiseKaydet();
            for (int n = 0; n < UstKatman.SEKIL_ADLARI.length; n++) if (UstKatman.SEKIL_ADLARI[n].equals(x)) u.sekil = n;
            projeDegisti();
        });
        LinearLayout kr = satir();
        kr.setPadding(0, dp(4), 0, dp(2));
        kr.addView(yazi("Kenar", 11, SOLUK, false), new LinearLayout.LayoutParams(dp(48), -2));
        for (int renk : Katman.KENAR_RENKLERI) {
            View dd = new View(this);
            boolean sec = renk == u.kenarRengi;
            if (renk == 0) {
                GradientDrawable g = new GradientDrawable();
                g.setShape(GradientDrawable.OVAL);
                g.setColor(0x22FFFFFF);
                g.setStroke(dp(2), sec ? MAVI : 0x55FFFFFF, dp(3), dp(2));
                dd.setBackground(g);
                dd.setContentDescription("Kenar yok");
            } else {
                dd.setBackground(yuvarlak(renk, dp(12), sec ? MAVI : 0x55FFFFFF));
            }
            dd.setOnClickListener(v -> { gecmiseKaydet(); u.kenarRengi = renk; projeDegisti(); aracGoster("ust"); });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(24), dp(24));
            lp.setMargins(dp(4), 0, dp(4), 0);
            kr.addView(dd, lp);
        }
        aracIcerik.addView(kr);
        LinearLayout ac = satir();
        TextView aciYazi = yazi("Açı " + Math.round(u.aci) + "°", 12, SOLUK, false);
        ac.addView(aciYazi, new LinearLayout.LayoutParams(dp(64), -2));
        SeekBar aci = kaydirici(72, Math.round((u.aci + 180) / 5));
        aci.setOnSeekBarChangeListener(new SeekBarDinleyici(this::gecmiseKaydet, p -> {
            u.aci = p * 5 - 180;
            aciYazi.setText("Açı " + Math.round(u.aci) + "°");
            katmanlariCiz();
        }, () -> { ustAnaKareGuncelle(u); projeDegisti(); }));
        ac.addView(aci, new LinearLayout.LayoutParams(0, -2, 1));
        aracIcerik.addView(ac);
        // 🟩 Yeşil perde
        Button perde = hapDugme(u.perde ? "✓ 🟩 Yeşil perde" : "🟩 Yeşil perde", u.perde);
        perde.setOnClickListener(v -> { gecmiseKaydet(); u.perde = !u.perde; projeDegisti(); aracGoster("ust"); });
        aracIcerik.addView(perde);
        if (u.perde) {
            String simdikiRenk = UstKatman.PERDE_ADLARI[0];
            for (int n = 0; n < UstKatman.PERDE_RENKLERI.length; n++) {
                if (UstKatman.PERDE_RENKLERI[n] == u.perdeRengi) simdikiRenk = UstKatman.PERDE_ADLARI[n];
            }
            secenekler(UstKatman.PERDE_ADLARI, simdikiRenk, x -> {
                gecmiseKaydet();
                for (int n = 0; n < UstKatman.PERDE_ADLARI.length; n++) {
                    if (UstKatman.PERDE_ADLARI[n].equals(x)) u.perdeRengi = UstKatman.PERDE_RENKLERI[n];
                }
                projeDegisti();
            });
            yuzdeKaydirici("Hassasiyet", Math.round(u.perdeEsik * 100), 5, 50, v -> u.perdeEsik = v / 100f);
            not("Seçilen renk saydam olur ve arkasında ana video görünür (ör. yeşil fonda çekilmiş video ya da efekt). "
                    + "Kenarlarda renk kalırsa hassasiyeti artır. Önizlemede görünmez; dışa aktarılan videoda vardır.");
        }
        arkaSilBolumu(u.arkaSil, u.arkaResim, true, v -> u.arkaSil = v, v -> u.arkaResim = v, null, "ust",
                () -> ustKaresi(u));
        ustAnaKareBolumu(u);
        LinearLayout d = satir();
        Button tasi = hapDugme("Çizgiye taşı", false);
        tasi.setOnClickListener(v -> { gecmiseKaydet(); u.konumMs = onizleyici.konumMs(); projeDegisti(); });
        d.addView(tasi);
        Button sil = hapDugme("Sil", false);
        sil.setOnClickListener(v -> { gecmiseKaydet(); proje.ustler.remove(u); seciliUst = -1; projeDegisti(); });
        d.addView(sil);
        aracIcerik.addView(d);
        not("Önizlemede kesik çizgili çerçeveyi sürükleyerek yerini değiştirebilirsin; zaman çizelgesinde basılı tutup kaydırarak zamanını."
                + (onizleyici.katmanlarGorunur() ? "" : " Bu telefonda önizlemede küçük resimle gösterilir; dışa aktarılan videoda oynar."));
    }

    /** Üst video için ◆ ana kareler (konum, boyut, açı). */
    private void ustAnaKareBolumu(UstKatman u) {
        TextView b = yazi("◆ Hareket (ana kare)" + (u.anaKareler.isEmpty() ? "" : " · " + u.anaKareler.size() + " ana kare"),
                12, Color.WHITE, true);
        b.setPadding(0, dp(10), 0, dp(2));
        aracIcerik.addView(b);
        LinearLayout z = satir();
        Button ekle = hapDugme("◆ Bu ana ekle", true);
        ekle.setOnClickListener(v -> {
            gecmiseKaydet();
            long yerel = sinirla(onizleyici.konumMs() - u.konumMs, 0, u.sureMs());
            if (u.anaKareler.isEmpty() && yerel > 300) u.anaKareEkle(0);
            u.anaKareEkle(yerel);
            projeDegisti();
            Toast.makeText(this, u.anaKareler.size() < 2 ? "Şimdi oynatma çizgisini ilerlet, pencereyi taşı ya da büyüt ve bir ana kare daha ekle"
                    : "Ana kare eklendi", Toast.LENGTH_LONG).show();
        });
        z.addView(ekle);
        for (Katman.AnaKare a : u.anaKareler) {
            Button git = hapDugme("◆ " + sureOndalik(a.ms), false);
            git.setOnClickListener(v -> onizleyici.git(u.konumMs + a.ms));
            z.addView(git);
        }
        if (!u.anaKareler.isEmpty()) {
            Button temizle = hapDugme("Temizle", false);
            temizle.setOnClickListener(v -> { gecmiseKaydet(); u.anaKareler.clear(); projeDegisti(); });
            z.addView(temizle);
        }
        Button buyu = hapDugme("⛶ Tam ekrana büyü", false);
        buyu.setOnClickListener(v -> tamEkranGecisi(u, true));
        z.addView(buyu);
        Button kucul = hapDugme("⤡ Tam ekrandan küçül", false);
        kucul.setOnClickListener(v -> tamEkranGecisi(u, false));
        z.addView(kucul);
        HorizontalScrollView zk = new HorizontalScrollView(this);
        zk.setHorizontalScrollBarEnabled(false);
        zk.addView(z);
        aracIcerik.addView(zk);
    }

    /**
     * ⛶ Üst video ile tam ekran arasında geçiş: oynatma çizgisinden başlayarak (üst videonun
     * içindeyse; değilse başından) 0,7 sn'de pencereden tam ekrana büyür ya da tersine küçülür.
     */
    private void tamEkranGecisi(UstKatman u, boolean buyu) {
        gecmiseKaydet();
        long yerel = onizleyici.konumMs() - u.konumMs;
        if (yerel < 0 || yerel > u.sureMs() - 400) yerel = 0;
        u.anaKareler.clear();
        UstKatman.tamEkranGecisi(u, yerel, Math.min(700, Math.max(200, u.sureMs() - yerel)), buyu);
        projeDegisti();
        aracGoster("ust");
        Toast.makeText(this, buyu ? "Pencere " + sureOndalik(yerel) + " anında tam ekrana büyüyecek"
                : "Tam ekrandan pencereye küçülecek", Toast.LENGTH_LONG).show();
    }

    /** Ana kareli üst video değişince (taşıma, boyut, açı) o anın ana karesi güncellenir. */
    private void ustAnaKareGuncelle(UstKatman u) {
        if (u.anaKareler.isEmpty()) return;
        long yerel = sinirla(onizleyici.konumMs() - u.konumMs, 0, u.sureMs());
        float[] d = u.durum(yerel);
        float bx = u.x, by = u.y;
        u.x = d[0];
        u.y = d[1];
        u.anaKareEkle(yerel);
        u.x = bx;
        u.y = by;
    }

    // ------------------------------------------------------------ ❄️ donuk kare, ⏪ ters

    private void donukKare() {
        long poz = onizleyici.konumMs();
        long[] yer = konumdakiKlip(poz);
        int i = (int) yer[0];
        if (i < 0) return;
        Klip k = proje.klipler.get(i);
        if (k.resim) {
            Toast.makeText(this, "Fotoğraf zaten durağan; süresini Kırp'tan uzatabilirsin", Toast.LENGTH_LONG).show();
            return;
        }
        long kaynak = yer[1];
        onizleyici.durdur();
        Toast.makeText(this, "Kare alınıyor…", Toast.LENGTH_SHORT).show();
        arka.execute(() -> {
            try {
                Bitmap b = Medya.kare(this, k.uri, kaynak);
                File klasor = new File(getFilesDir(), "kareler");
                //noinspection ResultOfMethodCallIgnored
                klasor.mkdirs();
                File f = new File(klasor, "kare-" + System.currentTimeMillis() + ".jpg");
                try (OutputStream out = new java.io.FileOutputStream(f)) {
                    b.compress(Bitmap.CompressFormat.JPEG, 92, out);
                }
                Klip d = Medya.klipOku(this, Uri.fromFile(f), dp(72));
                ana.post(() -> {
                    int sira = proje.klipler.indexOf(k);
                    if (sira < 0) return;
                    gecmiseKaydet();
                    d.filtre = k.filtre;
                    d.dondur = k.dondur;
                    int yeri;
                    if (kaynak > k.basMs + 300 && kaynak < k.sonMs - 300) {
                        Klip ikinci = k.kopya();
                        k.sonMs = kaynak;
                        ikinci.basMs = kaynak;
                        proje.klipler.add(sira + 1, d);
                        proje.klipler.add(sira + 2, ikinci);
                        yeri = sira + 1;
                    } else if (kaynak <= k.basMs + 300) {
                        proje.klipler.add(sira, d);
                        yeri = sira;
                    } else {
                        proje.klipler.add(sira + 1, d);
                        yeri = sira + 1;
                    }
                    secili = yeri;
                    projeDegisti();
                    Toast.makeText(this, "❄️ Donuk kare eklendi (3 sn). Süresini Kırp'tan, hareketini Efekt'ten verebilirsin.",
                            Toast.LENGTH_LONG).show();
                });
            } catch (Exception e) {
                ana.post(() -> hataGoster("Kare alınamadı", e));
            }
        });
    }

    private void tersCevir() {
        Klip k = seciliKlip();
        if (k == null) return;
        if (k.resim) {
            Toast.makeText(this, "Fotoğraf ters çevrilemez", Toast.LENGTH_SHORT).show();
            return;
        }
        long uzunluk = Math.min(k.sonMs - k.basMs, Tersine.AZAMI_MS);
        new AlertDialog.Builder(this)
                .setTitle("⏪ Tersine çevir (deneysel)")
                .setMessage("Klip sondan başa oynayacak şekilde yeni bir videoya çevrilir. Ses ters çevrilmez, klip sessiz olur."
                        + (k.sonMs - k.basMs > Tersine.AZAMI_MS ? " Uzun olduğu için ilk " + Tersine.AZAMI_MS / 1000 + " saniyesi çevrilir." : "")
                        + "\n\nUzunluk: " + sure(uzunluk) + " — telefonun hızına göre biraz sürebilir.")
                .setPositiveButton("Çevir", (d, w) -> tersBaslat(k))
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    private void tersBaslat(Klip k) {
        onizleyici.durdur();
        File klasor = new File(getFilesDir(), "ters");
        //noinspection ResultOfMethodCallIgnored
        klasor.mkdirs();
        File cikti = new File(klasor, "ters-" + System.currentTimeMillis() + ".mp4");
        AtomicBoolean iptal = new AtomicBoolean();
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(dp(20), dp(16), dp(20), dp(8));
        ProgressBar cubuk = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        cubuk.setMax(100);
        kutu.addView(cubuk);
        AlertDialog pencere = new AlertDialog.Builder(this).setTitle("Ters çevriliyor…").setView(kutu).setCancelable(false)
                .setNegativeButton("İptal", (d, w) -> iptal.set(true)).show();
        new Thread(() -> {
            try {
                Tersine.olustur(this, k, cikti, y -> ana.post(() -> cubuk.setProgress(y)), iptal);
                Klip t = Medya.klipOku(this, Uri.fromFile(cikti), dp(72));
                t.kareler = Medya.kareler(this, t, dp(KART_DP));
                ana.post(() -> {
                    pencere.dismiss();
                    int sira = proje.klipler.indexOf(k);
                    if (sira < 0) return;
                    gecmiseKaydet();
                    t.efekt = k.efekt;
                    t.filtre = k.filtre;
                    t.hiz = k.hiz;
                    t.hizEgri = k.hizEgri;
                    for (Katman y : k.katmanlar) t.katmanlar.add(y.kopya());
                    proje.klipler.set(sira, t);
                    secili = sira;
                    projeDegisti();
                    Toast.makeText(this, "⏪ Klip ters çevrildi", Toast.LENGTH_SHORT).show();
                });
            } catch (Exception e) {
                //noinspection ResultOfMethodCallIgnored
                cikti.delete();
                ana.post(() -> {
                    pencere.dismiss();
                    if (!iptal.get()) hataGoster("Ters çevrilemedi", e);
                });
            }
        }, "ters").start();
    }

    // ------------------------------------------------------------ 🔇 boşlukları kes

    private String boslukDuzeyi = "normal";
    private boolean boslukDolgu = true;

    private void boslukPaneli() {
        aracIcerik.addView(yazi("Ne kadar sıkı kesilsin?", 11, SOLUK, false));
        int sec = java.util.Arrays.asList(Sessizlik.DUZEYLER).indexOf(boslukDuzeyi);
        secenekler(Sessizlik.ADLAR, Sessizlik.ADLAR[Math.max(0, sec)], x -> {
            boslukDuzeyi = Sessizlik.DUZEYLER[java.util.Arrays.asList(Sessizlik.ADLAR).indexOf(x)];
            aracGoster("bosluk");
        });
        LinearLayout s = satir();
        s.setPadding(0, dp(6), 0, 0);
        Button dolgu = hapDugme(boslukDolgu ? "“ıı, şey” de kesilsin ✓" : "“ıı, şey” de kesilsin", boslukDolgu);
        dolgu.setOnClickListener(v -> { boslukDolgu = !boslukDolgu; aracGoster("bosluk"); });
        s.addView(dolgu);
        Klip k = seciliKlip();
        if (k != null) {
            Button bu = hapDugme("Bu klipte kes", false);
            bu.setOnClickListener(v -> boslukKes(java.util.Collections.singletonList(k), boslukDuzeyi, boslukDolgu));
            s.addView(bu);
        }
        Button hepsi = hapDugme("Tüm kliplerde kes", true);
        hepsi.setOnClickListener(v -> boslukKes(new ArrayList<>(proje.klipler), boslukDuzeyi, boslukDolgu));
        s.addView(hepsi);
        HorizontalScrollView kd = new HorizontalScrollView(this);
        kd.setHorizontalScrollBarEnabled(false);
        kd.addView(s);
        aracIcerik.addView(kd);
        long[] pr = Sessizlik.parametre(boslukDuzeyi);
        not("Konuşmadaki " + String.format(java.util.Locale.ROOT, "%.1f", pr[0] / 1000f).replace('.', ',')
                + " sn'den uzun duraklamalar çıkarılır, klip parçalara bölünür; yazılar ve altyazılar yeni yerlerine taşınır. "
                + "“ıı, şey” kesimi otomatik altyazısı olan kliplerde çalışır. Beğenmezsen Geri al. Ses telefonda çözümlenir, internet gerekmez.");
    }

    /** 🔇 Kliplerdeki sessiz yerleri (ve istenirse dolgu sözcüklerini) keser. */
    private void boslukKes(List<Klip> klipler, String duzey, boolean dolgu) {
        List<Klip> hedef = new ArrayList<>();
        int egrili = 0;
        for (Klip k : klipler) {
            if (k.resim || !k.sesVar) continue;
            if (k.egriVar()) { egrili++; continue; }
            hedef.add(k);
        }
        if (hedef.isEmpty()) {
            Toast.makeText(this, egrili > 0 ? "Hız eğrili kliplerde boşluk kesilemez" : "Sesli video klip yok", Toast.LENGTH_SHORT).show();
            return;
        }
        onizleyici.durdur();
        AtomicBoolean iptal = new AtomicBoolean();
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(dp(20), dp(16), dp(20), dp(8));
        TextView bilgi = yazi("Ses dinleniyor…", 13, SOLUK, false);
        kutu.addView(bilgi);
        ProgressBar cubuk = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        cubuk.setMax(hedef.size());
        kutu.addView(cubuk);
        AlertDialog pencere = new AlertDialog.Builder(this).setTitle("🔇 Boşluklar aranıyor").setView(kutu).setCancelable(false)
                .setNegativeButton("İptal", (d, w) -> iptal.set(true)).show();
        long[] pr = Sessizlik.parametre(duzey);
        int egriliSayi = egrili;
        new Thread(() -> {
            List<List<long[]>> sonuclar = new ArrayList<>();
            try {
                for (int i = 0; i < hedef.size() && !iptal.get(); i++) {
                    Klip k = hedef.get(i);
                    List<long[]> kes = new ArrayList<>();
                    for (long t = k.basMs; t < k.sonMs && !iptal.get(); t += Ritim.AZAMI_MS) {
                        long bit = Math.min(k.sonMs, t + Ritim.AZAMI_MS);
                        float[] z = Ritim.zarf(this, k.uri, t, bit);
                        int n = (int) Math.min(z.length, (bit - t) / Ritim.ADIM_MS);
                        for (long[] a : Sessizlik.sessizler(java.util.Arrays.copyOf(z, n), Ritim.ADIM_MS, pr[0], pr[1])) {
                            kes.add(new long[]{t + a[0], t + a[1]});
                        }
                    }
                    if (dolgu) kes.addAll(Sessizlik.dolgular(k));
                    sonuclar.add(Sessizlik.korunanlar(k.basMs, k.sonMs, kes));
                    int sira = i + 1;
                    ana.post(() -> { cubuk.setProgress(sira); bilgi.setText("Klip " + sira + "/" + hedef.size()); });
                }
            } catch (Exception e) {
                ana.post(() -> { pencere.dismiss(); if (!iptal.get()) hataGoster("Boşluklar bulunamadı", e); });
                return;
            }
            ana.post(() -> {
                pencere.dismiss();
                if (iptal.get()) return;
                long once = proje.toplamSureMs();
                int kesim = 0;
                boolean kayitli = false;
                for (int i = 0; i < sonuclar.size(); i++) {
                    Klip k = hedef.get(i);
                    List<long[]> parca = sonuclar.get(i);
                    int yer = proje.klipler.indexOf(k);
                    if (yer < 0 || parca.isEmpty()) continue;
                    if (parca.size() == 1 && parca.get(0)[0] == k.basMs && parca.get(0)[1] == k.sonMs) continue;
                    if (!kayitli) { gecmiseKaydet(); kayitli = true; }
                    List<Klip> yeni = Sessizlik.bol(k, parca);
                    proje.klipler.remove(yer);
                    proje.klipler.addAll(yer, yeni);
                    kesim += parca.size() - 1 + (parca.get(0)[0] > k.basMs ? 1 : 0)
                            + (parca.get(parca.size() - 1)[1] < k.sonMs ? 1 : 0);
                }
                long fark = once - proje.toplamSureMs();
                if (!kayitli) {
                    Toast.makeText(this, "Kesilecek boşluk bulunamadı" + (egriliSayi > 0 ? " (hız eğrili klipler atlandı)" : ""),
                            Toast.LENGTH_LONG).show();
                    return;
                }
                secili = Math.min(secili, proje.klipler.size() - 1);
                projeDegisti();
                aracGoster("bosluk");
                Toast.makeText(this, "🔇 " + kesim + " boşluk kesildi, video " + sure(fark) + " kısaldı"
                        + (egriliSayi > 0 ? " (hız eğrili klipler atlandı)" : ""), Toast.LENGTH_LONG).show();
            });
        }, "bosluk").start();
    }

    // ------------------------------------------------------------ 📝 altyazı

    private void altyaziPaneli() {
        int sayi = 0;
        for (Klip k : proje.klipler) for (Katman y : k.katmanlar) if (y.altyazi) sayi++;
        aracIcerik.addView(yazi(sayi == 0 ? "Henüz altyazı yok" : sayi + " altyazı satırı", 13, Color.WHITE, true));
        LinearLayout s = satir();
        s.setPadding(0, dp(6), 0, dp(4));
        Button oto = hapDugme("🤖 BÖRÜ ile otomatik", true);
        oto.setOnClickListener(v -> altyaziBaslat());
        s.addView(oto);
        Button elle = hapDugme("＋ Şu ana elle", false);
        elle.setOnClickListener(v -> elleAltyazi());
        s.addView(elle);
        HorizontalScrollView sk = new HorizontalScrollView(this);
        sk.setHorizontalScrollBarEnabled(false);
        sk.addView(s);
        aracIcerik.addView(sk);
        if (sayi > 0) {
            String simdiki = "yok";
            for (Klip k : proje.klipler) for (Katman y : k.katmanlar) if (y.altyazi) simdiki = y.karaoke;
            aracIcerik.addView(yazi("🎤 Karaoke (kelime kelime)", 11, SOLUK, false));
            int sec = java.util.Arrays.asList(Karaoke.TURLER).indexOf(simdiki);
            secenekler(Karaoke.ADLAR, Karaoke.ADLAR[Math.max(0, sec)], x -> {
                gecmiseKaydet();
                String tur = Karaoke.TURLER[java.util.Arrays.asList(Karaoke.ADLAR).indexOf(x)];
                karaokeTuru = tur;
                for (Klip k : proje.klipler) for (Katman y : k.katmanlar) if (y.altyazi) y.karaoke = tur;
                projeDegisti();
                aracGoster("altyazi");
            });
            aracIcerik.addView(yazi("Tüm altyazıların görünümü", 11, SOLUK, false));
            secenekler(new String[]{"Beyaz kutu", "Sarı", "Sade", "Büyük", "Küçük", "Üstte", "Altta"}, null, x -> {
                gecmiseKaydet();
                for (Klip k : proje.klipler) for (Katman y : k.katmanlar) {
                    if (!y.altyazi) continue;
                    switch (x) {
                        case "Beyaz kutu": y.renk = Katman.RENKLER[0]; y.stil = "kutu"; break;
                        case "Sarı": y.renk = Katman.RENKLER[1]; y.stil = "kutu"; break;
                        case "Sade": y.stil = "sade"; break;
                        case "Büyük": y.boyut = Math.min(3f, y.boyut + 0.2f); break;
                        case "Küçük": y.boyut = Math.max(0.5f, y.boyut - 0.2f); break;
                        case "Üstte": y.y = 0.8f; y.x = 0; break;
                        default: y.y = -0.8f; y.x = 0; break;
                    }
                }
                projeDegisti();
            });
            Button sil = hapDugme("Altyazıları sil", false);
            sil.setOnClickListener(v -> {
                gecmiseKaydet();
                for (Klip k : proje.klipler) k.katmanlar.removeIf(y -> y.altyazi);
                seciliKatman = -1;
                projeDegisti();
            });
            aracIcerik.addView(sil);
        }
        not("🎤 Karaoke: konuşulan kelime vurgulanır (Vurgu), söylenenler renklenir (Dolum) ya da yalnız o kelime büyük görünür "
                + "(Tek kelime). Kelime zamanları otomatik altyazıdan gelir; elle yazılanlarda süre kelimelere paylaştırılır.");
        not("Otomatik altyazı: kliplerin yalnızca sesi, onay verirsen BÖRÜ uygulamasına verilir; BÖRÜ onu yazıya dökmek "
                + "için Groq'a gönderir. Görüntü gönderilmez; BÖRÜ Video'nun kendisi internete çıkmaz. Tek tek satırları Yazı aracından düzeltebilirsin.");
    }

    private void elleAltyazi() {
        long poz = onizleyici.konumMs();
        long[] yer = konumdakiKlip(poz);
        int i = (int) yer[0];
        if (i < 0) return;
        Klip k = proje.klipler.get(i);
        long yerel = poz - proje.baslangicMs(i);
        gecmiseKaydet();
        Katman y = Katman.yazi("", "alt");
        y.y = -0.8f;
        y.boyut = 0.85f;
        y.altyazi = true;
        y.basMs = Math.max(0, Math.min(yerel, k.sureMs() - 300));
        y.bitMs = Math.min(k.sureMs(), y.basMs + 2500);
        k.katmanlar.add(y);
        secili = i;
        seciliKatman = k.katmanlar.size() - 1;
        aracAdi = "yazi";
        projeDegisti();
        Toast.makeText(this, "Altyazıyı yaz ve Uygula'ya dokun (2,5 sn görünür)", Toast.LENGTH_SHORT).show();
    }

    private void altyaziBaslat() {
        Intent dene = new Intent(ALTYAZI_EYLEMI).setPackage(BORU_PAKETI);
        if (getPackageManager().resolveActivity(dene, 0) == null) {
            new AlertDialog.Builder(this).setTitle("BÖRÜ gerekli")
                    .setMessage("Otomatik altyazı BÖRÜ uygulamasıyla yapılır. BÖRÜ'nün güncel sürümünü (Android 39 ve sonrası) kur, "
                            + "Groq anahtarını ekle, sonra tekrar dene. İstersen altyazıyı 'Şu ana elle' ile kendin de ekleyebilirsin.")
                    .setPositiveButton("Tamam", null).show();
            return;
        }
        List<Integer> sesli = new ArrayList<>();
        for (int i = 0; i < proje.klipler.size(); i++) {
            Klip k = proje.klipler.get(i);
            if (!k.resim && k.sesVar && !k.sessiz) sesli.add(i);
        }
        if (sesli.isEmpty()) {
            Toast.makeText(this, "Seslendirilecek konuşma yok: kliplerin sesi kapalı ya da hiç ses yok", Toast.LENGTH_LONG).show();
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("🤖 Otomatik altyazı")
                .setMessage(sesli.size() + " klibin sesi BÖRÜ'ye verilecek; BÖRÜ sesi yazıya dökmek için Groq'a (bulut) gönderir. "
                        + "Video görüntüsü gönderilmez. Var olan otomatik altyazılar yenileriyle değişir.\n\nOnaylıyor musun?")
                .setPositiveButton("Onaylıyorum", (d, w) -> altyaziHazirla(sesli))
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    private void altyaziHazirla(List<Integer> sesli) {
        onizleyici.durdur();
        Toast.makeText(this, "Sesler hazırlanıyor…", Toast.LENGTH_SHORT).show();
        List<Klip> klipler = new ArrayList<>();
        for (int i : sesli) klipler.add(proje.klipler.get(i));
        arka.execute(() -> {
            File klasor = SesSaglayici.klasor(this);
            File[] eski = klasor.listFiles();
            if (eski != null) for (File f : eski) //noinspection ResultOfMethodCallIgnored
                f.delete();
            ArrayList<Uri> uriler = new ArrayList<>();
            List<Integer> giden = new ArrayList<>();
            String hata = null;
            for (int n = 0; n < klipler.size(); n++) {
                File f = new File(klasor, "klip-" + n + "-" + System.currentTimeMillis() + ".m4a");
                try {
                    SesCikar.cikar(this, klipler.get(n), f);
                    uriler.add(SesSaglayici.uri(f));
                    giden.add(sesli.get(n));
                } catch (Exception e) {
                    Log.w(ETIKET, "ses çıkarılamadı", e);
                    hata = e.getMessage();
                }
            }
            String sonHata = hata;
            ana.post(() -> {
                if (uriler.isEmpty()) {
                    new AlertDialog.Builder(this).setTitle("Ses hazırlanamadı")
                            .setMessage(sonHata == null ? "Kliplerin sesi okunamadı." : sonHata).setPositiveButton("Tamam", null).show();
                    return;
                }
                int[] sira = new int[giden.size()];
                for (int n = 0; n < sira.length; n++) sira[n] = giden.get(n);
                ClipData cd = new ClipData("BÖRÜ Video sesleri", new String[]{"audio/mp4"}, new ClipData.Item(uriler.get(0)));
                for (int n = 1; n < uriler.size(); n++) cd.addItem(new ClipData.Item(uriler.get(n)));
                Intent i = new Intent(ALTYAZI_EYLEMI).setPackage(BORU_PAKETI)
                        .putExtra("klipler", sira).putExtra("dil", "tr")
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                i.setClipData(cd);
                try {
                    startActivityForResult(i, REQ_ALTYAZI);
                } catch (ActivityNotFoundException e) {
                    Toast.makeText(this, "BÖRÜ açılamadı", Toast.LENGTH_LONG).show();
                }
            });
        });
    }

    /** BÖRÜ'den gelen bölümleri (saniye, klibin kırpılmış başından) zamanlı yazılara çevirir. */
    private void altyazilariUygula(Intent veri) {
        int[] sira = veri.getIntArrayExtra("klipler");
        String sonuc = veri.getStringExtra("sonuc");
        File[] dosyalar = SesSaglayici.klasor(this).listFiles();
        if (dosyalar != null) for (File f : dosyalar) //noinspection ResultOfMethodCallIgnored
            f.delete();
        if (sira == null || sonuc == null) return;
        int satir = 0;
        List<String> hatalar = new ArrayList<>();
        try {
            org.json.JSONArray d = new JSONObject(sonuc).optJSONArray("dosyalar");
            gecmiseKaydet();
            for (int n = 0; d != null && n < d.length() && n < sira.length; n++) {
                if (sira[n] >= proje.klipler.size()) continue;
                Klip k = proje.klipler.get(sira[n]);
                JSONObject o = d.getJSONObject(n);
                if (!o.optString("hata").isEmpty()) { hatalar.add(o.optString("hata")); continue; }
                org.json.JSONArray seg = o.optJSONArray("segmentler");
                if (seg == null) continue;
                k.katmanlar.removeIf(y -> y.altyazi);
                for (int m = 0; m < seg.length(); m++) {
                    JSONObject b = seg.getJSONObject(m);
                    String metin = b.optString("metin").trim();
                    if (metin.isEmpty()) continue;
                    long bas = k.kaynaktanCikti((long) (b.optDouble("bas") * 1000));
                    long son = k.kaynaktanCikti((long) (b.optDouble("son") * 1000));
                    if (bas >= k.sureMs()) continue;
                    Katman y = Katman.yazi(metin, "alt");
                    y.y = -0.8f;
                    y.boyut = 0.85f;
                    y.altyazi = true;
                    y.basMs = bas;
                    y.bitMs = Math.min(k.sureMs(), Math.max(bas + 300, son));
                    // 🎤 kelime zamanları (kaynak sn → klibin çıktı ms'i)
                    org.json.JSONArray kz = b.optJSONArray("kelimeler");
                    if (kz != null && kz.length() > 0) {
                        long[] z = new long[kz.length() * 2];
                        for (int w = 0; w < kz.length(); w++) {
                            org.json.JSONArray c = kz.optJSONArray(w);
                            z[w * 2] = c == null ? bas : k.kaynaktanCikti((long) (c.optDouble(0) * 1000));
                            z[w * 2 + 1] = c == null ? bas : k.kaynaktanCikti((long) (c.optDouble(1) * 1000));
                        }
                        y.kelimeler = z;
                    }
                    y.karaoke = karaokeTuru;
                    k.katmanlar.add(y);
                    satir++;
                }
            }
        } catch (Exception e) {
            hataGoster("Altyazı okunamadı", e);
            return;
        }
        projeDegisti();
        aracGoster("altyazi");
        String mesaj = satir > 0 ? "📝 " + satir + " altyazı satırı eklendi" : "Konuşma bulunamadı";
        if (!hatalar.isEmpty()) mesaj += " (" + hatalar.get(0) + ")";
        Toast.makeText(this, mesaj, Toast.LENGTH_LONG).show();
    }

    // ------------------------------------------------------------ 🧩 şablonlar

    private void sablonPaneli() {
        not("Bir şablona dokun: oran, efekt, filtre, geçiş, başlık ve açılış sesi tek seferde uygulanır (↶ ile geri alabilirsin).");
        HorizontalScrollView k = new HorizontalScrollView(this);
        k.setHorizontalScrollBarEnabled(false);
        LinearLayout s = satir();
        s.setPadding(0, dp(8), 0, dp(6));
        for (Sablonlar.Sablon x : Sablonlar.HEPSI) {
            LinearLayout kart = new LinearLayout(this);
            kart.setOrientation(LinearLayout.VERTICAL);
            kart.setPadding(dp(12), dp(10), dp(12), dp(10));
            kart.setBackground(yuvarlak(KART2, dp(14), CIZGI));
            TextView ad = yazi(x.ad, 14, Color.WHITE, true);
            ad.setSingleLine(true);
            kart.addView(ad);
            TextView ac = yazi(x.aciklama, 11, SOLUK, false);
            ac.setMaxLines(2);
            kart.addView(ac, new LinearLayout.LayoutParams(dp(150), -2));
            kart.setOnClickListener(v -> sablonUygula(x));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.setMargins(0, 0, dp(8), 0);
            s.addView(kart, lp);
        }
        k.addView(s);
        aracIcerik.addView(k);
    }

    /** Boş projede şablon seç, sonra medya seç. */
    private void sablonSec() {
        String[] adlar = new String[Sablonlar.HEPSI.length];
        for (int i = 0; i < adlar.length; i++) adlar[i] = Sablonlar.HEPSI[i].ad + " — " + Sablonlar.HEPSI[i].aciklama;
        new AlertDialog.Builder(this)
                .setTitle("🧩 Şablonla başla")
                .setItems(adlar, (d, w) -> {
                    bekleyenSablon = Sablonlar.HEPSI[w].kimlik;
                    Toast.makeText(this, "Şimdi video ve fotoğraflarını seç", Toast.LENGTH_SHORT).show();
                    medyaSec(false);
                })
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    private void sablonUygula(Sablonlar.Sablon x) {
        gecmiseKaydet();
        Sablonlar.uygula(proje, x, getPackageName());
        for (SesKlibi s : proje.sesler) {
            if (!SesKlibi.SABLON.equals(s.tip)) continue;
            long sure = Medya.sure(this, s.uri);
            if (sure > 0) { s.sureMs = sure; s.kaynakSureMs = sure; }
        }
        seciliKatman = -1;
        projeDegisti();
        Toast.makeText(this, x.ad + " şablonu uygulandı", Toast.LENGTH_SHORT).show();
    }

    private void bekleyenSablonuUygula() {
        if (bekleyenSablon == null) return;
        Sablonlar.Sablon x = Sablonlar.bul(bekleyenSablon);
        bekleyenSablon = null;
        if (x != null && !proje.klipler.isEmpty()) sablonUygula(x);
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

    static final String[] FILTRELER = Renk.FILTRELER;
    static final String[] FILTRE_ADLARI = Renk.FILTRE_ADLARI;

    static String filtreAdi(String k) { return Efektler.ad(FILTRELER, FILTRE_ADLARI, k); }

    static String filtreKimligi(String ad) { return Efektler.kimlik(FILTRELER, FILTRE_ADLARI, ad); }

    static String hizYazi(float h) {
        return (h == (int) h ? String.valueOf((int) h) : String.valueOf(h)) + "x";
    }

    // ------------------------------------------------------------ dışa aktarma

    private void disaAktarSor() {
        if (proje.klipler.isEmpty()) return;
        onizleyici.durdur();
        LinearLayout kutu = new LinearLayout(this);
        kutu.setOrientation(LinearLayout.VERTICAL);
        kutu.setPadding(dp(20), dp(8), dp(20), dp(4));
        TextView tahmin = yazi("", 13, Color.WHITE, true);
        Runnable tahminYaz = () -> {
            int[] b = proje.ciktiBoyutu();
            tahmin.setText(b[0] + "×" + b[1] + " · " + (proje.kareHizi > 0 ? proje.kareHizi : 30) + " kare/sn · ≈ "
                    + tahminiMb() + " MB");
        };
        disaSecenek(kutu, "Çözünürlük", new String[]{"Otomatik", "1080p", "720p", "480p"},
                new int[]{0, 1080, 720, 480}, proje.kalite, v -> { proje.kalite = v; tahminYaz.run(); });
        disaSecenek(kutu, "Kare hızı", new String[]{"Kaynağınki", "30", "24"},
                new int[]{0, 30, 24}, proje.kareHizi, v -> { proje.kareHizi = v; tahminYaz.run(); });
        disaSecenek(kutu, "Kalite", new String[]{"Standart", "Yüksek"},
                new int[]{0, 1}, proje.yuksekKalite ? 1 : 0, v -> { proje.yuksekKalite = v == 1; tahminYaz.run(); });
        tahmin.setPadding(0, dp(12), 0, dp(2));
        kutu.addView(tahmin);
        TextView ipucu = yazi("720p WhatsApp için ideal · 24 kare/sn sinema hissi verir · Yüksek kalite daha net ama daha büyük dosya.",
                11, SOLUK, false);
        kutu.addView(ipucu);
        tahminYaz.run();
        new AlertDialog.Builder(this)
                .setTitle("Dışa aktar · " + sure(proje.toplamSureMs()))
                .setView(kutu)
                .setPositiveButton("Dışa aktar", (d, w) -> { kaydetSessiz(); disaAktar(); })
                .setNegativeButton("Vazgeç", null)
                .show();
    }

    interface DisaSecim { void sec(int deger); }

    private void disaSecenek(LinearLayout kutu, String baslik, String[] adlar, int[] degerler, int simdiki, DisaSecim secim) {
        TextView b = yazi(baslik, 11, SOLUK, false);
        b.setPadding(0, dp(8), 0, dp(2));
        kutu.addView(b);
        LinearLayout r = satir();
        List<Button> dugmeler = new ArrayList<>();
        for (int i = 0; i < adlar.length; i++) {
            int deger = degerler[i];
            Button d = hapDugme(adlar[i], deger == simdiki);
            d.setOnClickListener(v -> {
                for (int n = 0; n < dugmeler.size(); n++) hapSecili(dugmeler.get(n), degerler[n] == deger);
                secim.sec(deger);
            });
            dugmeler.add(d);
            r.addView(d);
        }
        HorizontalScrollView k = new HorizontalScrollView(this);
        k.setHorizontalScrollBarEnabled(false);
        k.addView(r);
        kutu.addView(k);
    }

    /** Dışa aktarılacak videonun yaklaşık boyutu (MB). */
    private long tahminiMb() {
        int[] b = proje.ciktiBoyutu();
        int fps = proje.kareHizi > 0 ? proje.kareHizi : 30;
        double bit = bitHizi(b[0], b[1], fps, proje.yuksekKalite) + 128_000;
        return Math.max(1, Math.round(bit * proje.toplamSureMs() / 1000.0 / 8 / 1_000_000));
    }

    /** Video bit hızı (bit/sn): standart ≈ piksel başına 0,1 bit; yüksek 2 katı. */
    static int bitHizi(int en, int boy, int fps, boolean yuksek) {
        double b = (double) en * boy * fps * (yuksek ? 0.2 : 0.1);
        return (int) Math.max(1_000_000, Math.min(40_000_000, b));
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
        Transformer.Builder tb = new Transformer.Builder(this);
        if (proje.yuksekKalite) {
            int[] b = proje.ciktiBoyutu();
            tb.setEncoderFactory(new DefaultEncoderFactory.Builder(this)
                    .setRequestedVideoEncoderSettings(new VideoEncoderSettings.Builder()
                            .setBitrate(bitHizi(b[0], b[1], proje.kareHizi > 0 ? proje.kareHizi : 30, true)).build())
                    .build());
        }
        t[0] = tb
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
                .setMessage(ayrinti + "\n\nKaliteyi düşürmeyi ya da müziği/efekti kaldırmayı deneyebilirsin."
                        + (Disari.katmanliMi(proje) ? " Bulanık arka plan ya da üst video varsa onları kaldırmayı da dene." : ""))
                .setPositiveButton("Tamam", null)
                .show();
    }

    // ------------------------------------------------------------ yardımcılar

    /** 0:03.2 biçiminde (onda bir saniye). */
    static String sureOndalik(long ms) {
        long m = Math.max(0, ms);
        return String.format(Locale.US, "%d:%02d.%d", m / 60000, (m / 1000) % 60, (m / 100) % 10);
    }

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

    /** Hap düğmesinin seçili görünümünü değiştirir. */
    private void hapSecili(Button b, boolean birincil) {
        b.setTextColor(birincil ? Color.WHITE : 0xFFDCE6FF);
        b.setBackground(yuvarlak(birincil ? MAVI : KART2, dp(20), birincil ? 0 : CIZGI));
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
