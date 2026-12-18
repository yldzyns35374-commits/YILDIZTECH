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
    boolean aynaYatay, aynaDikey;   // ↔️ aynala (sağ-sol), ↕️ baş aşağı çevir (yukarı-aşağı)
    String filtre = "yok";
    String efekt = "yok";       // yakinlas / uzaklas / nabiz / sarsinti / ayna / ruya / isik
    final List<Katman> katmanlar = new ArrayList<>();   // yazılar ve çıkartmalar
    String hizEgri = "yok";     // hız eğrisi (EGRILER)
    float filtreGuc = 1f;       // filtre yoğunluğu 0..1
    /** 🎨 İnce ayarlar (Renk.AYARLAR sırasıyla), her biri -1..1. */
    float[] ayar = new float[Renk.AYARLAR.length];
    /** ◆ Renk geçişi: doluysa ince ayarlar klip boyunca ayar'dan ayarSon'a kayar (null: sabit). */
    float[] ayarSon;
    /** Bu klipten sonrakine geçiş ("" = projenin geçişi). */
    String gecis = "";
    /** ✂️ Kadraj: yakınlaştırma (1..3) ve kaydırma (-1..1, kare koordinatı). */
    float kadrajOlcek = 1f, kadrajX = 0f, kadrajY = 0f;
    long sesGirisMs, sesCikisMs;   // klibin sesi yumuşak başla / bitir
    String sesEfekti = "yok";      // 🎤 SesDegistir.EFEKTLER
    String gurultu = "yok";        // 🧹 Gurultu.DUZEYLER
    String arkaSil = "yok";        // ✂️ KisiAyirici.TURLER (kişinin arkasını sil / değiştir)
    String arkaResim = "";         // arkaSil "resim" ise fotoğrafın adresi
    /** 🎯 Otomatik kadraj yolu (KisiTakip; null = kapalı). Kadraj yakınlığı kadrajOlcek'tir. */
    float[] takip;
    /** Film şeridi için klipten alınmış küçük kareler (kaydedilmez). */
    List<Bitmap> kareler;

    /** 📈 Hız eğrileri: kaynak eşit parçalara bölünür, her parça klibin hızıyla çarpılır. */
    static final String[] EGRILER = {"yok", "montaj", "kahraman", "hizlan", "yavasla", "ritim"};
    static final String[] EGRI_ADLARI = {"Yok", "Yavaş-hızlı-yavaş", "Hızlı-yavaş-hızlı", "Hızlanan", "Yavaşlayan", "Ritim"};
    private static final float[][] EGRI_CARPANLARI = {
            {1f},
            {0.5f, 1.5f, 3f, 1.5f, 0.5f},
            {2.5f, 1f, 0.35f, 1f, 2.5f},
            {0.6f, 1f, 1.6f, 2.4f, 3.2f},
            {3.2f, 2.4f, 1.6f, 1f, 0.6f},
            {2f, 0.5f, 2f, 0.5f, 2f, 0.5f},
    };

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
        return kaynaktanCikti(sonMs - basMs);
    }

    static float[] carpanlar(String egri) {
        for (int i = 0; i < EGRILER.length; i++) if (EGRILER[i].equals(egri)) return EGRI_CARPANLARI[i];
        return EGRI_CARPANLARI[0];
    }

    private float[] hizlar() {
        float[] c = resim ? EGRI_CARPANLARI[0] : carpanlar(hizEgri);
        float[] h = new float[c.length];
        for (int i = 0; i < c.length; i++) h[i] = Math.max(0.2f, Math.min(6f, (resim ? 1f : hiz) * c[i]));
        return h;
    }

    /** Kaynak içindeki konum (klibin başından, ms) → o ana kadar geçen çıktı süresi. */
    long kaynaktanCikti(long kaynakOfsetMs) {
        float[] h = hizlar();
        double parca = (double) (sonMs - basMs) / h.length, t = 0, kalan = Math.max(0, kaynakOfsetMs);
        for (float v : h) {
            double d = Math.min(parca, kalan);
            t += d / v;
            kalan -= d;
            if (kalan <= 0) break;
        }
        return Math.round(t);
    }

    /** Çıktı süresi (klibin başından, ms) → kaynak içindeki konum (klibin başından). */
    long ciktidanKaynak(long ciktiOfsetMs) {
        float[] h = hizlar();
        double parca = (double) (sonMs - basMs) / h.length, s = 0, kalan = Math.max(0, ciktiOfsetMs);
        for (float v : h) {
            double cikti = parca / v;
            if (kalan <= cikti) return Math.round(s + kalan * v);
            s += parca;
            kalan -= cikti;
        }
        return sonMs - basMs;
    }

    /** Kaynak konumundaki anlık hız (önizlemede oynatma hızı için). */
    float anlikHiz(long kaynakOfsetMs) {
        float[] h = hizlar();
        int i = (int) (Math.max(0, kaynakOfsetMs) * h.length / Math.max(1, sonMs - basMs));
        return h[Math.max(0, Math.min(h.length - 1, i))];
    }

    /** Dışa aktarma için parçalı hız: {parça sınırları (us, klip başına göre), hızlar}. */
    long[] egriSinirlariUs() {
        float[] h = hizlar();
        long[] s = new long[h.length];
        for (int i = 0; i < h.length; i++) s[i] = (sonMs - basMs) * 1000L * i / h.length;
        return s;
    }

    float[] egriHizlari() { return hizlar(); }

    boolean egriVar() { return !resim && !"yok".equals(hizEgri); }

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
        k.hizEgri = hizEgri;
        k.kareler = kareler;
        k.filtreGuc = filtreGuc;
        k.ayar = ayar.clone();
        k.ayarSon = ayarSon == null ? null : ayarSon.clone();
        k.aynaYatay = aynaYatay;
        k.aynaDikey = aynaDikey;
        k.gecis = gecis;
        k.kadrajOlcek = kadrajOlcek;
        k.kadrajX = kadrajX;
        k.kadrajY = kadrajY;
        k.sesGirisMs = sesGirisMs;
        k.sesEfekti = sesEfekti;
        k.gurultu = gurultu;
        k.arkaSil = arkaSil;
        k.arkaResim = arkaResim;
        k.takip = takip == null ? null : takip.clone();
        k.sesCikisMs = sesCikisMs;
        for (Katman y : katmanlar) k.katmanlar.add(y.kopya());
        return k;
    }

    /** Renk matrisi (filtre + ince ayar); birimse renk değişmiyor demektir. */
    float[] renkMatrisi() {
        return Renk.matris(filtre, filtreGuc, ayar);
    }

    /** Klibin oran (0..1) anındaki renk matrisi: renk geçişi varsa ayarlar arası doğrusal. */
    float[] renkMatrisi(float oran) {
        return renkGecisiVar() ? Renk.matris(filtre, filtreGuc, ayarAni(oran)) : renkMatrisi();
    }

    /** Oran anındaki ince ayarlar (vinyet başlangıçtaki gibi kalır). */
    float[] ayarAni(float oran) {
        if (ayarSon == null) return ayar.clone();
        float o = Math.max(0f, Math.min(1f, oran));
        float[] a = ayar.clone();
        for (int i = 0; i < Math.min(a.length, ayarSon.length) && i < Renk.AYARLAR.length - 1; i++) {
            a[i] = ayar[i] + (ayarSon[i] - ayar[i]) * o;
        }
        return a;
    }

    boolean renkGecisiVar() {
        if (ayarSon == null) return false;
        for (int i = 0; i < Math.min(ayar.length, ayarSon.length) && i < Renk.AYARLAR.length - 1; i++) {
            if (Math.abs(ayar[i] - ayarSon[i]) > 0.005f) return true;
        }
        return false;
    }

    boolean aynaVar() { return aynaYatay || aynaDikey; }

    /** Vinyet (-1..1): Renk.AYARLAR'daki son ayar; renk matrisine değil GPU efektine gider. */
    float vinyet() {
        int i = Renk.AYARLAR.length - 1;
        return i < ayar.length ? ayar[i] : 0f;
    }

    boolean ayarVar() {
        for (float a : ayar) if (Math.abs(a) > 0.005f) return true;
        return false;
    }

    boolean takipVar() {
        return takip != null && takip.length >= 3 && dondur == 0;
    }

    boolean kadrajVar() {
        return takipVar() || kadrajOlcek > 1.001f || Math.abs(kadrajX) > 0.001f || Math.abs(kadrajY) > 0.001f;
    }

    /** Kadrajı sınırlar: büyütülmüş kare çerçevenin dışına taşmasın. */
    void kadrajSinirla() {
        kadrajOlcek = Math.max(1f, Math.min(3f, kadrajOlcek));
        float pay = kadrajOlcek - 1f;
        kadrajX = Math.max(-pay, Math.min(pay, kadrajX));
        kadrajY = Math.max(-pay, Math.min(pay, kadrajY));
    }

    /** Döndürme sonrası görünen en/boy. */
    int gorunenEn() { return dondur % 180 == 0 ? en : boy; }
    int gorunenBoy() { return dondur % 180 == 0 ? boy : en; }

    /** Kaydetmek için düzenlemeler (kaynağın kendisi değil, yalnızca adresi). */
    JSONObject json() throws JSONException {
        JSONArray k = new JSONArray();
        for (Katman y : katmanlar) k.put(y.json());
        JSONObject j = new JSONObject().put("uri", uri.toString()).put("resim", resim)
                .put("bas", basMs).put("son", sonMs).put("hiz", hiz).put("sessiz", sessiz).put("ses", ses)
                .put("dondur", dondur).put("filtre", filtre).put("efekt", efekt).put("egri", hizEgri).put("katmanlar", k);
        j.put("filtreGuc", filtreGuc).put("gecis", gecis).put("sesGiris", sesGirisMs).put("sesEfekti", sesEfekti).put("gurultu", gurultu).put("arkaSil", arkaSil).put("arkaResim", arkaResim).put("sesCikis", sesCikisMs)
                .put("kadraj", new JSONArray().put(kadrajOlcek).put(kadrajX).put(kadrajY));
        if (takip != null) {
            JSONArray t = new JSONArray();
            for (float v : takip) t.put(Math.round(v * 1000) / 1000.0);
            j.put("takip", t);
        }
        if (ayarVar()) {
            JSONArray a = new JSONArray();
            for (float v : ayar) a.put(v);
            j.put("ayar", a);
        }
        if (ayarSon != null) {
            JSONArray a = new JSONArray();
            for (float v : ayarSon) a.put(v);
            j.put("ayarSon", a);
        }
        if (aynaYatay) j.put("aynaY", true);
        if (aynaDikey) j.put("aynaD", true);
        return j;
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
        hizEgri = j.optString("egri", "yok");
        filtreGuc = (float) Math.max(0, Math.min(1, j.optDouble("filtreGuc", 1)));
        gecis = j.optString("gecis", "");
        sesGirisMs = Math.max(0, Math.min(10000, j.optLong("sesGiris", 0)));
        sesEfekti = j.optString("sesEfekti", "yok");
        gurultu = j.optString("gurultu", "yok");
        arkaSil = j.optString("arkaSil", "yok");
        arkaResim = j.optString("arkaResim", "");
        sesCikisMs = Math.max(0, Math.min(10000, j.optLong("sesCikis", 0)));
        ayar = new float[Renk.AYARLAR.length];
        JSONArray a = j.optJSONArray("ayar");
        if (a != null) for (int i = 0; i < Math.min(a.length(), ayar.length); i++) {
            ayar[i] = (float) Math.max(-1, Math.min(1, a.optDouble(i, 0)));
        }
        JSONArray as = j.optJSONArray("ayarSon");
        ayarSon = null;
        if (as != null) {
            ayarSon = new float[Renk.AYARLAR.length];
            for (int i = 0; i < Math.min(as.length(), ayarSon.length); i++) {
                ayarSon[i] = (float) Math.max(-1, Math.min(1, as.optDouble(i, 0)));
            }
        }
        aynaYatay = j.optBoolean("aynaY", false);
        aynaDikey = j.optBoolean("aynaD", false);
        JSONArray kd = j.optJSONArray("kadraj");
        if (kd != null && kd.length() == 3) {
            kadrajOlcek = (float) kd.optDouble(0, 1);
            kadrajX = (float) kd.optDouble(1, 0);
            kadrajY = (float) kd.optDouble(2, 0);
            kadrajSinirla();
        }
        JSONArray tk = j.optJSONArray("takip");
        takip = null;
        if (tk != null && tk.length() >= 3 && tk.length() % 3 == 0) {
            takip = new float[tk.length()];
            for (int i = 0; i < takip.length; i++) takip[i] = (float) tk.optDouble(i, 0);
        }
        katmanlar.clear();
        JSONArray k = j.optJSONArray("katmanlar");
        if (k != null) for (int i = 0; i < k.length(); i++) {
            JSONObject o = k.optJSONObject(i);
            if (o != null) katmanlar.add(Katman.oku(o));
        }
    }
}
