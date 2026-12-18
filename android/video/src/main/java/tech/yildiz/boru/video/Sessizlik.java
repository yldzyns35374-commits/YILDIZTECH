package tech.yildiz.boru.video;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/**
 * 🔇 Sessiz yerleri kes: konuşmadaki duraklamaları (ve altyazısı olan kliplerde "ıı, şey" gibi
 * dolgu sözcüklerini) bulur, klibi bunlar çıkarılmış parçalara böler. Yazılar ve karaoke kelime
 * zamanları yeni parçalara taşınır. Ses telefonda çözümlenir; internet gerekmez.
 */
final class Sessizlik {
    private Sessizlik() {}

    static final String[] DUZEYLER = {"hafif", "normal", "siki"};
    static final String[] ADLAR = {"🌙 Hafif", "✂️ Normal", "⚡ Sıkı"};
    /** Bundan kısa parça bırakılmaz (titrek kesim olmasın). */
    static final long EN_AZ_PARCA_MS = 250;

    /** {en kısa sessizlik, iki yanda bırakılan pay} (ms). */
    static long[] parametre(String duzey) {
        switch (duzey == null ? "" : duzey) {
            case "hafif": return new long[]{1000, 200};
            case "siki": return new long[]{350, 70};
            default: return new long[]{600, 120};
        }
    }

    private static float db(float rms) {
        return (float) (20 * Math.log10(Math.max(1e-6, rms)));
    }

    /**
     * RMS zarfından (adimMs'lik dilimler) kesilecek sessiz aralıklar [bas, son] (ms, zarfın
     * başından). Eşik, kaydın kendi gürültü tabanı ile konuşma düzeyi arasından seçilir; ikisi
     * arasında 10 dB'den az fark varsa (sürekli müzik, gürültü) hiçbir şey kesilmez.
     */
    static List<long[]> sessizler(float[] rms, int adimMs, long enAzMs, long payMs) {
        List<long[]> sonuc = new ArrayList<>();
        int n = rms.length;
        if (n < 10) return sonuc;
        float[] d = new float[n];
        for (int i = 0; i < n; i++) d[i] = db(rms[i]);
        float[] s = d.clone();
        Arrays.sort(s);
        float taban = s[(int) (n * 0.10f)], konusma = s[Math.min(n - 1, (int) (n * 0.90f))];
        if (konusma - taban < 10f) return sonuc;
        float esik = taban + Math.max(6f, (konusma - taban) * 0.35f);
        int bas = -1;
        for (int i = 0; i <= n; i++) {
            boolean sessiz = i < n && d[i] < esik;
            if (sessiz && bas < 0) bas = i;
            if (!sessiz && bas >= 0) {
                long b = (long) bas * adimMs, e = (long) i * adimMs;
                // baştaki ve sondaki sessizlikte dış kenarda pay bırakmaya gerek yok
                long kb = bas == 0 ? 0 : b + payMs, ke = i == n ? e : e - payMs;
                if (e - b >= enAzMs && ke - kb > 0) sonuc.add(new long[]{kb, ke});
                bas = -1;
            }
        }
        return sonuc;
    }

    /** "ıı", "eee", "hımm", "şey" gibi dolgu sözcükleri. */
    static boolean dolguMu(String kelime) {
        String k = kelime == null ? "" : kelime.toLowerCase(new Locale("tr")).replaceAll("[^\\p{L}]", "");
        return k.matches("ı+|i+|e+|a+|ı*h[ıim]*m+|h[ıi]+|ee+h*|ehm*|şey+|yani+ı*|hmm+|ım+");
    }

    /** [bas, son] kaynak aralığından kesilecekler çıkarılınca kalan parçalar (birleştirilmiş, sıralı). */
    static List<long[]> korunanlar(long bas, long son, List<long[]> kesilecek) {
        List<long[]> k = new ArrayList<>();
        for (long[] a : kesilecek) if (a[1] > a[0]) k.add(new long[]{a[0], a[1]});
        k.sort((x, y) -> Long.compare(x[0], y[0]));
        List<long[]> sonuc = new ArrayList<>();
        long t = bas;
        for (long[] a : k) {
            long s = Math.max(bas, a[0]), e = Math.min(son, a[1]);
            if (e <= t) continue;
            if (s > t && s - t >= EN_AZ_PARCA_MS) sonuc.add(new long[]{t, s});
            t = Math.max(t, e);
        }
        if (son - t >= EN_AZ_PARCA_MS) sonuc.add(new long[]{t, son});
        return sonuc;
    }

    /** Toplam kaynak süresi (ms). */
    static long toplam(List<long[]> parcalar) {
        long t = 0;
        for (long[] p : parcalar) t += p[1] - p[0];
        return t;
    }

    /** Klipteki altyazıların dolgu kelimeleri: kesilecek kaynak aralıkları. */
    static List<long[]> dolgular(Klip k) {
        List<long[]> l = new ArrayList<>();
        for (Katman y : k.katmanlar) {
            if (y.kelimeler == null) continue;
            String[] w = Karaoke.kelimeler(y.metin);
            if (w.length * 2 != y.kelimeler.length) continue;
            for (int i = 0; i < w.length; i++) {
                if (!dolguMu(w[i])) continue;
                l.add(new long[]{k.basMs + k.ciktidanKaynak(y.kelimeler[i * 2]),
                        k.basMs + k.ciktidanKaynak(y.kelimeler[i * 2 + 1])});
            }
        }
        return l;
    }

    /**
     * Klibi parçalara böler (kaynak aralıkları). Hız eğrili kliplerde çağrılmamalı. Yazılar
     * kendi zamanına düşen parçalara taşınır; karaoke kelimeleri de; kesilen kelimeler yazıdan çıkar.
     */
    static List<Klip> bol(Klip k, List<long[]> parcalar) {
        List<Klip> sonuc = new ArrayList<>();
        for (int p = 0; p < parcalar.size(); p++) {
            long ps = parcalar.get(p)[0], pe = parcalar.get(p)[1];
            Klip c = k.kopya();
            c.basMs = ps;
            c.sonMs = pe;
            c.katmanlar.clear();
            boolean ilk = p == 0, son = p == parcalar.size() - 1;
            if (!ilk) c.sesGirisMs = 0;
            if (!son) { c.sesCikisMs = 0; c.gecis = "yok"; }
            for (Katman y : k.katmanlar) {
                long ys = k.basMs + k.ciktidanKaynak(y.basMs);
                long ye = k.basMs + k.ciktidanKaynak(y.bitMs > y.basMs ? y.bitMs : k.sureMs());
                long os = Math.max(ys, ps), oe = Math.min(ye, pe);
                if (oe - os < 120) continue;
                Katman n = y.kopya();
                boolean tumKlip = y.basMs == 0 && y.bitMs == 0;
                if (tumKlip) {
                    n.basMs = 0;
                    n.bitMs = 0;
                } else {
                    n.basMs = c.kaynaktanCikti(os - ps);
                    n.bitMs = Math.max(n.basMs + 100, c.kaynaktanCikti(oe - ps));
                }
                if (ys < ps) n.giris = "yok";      // yazı önceki parçada başladı
                if (ye > pe) n.cikis = "yok";      // sonraki parçada sürüyor
                if (!kelimeleriTasi(k, y, n, c, os, oe)) continue;
                c.katmanlar.add(n);
            }
            sonuc.add(c);
        }
        return sonuc;
    }

    /** Karaoke kelimelerini parçaya taşır; aralıkta kelimesi kalmayan yazı için false. */
    private static boolean kelimeleriTasi(Klip k, Katman y, Katman n, Klip c, long os, long oe) {
        if (y.kelimeler == null) return true;
        String[] w = Karaoke.kelimeler(y.metin);
        if (w.length * 2 != y.kelimeler.length) { n.kelimeler = null; return true; }
        List<String> kalan = new ArrayList<>();
        List<Long> z = new ArrayList<>();
        for (int i = 0; i < w.length; i++) {
            long ks = k.basMs + k.ciktidanKaynak(y.kelimeler[i * 2]);
            long ke = k.basMs + k.ciktidanKaynak(y.kelimeler[i * 2 + 1]);
            long orta = (ks + ke) / 2;
            if (orta < os || orta >= oe) continue;
            kalan.add(w[i]);
            z.add(c.kaynaktanCikti(Math.max(os, ks) - c.basMs));
            z.add(c.kaynaktanCikti(Math.min(oe, ke) - c.basMs));
        }
        if (kalan.isEmpty()) return false;
        n.metin = String.join(" ", kalan);
        n.kelimeler = new long[z.size()];
        for (int i = 0; i < z.size(); i++) n.kelimeler[i] = z.get(i);
        return true;
    }
}
