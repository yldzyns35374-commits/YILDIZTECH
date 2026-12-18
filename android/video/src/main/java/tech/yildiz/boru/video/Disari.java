package tech.yildiz.boru.video;

import android.graphics.Bitmap;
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
import androidx.media3.common.audio.GainProcessor.GainProvider;
import androidx.media3.common.audio.GainProcessor;
import androidx.media3.common.audio.SpeedProvider;
import androidx.media3.effect.BitmapOverlay;
import androidx.media3.effect.Brightness;
import androidx.media3.effect.FrameDropEffect;
import androidx.media3.effect.MatrixTransformation;
import androidx.media3.effect.Contrast;
import androidx.media3.effect.GaussianBlur;
import androidx.media3.effect.HslAdjustment;
import androidx.media3.effect.OverlayEffect;
import androidx.media3.effect.Presentation;
import androidx.media3.effect.RgbFilter;
import androidx.media3.effect.ScaleAndRotateTransformation;
import androidx.media3.effect.StaticOverlaySettings;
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
        long gecisUs = Math.max(100, p.gecisMs) * 1000;
        for (int i = 0; i < n; i++) {
            // geçiş iki klibe bölünür: önceki klip çıkarken bu klip girer. Kararma videonun
            // başına ve sonuna da yumuşak giriş-çıkış verir.
            String once = i > 0 ? p.gecisSonra(i - 1) : ("kararma".equals(p.gecis) ? "kararma" : "yok");
            String sonra = i < n - 1 ? p.gecisSonra(i) : ("kararma".equals(p.gecis) ? "kararma" : "yok");
            ogeler.add(oge(p.klipler.get(i), en, boy, p.orijinalSes, once, sonra, gecisUs));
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
        if (p.muzik != null) diziler.add(muzikDizisi(p, toplamUs));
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
                    .setEffects(new Effects(sesZinciri(s.gurultu, s.sesEfekti, sesAyari(s.ses, s.girisMs, s.cikisMs, sureUs / 1000)), Collections.emptyList()))
                    .build();
            EditedMediaItemSequence.Builder b = new EditedMediaItemSequence.Builder(Collections.singleton(C.TRACK_TYPE_AUDIO));
            if (basUs > 0) b.addGap(basUs);
            diziler.add(b.addItem(e).build());
        }
        Composition.Builder cb = new Composition.Builder(diziler);
        if (birlestir) cb.setVideoCompositorSettings(new Birlestirici(en, boy, ustSira));
        if (!onizleme && p.kareHizi > 0) {
            cb.setEffects(new Effects(Collections.emptyList(),
                    Collections.singletonList(FrameDropEffect.createDefaultFrameDropEffect(p.kareHizi))));
        }
        return cb.build();
    }

    /**
     * 🎵 Müzik: seçilen bölüm video boyunca tekrarlanır. Yumuşak başlangıç/bitiş ve seslendirme
     * sırasında kısma için her tekrar ayrı öğe olur (ses zarfı videonun zamanına göre hesaplanır).
     */
    private static EditedMediaItemSequence muzikDizisi(Proje p, long toplamUs) {
        long basMs = p.muzikBasMs;
        long sonMs = p.muzikSonMs(0);
        boolean zarf = p.muzikGirisMs > 0 || p.muzikCikisMs > 0 || (p.kisma && !kismaAraliklari(p).isEmpty());
        long parcaUs = sonMs < Long.MAX_VALUE / 8 ? (sonMs - basMs) * 1000 : 0;
        EditedMediaItemSequence.Builder d = new EditedMediaItemSequence.Builder(Collections.singleton(C.TRACK_TYPE_AUDIO));
        if (!zarf || parcaUs < 200_000) {
            MediaItem.ClippingConfiguration.Builder kirp = new MediaItem.ClippingConfiguration.Builder()
                    .setStartPositionMs(basMs);
            if (p.muzikBitisMs > p.muzikBasMs) kirp.setEndPositionMs(p.muzikBitisMs);
            MediaItem mi = new MediaItem.Builder().setUri(p.muzik).setClippingConfiguration(kirp.build()).build();
            List<AudioProcessor> ses = zarf
                    ? Collections.singletonList(new GainProcessor(new SesZarfi(p, 0, toplamUs)))
                    : sesAyari(p.muzikSes);
            d.addItem(new EditedMediaItem.Builder(mi).setRemoveVideo(true)
                    .setEffects(new Effects(ses, Collections.emptyList())).build());
            return d.setIsLooping(true).build();
        }
        for (long t = 0; t < toplamUs; t += parcaUs) {
            long sure = Math.min(parcaUs, toplamUs - t);
            if (sure < 20_000) break;
            MediaItem mi = new MediaItem.Builder().setUri(p.muzik)
                    .setClippingConfiguration(new MediaItem.ClippingConfiguration.Builder()
                            .setStartPositionMs(basMs).setEndPositionMs(basMs + sure / 1000).build())
                    .build();
            d.addItem(new EditedMediaItem.Builder(mi).setRemoveVideo(true)
                    .setEffects(new Effects(Collections.singletonList(new GainProcessor(new SesZarfi(p, t, toplamUs))),
                            Collections.emptyList()))
                    .build());
        }
        return d.build();
    }

    /** Seslendirmelerin (mikrofon kaydı) video içindeki aralıkları {baş, son} (us). */
    static List<long[]> kismaAraliklari(Proje p) {
        List<long[]> l = new ArrayList<>();
        for (SesKlibi s : p.sesler) {
            if (!SesKlibi.KAYIT.equals(s.tip) || s.ses <= 0f) continue;
            l.add(new long[]{s.konumMs * 1000, s.bitisMs() * 1000});
        }
        return l;
    }

    static final float KISMA_SEVIYESI = 0.25f;
    private static final long KISMA_RAMPA_US = 300_000;

    /** Müziğin videonun zamanındaki ses çarpanı (0..1): yumuşak giriş/çıkış ve kısma. */
    static float muzikZarfi(Proje p, List<long[]> kisma, long zamanUs, long toplamUs) {
        float e = 1f;
        long giris = p.muzikGirisMs * 1000, cikis = p.muzikCikisMs * 1000;
        if (giris > 0 && zamanUs < giris) e = Math.min(e, zamanUs / (float) giris);
        if (cikis > 0 && toplamUs - zamanUs < cikis) e = Math.min(e, Math.max(0, toplamUs - zamanUs) / (float) cikis);
        if (p.kisma) {
            float k = 1f;
            for (long[] a : kisma) {
                float u;
                if (zamanUs >= a[0] && zamanUs <= a[1]) u = 1f;
                else if (zamanUs < a[0]) u = Math.max(0f, 1f - (a[0] - zamanUs) / (float) KISMA_RAMPA_US);
                else u = Math.max(0f, 1f - (zamanUs - a[1]) / (float) KISMA_RAMPA_US);
                k = Math.min(k, 1f - (1f - KISMA_SEVIYESI) * u);
            }
            e *= k;
        }
        return Math.max(0f, Math.min(1f, e));
    }

    /** Müzik öğesi için ses zarfı: öğe videonun 'baslangicUs' anında başlar. */
    static final class SesZarfi implements GainProvider {
        private final Proje p;
        private final long baslangicUs, toplamUs;
        private final List<long[]> kisma;

        SesZarfi(Proje p, long baslangicUs, long toplamUs) {
            this.p = p;
            this.baslangicUs = baslangicUs;
            this.toplamUs = toplamUs;
            this.kisma = kismaAraliklari(p);
        }

        @Override
        public float getGainFactorAtSamplePosition(long ornek, int hz) {
            long us = ornek * 1_000_000L / Math.max(1, hz);
            return p.muzikSes * muzikZarfi(p, kisma, baslangicUs + us, toplamUs);
        }

        @Override
        public long isUnityUntil(long ornek, int hz) {
            return getGainFactorAtSamplePosition(ornek, hz) == 1f ? ornek + 1 : C.TIME_UNSET;
        }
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
                float[] d = u.durum(Math.max(0, zamanUs / 1000 - u.konumMs));
                float olcek = d[2] / u.enBuyukOlcek();
                return new StaticOverlaySettings.Builder()
                        .setBackgroundFrameAnchor(Katman.sinir(d[0]), Katman.sinir(d[1]))
                        .setOverlayFrameAnchor(0f, 0f)
                        .setAlphaScale(gorunur ? 1f : 0f)
                        .setScale(olcek, olcek)
                        .setRotationDegrees(-d[3])
                        .build();
            }
            return new StaticOverlaySettings.Builder().build();
        }
    }

    /** Resim içinde resim için katmanın piksel boyutu {en, boy} (çift sayılar). */
    static int[] ustBoyutu(UstKatman u, int ciktiEn) {
        return ustBoyutu(u, ciktiEn, u.olcek);
    }

    /** olcek: karenin genişliğine oranı (ana karelerde en büyüğü verilir). Daire kare olur. */
    static int[] ustBoyutu(UstKatman u, int ciktiEn, float olcek) {
        int w = Math.max(32, Math.round(ciktiEn * olcek)) & ~1;
        int h = u.sekil == Golge.SEKIL_DAIRE ? w : Math.max(32, Math.round(w * (float) u.boy / u.en)) & ~1;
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
        int[] b = ustBoyutu(u, ciktiEn, u.enBuyukOlcek());
        List<Effect> video = new ArrayList<>();
        video.add(Presentation.createForWidthAndHeight(b[0], b[1], Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP));
        ArkaSil arkaSil = ArkaSil.yap(u.arkaSil, u.arkaResim);
        if (arkaSil != null) video.add(arkaSil);   // ✂️ "saydam"da yalnız kişi görünür
        Golge g = u.golge();
        if (g != null) video.add(g);   // şekil, kenar, yeşil perde (saydamlık birleştiricide karışır)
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
        if (k.aynaVar()) video.add(ayna(k));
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

    /** ↔️ / ↕️ Aynalama: döndürmeden sonra, eksi ölçekle. */
    /** Aynalama (yatay ve/veya dikey); ayna yoksa null. */
    static Effect ayna(Klip k) {
        if (!k.aynaVar()) return null;
        return new ScaleAndRotateTransformation.Builder()
                .setScale(k.aynaYatay ? -1f : 1f, k.aynaDikey ? -1f : 1f)
                .build();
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
                                       String girisGecisi, String cikisGecisi, long gecisUs) {
        MediaItem mi = kaynakOgesi(k);
        List<Effect> video = new ArrayList<>();
        if (k.dondur != 0) {
            // Media3'te pozitif açı saat yönünün tersidir
            video.add(new ScaleAndRotateTransformation.Builder()
                    .setRotationDegrees(360 - k.dondur)
                    .build());
        }
        if (k.aynaVar()) video.add(ayna(k));
        // ✂️ arka plan silme: doğal renkler ve kenar boşlukları eklenmeden önce
        ArkaSil arkaSil = ArkaSil.yap("saydam".equals(k.arkaSil) ? "siyah" : k.arkaSil, k.arkaResim);
        if (arkaSil != null) video.add(arkaSil);
        long kaynakUs = (k.sonMs - k.basMs) * 1000;
        Effect renk = k.renkGecisiVar() ? Renk.gecisEfekti(k.kopya(), k.sureMs() * 1000) : Renk.efekt(k.renkMatrisi());
        if (renk != null) video.add(renk);
        video.addAll(Efektler.efekt(k.efekt, kaynakUs));
        video.add(Presentation.createForWidthAndHeight(en, boy, Presentation.LAYOUT_SCALE_TO_FIT));
        if (k.kadrajVar()) video.add(kadraj(k, en, boy));
        if (Math.abs(k.vinyet()) > 0.005f) video.add(Golge.vinyet(k.vinyet()));
        video.addAll(Efektler.gecis(girisGecisi, cikisGecisi, kaynakUs, gecisUs));
        if (k.yaziVar()) video.add(katmanlar(k, boy));
        float ses = orijinalSes ? k.sesSeviyesi() : 0f;
        EditedMediaItem.Builder b = new EditedMediaItem.Builder(mi)
                .setRemoveAudio(ses <= 0f)
                .setEffects(new Effects(ses > 0f ? sesZinciri(k.gurultu, k.sesEfekti, sesAyari(ses, k.sesGirisMs, k.sesCikisMs, kaynakUs / 1000))
                        : Collections.emptyList(), video));
        hizUygula(k, b);
        return b.build();
    }

    /** ✂️ Kadraj: kareyi büyütüp kaydırır (çerçeve dışına taşmadan). */
    static Effect kadraj(Klip k, int en, int boy) {
        if (k.takipVar()) return takipKadraji(k.kopya(), en, boy);
        float o = k.kadrajOlcek, x = k.kadrajX, y = k.kadrajY;
        return (MatrixTransformation) t -> {
            android.graphics.Matrix m = new android.graphics.Matrix();
            m.postScale(o, o);
            m.postTranslate(x, y);
            return m;
        };
    }

    /** 🎯 Otomatik kadraj: kişiyi her karede ortaya getirir (yol KisiTakip'ten). */
    static Effect takipKadraji(Klip k, int en, int boy) {
        float o = k.kadrajOlcek;
        float[] pay = KisiTakip.sigdirmaPayi(k.gorunenEn(), k.gorunenBoy(), en, boy);
        Efektler.Saat s = new Efektler.Saat();
        return (MatrixTransformation) t -> {
            long kaynak = k.resim ? 0 : k.basMs + k.ciktidanKaynak(s.yerel(t) / 1000);
            float[] yer = KisiTakip.konum(k.takip, kaynak);
            float[] p = KisiTakip.kaydirma(yer[0], yer[1], o, pay[0], pay[1], k.aynaYatay, k.aynaDikey);
            android.graphics.Matrix m = new android.graphics.Matrix();
            m.postScale(o, o);
            m.postTranslate(p[0], p[1]);
            return m;
        };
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

    /** Ses seviyesi ve yumuşak başla/bitir (ms; öğenin kendi zamanına göre, sureMs uzunluğunda). */
    static List<AudioProcessor> sesAyari(float seviye, long girisMs, long cikisMs, long sureMs) {
        if (girisMs <= 0 && cikisMs <= 0) return sesAyari(seviye);
        DefaultGainProvider.Builder g = new DefaultGainProvider.Builder(seviye);
        long gi = Math.min(girisMs, sureMs / 2) * 1000, ci = Math.min(cikisMs, sureMs / 2) * 1000;
        if (gi > 1) g.addFadeAt(0, gi, (i, n) -> seviye * i / (float) Math.max(1, n));
        if (ci > 1) g.addFadeAt(sureMs * 1000 - ci, ci, (i, n) -> seviye * (1f - i / (float) Math.max(1, n)));
        List<AudioProcessor> l = new ArrayList<>();
        l.add(new GainProcessor(g.build()));
        return l;
    }

    /** 🧹 Gürültü azaltma önce (ham seste en iyi çalışır), 🎤 ses değiştirici sonra, seviye ve yumuşatma en son. */
    static List<AudioProcessor> sesZinciri(String gurultu, String sesEfekti, List<AudioProcessor> seviye) {
        List<AudioProcessor> l = new ArrayList<>(Gurultu.islemciler(gurultu));
        l.addAll(SesDegistir.islemciler(sesEfekti));
        l.addAll(seviye);
        return l;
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
            liste.add(new YaziKatmani(y, boy, k.sureMs()));
        }
        return new OverlayEffect(liste);
    }

    /**
     * 🔤 Yazı/çıkartma katmanı: YaziCizer'in çizdiği resim. Zamanlama, giriş/çıkış animasyonu,
     * döndürme ve ana karelerle hareket burada uygulanır.
     */
    static final class YaziKatmani extends BitmapOverlay {
        private final Katman y;
        private final int boy;
        private final long klipSureMs;
        private final float enBuyuk;   // ana karelerdeki en büyük boyut: büyütünce bulanmasın
        private final Efektler.Saat saat = new Efektler.Saat();
        private Bitmap son;
        private int sonHarf = -3;
        private long[] zamanlar;

        YaziKatmani(Katman y, int boy, long klipSureMs) {
            this.y = y.kopya();
            this.boy = boy;
            this.klipSureMs = klipSureMs;
            float b = y.boyut;
            for (Katman.AnaKare a : y.anaKareler) b = Math.max(b, a.boyut);
            this.enBuyuk = b;
        }

        private long yerelMs(long t) {
            return saat.yerel(t) / 1000;
        }

        @Override
        public Bitmap getBitmap(long t) {
            String m = y.metin.trim();
            if (Karaoke.gecerli(y.karaoke)) {
                // 🎤 karaoke: resim yalnızca konuşulan kelime değişince yeniden çizilir
                if (zamanlar == null) zamanlar = Karaoke.zamanlar(m, y.kelimeler, y.basMs, y.bitMs > y.basMs ? y.bitMs : klipSureMs);
                int etkin = Karaoke.etkin(zamanlar, yerelMs(t));
                if (son == null || etkin != sonHarf) {
                    Katman olcekli = y.kopya();
                    olcekli.boyut = enBuyuk;
                    float piksel = katmanPiksel(olcekli, boy);
                    if ("kelime".equals(y.karaoke)) {
                        String[] k = Karaoke.kelimeler(m);
                        son = YaziCizer.ciz(y, k.length == 0 ? " " : k[Math.max(0, Math.min(k.length - 1, etkin))], piksel * 1.25f);
                    } else {
                        son = YaziCizer.ciz(y, m, piksel, etkin);
                    }
                    sonHarf = etkin;
                }
                return son;
            }
            int harf = m.length();
            if ("daktilo".equals(y.giris)) {
                harf = Math.max(1, Math.round(m.length() * y.anim(yerelMs(t), klipSureMs)[3]));
            }
            if (son == null || harf != sonHarf) {
                Katman olcekli = y.kopya();
                olcekli.boyut = enBuyuk;
                son = YaziCizer.ciz(y, m.substring(0, Math.min(m.length(), harf)), katmanPiksel(olcekli, boy));
                sonHarf = harf;
            }
            return son;
        }

        @Override
        public OverlaySettings getOverlaySettings(long t) {
            long yerel = yerelMs(t);
            float[] a = y.anim(yerel, klipSureMs);
            float[] d = y.durum(yerel);
            boolean gorunur = y.gorunur(yerel, klipSureMs);
            float olcek = Math.max(0.05f, a[1] * d[2] / enBuyuk);
            return new StaticOverlaySettings.Builder()
                    .setBackgroundFrameAnchor(Katman.sinir(d[0]), Math.max(-1f, Math.min(1f, Katman.sinir(d[1]) + a[2])))
                    .setOverlayFrameAnchor(0f, 0f)
                    .setAlphaScale(gorunur ? Math.max(0f, Math.min(1f, a[0])) : 0f)
                    .setScale(olcek, olcek)
                    .setRotationDegrees(-(d[3] + a[4]))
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
