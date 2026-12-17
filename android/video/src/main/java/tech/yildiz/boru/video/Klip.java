package tech.yildiz.boru.video;

import android.graphics.Bitmap;
import android.net.Uri;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/** Zaman çizelgesindeki tek klip: kaynak video ya da fotoğraf + bu klibe özel düzenlemeler. */
final class Klip {
    /** Fotoğraf klipleri: varsayılan ve en uzun süre. */
    static final long FOTO_SURE_MS = 3000, FOTO_AZAMI_MS = 30000;

    final Uri uri;
    final long kaynakSureMs;    // fotoğrafta FOTO_AZAMI_MS
    final int en, boy;          // döndürme bilgisi uygulanmış görünen boyut
    final boolean sesVar;
    final boolean resim;        // fotoğraf mı
    Bitmap kucukResim;

    long basMs, sonMs;          // kırpma aralığı (kaynak videonun içinde); fotoğrafta 0..süre
    float hiz = 1f;
    boolean sessiz;
    float ses = 1f;             // klibin ses seviyesi: 0 – 2 (%0 – %200)
    int dondur;                 // saat yönünde: 0, 90, 180, 270
    String filtre = "yok";
    String efekt = "yok";       // yakinlas / uzaklas / nabiz / sarsinti / ayna / ruya / isik
    final List<Katman> katmanlar = new ArrayList<>();   // yazılar ve çıkartmalar

    Klip(Uri uri, long kaynakSureMs, int en, int boy, boolean sesVar, Bitmap kucukResim) {
        this(uri, kaynakSureMs, en, boy, sesVar, kucukResim, false);
    }

    Klip(Uri uri, long kaynakSureMs, int en, int boy, boolean sesVar, Bitmap kucukResim, boolean resim) {
        this.uri = uri;
        this.resim = resim;
        this.kaynakSureMs = resim ? FOTO_AZAMI_MS : kaynakSureMs;
        this.en = en;
        this.boy = boy;
        this.sesVar = sesVar && !resim;
        this.kucukResim = kucukResim;
        this.basMs = 0;
        this.sonMs = resim ? FOTO_SURE_MS : kaynakSureMs;
    }

    /** Çıktıdaki süre (hız uygulanmış). */
    long sureMs() {
        return (long) ((sonMs - basMs) / hiz);
    }

    /** Duyulacak ses seviyesi (0 = sessiz). */
    float sesSeviyesi() {
        return sessiz || !sesVar ? 0f : ses;
    }

    boolean yaziVar() {
        for (Katman k : katmanlar) if (!k.metin.trim().isEmpty()) return true;
        return false;
    }

    Klip kopya() {
        Klip k = new Klip(uri, kaynakSureMs, en, boy, sesVar, kucukResim, resim);
        k.basMs = basMs;
        k.sonMs = sonMs;
        k.hiz = hiz;
        k.sessiz = sessiz;
        k.ses = ses;
        k.dondur = dondur;
        k.filtre = filtre;
        k.efekt = efekt;
        for (Katman y : katmanlar) k.katmanlar.add(y.kopya());
        return k;
    }

    /** Döndürme sonrası görünen en/boy. */
    int gorunenEn() { return dondur % 180 == 0 ? en : boy; }
    int gorunenBoy() { return dondur % 180 == 0 ? boy : en; }

    /** Kaydetmek için düzenlemeler (kaynağın kendisi değil, yalnızca adresi). */
    JSONObject json() throws JSONException {
        JSONArray k = new JSONArray();
        for (Katman y : katmanlar) k.put(y.json());
        return new JSONObject().put("uri", uri.toString()).put("resim", resim)
                .put("bas", basMs).put("son", sonMs).put("hiz", hiz).put("sessiz", sessiz).put("ses", ses)
                .put("dondur", dondur).put("filtre", filtre).put("efekt", efekt).put("katmanlar", k);
    }

    /** Kaydedilmiş düzenlemeleri yeniden okunan klibe uygular. */
    void uygula(JSONObject j) {
        basMs = Math.max(0, Math.min(kaynakSureMs - 100, j.optLong("bas", 0)));
        sonMs = Math.max(basMs + 100, Math.min(kaynakSureMs, j.optLong("son", sonMs)));
        hiz = (float) Math.max(0.25, Math.min(4, j.optDouble("hiz", 1)));
        sessiz = j.optBoolean("sessiz", false);
        ses = (float) Math.max(0, Math.min(2, j.optDouble("ses", 1)));
        dondur = ((j.optInt("dondur", 0) % 360) + 360) % 360 / 90 * 90;
        filtre = j.optString("filtre", "yok");
        efekt = j.optString("efekt", "yok");
        katmanlar.clear();
        JSONArray k = j.optJSONArray("katmanlar");
        if (k != null) for (int i = 0; i < k.length(); i++) {
            JSONObject o = k.optJSONObject(i);
            if (o != null) katmanlar.add(Katman.oku(o));
        }
    }
}
