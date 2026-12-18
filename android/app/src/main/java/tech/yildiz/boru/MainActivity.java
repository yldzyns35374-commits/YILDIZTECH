package tech.yildiz.boru;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.NotificationManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentValues;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.pdf.PdfRenderer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.RecognizerIntent;
import android.text.InputType;
import android.util.Base64;
import android.util.Log;
import android.view.Gravity;
import android.view.Menu;
import android.view.MenuItem;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.HttpAuthHandler;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.PopupMenu;
import android.widget.TextView;
import android.widget.Toast;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;

import com.chaquo.python.Python;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * BÖRÜ'yü telefonda çalıştırır: Python çekirdeği (Chaquopy) yerel bir web
 * sunucusu açar, bu ekran da onun arayüzünü gösterir. Termux gerekmez.
 */
public class MainActivity extends Activity {
    private static final String TAG = "BORU";
    private static final int REQ_VOICE = 41;
    private static final int REQ_BILDIRIM = 42;
    private static final int REQ_DOSYA = 43;
    private static final int REQ_KAMERA = 44;
    private static final String TAILSCALE_PAKETI = "com.tailscale.ipn";
    /** Google Play sürümü: sunucu modu ve cihaz eşleştirme menüleri yok. */
    static final boolean PLAY = "play".equals(BuildConfig.DAGITIM);
    static final String VIDEO_PAKETI = "tech.yildiz.boru.video";
    static final String VIDEO_EYLEMI = "tech.yildiz.boru.video.DUZENLE";
    private static final String KARSILAMA = "karsilama_v1";

    private SharedPreferences prefs;
    /** Proje geliştiricide en son indirilen APK (İndirilenler'deki kaydı) ve kurulum bekliyor mu. */
    private volatile Uri sonApk;
    private boolean kurulumBekliyor;
    private WebView web;
    private TextToSpeech tts;
    private boolean ttsHazir = false;
    private String ttsBekleyen = null;
    private TextView status;
    private String baseUrl;
    private String user;
    private String pass;
    private View menuCapasi;
    /** 📎 ile açılan dosya seçicinin sonucu bekleyen geri çağrısı. */
    private ValueCallback<Uri[]> dosyaGeriCagrisi;
    /** 📥 Paylaşılan içerik ya da kısayol eylemi: sayfa hazır olunca JS bunu çeker. */
    private volatile String paylasilan;
    private boolean sayfaHazir;
    private boolean kisayolKamera;
    private FrameLayout kok;
    private float ttsHizi = 1f;
    /** 🖨️ Yazdırılan sohbetin görünmez WebView'u (yazdırma bitene kadar tutulur). */
    private WebView yazdirWeb;
    private Kilit kilit;
    private boolean kilitli;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = BoruCekirdek.prefs(this);
        kilit = new Kilit(this, prefs);
        ensureCredentials();

        FrameLayout root = new FrameLayout(this);
        kok = root;
        root.setBackgroundColor(Color.parseColor("#060C1F"));
        web = new WebView(this);
        web.setVisibility(View.INVISIBLE);
        status = new TextView(this);
        status.setText(R.string.loading);
        status.setTextColor(Color.WHITE);
        status.setTextSize(18);
        status.setGravity(Gravity.CENTER);
        status.setPadding(48, 48, 48, 48);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        root.addView(status, new FrameLayout.LayoutParams(-1, -1));
        // Web başlığındaki ⋮ "Uygulama ayarları" menüsü sağ üstten açılır
        menuCapasi = new View(this);
        root.addView(menuCapasi, new FrameLayout.LayoutParams(1, 1, Gravity.TOP | Gravity.END));
        applyInsets(root);
        setContentView(root);

        setupWebView();
        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        }
        geriTusunuBagla();
        startBoru();
        if (savedInstanceState == null) gelenIntent(getIntent());
        // Sunucu modu açık bırakıldıysa (ör. sistem servisi kapattıysa) yeniden başlat
        if (!PLAY && prefs.getBoolean(BoruCekirdek.SUNUCU_MODU, false)) SunucuServisi.baslat(this);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        gelenIntent(intent);
    }

    /** "Paylaş → BÖRÜ" ve uygulama simgesine basılı tutunca çıkan kısayollar. */
    private void gelenIntent(Intent i) {
        if (i == null) return;
        Uri veri = i.getData();
        if (veri != null && "boru".equals(veri.getScheme())) {
            String eylem = veri.getSchemeSpecificPart();
            if ("kamera".equals(eylem)) {
                kisayolKamera = true;
                if (!kameraAc()) kisayolKamera = false;
            } else if ("yeni".equals(eylem) || "sesli".equals(eylem)) {
                paylasilaniKoy("{\"tur\":\"eylem\",\"eylem\":\"" + eylem + "\"}");
            } else if (eylem != null && eylem.matches("sohbet/\\d{1,9}")) {  // görev bildirimi
                paylasilaniKoy("{\"tur\":\"eylem\",\"eylem\":\"sohbet\",\"sohbet\":"
                        + eylem.substring(7) + "}");
            }
            return;
        }
        if (!GelenPaylasim.paylasimMi(i)) return;
        Toast.makeText(this, R.string.paylasim_aliniyor, Toast.LENGTH_SHORT).show();
        new Thread(() -> {
            String j = GelenPaylasim.coz(this, i);
            runOnUiThread(() -> {
                if (j == null) Toast.makeText(this, R.string.paylasim_bos, Toast.LENGTH_LONG).show();
                else paylasilaniKoy(j);
            });
        }, "boru-paylasim").start();
    }

    private void paylasilaniKoy(String json) {
        paylasilan = json;
        if (sayfaHazir) web.evaluateJavascript("window.__boruPaylasilanVar&&window.__boruPaylasilanVar()", null);
    }

    // ------------------------------------------------------------ başlatma

    private void ensureCredentials() {
        String[] k = BoruCekirdek.kimlik(this);
        user = k[0];
        pass = k[1];
    }

    private void startBoru() {
        new Thread(() -> {
            try {
                int port = BoruCekirdek.baslat(this);
                baseUrl = "http://127.0.0.1:" + port + "/";
                runOnUiThread(() -> {
                    if (web.getUrl() == null || !web.getUrl().startsWith(baseUrl)) {
                        web.loadUrl(baseUrl);
                    } else {
                        showWeb();
                    }
                    karsilamaGoster();
                });
            } catch (Throwable t) {
                Log.e(TAG, "Başlatma hatası", t);
                runOnUiThread(() -> status.setText(getString(R.string.start_error, String.valueOf(t))));
            }
        }, "boru-start").start();
    }

    // ------------------------------------------------------------ WebView

    @SuppressWarnings("SetJavaScriptEnabled")
    private void setupWebView() {
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.addJavascriptInterface(new VoiceBridge(), "BoruAndroid");
        // alert()/confirm() pencereleri için gerekli (yoksa confirm() sessizce false döner).
        // 📎 Fotoğraf/video ekle: <input type=file> WebView'da ancak bu seçiciyle açılır.
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> geri,
                                             FileChooserParams params) {
                if (dosyaGeriCagrisi != null) dosyaGeriCagrisi.onReceiveValue(null);
                dosyaGeriCagrisi = geri;
                if (params.isCaptureEnabled() && kameraAc()) return true;
                try {
                    Intent secici = params.createIntent();
                    if (params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                        secici.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    }
                    startActivityForResult(secici, REQ_DOSYA);
                } catch (ActivityNotFoundException e) {
                    dosyaGeriCagrisi = null;
                    Toast.makeText(MainActivity.this, R.string.no_picker, Toast.LENGTH_LONG).show();
                    return false;
                }
                return true;
            }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onReceivedHttpAuthRequest(WebView view, HttpAuthHandler handler, String host, String realm) {
                if ("127.0.0.1".equals(host)) {
                    handler.proceed(user, pass);
                } else {
                    handler.cancel();
                }
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if ("127.0.0.1".equals(uri.getHost())) return false;
                // Kaynak bağlantıları (ör. Vikipedi) tarayıcıda açılır
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (ActivityNotFoundException ignored) {
                }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                view.evaluateJavascript(VOICE_SHIM, null);
                showWeb();
                sayfaHazir = true;
                if (paylasilan != null) {
                    view.evaluateJavascript("window.__boruPaylasilanVar&&window.__boruPaylasilanVar()", null);
                }
            }
        });
    }

    private void sohbetiYazdir(String baslik, String html) {
        WebView w = new WebView(this);
        w.getSettings().setJavaScriptEnabled(false);
        w.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                android.print.PrintManager pm = (android.print.PrintManager) getSystemService(PRINT_SERVICE);
                String is = "BÖRÜ - " + (baslik == null ? "sohbet" : baslik);
                if (pm != null) {
                    pm.print(is, view.createPrintDocumentAdapter(is), new android.print.PrintAttributes.Builder().build());
                }
            }
        });
        yazdirWeb = w;
        w.loadDataWithBaseURL(null, html, "text/html", "UTF-8", null);
    }

    private void temaUygula(boolean acik) {
        kok.setBackgroundColor(Color.parseColor(acik ? "#F4F7FC" : "#060C1F"));
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && getWindow().getInsetsController() != null) {
            int bayrak = android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                    | android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            getWindow().getInsetsController().setSystemBarsAppearance(acik ? bayrak : 0, bayrak);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (!kilitli && kilit.kilitlenmeli()) kilitle();
        if (kurulumBekliyor && kurulumIzniVar()) {
            kurulumBekliyor = false;  // "bilinmeyen uygulamalar" izni verilip geri dönüldü
            apkKurulumunuAc();
        }
    }

    // ------------------------------------------------------------ 📲 APK kurulumu (tam sürüm)

    static final String APK_MIME = "application/vnd.android.package-archive";

    private boolean tamSurum() {
        return "tam".equals(BuildConfig.DAGITIM);
    }

    private boolean kurulumIzniVar() {
        return getPackageManager().canRequestPackageInstalls();
    }

    /** İndirilen APK için Android'in kurulum ekranını açar; izin yoksa önce izin ekranına gider. */
    void apkKurulumunuAc() {
        Uri uri = sonApk;
        if (!tamSurum() || uri == null) return;
        if (!kurulumIzniVar()) {
            kurulumBekliyor = true;
            Toast.makeText(this, R.string.apk_izin, Toast.LENGTH_LONG).show();
            try {
                startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.parse("package:" + getPackageName())));
            } catch (Exception e) {
                kurulumBekliyor = false;
                Log.w(TAG, "Bilinmeyen uygulama izni ekranı açılamadı", e);
            }
            return;
        }
        Intent kur = new Intent(Intent.ACTION_VIEW)
                .setDataAndType(uri, APK_MIME)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            startActivity(kur);
        } catch (Exception e) {
            Log.w(TAG, "Kurulum ekranı açılamadı", e);
            Toast.makeText(this, R.string.apk_acilamadi, Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onStop() {
        super.onStop();
        kilit.arkaPlanaGecti();
    }

    /** 🔒 Sohbetleri gizler; dokununca telefonun kilidiyle açılır. */
    private void kilitle() {
        kilitli = true;
        web.setVisibility(View.INVISIBLE);
        status.setText(R.string.kilit_ekran);
        status.setVisibility(View.VISIBLE);
        status.setOnClickListener(v -> kilit.dogrula(this::kilidiAc));
        kilit.dogrula(this::kilidiAc);
    }

    private void kilidiAc() {
        kilitli = false;
        kilit.acildi();
        status.setOnClickListener(null);
        if (baseUrl != null) showWeb(); else status.setText(R.string.loading);
    }

    private void showWeb() {
        if (kilitli) return;
        status.setVisibility(View.GONE);
        web.setVisibility(View.VISIBLE);
    }

    /**
     * Klavye ve gezinme çubuğu boşluğunu yalnızca biz ayarlarız. Android'in
     * kendi yeniden boyutlandırması da açık kalırsa alan iki kez küçülür ve
     * yazma alanı ile klavye arasında boşluk kalır. Android 15 bunu zaten
     * böyle yapar; 11-14 aynı davranışa getirilir.
     */
    private void applyInsets(View root) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return;  // 8-10: adjustResize yeterli
        getWindow().setDecorFitsSystemWindows(false);
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            android.graphics.Insets i = insets.getInsets(
                    WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
            // Üst: durum çubuğu kadar boşluk (arkası başlık rengiyle aynı lacivert)
            v.setPadding(i.left, i.top, i.right, i.bottom);
            // Tüket: WebView klavye boşluğunu bir kez daha düşmesin (yoksa araya beyaz şerit girer)
            return WindowInsets.CONSUMED;
        });
    }

    // ------------------------------------------------------------ ses

    /**
     * WebView tarayıcının konuşma tanıma API'sini desteklemez. Bu küçük köprü,
     * arayüzdeki 🎤 düğmesinin kullandığı SpeechRecognition'ı Android'in kendi
     * konuşma tanıma ekranına bağlar; web arayüzünde değişiklik gerekmez.
     */
    private static final String VOICE_SHIM =
            "(function(){if(window.__boruVoice)return;window.__boruVoice=true;"
            + "function R(){this.lang='tr-TR';this.onresult=null;this.onerror=null;}"
            + "R.prototype.start=function(){window.__boruRec=this;BoruAndroid.startVoice(this.lang||'tr-TR');};"
            + "R.prototype.stop=function(){};R.prototype.abort=function(){};"
            + "window.SpeechRecognition=R;window.webkitSpeechRecognition=R;"
            + "window.__boruVoiceResult=function(t){var r=window.__boruRec;"
            + "if(r&&r.onresult)r.onresult({results:[[{transcript:t,confidence:1}]]});};"
            + "window.__boruVoiceError=function(e){var r=window.__boruRec;"
            + "if(r&&r.onerror)r.onerror({error:e});};})();";

    /** Metni Türkçe sesli okur; uzun metin cümle sınırlarında parçalanır. */
    private void sesliOku(String metin) {
        if (tts == null) {
            ttsBekleyen = metin;
            tts = new TextToSpeech(this, durum -> runOnUiThread(() -> {
                if (durum != TextToSpeech.SUCCESS) {
                    Toast.makeText(this, R.string.no_tts, Toast.LENGTH_LONG).show();
                    sesBitti();
                    return;
                }
                int dil = tts.setLanguage(new Locale("tr", "TR"));
                if (dil == TextToSpeech.LANG_MISSING_DATA || dil == TextToSpeech.LANG_NOT_SUPPORTED) {
                    Toast.makeText(this, R.string.no_tts_tr, Toast.LENGTH_LONG).show();
                }
                tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                    @Override public void onStart(String id) { }
                    @Override public void onDone(String id) { if ("boru-son".equals(id)) sesBitti(); }
                    @Override public void onError(String id) { sesBitti(); }
                    @Override public void onStop(String id, boolean kesildi) { sesBitti(); }
                });
                ttsHazir = true;
                if (ttsBekleyen != null) { String b = ttsBekleyen; ttsBekleyen = null; sesliOku(b); }
            }));
            return;
        }
        if (!ttsHazir) { ttsBekleyen = metin; return; }
        tts.setSpeechRate(ttsHizi);
        int sinir = Math.min(3500, TextToSpeech.getMaxSpeechInputLength() - 100);
        List<String> parcalar = new ArrayList<>();
        String kalan = metin;
        while (kalan.length() > sinir) {
            int kes = Math.max(kalan.lastIndexOf(". ", sinir), kalan.lastIndexOf(' ', sinir));
            if (kes < sinir / 2) kes = sinir;
            parcalar.add(kalan.substring(0, kes + 1));
            kalan = kalan.substring(kes + 1);
        }
        parcalar.add(kalan);
        for (int i = 0; i < parcalar.size(); i++) {
            String id = i == parcalar.size() - 1 ? "boru-son" : "boru-" + i;
            tts.speak(parcalar.get(i), i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, null, id);
        }
    }

    private void sesBitti() {
        runOnUiThread(() -> {
            if (web != null) web.evaluateJavascript("window.__boruSesBitti&&window.__boruSesBitti()", null);
        });
    }

    /** Üretilen resmi galeriye (Resimler/BÖRÜ) kaydeder. İzin gerekmez (Android 10+). */
    private void resmiGaleriyeKaydet(String veriUrl) {
        if (Build.VERSION.SDK_INT < 29) {
            Toast.makeText(this, R.string.resim_eski_android, Toast.LENGTH_LONG).show();
            return;
        }
        try {
            int virgul = veriUrl.indexOf(',');
            if (!veriUrl.startsWith("data:image/") || virgul < 0) return;
            String tur = veriUrl.substring(5, veriUrl.indexOf(';'));
            byte[] bayt = Base64.decode(veriUrl.substring(virgul + 1), Base64.DEFAULT);
            String uzanti = tur.endsWith("png") ? "png" : tur.endsWith("webp") ? "webp" : "jpg";
            ContentValues cv = new ContentValues();
            cv.put(MediaStore.Images.Media.DISPLAY_NAME, "boru-" + System.currentTimeMillis() + "." + uzanti);
            cv.put(MediaStore.Images.Media.MIME_TYPE, tur);
            cv.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/BORU");
            Uri uri = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cv);
            if (uri == null) throw new IllegalStateException("MediaStore");
            try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                if (out == null) throw new IllegalStateException("akış yok");
                out.write(bayt);
            }
            Toast.makeText(this, R.string.resim_kaydedildi, Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            Log.w("BORU", "Resim kaydedilemedi", e);
            Toast.makeText(this, R.string.resim_kaydedilemedi, Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onDestroy() {
        if (tts != null) { tts.stop(); tts.shutdown(); tts = null; }
        super.onDestroy();
    }

    private class VoiceBridge {
        /** Cevabı Türkçe sesli okur (telefonun kendi metin okuma motoru). */
        @JavascriptInterface
        public void konus(String metin) {
            if (metin == null || metin.trim().isEmpty()) return;
            runOnUiThread(() -> sesliOku(metin));
        }

        @JavascriptInterface
        public void sus() {
            runOnUiThread(() -> { if (tts != null) tts.stop(); ttsBekleyen = null; });
        }

        /**
         * Resim olarak kaydedilmiş PDF'in ilk 10 sayfasını JPEG'e çevirir (Android PdfRenderer).
         * Dönüş: JSON dizi, her biri data:image/jpeg;base64 adresi. Sayfalar sonra görsel
         * modelle okunur (OCR). Geçici dosya hemen silinir.
         */
        @JavascriptInterface
        public String pdfSayfalari(String b64) {
            JSONArray sonuc = new JSONArray();
            File gecici = null;
            try {
                byte[] bayt = Base64.decode(b64, Base64.DEFAULT);
                gecici = File.createTempFile("boru-pdf", ".pdf", getCacheDir());
                try (FileOutputStream out = new FileOutputStream(gecici)) { out.write(bayt); }
                try (ParcelFileDescriptor fd = ParcelFileDescriptor.open(gecici, ParcelFileDescriptor.MODE_READ_ONLY);
                     PdfRenderer pdf = new PdfRenderer(fd)) {
                    int adet = Math.min(10, pdf.getPageCount());
                    for (int i = 0; i < adet; i++) {
                        try (PdfRenderer.Page sayfa = pdf.openPage(i)) {
                            float olcek = 1400f / Math.max(sayfa.getWidth(), sayfa.getHeight());
                            int g = Math.max(1, Math.round(sayfa.getWidth() * olcek));
                            int y = Math.max(1, Math.round(sayfa.getHeight() * olcek));
                            Bitmap bmp = Bitmap.createBitmap(g, y, Bitmap.Config.ARGB_8888);
                            bmp.eraseColor(Color.WHITE);
                            sayfa.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
                            ByteArrayOutputStream jpeg = new ByteArrayOutputStream();
                            bmp.compress(Bitmap.CompressFormat.JPEG, 82, jpeg);
                            bmp.recycle();
                            sonuc.put("data:image/jpeg;base64," + Base64.encodeToString(jpeg.toByteArray(), Base64.NO_WRAP));
                        }
                    }
                }
            } catch (Exception e) {
                Log.w("BORU", "PDF sayfaları çizilemedi", e);
            } finally {
                if (gecici != null) //noinspection ResultOfMethodCallIgnored
                    gecici.delete();
            }
            return sonuc.toString();
        }

        /** Sohbette kurulan hatırlatıcı: alarm kurulur, gerekirse bildirim izni istenir. */
        @JavascriptInterface
        public void hatirlat(int id, double zamanMs, String metin) {
            Hatirlatici.kur(MainActivity.this, id, (long) zamanMs, metin == null ? "" : metin);
            runOnUiThread(MainActivity.this::bildirimIzniIste);
        }

        @JavascriptInterface
        public void hatirlaticiIptal(int id) {
            Hatirlatici.iptal(MainActivity.this, id);
        }

        /** Açılışta sunucudaki bekleyen hatırlatıcılarla eşitler (JSON dizi). */
        @JavascriptInterface
        public void hatirlaticilariEsitle(String json) {
            Hatirlatici.esitle(MainActivity.this, json);
        }

        /** 🔁 Zamanlanmış görevin sonraki alarmı (gerekirse bildirim izni istenir). */
        @JavascriptInterface
        public void gorevKur(int id, double zamanMs) {
            Gorev.kur(MainActivity.this, id, (long) zamanMs);
            runOnUiThread(MainActivity.this::bildirimIzniIste);
        }

        @JavascriptInterface
        public void gorevIptal(int id) {
            Gorev.iptal(MainActivity.this, id);
        }

        /** Açılışta sunucudaki etkin görevlerle eşitler (JSON dizi: id, zaman_ms). */
        @JavascriptInterface
        public void gorevleriEsitle(String json) {
            Gorev.esitle(MainActivity.this, json);
        }

        /** Sohbeti (Markdown metin) telefonun paylaş menüsüyle gönderir. */
        @JavascriptInterface
        public void paylas(String baslik, String metin) {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType("text/plain");
                i.putExtra(Intent.EXTRA_SUBJECT, baslik == null ? "BÖRÜ sohbeti" : baslik);
                i.putExtra(Intent.EXTRA_TEXT, metin == null ? "" : metin);
                try {
                    startActivity(Intent.createChooser(i, getString(R.string.paylas_baslik)));
                } catch (ActivityNotFoundException e) {
                    Toast.makeText(MainActivity.this, R.string.paylas_yok, Toast.LENGTH_LONG).show();
                }
            });
        }

        /** Sohbetteki rehberden: resim anahtarı penceresini açar. */
        @JavascriptInterface
        public void resimAnahtari() {
            runOnUiThread(() -> anahtarSor("resim_key", R.string.resim_key_title,
                    R.string.resim_key_message, "sk_…", "set_resim_anahtari"));
        }

        /** Proje geliştirici: APK derlemek için GitHub anahtarı penceresi. */
        @JavascriptInterface
        public void githubAnahtari() {
            runOnUiThread(() -> anahtarSor("github_key", R.string.github_key_title,
                    R.string.github_key_message, "ghp_…", "set_github_anahtari"));
        }

        @JavascriptInterface
        public boolean githubAnahtariVar() {
            return !prefs.getString("github_key", "").isEmpty();
        }

        /** Tam sürümde, az önce indirilen APK kurulabilir mi (Android 10+). */
        @JavascriptInterface
        public boolean apkKurulabilir() {
            return tamSurum() && sonApk != null;
        }

        /** 📲 İndirilen APK'nın kurulum ekranını açar (gerekirse önce izin ister). */
        @JavascriptInterface
        public void apkKur() {
            runOnUiThread(MainActivity.this::apkKurulumunuAc);
        }

        /** İkili dosyayı (zip, APK) İndirilenler klasörüne kaydeder; veri base64. */
        @JavascriptInterface
        public String dosyaKaydetB64(String ad, String mime, String b64) {
            byte[] bayt;
            try {
                bayt = android.util.Base64.decode(b64 == null ? "" : b64, android.util.Base64.DEFAULT);
            } catch (IllegalArgumentException e) {
                return "hata:bozuk veri";
            }
            return ikiliKaydet(ad, mime, bayt);
        }

        @JavascriptInterface
        public boolean resimAnahtariVar() {
            return !prefs.getString("resim_key", "").isEmpty();
        }

        @JavascriptInterface
        public void resimKaydet(String veriUrl) {
            if (veriUrl == null || veriUrl.length() > 16 * 1024 * 1024) return;
            runOnUiThread(() -> resmiGaleriyeKaydet(veriUrl));
        }

        /** Cevap ya da kod bloğunu panoya kopyalar (WebView'da navigator.clipboard güvenilir değil). */
        @JavascriptInterface
        public void kopyala(String metin) {
            runOnUiThread(() -> {
                ClipboardManager pano = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                if (pano == null) return;
                pano.setPrimaryClip(ClipData.newPlainText("BÖRÜ", metin == null ? "" : metin));
                if (Build.VERSION.SDK_INT < 33) {
                    Toast.makeText(MainActivity.this, R.string.kopyalandi, Toast.LENGTH_SHORT).show();
                }
            });
        }

        /** Web başlığındaki ⋮ menüsünden: Android ayarları (sunucu modu, Groq, sürüm). */
        /** 🎨 Açık/koyu tema: durum çubuğu boşluğunun rengi ve simgeleri. */
        @JavascriptInterface
        public void tema(boolean acik) {
            runOnUiThread(() -> temaUygula(acik));
        }

        /**
         * 💾 Metin dosyasını İndirilenler klasörüne kaydeder (Android 10+: izin gerekmez).
         * Dönüş: "kaydedildi", eski Android'de kaydedilen yol, ya da "hata:..." .
         */
        @JavascriptInterface
        public String dosyaKaydet(String ad, String mime, String icerik) {
            byte[] bayt = (icerik == null ? "" : icerik).getBytes(java.nio.charset.StandardCharsets.UTF_8);
            return ikiliKaydet(ad == null ? "boru.json" : ad, mime, bayt);
        }

        /** 🖨️ Sohbeti yazdırma ekranında açar ("PDF olarak kaydet" seçilebilir). */
        @JavascriptInterface
        public void yazdir(String baslik, String html) {
            runOnUiThread(() -> sohbetiYazdir(baslik, html));
        }

        /** 🔒 Uygulama kilidi: "acik" / "kapali" / "yok" (telefonda ekran kilidi yok). */
        @JavascriptInterface
        public String kilitDurumu() {
            if (!kilit.telefonKilitli()) return "yok";
            return kilit.acikMi() ? "acik" : "kapali";
        }

        @JavascriptInterface
        public String kilitAyarla(boolean acik) {
            return kilit.ayarla(acik);
        }

        /** 🔊 Okuma hızı (0.5–2). */
        @JavascriptInterface
        public void konusmaHizi(float hiz) {
            if (hiz >= 0.5f && hiz <= 2f) ttsHizi = hiz;
        }

        /** 📥 Bekleyen paylaşılan içerik (JSON) ya da boş; bir kez verilir. */
        @JavascriptInterface
        public String paylasilanAl() {
            String j = paylasilan;
            paylasilan = null;
            return j == null ? "" : j;
        }

        /** 🎬 BÖRÜ Video'yu (ayrı uygulama) sözle verilen ayarlarla açar. */
        @JavascriptInterface
        public void videoDuzenle(String ayarJson) {
            runOnUiThread(() -> {
                Intent i = new Intent(VIDEO_EYLEMI).setPackage(VIDEO_PAKETI);
                i.putExtra("ayar", ayarJson == null ? "{}" : ayarJson);
                try {
                    startActivity(i);
                } catch (ActivityNotFoundException e) {
                    new AlertDialog.Builder(MainActivity.this)
                            .setTitle("BÖRÜ Video kurulu değil")
                            .setMessage("Video düzenlemek için BÖRÜ Video uygulamasını kur "
                                    + "(BORU-Video APK dosyası), sonra tekrar dene.")
                            .setPositiveButton("Tamam", null)
                            .show();
                }
            });
        }

        /** 🩺 Sistem kontrolü: telefon tarafı durum (JSON). Kişisel veri içermez. */
        @JavascriptInterface
        public String sistemDurumu() {
            JSONObject j = new JSONObject();
            try {
                NotificationManager nm = getSystemService(NotificationManager.class);
                PowerManager pm = getSystemService(PowerManager.class);
                j.put("surum", BuildConfig.VERSION_NAME);
                j.put("surum_kodu", BuildConfig.VERSION_CODE);
                j.put("dagitim", BuildConfig.DAGITIM);
                j.put("android", Build.VERSION.RELEASE);
                j.put("api", Build.VERSION.SDK_INT);
                j.put("bildirim", nm != null && nm.areNotificationsEnabled());
                j.put("pil", pm != null && pm.isIgnoringBatteryOptimizations(getPackageName()));
            } catch (Exception e) {
                Log.w("BORU", "sistemDurumu", e);
            }
            return j.toString();
        }

        /** Bildirim izni: sorulabiliyorsa sorar, yoksa uygulamanın bildirim ayarını açar. */
        @JavascriptInterface
        public void bildirimIzni() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= 33
                        && checkSelfPermission("android.permission.POST_NOTIFICATIONS")
                        != PackageManager.PERMISSION_GRANTED
                        && shouldShowRequestPermissionRationale("android.permission.POST_NOTIFICATIONS")) {
                    bildirimIzniIste();
                    return;
                }
                try {
                    startActivity(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                            .putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
                } catch (ActivityNotFoundException e) {
                    bildirimIzniIste();
                }
            });
        }

        /** Pil tasarrufu: tam sürümde istisna ister, Play sürümünde pil ayarları listesini açar. */
        @JavascriptInterface
        public void pilAyari() {
            runOnUiThread(() -> {
                if (!PLAY) {
                    pilKisitlamasiniKaldir();
                    return;
                }
                try {
                    startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
                } catch (ActivityNotFoundException e) {
                    Toast.makeText(MainActivity.this, "Pil ayarları açılamadı", Toast.LENGTH_SHORT).show();
                }
            });
        }

        @JavascriptInterface
        public void menu() {
            runOnUiThread(MainActivity.this::ayarMenusunuGoster);
        }

        @JavascriptInterface
        public void startVoice(String lang) {
            new Handler(Looper.getMainLooper()).post(() -> {
                Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang == null ? "tr-TR" : lang);
                i.putExtra(RecognizerIntent.EXTRA_PROMPT, "BÖRÜ dinliyor…");
                try {
                    startActivityForResult(i, REQ_VOICE);
                } catch (ActivityNotFoundException e) {
                    Toast.makeText(MainActivity.this, R.string.no_voice, Toast.LENGTH_LONG).show();
                }
            });
        }
    }

    /** 📸 Kamera uygulamasını açar; fotoğraf önbellekteki tek geçici dosyaya yazılır. */
    @SuppressWarnings("deprecation")
    private boolean kameraAc() {
        //noinspection ResultOfMethodCallIgnored
        KameraSaglayici.dosya(this).delete();
        Uri hedef = KameraSaglayici.adres(this);
        Intent kamera = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        kamera.putExtra(MediaStore.EXTRA_OUTPUT, hedef);
        kamera.setClipData(ClipData.newRawUri("", hedef));
        kamera.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivityForResult(kamera, REQ_KAMERA);
            return true;
        } catch (ActivityNotFoundException | SecurityException e) {
            return false;  // kamera uygulaması yok: normal dosya seçici açılır
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        kilit.sonucDondu();
        if (requestCode == Kilit.REQ_KILIT) {
            if (resultCode == RESULT_OK) kilidiAc();
            return;
        }
        if (requestCode == REQ_KAMERA) {
            if (kisayolKamera) {
                kisayolKamera = false;
                File f = KameraSaglayici.dosya(this);
                if (resultCode == RESULT_OK && f.length() > 0) {
                    new Thread(() -> {
                        String j = GelenPaylasim.fotograf(f);
                        if (j != null) runOnUiThread(() -> paylasilaniKoy(j));
                    }, "boru-kamera").start();
                }
                return;
            }
            if (dosyaGeriCagrisi != null) {
                File f = KameraSaglayici.dosya(this);
                boolean cekildi = resultCode == RESULT_OK && f.length() > 0;
                dosyaGeriCagrisi.onReceiveValue(cekildi ? new Uri[]{KameraSaglayici.adres(this)} : null);
                dosyaGeriCagrisi = null;
            }
            return;
        }
        if (requestCode == REQ_DOSYA) {
            if (dosyaGeriCagrisi != null) {
                Uri[] secilen = null;
                ClipData coklu = data == null ? null : data.getClipData();
                if (resultCode == RESULT_OK && coklu != null && coklu.getItemCount() > 0) {
                    secilen = new Uri[coklu.getItemCount()];
                    for (int i = 0; i < secilen.length; i++) secilen[i] = coklu.getItemAt(i).getUri();
                } else {
                    secilen = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
                }
                dosyaGeriCagrisi.onReceiveValue(secilen);
                dosyaGeriCagrisi = null;
            }
            return;
        }
        if (requestCode != REQ_VOICE) return;
        ArrayList<String> res = data == null ? null
                : data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if (resultCode == RESULT_OK && res != null && !res.isEmpty()) {
            web.evaluateJavascript("window.__boruVoiceResult(" + JSONObject.quote(res.get(0)) + ")", null);
        } else {
            // Vazgeçildi ya da duyulmadı: sesli sohbet modu kapanabilsin
            web.evaluateJavascript("window.__boruVoiceError&&window.__boruVoiceError('iptal')", null);
        }
    }

    // ------------------------------------------------------------ menü

    @Override
    public boolean onCreateOptionsMenu(Menu menu) {
        getMenuInflater().inflate(R.menu.main, menu);
        try {
            String v = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            menu.add(Menu.NONE, Menu.NONE, 100, "Sürüm " + v).setEnabled(false);
        } catch (PackageManager.NameNotFoundException ignored) {
        }
        return true;
    }

    private void ayarMenusunuGoster() {
        PopupMenu p = new PopupMenu(this, menuCapasi, Gravity.END);
        onCreateOptionsMenu(p.getMenu());
        onPrepareOptionsMenu(p.getMenu());
        p.setOnMenuItemClickListener(this::onOptionsItemSelected);
        p.show();
    }

    @Override
    public boolean onPrepareOptionsMenu(Menu menu) {
        MenuItem m = menu.findItem(R.id.menu_server);
        if (m != null) m.setChecked(prefs.getBoolean(BoruCekirdek.SUNUCU_MODU, false));
        if (PLAY) {
            menu.removeItem(R.id.menu_server);
            menu.removeItem(R.id.menu_devices);
        }
        return super.onPrepareOptionsMenu(menu);
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        int id = item.getItemId();
        if (id == R.id.menu_server) {
            if (prefs.getBoolean(BoruCekirdek.SUNUCU_MODU, false)) {
                sunucuyuKapat();
            } else {
                sunucuyuAc();
            }
            return true;
        }
        if (id == R.id.menu_reload) {
            if (baseUrl != null) web.loadUrl(baseUrl);
            return true;
        } else if (id == R.id.menu_devices) {
            // Cihaz eşleştirme ve iptal: sunucudaki /cihazlar sayfası (sahip girişiyle)
            if (baseUrl != null) web.loadUrl(baseUrl + "cihazlar");
            return true;
        } else if (id == R.id.menu_key) {
            askGroqKey();
            return true;
        } else if (id == R.id.menu_resim_key) {
            anahtarSor("resim_key", R.string.resim_key_title, R.string.resim_key_message,
                    "sk_…", "set_resim_anahtari");
            return true;
        } else if (id == R.id.menu_github_key) {
            anahtarSor("github_key", R.string.github_key_title, R.string.github_key_message,
                    "ghp_…", "set_github_anahtari");
            return true;
        } else if (id == R.id.menu_privacy) {
            if (baseUrl != null) web.loadUrl(baseUrl + "gizlilik");
            return true;
        }
        return super.onOptionsItemSelected(item);
    }

    // ------------------------------------------------------------ ilk açılış

    /** İlk açılışta: BÖRÜ ne yapar, veriler nerede durur, bulut anahtarı ve gizlilik. */
    private void karsilamaGoster() {
        if (prefs.getBoolean(KARSILAMA, false) || isFinishing()) return;
        new AlertDialog.Builder(this)
                .setTitle(R.string.welcome_title)
                .setMessage(R.string.welcome_message)
                .setCancelable(false)
                .setPositiveButton(R.string.welcome_start, (d, w) ->
                        prefs.edit().putBoolean(KARSILAMA, true).apply())
                .setNegativeButton(R.string.welcome_key, (d, w) -> {
                    prefs.edit().putBoolean(KARSILAMA, true).apply();
                    askGroqKey();
                })
                .setNeutralButton(R.string.menu_privacy, (d, w) -> {
                    // Okuduktan sonra geri tuşu sohbete döner; karşılama bir sonraki açılışta yeniden sorulur
                    if (baseUrl != null) web.loadUrl(baseUrl + "gizlilik");
                })
                .show();
    }

    /** Dosyayı İndirilenler'e yazar: "kaydedildi", dosya yolu ya da "hata:…". */
    String ikiliKaydet(String ad, String mime, byte[] bayt) {
        String guvenliAd = (ad == null || ad.isEmpty() ? "boru.bin" : ad).replaceAll("[^A-Za-z0-9._-]", "_");
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.MediaColumns.DISPLAY_NAME, guvenliAd);
                cv.put(MediaStore.MediaColumns.MIME_TYPE, mime == null ? "application/octet-stream" : mime);
                cv.put(MediaStore.MediaColumns.RELATIVE_PATH, android.os.Environment.DIRECTORY_DOWNLOADS);
                Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                if (uri == null) return "hata:kayıt yeri açılamadı";
                try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                    if (out == null) return "hata:dosya yazılamadı";
                    out.write(bayt);
                }
                if (APK_MIME.equals(mime)) sonApk = uri;
                return "kaydedildi";
            }
            File klasor = getExternalFilesDir(android.os.Environment.DIRECTORY_DOWNLOADS);
            if (klasor == null) return "hata:depolama yok";
            File f = new File(klasor, guvenliAd);
            try (FileOutputStream out = new FileOutputStream(f)) {
                out.write(bayt);
            }
            return f.getAbsolutePath();
        } catch (Exception e) {
            Log.w(TAG, "Dosya kaydedilemedi", e);
            return "hata:" + e.getMessage();
        }
    }

    private void askGroqKey() {
        anahtarSor("groq_key", R.string.key_title, R.string.key_message, "gsk_…", "set_groq_key");
    }

    /** Anahtar sorar, telefonda saklar ve çalışan çekirdeğe iletir (boş: kaldırır). */
    private void anahtarSor(String tercih, int baslik, int mesaj, String ipucu, String pyFonksiyon) {
        EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        input.setHint(ipucu);
        input.setText(prefs.getString(tercih, ""));
        FrameLayout box = new FrameLayout(this);
        box.setPadding(56, 16, 56, 0);
        box.addView(input);
        new AlertDialog.Builder(this)
                .setTitle(baslik)
                .setMessage(mesaj)
                .setView(box)
                .setPositiveButton(R.string.save, (d, w) -> {
                    String key = input.getText().toString().trim();
                    if (key.contains("…") || key.endsWith("...")) {
                        Toast.makeText(this, R.string.key_kesik, Toast.LENGTH_LONG).show();
                        return;
                    }
                    prefs.edit().putString(tercih, key).apply();
                    if (Python.isStarted()) {
                        Python.getInstance().getModule("boru_android").callAttr(pyFonksiyon, key);
                    }
                    int bilgi = key.isEmpty()
                            ? ("groq_key".equals(tercih) ? R.string.key_cleared
                                : "github_key".equals(tercih) ? R.string.github_key_cleared : R.string.resim_key_cleared)
                            : R.string.key_saved;
                    Toast.makeText(this, bilgi, Toast.LENGTH_SHORT).show();
                    if (web != null) {
                        web.evaluateJavascript("window.__boruAnahtarKaydedildi&&window.__boruAnahtarKaydedildi("
                                + JSONObject.quote(tercih) + "," + !key.isEmpty() + ")", null);
                    }
                })
                .setNegativeButton(R.string.cancel, null)
                .show();
    }

    private void bildirimIzniIste() {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS")
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_BILDIRIM);
        }
    }

    // ------------------------------------------------------------ sunucu modu

    /** Uzak erişimi Tailscale üzerinden açar. Tailscale yoksa nasıl kurulacağını söyler. */
    private void sunucuyuAc() {
        String ip = BoruCekirdek.tailscaleAdresi();
        if (ip == null) {
            new AlertDialog.Builder(this)
                    .setTitle(R.string.ts_missing_title)
                    .setMessage(R.string.ts_missing_message)
                    .setPositiveButton(R.string.ts_open, (d, w) -> tailscaleAc())
                    .setNegativeButton(R.string.cancel, null)
                    .show();
            return;
        }
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS")
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_BILDIRIM);
        }
        prefs.edit().putBoolean(BoruCekirdek.SUNUCU_MODU, true).apply();
        SunucuServisi.baslat(this);
        String adres = "http://" + ip + ":" + BoruCekirdek.SUNUCU_PORTU + "/c";
        AlertDialog.Builder b = new AlertDialog.Builder(this)
                .setTitle(R.string.server_on_title)
                .setMessage(getString(R.string.server_on_message, adres))
                .setPositiveButton(R.string.menu_devices, (d, w) -> {
                    if (baseUrl != null) web.loadUrl(baseUrl + "cihazlar");
                })
                .setNegativeButton(R.string.ok, null);
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        if (!pm.isIgnoringBatteryOptimizations(getPackageName())) {
            b.setNeutralButton(R.string.battery, (d, w) -> pilKisitlamasiniKaldir());
        }
        b.show();
    }

    private void sunucuyuKapat() {
        prefs.edit().putBoolean(BoruCekirdek.SUNUCU_MODU, false).apply();
        SunucuServisi.durdur(this);
        Toast.makeText(this, R.string.server_off, Toast.LENGTH_SHORT).show();
    }

    private void tailscaleAc() {
        Intent i = getPackageManager().getLaunchIntentForPackage(TAILSCALE_PAKETI);
        if (i == null) {
            i = new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + TAILSCALE_PAKETI));
        }
        try {
            startActivity(i);
        } catch (ActivityNotFoundException e) {
            startActivity(new Intent(Intent.ACTION_VIEW,
                    Uri.parse("https://play.google.com/store/apps/details?id=" + TAILSCALE_PAKETI)));
        }
    }

    /** Pil tasarrufu, telefon kilitliyken sunucuyu uyutmasın diye istisna ister. */
    @SuppressWarnings("BatteryLife")
    private void pilKisitlamasiniKaldir() {
        try {
            startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                    Uri.parse("package:" + getPackageName())));
        } catch (ActivityNotFoundException e) {
            startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
        }
    }

    // ------------------------------------------------------------ yaşam döngüsü

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        web.saveState(outState);
    }

    /**
     * Android 16 (API 36) hedefleyen uygulamalarda onBackPressed artık çağrılmaz:
     * geri tuşu OnBackInvokedCallback ile karşılanır. Eski sürümler onBackPressed kullanır.
     */
    private void geriTusunuBagla() {
        if (Build.VERSION.SDK_INT < 33) return;
        OnBackInvokedCallback geri = () -> {
            if (web.canGoBack()) {
                web.goBack();
            } else {
                finish();
            }
        };
        getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                OnBackInvokedDispatcher.PRIORITY_DEFAULT, geri);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
