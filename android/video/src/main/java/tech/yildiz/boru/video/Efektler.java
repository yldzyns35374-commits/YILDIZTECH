package tech.yildiz.boru.video;

import android.graphics.Matrix;

import androidx.media3.common.Effect;
import androidx.media3.effect.Brightness;
import androidx.media3.effect.Contrast;
import androidx.media3.effect.GaussianBlur;
import androidx.media3.effect.MatrixTransformation;
import androidx.media3.effect.RgbAdjustment;
import androidx.media3.effect.RgbMatrix;
import androidx.media3.effect.ScaleAndRotateTransformation;

import java.util.ArrayList;
import java.util.List;

/**
 * ✨ Efektler ve geçişler. Zamana bağlı efektler klibin kendi zamanını kullanır: ilk görülen
 * kare sıfır kabul edilir (önizlemede ortadan oynatınca efekt oradan başlar; dışa aktarma her
 * zaman baştan olduğu için sonuç doğrudur).
 */
final class Efektler {
    private Efektler() {}

    static final String[] EFEKTLER = {"yok", "yakinlas", "uzaklas", "saga_kay", "yukari_kay", "zipla", "nabiz",
            "sarsinti", "flas", "eski_film", "ayna", "ruya", "isik", "renk_dongu", "kalp_atisi"};
    static final String[] EFEKT_ADLARI = {"Yok", "Yakınlaş", "Uzaklaş", "Sağa kay", "Yukarı kay", "Zıpla", "Nabız",
            "Sarsıntı", "Flaş", "Eski film", "Ayna", "Rüya", "Işık", "Renk döngüsü", "Kalp atışı"};
    /** Efekt panelindeki kısa açıklamalar (EFEKTLER sırasıyla). */
    static final String[] EFEKT_ACIKLAMALARI = {"", "yavaşça yaklaşan kamera", "yavaşça uzaklaşan kamera",
            "soldan sağa kayan kamera (fotoğraflara çok yakışır)", "aşağıdan yukarı kayan kamera", "ritimli zıplama",
            "ritimli büyüme", "el kamerası sarsıntısı", "klibin başında beyaz flaş", "sepya, titreyen eski film ışığı",
            "yatay çevirme", "yumuşak bulanıklık", "ritimli parlama", "renkler yavaşça döner", "iki vuruşlu kalp ritmi"};
    static final String[] GECISLER = {"yok", "kararma", "yakinlasma"};
    static final String[] GECIS_ADLARI = {"Yok", "Kararma", "Yakınlaşma"};

    private static final long GECIS_US = 400_000;

    /** Klibin yerel zamanı: ilk görülen kare 0. Geri sarılınca yeniden başlar. */
    private static final class Saat {
        private long ilk = Long.MIN_VALUE;
        long yerel(long t) {
            if (ilk == Long.MIN_VALUE || t < ilk) ilk = t;
            return t - ilk;
        }
    }

    static List<Effect> efekt(String ad, long sureUs) {
        List<Effect> l = new ArrayList<>();
        switch (ad) {
            case "yakinlas": l.add(olcek(sureUs, 1f, 1.18f)); break;
            case "uzaklas": l.add(olcek(sureUs, 1.18f, 1f)); break;
            case "nabiz": {
                Saat s = new Saat();
                l.add((MatrixTransformation) t -> {
                    float faz = (s.yerel(t) % 500_000) / 500_000f;
                    float k = 1f + 0.07f * (1f - faz) * (1f - faz);
                    Matrix m = new Matrix();
                    m.postScale(k, k);
                    return m;
                });
                break;
            }
            case "sarsinti": {
                Saat s = new Saat();
                l.add((MatrixTransformation) t -> {
                    double sn = s.yerel(t) / 1e6;
                    Matrix m = new Matrix();
                    m.postScale(1.07f, 1.07f);
                    m.postTranslate((float) (0.03 * Math.sin(sn * 2 * Math.PI * 6)),
                            (float) (0.025 * Math.cos(sn * 2 * Math.PI * 8.5)));
                    return m;
                });
                break;
            }
            case "saga_kay":
                l.add(kaydir(sureUs, -0.15f, 0f, 0.15f, 0f));
                break;
            case "yukari_kay":
                l.add(kaydir(sureUs, 0f, -0.15f, 0f, 0.15f));
                break;
            case "zipla": {
                Saat s = new Saat();
                l.add((MatrixTransformation) t -> {
                    double faz = (s.yerel(t) % 700_000) / 700_000.0;
                    float k = 1.04f + 0.06f * (float) Math.abs(Math.sin(faz * Math.PI));
                    Matrix m = new Matrix();
                    m.postScale(k, k);
                    m.postTranslate(0f, 0.05f * (float) Math.abs(Math.sin(faz * Math.PI)));
                    return m;
                });
                break;
            }
            case "flas": {
                Saat s = new Saat();
                l.add((RgbMatrix) (t, hdr) -> {
                    float w = Math.max(0f, 1f - s.yerel(t) / 350_000f);
                    return new float[]{1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, w, w, w, 1};
                });
                break;
            }
            case "eski_film": {
                l.add(renk("sepya"));
                Saat s = new Saat();
                l.add(parlaklik(t -> {
                    double sn = s.yerel(t) / 1e6;
                    return 0.9f + 0.07f * (float) Math.sin(sn * 37) + 0.05f * (float) Math.sin(sn * 91);
                }));
                l.add(new Contrast(0.15f));
                break;
            }
            case "renk_dongu": {
                Saat s = new Saat();
                l.add((RgbMatrix) (t, hdr) -> tonDondur((float) (s.yerel(t) / 1e6 * 60)));
                break;
            }
            case "kalp_atisi": {
                Saat s = new Saat();
                l.add((MatrixTransformation) t -> {
                    long y = s.yerel(t) % 1_000_000;
                    float k = 1f + 0.06f * vurus(y, 0) + 0.04f * vurus(y, 220_000);
                    Matrix m = new Matrix();
                    m.postScale(k, k);
                    return m;
                });
                break;
            }
            case "ayna":
                l.add(new ScaleAndRotateTransformation.Builder().setScale(-1f, 1f).build());
                break;
            case "ruya":
                l.add(new GaussianBlur(3f));
                l.add(new Brightness(0.08f));
                break;
            case "isik": {
                Saat s = new Saat();
                l.add(parlaklik(t -> {
                    float faz = (s.yerel(t) % 600_000) / 600_000f;
                    return 1f + 0.55f * (1f - faz) * (1f - faz) * (1f - faz);
                }));
                break;
            }
            default: break;
        }
        return l;
    }

    /** Klipler arası geçiş: girişte ve çıkışta. */
    static List<Effect> gecis(String ad, boolean giris, boolean cikis, long sureUs) {
        List<Effect> l = new ArrayList<>();
        if (!giris && !cikis) return l;
        Saat s = new Saat();
        if ("kararma".equals(ad)) {
            l.add(parlaklik(t -> {
                long y = s.yerel(t);
                float f = 1f;
                if (giris && y < GECIS_US) f = Math.min(f, y / (float) GECIS_US);
                if (cikis && sureUs - y < GECIS_US) f = Math.min(f, Math.max(0, sureUs - y) / (float) GECIS_US);
                return f;
            }));
        } else if ("yakinlasma".equals(ad)) {
            l.add((MatrixTransformation) t -> {
                long y = s.yerel(t);
                float k = 1f;
                if (giris && y < GECIS_US) k = 1f + 0.35f * (1f - y / (float) GECIS_US);
                if (cikis && sureUs - y < GECIS_US) k = 1f + 0.35f * (1f - Math.max(0, sureUs - y) / (float) GECIS_US);
                Matrix m = new Matrix();
                m.postScale(k, k);
                return m;
            });
        }
        return l;
    }

    static Effect renk(String ad) {
        switch (ad) {
            case "sepya":
                return (RgbMatrix) (t, hdr) -> new float[]{
                        0.393f, 0.349f, 0.272f, 0,
                        0.769f, 0.686f, 0.534f, 0,
                        0.189f, 0.168f, 0.131f, 0,
                        0, 0, 0, 1};
            case "sicak":
                return new RgbAdjustment.Builder().setRedScale(1.12f).setGreenScale(1.03f).setBlueScale(0.86f).build();
            case "soguk":
                return new RgbAdjustment.Builder().setRedScale(0.88f).setGreenScale(1.0f).setBlueScale(1.14f).build();
            default:
                return null;
        }
    }

    /** Kayan kamera: hafif büyütüp (kenarlar görünmesin) bir uçtan diğerine kaydırır. */
    private static MatrixTransformation kaydir(long sureUs, float x0, float y0, float x1, float y1) {
        Saat s = new Saat();
        return t -> {
            float p = Math.min(1f, s.yerel(t) / (float) Math.max(1, sureUs));
            Matrix m = new Matrix();
            m.postScale(1.2f, 1.2f);
            m.postTranslate(x0 + (x1 - x0) * p, y0 + (y1 - y0) * p);
            return m;
        };
    }

    /** Kısa bir vuruş: başlangıçtan sonraki 180 ms içinde yükselip inen 0..1 değer. */
    private static float vurus(long y, long bas) {
        long d = y - bas;
        if (d < 0 || d > 180_000) return 0f;
        return (float) Math.sin(d / 180_000.0 * Math.PI);
    }

    /** Ton döndürme (derece) için renk matrisi (sütun sıralı). */
    private static float[] tonDondur(float derece) {
        double a = Math.toRadians(derece);
        float c = (float) Math.cos(a), s = (float) Math.sin(a);
        float r0 = 0.213f + c * 0.787f - s * 0.213f, r1 = 0.715f - c * 0.715f - s * 0.715f, r2 = 0.072f - c * 0.072f + s * 0.928f;
        float g0 = 0.213f - c * 0.213f + s * 0.143f, g1 = 0.715f + c * 0.285f + s * 0.140f, g2 = 0.072f - c * 0.072f - s * 0.283f;
        float b0 = 0.213f - c * 0.213f - s * 0.787f, b1 = 0.715f - c * 0.715f + s * 0.715f, b2 = 0.072f + c * 0.928f + s * 0.072f;
        return new float[]{r0, g0, b0, 0, r1, g1, b1, 0, r2, g2, b2, 0, 0, 0, 0, 1};
    }

    private static MatrixTransformation olcek(long sureUs, float bas, float son) {
        Saat s = new Saat();
        return t -> {
            float p = Math.min(1f, s.yerel(t) / (float) Math.max(1, sureUs));
            float k = bas + (son - bas) * p;
            Matrix m = new Matrix();
            m.postScale(k, k);
            return m;
        };
    }

    interface Carpan { float deger(long t); }

    private static RgbMatrix parlaklik(Carpan c) {
        return (t, hdr) -> {
            float f = c.deger(t);
            return new float[]{f, 0, 0, 0, 0, f, 0, 0, 0, 0, f, 0, 0, 0, 0, 1};
        };
    }

    static String ad(String[] kimlikler, String[] adlar, String kimlik) {
        for (int i = 0; i < kimlikler.length; i++) if (kimlikler[i].equals(kimlik)) return adlar[i];
        return adlar[0];
    }

    static String kimlik(String[] kimlikler, String[] adlar, String ad) {
        for (int i = 0; i < adlar.length; i++) if (adlar[i].equals(ad)) return kimlikler[i];
        return kimlikler[0];
    }
}
