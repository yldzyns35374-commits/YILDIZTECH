package tech.yildiz.boru.video;

/**
 * 🧩 Hazır şablonlar: tek dokunuşla oran, efekt, filtre, geçiş, başlık yazısı, çıkartma,
 * hız eğrisi ve açılış sesi. Şablon yeniden seçilince öncekinin eklediği yazı ve sesler kalkar;
 * kullanıcının kendi eklediklerine dokunulmaz.
 */
final class Sablonlar {
    private Sablonlar() {}

    static final class Sablon {
        final String kimlik, ad, aciklama;
        String oran = "9:16", gecis = "kararma", filtre = "yok", egri = "yok", arka = "bulanik";
        String[] fotoEfektleri = {"yakinlas"}, videoEfektleri = {"yok"};
        long fotoMs = 3000;
        String baslik, baslikGiris = "buyume", kapanis, ses;
        int baslikRenk = 0xFFFFFFFF;
        String baslikStil = "kutu";
        String[] cikartmalar = {};

        Sablon(String kimlik, String ad, String aciklama) {
            this.kimlik = kimlik;
            this.ad = ad;
            this.aciklama = aciklama;
        }
    }

    static final Sablon[] HEPSI;

    static {
        Sablon dg = new Sablon("dogum_gunu", "🎂 Doğum günü", "Neşeli, renkli; başlık ve konfeti çıkartmaları");
        dg.fotoEfektleri = new String[]{"yakinlas", "zipla", "uzaklas", "nabiz"};
        dg.videoEfektleri = new String[]{"yok", "nabiz"};
        dg.filtre = "sicak";
        dg.gecis = "yakinlasma";
        dg.fotoMs = 2500;
        dg.baslik = "İyi ki doğdun! 🎂";
        dg.baslikGiris = "ziplama";
        dg.baslikRenk = 0xFFFFD43B;
        dg.baslikStil = "renkli";
        dg.kapanis = "Nice mutlu yıllara ❤️";
        dg.cikartmalar = new String[]{"🎉", "🥳", "🎂"};
        dg.ses = "tada";

        Sablon gz = new Sablon("gezi", "✈️ Gezi", "Kayan kamera, canlı renkler, yer işareti");
        gz.oran = "16:9";
        gz.fotoEfektleri = new String[]{"saga_kay", "yukari_kay", "yakinlas"};
        gz.filtre = "canli";
        gz.baslik = "Gezi günlüğü ✈️";
        gz.baslikGiris = "kayma";
        gz.baslikStil = "sade";
        gz.kapanis = "Bir sonraki maceraya kadar 👋";
        gz.cikartmalar = new String[]{"📍"};
        gz.ses = "whoosh";

        Sablon hk = new Sablon("hikaye", "📱 Hikâye", "Dikey 9:16, hızlı ve ritimli; paylaşmaya hazır");
        hk.fotoEfektleri = new String[]{"nabiz", "yakinlas"};
        hk.videoEfektleri = new String[]{"yok"};
        hk.gecis = "yakinlasma";
        hk.fotoMs = 2000;
        hk.baslik = "Bugün ✨";
        hk.baslikGiris = "daktilo";
        hk.baslikStil = "sade";
        hk.ses = "pop";

        Sablon an = new Sablon("ani", "🎞️ Anılar", "Eski film havası, yavaş geçişler");
        an.oran = "orijinal";
        an.arka = "siyah";
        an.fotoEfektleri = new String[]{"eski_film"};
        an.videoEfektleri = new String[]{"eski_film"};
        an.fotoMs = 4000;
        an.baslik = "Anılar";
        an.baslikGiris = "solma";
        an.baslikStil = "sade";

        Sablon en = new Sablon("enerjik", "⚡ Enerjik", "Hız eğrisi, flaş ve zıplama; spor ve dans için");
        en.fotoEfektleri = new String[]{"zipla", "flas", "sarsinti"};
        en.videoEfektleri = new String[]{"flas", "yok"};
        en.filtre = "kontrast";
        en.gecis = "yakinlasma";
        en.egri = "montaj";
        en.fotoMs = 1500;
        en.baslik = "HAZIR MISIN? ⚡";
        en.baslikGiris = "ziplama";
        en.baslikRenk = 0xFFFF6B6B;
        en.baslikStil = "renkli";
        en.ses = "davul";

        Sablon sn = new Sablon("sinematik", "🎬 Sinematik", "Geniş ekran, soğuk tonlar, yavaş kamera");
        sn.oran = "16:9";
        sn.arka = "siyah";
        sn.fotoEfektleri = new String[]{"uzaklas", "yakinlas"};
        sn.filtre = "soguk";
        sn.fotoMs = 4000;
        sn.baslik = "Bir BÖRÜ Video yapımı";
        sn.baslikGiris = "solma";
        sn.baslikStil = "sade";

        Sablon rm = new Sablon("romantik", "💕 Romantik", "Yumuşak rüya efekti, pembe yazı ve kalpler");
        rm.fotoEfektleri = new String[]{"ruya", "yakinlas"};
        rm.videoEfektleri = new String[]{"ruya"};
        rm.filtre = "sicak";
        rm.fotoMs = 3500;
        rm.baslik = "Seninle her an 💕";
        rm.baslikGiris = "solma";
        rm.baslikRenk = 0xFFF783AC;
        rm.baslikStil = "sade";
        rm.cikartmalar = new String[]{"❤️", "🌸"};
        rm.ses = "zil";

        Sablon bs = new Sablon("basari", "🏆 Başarı / mezuniyet", "Kutlama yazısı, ışık efekti ve alkış");
        bs.fotoEfektleri = new String[]{"isik", "yakinlas", "uzaklas"};
        bs.gecis = "yakinlasma";
        bs.baslik = "Tebrikler! 🏆";
        bs.baslikGiris = "buyume";
        bs.baslikRenk = 0xFFFFD43B;
        bs.baslikStil = "kutu";
        bs.kapanis = "Gurur duyuyoruz 👏";
        bs.cikartmalar = new String[]{"⭐", "👏"};
        bs.ses = "alkis";

        HEPSI = new Sablon[]{dg, gz, hk, an, en, sn, rm, bs};
    }

    static Sablon bul(String kimlik) {
        for (Sablon s : HEPSI) if (s.kimlik.equals(kimlik)) return s;
        return null;
    }

    /** Şablonu projeye uygular. paket: hazır seslerin adresi için uygulama paketi. */
    static void uygula(Proje p, Sablon s, String paket) {
        if (p.klipler.isEmpty()) return;
        // önceki şablonun izleri
        for (Klip k : p.klipler) k.katmanlar.removeIf(y -> y.sablon);
        p.sesler.removeIf(x -> SesKlibi.SABLON.equals(x.tip));
        p.oran = s.oran;
        p.gecis = s.gecis;
        p.arkaPlan = s.arka;
        int fi = 0, vi = 0;
        for (Klip k : p.klipler) {
            k.filtre = s.filtre;
            if (k.resim) {
                k.sonMs = k.basMs + s.fotoMs;
                k.efekt = s.fotoEfektleri[fi++ % s.fotoEfektleri.length];
            } else {
                k.efekt = s.videoEfektleri[vi++ % s.videoEfektleri.length];
                k.hizEgri = s.egri;
            }
        }
        Klip ilk = p.klipler.get(0);
        if (s.baslik != null) {
            Katman y = Katman.yazi(s.baslik, "orta");
            y.renk = s.baslikRenk;
            y.stil = s.baslikStil;
            y.boyut = 1.4f;
            y.giris = s.baslikGiris;
            y.cikis = "solma";
            y.bitMs = Math.min(ilk.sureMs(), 2800);
            y.sablon = true;
            ilk.katmanlar.add(y);
        }
        float[] xler = {-0.6f, 0.6f, 0f};
        float[] yler = {0.65f, 0.6f, -0.55f};
        for (int i = 0; i < s.cikartmalar.length && i < 3; i++) {
            Katman c = Katman.cikartma(s.cikartmalar[i]);
            c.x = xler[i];
            c.y = yler[i];
            c.giris = "ziplama";
            c.basMs = 200L * i;
            c.sablon = true;
            ilk.katmanlar.add(c);
        }
        if (s.kapanis != null && p.klipler.size() > 1) {
            Klip son = p.klipler.get(p.klipler.size() - 1);
            Katman y = Katman.yazi(s.kapanis, "alt");
            y.renk = s.baslikRenk;
            y.stil = s.baslikStil;
            y.giris = "solma";
            y.sablon = true;
            son.katmanlar.add(y);
        }
        if (s.ses != null) {
            SesKlibi x = new SesKlibi(SesKlibi.hazirUri(paket, s.ses), SesKlibi.SABLON,
                    "Şablon sesi", 0, 1500);
            x.ses = 0.8f;
            p.sesler.add(x);
        }
    }
}
