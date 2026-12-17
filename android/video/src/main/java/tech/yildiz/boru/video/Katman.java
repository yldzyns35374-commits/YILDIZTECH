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
        return k;
    }

    JSONObject json() throws JSONException {
        return new JSONObject().put("tip", tip).put("metin", metin).put("renk", renk).put("stil", stil)
                .put("boyut", boyut).put("x", x).put("y", y);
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
