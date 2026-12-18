package tech.yildiz.boru.video;

import android.content.Context;
import android.media.AudioFormat;
import android.media.MediaCodec;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.net.Uri;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.List;

/**
 * 🥁 Müziğin ritmi: sesi çözer, enerji zarfından vuruşları bulur ve klipleri vuruşlara oturtur.
 * Tamamen telefonda çalışır; internet gerekmez.
 */
final class Ritim {
    private Ritim() {}

    static final int ADIM_MS = 10;              // enerji zarfının çözünürlüğü
    static final long AZAMI_MS = 6 * 60_000;    // en çok 6 dakika çözümlenir
    static final int EN_AZ_BPM = 70, EN_COK_BPM = 180;

    /** Çözümleme sonucu: vuruşlar (müzik dosyasının başından, ms) ve tempo. */
    static final class Sonuc {
        final long[] vuruslar;
        final int bpm;

        Sonuc(long[] vuruslar, int bpm) {
            this.vuruslar = vuruslar;
            this.bpm = bpm;
        }
    }

    // ------------------------------------------------------------ ses çözme

    /** Müziği PCM'e çözüp ADIM_MS'lik dilimlerin enerjisini (RMS) verir; başMs'den itibaren. */
    static float[] zarf(Context c, Uri uri, long basMs, long bitisMs) throws Exception {
        MediaExtractor e = new MediaExtractor();
        MediaCodec kod = null;
        try {
            e.setDataSource(c, uri, null);
            int iz = -1;
            MediaFormat bicim = null;
            for (int i = 0; i < e.getTrackCount(); i++) {
                MediaFormat f = e.getTrackFormat(i);
                String tur = f.getString(MediaFormat.KEY_MIME);
                if (tur != null && tur.startsWith("audio/")) {
                    iz = i;
                    bicim = f;
                    break;
                }
            }
            if (iz < 0) throw new IllegalStateException("Bu dosyada ses yok");
            e.selectTrack(iz);
            long sonMs = bitisMs > basMs ? Math.min(bitisMs, basMs + AZAMI_MS) : basMs + AZAMI_MS;
            if (basMs > 0) e.seekTo(basMs * 1000, MediaExtractor.SEEK_TO_PREVIOUS_SYNC);
            kod = MediaCodec.createDecoderByType(bicim.getString(MediaFormat.KEY_MIME));
            kod.configure(bicim, null, null, 0);
            kod.start();
            int hz = bicim.getInteger(MediaFormat.KEY_SAMPLE_RATE);
            int kanal = bicim.getInteger(MediaFormat.KEY_CHANNEL_COUNT);
            boolean kayan = false;
            Toplayici t = new Toplayici(hz, basMs);
            MediaCodec.BufferInfo bilgi = new MediaCodec.BufferInfo();
            boolean girdiBitti = false, bitti = false;
            while (!bitti) {
                if (!girdiBitti) {
                    int gi = kod.dequeueInputBuffer(10_000);
                    if (gi >= 0) {
                        ByteBuffer b = kod.getInputBuffer(gi);
                        int n = e.readSampleData(b, 0);
                        if (n < 0 || e.getSampleTime() > sonMs * 1000) {
                            kod.queueInputBuffer(gi, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            girdiBitti = true;
                        } else {
                            kod.queueInputBuffer(gi, 0, n, e.getSampleTime(), 0);
                            e.advance();
                        }
                    }
                }
                int ci = kod.dequeueOutputBuffer(bilgi, 10_000);
                if (ci == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    MediaFormat of = kod.getOutputFormat();
                    hz = of.getInteger(MediaFormat.KEY_SAMPLE_RATE);
                    kanal = of.getInteger(MediaFormat.KEY_CHANNEL_COUNT);
                    kayan = of.containsKey(MediaFormat.KEY_PCM_ENCODING)
                            && of.getInteger(MediaFormat.KEY_PCM_ENCODING) == AudioFormat.ENCODING_PCM_FLOAT;
                    t.hz(hz);
                } else if (ci >= 0) {
                    if (bilgi.size > 0) {
                        ByteBuffer b = kod.getOutputBuffer(ci);
                        b.position(bilgi.offset);
                        b.limit(bilgi.offset + bilgi.size);
                        b.order(ByteOrder.nativeOrder());
                        t.ekle(b, kanal, kayan, bilgi.presentationTimeUs / 1000);
                    }
                    kod.releaseOutputBuffer(ci, false);
                    if ((bilgi.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) bitti = true;
                    if (t.sonMs() >= sonMs) bitti = true;
                }
            }
            return t.sonuc();
        } finally {
            if (kod != null) {
                try { kod.stop(); } catch (Exception ignored) { }
                kod.release();
            }
            e.release();
        }
    }

    /** PCM örneklerini ADIM_MS'lik dilimlerin RMS enerjisine çevirir. */
    static final class Toplayici {
        private final long basMs;
        private int hz, dilim;
        private double toplam;
        private int sayi;
        private long ilkMs = -1, ornek;
        private final List<Float> deger = new ArrayList<>();

        Toplayici(int hz, long basMs) {
            this.basMs = basMs;
            hz(hz);
        }

        void hz(int hz) {
            this.hz = Math.max(1, hz);
            this.dilim = Math.max(1, this.hz * ADIM_MS / 1000);
        }

        void ekle(ByteBuffer b, int kanal, boolean kayan, long zamanMs) {
            kanal = Math.max(1, kanal);
            if (ilkMs < 0) {
                ilkMs = zamanMs;
                // arama önceki eşitleme noktasına gider: baştan önceki dilimleri boş say
                for (long m = basMs; m + ADIM_MS <= zamanMs; m += ADIM_MS) deger.add(-1f);
            }
            while (b.remaining() >= (kayan ? 4 : 2) * kanal) {
                float s = 0;
                for (int k = 0; k < kanal; k++) s += kayan ? b.getFloat() : b.getShort() / 32768f;
                s /= kanal;
                ornek++;
                toplam += s * s;
                if (++sayi >= dilim) {
                    deger.add((float) Math.sqrt(toplam / sayi));
                    toplam = 0;
                    sayi = 0;
                }
            }
        }

        long sonMs() {
            return ilkMs < 0 ? basMs : ilkMs + ornek * 1000 / hz;
        }

        /** Baştaki (basMs öncesi) dilimler atılır. */
        float[] sonuc() {
            int atla = 0;
            if (ilkMs >= 0 && ilkMs < basMs) atla = (int) ((basMs - ilkMs) / ADIM_MS);
            List<Float> d = new ArrayList<>();
            for (int i = 0; i < deger.size(); i++) {
                float v = deger.get(i);
                if (v < 0) { d.add(0f); continue; }
                if (atla > 0) { atla--; continue; }
                d.add(v);
            }
            float[] r = new float[d.size()];
            for (int i = 0; i < r.length; i++) r[i] = d.get(i);
            return r;
        }
    }

    // ------------------------------------------------------------ vuruş bulma

    /** Başlangıç (onset) gücü: logaritmik enerjinin artışı, yerel ortalaması çıkarılmış. */
    static float[] baslangicGucu(float[] enerji) {
        int n = enerji.length;
        float[] o = new float[n];
        double onceki = Math.log(1e-4 + (n > 0 ? enerji[0] : 0));
        for (int i = 1; i < n; i++) {
            double l = Math.log(1e-4 + enerji[i]);
            o[i] = (float) Math.max(0, l - onceki);
            onceki = l;
        }
        // yerel ortalama (±150 ms) çıkarılır: sürekli gürültü vuruş sayılmasın
        float[] r = new float[n];
        int y = 15;
        double t = 0;
        for (int i = 0; i < Math.min(n, y); i++) t += o[i];
        for (int i = 0; i < n; i++) {
            if (i + y < n) t += o[i + y];
            if (i - y - 1 >= 0) t -= o[i - y - 1];
            int say = Math.min(n - 1, i + y) - Math.max(0, i - y) + 1;
            r[i] = (float) Math.max(0, o[i] - t / say);
        }
        return r;
    }

    /** Tempo: başlangıç gücünün öz ilintisi; 70–180 BPM içinde, 120 civarı hafifçe yeğlenir. Adım sayısı döner. */
    static int periyot(float[] o) {
        int enAz = 60_000 / EN_COK_BPM / ADIM_MS, enCok = 60_000 / EN_AZ_BPM / ADIM_MS;
        int en = -1;
        double enIyi = -1;
        for (int lag = enAz; lag <= enCok && lag < o.length; lag++) {
            double s = 0;
            for (int i = lag; i < o.length; i++) s += o[i] * o[i - lag];
            s /= (o.length - lag);
            double bpm = 60_000.0 / (lag * ADIM_MS);
            double agirlik = Math.exp(-0.5 * Math.pow(Math.log(bpm / 120.0) / Math.log(2) / 0.9, 2));
            s *= 0.6 + 0.4 * agirlik;
            if (s > enIyi) { enIyi = s; en = lag; }
        }
        return en < 0 ? 50 : en;
    }

    /** Vuruşlar (zarf başından, ms): en güçlü evreden başlayıp her vuruşu yakınındaki tepeye oturtarak izler. */
    static Sonuc vuruslar(float[] enerji) {
        float[] o = baslangicGucu(enerji);
        if (o.length < 200) return new Sonuc(new long[0], 0);
        int lag = periyot(o);
        // evre: ilk iki periyotta en güçlü ızgarayı veren kayma
        int evre = 0;
        double enIyi = -1;
        for (int f = 0; f < lag; f++) {
            double s = 0;
            for (int i = f; i < o.length; i += lag) s += o[i];
            if (s > enIyi) { enIyi = s; evre = f; }
        }
        List<Long> v = new ArrayList<>();
        int pencere = Math.max(2, lag / 6);
        double konum = evre;
        while (konum < o.length) {
            int merkez = (int) Math.round(konum);
            int en = merkez;
            float tepe = -1;
            for (int i = Math.max(0, merkez - pencere); i <= Math.min(o.length - 1, merkez + pencere); i++) {
                // merkeze yakın tepeler yeğlenir
                float a = o[i] * (1f - 0.5f * Math.abs(i - merkez) / (float) (pencere + 1));
                if (a > tepe) { tepe = a; en = i; }
            }
            if (tepe <= 1e-6f) en = merkez;
            v.add((long) en * ADIM_MS);
            konum = en + lag;
        }
        long[] r = new long[v.size()];
        for (int i = 0; i < r.length; i++) r[i] = v.get(i);
        return new Sonuc(r, Math.round(60_000f / (lag * ADIM_MS)));
    }

    /** Dosya → vuruşlar (müzik dosyasının başından, ms). */
    static Sonuc coz(Context c, Uri uri, long basMs, long bitisMs) throws Exception {
        float[] z = zarf(c, uri, basMs, bitisMs);
        Sonuc s = vuruslar(z);
        long[] v = new long[s.vuruslar.length];
        for (int i = 0; i < v.length; i++) v[i] = s.vuruslar[i] + basMs;
        return new Sonuc(v, s.bpm);
    }

    // ------------------------------------------------------------ video zaman çizgisi

    /**
     * Video zaman çizgisindeki vuruşlar: müziğin kullanılan bölümü (muzikBas–muzikBitis) video
     * başında başlar ve video boyunca tekrarlanır.
     */
    static long[] videoVuruslari(Proje p, long toplamMs) {
        if (p.muzik == null || p.vuruslar == null || p.vuruslar.length == 0
                || !p.muzik.toString().equals(p.vurusKaynagi)) return new long[0];
        long bas = p.muzikBasMs;
        long son = p.muzikBitisMs > bas ? p.muzikBitisMs : (p.muzikSureMs > bas ? p.muzikSureMs : Long.MAX_VALUE);
        List<Long> parca = new ArrayList<>();
        for (long b : p.vuruslar) if (b >= bas && b < son) parca.add(b - bas);
        if (parca.isEmpty()) return new long[0];
        long uzunluk = son == Long.MAX_VALUE ? Long.MAX_VALUE : son - bas;
        List<Long> r = new ArrayList<>();
        for (long tur = 0; tur < toplamMs && r.size() < 5000; tur += uzunluk) {
            for (long b : parca) {
                long t = tur + b;
                if (t >= toplamMs) break;
                r.add(t);
            }
            if (uzunluk == Long.MAX_VALUE) break;
        }
        long[] d = new long[r.size()];
        for (int i = 0; i < d.length; i++) d[i] = r.get(i);
        return d;
    }

    /**
     * 🥁 Ritme göre kes: her klibin süresi, bitişi bir vuruşa (her adim'inci vuruşa) denk gelecek
     * biçimde ayarlanır. Video klipler kaynakta yetecek kadar yer varsa uzar, yoksa kısalır;
     * fotoğraflar 0,4–30 sn arasında. Değişen klip sayısını döndürür.
     */
    static int ritmeGoreKes(Proje p, long[] vurus, int adim, long enAzMs) {
        if (vurus.length == 0 || p.klipler.isEmpty()) return 0;
        adim = Math.max(1, adim);
        List<Long> izgara = new ArrayList<>();
        for (int i = 0; i < vurus.length; i += adim) izgara.add(vurus[i]);
        long t = 0;
        int degisen = 0;
        for (Klip k : p.klipler) {
            long sure = k.sureMs();
            long aralik = Math.max(1, k.sonMs - k.basMs);
            double oran = sure / (double) aralik;        // çıktı / kaynak (hız ve eğri dahil)
            long azami = k.resim ? Klip.FOTO_AZAMI_MS : Math.round((k.kaynakSureMs - k.basMs) * oran);
            long enIyi = -1;
            long fark = Long.MAX_VALUE;
            for (long g : izgara) {
                long d = g - t;
                if (d < enAzMs) continue;
                if (d > azami) break;
                long f = Math.abs(d - sure);
                if (f < fark) { fark = f; enIyi = d; }
            }
            if (enIyi > 0 && Math.abs(enIyi - sure) > ADIM_MS) {
                long yeniAralik = Math.max(100, Math.round(enIyi / oran));
                k.sonMs = Math.min(k.resim ? k.basMs + Klip.FOTO_AZAMI_MS : k.kaynakSureMs, k.basMs + yeniAralik);
                degisen++;
            }
            t += k.sureMs();
        }
        return degisen;
    }

    /** 🧲 Mıknatıs: konum, eşik içindeki en yakın hedefe çekilir; hedef yoksa olduğu gibi döner. */
    static long miknatis(long konum, long[] hedefler, long esikMs) {
        long en = konum, fark = esikMs + 1;
        for (long h : hedefler) {
            long f = Math.abs(h - konum);
            if (f <= esikMs && f < fark) { fark = f; en = h; }
        }
        return en;
    }
}
