package tech.yildiz.boru.video;

import androidx.media3.common.audio.AudioProcessor;

import java.util.ArrayList;
import java.util.List;

/**
 * 🧹 Gürültü azaltma: uğultu, cızırtı, fan ve rüzgâr gibi sürekli arka plan seslerini kısar.
 *
 * <p>Kısa zamanlı Fourier dönüşümü (512 örnek, %50 örtüşme, kök-Hann pencere) ile her frekans
 * bandının gürültü tabanı kendiliğinden öğrenilir (en düşük düzey izlenir, konuşma tabanı
 * yükseltmez). Tabanın üstünde kalan ses korunur, tabana yakın bileşenler kısılır (spektral
 * çıkarma, karar yönlendirmeli Wiener kazancı). "Müzikal gürültü" denen cıvıltı bu yöntemle
 * ve frekansta yumuşatmayla önlenir. 80 Hz altı uğultu ayrıca yüksek geçiren süzgeçle atılır.
 *
 * <p>İnternet ya da model gerekmez; dışa aktarmada telefonun kendisinde çalışır.
 */
final class Gurultu {
    private Gurultu() {}

    static final String[] DUZEYLER = {"yok", "hafif", "guclu"};
    static final String[] ADLAR = {"Kapalı", "🌬️ Hafif", "🧹 Güçlü"};

    static boolean etkisiz(String duzey) {
        return duzey == null || "yok".equals(duzey) || !java.util.Arrays.asList(DUZEYLER).contains(duzey);
    }

    /** Dışa aktarma zincirine eklenecek işlemci (kapalıysa boş liste). */
    static List<AudioProcessor> islemciler(String duzey) {
        List<AudioProcessor> l = new ArrayList<>();
        if (!etkisiz(duzey)) l.add(new SesDegistir.Islemci(new Azaltici("guclu".equals(duzey))));
        return l;
    }

    /** Örnek örnek çalışan, kanal başına durumlu spektral gürültü azaltıcı. Gecikme: {@link #N} örnek. */
    static final class Azaltici extends SesDegistir.Dsp {
        static final int N = 512, H = N / 2, B = N / 2 + 1;
        private static final float[] PENCERE = new float[N];
        private static final float[] COS = new float[N / 2], SIN = new float[N / 2];

        static {
            for (int i = 0; i < N; i++) PENCERE[i] = (float) Math.sqrt(0.5 - 0.5 * Math.cos(2 * Math.PI * i / N));
            for (int i = 0; i < N / 2; i++) {
                COS[i] = (float) Math.cos(2 * Math.PI * i / N);
                SIN[i] = (float) -Math.sin(2 * Math.PI * i / N);
            }
        }

        /** Taban tahmininin ortalamaya düzeltmesi ve karede yükselme hızı (~1,5 dB/sn). */
        static final float YUKSELIS = 1.002f;

        /** Aşırı çıkarma katsayısı ve en düşük kazanç (gürültü ne kadar kısılır). */
        final float asiri, taban, sapma;
        private Kanal[] kanallar;

        Azaltici(boolean guclu) {
            this(1.8f, guclu ? 2f : 1f, guclu ? 0.06f : 0.2f);
        }

        Azaltici(float sapma, float asiri, float taban) {
            this.asiri = asiri;
            this.taban = taban;
            this.sapma = sapma;
        }

        @Override void sifirla() {
            kanallar = new Kanal[kanal];
            for (int k = 0; k < kanal; k++) kanallar[k] = new Kanal(hz);
        }

        @Override float ornek(float x, int k) {
            return kanallar[k].ornek(x);
        }

        private final class Kanal {
            final float[] giris = new float[N], ola = new float[N], hazir = new float[H];
            final float[] re = new float[N], im = new float[N];
            final float[] gurultu = new float[B], kazanc = new float[B], ham = new float[B], duzgun = new float[B], temiz = new float[B];
            final SesDegistir.Ikili yuksek;
            int dolu, kare;

            Kanal(int hz) {
                yuksek = SesDegistir.Ikili.yuksekGeciren(hz, 80);
                java.util.Arrays.fill(kazanc, 1f);
            }

            float ornek(float x) {
                float cikti = hazir[dolu];
                giris[H + dolu] = yuksek.isle(x);
                if (++dolu == H) {
                    kareIsle();
                    dolu = 0;
                }
                return cikti;
            }

            private void kareIsle() {
                for (int i = 0; i < N; i++) {
                    re[i] = giris[i] * PENCERE[i];
                    im[i] = 0f;
                }
                fft(re, im, false);
                for (int b = 0; b < B; b++) {
                    float p = re[b] * re[b] + im[b] * im[b] + 1e-12f;
                    // yumuşatılmış güç; tabanı onun en düşüğü (yavaşça yükselir, konuşma tabanı itmez)
                    duzgun[b] = kare == 0 ? p : 0.8f * duzgun[b] + 0.2f * p;
                    if (kare == 0 || duzgun[b] < gurultu[b]) gurultu[b] = duzgun[b];
                    else gurultu[b] = Math.min(duzgun[b], gurultu[b] * YUKSELIS);
                    // en düşük düzey ortalamanın altında kalır: sapma ile ortalamaya getirilir
                    float n = sapma * gurultu[b];
                    // karar yönlendirmeli önsel SNR (Ephraim–Malah): önceki karenin temiz gücünü hatırlar
                    float sonsal = p / n;
                    float onsel = kare == 0 ? Math.max(sonsal - 1f, 0f)
                            : 0.96f * temiz[b] / n + 0.04f * Math.max(sonsal - 1f, 0f);
                    ham[b] = Math.max(taban, onsel / (onsel + asiri));  // aşırı çıkarmalı Wiener kazancı
                    temiz[b] = ham[b] * ham[b] * p;
                }
                kare++;
                for (int b = 0; b < B; b++) {
                    // frekansta hafif yumuşatma (tek banttaki cıvıltıyı önler)
                    kazanc[b] = (ham[Math.max(0, b - 1)] + 2f * ham[b] + ham[Math.min(B - 1, b + 1)]) * 0.25f;
                    float kz = kare <= 2 ? 1f : kazanc[b];  // ilk karelerde taban henüz öğrenilmedi
                    re[b] *= kz;
                    im[b] *= kz;
                    if (b > 0 && b < N / 2) {
                        re[N - b] = re[b];
                        im[N - b] = -im[b];
                    }
                }
                fft(re, im, true);
                for (int i = 0; i < N; i++) ola[i] += re[i] * PENCERE[i];
                System.arraycopy(ola, 0, hazir, 0, H);
                System.arraycopy(ola, H, ola, 0, H);
                java.util.Arrays.fill(ola, H, N, 0f);
                System.arraycopy(giris, H, giris, 0, H);
            }
        }

        /** Yerinde radix-2 karmaşık FFT; ters dönüşüm 1/N ile ölçeklenir. */
        static void fft(float[] re, float[] im, boolean ters) {
            int n = re.length;
            for (int i = 1, j = 0; i < n; i++) {
                int bit = n >> 1;
                for (; (j & bit) != 0; bit >>= 1) j ^= bit;
                j ^= bit;
                if (i < j) {
                    float t = re[i]; re[i] = re[j]; re[j] = t;
                    t = im[i]; im[i] = im[j]; im[j] = t;
                }
            }
            for (int boy = 2; boy <= n; boy <<= 1) {
                int adim = n / boy;
                for (int i = 0; i < n; i += boy) {
                    for (int k = 0; k < boy / 2; k++) {
                        float c = COS[k * adim], s = ters ? -SIN[k * adim] : SIN[k * adim];
                        int a = i + k, b = a + boy / 2;
                        float tr = re[b] * c - im[b] * s, ti = re[b] * s + im[b] * c;
                        re[b] = re[a] - tr;
                        im[b] = im[a] - ti;
                        re[a] += tr;
                        im[a] += ti;
                    }
                }
            }
            if (ters) for (int i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
        }
    }
}
