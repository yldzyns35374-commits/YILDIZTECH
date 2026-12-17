package tech.yildiz.boru.video;

import android.graphics.Bitmap;
import android.net.Uri;

/** Zaman çizelgesindeki tek klip: kaynak video + bu klibe özel düzenlemeler. */
final class Klip {
    final Uri uri;
    final long kaynakSureMs;
    final int en, boy;          // döndürme bilgisi uygulanmış görünen boyut
    final boolean sesVar;
    Bitmap kucukResim;

    long basMs, sonMs;          // kırpma aralığı (kaynak videonun içinde)
    float hiz = 1f;
    boolean sessiz;
    int dondur;                 // saat yönünde: 0, 90, 180, 270
    String filtre = "yok";
    String efekt = "yok";       // yakinlas / uzaklas / nabiz / sarsinti / ayna / ruya / isik
    String yazi = "";
    String yaziKonum = "alt";   // ust / orta / alt

    Klip(Uri uri, long kaynakSureMs, int en, int boy, boolean sesVar, Bitmap kucukResim) {
        this.uri = uri;
        this.kaynakSureMs = kaynakSureMs;
        this.en = en;
        this.boy = boy;
        this.sesVar = sesVar;
        this.kucukResim = kucukResim;
        this.basMs = 0;
        this.sonMs = kaynakSureMs;
    }

    /** Çıktıdaki süre (hız uygulanmış). */
    long sureMs() {
        return (long) ((sonMs - basMs) / hiz);
    }

    Klip kopya() {
        Klip k = new Klip(uri, kaynakSureMs, en, boy, sesVar, kucukResim);
        k.basMs = basMs;
        k.sonMs = sonMs;
        k.hiz = hiz;
        k.sessiz = sessiz;
        k.dondur = dondur;
        k.filtre = filtre;
        k.efekt = efekt;
        k.yazi = yazi;
        k.yaziKonum = yaziKonum;
        return k;
    }

    /** Döndürme sonrası görünen en/boy. */
    int gorunenEn() { return dondur % 180 == 0 ? en : boy; }
    int gorunenBoy() { return dondur % 180 == 0 ? boy : en; }
}
