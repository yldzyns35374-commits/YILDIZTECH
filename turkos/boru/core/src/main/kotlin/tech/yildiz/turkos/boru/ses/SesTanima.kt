package tech.yildiz.turkos.boru.ses

import tech.yildiz.turkos.boru.guvenlik.Yetki

/** Konuşma tanımanın nerede yapılacağı. */
enum class TanimaModu {
    /** Ses cihazdan çıkmaz. Tercih edilen mod. */
    CIHAZ_USTU,

    /** Ses, cihazın varsayılan tanıma hizmetine (genellikle ağ tabanlı) gider. */
    AG,
}

/** Sesli komut ekranının bir sonraki adımı. */
sealed class SesKarari {
    /** BÖRÜ düzeyinde kullanıcı onayı gerekiyor (MIKROFON veya AG_SES_TANIMA). */
    data class BoruOnayiGerekli(val yetki: Yetki) : SesKarari()

    /** Android çalışma zamanı izni (RECORD_AUDIO) istenmeli. */
    data object AndroidIzniGerekli : SesKarari()

    data class Dinle(val mod: TanimaModu) : SesKarari()

    /** Cihazda hiçbir konuşma tanıma hizmeti yok. */
    data object TanimaYok : SesKarari()
}

/** Cihazın o anki durumu; Android katmanı doldurur. */
data class SesDurumu(
    val boruMikrofonIzni: Boolean,
    val androidMikrofonIzni: Boolean,
    /** Cihaz üstü Türkçe model kurulu ve kullanılabilir mi. */
    val cihazUstuTurkce: Boolean,
    /** Herhangi bir (ağ dahil) tanıma hizmeti var mı. */
    val tanimaHizmetiVar: Boolean,
    val boruAgTanimaIzni: Boolean,
)

/**
 * Sesli komutun güvenli akışı. Sıra önemlidir:
 *  1. BÖRÜ mikrofon onayı (kullanıcı BÖRÜ'ye mikrofonu açtığını bilmeli)
 *  2. Android RECORD_AUDIO izni
 *  3. Cihaz üstü Türkçe varsa onu kullan
 *  4. Yoksa ağ tabanlı tanıma, ama yalnızca AYRI bir onayla (ses cihazdan çıkacak)
 */
object SesTanima {
    const val DIL = "tr-TR"

    fun karar(d: SesDurumu): SesKarari = when {
        !d.boruMikrofonIzni -> SesKarari.BoruOnayiGerekli(Yetki.MIKROFON)
        !d.androidMikrofonIzni -> SesKarari.AndroidIzniGerekli
        d.cihazUstuTurkce -> SesKarari.Dinle(TanimaModu.CIHAZ_USTU)
        !d.tanimaHizmetiVar -> SesKarari.TanimaYok
        !d.boruAgTanimaIzni -> SesKarari.BoruOnayiGerekli(Yetki.AG_SES_TANIMA)
        else -> SesKarari.Dinle(TanimaModu.AG)
    }

    // android.speech.SpeechRecognizer hata kodlarının aynısı (API 31+ değerleri dahil).
    const val HATA_AG_ZAMAN_ASIMI = 1
    const val HATA_AG = 2
    const val HATA_SES = 3
    const val HATA_SUNUCU = 4
    const val HATA_ISTEMCI = 5
    const val HATA_KONUSMA_ZAMAN_ASIMI = 6
    const val HATA_ESLESME_YOK = 7
    const val HATA_MESGUL = 8
    const val HATA_IZIN = 9
    const val HATA_COK_ISTEK = 10
    const val HATA_SUNUCU_KOPTU = 11
    const val HATA_DIL_DESTEKLENMIYOR = 12
    const val HATA_DIL_KULLANILAMIYOR = 13

    /** Cihaz üstü tanıyıcı Türkçeyi desteklemiyorsa ağ moduna geçmeyi önermek gerekir. */
    fun dilHatasiMi(kod: Int) = kod == HATA_DIL_DESTEKLENMIYOR || kod == HATA_DIL_KULLANILAMIYOR

    /**
     * Tanıma hizmetinden kaynaklanan hatalar: başka bir hizmetle yeniden denemeye değer.
     * Kullanıcı kaynaklı olanlar (duyulmadı, izin yok, çok istek) DEĞİL.
     * (Vivo V50 Lite'ta varsayılan hizmet Türkçede ağ hatası verdi, klavyenin Google tanıması çalıştı.)
     */
    fun baskaHizmetDenenmeli(kod: Int) = kod in setOf(
        HATA_AG_ZAMAN_ASIMI, HATA_AG, HATA_SUNUCU, HATA_ISTEMCI, HATA_MESGUL,
        HATA_SUNUCU_KOPTU, HATA_DIL_DESTEKLENMIYOR, HATA_DIL_KULLANILAMIYOR,
    )

    /** Bilinen, Türkçe destekleyen tanıma hizmeti paketleri: önce bunlar denenir. */
    private val ONCELIKLI_PAKETLER = listOf("com.google.android.tts", "com.google.android.googlequicksearchbox", "com.google.android.as")

    /**
     * Ağ modunda denenecek hizmetler: önce sistem varsayılanı (null), sonra kurulu hizmetler
     * (Google'ınkiler önce), yinelenmeden. Bileşen adları "paket/sınıf" biçimindedir.
     */
    fun hizmetSirasi(kurulu: List<String>): List<String?> {
        val benzersiz = kurulu.distinct()
        val oncelikli = ONCELIKLI_PAKETLER.flatMap { p -> benzersiz.filter { it.substringBefore('/') == p } }
        return listOf<String?>(null) + oncelikli + (benzersiz - oncelikli.toSet())
    }

    fun hataMesaji(kod: Int): String = when (kod) {
        HATA_AG_ZAMAN_ASIMI, HATA_AG, HATA_SUNUCU, HATA_SUNUCU_KOPTU -> "İnternet bağlantısıyla ilgili bir sorun oldu."
        HATA_SES -> "Mikrofondan ses alınamadı."
        HATA_KONUSMA_ZAMAN_ASIMI, HATA_ESLESME_YOK -> "Seni duyamadım. Tekrar dener misin?"
        HATA_MESGUL -> "Konuşma tanıma şu an meşgul. Biraz sonra dene."
        HATA_IZIN -> "Mikrofon izni yok."
        HATA_COK_ISTEK -> "Çok fazla istek gönderildi. Biraz bekle."
        HATA_DIL_DESTEKLENMIYOR, HATA_DIL_KULLANILAMIYOR -> "Bu cihazda Türkçe konuşma tanıma kullanılamıyor."
        else -> "Konuşma tanımada bir hata oldu."
    }

    /**
     * Tanıyıcının aday listesinden en iyisini seçer. Güven puanları verilmişse en yükseği,
     * yoksa ilk (tanıyıcının kendi sıralaması) seçilir. Boş adaylar atlanır.
     */
    fun enIyiSonuc(adaylar: List<String>, guvenler: FloatArray? = null): String? {
        val gecerli = adaylar.indices.filter { adaylar[it].isNotBlank() }
        if (gecerli.isEmpty()) return null
        val secilen = if (guvenler != null && guvenler.size == adaylar.size) {
            gecerli.maxBy { guvenler[it] }
        } else {
            gecerli.first()
        }
        return adaylar[secilen].trim()
    }
}
