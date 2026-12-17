package tech.yildiz.turkos.launcher.guvenlik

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
    MIKROFON("Mikrofonu dinleme", hassas = true),
    KAMERA("Kamerayı kullanma", hassas = true),
    KISISEL_VERI("Kişiler, mesajlar, takvim gibi kişisel veriler", hassas = true),
    DOSYA("Özel dosyalara erişim", hassas = true),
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
 *  3. Her karar denetim kaydına yazılır (en fazla [kayitSiniri] satır tutulur).
 */
class IzinKapisi(
    private val depo: IzinDeposu,
    private val saat: () -> Long = System::currentTimeMillis,
    private val kayitSiniri: Int = 200,
) {
    private val kayitlar = ArrayDeque<DenetimKaydi>()

    fun izinliMi(yetki: Yetki): Boolean = depo.oku()[yetki] ?: !yetki.hassas

    /** Eylem öncesi kontrol. Sonucu denetim kaydına işler. */
    fun kontrol(yetki: Yetki, neden: String): Boolean {
        val izinli = izinliMi(yetki)
        kaydet(yetki, if (izinli) "izin verildi" else "reddedildi", neden)
        return izinli
    }

    /** Yalnızca kullanıcı arayüzündeki açık bir onay düğmesinden çağrılmalıdır. */
    fun kullaniciOnayladi(yetki: Yetki) {
        depo.yaz(yetki, true)
        kaydet(yetki, "kullanıcı onayladı", "kullanıcı arayüzü")
    }

    fun geriAl(yetki: Yetki) {
        depo.yaz(yetki, false)
        kaydet(yetki, "kullanıcı geri aldı", "kullanıcı arayüzü")
    }

    fun denetimKaydi(): List<DenetimKaydi> = kayitlar.toList()

    private fun kaydet(yetki: Yetki, sonuc: String, neden: String) {
        kayitlar.addLast(DenetimKaydi(saat(), yetki, sonuc, neden))
        while (kayitlar.size > kayitSiniri) kayitlar.removeFirst()
    }
}
