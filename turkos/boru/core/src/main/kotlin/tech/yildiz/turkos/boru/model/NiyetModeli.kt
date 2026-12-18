package tech.yildiz.turkos.boru.model

import tech.yildiz.turkos.boru.bulut.BulutSozlesmesi
import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import tech.yildiz.turkos.boru.komut.SayiKelimeleri
import kotlin.math.exp
import kotlin.math.ln

/**
 * Küçük, cihaz üstü Türkçe niyet modeli (V3): kural çözümleyicinin anlamadığı serbest
 * cümleler için ("şu şarkıyı bir susturur musun", "internete bağlanmam lazım").
 *
 * Yöntem bilinçli olarak basittir: çok terimli Naive Bayes. Özellikler kelimeler ve kelime
 * içi harf üçlüleridir (Türkçe eklerine dayanıklılık için: "durdursana" ~ "durdur").
 * Eğitim verisi APK'nın içindedir ve model ilk kullanımda milisaniyeler içinde eğitilir.
 * Ağ, yerel çalışma zamanı (ONNX/llama.cpp) veya ikili model dosyası gerekmez.
 *
 * Model YALNIZCA niyeti seçer. Sayılar (saat, süre, numara) ve uygulama adı kuralla
 * çıkarılır; çıkarılamazsa sonuç "anlamadim"dır. Çıktı [AracSozlesmesi] JSON'udur ve
 * orada yeniden doğrulanır, sonra aynı izin kapısından geçer. Bu sınıf hiçbir yetki vermez.
 *
 * Yanlış eylem, eksik anlamadan kötüdür. Bu yüzden üç kapı vardır:
 *  1. "anlamadim" sınıfı (genel sorular, cihazın yapamayacağı istekler) eğitilir,
 *  2. en olası sınıfın olasılığı [esik] altındaysa "anlamadim",
 *  3. cümlenin kelimelerinin yarısından azı modelin tanıdığı kelimelerse "anlamadim".
 */
class NiyetModeli private constructor(
    private val siniflar: List<String>,
    private val sayim: Map<String, Map<String, Int>>,
    private val toplam: Map<String, Int>,
    private val sozluk: Set<String>,
    private val kelimeler: Set<String>,
    private val uygulamaDolgusu: Set<String>,
    private val alfa: Double,
    val esik: Double,
) : YerelModel {

    data class Tahmin(val etiket: String, val olasilik: Double, val taninanOran: Double)

    /** Sınıflandırma; kapılar uygulanmadan önceki ham sonuç. */
    fun tahmin(metin: String): Tahmin {
        val k = kelimelereAyir(metin)
        if (k.isEmpty()) return Tahmin(ANLAMADIM, 1.0, 0.0)
        val oz = ozellikler(k).filter { it in sozluk }
        val v = sozluk.size.toDouble()
        val puanlar = siniflar.map { s ->
            val sy = sayim.getValue(s)
            val payda = ln(toplam.getValue(s) + alfa * v)
            // Eşit önsel: eğitim verisindeki sınıf sayıları kullanıcının dağılımını temsil etmez
            s to oz.sumOf { ln((sy[it] ?: 0) + alfa) - payda }
        }
        val enIyi = puanlar.maxBy { it.second }
        val olasilik = 1.0 / puanlar.sumOf { exp(it.second - enIyi.second) }
        return Tahmin(enIyi.first, olasilik, taninanOran(k, enIyi.first))
    }

    /**
     * Uygulama adı serbest bir alan olduğu için "uygulama" sınıfında ilk tanınmayan kelime
     * (ad) orana katılmaz; ama en az bir tanınan kelime gerekir.
     */
    private fun taninanOran(k: List<String>, sinif: String): Double {
        val taninan = k.count(::taninirMi)
        if (taninan == 0) return 0.0
        val payda = if (sinif == UYGULAMA && taninan < k.size) k.size - 1 else k.size
        return taninan.toDouble() / payda
    }

    /** Rakamlar, eğitimde görülen kelimeler ve ilk 4 harfi görülmüş bir kelimeyle aynı olanlar ("durdursana" ~ "durdur"). */
    private fun taninirMi(w: String) = w.all { it in '0'..'9' } || w in kelimeler || (w.length >= 4 && w.take(4) in onEkler)

    private val onEkler: Set<String> = kelimeler.filter { it.length >= 4 }.map { it.take(4) }.toSet()

    override fun aracSec(kullaniciMetni: String, araclar: String): String? {
        val t = tahmin(kullaniciMetni)
        if (t.etiket == ANLAMADIM || t.olasilik < esik || t.taninanOran < TANINAN_ESIK) return arac(ANLAMADIM_ARACI)
        val k = kelimelereAyir(kullaniciMetni)
        val (tur, deger) = t.etiket.split(':', limit = 2).let { it[0] to it.getOrNull(1) }
        return when (tur) {
            "medya" -> arac("medya", "islem" to "\"$deger\"")
            "ayar" -> arac("ayar_ac", "ayar" to "\"$deger\"")
            "kisisel" -> arac("kisisel_veri", "ne" to "\"${BulutSozlesmesi.jsonKacis(deger.orEmpty())}\"")
            "saat" -> arac("saat_soyle")
            "tarih" -> arac("tarih_soyle")
            "alarm" -> KomutCozumleyici.alarmCoz(k.joinToString(" "), SayiKelimeleri.rakamla(k))
                ?.let { arac("alarm_kur", "saat" to "${it.saat}", "dakika" to "${it.dakika}") }
            "zamanlayici" -> KomutCozumleyici.sureCoz(SayiKelimeleri.rakamla(k))
                ?.let { arac("zamanlayici_kur", "saniye" to "$it") }
            "numara" -> k.filter { w -> w.isNotEmpty() && w.all { it in '0'..'9' } }.joinToString("")
                .takeIf { it.length in 3..15 }?.let { arac("numara_cevir", "numara" to "\"$it\"") }
            UYGULAMA -> k.filter { it !in uygulamaDolgusu }.joinToString(" ")
                .takeIf { it.isNotEmpty() }?.let { arac("uygulama_ac", "ad" to "\"${BulutSozlesmesi.jsonKacis(it)}\"") }
            else -> null
        } ?: arac(ANLAMADIM_ARACI)
    }

    companion object {
        const val ANLAMADIM = "anlamadim"
        const val UYGULAMA = "uygulama"
        private const val ANLAMADIM_ARACI = "anlamadim"

        /** Çapraz doğrulamayla seçildi (bkz. NiyetModeliTest); ayrılmış kümeye bakılarak DEĞİL. */
        const val VARSAYILAN_ESIK = 0.9
        const val VARSAYILAN_ALFA = 0.5
        const val TANINAN_ESIK = 0.5

        private const val KAYNAK = "/tech/yildiz/turkos/boru/model/niyet_egitim.tsv"

        @Volatile private var yerlesikModel: NiyetModeli? = null

        /** APK'daki eğitim verisinden bir kez eğitilir. Kaynak yoksa null (BÖRÜ kurallarla çalışır). */
        fun yerlesik(): NiyetModeli? = yerlesikModel ?: synchronized(this) {
            yerlesikModel ?: NiyetModeli::class.java.getResourceAsStream(KAYNAK)
                ?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }
                ?.let { egit(it.lines()) }
                ?.also { yerlesikModel = it }
        }

        /** "etiket<TAB>cümle" satırlarından eğitir; # ile başlayan ve boş satırlar atlanır. */
        fun egit(satirlar: List<String>, alfa: Double = VARSAYILAN_ALFA, esik: Double = VARSAYILAN_ESIK): NiyetModeli {
            val ornekler = ayristir(satirlar)
            require(ornekler.isNotEmpty()) { "eğitim verisi boş" }
            val sayim = HashMap<String, HashMap<String, Int>>()
            val kelimeler = HashSet<String>()
            val dolgu = HashSet<String>()
            for ((etiket, cumle) in ornekler) {
                // Uygulama adı [köşeli parantez] içinde: özellik olarak KULLANILMAZ, ad öğrenilmez
                val adsiz = cumle.replace(Regex("\\[[^\\]]*]"), " ")
                val k = kelimelereAyir(adsiz)
                kelimeler += k
                if (etiket == UYGULAMA) dolgu += k
                val sy = sayim.getOrPut(etiket) { HashMap() }
                for (o in ozellikler(k)) sy[o] = (sy[o] ?: 0) + 1
            }
            return NiyetModeli(
                siniflar = sayim.keys.sorted(),
                sayim = sayim,
                toplam = sayim.mapValues { it.value.values.sum() },
                sozluk = sayim.values.flatMap { it.keys }.toSet(),
                kelimeler = kelimeler,
                uygulamaDolgusu = dolgu,
                alfa = alfa,
                esik = esik,
            )
        }

        fun ayristir(satirlar: List<String>): List<Pair<String, String>> = satirlar
            .filter { it.isNotBlank() && !it.startsWith("#") }
            .map { s -> s.split('\t').also { require(it.size == 2) { "bozuk satır: $s" } }.let { it[0] to it[1] } }

        internal fun kelimelereAyir(metin: String): List<String> =
            KomutCozumleyici.normalize(metin.take(500)).split(' ').filter { it.isNotEmpty() && it != "lutfen" }

        /** Kelime + kelime içi harf üçlüleri. Rakamlar tek bir "#" özelliğidir (sayının değeri niyet değildir). */
        internal fun ozellikler(k: List<String>): List<String> = buildList {
            for (w in k) {
                if (w.all { it in '0'..'9' }) { add("#"); continue }
                add("k:$w")
                val s = "^$w$"
                for (i in 0..s.length - 3) add("h:" + s.substring(i, i + 3))
            }
        }

        private fun arac(ad: String, vararg p: Pair<String, String>) =
            "{\"arac\":\"$ad\",\"parametreler\":{" + p.joinToString(",") { "\"${it.first}\":${it.second}" } + "}}"
    }
}
