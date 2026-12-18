package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Color;
import android.opengl.GLES20;

import androidx.media3.common.VideoFrameProcessingException;
import androidx.media3.common.util.GlProgram;
import androidx.media3.common.util.GlUtil;
import androidx.media3.common.util.Size;
import androidx.media3.effect.BaseGlShaderProgram;
import androidx.media3.effect.GlEffect;
import androidx.media3.effect.GlShaderProgram;

/**
 * 🧪 BÖRÜ'nün kendi GPU efektleri (OpenGL ES 2 gölgelendirici):
 * <ul>
 *   <li><b>Yeşil perde</b>: seçilen rengi saydam yapar (üst videonun arkası ana video olur).</li>
 *   <li><b>Maske</b>: yuvarlak köşe ya da daire, isteğe bağlı renkli kenar.</li>
 *   <li><b>Vinyet</b>: kenarları karartır (ya da eksi değerde beyazlatır).</li>
 * </ul>
 * Hepsi aynı programda; kullanılmayan kısım ayarı sıfır olduğu için etkisizdir.
 */
final class Golge implements GlEffect {
    static final int SEKIL_YOK = 0, SEKIL_YUVARLAK = 1, SEKIL_DAIRE = 2;

    float vinyet;                 // -1..1
    boolean perde;                // yeşil perde açık mı
    int perdeRengi = 0xFF00B140;
    float perdeEsik = 0.18f;      // 0.05..0.5: büyüdükçe daha çok renk silinir
    int sekil = SEKIL_YOK;
    float kose = 0.18f;           // yuvarlak köşe yarıçapı (kısa kenarın oranı)
    int kenarRengi;               // 0 = kenar yok
    float kenar = 0.03f;          // kenar kalınlığı (kısa kenarın oranı)

    boolean etkisiz() {
        return Math.abs(vinyet) < 0.005f && !perde && sekil == SEKIL_YOK && kenarRengi == 0;
    }

    static Golge vinyet(float guc) {
        Golge g = new Golge();
        g.vinyet = guc;
        return g;
    }

    @Override
    public GlShaderProgram toGlShaderProgram(Context context, boolean useHdr) throws VideoFrameProcessingException {
        return new Program(this);
    }

    static final String TEPE = ""
            + "attribute vec4 aFramePosition;\n"
            + "varying vec2 vUv;\n"
            + "void main() {\n"
            + "  gl_Position = aFramePosition;\n"
            + "  vUv = aFramePosition.xy * 0.5 + 0.5;\n"
            + "}\n";

    static final String PARCA = ""
            + "precision mediump float;\n"
            + "uniform sampler2D uTexSampler;\n"
            + "varying vec2 vUv;\n"
            + "uniform float uVinyet;\n"
            + "uniform float uPerde;\n"
            + "uniform vec2 uAnahtar;\n"     // perde renginin CbCr değeri
            + "uniform float uEsik;\n"
            + "uniform float uSekil;\n"
            + "uniform float uOran;\n"       // en / boy
            + "uniform float uKose;\n"
            + "uniform float uKenar;\n"
            + "uniform vec4 uKenarRengi;\n"
            + "uniform float uPiksel;\n"     // bir pikselin boyu (yüksekliğe oranla)
            + "vec2 cbcr(vec3 c) {\n"
            + "  return vec2(-0.169 * c.r - 0.331 * c.g + 0.5 * c.b, 0.5 * c.r - 0.419 * c.g - 0.081 * c.b);\n"
            + "}\n"
            + "void main() {\n"
            + "  vec4 c = texture2D(uTexSampler, vUv);\n"
            + "  float a = c.a;\n"
            + "  vec3 rgb = c.rgb;\n"
            + "  if (uPerde > 0.5) {\n"
            + "    float d = distance(cbcr(rgb), uAnahtar);\n"
            + "    float k = smoothstep(uEsik * 0.5, uEsik * 0.5 + 0.08, d);\n"
            + "    a *= k;\n"
            // kenarlarda kalan yeşil yansımayı bastır
            + "    float yesil = rgb.g - max(rgb.r, rgb.b);\n"
            + "    if (yesil > 0.0 && k < 1.0) rgb.g -= yesil * (1.0 - k);\n"
            + "  }\n"
            + "  if (abs(uVinyet) > 0.001) {\n"
            + "    float r = distance(vUv, vec2(0.5)) * 1.4142;\n"
            + "    float v = smoothstep(0.35, 1.05, r) * abs(uVinyet);\n"
            + "    rgb = uVinyet > 0.0 ? rgb * (1.0 - v) : mix(rgb, vec3(1.0), v);\n"
            + "  }\n"
            + "  if (uSekil > 0.5 || uKenarRengi.a > 0.0) {\n"
            + "    vec2 p = (vUv - 0.5) * vec2(uOran, 1.0);\n"
            + "    float kisa = min(uOran, 1.0);\n"
            + "    float sd;\n"
            + "    if (uSekil > 1.5) {\n"
            + "      sd = length(p) - 0.5 * kisa;\n"
            + "    } else {\n"
            + "      float rr = uSekil > 0.5 ? uKose * kisa : 0.0;\n"
            + "      vec2 q = abs(p) - vec2(uOran * 0.5, 0.5) + rr;\n"
            + "      sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - rr;\n"
            + "    }\n"
            + "    a *= 1.0 - smoothstep(-uPiksel, uPiksel, sd);\n"
            + "    if (uKenarRengi.a > 0.0) {\n"
            + "      float kk = uKenar * kisa;\n"
            + "      float b = smoothstep(-kk - uPiksel, -kk + uPiksel, sd);\n"
            + "      rgb = mix(rgb, uKenarRengi.rgb, b);\n"
            + "      a = max(a, b * (1.0 - smoothstep(-uPiksel, uPiksel, sd)));\n"
            + "    }\n"
            + "  }\n"
            + "  gl_FragColor = vec4(rgb, a);\n"
            + "}\n";

    /** CbCr (YCbCr renk farkı) değeri: yeşil perdede renk uzaklığı buna göre ölçülür. */
    static float[] cbcr(int renk) {
        float r = Color.red(renk) / 255f, g = Color.green(renk) / 255f, b = Color.blue(renk) / 255f;
        return new float[]{-0.169f * r - 0.331f * g + 0.5f * b, 0.5f * r - 0.419f * g - 0.081f * b};
    }

    private static final class Program extends BaseGlShaderProgram {
        private final Golge g;
        private GlProgram program;
        private int en = 1, boy = 1;

        Program(Golge g) throws VideoFrameProcessingException {
            super(/* useHighPrecisionColorComponents= */ false, /* texturePoolCapacity= */ 1);
            this.g = g;
            try {
                program = new GlProgram(TEPE, PARCA);
            } catch (GlUtil.GlException e) {
                throw new VideoFrameProcessingException(e);
            }
            program.setBufferAttribute("aFramePosition", GlUtil.getNormalizedCoordinateBounds(),
                    GlUtil.HOMOGENEOUS_COORDINATE_VECTOR_SIZE);
        }

        @Override
        public Size configure(int inputWidth, int inputHeight) {
            en = Math.max(1, inputWidth);
            boy = Math.max(1, inputHeight);
            return new Size(inputWidth, inputHeight);
        }

        @Override
        public void drawFrame(int inputTexId, long presentationTimeUs) throws VideoFrameProcessingException {
            try {
                program.use();
                program.setSamplerTexIdUniform("uTexSampler", inputTexId, 0);
                program.setFloatUniform("uVinyet", g.vinyet);
                program.setFloatUniform("uPerde", g.perde ? 1f : 0f);
                program.setFloatsUniform("uAnahtar", cbcr(g.perdeRengi));
                program.setFloatUniform("uEsik", g.perdeEsik);
                program.setFloatUniform("uSekil", g.sekil);
                program.setFloatUniform("uOran", en / (float) boy);
                program.setFloatUniform("uKose", g.kose);
                program.setFloatUniform("uKenar", g.kenar);
                int k = g.kenarRengi;
                program.setFloatsUniform("uKenarRengi", new float[]{Color.red(k) / 255f, Color.green(k) / 255f,
                        Color.blue(k) / 255f, k == 0 ? 0f : 1f});
                program.setFloatUniform("uPiksel", 1.5f / boy);
                program.bindAttributesAndUniforms();
                // saydamlık korunmalı: önceki içerik temizlenir, karışım kapalı
                GLES20.glClearColor(0f, 0f, 0f, 0f);
                GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT);
                GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
            } catch (GlUtil.GlException e) {
                throw new VideoFrameProcessingException(e, presentationTimeUs);
            }
        }

        @Override
        public void release() throws VideoFrameProcessingException {
            super.release();
            try {
                program.delete();
            } catch (GlUtil.GlException e) {
                throw new VideoFrameProcessingException(e);
            }
        }
    }
}
