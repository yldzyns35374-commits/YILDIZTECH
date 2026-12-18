package tech.yildiz.boru.video;

import android.graphics.Bitmap;
import android.net.Uri;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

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
    float aci;              // döndürme (derece, saat yönünde)
    int sekil = Golge.SEKIL_YOK;   // kare / yuvarlak köşe / daire
    int kenarRengi;         // 0 = kenar yok
    boolean perde;          // 🟩 yeşil perde (renk anahtarı)
    int perdeRengi = 0xFF00B140;
    float perdeEsik = 0.18f;
    String arkaSil = "yok";     // ✂️ KisiAyirici.TURLER (üst videoda çoğunlukla "saydam")
    String arkaResim = "";      // arkaSil "resim" ise fotoğrafın adresi
    /** ◆ Ana kareler: konum, boyut (olcek) ve açı zamanla değişir; ms üst videonun başından. */
    final List<Katman.AnaKare> anaKareler = new ArrayList<>();

    static final String[] SEKIL_ADLARI = {"Kare", "Yuvarlak köşe", "Daire"};
    static final int[] PERDE_RENKLERI = {0xFF00B140, 0xFF0047BB, 0xFFFFFFFF, 0xFF000000};
    static final String[] PERDE_ADLARI = {"Yeşil", "Mavi", "Beyaz", "Siyah"};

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

    /** Üst videonun başından ms'deki {x, y, olcek, açı}. */
    float[] durum(long ms) {
        return Katman.ara(anaKareler, ms, new float[]{x, y, olcek, aci});
    }

    /** Ana karelerdeki en büyük ölçek: katman bu boyda hazırlanır, küçükken ölçeklenir (bulanmaz). */
    float enBuyukOlcek() {
        float o = olcek;
        for (Katman.AnaKare a : anaKareler) o = Math.max(o, a.boyut);
        return Math.min(1f, o);
    }

    /**
     * ⛶ Pencere ↔ tam ekran: başlangıç (ms) ve süre (ms); büyü=true pencereden tam ekrana.
     * Tam ekran: ortada, genişliği karenin tamamı, açı 0. Öncesi ve sonrası sabit kalır.
     */
    static void tamEkranGecisi(UstKatman u, long basMs, long sureMs, boolean buyu) {
        float[] pencere = {u.x, u.y, u.olcek, u.aci};
        float[] tam = {0f, 0f, 1f, 0f};
        float[] ilk = buyu ? pencere : tam, son = buyu ? tam : pencere;
        u.anaKareler.clear();
        if (basMs > 0) u.anaKareler.add(new Katman.AnaKare(0, ilk[0], ilk[1], ilk[2], ilk[3]));
        u.anaKareler.add(new Katman.AnaKare(basMs, ilk[0], ilk[1], ilk[2], ilk[3]));
        u.anaKareler.add(new Katman.AnaKare(basMs + sureMs, son[0], son[1], son[2], son[3]));
    }

    void anaKareEkle(long ms) {
        Katman.ekle(anaKareler, ms, x, y, olcek, aci);
    }

    /** GPU efekti: şekil, kenar ve yeşil perde (yoksa null). */
    Golge golge() {
        Golge g = new Golge();
        g.sekil = sekil;
        g.kenarRengi = kenarRengi;
        g.perde = perde;
        g.perdeRengi = perdeRengi;
        g.perdeEsik = perdeEsik;
        return g.etkisiz() ? null : g;
    }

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
        u.aci = aci;
        u.sekil = sekil;
        u.kenarRengi = kenarRengi;
        u.perde = perde;
        u.perdeRengi = perdeRengi;
        u.perdeEsik = perdeEsik;
        u.arkaSil = arkaSil;
        u.arkaResim = arkaResim;
        for (Katman.AnaKare a : anaKareler) u.anaKareler.add(a.kopya());
        return u;
    }

    JSONObject json() throws JSONException {
        return new JSONObject().put("uri", uri.toString()).put("resim", resim).put("konum", konumMs)
                .put("bas", basMs).put("son", sonMs).put("x", x).put("y", y).put("olcek", olcek)
                .put("ses", ses).put("aci", aci).put("sekil", sekil).put("kenar", kenarRengi)
                .put("perde", perde).put("perdeRengi", perdeRengi).put("perdeEsik", perdeEsik)
                .put("arkaSil", arkaSil).put("arkaResim", arkaResim)
                .put("anaKareler", Katman.anaKareJson(anaKareler));
    }

    void uygula(JSONObject j) {
        konumMs = Math.max(0, j.optLong("konum", 0));
        basMs = Math.max(0, Math.min(kaynakSureMs - 100, j.optLong("bas", 0)));
        sonMs = Math.max(basMs + 100, Math.min(kaynakSureMs, j.optLong("son", sonMs)));
        x = Katman.sinir((float) j.optDouble("x", 0.55));
        y = Katman.sinir((float) j.optDouble("y", 0.55));
        olcek = (float) Math.max(0.15, Math.min(1, j.optDouble("olcek", 0.38)));
        ses = (float) Math.max(0, Math.min(2, j.optDouble("ses", 1)));
        aci = (float) Math.max(-180, Math.min(180, j.optDouble("aci", 0)));
        sekil = Math.max(0, Math.min(2, j.optInt("sekil", 0)));
        kenarRengi = j.optInt("kenar", 0);
        perde = j.optBoolean("perde", false);
        perdeRengi = j.optInt("perdeRengi", 0xFF00B140);
        perdeEsik = (float) Math.max(0.05, Math.min(0.5, j.optDouble("perdeEsik", 0.18)));
        arkaSil = j.optString("arkaSil", "yok");
        arkaResim = j.optString("arkaResim", "");
        Katman.anaKareOku(j.optJSONArray("anaKareler"), anaKareler, 0.15f, 1f);
    }
}
