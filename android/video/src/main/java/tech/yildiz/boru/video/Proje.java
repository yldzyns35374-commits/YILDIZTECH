package tech.yildiz.boru.video;

import android.net.Uri;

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
