package tech.yildiz.boru.video;

import android.graphics.Color;
import android.graphics.Typeface;
import android.text.SpannableString;
import android.text.Spanned;
import android.text.style.AbsoluteSizeSpan;
import android.text.style.BackgroundColorSpan;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;

import androidx.media3.common.C;
import androidx.media3.common.Effect;
import androidx.media3.common.MediaItem;
import androidx.media3.common.OverlaySettings;
import androidx.media3.common.SpeedParameters;
import androidx.media3.common.VideoCompositorSettings;
import androidx.media3.common.util.Size;
import androidx.media3.common.audio.AudioProcessor;
import androidx.media3.common.audio.DefaultGainProvider;
import androidx.media3.common.audio.GainProcessor;
import androidx.media3.common.audio.SpeedProvider;
import androidx.media3.effect.Brightness;
import androidx.media3.effect.Contrast;
import androidx.media3.effect.GaussianBlur;
import androidx.media3.effect.HslAdjustment;
import androidx.media3.effect.OverlayEffect;
import androidx.media3.effect.Presentation;
import androidx.media3.effect.RgbFilter;
import androidx.media3.effect.ScaleAndRotateTransformation;
import androidx.media3.effect.StaticOverlaySettings;
import androidx.media3.effect.TextOverlay;
import androidx.media3.effect.TextureOverlay;
import androidx.media3.transformer.Composition;
import androidx.media3.transformer.EditedMediaItem;
import androidx.media3.transformer.EditedMediaItemSequence;
import androidx.media3.transformer.Effects;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Projeyi Media3 Transformer'ın anlayacağı Composition'a çevirir. */
final class Disari {
    private Disari() {}

    static Composition olustur(Proje p) {
        return olustur(p, false);
    }

    /** onizleme: kısa kenar en çok 720 (telefonu yormadan canlı önizleme). */
    static Composition olustur(Proje p, boolean onizleme) {
        return olustur(p, onizleme, true);
    }

    /** Projede bulanık arka plan ya da resim içinde resim var mı (birden çok video katmanı). */
    static boolean katmanliMi(Proje p) {
        return p.bulanikMi() || !p.ustler.isEmpty();
    }

    /**
     * katmanlar: false ise bulanık arka plan ve resim içinde resim atlanır (bunları canlı
     * önizleyemeyen telefonlarda önizleme yine çalışsın diye).
     */
    static Composition olustur(Proje p, boolean onizleme, boolean katmanlar) {
        int[] boyut = p.ciktiBoyutu(onizleme ? 720 : 0);
        int en = boyut[0], boy = boyut[1];
        long toplamUs = p.toplamSureMs() * 1000;
        List<EditedMediaItem> ogeler = new ArrayList<>();
        List<EditedMediaItem> arkalar = new ArrayList<>();
        boolean bulanik = katmanlar && p.bulanikMi();
        int n = p.klipler.size();
        for (int i = 0; i < n; i++) {
            boolean kararma = "kararma".equals(p.gecis);
            boolean giris = !"yok".equals(p.gecis) && (i > 0 || kararma);
            boolean cikis = !"yok".equals(p.gecis) && (i < n - 1 || kararma);
            ogeler.add(oge(p.klipler.get(i), en, boy, p.orijinalSes, p.gecis, giris, cikis));
            if (bulanik) arkalar.add(arkaOge(p.klipler.get(i), en, boy));
        }
        // Video katmanları: ilk dizi en üstte çizilir ve zamanı o belirler (Media3 birleştirici).
        List<EditedMediaItemSequence> diziler = new ArrayList<>();
        List<UstKatman> ustSira = new ArrayList<>();
        if (katmanlar) {
            for (int i = p.ustler.size() - 1; i >= 0; i--) {
                UstKatman u = p.ustler.get(i);
                if (u.konumMs * 1000 >= toplamUs - 100_000) continue;
                diziler.add(ustDizi(u, en, toplamUs));
                ustSira.add(u);
            }
        }
        diziler.add(new EditedMediaItemSequence.Builder(ogeler)
                .experimentalSetForceAudioTrack(true)
                .build());
        if (bulanik) {
            diziler.add(new EditedMediaItemSequence.Builder(Collections.singleton(C.TRACK_TYPE_VIDEO))
                    .addItems(arkalar)
                    .build());
        }
        boolean birlestir = diziler.size() > 1;
        if (p.muzik != null) {
            MediaItem.ClippingConfiguration.Builder kirp = new MediaItem.ClippingConfiguration.Builder()
                    .setStartPositionMs(p.muzikBasMs);
            if (p.muzikBitisMs > p.muzikBasMs) kirp.setEndPositionMs(p.muzikBitisMs);
            MediaItem muzikOgesi = new MediaItem.Builder().setUri(p.muzik)
                    .setClippingConfiguration(kirp.build()).build();
            EditedMediaItem muzik = new EditedMediaItem.Builder(muzikOgesi)
                    .setRemoveVideo(true)
                    .setEffects(new Effects(sesAyari(p.muzikSes), Collections.emptyList()))
                    .build();
            diziler.add(new EditedMediaItemSequence.Builder(
                    Collections.singleton(C.TRACK_TYPE_AUDIO))
                    .addItem(muzik)
                    .setIsLooping(true)
                    .build());
        }
        // 🎙️ Seslendirme ve ses efektleri: her biri kendi yerinde (önünde sessiz boşluk)
        for (SesKlibi s : p.sesler) {
            long basUs = s.konumMs * 1000;
            long sureUs = Math.min(s.sureMs * 1000, toplamUs - basUs);
            if (sureUs < 50_000 || s.ses <= 0f) continue;
            MediaItem mi = new MediaItem.Builder().setUri(s.uri)
                    .setClippingConfiguration(new MediaItem.ClippingConfiguration.Builder()
                            .setEndPositionMs(sureUs / 1000).build())
                    .build();
            EditedMediaItem e = new EditedMediaItem.Builder(mi)
                    .setRemoveVideo(true)
                    .setEffects(new Effects(sesAyari(s.ses), Collections.emptyList()))
                    .build();
            EditedMediaItemSequence.Builder b = new EditedMediaItemSequence.Builder(Collections.singleton(C.TRACK_TYPE_AUDIO));
            if (basUs > 0) b.addGap(basUs);
            diziler.add(b.addItem(e).build());
        }
        Composition.Builder cb = new Composition.Builder(diziler);
        if (birlestir) cb.setVideoCompositorSettings(new Birlestirici(en, boy, ustSira));
        return cb.build();
    }

    /** Video katmanlarının yerleşimi: önce resim içinde resimler, sonra ana video, en altta arka plan. */
    static final class Birlestirici implements VideoCompositorSettings {
        private final int en, boy;
        private final List<UstKatman> ustler;

        Birlestirici(int en, int boy, List<UstKatman> ustler) {
            this.en = en;
            this.boy = boy;
            this.ustler = ustler;
        }

        @Override
        public Size getOutputSize(List<Size> girdiler) {
            return new Size(en, boy);
        }

        @Override
        public OverlaySettings getOverlaySettings(int girdi, long zamanUs) {
            if (girdi < ustler.size()) {
                UstKatman u = ustler.get(girdi);
                boolean gorunur = zamanUs >= u.konumMs * 1000 && zamanUs < u.bitisMs() * 1000;
                return new StaticOverlaySettings.Builder()
                        .setBackgroundFrameAnchor(Katman.sinir(u.x), Katman.sinir(u.y))
                        .setOverlayFrameAnchor(0f, 0f)
                        .setAlphaScale(gorunur ? 1f : 0f)
                        .build();
            }
            return new StaticOverlaySettings.Builder().build();
        }
    }

    /** Resim içinde resim için katmanın piksel boyutu {en, boy} (çift sayılar). */
    static int[] ustBoyutu(UstKatman u, int ciktiEn) {
        int w = Math.max(32, Math.round(ciktiEn * u.olcek)) & ~1;
        int h = Math.max(32, Math.round(w * (float) u.boy / u.en)) & ~1;
        return new int[]{w, h};
    }

    private static EditedMediaItemSequence ustDizi(UstKatman u, int ciktiEn, long toplamUs) {
        long basUs = u.konumMs * 1000;
        long sureUs = Math.min(u.sureMs() * 1000, toplamUs - basUs);
        MediaItem.Builder mb = new MediaItem.Builder().setUri(u.uri);
        if (u.resim) {
            mb.setImageDurationMs(sureUs / 1000);
        } else {
            mb.setClippingConfiguration(new MediaItem.ClippingConfiguration.Builder()
                    .setStartPositionMs(u.basMs)
                    .setEndPositionMs(u.basMs + sureUs / 1000)
                    .build());
        }
        int[] b = ustBoyutu(u, ciktiEn);
        List<Effect> video = new ArrayList<>();
        video.add(Presentation.createForWidthAndHeight(b[0], b[1], Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP));
        boolean ses = u.sesVar && u.ses > 0f;
        EditedMediaItem.Builder eb = new EditedMediaItem.Builder(mb.build())
                .setRemoveAudio(!ses)
                .setEffects(new Effects(ses ? sesAyari(u.ses) : Collections.emptyList(), video));
        if (u.resim) eb.setFrameRate(30);
        Set<Integer> izler = new HashSet<>();
        izler.add(C.TRACK_TYPE_VIDEO);
        if (ses) izler.add(C.TRACK_TYPE_AUDIO);
        EditedMediaItemSequence.Builder d = new EditedMediaItemSequence.Builder(izler);
        if (basUs > 0) d.addGap(basUs);
        d.addItem(eb.build());
        long kalanUs = toplamUs - basUs - sureUs;
        if (kalanUs > 1000) d.addGap(kalanUs);
        return d.build();
    }

    /** Bulanık arka plan: klibin kendisi, kareyi dolduracak şekilde büyütülmüş ve bulanık. */
    private static EditedMediaItem arkaOge(Klip k, int en, int boy) {
        List<Effect> video = new ArrayList<>();
        if (k.dondur != 0) {
            video.add(new ScaleAndRotateTransformation.Builder().setRotationDegrees(360 - k.dondur).build());
        }
        // küçültüp bulanıklaştırmak hem daha yumuşak hem daha hızlı
        video.add(Presentation.createForWidthAndHeight(Math.max(16, en / 6) & ~1, Math.max(16, boy / 6) & ~1,
                Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP));
        video.add(new GaussianBlur(5f));
        video.add(new Brightness(-0.12f));
        video.add(Presentation.createForWidthAndHeight(en, boy, Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP));
        EditedMediaItem.Builder b = new EditedMediaItem.Builder(kaynakOgesi(k))
                .setRemoveAudio(true)
                .setEffects(new Effects(Collections.emptyList(), video));
        hizUygula(k, b);
        return b.build();
    }

    private static MediaItem kaynakOgesi(Klip k) {
        MediaItem.Builder mb = new MediaItem.Builder().setUri(k.uri);
        if (k.resim) {
            mb.setImageDurationMs(k.sonMs - k.basMs);
        } else {
            mb.setClippingConfiguration(new MediaItem.ClippingConfiguration.Builder()
                    .setStartPositionMs(k.basMs)
                    .setEndPositionMs(k.sonMs)
                    .build());
        }
        return mb.build();
    }

    private static void hizUygula(Klip k, EditedMediaItem.Builder b) {
        if (k.resim) b.setFrameRate(30);
        else if (k.egriVar()) b.setSpeed(new SpeedParameters(egriHizi(k.egriSinirlariUs(), k.egriHizlari()), true));
        else if (k.hiz != 1f) b.setSpeed(new SpeedParameters(sabitHiz(k.hiz), true));
    }

    private static EditedMediaItem oge(Klip k, int en, int boy, boolean orijinalSes,
                                       String gecis, boolean giris, boolean cikis) {
        MediaItem mi = kaynakOgesi(k);
        List<Effect> video = new ArrayList<>();
        if (k.dondur != 0) {
            // Media3'te pozitif açı saat yönünün tersidir
            video.add(new ScaleAndRotateTransformation.Builder()
                    .setRotationDegrees(360 - k.dondur)
                    .build());
        }
        Effect filtre = filtre(k.filtre);
        if (filtre != null) video.add(filtre);
        long kaynakUs = (k.sonMs - k.basMs) * 1000;
        video.addAll(Efektler.efekt(k.efekt, kaynakUs));
        video.add(Presentation.createForWidthAndHeight(en, boy, Presentation.LAYOUT_SCALE_TO_FIT));
        video.addAll(Efektler.gecis(gecis, giris, cikis, kaynakUs));
        if (k.yaziVar()) video.add(katmanlar(k, boy));
        float ses = orijinalSes ? k.sesSeviyesi() : 0f;
        EditedMediaItem.Builder b = new EditedMediaItem.Builder(mi)
                .setRemoveAudio(ses <= 0f)
                .setEffects(new Effects(ses > 0f ? sesAyari(ses) : Collections.emptyList(), video));
        hizUygula(k, b);
        return b.build();
    }

    static Effect filtre(String ad) {
        switch (ad) {
            case "siyah_beyaz": return RgbFilter.createGrayscaleFilter();
            case "negatif": return RgbFilter.createInvertedFilter();
            case "canli": return new HslAdjustment.Builder().adjustSaturation(35).build();
            case "soluk": return new HslAdjustment.Builder().adjustSaturation(-45).adjustLightness(5).build();
            case "parlak": return new Brightness(0.15f);
            case "kontrast": return new Contrast(0.35f);
            default: return Efektler.renk(ad);
        }
    }

    /** Ses seviyesi (1 = olduğu gibi). */
    static List<AudioProcessor> sesAyari(float seviye) {
        List<AudioProcessor> l = new ArrayList<>();
        if (Math.abs(seviye - 1f) > 0.01f) l.add(new GainProcessor(new DefaultGainProvider.Builder(seviye).build()));
        return l;
    }

    /** Yazı/çıkartmanın çıktıdaki yazı boyutu (piksel); önizlemedeki tutamak da bunu kullanır. */
    static float katmanPiksel(Katman y, int boy) {
        return Math.max(14, boy / (y.cikartmaMi() ? 9f : 16f) * y.boyut);
    }

    static SpannableString katmanMetni(Katman y, int boy) {
        return katmanMetni(y, katmanPiksel(y, boy));
    }

    /** piksel: yazı boyutu (önizlemede ekrana göre küçültülmüş olarak verilir). */
    static SpannableString katmanMetni(Katman y, float piksel) {
        String m = y.cikartmaMi() ? y.metin.trim() : " " + y.metin.trim() + " ";
        SpannableString s = new SpannableString(m);
        int f = Spanned.SPAN_EXCLUSIVE_EXCLUSIVE;
        int yaziRengi = y.renk;
        if ("renkli".equals(y.stil)) {
            s.setSpan(new BackgroundColorSpan(y.renk), 0, s.length(), f);
            yaziRengi = acikMi(y.renk) ? 0xFF111111 : Color.WHITE;
        } else if ("kutu".equals(y.stil) && !y.cikartmaMi()) {
            s.setSpan(new BackgroundColorSpan(0x99000000), 0, s.length(), f);
        }
        s.setSpan(new ForegroundColorSpan(yaziRengi), 0, s.length(), f);
        s.setSpan(new AbsoluteSizeSpan(Math.max(1, Math.round(piksel))), 0, s.length(), f);
        s.setSpan(new StyleSpan(Typeface.BOLD), 0, s.length(), f);
        return s;
    }

    static boolean acikMi(int renk) {
        return Color.red(renk) * 0.299 + Color.green(renk) * 0.587 + Color.blue(renk) * 0.114 > 160;
    }

    private static Effect katmanlar(Klip k, int boy) {
        List<TextureOverlay> liste = new ArrayList<>();
        for (Katman y : k.katmanlar) {
            if (y.metin.trim().isEmpty()) continue;
            StaticOverlaySettings ayar = new StaticOverlaySettings.Builder()
                    .setBackgroundFrameAnchor(Katman.sinir(y.x), Katman.sinir(y.y))
                    .setOverlayFrameAnchor(0f, 0f)
                    .build();
            if (y.animVar()) liste.add(new AnimliYazi(y, boy, k.sureMs()));
            else liste.add(TextOverlay.createStaticTextOverlay(katmanMetni(y, boy), ayar));
        }
        return new OverlayEffect(liste);
    }

    /** ✨ Zamanlı ve animasyonlu yazı/çıkartma: görünme aralığı, giriş ve çıkış hareketi. */
    static final class AnimliYazi extends TextOverlay {
        private final Katman y;
        private final int boy;
        private final long klipSureMs;
        private final Efektler.Saat saat = new Efektler.Saat();
        private SpannableString sonMetin;
        private int sonHarf = -1;

        AnimliYazi(Katman y, int boy, long klipSureMs) {
            this.y = y;
            this.boy = boy;
            this.klipSureMs = klipSureMs;
        }

        private long yerelMs(long t) {
            return saat.yerel(t) / 1000;
        }

        @Override
        public SpannableString getText(long t) {
            String m = y.metin.trim();
            int harf = m.length();
            if ("daktilo".equals(y.giris)) {
                harf = Math.max(1, Math.round(m.length() * y.anim(yerelMs(t), klipSureMs)[3]));
            }
            if (harf != sonHarf || sonMetin == null) {
                Katman parca = y.kopya();
                parca.metin = m.substring(0, Math.min(m.length(), harf));
                sonMetin = katmanMetni(parca, boy);
                sonHarf = harf;
            }
            return sonMetin;
        }

        @Override
        public OverlaySettings getOverlaySettings(long t) {
            long yerel = yerelMs(t);
            float[] a = y.anim(yerel, klipSureMs);
            boolean gorunur = y.gorunur(yerel, klipSureMs);
            return new StaticOverlaySettings.Builder()
                    .setBackgroundFrameAnchor(Katman.sinir(y.x), Math.max(-1f, Math.min(1f, Katman.sinir(y.y) + a[2])))
                    .setOverlayFrameAnchor(0f, 0f)
                    .setAlphaScale(gorunur ? Math.max(0f, Math.min(1f, a[0])) : 0f)
                    .setScale(Math.max(0.05f, a[1]), Math.max(0.05f, a[1]))
                    .build();
        }
    }

    /** Parçalı hız (hız eğrisi): sınırlar klibin başından (us), Media3 de klibin başından sayar. */
    private static SpeedProvider egriHizi(long[] sinirlar, float[] hizlar) {
        return new SpeedProvider() {
            @Override public float getSpeed(long zamanUs) {
                int i = 0;
                while (i + 1 < sinirlar.length && zamanUs >= sinirlar[i + 1]) i++;
                return hizlar[i];
            }

            @Override public long getNextSpeedChangeTimeUs(long zamanUs) {
                for (long s : sinirlar) if (s > zamanUs) return s;
                return C.TIME_UNSET;
            }
        };
    }

    private static SpeedProvider sabitHiz(float hiz) {
        return new SpeedProvider() {
            @Override public float getSpeed(long zamanUs) { return hiz; }
            @Override public long getNextSpeedChangeTimeUs(long zamanUs) { return C.TIME_UNSET; }
        };
    }
}
