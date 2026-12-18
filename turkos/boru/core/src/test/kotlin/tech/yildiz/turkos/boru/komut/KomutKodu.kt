package tech.yildiz.turkos.boru.komut

/** Derlem testleri için ortak: örnek kurulu uygulamalar ve komutun karşılaştırılabilir kodu. */
object KomutKodu {
    val UYGULAMALAR = listOf(
        "Kamera" to "com.android.camera2", "WhatsApp" to "com.whatsapp", "YouTube" to "com.google.android.youtube",
        "Haritalar" to "com.google.android.apps.maps", "Hesap Makinesi" to "com.android.calculator2",
        "Spotify" to "com.spotify.music", "Instagram" to "com.instagram.android", "Galeri" to "com.android.gallery3d",
        "Chrome" to "com.android.chrome", "Saat" to "com.android.deskclock", "Telefon" to "com.android.dialer",
        "Mesajlar" to "com.android.messaging",
    ).map { (etiket, paket) -> Uygulama(etiket, paket) }

    fun kodla(k: Komut): String = when (k) {
        is Komut.UygulamaAc -> "uygulama:${k.uygulama.etiket}"
        is Komut.UygulamaBulunamadi -> "bulunamadi"
        is Komut.AyarAc -> "ayar:${k.ayar.name}"
        Komut.SaatSoyle -> "saat"
        Komut.TarihSoyle -> "tarih"
        is Komut.KisiselVeri -> "kisisel:${k.ne}"
        Komut.SesliDinleme -> "dinle"
        is Komut.GoruntuIncele -> "goruntu:${k.kaynak.kod}"
        is Komut.AlarmKur -> "alarm:%02d:%02d".format(k.saat, k.dakika)
        Komut.AlarmSaatiEksik -> "alarm-eksik"
        is Komut.ZamanlayiciKur -> "zamanlayici:${k.saniye}"
        Komut.ZamanlayiciSuresiEksik -> "zamanlayici-eksik"
        is Komut.NumaraCevir -> "numara:${k.numara}"
        is Komut.Medya -> "medya:${k.islem.name}"
        is Komut.Fener -> "fener:${k.acik}"
        is Komut.IsimleArama -> "isimle:${k.ad}"
        // Niyet modeli takvimi gün bilgisiz "kisisel:takvim" olarak verir; derlemler niyet düzeyinde karşılaştırır
        is Komut.TakvimOku -> "kisisel:takvim"
        is Komut.MesajYaz -> "mesaj:${k.alici}=${k.metin}"
        is Komut.Hatirla -> (if (k.ozel) "ozel-hatirla:" else "hatirla:") + k.metin
        Komut.HafizaGoster -> "hafiza-goster"
        is Komut.Unut -> "unut:${k.sorgu}"
        Komut.HepsiniUnut -> "hepsini-unut"
        is Komut.Ogret -> "ogret:${k.tetik}=${k.komut}"
        Komut.KisayollariGoster -> "kisayol-goster"
        is Komut.KisayolSil -> "kisayol-sil:${k.tetik}"
        is Komut.Desteklenmiyor -> "desteklenmiyor"
        Komut.Bos -> "bos"
        Komut.Anlasilmadi -> "anlasilmadi"
    }
}
