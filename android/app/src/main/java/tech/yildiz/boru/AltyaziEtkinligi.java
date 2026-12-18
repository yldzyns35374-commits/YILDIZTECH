package tech.yildiz.boru;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.ProgressBar;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;

/**
 * 📝 BÖRÜ Video'dan gelen klip seslerini yazıya döker (otomatik altyazı).
 * Ses yalnızca kullanıcı burada da onay verirse Groq'a gönderilir; iş bitince geçici
 * kopyalar silinir. Sonuç: {"dosyalar": [{"segmentler": [...]} | {"hata": "..."}]}.
 */
public class AltyaziEtkinligi extends Activity {
    private static final String TAG = "BoruAltyazi";
    static final String EYLEM = "tech.yildiz.boru.ALTYAZI";
    private static final String VIDEO_PAKETI = "tech.yildiz.boru.video";
    private static final int AZAMI_DOSYA = 20;
    private static final long AZAMI_BAYT = 25L * 1024 * 1024;
    private final Handler ana = new Handler(Looper.getMainLooper());
    private volatile boolean iptal;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent i = getIntent();
        List<Uri> uriler = new ArrayList<>();
        ClipData cd = i.getClipData();
        if (cd != null) for (int n = 0; n < cd.getItemCount() && n < AZAMI_DOSYA; n++) {
            Uri u = cd.getItemAt(n).getUri();
            if (u != null) uriler.add(u);
        }
        if (!EYLEM.equals(i.getAction()) || uriler.isEmpty()) {
            bitir(RESULT_CANCELED, null, "Yazıya dökülecek ses gelmedi.");
            return;
        }
        // Yalnızca BÖRÜ Video'nun kendi sağlayıcısından gelen ses kabul edilir
        for (Uri u : uriler) {
            if (!"content".equals(u.getScheme()) || !"tech.yildiz.boru.video.ses".equals(u.getAuthority())) {
                bitir(RESULT_CANCELED, null, "Bu istek BÖRÜ Video'dan gelmiyor.");
                return;
            }
        }
        String cagiran = getCallingPackage();
        if (cagiran != null && !VIDEO_PAKETI.equals(cagiran)) {
            bitir(RESULT_CANCELED, null, "Bu istek BÖRÜ Video'dan gelmiyor.");
            return;
        }
        if (BoruCekirdek.prefs(this).getString("groq_key", "").trim().isEmpty()) {
            new AlertDialog.Builder(this, android.R.style.Theme_Material_Dialog_Alert)
                    .setTitle("Groq anahtarı gerekli")
                    .setMessage("Otomatik altyazı için BÖRÜ'yü aç, menüden Groq anahtarını ekle, sonra BÖRÜ Video'da tekrar dene.")
                    .setPositiveButton("BÖRÜ'yü aç", (d, w) -> {
                        startActivity(new Intent(this, MainActivity.class));
                        bitir(RESULT_CANCELED, null, "Groq anahtarı yok.");
                    })
                    .setNegativeButton("Vazgeç", (d, w) -> bitir(RESULT_CANCELED, null, null))
                    .setOnCancelListener(d -> bitir(RESULT_CANCELED, null, null))
                    .show();
            return;
        }
        new AlertDialog.Builder(this, android.R.style.Theme_Material_Dialog_Alert)
                .setTitle("📝 Otomatik altyazı")
                .setMessage("BÖRÜ Video " + uriler.size() + " klibin sesini yazıya dökmek istiyor.\n\n"
                        + "Ses, yazıya dökülmesi için Groq'a (bulut) gönderilir. Görüntü gönderilmez; "
                        + "ses BÖRÜ'de saklanmaz.\n\nDevam edilsin mi?")
                .setPositiveButton("Devam", (d, w) -> basla(uriler, i.getStringExtra("dil"), i.getIntArrayExtra("klipler")))
                .setNegativeButton("Vazgeç", (d, w) -> bitir(RESULT_CANCELED, null, null))
                .setOnCancelListener(d -> bitir(RESULT_CANCELED, null, null))
                .show();
    }

    private void basla(List<Uri> uriler, String dil, int[] klipler) {
        ProgressBar cubuk = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        cubuk.setMax(uriler.size());
        cubuk.setPadding(48, 24, 48, 8);
        AlertDialog pencere = new AlertDialog.Builder(this, android.R.style.Theme_Material_Dialog_Alert)
                .setTitle("Yazıya dökülüyor…")
                .setView(cubuk)
                .setCancelable(false)
                .setNegativeButton("İptal", (d, w) -> { iptal = true; bitir(RESULT_CANCELED, null, null); })
                .show();
        new Thread(() -> {
            JSONArray dosyalar = new JSONArray();
            try {
                BoruCekirdek.baslat(this);
                File klasor = new File(getCacheDir(), "altyazi");
                //noinspection ResultOfMethodCallIgnored
                klasor.mkdirs();
                for (int n = 0; n < uriler.size() && !iptal; n++) {
                    File f = new File(klasor, "ses-" + n + ".m4a");
                    try {
                        if (!kopyala(uriler.get(n), f)) {
                            dosyalar.put(new JSONObject().put("hata", "Ses çok büyük (25 MB sınırı)"));
                        } else {
                            String j = BoruCekirdek.kopru().callAttr("altyazi", f.getAbsolutePath(),
                                    dil == null ? "tr" : dil).toString();
                            dosyalar.put(new JSONObject(j));
                        }
                    } catch (Exception e) {
                        Log.w(TAG, "altyazı alınamadı", e);
                        dosyalar.put(new JSONObject().put("hata", "Ses okunamadı"));
                    } finally {
                        //noinspection ResultOfMethodCallIgnored
                        f.delete();
                    }
                    int ilerleme = n + 1;
                    ana.post(() -> cubuk.setProgress(ilerleme));
                }
                String sonuc = new JSONObject().put("dosyalar", dosyalar).toString();
                ana.post(() -> {
                    pencere.dismiss();
                    if (iptal) return;
                    Intent veri = new Intent().putExtra("sonuc", sonuc).putExtra("klipler", klipler);
                    bitir(RESULT_OK, veri, null);
                });
            } catch (Exception e) {
                Log.w(TAG, "BÖRÜ başlatılamadı", e);
                ana.post(() -> {
                    pencere.dismiss();
                    bitir(RESULT_CANCELED, null, "BÖRÜ başlatılamadı: " + e.getMessage());
                });
            }
        }, "altyazi").start();
    }

    private boolean kopyala(Uri u, File hedef) throws Exception {
        long toplam = 0;
        try (InputStream in = getContentResolver().openInputStream(u); OutputStream out = new FileOutputStream(hedef)) {
            if (in == null) throw new IllegalStateException("açılamadı");
            byte[] tampon = new byte[1 << 16];
            int n;
            while ((n = in.read(tampon)) > 0) {
                toplam += n;
                if (toplam > AZAMI_BAYT) return false;
                out.write(tampon, 0, n);
            }
        }
        return true;
    }

    private void bitir(int sonuc, Intent veri, String hata) {
        if (isFinishing()) return;
        Intent v = veri != null ? veri : new Intent();
        if (hata != null) v.putExtra("hata", hata);
        setResult(sonuc, v);
        finish();
    }
}
