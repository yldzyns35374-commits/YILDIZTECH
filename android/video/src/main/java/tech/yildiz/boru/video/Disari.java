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
import androidx.media3.common.SpeedParameters;
import androidx.media3.common.audio.AudioProcessor;
import androidx.media3.common.audio.DefaultGainProvider;
import androidx.media3.common.audio.GainProcessor;
import androidx.media3.common.audio.SpeedProvider;
import androidx.media3.effect.Brightness;
import androidx.media3.effect.Contrast;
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
import java.util.List;

/** Projeyi Media3 Transformer'ın anlayacağı Composition'a çevirir. */
final class Disari {
    private Disari() {}

    static Composition olustur(Proje p) {
        return olustur(p, false);
    }

    /** onizleme: kısa kenar en çok 720 (telefonu yormadan canlı önizleme). */
    static Composition olustur(Proje p, boolean onizleme) {
        int[] boyut = p.ciktiBoyutu(onizleme ? 720 : 0);
        List<EditedMediaItem> ogeler = new ArrayList<>();
        int n = p.klipler.size();
        for (int i = 0; i < n; i++) {
            boolean kararma = "kararma".equals(p.gecis);
            boolean giris = !"yok".equals(p.gecis) && (i > 0 || kararma);
            boolean cikis = !"yok".equals(p.gecis) && (i < n - 1 || kararma);
            ogeler.add(oge(p.klipler.get(i), boyut[0], boyut[1], p.orijinalSes, p.gecis, giris, cikis));
        }
        List<EditedMediaItemSequence> diziler = new ArrayList<>();
        diziler.add(new EditedMediaItemSequence.Builder(ogeler)
                .experimentalSetForceAudioTrack(true)
                .build());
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
        return new Composition.Builder(diziler).build();
    }

    private static EditedMediaItem oge(Klip k, int en, int boy, boolean orijinalSes,
                                       String gecis, boolean giris, boolean cikis) {
        MediaItem.Builder mb = new MediaItem.Builder().setUri(k.uri);
        if (k.resim) {
            mb.setImageDurationMs(k.sonMs - k.basMs);
        } else {
            mb.setClippingConfiguration(new MediaItem.ClippingConfiguration.Builder()
                    .setStartPositionMs(k.basMs)
                    .setEndPositionMs(k.sonMs)
                    .build());
        }
        MediaItem mi = mb.build();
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
        if (k.resim) b.setFrameRate(30);
        else if (k.hiz != 1f) b.setSpeed(new SpeedParameters(sabitHiz(k.hiz), true));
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
            liste.add(TextOverlay.createStaticTextOverlay(katmanMetni(y, boy), ayar));
        }
        return new OverlayEffect(liste);
    }

    private static SpeedProvider sabitHiz(float hiz) {
        return new SpeedProvider() {
            @Override public float getSpeed(long zamanUs) { return hiz; }
            @Override public long getNextSpeedChangeTimeUs(long zamanUs) { return C.TIME_UNSET; }
        };
    }
}
