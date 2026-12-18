package tech.yildiz.turkos.boru.guvenlik

/**
 * BÖRÜ'nün yapabileceği işlerin yetki türleri.
 *
 * [hassas] olanlar kullanıcının AÇIK onayı olmadan asla verilmez ve varsayılan
 * olarak kapalıdır. Hassas olmayanlar (uygulama/ayar ekranı açmak) varsayılan açıktır
 * ama kullanıcı istediği an kapatabilir.
 */
enum class Yetki(val aciklama: String, val hassas: Boolean) {
    UYGULAMA_ACMA("Uygulama başlatma", hassas = false),
    AYAR_ACMA("Ayar ekranlarını açma", hassas = false),
    ALARM_KURMA("Alarm ve zamanlayıcı kurma", hassas = false),
    MEDYA_KONTROL("Müzik/video oynatma kontrolü ve ses düzeyi", hassas = false),
    FENER("El fenerini açıp kapatma", hassas = false),

    /** Yalnızca çevirici açılır, numara yazılır; aramayı kullanıcı kendisi başlatır. */
    ARAMA("Çeviricide numara hazırlama", hassas = false),

    /** Yalnızca mesaj uygulamasında taslak açılır; mesajı kullanıcı kendisi gönderir. SMS izni YOK. */
    MESAJ_TASLAGI("Mesaj uygulamasında taslak hazırlama", hassas = false),
    /**
     * "Annemi ara" denince aramanın kendiliğinden başlaması (3 sn iptal edilebilir geri sayımla).
     * Kapalıyken yalnızca çevirici açılır. Android'in telefon izni ayrıca istenir.
     */
    ARAMA_BASLATMA("Söylediğin kişiyi ya da numarayı doğrudan aramak", hassas = true),
    MIKROFON("Mikrofonu dinleme", hassas = true),
    KAMERA("Kamerayla çektiğin görüntüyü incelemek (karekod, renkler)", hassas = true),
    KISISEL_VERI("Kişiler, mesajlar, takvim gibi kişisel veriler", hassas = true),
    DOSYA("Seçtiğin fotoğrafları ve dosyaları incelemek", hassas = true),

    /** Cihaz üstü Türkçe tanıma yoksa sesin ağ tabanlı tanıyıcıya gönderilmesi. */
    AG_SES_TANIMA("Sesin internet üzerinden metne çevrilmesi", hassas = true),

    /**
     * BÖRÜ'nün anlamadığı soruları kullanıcının kendi BÖRÜ sunucusuna göndermek. Açık olsa bile
     * her istek ayrıca önizlenir ve kullanıcı "Gönder" demeden hiçbir şey gitmez.
     */
    BULUT("Anlamadığım soruları kendi BÖRÜ sunucuna sormak (her seferinde önizlemeyle)", hassas = true),
}

/** İzin kararlarının kalıcı olarak saklandığı yer (uygulamada SharedPreferences). */
interface IzinDeposu {
    fun oku(): Map<Yetki, Boolean>
    fun yaz(yetki: Yetki, izinli: Boolean)
}

class BellekIzinDeposu : IzinDeposu {
    private val veri = mutableMapOf<Yetki, Boolean>()
    override fun oku(): Map<Yetki, Boolean> = veri.toMap()
    override fun yaz(yetki: Yetki, izinli: Boolean) {
        veri[yetki] = izinli
    }
}

/** Denetim kaydındaki tek satır: kim, neyi, ne zaman istedi ve sonuç ne oldu. */
data class DenetimKaydi(val zamanMs: Long, val yetki: Yetki, val sonuc: String, val neden: String)

/**
 * İzin kapısı: BÖRÜ'nün her eylemi buradan geçer.
 *
 * Kurallar:
 *  1. Hassas yetki için kayıt yoksa → REDDEDİLİR (varsayılan kapalı).
 *  2. Hassas yetki yalnızca [kullaniciOnayladi] ile açılır; BÖRÜ kendi kendine açamaz.
 *  3. Her karar denetim kaydına ([denetim]) yazılır; depo kendi sınırını uygular.
 *
 * Binder iş parçacıklarından aynı anda çağrılabildiği için yöntemler senkronizedir.
 */
class IzinKapisi(
    private val depo: IzinDeposu,
    private val saat: () -> Long = System::currentTimeMillis,
    private val denetim: DenetimDeposu = BellekDenetimDeposu(),
) {
    @Synchronized
    fun izinliMi(yetki: Yetki): Boolean = depo.oku()[yetki] ?: !yetki.hassas

    /** Eylem öncesi kontrol. Sonucu denetim kaydına işler. */
    @Synchronized
    fun kontrol(yetki: Yetki, neden: String): Boolean {
        val izinli = izinliMi(yetki)
        kaydet(yetki, if (izinli) "izin verildi" else "reddedildi", neden)
        return izinli
    }

    /** Yalnızca kullanıcı arayüzündeki açık bir onay düğmesinden çağrılmalıdır. */
    @Synchronized
    fun kullaniciOnayladi(yetki: Yetki) {
        depo.yaz(yetki, true)
        kaydet(yetki, "kullanıcı onayladı", "kullanıcı arayüzü")
    }

    /** Kullanıcı onay penceresinde açıkça "İzin verme" dedi: karar kaydedilir (yetki kapalı kalır). */
    @Synchronized
    fun kullaniciReddetti(yetki: Yetki) {
        depo.yaz(yetki, false)
        kaydet(yetki, "kullanıcı reddetti", "kullanıcı arayüzü")
    }

    /** Kullanıcı bu yetki için açıkça "hayır" dedi mi (ya da geri aldı mı)? Hiç sorulmadıysa false. */
    @Synchronized
    fun reddedildiMi(yetki: Yetki): Boolean = depo.oku()[yetki] == false

    @Synchronized
    fun geriAl(yetki: Yetki) {
        depo.yaz(yetki, false)
        kaydet(yetki, "kullanıcı geri aldı", "kullanıcı arayüzü")
    }

    @Synchronized
    fun denetimKaydi(): List<DenetimKaydi> = denetim.hepsi()

    private fun kaydet(yetki: Yetki, sonuc: String, neden: String) {
        denetim.ekle(DenetimKaydi(saat(), yetki, sonuc, neden))
    }
}
