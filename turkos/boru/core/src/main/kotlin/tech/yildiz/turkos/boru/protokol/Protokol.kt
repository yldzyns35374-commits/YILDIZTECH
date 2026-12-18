package tech.yildiz.turkos.boru.protokol

import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi
import tech.yildiz.turkos.boru.BoruAsistan
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.komut.Uygulama

/**
 * BoruService ↔ istemci arasındaki yanıt biçimi.
 *
 * Yanıt düz String anahtar/değer çiftlerine çevrilir; Android tarafı bunu Bundle'a kopyalar.
 * Böylece biçim JVM'de test edilebilir ve AIDL'de Parcelable sınıfları gerekmez.
 *
 * [coz] savunmacıdır: eksik/bozuk/bilinmeyen alan → null. İstemci null'u "anlaşılamadı"
 * olarak gösterir; tahminle eylem YÜRÜTMEZ.
 */
object Protokol {
    const val SURUM = 1

    /** Bundle'larda kullanılan ön ek; başka alanlarla karışmasın diye. */
    const val ONEK = "boru."

    fun kodla(y: Yanit): Map<String, String> {
        val m = mutableMapOf("surum" to SURUM.toString(), "mesaj" to y.mesaj)
        when (y) {
            is Yanit.Bilgi -> m["tur"] = "bilgi"
            is Yanit.BulutOnizleme -> {
                m["tur"] = "bulut"
                m["kimlik"] = y.kimlik
                m["gonderilecek"] = y.gonderilecek
            }
            is Yanit.OnayGerekli -> {
                m["tur"] = "onay"
                m["yetki"] = y.yetki.name
            }
            is Yanit.Yurut -> {
                m["tur"] = "yurut"
                when (val e = y.eylem) {
                    is Eylem.UygulamaBaslat -> {
                        m["eylem"] = "uygulama"; m["paket"] = e.uygulama.paket; m["etiket"] = e.uygulama.etiket
                    }
                    is Eylem.AyarEkraniAc -> { m["eylem"] = "ayar"; m["ayar"] = e.ayar.name }
                    is Eylem.AlarmKur -> {
                        m["eylem"] = "alarm"; m["saat"] = e.saat.toString(); m["dakika"] = e.dakika.toString()
                    }
                    is Eylem.ZamanlayiciKur -> { m["eylem"] = "zamanlayici"; m["saniye"] = e.saniye.toString() }
                    is Eylem.NumaraCevir -> { m["eylem"] = "arama"; m["numara"] = e.numara }
                    is Eylem.AramaBaslat -> { m["eylem"] = "arama_baslat"; m["numara"] = e.numara; e.ad?.let { m["ad"] = it } }
                    is Eylem.Fener -> { m["eylem"] = "fener"; m["acik"] = e.acik.toString() }
                    is Eylem.MedyaKontrol -> { m["eylem"] = "medya"; m["islem"] = e.islem.name }
                    Eylem.SesliDinlemeBaslat -> m["eylem"] = "dinle"
                    is Eylem.GoruntuIncele -> { m["eylem"] = "goruntu"; m["kaynak"] = e.kaynak.kod }
                    is Eylem.RehberdenAra -> { m["eylem"] = "rehber"; m["ad"] = e.ad; e.mesaj?.let { m["mesaj_metni"] = it } }
                    is Eylem.MesajTaslagi -> { m["eylem"] = "mesaj"; m["numara"] = e.numara; m["mesaj_metni"] = e.metin }
                    is Eylem.TakvimOku -> {
                        m["eylem"] = "takvim"; m["ilk_gun"] = e.ilkGun.toString(); m["gun_sayisi"] = e.gunSayisi.toString()
                    }
                }
            }
        }
        return m
    }

    fun coz(m: Map<String, String>): Yanit? {
        if (m["surum"]?.toIntOrNull() != SURUM) return null
        val mesaj = m["mesaj"] ?: return null
        return when (m["tur"]) {
            "bilgi" -> Yanit.Bilgi(mesaj)
            "onay" -> m["yetki"]?.let { ad -> Yetki.entries.firstOrNull { it.name == ad } }
                ?.let { Yanit.OnayGerekli(it, mesaj) }
            "yurut" -> eylemCoz(m)?.let { Yanit.Yurut(it, mesaj) }
            "bulut" -> {
                val kimlik = m["kimlik"]
                val metin = m["gonderilecek"]
                if (kimlik != null && KIMLIK.matches(kimlik) && !metin.isNullOrBlank() && metin.length <= 500) {
                    Yanit.BulutOnizleme(kimlik, metin, mesaj)
                } else {
                    null
                }
            }
            else -> null
        }
    }

    private fun eylemCoz(m: Map<String, String>): Eylem? = when (m["eylem"]) {
        "uygulama" -> {
            val paket = m["paket"]
            if (paket.isNullOrBlank() || !PAKET.matches(paket)) null
            else Eylem.UygulamaBaslat(Uygulama(m["etiket"] ?: paket, paket))
        }
        "ayar" -> m["ayar"]?.let { ad -> Ayar.entries.firstOrNull { it.name == ad } }?.let { Eylem.AyarEkraniAc(it) }
        "alarm" -> {
            val s = m["saat"]?.toIntOrNull()
            val d = m["dakika"]?.toIntOrNull()
            if (s != null && d != null && s in 0..23 && d in 0..59) Eylem.AlarmKur(s, d) else null
        }
        "zamanlayici" -> m["saniye"]?.toIntOrNull()?.takeIf { it in 1..86_400 }?.let { Eylem.ZamanlayiciKur(it) }
        "arama" -> m["numara"]?.takeIf { NUMARA.matches(it) }?.let { Eylem.NumaraCevir(it) }
        "arama_baslat" -> {
            val no = m["numara"]?.takeIf { NUMARA.matches(it) }
            val ad = m["ad"]
            if (no == null || (ad != null && ad.length > BoruAsistan.REHBER_AD_SINIRI * 2)) null else Eylem.AramaBaslat(no, ad)
        }
        "medya" -> m["islem"]?.let { ad -> MedyaIslem.entries.firstOrNull { it.name == ad } }
            ?.let { Eylem.MedyaKontrol(it) }
        "dinle" -> Eylem.SesliDinlemeBaslat
        "fener" -> when (m["acik"]) { "true" -> Eylem.Fener(true); "false" -> Eylem.Fener(false); else -> null }
        "goruntu" -> GoruntuKaynagi.kodla(m["kaynak"])?.let { Eylem.GoruntuIncele(it) }
        "rehber" -> {
            val ad = m["ad"]?.takeIf { it.isNotBlank() && it.length <= BoruAsistan.REHBER_AD_SINIRI }
            val mesaj = m["mesaj_metni"]
            if (ad == null || (mesaj != null && mesaj.length > BoruAsistan.MESAJ_SINIRI)) null else Eylem.RehberdenAra(ad, mesaj)
        }
        "mesaj" -> {
            val no = m["numara"]?.takeIf { NUMARA.matches(it) }
            val metin = m["mesaj_metni"]?.takeIf { it.length <= BoruAsistan.MESAJ_SINIRI }
            if (no != null && metin != null) Eylem.MesajTaslagi(no, metin) else null
        }
        "takvim" -> {
            val i = m["ilk_gun"]?.toIntOrNull()
            val g = m["gun_sayisi"]?.toIntOrNull()
            if (i != null && g != null && i in 0..BoruAsistan.TAKVIM_AZAMI_ILK_GUN && g in 1..BoruAsistan.TAKVIM_AZAMI_GUN) {
                Eylem.TakvimOku(i, g)
            } else {
                null
            }
        }
        else -> null
    }

    private val PAKET = Regex("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+")

    /** Yalnızca rakam (rehberden gelen uluslararası numara için baştaki "+" serbest): "tel:" URI'sine USSD/MMI kodu (*, #) sızmasını engeller. */
    private val NUMARA = Regex("\\+?[0-9]{3,15}")

    /** Bulut isteği kimliği: 128 bit, küçük harf onaltılık. */
    private val KIMLIK = Regex("[0-9a-f]{32}")
}
