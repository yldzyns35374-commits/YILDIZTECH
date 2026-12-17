package tech.yildiz.boru.video;

import android.graphics.Bitmap;
import android.net.Uri;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * 🖼️ Resim içinde resim: ana videonun üstünde küçük bir pencerede görünen ikinci video ya da
 * fotoğraf. Konum Media3 kare koordinatlarıyla: x, y -1..1; olcek karenin genişliğine oranı.
 */
final class UstKatman {
    final Uri uri;
    final boolean resim;
    final int en, boy;
    final long kaynakSureMs;
    final boolean sesVar;
    Bitmap kucukResim;      // kaydedilmez

    long konumMs;           // projede başladığı an
    long basMs, sonMs;      // kaynağın kullanılan bölümü (fotoğrafta 0..süre)
    float x = 0.55f, y = 0.55f;
    float olcek = 0.38f;    // 0.15 – 1
    float ses = 1f;         // videonun sesi 0 – 2

    UstKatman(Uri uri, boolean resim, int en, int boy, long kaynakSureMs, boolean sesVar, Bitmap kucukResim) {
        this.uri = uri;
        this.resim = resim;
        this.en = Math.max(1, en);
        this.boy = Math.max(1, boy);
        this.kaynakSureMs = resim ? Klip.FOTO_AZAMI_MS : kaynakSureMs;
        this.sesVar = sesVar && !resim;
        this.kucukResim = kucukResim;
        this.basMs = 0;
        this.sonMs = resim ? Klip.FOTO_SURE_MS : kaynakSureMs;
    }

    static UstKatman klipten(Klip k) {
        return new UstKatman(k.uri, k.resim, k.en, k.boy, k.kaynakSureMs, k.sesVar, k.kucukResim);
    }

    long sureMs() { return sonMs - basMs; }

    long bitisMs() { return konumMs + sureMs(); }

    UstKatman kopya() {
        UstKatman u = new UstKatman(uri, resim, en, boy, kaynakSureMs, sesVar, kucukResim);
        u.konumMs = konumMs;
        u.basMs = basMs;
        u.sonMs = sonMs;
        u.x = x;
        u.y = y;
        u.olcek = olcek;
        u.ses = ses;
        return u;
    }

    JSONObject json() throws JSONException {
        return new JSONObject().put("uri", uri.toString()).put("resim", resim).put("konum", konumMs)
                .put("bas", basMs).put("son", sonMs).put("x", x).put("y", y).put("olcek", olcek)
                .put("ses", ses);
    }

    void uygula(JSONObject j) {
        konumMs = Math.max(0, j.optLong("konum", 0));
        basMs = Math.max(0, Math.min(kaynakSureMs - 100, j.optLong("bas", 0)));
        sonMs = Math.max(basMs + 100, Math.min(kaynakSureMs, j.optLong("son", sonMs)));
        x = Katman.sinir((float) j.optDouble("x", 0.55));
        y = Katman.sinir((float) j.optDouble("y", 0.55));
        olcek = (float) Math.max(0.15, Math.min(1, j.optDouble("olcek", 0.38)));
        ses = (float) Math.max(0, Math.min(2, j.optDouble("ses", 1)));
    }
}
