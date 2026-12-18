package tech.yildiz.boru.video;

import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.IntStream;

/**
 * 🧠 Küçük, saf Java sinir ağı çalıştırıcısı (yerel kütüphane, internet, izin gerekmez).
 *
 * <p>araclar/model_donustur.py'nin ürettiği "BNN1" dosyasını okur. Yalnızca kişi ayırma
 * modelinin (MediaPipe selfie segmenter, Apache 2.0) kullandığı işlemler vardır: evrişim,
 * derinlemesine evrişim, toplama/çarpma (kanal yayınlı), hard-swish, ReLU, sigmoid, genel
 * ortalama havuzlama, çift doğrusal büyütme ve 2×2 ters evrişim. Tensörler NHWC (yığın 1),
 * hesap float32. Satırlar çekirdekler arasında paylaştırılır.
 */
final class Sinir {
    static final int EVRISIM = 1, DERIN = 2, TOPLA = 3, CARP = 4, HSWISH = 5, RELU = 6, SIGMOID = 7,
            ORT_HAVUZ = 8, BUYUT = 9, TERS_EVRISIM = 10;

    private final int[][] sekil;
    private final float[][] deger;
    private final int[][] tamsayi;
    private final List<int[][]> islemler = new ArrayList<>();  // {kod}, girişler, çıkışlar, parametreler
    final int giris, cikis;

    private Sinir(DataInputStream d) throws IOException {
        byte[] imza = new byte[4];
        d.readFully(imza);
        if (!"BNN1".equals(new String(imza, java.nio.charset.StandardCharsets.US_ASCII))) {
            throw new IOException("model biçimi tanınmadı");
        }
        int n = oku(d);
        sekil = new int[n][];
        deger = new float[n][];
        tamsayi = new int[n][];
        for (int t = 0; t < n; t++) {
            int r = oku(d);
            sekil[t] = new int[r];
            for (int i = 0; i < r; i++) sekil[t][i] = oku(d);
            int tur = oku(d), adet = oku(d);
            if (tur == 1) {
                float[] f = new float[adet];
                for (int i = 0; i < adet; i++) f[i] = yarim(okuKisa(d));
                deger[t] = f;
            } else if (tur == 3) {
                int[] v = new int[adet];
                for (int i = 0; i < adet; i++) v[i] = oku(d);
                tamsayi[t] = v;
            } else if (tur != 0) {
                throw new IOException("bilinmeyen tensör türü " + tur);
            }
        }
        int m = oku(d);
        for (int k = 0; k < m; k++) {
            int[] kod = {oku(d)};
            int[] gir = new int[oku(d)];
            for (int i = 0; i < gir.length; i++) gir[i] = oku(d);
            int[] cik = new int[oku(d)];
            for (int i = 0; i < cik.length; i++) cik[i] = oku(d);
            int[] p = new int[oku(d)];
            for (int i = 0; i < p.length; i++) p[i] = oku(d);
            islemler.add(new int[][]{kod, gir, cik, p});
        }
        giris = oku(d);
        cikis = oku(d);
        // ara tensörler bir kez ayrılır, her karede yeniden kullanılır
        for (int t = 0; t < n; t++) if (deger[t] == null && tamsayi[t] == null) deger[t] = new float[boyut(t)];
    }

    static Sinir oku(InputStream girdi) throws IOException {
        try (DataInputStream d = new DataInputStream(new java.io.BufferedInputStream(girdi, 1 << 16))) {
            return new Sinir(d);
        }
    }

    int[] sekil(int t) {
        return sekil[t].clone();
    }

    /** Girişi (NHWC, 0..1) verip ağı çalıştırır; dönen dizi ağa aittir, bir sonraki çağrıda değişir. */
    float[] calistir(float[] veri) {
        float[] g = deger[giris];
        if (veri.length != g.length) throw new IllegalArgumentException("giriş boyu " + g.length + " olmalı");
        System.arraycopy(veri, 0, g, 0, g.length);
        for (int[][] op : islemler) isle(op[0][0], op[1], op[2][0], op[3]);
        return deger[cikis];
    }

    // ------------------------------------------------------------------ işlemler

    private void isle(int kod, int[] g, int c, int[] p) {
        switch (kod) {
            case EVRISIM: evrisim(g[0], g[1], g.length > 2 ? g[2] : -1, c, p); break;
            case DERIN: derin(g[0], g[1], g.length > 2 ? g[2] : -1, c, p); break;
            case TOPLA: ikili(g[0], g[1], c, false, p[0]); break;
            case CARP: ikili(g[0], g[1], c, true, p[0]); break;
            case HSWISH: tekli(g[0], c, 0); break;
            case RELU: tekli(g[0], c, 1); break;
            case SIGMOID: tekli(g[0], c, 2); break;
            case ORT_HAVUZ: havuz(g[0], c, p); break;
            case BUYUT: buyut(g[0], c, p[0] != 0, p[1] != 0); break;
            case TERS_EVRISIM: tersEvrisim(g[0], g[1], g[2], c, p); break;
            default: throw new IllegalStateException("bilinmeyen işlem " + kod);
        }
    }

    static float etkin(float x, int a) {
        switch (a) {
            case 1: return Math.max(0f, x);
            case 2: return Math.max(-1f, Math.min(1f, x));
            case 3: return Math.max(0f, Math.min(6f, x));
            default: return x;
        }
    }

    /** SAME dolgusunda baştaki dolgu (TFLite kuralı). */
    static int dolgu(boolean ayni, int giris, int cikis, int adim, int cekirdek, int genisleme) {
        if (!ayni) return 0;
        int etkin = (cekirdek - 1) * genisleme + 1;
        return Math.max(0, ((cikis - 1) * adim + etkin - giris)) / 2;
    }

    private void evrisim(int gi, int ag, int sa, int ci, int[] p) {
        int[] s = sekil[gi], o = sekil[ci], k = sekil[ag];
        int H = s[1], W = s[2], C = s[3], OH = o[1], OW = o[2], OC = o[3], KH = k[1], KW = k[2];
        int sx = p[1], sy = p[2], akt = p[3], dx = Math.max(1, p[4]), dy = Math.max(1, p[5]);
        int py = dolgu(p[0] == 0, H, OH, sy, KH, dy), px = dolgu(p[0] == 0, W, OW, sx, KW, dx);
        float[] in = deger[gi], w = deger[ag], b = sa >= 0 ? deger[sa] : null, out = deger[ci];
        boolean birebir = KH == 1 && KW == 1 && sx == 1 && sy == 1;
        IntStream.range(0, OH).parallel().forEach(y -> {
            float[] top = new float[OC];
            for (int x = 0; x < OW; x++) {
                int ob = (y * OW + x) * OC;
                if (birebir) {
                    int ib = (y * W + x) * C;
                    for (int oc = 0; oc < OC; oc++) {
                        float t = b != null ? b[oc] : 0f;
                        int wb = oc * C;
                        for (int ic = 0; ic < C; ic++) t += in[ib + ic] * w[wb + ic];
                        out[ob + oc] = etkin(t, akt);
                    }
                    continue;
                }
                for (int oc = 0; oc < OC; oc++) top[oc] = b != null ? b[oc] : 0f;
                for (int ky = 0; ky < KH; ky++) {
                    int iy = y * sy - py + ky * dy;
                    if (iy < 0 || iy >= H) continue;
                    for (int kx = 0; kx < KW; kx++) {
                        int ix = x * sx - px + kx * dx;
                        if (ix < 0 || ix >= W) continue;
                        int ib = (iy * W + ix) * C;
                        for (int oc = 0; oc < OC; oc++) {
                            int wb = ((oc * KH + ky) * KW + kx) * C;
                            float t = 0f;
                            for (int ic = 0; ic < C; ic++) t += in[ib + ic] * w[wb + ic];
                            top[oc] += t;
                        }
                    }
                }
                for (int oc = 0; oc < OC; oc++) out[ob + oc] = etkin(top[oc], akt);
            }
        });
    }

    private void derin(int gi, int ag, int sa, int ci, int[] p) {
        int[] s = sekil[gi], o = sekil[ci], k = sekil[ag];
        int H = s[1], W = s[2], C = s[3], OH = o[1], OW = o[2], OC = o[3], KH = k[1], KW = k[2];
        int sx = p[1], sy = p[2], akt = p[3], dx = Math.max(1, p[4]), dy = Math.max(1, p[5]), carpan = Math.max(1, p[6]);
        int py = dolgu(p[0] == 0, H, OH, sy, KH, dy), px = dolgu(p[0] == 0, W, OW, sx, KW, dx);
        float[] in = deger[gi], w = deger[ag], b = sa >= 0 ? deger[sa] : null, out = deger[ci];
        IntStream.range(0, OH).parallel().forEach(y -> {
            for (int x = 0; x < OW; x++) {
                int ob = (y * OW + x) * OC;
                for (int oc = 0; oc < OC; oc++) {
                    int ic = oc / carpan;
                    float t = b != null ? b[oc] : 0f;
                    for (int ky = 0; ky < KH; ky++) {
                        int iy = y * sy - py + ky * dy;
                        if (iy < 0 || iy >= H) continue;
                        for (int kx = 0; kx < KW; kx++) {
                            int ix = x * sx - px + kx * dx;
                            if (ix < 0 || ix >= W) continue;
                            t += in[(iy * W + ix) * C + ic] * w[(ky * KW + kx) * OC + oc];
                        }
                    }
                    out[ob + oc] = etkin(t, akt);
                }
            }
        });
    }

    /** Toplama/çarpma; ikinci giriş aynı boyda ya da son eksende (kanal) yayınlı olabilir. */
    private void ikili(int a, int b, int c, boolean carp, int akt) {
        float[] x = deger[a], y = deger[b], z = deger[c];
        if (x.length < y.length) { float[] t = x; x = y; y = t; }
        int ny = y.length;
        for (int i = 0; i < z.length; i++) {
            float v = y[ny == x.length ? i : i % ny];
            z[i] = etkin(carp ? x[i] * v : x[i] + v, akt);
        }
    }

    private void tekli(int a, int c, int tur) {
        float[] x = deger[a], z = deger[c];
        for (int i = 0; i < z.length; i++) {
            float v = x[i];
            z[i] = tur == 0 ? v * Math.max(0f, Math.min(6f, v + 3f)) / 6f
                    : tur == 1 ? Math.max(0f, v) : (float) (1.0 / (1.0 + Math.exp(-v)));
        }
    }

    private void havuz(int gi, int ci, int[] p) {
        int[] s = sekil[gi], o = sekil[ci];
        int H = s[1], W = s[2], C = s[3], OH = o[1], OW = o[2];
        int sx = p[1], sy = p[2], fw = p[3], fh = p[4], akt = p[5];
        int py = dolgu(p[0] == 0, H, OH, sy, fh, 1), px = dolgu(p[0] == 0, W, OW, sx, fw, 1);
        float[] in = deger[gi], out = deger[ci];
        for (int y = 0; y < OH; y++) {
            for (int x = 0; x < OW; x++) {
                for (int c = 0; c < C; c++) {
                    double t = 0;
                    int n = 0;
                    for (int ky = 0; ky < fh; ky++) {
                        int iy = y * sy - py + ky;
                        if (iy < 0 || iy >= H) continue;
                        for (int kx = 0; kx < fw; kx++) {
                            int ix = x * sx - px + kx;
                            if (ix < 0 || ix >= W) continue;
                            t += in[(iy * W + ix) * C + c];
                            n++;
                        }
                    }
                    out[(y * OW + x) * C + c] = etkin((float) (t / Math.max(1, n)), akt);
                }
            }
        }
    }

    /** TFLite RESIZE_BILINEAR (align_corners / half_pixel_centers kuralları birebir). */
    private void buyut(int gi, int ci, boolean kose, boolean yarim) {
        int[] s = sekil[gi], o = sekil[ci];
        int H = s[1], W = s[2], C = s[3], OH = o[1], OW = o[2];
        float oy = kose && OH > 1 ? (H - 1f) / (OH - 1f) : H / (float) OH;
        float ox = kose && OW > 1 ? (W - 1f) / (OW - 1f) : W / (float) OW;
        float[] in = deger[gi], out = deger[ci];
        IntStream.range(0, OH).parallel().forEach(y -> {
            float fy = yarim ? (y + 0.5f) * oy - 0.5f : y * oy;
            int y0 = Math.max((int) Math.floor(fy), 0), y1 = Math.min((int) Math.ceil(fy), H - 1);
            float ay = fy - y0;
            for (int x = 0; x < OW; x++) {
                float fx = yarim ? (x + 0.5f) * ox - 0.5f : x * ox;
                int x0 = Math.max((int) Math.floor(fx), 0), x1 = Math.min((int) Math.ceil(fx), W - 1);
                float ax = fx - x0;
                int ob = (y * OW + x) * C;
                for (int c = 0; c < C; c++) {
                    out[ob + c] = in[(y0 * W + x0) * C + c] * (1 - ay) * (1 - ax)
                            + in[(y1 * W + x0) * C + c] * ay * (1 - ax)
                            + in[(y0 * W + x1) * C + c] * (1 - ay) * ax
                            + in[(y1 * W + x1) * C + c] * ay * ax;
                }
            }
        });
    }

    /** MediaPipe Convolution2DTransposeBias: ağırlık [OC, KH, KW, IC], SAME dolgu. */
    private void tersEvrisim(int gi, int ag, int sa, int ci, int[] p) {
        int[] s = sekil[gi], o = sekil[ci], k = sekil[ag];
        int H = s[1], W = s[2], C = s[3], OH = o[1], OW = o[2], OC = o[3], KH = k[1], KW = k[2];
        int sx = p[1], sy = p[2];
        int py = p[0] == 1 ? Math.max(0, (H - 1) * sy + KH - OH) / 2 : 0;
        int px = p[0] == 1 ? Math.max(0, (W - 1) * sx + KW - OW) / 2 : 0;
        float[] in = deger[gi], w = deger[ag], b = deger[sa], out = deger[ci];
        for (int i = 0; i < out.length; i++) out[i] = b[i % OC];
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) {
                int ib = (y * W + x) * C;
                for (int ky = 0; ky < KH; ky++) {
                    int oy = y * sy + ky - py;
                    if (oy < 0 || oy >= OH) continue;
                    for (int kx = 0; kx < KW; kx++) {
                        int ox = x * sx + kx - px;
                        if (ox < 0 || ox >= OW) continue;
                        for (int oc = 0; oc < OC; oc++) {
                            int wb = ((oc * KH + ky) * KW + kx) * C;
                            float t = 0f;
                            for (int ic = 0; ic < C; ic++) t += in[ib + ic] * w[wb + ic];
                            out[(oy * OW + ox) * OC + oc] += t;
                        }
                    }
                }
            }
        }
    }

    // ------------------------------------------------------------------ yardımcılar

    private int boyut(int t) {
        int n = 1;
        for (int v : sekil[t]) n *= Math.max(1, v);
        return n;
    }

    private static int oku(DataInputStream d) throws IOException {
        return Integer.reverseBytes(d.readInt());
    }

    private static int okuKisa(DataInputStream d) throws IOException {
        return Short.reverseBytes(d.readShort()) & 0xFFFF;
    }

    /** IEEE 754 yarım duyarlıklı sayıyı float'a çevirir (API 26'da Half sınıfı yok). */
    static float yarim(int h) {
        int isaret = (h >>> 15) & 1, us = (h >>> 10) & 0x1F, kesir = h & 0x3FF;
        float v;
        if (us == 0) v = kesir * (float) Math.pow(2, -24);
        else if (us == 31) v = kesir == 0 ? Float.POSITIVE_INFINITY : Float.NaN;
        else v = Float.intBitsToFloat(((us - 15 + 127) << 23) | (kesir << 13));
        return isaret == 1 ? -v : v;
    }
}
