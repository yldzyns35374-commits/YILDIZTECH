package tech.yildiz.boru.video;

/**
 * 🎤 Karaoke altyazı: konuşulan kelimeyi bulur. Kelime zamanları Whisper'dan gelir (ms, klibin
 * çıktı zamanı, Katman.basMs ile aynı ölçek); yoksa ya da metin sonradan düzenlenip kelime sayısı
 * değiştiyse süre harf sayısıyla orantılı paylaştırılır. Android'e bağlı değildir.
 */
final class Karaoke {
    private Karaoke() {}

    /** Kapalı, şu anki kelime renkli, söylenenler dolar, yalnız o anki kelime. */
    static final String[] TURLER = {"yok", "vurgu", "dolum", "kelime"};
    static final String[] ADLAR = {"Kapalı", "🎤 Vurgu", "🌈 Dolum", "💬 Tek kelime"};

    static boolean gecerli(String tur) {
        for (String t : TURLER) if (t.equals(tur)) return !"yok".equals(tur);
        return false;
    }

    static String[] kelimeler(String metin) {
        String m = metin == null ? "" : metin.trim();
        return m.isEmpty() ? new String[0] : m.split("\\s+");
    }

    /** Kelime başına [bas, son] (düz dizi): harf sayısıyla orantılı. */
    static long[] tahmin(String metin, long basMs, long bitMs) {
        String[] k = kelimeler(metin);
        long[] z = new long[k.length * 2];
        if (k.length == 0) return z;
        int toplam = 0;
        for (String s : k) toplam += Math.max(1, s.length());
        long sure = Math.max(1, bitMs - basMs);
        double t = basMs;
        for (int i = 0; i < k.length; i++) {
            double pay = sure * Math.max(1, k[i].length()) / (double) toplam;
            z[i * 2] = Math.round(t);
            z[i * 2 + 1] = Math.round(t + pay);
            t += pay;
        }
        return z;
    }

    /** Geçerli kelime zamanları: kayıtlılar kelime sayısına uyuyorsa onlar, değilse tahmin. */
    static long[] zamanlar(String metin, long[] kayitli, long basMs, long bitMs) {
        int n = kelimeler(metin).length;
        if (kayitli != null && kayitli.length == n * 2 && n > 0) return kayitli;
        return tahmin(metin, basMs, bitMs);
    }

    /**
     * ms anındaki etkin kelime: konuşulan kelime; iki kelime arasındaki sessizlikte bir önceki
     * kalır. İlk kelimeden önce -1.
     */
    static int etkin(long[] zaman, long ms) {
        int etkin = -1;
        for (int i = 0; i * 2 < zaman.length; i++) {
            if (ms >= zaman[i * 2]) etkin = i;
            else break;
        }
        return etkin;
    }

    /** Vurgu rengi: yazı rengi sarıya yakınsa yeşil, değilse sarı. */
    static int vurguRengi(int yaziRengi) {
        int r = (yaziRengi >> 16) & 0xFF, g = (yaziRengi >> 8) & 0xFF, b = yaziRengi & 0xFF;
        boolean sariya = r > 200 && g > 170 && b < 120;
        return sariya ? 0xFF3EE06A : 0xFFFFD60A;
    }
}
