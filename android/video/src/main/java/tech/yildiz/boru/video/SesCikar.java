package tech.yildiz.boru.video;

import android.content.Context;
import android.media.MediaCodec;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.media.MediaMuxer;

import java.io.File;
import java.nio.ByteBuffer;

/** 📝 Altyazı için klibin sesini (kırpılan bölümüyle) yeniden kodlamadan .m4a dosyasına çıkarır. */
final class SesCikar {
    private SesCikar() {}

    /** Ses AAC değilse ya da hiç ses yoksa hata verir. */
    static void cikar(Context c, Klip k, File cikti) throws Exception {
        MediaExtractor e = new MediaExtractor();
        MediaMuxer m = null;
        boolean basladi = false;
        try {
            e.setDataSource(c, k.uri, null);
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
            if (iz < 0) throw new IllegalStateException("Bu klipte ses yok");
            if (!MediaFormat.MIMETYPE_AUDIO_AAC.equals(bicim.getString(MediaFormat.KEY_MIME))) {
                throw new IllegalStateException("Bu klibin ses biçimi desteklenmiyor");
            }
            e.selectTrack(iz);
            long basUs = k.basMs * 1000, sonUs = k.sonMs * 1000;
            e.seekTo(basUs, MediaExtractor.SEEK_TO_PREVIOUS_SYNC);
            m = new MediaMuxer(cikti.getAbsolutePath(), MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            int hedef = m.addTrack(bicim);
            m.start();
            basladi = true;
            ByteBuffer tampon = ByteBuffer.allocate(1 << 18);
            MediaCodec.BufferInfo bilgi = new MediaCodec.BufferInfo();
            while (true) {
                int n = e.readSampleData(tampon, 0);
                long t = e.getSampleTime();
                if (n < 0 || t > sonUs) break;
                if (t >= basUs) {
                    bilgi.set(0, n, t - basUs, MediaCodec.BUFFER_FLAG_KEY_FRAME);
                    m.writeSampleData(hedef, tampon, bilgi);
                }
                e.advance();
            }
        } finally {
            e.release();
            if (m != null) {
                try { if (basladi) m.stop(); } catch (Exception ignored) { /* */ }
                m.release();
            }
        }
    }
}
