package tech.yildiz.boru.video;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;
import android.opengl.GLES20;
import android.opengl.GLUtils;

import androidx.media3.common.VideoFrameProcessingException;
import androidx.media3.common.util.GlProgram;
import androidx.media3.common.util.GlUtil;
import androidx.media3.common.util.Size;
import androidx.media3.effect.BaseGlShaderProgram;
import androidx.media3.effect.GlEffect;
import androidx.media3.effect.GlShaderProgram;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * ✂️ Dışa aktarmada arka plan silme (GPU efekti). Her karede önce görüntü küçük boyda okunur,
 * kişi ayırma ağı maskeyi çıkarır (en çok saniyede 15 kez; aradaki kareler son maskeyi kullanır),
 * sonra gölgelendirici kişiyi seçilen arka planla birleştirir: bulanık, düz renk, fotoğraf ya da
 * saydam (üst videoda yalnız kişi görünür).
 */
final class ArkaSil implements GlEffect {
    final String tur;
    final Uri resim;

    ArkaSil(String tur, Uri resim) {
        this.tur = tur;
        this.resim = resim;
    }

    /** Efekt gerekmiyorsa null. */
    static ArkaSil yap(String tur, String resim) {
        if (KisiAyirici.etkisiz(tur)) return null;
        return new ArkaSil(tur, resim == null || resim.isEmpty() ? null : Uri.parse(resim));
    }

    @Override
    public GlShaderProgram toGlShaderProgram(Context context, boolean useHdr) throws VideoFrameProcessingException {
        try {
            return new Program(this, KisiAyirici.yukle(context), arkaResmi(context));
        } catch (java.io.IOException e) {
            throw new VideoFrameProcessingException(e);
        }
    }

    private Bitmap arkaResmi(Context c) {
        if (!"resim".equals(tur) || resim == null) return null;
        try {
            return KisiAyirici.resimYukle(c, resim, 1920);
        } catch (Exception e) {
            return null;  // fotoğraf açılamazsa bulanık arka plana düşer
        }
    }

    /** Arka plan kodu: 0 düz renk, 1 bulanık, 2 fotoğraf, 3 saydam. */
    static float kod(String tur, boolean resimVar) {
        switch (tur) {
            case "saydam": return 3f;
            case "resim": return resimVar ? 2f : 1f;
            case "bulanik": return 1f;
            default: return 0f;
        }
    }

    static final String PARCA = ""
            + "precision mediump float;\n"
            + "uniform sampler2D uTexSampler;\n"
            + "uniform sampler2D uMaske;\n"
            + "uniform sampler2D uResim;\n"
            + "uniform float uMod;\n"        // 0: olduğu gibi kopyala (okuma için), 1: birleştir
            + "uniform float uArka;\n"
            + "uniform vec4 uRenk;\n"
            + "uniform vec2 uAdim;\n"        // bulanıklık adımı
            + "uniform vec4 uResimUv;\n"     // fotoğrafın kaplama ölçeği ve kayması
            + "varying vec2 vUv;\n"
            + "vec4 bulanik() {\n"
            + "  vec4 t = vec4(0.0);\n"
            + "  for (int i = -3; i <= 3; i++) {\n"
            + "    for (int j = -3; j <= 3; j++) {\n"
            + "      t += texture2D(uTexSampler, vUv + vec2(float(i), float(j)) * uAdim);\n"
            + "    }\n"
            + "  }\n"
            + "  return t / 49.0;\n"
            + "}\n"
            + "void main() {\n"
            + "  vec4 c = texture2D(uTexSampler, vUv);\n"
            + "  if (uMod < 0.5) { gl_FragColor = c; return; }\n"
            + "  float m = smoothstep(0.25, 0.75, texture2D(uMaske, vUv).r);\n"
            + "  if (uArka > 2.5) { gl_FragColor = vec4(c.rgb, c.a * m); return; }\n"
            + "  vec4 a = uRenk;\n"
            + "  if (uArka > 1.5) a = texture2D(uResim, vUv * uResimUv.xy + uResimUv.zw);\n"
            + "  else if (uArka > 0.5) a = bulanik();\n"
            + "  gl_FragColor = vec4(mix(a.rgb, c.rgb, m), c.a);\n"
            + "}\n";

    private static final class Program extends BaseGlShaderProgram {
        private static final long ARALIK_US = 66_000;  // ~15 maske/sn
        private final ArkaSil e;
        private final KisiAyirici ayirici;
        private final GlProgram program;
        private final int maskeDoku, resimDoku;
        private final float[] resimUv = {1, 1, 0, 0};
        private final Bitmap resim;
        private final ByteBuffer maskeBayt = ByteBuffer.allocateDirect(KisiAyirici.BOYUT * KisiAyirici.BOYUT)
                .order(ByteOrder.nativeOrder());
        private ByteBuffer okuma;
        private int en = 1, boy = 1;
        private long sonUs = Long.MIN_VALUE;
        private boolean maskeVar;

        Program(ArkaSil e, KisiAyirici ayirici, Bitmap resim) throws VideoFrameProcessingException {
            super(/* useHighPrecisionColorComponents= */ false, /* texturePoolCapacity= */ 1);
            this.e = e;
            this.ayirici = ayirici;
            this.resim = resim;
            try {
                program = new GlProgram(Golge.TEPE, PARCA);
                maskeDoku = doku();
                resimDoku = doku();
                if (resim != null) {
                    GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, resimDoku);
                    GLUtils.texImage2D(GLES20.GL_TEXTURE_2D, 0, resim, 0);
                }
                GlUtil.checkGlError();
            } catch (GlUtil.GlException ex) {
                throw new VideoFrameProcessingException(ex);
            }
            program.setBufferAttribute("aFramePosition", GlUtil.getNormalizedCoordinateBounds(),
                    GlUtil.HOMOGENEOUS_COORDINATE_VECTOR_SIZE);
        }

        private static int doku() {
            int[] d = new int[1];
            GLES20.glGenTextures(1, d, 0);
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, d[0]);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MAG_FILTER, GLES20.GL_LINEAR);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
            // başlangıçta tam görünür maske (ilk kare okunana kadar)
            ByteBuffer dolu = ByteBuffer.allocateDirect(4).put(new byte[]{-1, -1, -1, -1});
            dolu.position(0);
            GLES20.glPixelStorei(GLES20.GL_UNPACK_ALIGNMENT, 1);
            GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_LUMINANCE, 2, 2, 0,
                    GLES20.GL_LUMINANCE, GLES20.GL_UNSIGNED_BYTE, dolu);
            return d[0];
        }

        @Override
        public Size configure(int inputWidth, int inputHeight) {
            en = Math.max(1, inputWidth);
            boy = Math.max(1, inputHeight);
            if (resim != null) {
                // fotoğrafı kareyi kaplayacak biçimde ortala (merkezden kırp)
                float o = Math.max(en / (float) resim.getWidth(), boy / (float) resim.getHeight());
                float sx = en / (resim.getWidth() * o), sy = boy / (resim.getHeight() * o);
                resimUv[0] = sx;
                resimUv[1] = -sy;            // GL dokusunda fotoğrafın üstü v=0'dadır
                resimUv[2] = (1 - sx) / 2;
                resimUv[3] = 1 - (1 - sy) / 2;
            }
            return new Size(inputWidth, inputHeight);
        }

        @Override
        public void drawFrame(int inputTexId, long presentationTimeUs) throws VideoFrameProcessingException {
            try {
                program.use();
                program.setSamplerTexIdUniform("uTexSampler", inputTexId, 0);
                program.setSamplerTexIdUniform("uMaske", maskeDoku, 1);
                program.setSamplerTexIdUniform("uResim", resimDoku, 2);
                program.setFloatUniform("uArka", kod(e.tur, resim != null));
                int r = KisiAyirici.renk(e.tur);
                program.setFloatsUniform("uRenk", new float[]{Color.red(r) / 255f, Color.green(r) / 255f, Color.blue(r) / 255f, 1f});
                float adim = Math.max(en, boy) / 90f;
                program.setFloatsUniform("uAdim", new float[]{adim / en, adim / boy});
                program.setFloatsUniform("uResimUv", resimUv);

                boolean yeni = !maskeVar || presentationTimeUs < sonUs || presentationTimeUs - sonUs >= ARALIK_US;
                if (yeni) {
                    // 1) kareyi küçük boyda çiz ve oku
                    int ow = Math.min(KisiAyirici.BOYUT, en), oh = Math.min(KisiAyirici.BOYUT, boy);
                    program.setFloatUniform("uMod", 0f);
                    program.bindAttributesAndUniforms();
                    GLES20.glViewport(0, 0, ow, oh);
                    GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
                    if (okuma == null || okuma.capacity() < ow * oh * 4) {
                        okuma = ByteBuffer.allocateDirect(ow * oh * 4).order(ByteOrder.nativeOrder());
                    }
                    okuma.position(0);
                    GLES20.glReadPixels(0, 0, ow, oh, GLES20.GL_RGBA, GLES20.GL_UNSIGNED_BYTE, okuma);
                    byte[] rgba = new byte[ow * oh * 4];
                    okuma.position(0);
                    okuma.get(rgba);
                    // 2) maske (üst satır önce) → doku (alt satır önce)
                    float[] m = ayirici.maske(rgba, ow, oh, true, maskeVar && presentationTimeUs >= sonUs);
                    int n = KisiAyirici.BOYUT;
                    maskeBayt.position(0);
                    for (int y = n - 1; y >= 0; y--) {
                        for (int x = 0; x < n; x++) maskeBayt.put((byte) Math.round(Math.max(0f, Math.min(1f, m[y * n + x])) * 255f));
                    }
                    maskeBayt.position(0);
                    GLES20.glActiveTexture(GLES20.GL_TEXTURE1);
                    GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, maskeDoku);
                    GLES20.glPixelStorei(GLES20.GL_UNPACK_ALIGNMENT, 1);
                    GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_LUMINANCE, n, n, 0,
                            GLES20.GL_LUMINANCE, GLES20.GL_UNSIGNED_BYTE, maskeBayt);
                    GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
                    maskeVar = true;
                    sonUs = presentationTimeUs;
                    program.use();
                    program.setSamplerTexIdUniform("uTexSampler", inputTexId, 0);
                    program.setSamplerTexIdUniform("uMaske", maskeDoku, 1);
                    program.setSamplerTexIdUniform("uResim", resimDoku, 2);
                }
                // 3) tam boyda birleştir
                program.setFloatUniform("uMod", 1f);
                program.bindAttributesAndUniforms();
                GLES20.glViewport(0, 0, en, boy);
                GLES20.glClearColor(0f, 0f, 0f, 0f);
                GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT);
                GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
            } catch (GlUtil.GlException ex) {
                throw new VideoFrameProcessingException(ex, presentationTimeUs);
            }
        }

        @Override
        public void release() throws VideoFrameProcessingException {
            super.release();
            try {
                program.delete();
                GLES20.glDeleteTextures(2, new int[]{maskeDoku, resimDoku}, 0);
            } catch (GlUtil.GlException ex) {
                throw new VideoFrameProcessingException(ex);
            }
        }
    }
}
