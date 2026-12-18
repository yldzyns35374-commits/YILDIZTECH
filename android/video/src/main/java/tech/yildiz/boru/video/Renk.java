package tech.yildiz.boru.video;

import android.graphics.ColorMatrix;

import androidx.media3.common.Effect;
import androidx.media3.effect.RgbMatrix;

/**
 * 🎨 Renk: filtre (yoğunluğuyla) ve ince ayarlar (parlaklık, kontrast, doygunluk, sıcaklık, ton)
 * tek bir 4x4 renk matrisinde birleşir. Aynı matris dışa aktarmada (Media3 RgbMatrix) ve basit
 * önizlemede (Android ColorMatrix) kullanılır; önizleme ile sonuç birbirini tutar.
 *
 * <p>Matris sütun sıralıdır (OpenGL): çıktı = M · (r, g, b, 1); 12–14. öğeler ötelemedir (0..1).
 */
final class Renk {
    private Renk() {}

    static final String[] FILTRELER = {"yok", "siyah_beyaz", "sepya", "sicak", "soguk", "canli", "soluk",
            "parlak", "kontrast", "negatif", "sinema", "gece", "pastel", "altin"};
    static final String[] FILTRE_ADLARI = {"Yok", "Siyah beyaz", "Sepya", "Sıcak", "Soğuk", "Canlı", "Soluk",
            "Parlak", "Kontrast", "Negatif", "Sinema", "Gece mavisi", "Pastel", "Altın saat"};

    /** İnce ayarların adları ve aralıkları (Klip.ayar dizisinin sırasıyla). */
    static final String[] AYARLAR = {"parlaklik", "kontrast", "doygunluk", "sicaklik", "ton", "solgunluk", "vinyet"};
    static final String[] AYAR_ADLARI = {"Parlaklık", "Kontrast", "Doygunluk", "Sıcaklık", "Renk tonu", "Solgunluk", "Vinyet"};

    static float[] birim() {
        return new float[]{1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1};
    }

    /** a · b (ikisi de sütun sıralı 4x4). */
    static float[] carp(float[] a, float[] b) {
        float[] c = new float[16];
        for (int sut = 0; sut < 4; sut++) {
            for (int sat = 0; sat < 4; sat++) {
                float t = 0;
                for (int k = 0; k < 4; k++) t += a[k * 4 + sat] * b[sut * 4 + k];
                c[sut * 4 + sat] = t;
            }
        }
        return c;
    }

    /** Birim matris ile m arasında karışım (filtre yoğunluğu). */
    static float[] karistir(float[] m, float guc) {
        float[] b = birim(), c = new float[16];
        for (int i = 0; i < 16; i++) c[i] = b[i] + (m[i] - b[i]) * guc;
        return c;
    }

    private static float[] olcek(float r, float g, float b) {
        return new float[]{r, 0, 0, 0, 0, g, 0, 0, 0, 0, b, 0, 0, 0, 0, 1};
    }

    private static float[] otele(float d) {
        float[] m = birim();
        m[12] = d;
        m[13] = d;
        m[14] = d;
        return m;
    }

    /** Doygunluk: 0 = gri, 1 = olduğu gibi, >1 = canlı. */
    static float[] doygunluk(float s) {
        float lr = 0.2126f, lg = 0.7152f, lb = 0.0722f;
        float a = (1 - s);
        return new float[]{
                a * lr + s, a * lr, a * lr, 0,
                a * lg, a * lg + s, a * lg, 0,
                a * lb, a * lb, a * lb + s, 0,
                0, 0, 0, 1};
    }

    /** Kontrast: 1 = olduğu gibi; orta gri (0.5) etrafında. */
    static float[] kontrast(float k) {
        float[] m = olcek(k, k, k);
        float d = 0.5f * (1 - k);
        m[12] = d;
        m[13] = d;
        m[14] = d;
        return m;
    }

    static float[] filtre(String ad) {
        switch (ad == null ? "yok" : ad) {
            case "siyah_beyaz": return doygunluk(0f);
            case "sepya": return new float[]{
                    0.393f, 0.349f, 0.272f, 0,
                    0.769f, 0.686f, 0.534f, 0,
                    0.189f, 0.168f, 0.131f, 0,
                    0, 0, 0, 1};
            case "sicak": return olcek(1.12f, 1.03f, 0.86f);
            case "soguk": return olcek(0.88f, 1.0f, 1.14f);
            case "canli": return doygunluk(1.45f);
            case "soluk": return carp(otele(0.04f), doygunluk(0.5f));
            case "parlak": return otele(0.12f);
            case "kontrast": return kontrast(1.35f);
            case "negatif": {
                float[] m = olcek(-1, -1, -1);
                m[12] = 1;
                m[13] = 1;
                m[14] = 1;
                return m;
            }
            // sinema: gölgeler camgöbeği, ışıklar turuncu (teal & orange), hafif kontrast
            case "sinema": return carp(kontrast(1.15f), new float[]{
                    1.08f, -0.02f, -0.06f, 0,
                    0.02f, 1.0f, 0.04f, 0,
                    -0.06f, 0.02f, 1.05f, 0,
                    -0.02f, 0.01f, 0.03f, 1});
            case "gece": return carp(olcek(0.8f, 0.92f, 1.2f), doygunluk(0.7f));
            case "pastel": return carp(otele(0.08f), carp(kontrast(0.82f), doygunluk(0.75f)));
            case "altin": return carp(olcek(1.15f, 1.02f, 0.8f), carp(otele(0.02f), doygunluk(1.15f)));
            default: return birim();
        }
    }

    /**
     * Klibin son renk matrisi: önce filtre (yoğunluğuyla), sonra ince ayarlar.
     * ayar: {parlaklık, kontrast, doygunluk, sıcaklık, ton (derece/180), solgunluk}, her biri -1..1.
     */
    static float[] matris(String filtreAdi, float guc, float[] ayar) {
        float[] m = karistir(filtre(filtreAdi), Math.max(0f, Math.min(1f, guc)));
        if (ayar == null) return m;
        float p = deger(ayar, 0), k = deger(ayar, 1), s = deger(ayar, 2), w = deger(ayar, 3),
                ton = deger(ayar, 4), sol = deger(ayar, 5);
        if (w != 0) m = carp(olcek(1 + 0.18f * w, 1 + 0.04f * w, 1 - 0.18f * w), m);
        if (ton != 0) m = carp(Efektler.tonMatrisi(ton * 180f), m);
        if (s != 0) m = carp(doygunluk(1 + s * (s > 0 ? 0.9f : 1f)), m);
        if (k != 0) m = carp(kontrast(1 + k * (k > 0 ? 0.8f : 0.6f)), m);
        if (sol != 0) m = carp(carp(otele(0.12f * sol), kontrast(1 - 0.3f * sol)), m);
        if (p != 0) m = carp(otele(0.3f * p), m);
        return m;
    }

    private static float deger(float[] a, int i) {
        return i < a.length ? Math.max(-1f, Math.min(1f, a[i])) : 0f;
    }

    static boolean birimMi(float[] m) {
        float[] b = birim();
        for (int i = 0; i < 16; i++) if (Math.abs(m[i] - b[i]) > 1e-4f) return false;
        return true;
    }

    /** Dışa aktarma için Media3 efekti (birimse null). */
    static Effect efekt(float[] m) {
        if (birimMi(m)) return null;
        float[] kopya = m.clone();
        return (RgbMatrix) (t, hdr) -> kopya;
    }

    /** ◆ Renk geçişi: klip boyunca ayarlar başlangıçtan bitişe kayar (sureUs: klibin çıktı süresi). */
    static Effect gecisEfekti(Klip k, long sureUs) {
        Efektler.Saat s = new Efektler.Saat();
        long sure = Math.max(1, sureUs);
        return (RgbMatrix) (t, hdr) -> k.renkMatrisi(s.yerel(t) / (float) sure);
    }

    /** Basit önizleme için Android ColorMatrix (satır sıralı 4x5, öteleme 0..255). */
    static ColorMatrix androidMatrisi(float[] m) {
        float[] a = new float[20];
        for (int sat = 0; sat < 3; sat++) {
            for (int sut = 0; sut < 3; sut++) a[sat * 5 + sut] = m[sut * 4 + sat];
            a[sat * 5 + 3] = 0;
            a[sat * 5 + 4] = m[12 + sat] * 255f;
        }
        a[18] = 1;
        return new ColorMatrix(a);
    }
}
