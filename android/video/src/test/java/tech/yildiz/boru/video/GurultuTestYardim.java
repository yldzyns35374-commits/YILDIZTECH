package tech.yildiz.boru.video;
import java.util.Random;
final class GurultuTestYardim {
    static final int HZ = 44100, G = Gurultu.Azaltici.N;
    static double rms(float[] x, int b, int s) { double t = 0; for (int i = b; i < s; i++) t += x[i] * x[i]; return Math.sqrt(t / (s - b)); }
    static double db(double a, double b) { return 20 * Math.log10(a / b); }
    static float[][] ornek(long tohum) {
        Random r = new Random(tohum);
        float[] ton = new float[3 * HZ], gur = new float[3 * HZ];
        for (int i = 0; i < ton.length; i++) {
            gur[i] = (float) (r.nextGaussian() * 0.03);
            int hece = (i - HZ) / (HZ * 3 / 10);
            boolean ses = i >= HZ && (i - HZ) % (HZ * 3 / 10) < HZ * 18 / 100;
            double f = 180 + 40 * (hece % 4);
            if (ses) ton[i] = (float) (0.3 * Math.sin(2 * Math.PI * f * i / HZ) + 0.15 * Math.sin(2 * Math.PI * 3 * f * i / HZ)
                    + 0.08 * Math.sin(2 * Math.PI * 7 * f * i / HZ));
        }
        return new float[][]{ton, gur};
    }
    static float[] isle(Gurultu.Azaltici a, float[] x) {
        a.hazirla(HZ, 1);
        float[] y = new float[x.length];
        for (int i = 0; i < x.length; i++) y[i] = a.ornek(x[i], 0);
        return y;
    }
    /** Yüksek geçiren süzgeçten geçmiş referans (süzgeç fazı karşılaştırmayı bozmasın). */
    static float[] hp(float[] x) {
        SesDegistir.Ikili f = SesDegistir.Ikili.yuksekGeciren(HZ, 80);
        float[] y = new float[x.length];
        for (int i = 0; i < x.length; i++) y[i] = f.isle(x[i]);
        return y;
    }
    /** {yalnız gürültü azalması, hece arası azalma, çıkış ses SNR, giriş ses SNR, ses düzeyi değişimi} (dB). */
    static double[] olcumler(float[] ton, float[] karisim, float[] y) {
        double gurAz = db(rms(karisim, HZ / 2, HZ), rms(y, HZ / 2 + G, HZ + G - 1000));
        int a = 2 * HZ + HZ * 9 / 100, b = 2 * HZ + HZ * 19 / 100;
        double ara = db(rms(karisim, a, b), rms(y, a + G, b + G));
        float[] ref = hp(ton), refK = hp(karisim);
        double hata = 0, hataG = 0, guc = 0, cikis = 0;
        for (int i = HZ + HZ / 2; i < 3 * HZ - G; i++) {
            hata += Math.pow(y[i + G] - ref[i], 2);
            hataG += Math.pow(refK[i] - ref[i], 2);
            guc += ref[i] * ref[i];
            cikis += y[i + G] * y[i + G];
        }
        return new double[]{gurAz, ara, 10 * Math.log10(guc / hata), 10 * Math.log10(guc / hataG), 10 * Math.log10(cikis / guc)};
    }
}
