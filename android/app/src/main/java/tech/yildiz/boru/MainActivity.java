package tech.yildiz.boru;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognizerIntent;
import android.text.InputType;
import android.util.Log;
import android.view.Gravity;
import android.view.Menu;
import android.view.MenuItem;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.HttpAuthHandler;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.List;

/**
 * BÖRÜ'yü telefonda çalıştırır: Python çekirdeği (Chaquopy) yerel bir web
 * sunucusu açar, bu ekran da onun arayüzünü gösterir. Termux gerekmez.
 */
public class MainActivity extends Activity {
    private static final String TAG = "BORU";
    private static final String PREFS = "boru";
    private static final String ASSET_ROOT = "boru";
    private static final int REQ_VOICE = 41;

    private SharedPreferences prefs;
    private WebView web;
    private TextView status;
    private String baseUrl;
    private String user;
    private String pass;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        ensureCredentials();

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#667EEA"));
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
        applyInsets(root);
        setContentView(root);

        setupWebView();
        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        }
        startBoru();
    }

    // ------------------------------------------------------------ başlatma

    /** Yerel sunucu için cihaza özgü rastgele şifre: diğer uygulamalar BÖRÜ'ye erişemez. */
    private void ensureCredentials() {
        user = prefs.getString("user", null);
        pass = prefs.getString("pass", null);
        if (user == null || pass == null) {
            byte[] b = new byte[24];
            new SecureRandom().nextBytes(b);
            StringBuilder sb = new StringBuilder();
            for (byte x : b) sb.append(String.format("%02x", x));
            user = "boru";
            pass = sb.toString();
            prefs.edit().putString("user", user).putString("pass", pass).apply();
        }
    }

    private void startBoru() {
        new Thread(() -> {
            try {
                File base = new File(getFilesDir(), ASSET_ROOT);
                installAssets(base);
                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(this));
                }
                PyObject mod = Python.getInstance().getModule("boru_android");
                int port = mod.callAttr("start", base.getAbsolutePath(), user, pass,
                        prefs.getString("groq_key", "")).toInt();
                baseUrl = "http://127.0.0.1:" + port + "/";
                runOnUiThread(() -> {
                    if (web.getUrl() == null || !web.getUrl().startsWith(baseUrl)) {
                        web.loadUrl(baseUrl);
                    } else {
                        showWeb();
                    }
                });
            } catch (Throwable t) {
                Log.e(TAG, "Başlatma hatası", t);
                runOnUiThread(() -> status.setText(getString(R.string.start_error, String.valueOf(t))));
            }
        }, "boru-start").start();
    }

    /**
     * BÖRÜ kodunu APK'dan yazılabilir klasöre kopyalar. Kod her güncellemede
     * yenilenir; database/ içindeki dosyalar yalnızca yoksa yazılır (hafıza korunur).
     */
    private void installAssets(File base) throws IOException, PackageManager.NameNotFoundException {
        long stamp = getPackageManager().getPackageInfo(getPackageName(), 0).lastUpdateTime;
        if (prefs.getLong("assets_stamp", -1) == stamp && new File(base, "server").isDirectory()) {
            return;
        }
        deleteRecursive(new File(base, "server"));
        for (String rel : readAssetList()) {
            File out = new File(base, rel);
            if (rel.startsWith("database/") && out.exists()) continue;
            File parent = out.getParentFile();
            if (parent != null && !parent.isDirectory() && !parent.mkdirs()) {
                throw new IOException("Klasör oluşturulamadı: " + parent);
            }
            try (InputStream in = getAssets().open(ASSET_ROOT + "/" + rel);
                 OutputStream os = new FileOutputStream(out)) {
                byte[] buf = new byte[16384];
                int n;
                while ((n = in.read(buf)) > 0) os.write(buf, 0, n);
            }
        }
        // Yeni kurulumda boş veri klasörleri
        for (String d : new String[]{"database/memory", "database/knowledge", "database/model", "database/eval"}) {
            //noinspection ResultOfMethodCallIgnored
            new File(base, d).mkdirs();
        }
        prefs.edit().putLong("assets_stamp", stamp).apply();
    }

    private List<String> readAssetList() throws IOException {
        List<String> list = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                getAssets().open(ASSET_ROOT + "/files.txt"), StandardCharsets.UTF_8))) {
            String line;
            while ((line = r.readLine()) != null) {
                line = line.trim();
                if (!line.isEmpty()) list.add(line);
            }
        }
        return list;
    }

    private static void deleteRecursive(File f) {
        File[] kids = f.listFiles();
        if (kids != null) for (File k : kids) deleteRecursive(k);
        //noinspection ResultOfMethodCallIgnored
        f.delete();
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
        // alert()/confirm() pencereleri için gerekli (yoksa confirm() sessizce false döner)
        web.setWebChromeClient(new WebChromeClient());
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
            }
        });
    }

    private void showWeb() {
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
            v.setPadding(i.left, 0, i.right, i.bottom);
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

    private class VoiceBridge {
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

    @Override
    @SuppressWarnings("deprecation")
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ_VOICE) return;
        ArrayList<String> res = data == null ? null
                : data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if (resultCode == RESULT_OK && res != null && !res.isEmpty()) {
            web.evaluateJavascript("window.__boruVoiceResult(" + JSONObject.quote(res.get(0)) + ")", null);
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

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        int id = item.getItemId();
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
        }
        return super.onOptionsItemSelected(item);
    }

    private void askGroqKey() {
        EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        input.setHint("gsk_…");
        input.setText(prefs.getString("groq_key", ""));
        FrameLayout box = new FrameLayout(this);
        box.setPadding(56, 16, 56, 0);
        box.addView(input);
        new AlertDialog.Builder(this)
                .setTitle(R.string.key_title)
                .setMessage(R.string.key_message)
                .setView(box)
                .setPositiveButton(R.string.save, (d, w) -> {
                    String key = input.getText().toString().trim();
                    prefs.edit().putString("groq_key", key).apply();
                    if (Python.isStarted()) {
                        Python.getInstance().getModule("boru_android").callAttr("set_groq_key", key);
                    }
                    Toast.makeText(this, key.isEmpty() ? R.string.key_cleared : R.string.key_saved,
                            Toast.LENGTH_SHORT).show();
                })
                .setNegativeButton(R.string.cancel, null)
                .show();
    }

    // ------------------------------------------------------------ yaşam döngüsü

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        web.saveState(outState);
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
