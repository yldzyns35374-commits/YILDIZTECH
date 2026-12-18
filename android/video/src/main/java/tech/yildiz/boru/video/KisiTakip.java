package tech.yildiz.boru.video;

/**
 * 🎯 Otomatik kadraj: kişi maskelerinden yumuşak bir "sanal kamera" yolu.
 *
 * Yol düz bir dizi: [kaynakMs, x, y, kaynakMs, x, y, …]. x, y kişinin kaynak karedeki yeri
 * (-1..1; x sağa, y yukarı). Zaman dosyanın kendi zamanıdır (klip bölünse de kırpılsa da geçerli).
 * Bu sınıf Android'e bağlı değildir; JVM testleri doğrudan çalıştırır.
 */
final class KisiTakip {
    private KisiTakip() {}

    /** Kişinin kapladığı en küçük pay; altındaysa "kişi yok". */
    static final float EN_AZ_ALAN = 0.004f;
    /** Yumuşatmanın zaman sabiti (sn): kamera ani kıpırtıları izlemez. */
    static final float ZAMAN_SABITI = 0.5f;
    /** Sanal kameranın en yüksek hızı (birim/sn; kare genişliği 2 birim). */
    static final float EN_HIZLI = 0.9f;

    /**
     * Maskeden (boyut×boyut, üst satır önce, 0..1) kişinin yeri: {x, y, alan} ya da null.
     * Yatayda ağırlık merkezi; dikeyde baş tarafı önemli olduğundan kişinin tepesi ile
     * merkezi arasının ortası.
     */
    static float[] merkez(float[] maske, int boyut) {
        double top = 0, sx = 0, sy = 0;
        int ust = -1;
        for (int y = 0; y < boyut; y++) {
            for (int x = 0; x < boyut; x++) {
                float v = maske[y * boyut + x];
                if (v < 0.5f) continue;
                top += v;
                sx += v * (x + 0.5);
                sy += v * (y + 0.5);
                if (ust < 0) ust = y;
            }
        }
        float alan = (float) (top / ((double) boyut * boyut));
        if (alan < EN_AZ_ALAN) return null;
        double cx = sx / top / boyut, cy = sy / top / boyut;
        double hedefY = ((ust + 0.5) / boyut + cy) / 2;
        return new float[]{(float) (cx * 2 - 1), (float) (1 - hedefY * 2), alan};
    }

    /**
     * Ham ölçümlerden yol: boşluklar komşularla dolar, iki yönlü üstel yumuşatma (gecikmesiz)
     * ve hız sınırı uygulanır. olcumler[i] null olabilir (kişi bulunamadı).
     */
    static float[] yol(long[] zamanlar, float[][] olcumler) {
        int n = zamanlar.length;
        float[] x = new float[n], y = new float[n];
        boolean[] var = new boolean[n];
        int ilk = -1;
        for (int i = 0; i < n; i++) {
            if (olcumler[i] != null) { var[i] = true; x[i] = olcumler[i][0]; y[i] = olcumler[i][1]; if (ilk < 0) ilk = i; }
        }
        if (ilk < 0) return null;
        // boşlukları doldur: önce sondan geriye bilinen ilk değer, sonra ileri
        for (int i = ilk - 1; i >= 0; i--) { x[i] = x[i + 1]; y[i] = y[i + 1]; }
        for (int i = ilk + 1; i < n; i++) if (!var[i]) { x[i] = x[i - 1]; y[i] = y[i - 1]; }
        yumusat(zamanlar, x);
        yumusat(zamanlar, y);
        hizSinirla(zamanlar, x);
        hizSinirla(zamanlar, y);
        float[] sonuc = new float[n * 3];
        for (int i = 0; i < n; i++) {
            sonuc[i * 3] = zamanlar[i];
            sonuc[i * 3 + 1] = x[i];
            sonuc[i * 3 + 2] = y[i];
        }
        return sonuc;
    }

    private static void yumusat(long[] t, float[] d) {
        for (int yon = 0; yon < 2; yon++) {
            int bas = yon == 0 ? 1 : d.length - 2, adim = yon == 0 ? 1 : -1;
            for (int i = bas; i >= 0 && i < d.length; i += adim) {
                float dt = Math.abs(t[i] - t[i - adim]) / 1000f;
                float a = 1f - (float) Math.exp(-dt / ZAMAN_SABITI);
                d[i] = d[i - adim] + a * (d[i] - d[i - adim]);
            }
        }
    }

    private static void hizSinirla(long[] t, float[] d) {
        for (int i = 1; i < d.length; i++) {
            float sinir = EN_HIZLI * Math.max(0, t[i] - t[i - 1]) / 1000f;
            d[i] = Math.max(d[i - 1] - sinir, Math.min(d[i - 1] + sinir, d[i]));
        }
    }

    /** Yolun kaynakMs anındaki yeri {x, y} (doğrusal ara değer; uçlarda sabit). */
    static float[] konum(float[] yol, long kaynakMs) {
        int n = yol.length / 3;
        if (n == 0) return new float[]{0, 0};
        if (kaynakMs <= yol[0]) return new float[]{yol[1], yol[2]};
        for (int i = 1; i < n; i++) {
            float t1 = yol[i * 3];
            if (kaynakMs <= t1) {
                float t0 = yol[i * 3 - 3];
                float a = t1 > t0 ? (kaynakMs - t0) / (t1 - t0) : 1f;
                return new float[]{yol[i * 3 - 2] + a * (yol[i * 3 + 1] - yol[i * 3 - 2]),
                        yol[i * 3 - 1] + a * (yol[i * 3 + 2] - yol[i * 3 - 1])};
            }
        }
        return new float[]{yol[n * 3 - 2], yol[n * 3 - 1]};
    }

    /**
     * Kişiyi ortaya getiren kadraj kaydırması (Klip.kadrajX/Y birimiyle), çerçeve dışına
     * taşmadan. kx, ky: kaynağın çıktı çerçevesine sığdırılmış payı (sığdırmada 1'den küçük
     * olan kenar; ör. yatay video 9:16'da yatayda 1, dikeyde 0.32).
     */
    static float[] kaydirma(float x, float y, float olcek, float kx, float ky, boolean aynaYatay, boolean aynaDikey) {
        if (aynaYatay) x = -x;
        if (aynaDikey) y = -y;
        float px = -olcek * x * kx, py = -olcek * y * ky;
        float payX = Math.max(0, olcek * kx - 1), payY = Math.max(0, olcek * ky - 1);
        return new float[]{Math.max(-payX, Math.min(payX, px)), Math.max(-payY, Math.min(payY, py))};
    }

    /** Kaynağın (en×boy) çıktı çerçevesine (cEn×cBoy) sığdırılınca kapladığı pay {kx, ky}. */
    static float[] sigdirmaPayi(int en, int boy, int cEn, int cBoy) {
        float kaynak = en / (float) Math.max(1, boy), cikti = cEn / (float) Math.max(1, cBoy);
        return kaynak >= cikti ? new float[]{1f, cikti / kaynak} : new float[]{kaynak / cikti, 1f};
    }

    /** Ölçüm zamanları: her 200 ms, en çok 300 nokta. */
    static long[] ornekZamanlari(long basMs, long sonMs) {
        long sure = Math.max(1, sonMs - basMs);
        int n = (int) Math.max(2, Math.min(300, sure / 200 + 1));
        long[] t = new long[n];
        for (int i = 0; i < n; i++) t[i] = basMs + sure * i / (n - 1);
        return t;
    }
}
