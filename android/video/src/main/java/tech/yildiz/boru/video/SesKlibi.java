package tech.yildiz.boru.video;

import android.net.Uri;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * 🎙️ Zaman çizelgesinde bir noktaya yerleştirilen ses: seslendirme (mikrofon kaydı),
 * hazır ses efekti ya da cihazdan seçilen ek ses. Müzikten ayrıdır ve tekrarlanmaz.
 */
final class SesKlibi {
    static final String KAYIT = "kayit", EFEKT = "efekt", DOSYA = "dosya", SABLON = "sablon";

    /** Uygulamanın içindeki hazır ses efektleri (res/raw) ve adları. */
    static final String[] HAZIR = {"ding", "pop", "whoosh", "bip", "davul", "alkis", "zil", "deklansor", "boing", "tada"};
    static final String[] HAZIR_ADLARI = {"🔔 Ding", "🎈 Pop", "💨 Vınn", "📟 Bip", "🥁 Davul", "👏 Alkış", "🛎️ Zil",
            "📸 Deklanşör", "🪀 Boing", "🎉 Tada"};

    final Uri uri;
    final String tip;
    String ad;
    long konumMs;       // projede başladığı an (çıktı zamanı)
    long sureMs;        // çalınan uzunluk
    long kaynakSureMs;  // dosyanın tamamı (0 = bilinmiyor)
    float ses = 1f;     // 0 – 2
    long girisMs, cikisMs;   // yumuşak başla / bitir (0 = yok)
    String sesEfekti = "yok";   // 🎤 SesDegistir.EFEKTLER
    String gurultu = "yok";     // 🧹 Gurultu.DUZEYLER (seslendirme kayıtları için)

    SesKlibi(Uri uri, String tip, String ad, long konumMs, long sureMs) {
        this.uri = uri;
        this.tip = tip;
        this.ad = ad;
        this.konumMs = Math.max(0, konumMs);
        this.sureMs = Math.max(100, sureMs);
        this.kaynakSureMs = sureMs;
    }

    static Uri hazirUri(String paket, String ad) {
        return Uri.parse("android.resource://" + paket + "/raw/" + ad);
    }

    long bitisMs() { return konumMs + sureMs; }

    SesKlibi kopya() {
        SesKlibi s = new SesKlibi(uri, tip, ad, konumMs, sureMs);
        s.kaynakSureMs = kaynakSureMs;
        s.ses = ses;
        s.girisMs = girisMs;
        s.sesEfekti = sesEfekti;
        s.gurultu = gurultu;
        s.cikisMs = cikisMs;
        return s;
    }

    JSONObject json() throws JSONException {
        return new JSONObject().put("uri", uri.toString()).put("tip", tip).put("ad", ad).put("konum", konumMs)
                .put("sure", sureMs).put("kaynakSure", kaynakSureMs).put("ses", ses)
                .put("giris", girisMs).put("cikis", cikisMs).put("sesEfekti", sesEfekti).put("gurultu", gurultu);
    }

    static SesKlibi oku(JSONObject j) {
        SesKlibi s = new SesKlibi(Uri.parse(j.optString("uri")), j.optString("tip", DOSYA), j.optString("ad", "ses"),
                j.optLong("konum", 0), j.optLong("sure", 1000));
        s.kaynakSureMs = j.optLong("kaynakSure", s.sureMs);
        s.ses = (float) Math.max(0, Math.min(2, j.optDouble("ses", 1)));
        s.girisMs = Math.max(0, Math.min(10000, j.optLong("giris", 0)));
        s.sesEfekti = j.optString("sesEfekti", "yok");
        s.gurultu = j.optString("gurultu", "yok");
        s.cikisMs = Math.max(0, Math.min(10000, j.optLong("cikis", 0)));
        return s;
    }
}
