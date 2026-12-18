package tech.yildiz.turkos.boru.komut

import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi

import java.util.Locale

/** Cihazda kurulu, başlatılabilir bir uygulama. */
data class Uygulama(val etiket: String, val paket: String)

/** TÜRKOS'un açabildiği sistem ayar ekranları. */
enum class Ayar(val ad: String) {
    WIFI("Wi-Fi"),
    BLUETOOTH("Bluetooth"),
    EKRAN("Ekran ve parlaklık"),
    SES("Ses"),
    PIL("Pil"),
    KONUM("Konum"),
    GENEL("Ayarlar"),
}

/** Medya ve ses düzeyi işlemleri. */
enum class MedyaIslem(val ad: String) {
    OYNAT("Oynatılıyor"),
    DURAKLAT("Duraklatıldı"),
    SONRAKI("Sonraki parça"),
    ONCEKI("Önceki parça"),
    SES_ARTIR("Ses açıldı"),
    SES_AZALT("Ses kısıldı"),
    SESSIZ("Ses kapatıldı"),
}

/** Bir Türkçe komutun çözümlenmiş hali. Henüz hiçbir şey ÇALIŞTIRILMAMIŞTIR. */
sealed class Komut {
    data class UygulamaAc(val uygulama: Uygulama) : Komut()
    data class UygulamaBulunamadi(val ad: String) : Komut()
    data class AyarAc(val ayar: Ayar) : Komut()
    data object SaatSoyle : Komut()
    data object TarihSoyle : Komut()
    data class KisiselVeri(val ne: String) : Komut()
    data object SesliDinleme : Komut()

    /** Kullanıcının başlattığı görüntü incelemesi (karekod, renkler). Kamera ya da seçilen fotoğraf. */
    data class GoruntuIncele(val kaynak: GoruntuKaynagi) : Komut()
    data class AlarmKur(val saat: Int, val dakika: Int) : Komut()
    data object AlarmSaatiEksik : Komut()
    data class ZamanlayiciKur(val saniye: Int) : Komut()
    data object ZamanlayiciSuresiEksik : Komut()
    data class NumaraCevir(val numara: String) : Komut()
    data class Medya(val islem: MedyaIslem) : Komut()

    /** El feneri (kamera flaşı). Kamera AÇILMAZ, görüntü alınmaz. */
    data class Fener(val acik: Boolean) : Komut()
    data class IsimleArama(val ad: String) : Komut()

    /**
     * Mesaj taslağı: "anneme mesaj at geliyorum". [alici] normalize edilmiş ad ya da yalnızca rakam,
     * [metin] kullanıcının özgün yazımıyla (boş olabilir). Mesajı kullanıcı gönderir.
     */
    data class MesajYaz(val alici: String, val metin: String) : Komut()

    /** Takvimden okuma: bugünden [ilkGun] gün sonra başlayan [gunSayisi] gün. Takvime yazma YOKTUR. */
    data class TakvimOku(val ilkGun: Int, val gunSayisi: Int) : Komut()
    /** [metin] kullanıcının özgün yazımıyla (normalize edilmemiş) saklanır. */
    data class Hatirla(val metin: String, val ozel: Boolean) : Komut()
    data object HafizaGoster : Komut()
    data class Unut(val sorgu: String) : Komut()
    data object HepsiniUnut : Komut()
    /** [tetik] normalize edilmiş, [komut] özgün yazımla. Boş alan = eksik/biçimsiz öğretme. */
    data class Ogret(val tetik: String, val komut: String) : Komut()
    data object KisayollariGoster : Komut()
    data class KisayolSil(val tetik: String) : Komut()
    data class Desteklenmiyor(val neden: String) : Komut()
    data object Bos : Komut()
    data object Anlasilmadi : Komut()
}

/**
 * Kural tabanlı Türkçe komut çözümleyici (TÜRKOS V1–V2).
 *
 * Bilerek basit ve deterministiktir: sistem eylemleri olasılıksal bir modele
 * bırakılmaz. V3'te yerel model yalnızca burada anlaşılamayan cümleler için devreye girer.
 */
object KomutCozumleyici {
    private val TR = Locale.forLanguageTag("tr")

    private val ACMA_FIILLERI = listOf("ac", "acar misin", "acsana", "baslat", "calistir")
    private val KAPATMA_FIILLERI = listOf("kapat", "durdur", "sonlandir")
    private val DOLGU = setOf("uygulamasini", "uygulamasi", "uygulamayi", "uygulama", "lutfen", "bana", "bi", "bir")

    private val AYAR_ANAHTARLARI: List<Pair<List<String>, Ayar>> = listOf(
        listOf("wifi", "wi fi", "kablosuz", "internet ayar") to Ayar.WIFI,
        listOf("bluetooth", "bluetut") to Ayar.BLUETOOTH,
        // "parlakl": ünsüz yumuşaması (parlaklık → parlaklığı) yüzünden gövde kullanılır
        listOf("parlakl", "ekran ayar") to Ayar.EKRAN,
        listOf("ses ayar", "ses seviye", "zil sesi") to Ayar.SES,
        listOf("pil", "batarya", "sarj") to Ayar.PIL,
        listOf("konum", "gps") to Ayar.KONUM,
    )

    private val KISISEL = listOf(
        "rehber" to "rehber", "kisilerim" to "kişiler", "kisiler" to "kişiler",
        "mesajlarim" to "mesajlar", "fotograflarim" to "fotoğraflar", "takvimim" to "takvim",
    )

    /**
     * Türkçe küçük harf + noktalama temizliği + ASCII'ye katlama ("Şarjı" → "sarji").
     * Rakama yapışık ek ayrılır: "7de" → "7 de", "112yi" → "112 yi", "5dk" → "5 dk".
     */
    fun normalize(metin: String): String {
        val kucuk = metin.lowercase(TR)
        val katli = buildString {
            for (c in kucuk) {
                if (c.isLetter() && isNotEmpty() && last() in '0'..'9') append(' ')
                append(
                    when (c) {
                        'ç' -> 'c'; 'ğ' -> 'g'; 'ı' -> 'i'; 'ö' -> 'o'; 'ş' -> 's'; 'ü' -> 'u'
                        'â' -> 'a'; 'î' -> 'i'; 'û' -> 'u'
                        '\'', '’', '`' -> ' '
                        else -> if (c.isLetterOrDigit() || c == ' ') c else ' '
                    },
                )
            }
        }
        return katli.split(' ').filter { it.isNotBlank() }.joinToString(" ")
    }

    fun coz(metin: String, uygulamalar: List<Uygulama>): Komut {
        // "lütfen" cümlenin her yerinde olabilir ("instagram açar mısın lütfen"); anlam taşımaz.
        val n = normalize(metin).split(' ').filter { it != "lutfen" }.joinToString(" ")
        if (n.isEmpty()) return Komut.Bos
        val kelimeler = n.split(' ')

        // Hafıza komutları açık kalıplara bağlıdır ("hatırla", "unut" ile başlar/biter); önce bakılır.
        // Öğretme önce: "öğret: sil = her şeyi unut" bir unutma komutu DEĞİLDİR
        OgretKomutlari.coz(metin, n)?.let { return it }
        // Mesaj metni her şeyi içerebilir ("beni ara", "saat 7'de alarm kurdum"); metin çözümlenmez
        if ("mesaj" in n) mesajCoz(metin)?.let { return it }
        HafizaKomutlari.coz(metin, n)?.let { return it }

        // Alarm ve zamanlayıcı "saat" kelimesini içerebilir; saat sorusundan önce bakılır.
        if (kelimeler.any { it.startsWith("zamanlayici") || it.startsWith("sayac") } || "geri sayim" in n) {
            return sureCoz(SayiKelimeleri.rakamla(kelimeler))?.let { Komut.ZamanlayiciKur(it) } ?: Komut.ZamanlayiciSuresiEksik
        }
        if (kelimeler.any { it.startsWith("alarm") || it.startsWith("uyandir") }) {
            return alarmCoz(n, SayiKelimeleri.rakamla(kelimeler)) ?: Komut.AlarmSaatiEksik
        }
        aramaCoz(n, kelimeler)?.let { return it }
        goruntuCoz(n, kelimeler)?.let { return it }

        if ("saat" in n && (" kac" in " $n" || "soyle" in n)) return Komut.SaatSoyle
        if ("tarih" in n || "ayin kaci" in n || "bugun gunlerden" in n) return Komut.TarihSoyle
        if ("dinle" in n || "sesli komut" in n) return Komut.SesliDinleme
        fenerCoz(kelimeler)?.let { return it }
        medyaCoz(n, kelimeler)?.let { return Komut.Medya(it) }

        takvimCoz(n, kelimeler)?.let { return it }
        KISISEL.firstOrNull { (anahtar, _) -> kelimeIceriyor(n, anahtar) }?.let {
            return Komut.KisiselVeri(it.second)
        }

        if (KAPATMA_FIILLERI.any { n.endsWith(it) }) {
            return Komut.Desteklenmiyor(
                "Android'de sıradan bir uygulama başka uygulamaları kapatamaz. " +
                    "Bu yetenek V4'te izinli bir sistem servisiyle gelecek.",
            )
        }

        AYAR_ANAHTARLARI.firstOrNull { (anahtarlar, _) ->
            anahtarlar.any { if (' ' in it) it in n else kelimeIceriyor(n, it) }
        }?.let {
            return Komut.AyarAc(it.second)
        }

        val fiil = ACMA_FIILLERI.firstOrNull { n == it || n.endsWith(" $it") }
        if (fiil != null) {
            val ad = n.removeSuffix(fiil).trim().split(' ').filter { it !in DOLGU }.joinToString(" ")
            if (ad.isEmpty()) return Komut.Anlasilmadi
            if (ad == "ayarlar" || ad == "ayarlari") return Komut.AyarAc(Ayar.GENEL)
            return uygulamaBul(ad, uygulamalar)?.let { Komut.UygulamaAc(it) }
                ?: Komut.UygulamaBulunamadi(ad)
        }
        if (n == "ayarlar") return Komut.AyarAc(Ayar.GENEL)
        return Komut.Anlasilmadi
    }

    /**
     * "whatsappi" → WhatsApp (ek toleransı: aranan ad etiketle başlar),
     * "hesap" → Hesap Makinesi (etiket aranan adla başlar, en az 3 harf).
     * Birden çok eşleşmede en uzun (en belirgin) etiket kazanır.
     */
    fun uygulamaBul(ad: String, uygulamalar: List<Uygulama>): Uygulama? {
        val aranan = ad.replace(" ", "")
        return uygulamalar
            .map { it to normalize(it.etiket).replace(" ", "") }
            .filter { (_, etiket) ->
                etiket.isNotEmpty() &&
                    (aranan.startsWith(etiket) || (aranan.length >= 3 && etiket.startsWith(aranan)))
            }
            .maxByOrNull { (_, etiket) -> if (aranan.startsWith(etiket)) etiket.length + 1000 else etiket.length }
            ?.first
    }

    /** "7 30", "7 de", "aksam 8", "6 bucuk" → (saat, dakika). */
    internal fun alarmCoz(n: String, kelimeler: List<String>): Komut.AlarmKur? {
        val i = kelimeler.indexOfFirst { it.sayi() in 0..23 }
        if (i < 0) return null
        var saat = kelimeler[i].sayi()!!
        val sonraki = kelimeler.getOrNull(i + 1)
        val dakika = when {
            sonraki != null && sonraki.length == 2 && (sonraki.sayi() ?: 60) < 60 -> sonraki.sayi()!!
            sonraki?.bucukMu() == true -> 30
            else -> 0
        }
        val ogledenSonra = "aksam" in n || "ogleden sonra" in n || ("gece" in n && saat in 6..11)
        if (ogledenSonra && saat < 12) saat += 12
        return Komut.AlarmKur(saat, dakika)
    }

    /** "5 dakika", "1 saat 30 dakika", "90 saniye", "2 bucuk dakika", "yarim saat" → toplam saniye. */
    fun sureCoz(kelimeler: List<String>): Int? {
        var toplam = 0L // Long: çok sayıda büyük değer toplanınca taşma olmasın
        var sayi: Double? = null
        for (k in kelimeler) {
            val deger = k.sayi()
            when {
                deger != null && k.length <= 5 -> sayi = deger.toDouble()
                k.startsWith("yarim") -> sayi = 0.5
                k.bucukMu() && sayi != null -> sayi += 0.5
                sayi != null && (k.startsWith("dakika") || k == "dk") -> { toplam += (sayi * 60).toLong(); sayi = null }
                sayi != null && (k.startsWith("saniye") || k == "sn") -> { toplam += sayi.toLong(); sayi = null }
                sayi != null && k.startsWith("saat") -> { toplam += (sayi * 3600).toLong(); sayi = null }
            }
        }
        return toplam.takeIf { it in 1..86_400 }?.toInt()
    }

    // "muzi": ünsüz yumuşaması (müzik → müziği)
    private val MEDYA_ISIMLERI = listOf("muzi", "sarki", "parca", "video", "medya", "calan", "radyo", "podcast")

    /**
     * "müziği durdur", "şarkıyı çal", "sonraki şarkı", "sesi kıs", "sessize al".
     * "durdur/kapat" fiilleri uygulama kapatmadan ÖNCE burada yakalanır.
     */
    private fun medyaCoz(n: String, kelimeler: List<String>): MedyaIslem? {
        fun var_(vararg k: String) = k.any { a -> kelimeler.any { it.startsWith(a) } }
        // "ses ayarları" ses düzeyi değil, ayar ekranıdır
        val sesKelimesi = kelimeler.any { it == "ses" || it == "sesi" || it == "sesini" } &&
            kelimeler.none { it.startsWith("ayar") }
        if (n == "sessize al" || (sesKelimesi && var_("kapat"))) return MedyaIslem.SESSIZ
        if (sesKelimesi && var_("artir", "yukselt", "ac", "fazla", "yukari")) return MedyaIslem.SES_ARTIR
        if (sesKelimesi && var_("kis", "azalt", "dusur", "asagi")) return MedyaIslem.SES_AZALT

        val medya = kelimeler.any { k -> MEDYA_ISIMLERI.any { k.startsWith(it) } }
        if (n == "duraklat" || (medya && var_("durdur", "duraklat", "kapat", "dur"))) return MedyaIslem.DURAKLAT
        // "önceki şarkıya geç": "geç" fiili sonrakini de çağrıştırdığı için önceki önce sınanır
        if (medya && var_("onceki", "geri")) return MedyaIslem.ONCEKI
        if (medya && var_("sonraki", "ileri", "gec", "atla")) return MedyaIslem.SONRAKI
        if (n == "devam et" || (medya && var_("cal", "oynat", "baslat", "devam", "ac"))) return MedyaIslem.OYNAT
        return null
    }

    /**
     * "karekodu oku", "kamerayla bak", "bu fotoğrafta ne var", "resmi incele".
     * "fotoğraflarıma bak" kişisel veri isteğidir, görüntü incelemesi DEĞİLDİR ("bak" tek başına yetmez).
     */
    private fun goruntuCoz(n: String, k: List<String>): Komut.GoruntuIncele? {
        fun var_(vararg a: String) = a.any { x -> k.any { it.startsWith(x) } }
        val kod = var_("karekod", "barkod", "qr")
        val gorsel = var_("fotograf", "resim", "goruntu", "gorsel")
        val kameraIle = "kamerayla" in n || "kamera ile" in n
        val incele = var_("incele", "analiz", "tani", "tara", "oku") || " ne var" in " $n" || "ne yaziyor" in n
        val istek = (kod && (incele || var_("bak"))) || (gorsel && incele) || (kameraIle && (incele || var_("bak")))
        if (!istek) return null
        val galeri = gorsel && !kameraIle && !var_("cek")
        return Komut.GoruntuIncele(if (galeri) GoruntuKaynagi.GALERI else GoruntuKaynagi.KAMERA)
    }

    /**
     * "bugün takvimimde ne var", "yarınki randevularım", "bu hafta ajandamda neler var".
     * "takvim uygulamasını aç" uygulama açmadır; "takvime ekle" desteklenmez (yalnızca okuma).
     */
    private fun takvimCoz(n: String, k: List<String>): Komut? {
        if (k.none { w -> TAKVIM_KOKLERI.any { w.startsWith(it) } } || k.any { it.startsWith("uygulama") }) return null
        if (k.any { w -> TAKVIM_YAZMA.any { w.startsWith(it) } }) {
            return Komut.Desteklenmiyor("BÖRÜ takvimi yalnızca okur; etkinlik ekleme ya da silme henüz yok.")
        }
        val ilk = when {
            "obur gun" in n || "obur gune" in n || "ertesi gun" in n || "yarindan sonra" in n -> 2
            k.any { it.startsWith("yarin") } -> 1
            else -> 0
        }
        val hafta = "bu hafta" in n || "haftaki" in n || "hafta boyunca" in n || "onumuzdeki gunler" in n
        return Komut.TakvimOku(if (hafta) 0 else ilk, if (hafta) 7 else 1)
    }

    private val MESAJ_FIILI = "(?:at|gönder|gonder|yaz|yolla|çek|cek)(?:[aeıi]?r m[ıi]s[ıi]n|[ae]bilir m[ıi]s[ıi]n|sana|sene)?"
    private val MESAJ_DUZ = Regex("""^\s*(.+?)\s+mesaj[ıi]?\s+$MESAJ_FIILI(?=\s|$|[:,.!?])\s*[:,\-–]?\s*(.*?)\s*$""")
    private val MESAJ_DIYE = Regex("""^\s*(.+?)\s+diye\s+mesaj[ıi]?\s+$MESAJ_FIILI\s*[.!?]*\s*$""")

    /**
     * "anneme mesaj at geliyorum", "Ahmet'e mesaj gönder: yoldayım", "anneme yoldayım diye mesaj at",
     * "0555 111 22 33'e mesaj yaz selam". Metin özgün yazımla (büyük harf, Türkçe harfler) alınır.
     */
    private fun mesajCoz(metin: String): Komut? {
        val kucuk = metin.lowercase(TR)
        // Türkçe küçük harfe çevirme uzunluğu korur; korumazsa konumlar güvenilmez, küçük metin kullanılır
        val ozgun = if (kucuk.length == metin.length) metin else kucuk
        val (aliciHam, govde) = MESAJ_DIYE.find(kucuk)?.let { m ->
            val grup = m.groups[1]!!.range
            aliciVeMetin(ozgun.substring(grup.first, grup.last + 1))
        } ?: MESAJ_DUZ.find(kucuk)?.let { m ->
            val a = m.groups[1]!!.range
            val g = m.groups[2]?.range
            ozgun.substring(a.first, a.last + 1) to (if (g == null || g.isEmpty()) "" else ozgun.substring(g.first, g.last + 1))
        } ?: return null
        val parcalar = normalize(aliciHam).split(' ').filter { it.isNotEmpty() && it !in DOLGU }
        if (parcalar.isEmpty()) return Komut.Anlasilmadi
        val rakamlar = parcalar.filter { it.rakamMi() }.joinToString("")
        val alici = if (rakamlar.length in 3..15) rakamlar else parcalar.joinToString(" ")
        return Komut.MesajYaz(alici, govde.trim())
    }

    /** "anneme yoldayım" → ("anneme", "yoldayım"): ilk üç kelimede yönelme ekli (-e/-a) ilk kelimeye kadar alıcıdır. */
    private fun aliciVeMetin(s: String): Pair<String, String> {
        val k = s.trim().split(Regex("\\s+"))
        val i = (0 until minOf(3, k.size)).firstOrNull { normalize(k[it]).let { n -> n.endsWith("e") || n.endsWith("a") } } ?: 0
        return k.take(i + 1).joinToString(" ") to k.drop(i + 1).joinToString(" ")
    }

    /** "feneri aç", "el fenerini yak", "flaşı kapat", "fener söndür". Yalnızca "fener"/"flaş" kökleri. */
    private fun fenerCoz(k: List<String>): Komut.Fener? {
        if (k.none { it.startsWith("fener") || it.startsWith("flas") }) return null
        val kapat = k.any { w -> listOf("kapat", "sondur", "kapa").any { w.startsWith(it) } }
        return Komut.Fener(acik = !kapat)
    }

    private val TAKVIM_KOKLERI = listOf("takvim", "ajanda", "randevu", "etkinlik")
    private val TAKVIM_YAZMA = listOf("ekle", "olustur", "kaydet", "sil", "iptal", "degistir")

    /** "112 yi ara", "0555 123 45 67 ara" → numara; "annemi ara" → isimle arama. */
    private fun aramaCoz(n: String, kelimeler: List<String>): Komut? {
        val fiil = listOf("ara", "arar misin", "arasana").firstOrNull { n == it || n.endsWith(" $it") }
            ?: return null
        val once = n.removeSuffix(fiil).trim().split(' ').filter { it.isNotEmpty() }
        val rakamlar = once.filter { it.rakamMi() }.joinToString("")
        if (rakamlar.length in 3..15) return Komut.NumaraCevir(rakamlar)
        val ad = once.filter { it !in DOLGU }.joinToString(" ")
        return if (ad.isEmpty()) Komut.Anlasilmadi else Komut.IsimleArama(ad)
    }

    /** Yalnızca ASCII rakam (0-9). Char.isDigit "٣" gibi başka yazı sistemlerinin rakamlarını da kabul eder. */
    private fun String.rakamMi() = isNotEmpty() && all { it in '0'..'9' }

    /** Rakamlardan oluşan ve Int'e sığan sayı; değilse null (çok uzun sayı istisna fırlatmaz). */
    private fun String.sayi(): Int? = if (rakamMi()) toIntOrNull() else null

    /** "buçuk", "buçukta", ünsüz yumuşamasıyla "buçuğa". */
    private fun String.bucukMu() = startsWith("bucuk") || startsWith("bucug")

    private fun kelimeIceriyor(n: String, kelime: String) = n.split(' ').any { it.startsWith(kelime) }
}
