package tech.yildiz.turkos.boru.model

import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.Komut
import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.komut.Uygulama

/**
 * Araç çağırma sözleşmesi (V3 temeli): yerel dil modeli serbest metinle eylem ÜRETEMEZ.
 * Yalnızca aşağıdaki izin listesinden bir araç seçer:
 *
 *     {"arac": "<ad>", "parametreler": {...}}
 *
 * Çıktı sıkı doğrulanır. Bilinmeyen araç, eksik ya da fazla parametre, yanlış tür veya
 * aralık dışı değer → [Komut.Anlasilmadi]. Doğrulanan araç bir [Komut]'a çevrilir ve kural
 * çözümleyicinin komutlarıyla AYNI izin kapısından geçer; modelin ek bir yetkisi yoktur.
 *
 * Özellikle:
 *  - Model paket adı veremez; `uygulama_ac` yalnızca kurulu uygulamalar arasında adla eşlenir.
 *  - Numara yalnızca 3–15 ASCII rakamdır.
 *  - Kişisel veri isteği bir [Komut.KisiselVeri] olur → hassas yetki → kullanıcı onayı.
 *
 * Çalışma zamanı, modeli bu şemaya uyan çıktıya zorlamalıdır (ör. llama.cpp GBNF dilbilgisi).
 * Buradaki doğrulama ikinci savunma hattıdır.
 */
object AracSozlesmesi {

    private enum class Tur { DIZE, SAYI }

    private class Param(val ad: String, val tur: Tur, val aralik: LongRange? = null, val secenekler: Set<String>? = null)

    private class Arac(val ad: String, val aciklama: String, val parametreler: List<Param>, val yap: (Map<String, Any>, List<Uygulama>) -> Komut)

    private val KISISEL_SECENEKLER = setOf("rehber", "kişiler", "mesajlar", "fotoğraflar", "takvim")

    private val ARACLAR: List<Arac> = listOf(
        Arac("uygulama_ac", "Kurulu bir uygulamayı adıyla açar", listOf(Param("ad", Tur.DIZE))) { p, uygulamalar ->
            val ad = KomutCozumleyici.normalize(p["ad"] as String)
            if (ad.isEmpty()) {
                Komut.Anlasilmadi
            } else {
                KomutCozumleyici.uygulamaBul(ad, uygulamalar)?.let { Komut.UygulamaAc(it) } ?: Komut.UygulamaBulunamadi(ad)
            }
        },
        Arac(
            "ayar_ac", "Bir ayar ekranını açar",
            listOf(Param("ayar", Tur.DIZE, secenekler = Ayar.entries.map { it.name }.toSet())),
        ) { p, _ -> Komut.AyarAc(Ayar.valueOf(p["ayar"] as String)) },
        Arac(
            "alarm_kur", "Saat uygulamasında alarm kurar (kullanıcı görür)",
            listOf(Param("saat", Tur.SAYI, 0L..23L), Param("dakika", Tur.SAYI, 0L..59L)),
        ) { p, _ -> Komut.AlarmKur((p["saat"] as Long).toInt(), (p["dakika"] as Long).toInt()) },
        Arac(
            "zamanlayici_kur", "Zamanlayıcı kurar",
            listOf(Param("saniye", Tur.SAYI, 1L..86_400L)),
        ) { p, _ -> Komut.ZamanlayiciKur((p["saniye"] as Long).toInt()) },
        Arac(
            "numara_cevir", "Çeviriciye numarayı yazar; aramayı kullanıcı başlatır",
            listOf(Param("numara", Tur.DIZE)),
        ) { p, _ ->
            val numara = p["numara"] as String
            if (numara.length in 3..15 && numara.all { it in '0'..'9' }) Komut.NumaraCevir(numara) else Komut.Anlasilmadi
        },
        Arac(
            "medya", "Medya oynatma ve ses düzeyi",
            listOf(Param("islem", Tur.DIZE, secenekler = MedyaIslem.entries.map { it.name }.toSet())),
        ) { p, _ -> Komut.Medya(MedyaIslem.valueOf(p["islem"] as String)) },
        Arac("saat_soyle", "Saati söyler", emptyList()) { _, _ -> Komut.SaatSoyle },
        Arac("tarih_soyle", "Tarihi söyler", emptyList()) { _, _ -> Komut.TarihSoyle },
        Arac(
            "kisisel_veri", "Kişisel veri ister (kullanıcı onayı gerekir)",
            listOf(Param("ne", Tur.DIZE, secenekler = KISISEL_SECENEKLER)),
        ) { p, _ -> Komut.KisiselVeri(p["ne"] as String) },
        Arac("anlamadim", "İstek bu araçlarla yapılamıyorsa", emptyList()) { _, _ -> Komut.Anlasilmadi },
    )

    /** Modele verilecek araç listesi (istem içine konur). */
    fun semaMetni(): String = ARACLAR.joinToString("\n") { a ->
        val p = a.parametreler.joinToString(", ") { prm ->
            val kisit = prm.secenekler?.sorted()?.joinToString("|") ?: prm.aralik?.let { "${it.first}..${it.last}" }
            "${prm.ad}: ${if (prm.tur == Tur.SAYI) "tam sayı" else "metin"}${kisit?.let { " ($it)" } ?: ""}"
        }
        "- ${a.ad}($p): ${a.aciklama}"
    }

    /** Model çıktısını doğrular; her hatada [Komut.Anlasilmadi]. Asla istisna fırlatmaz. */
    fun coz(cikti: String?, uygulamalar: List<Uygulama>): Komut {
        val kok = cikti?.let(KisitliJson::nesne) ?: return Komut.Anlasilmadi
        if (kok.keys != setOf("arac", "parametreler")) return Komut.Anlasilmadi
        val ad = kok["arac"] as? String ?: return Komut.Anlasilmadi
        val arac = ARACLAR.firstOrNull { it.ad == ad } ?: return Komut.Anlasilmadi
        @Suppress("UNCHECKED_CAST")
        val ham = kok["parametreler"] as? Map<String, Any?> ?: return Komut.Anlasilmadi
        if (ham.keys != arac.parametreler.map { it.ad }.toSet()) return Komut.Anlasilmadi
        val dogru = HashMap<String, Any>()
        for (prm in arac.parametreler) {
            val deger = ham[prm.ad]
            when (prm.tur) {
                Tur.DIZE -> {
                    val d = deger as? String ?: return Komut.Anlasilmadi
                    if (d.length > 100) return Komut.Anlasilmadi
                    if (prm.secenekler != null && d !in prm.secenekler) return Komut.Anlasilmadi
                    dogru[prm.ad] = d
                }
                Tur.SAYI -> {
                    val d = deger as? Long ?: return Komut.Anlasilmadi
                    if (prm.aralik != null && d !in prm.aralik) return Komut.Anlasilmadi
                    dogru[prm.ad] = d
                }
            }
        }
        return arac.yap(dogru, uygulamalar)
    }
}
