package tech.yildiz.boru.video;

import androidx.media3.common.C;
import androidx.media3.common.audio.AudioProcessor;
import androidx.media3.common.audio.BaseAudioProcessor;
import androidx.media3.common.audio.SonicAudioProcessor;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.List;

/** 🎤 Ses değiştirici: perde (kalın, ince, sincap, dev) ve yankı, telefon, robot efektleri. */
final class SesDegistir {
    private SesDegistir() {}

    static final String[] EFEKTLER = {"yok", "kalin", "ince", "sincap", "dev", "yanki", "telefon", "robot"};
    static final String[] ADLAR = {"Yok", "🐻 Kalın", "🐦 İnce", "🐿️ Sincap", "👹 Dev", "⛰️ Yankı", "📞 Telefon", "🤖 Robot"};

    /** Perde çarpanı (1 = değişmez). Önizlemede MediaPlayer'ın perdesi de bununla ayarlanır. */
    static float perde(String ad) {
        switch (ad == null ? "yok" : ad) {
            case "kalin": return 0.8f;
            case "ince": return 1.25f;
            case "sincap": return 1.7f;
            case "dev": return 0.62f;
            case "robot": return 0.92f;
            default: return 1f;
        }
    }

    static boolean etkisiz(String ad) {
        return ad == null || "yok".equals(ad);
    }

    /** Dışa aktarma için ses işlemcileri (sıra: perde, sonra efekt). */
    static List<AudioProcessor> islemciler(String ad) {
        List<AudioProcessor> l = new ArrayList<>();
        if (etkisiz(ad)) return l;
        float p = perde(ad);
        if (Math.abs(p - 1f) > 0.01f) {
            SonicAudioProcessor s = new SonicAudioProcessor();
            s.setPitch(p);
            l.add(s);
        }
        Dsp d = dsp(ad);
        if (d != null) l.add(new Islemci(d));
        return l;
    }

    static Dsp dsp(String ad) {
        switch (ad == null ? "yok" : ad) {
            case "yanki": return new Yanki();
            case "telefon": return new Telefon();
            case "robot": return new Robot();
            default: return null;
        }
    }

    // ------------------------------------------------------------ örnek örnek işleme

    /** Kanal başına durumlu örnek işleyici (-1..1). */
    abstract static class Dsp {
        int hz = 44100, kanal = 2;

        void hazirla(int hz, int kanal) {
            this.hz = hz;
            this.kanal = kanal;
            sifirla();
        }

        abstract void sifirla();

        abstract float ornek(float x, int k);
    }

    /** ⛰️ Yankı: 230 ms gecikme, geri besleme; kuru ses korunur. */
    static final class Yanki extends Dsp {
        private float[][] tampon;
        private int yer;

        @Override void sifirla() {
            tampon = new float[kanal][Math.max(1, hz * 230 / 1000)];
            yer = 0;
        }

        @Override float ornek(float x, int k) {
            float[] t = tampon[k];
            float gecmis = t[yer];
            t[yer] = x + gecmis * 0.42f;
            if (k == kanal - 1) yer = (yer + 1) % t.length;
            return x * 0.8f + gecmis * 0.5f;
        }
    }

    /** 📞 Telefon: 300–3400 Hz bant geçiren süzgeç ve hafif doyma. */
    static final class Telefon extends Dsp {
        private Ikili[] yuksek, alcak;

        @Override void sifirla() {
            yuksek = new Ikili[kanal];
            alcak = new Ikili[kanal];
            for (int k = 0; k < kanal; k++) {
                yuksek[k] = Ikili.yuksekGeciren(hz, 300);
                alcak[k] = Ikili.alcakGeciren(hz, 3400);
            }
        }

        @Override float ornek(float x, int k) {
            float y = alcak[k].isle(yuksek[k].isle(x)) * 1.8f;
            return (float) Math.tanh(y);
        }
    }

    /** 🤖 Robot: halka modülasyonu (taşıyıcı 60 Hz) ve kısa tarak süzgeci. */
    static final class Robot extends Dsp {
        private double faz;
        private float[][] tarak;
        private int yer;

        @Override void sifirla() {
            faz = 0;
            tarak = new float[kanal][Math.max(1, hz * 9 / 1000)];
            yer = 0;
        }

        @Override float ornek(float x, int k) {
            float m = x * (float) Math.sin(faz);
            float[] t = tarak[k];
            float y = m + t[yer] * 0.55f;
            t[yer] = y;
            if (k == kanal - 1) {
                yer = (yer + 1) % t.length;
                faz += 2 * Math.PI * 60 / hz;
                if (faz > 2 * Math.PI) faz -= 2 * Math.PI;
            }
            return Math.max(-1f, Math.min(1f, y * 0.9f + x * 0.25f));
        }
    }

    /** İkinci dereceden süzgeç (RBJ biquad). */
    static final class Ikili {
        private final float b0, b1, b2, a1, a2;
        private float x1, x2, y1, y2;

        private Ikili(double b0, double b1, double b2, double a0, double a1, double a2) {
            this.b0 = (float) (b0 / a0);
            this.b1 = (float) (b1 / a0);
            this.b2 = (float) (b2 / a0);
            this.a1 = (float) (a1 / a0);
            this.a2 = (float) (a2 / a0);
        }

        static Ikili alcakGeciren(int hz, double kesim) {
            double w = 2 * Math.PI * Math.min(kesim, hz * 0.45) / hz, c = Math.cos(w), al = Math.sin(w) / (2 * 0.707);
            return new Ikili((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + al, -2 * c, 1 - al);
        }

        static Ikili yuksekGeciren(int hz, double kesim) {
            double w = 2 * Math.PI * kesim / hz, c = Math.cos(w), al = Math.sin(w) / (2 * 0.707);
            return new Ikili((1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + al, -2 * c, 1 - al);
        }

        float isle(float x) {
            float y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
            x2 = x1;
            x1 = x;
            y2 = y1;
            y1 = y;
            return y;
        }
    }

    /** 16 bit PCM'i örnek örnek bir Dsp'den geçiren Media3 ses işlemcisi. */
    static final class Islemci extends BaseAudioProcessor {
        private final Dsp dsp;

        Islemci(Dsp dsp) {
            this.dsp = dsp;
        }

        @Override
        protected AudioFormat onConfigure(AudioFormat g) throws UnhandledAudioFormatException {
            if (g.encoding != C.ENCODING_PCM_16BIT) throw new UnhandledAudioFormatException(g);
            dsp.hazirla(g.sampleRate, g.channelCount);
            return g;
        }

        @Override
        public void queueInput(ByteBuffer girdi) {
            int n = girdi.remaining();
            if (n == 0) return;
            ByteBuffer cikti = replaceOutputBuffer(n);
            girdi.order(ByteOrder.nativeOrder());
            cikti.order(ByteOrder.nativeOrder());
            int kanal = Math.max(1, inputAudioFormat.channelCount);
            int k = 0;
            while (girdi.remaining() >= 2) {
                float x = girdi.getShort() / 32768f;
                float y = dsp.ornek(x, k);
                cikti.putShort((short) Math.max(-32768, Math.min(32767, Math.round(y * 32767f))));
                k = (k + 1) % kanal;
            }
            cikti.flip();
        }

        @Override
        protected void onFlush() {
            dsp.sifirla();
        }
    }
}
