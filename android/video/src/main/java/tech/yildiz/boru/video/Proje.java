package tech.yildiz.boru.video;

import android.net.Uri;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/** Düzenlenen proje: klipler sırayla arka arkaya birleştirilir. */
final class Proje {
    final List<Klip> klipler = new ArrayList<>();
    String oran = "orijinal";   // orijinal / 9:16 / 16:9 / 1:1
    int kalite;                 // 0 = otomatik (en çok 1080), yoksa kısa kenar: 480/720/1080
    Uri muzik;
    String muzikAdi;
    boolean orijinalSes = true;
    String gecis = "yok";       // klipler arası: yok / kararma / yakinlasma
    float muzikSes = 0.8f;      // müzik seviyesi: 0 – 1
    long muzikBasMs;            // müziğin kullanılan bölümü: başlangıç
    long muzikBitisMs;          // bitiş (0 = sonuna kadar)
    long muzikSureMs;           // müziğin tamamı (bilinmiyorsa 0)
    String kimlik;              // taslak dosyasının adı (ilk kayıtta verilir)
    String ad;                  // kullanıcının verdiği ad (boşsa tarih gösterilir)
    String arkaPlan = "siyah";  // oran dışında kalan yer: siyah / bulanik
    final List<SesKlibi> sesler = new ArrayList<>();    // seslendirme ve ses efektleri
    final List<UstKatman> ustler = new ArrayList<>();   // resim içinde resim
    long gecisMs = 400;         // geçiş süresi
    long[] vuruslar;            // 🥁 müziğin vuruşları (müzik dosyasının başından, ms)
    String vurusKaynagi;        // vuruşların ait olduğu müzik (değişince geçersiz)
    int bpm;
    long muzikGirisMs, muzikCikisMs;   // müziğin yumuşak başlayıp bitmesi (0 = yok)
    boolean kisma = true;       // seslendirme sırasında müziği kendiliğinden kıs
    int kareHizi;               // dışa aktarma: 0 = kaynağınki, 24 / 30
    boolean yuksekKalite;       // dışa aktarma: daha yüksek bit hızı

    /** Geri al için tam kopya. */
    Proje kopya() {
        Proje p = new Proje();
        for (Klip k : klipler) p.klipler.add(k.kopya());
        p.oran = oran;
        p.kalite = kalite;
        p.muzik = muzik;
        p.muzikAdi = muzikAdi;
        p.orijinalSes = orijinalSes;
        p.gecis = gecis;
        p.muzikSes = muzikSes;
        p.muzikBasMs = muzikBasMs;
        p.muzikBitisMs = muzikBitisMs;
        p.muzikSureMs = muzikSureMs;
        p.kimlik = kimlik;
        p.ad = ad;
        p.arkaPlan = arkaPlan;
        p.gecisMs = gecisMs;
        p.muzikGirisMs = muzikGirisMs;
        p.muzikCikisMs = muzikCikisMs;
        p.kisma = kisma;
        p.kareHizi = kareHizi;
        p.yuksekKalite = yuksekKalite;
        p.vuruslar = vuruslar;
        p.vurusKaynagi = vurusKaynagi;
        p.bpm = bpm;
        for (SesKlibi x : sesler) p.sesler.add(x.kopya());
        for (UstKatman x : ustler) p.ustler.add(x.kopya());
        return p;
    }

    void yukle(Proje p) {
        klipler.clear();
        klipler.addAll(p.klipler);
        oran = p.oran;
        kalite = p.kalite;
        muzik = p.muzik;
        muzikAdi = p.muzikAdi;
        orijinalSes = p.orijinalSes;
        gecis = p.gecis;
        muzikSes = p.muzikSes;
        muzikBasMs = p.muzikBasMs;
        muzikBitisMs = p.muzikBitisMs;
        muzikSureMs = p.muzikSureMs;
        kimlik = p.kimlik;
        ad = p.ad;
        arkaPlan = p.arkaPlan;
        gecisMs = p.gecisMs;
        muzikGirisMs = p.muzikGirisMs;
        muzikCikisMs = p.muzikCikisMs;
        kisma = p.kisma;
        kareHizi = p.kareHizi;
        yuksekKalite = p.yuksekKalite;
        vuruslar = p.vuruslar;
        vurusKaynagi = p.vurusKaynagi;
        bpm = p.bpm;
        sesler.clear();
        sesler.addAll(p.sesler);
        ustler.clear();
        ustler.addAll(p.ustler);
    }

    /** Yeni boş proje (taslak kimliği sıfırlanır). */
    void temizle() {
        yukle(new Proje());
    }

    JSONObject json() throws JSONException {
        JSONArray k = new JSONArray();
        for (Klip x : klipler) k.put(x.json());
        JSONObject j = new JSONObject().put("surum", 1).put("klipler", k).put("oran", oran)
                .put("kalite", kalite).put("orijinalSes", orijinalSes).put("gecis", gecis)
                .put("muzikSes", muzikSes).put("sureMs", toplamSureMs()).put("arkaPlan", arkaPlan)
                .put("gecisMs", gecisMs).put("muzikGiris", muzikGirisMs).put("muzikCikis", muzikCikisMs)
                .put("kisma", kisma).put("kareHizi", kareHizi).put("yuksekKalite", yuksekKalite);
        JSONArray s = new JSONArray();
        for (SesKlibi x : sesler) s.put(x.json());
        j.put("sesler", s);
        JSONArray u = new JSONArray();
        for (UstKatman x : ustler) u.put(x.json());
        j.put("ustler", u);
        if (ad != null) j.put("ad", ad);
        if (muzik != null) {
            j.put("muzik", muzik.toString()).put("muzikAdi", muzikAdi)
                    .put("muzikBas", muzikBasMs).put("muzikBitis", muzikBitisMs).put("muzikSure", muzikSureMs);
            if (vuruslar != null && muzik.toString().equals(vurusKaynagi)) {
                JSONArray v = new JSONArray();
                for (long b : vuruslar) v.put(b);
                j.put("vuruslar", v).put("bpm", bpm);
            }
        }
        return j;
    }

    /** Klipler hariç proje ayarlarını okur (klipler ayrıca, dosyaları yeniden açılarak eklenir). */
    void ayarlariOku(JSONObject j) {
        oran = j.optString("oran", "orijinal");
        kalite = j.optInt("kalite", 0);
        orijinalSes = j.optBoolean("orijinalSes", true);
        gecis = j.optString("gecis", "yok");
        muzikSes = (float) Math.max(0, Math.min(1, j.optDouble("muzikSes", 0.8)));
        ad = j.has("ad") ? j.optString("ad") : null;
        String m = j.optString("muzik", "");
        muzik = m.isEmpty() ? null : Uri.parse(m);
        muzikAdi = j.optString("muzikAdi", "müzik");
        muzikBasMs = Math.max(0, j.optLong("muzikBas", 0));
        muzikBitisMs = Math.max(0, j.optLong("muzikBitis", 0));
        muzikSureMs = Math.max(0, j.optLong("muzikSure", 0));
        arkaPlan = j.optString("arkaPlan", "siyah");
        gecisMs = Math.max(100, Math.min(1500, j.optLong("gecisMs", 400)));
        muzikGirisMs = Math.max(0, Math.min(10000, j.optLong("muzikGiris", 0)));
        muzikCikisMs = Math.max(0, Math.min(10000, j.optLong("muzikCikis", 0)));
        kisma = j.optBoolean("kisma", true);
        kareHizi = j.optInt("kareHizi", 0);
        yuksekKalite = j.optBoolean("yuksekKalite", false);
        JSONArray v = j.optJSONArray("vuruslar");
        if (v != null && muzik != null) {
            vuruslar = new long[Math.min(v.length(), 5000)];
            for (int i = 0; i < vuruslar.length; i++) vuruslar[i] = v.optLong(i);
            vurusKaynagi = muzik.toString();
            bpm = j.optInt("bpm", 0);
        } else {
            vuruslar = null;
            vurusKaynagi = null;
            bpm = 0;
        }
        sesler.clear();
        JSONArray s = j.optJSONArray("sesler");
        if (s != null) for (int i = 0; i < s.length(); i++) {
            JSONObject o = s.optJSONObject(i);
            if (o != null && !o.optString("uri").isEmpty()) sesler.add(SesKlibi.oku(o));
        }
        // üst katmanlar dosyaları yeniden okunarak eklenir (Taslaklar / projeAc)
    }

    /** i. klipten sonraki geçiş (klibin kendi seçimi, yoksa projenin). */
    String gecisSonra(int i) {
        if (i < 0 || i >= klipler.size()) return "yok";
        String g = klipler.get(i).gecis;
        return g == null || g.isEmpty() ? gecis : g;
    }

    boolean bulanikMi() { return "bulanik".equals(arkaPlan); }

    /** Müziğin kullanılan bölümünün sonu (bitiş seçilmediyse müziğin sonu). */
    long muzikSonMs(long tamSure) {
        long tam = tamSure > 0 ? tamSure : muzikSureMs;
        if (muzikBitisMs > muzikBasMs) return tam > 0 ? Math.min(muzikBitisMs, tam) : muzikBitisMs;
        return tam > 0 ? tam : Long.MAX_VALUE / 4;
    }

    /** i. klibin çıktıdaki başlangıcı (ms). */
    long baslangicMs(int i) {
        long t = 0;
        for (int n = 0; n < i && n < klipler.size(); n++) t += klipler.get(n).sureMs();
        return t;
    }

    long toplamSureMs() {
        long t = 0;
        for (Klip k : klipler) t += k.sureMs();
        return t;
    }

    /** Çıktı boyutu {en, boy}: kısa kenar kaliteye göre, oran seçime göre; çift sayılar. */
    int[] ciktiBoyutu() {
        return ciktiBoyutu(0);
    }

    /** azamiKisa > 0 ise kısa kenar en çok bu kadar olur (önizleme için). */
    int[] ciktiBoyutu(int azamiKisa) {
        Klip ilk = klipler.get(0);
        float oranDegeri;
        switch (oran) {
            case "9:16": oranDegeri = 9f / 16f; break;
            case "16:9": oranDegeri = 16f / 9f; break;
            case "1:1": oranDegeri = 1f; break;
            default: oranDegeri = (float) ilk.gorunenEn() / Math.max(1, ilk.gorunenBoy());
        }
        int kisa = kalite > 0 ? kalite
                : Math.min(1080, Math.min(ilk.gorunenEn(), ilk.gorunenBoy()));
        if (azamiKisa > 0) kisa = Math.min(kisa, azamiKisa);
        kisa = Math.max(144, kisa);
        int en, boy;
        if (oranDegeri >= 1f) {
            boy = kisa;
            en = Math.round(kisa * oranDegeri);
        } else {
            en = kisa;
            boy = Math.round(kisa / oranDegeri);
        }
        return new int[]{en & ~1, boy & ~1};
    }
}
