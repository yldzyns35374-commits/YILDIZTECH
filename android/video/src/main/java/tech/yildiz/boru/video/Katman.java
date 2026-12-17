package tech.yildiz.boru.video;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * Klibin üstündeki yazı ya da çıkartma (emoji). Konum Media3'ün kare koordinatlarıyla tutulur:
 * x soldan sağa -1..1, y aşağıdan yukarı -1..1, (0,0) ortası.
 */
final class Katman {
    static final String YAZI = "yazi", CIKARTMA = "cikartma";
    static final int[] RENKLER = {0xFFFFFFFF, 0xFFFFD43B, 0xFFFF6B6B, 0xFF4DABF7, 0xFF69DB7C, 0xFFF783AC, 0xFFFFA94D, 0xFF111111};
    static final String[] RENK_ADLARI = {"Beyaz", "Sarı", "Kırmızı", "Mavi", "Yeşil", "Pembe", "Turuncu", "Siyah"};
    static final String[] STILLER = {"kutu", "sade", "renkli"};
    static final String[] STIL_ADLARI = {"Koyu kutu", "Sade", "Renkli kutu"};
    static final String[] CIKARTMALAR = {"😀", "😂", "😍", "🥳", "😎", "🤩", "😢", "😮", "👍", "👏", "🙏", "💪",
            "❤️", "🔥", "✨", "⭐", "🎉", "🎂", "🎵", "📍", "☀️", "🌙", "🌸", "🐺"};

    String tip = YAZI;
    String metin = "";
    int renk = 0xFFFFFFFF;
    String stil = "kutu";
    float boyut = 1f;     // 0.5 – 3
    float x = 0f, y = -0.75f;
    /** Görünme aralığı: klibin başından (çıktı ms); bitMs 0 = klibin sonuna kadar. */
    long basMs, bitMs;
    String giris = "yok", cikis = "yok";   // animasyonlar (GIRISLER / CIKISLAR)
    boolean altyazi;                       // otomatik altyazıdan geldi
    boolean sablon;                        // şablondan geldi (şablon değişince kaldırılır)

    static final String[] GIRISLER = {"yok", "solma", "kayma", "buyume", "daktilo", "ziplama"};
    static final String[] GIRIS_ADLARI = {"Yok", "Belirme", "Aşağıdan kayma", "Büyüyerek", "Daktilo", "Zıplayarak"};
    static final String[] CIKISLAR = {"yok", "solma", "kayma", "kuculme"};
    static final String[] CIKIS_ADLARI = {"Yok", "Silinme", "Yukarı kayma", "Küçülerek"};
    static final long ANIM_MS = 500;

    Katman() {}

    static Katman yazi(String metin, String konum) {
        Katman k = new Katman();
        k.metin = metin;
        k.y = "ust".equals(konum) ? 0.75f : "orta".equals(konum) ? 0f : -0.75f;
        return k;
    }

    static Katman cikartma(String emoji) {
        Katman k = new Katman();
        k.tip = CIKARTMA;
        k.metin = emoji;
        k.stil = "sade";
        k.boyut = 1.3f;
        k.y = 0.3f;
        return k;
    }

    boolean cikartmaMi() { return CIKARTMA.equals(tip); }

    Katman kopya() {
        Katman k = new Katman();
        k.tip = tip;
        k.metin = metin;
        k.renk = renk;
        k.stil = stil;
        k.boyut = boyut;
        k.x = x;
        k.y = y;
        k.basMs = basMs;
        k.bitMs = bitMs;
        k.giris = giris;
        k.cikis = cikis;
        k.altyazi = altyazi;
        k.sablon = sablon;
        return k;
    }

    JSONObject json() throws JSONException {
        return new JSONObject().put("tip", tip).put("metin", metin).put("renk", renk).put("stil", stil)
                .put("boyut", boyut).put("x", x).put("y", y).put("bas", basMs).put("bit", bitMs)
                .put("giris", giris).put("cikis", cikis).put("altyazi", altyazi).put("sablon", sablon);
    }

    /** Klibin yerel zamanında (çıktı ms) görünür mü; klipSure: klibin çıktı süresi. */
    boolean gorunur(long yerelMs, long klipSure) {
        return yerelMs >= basMs && yerelMs < bitis(klipSure);
    }

    long bitis(long klipSure) {
        return bitMs > basMs ? Math.min(bitMs, klipSure) : klipSure;
    }

    /** Animasyon durumu: {saydamlık 0..1, ölçek, dikey kayma (-1..1 kare), gösterilecek harf oranı}. */
    float[] anim(long yerelMs, long klipSure) {
        float a = 1f, o = 1f, dy = 0f, harf = 1f;
        long ici = yerelMs - basMs, kalan = bitis(klipSure) - yerelMs;
        if (ici >= 0 && ici < ANIM_MS) {
            float p = ici / (float) ANIM_MS, e = 1f - (1f - p) * (1f - p);
            switch (giris) {
                case "solma": a = p; break;
                case "kayma": a = p; dy = -0.15f * (1f - e); break;
                case "buyume": a = p; o = 0.3f + 0.7f * e; break;
                case "daktilo": harf = Math.min(1f, ici / (float) Math.max(ANIM_MS, 60L * metin.length())); break;
                case "ziplama": o = 1f + 0.35f * (float) Math.sin(p * Math.PI) * (1f - p); a = Math.min(1f, p * 3); break;
                default: break;
            }
        }
        if ("daktilo".equals(giris) && ici >= 0) harf = Math.min(1f, ici / (float) Math.max(ANIM_MS, 60L * metin.length()));
        if (kalan >= 0 && kalan < ANIM_MS) {
            float p = kalan / (float) ANIM_MS;
            switch (cikis) {
                case "solma": a = Math.min(a, p); break;
                case "kayma": a = Math.min(a, p); dy += 0.15f * (1f - p); break;
                case "kuculme": a = Math.min(a, p); o *= 0.3f + 0.7f * p; break;
                default: break;
            }
        }
        return new float[]{a, o, dy, harf};
    }

    boolean animVar() {
        return !"yok".equals(giris) || !"yok".equals(cikis) || basMs > 0 || bitMs > 0;
    }

    static Katman oku(JSONObject j) {
        Katman k = new Katman();
        k.tip = j.optString("tip", YAZI);
        k.metin = j.optString("metin", "");
        k.renk = j.optInt("renk", 0xFFFFFFFF);
        k.stil = j.optString("stil", "kutu");
        k.boyut = (float) Math.max(0.5, Math.min(3, j.optDouble("boyut", 1)));
        k.x = sinir((float) j.optDouble("x", 0));
        k.y = sinir((float) j.optDouble("y", -0.75));
        k.basMs = Math.max(0, j.optLong("bas", 0));
        k.bitMs = Math.max(0, j.optLong("bit", 0));
        k.giris = j.optString("giris", "yok");
        k.cikis = j.optString("cikis", "yok");
        k.altyazi = j.optBoolean("altyazi", false);
        k.sablon = j.optBoolean("sablon", false);
        return k;
    }

    static float sinir(float v) {
        return Math.max(-0.95f, Math.min(0.95f, v));
    }

    /** Renk adı (BÖRÜ'den gelen "sarı" gibi) → renk; bilinmiyorsa beyaz. */
    static int renkAdi(String ad) {
        String[] kimlik = {"beyaz", "sari", "kirmizi", "mavi", "yesil", "pembe", "turuncu", "siyah"};
        for (int i = 0; i < kimlik.length; i++) if (kimlik[i].equals(ad)) return RENKLER[i];
        return RENKLER[0];
    }
}
