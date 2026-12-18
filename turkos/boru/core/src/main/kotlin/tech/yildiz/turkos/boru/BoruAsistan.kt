package tech.yildiz.turkos.boru

import tech.yildiz.turkos.boru.bulut.BulutKuyrugu
import tech.yildiz.turkos.boru.bulut.BulutSozlesmesi
import tech.yildiz.turkos.boru.bulut.KisiselBilgiDenetimi
import tech.yildiz.turkos.boru.guvenlik.IzinKapisi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.hafiza.BellekGenelHafiza
import tech.yildiz.turkos.boru.hafiza.GenelHafiza
import tech.yildiz.turkos.boru.hafiza.HafizaArama
import tech.yildiz.turkos.boru.hafiza.HafizaKaydi
import tech.yildiz.turkos.boru.hafiza.BellekKisayolDeposu
import tech.yildiz.turkos.boru.hafiza.Kisayol
import tech.yildiz.turkos.boru.hafiza.KisayolDeposu
import tech.yildiz.turkos.boru.hafiza.OzelHafizaYazici
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.Komut
import tech.yildiz.turkos.boru.komut.KomutCozumleyici
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.komut.Uygulama
import tech.yildiz.turkos.boru.goruntu.GoruntuAnalizi
import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi
import tech.yildiz.turkos.boru.model.AracSozlesmesi
import tech.yildiz.turkos.boru.model.ModelYok
import tech.yildiz.turkos.boru.model.YerelModel
import java.time.LocalDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

/** Ön plandaki istemcinin (Launcher) yürüteceği somut eylem. BÖRÜ yalnızca önerir. */
sealed class Eylem {
    data class UygulamaBaslat(val uygulama: Uygulama) : Eylem()
    data class AyarEkraniAc(val ayar: Ayar) : Eylem()
    data class AlarmKur(val saat: Int, val dakika: Int) : Eylem()
    data class ZamanlayiciKur(val saniye: Int) : Eylem()

    /** Çeviriciyi numarayla açar (ACTION_DIAL). Aramayı kullanıcı başlatır. */
    data class NumaraCevir(val numara: String) : Eylem()

    /**
     * Aramayı başlatır: BoruService'in arama ekranı yetkiyi yeniden denetler, telefon iznini ister,
     * 3 saniyelik iptal edilebilir geri sayımdan sonra arar. [ad] yalnızca gösterim içindir.
     */
    data class AramaBaslat(val numara: String, val ad: String? = null) : Eylem()

    data class MedyaKontrol(val islem: MedyaIslem) : Eylem()

    /** Kamera flaşını el feneri olarak açar/kapatır (izin gerekmez, kamera açılmaz). */
    data class Fener(val acik: Boolean) : Eylem()

    /** Sesli komut ekranını açar. Mikrofon izni o ekranda ayrıca denetlenir. */
    data object SesliDinlemeBaslat : Eylem()

    /**
     * BoruService'in rehber ekranını açar: eşleşme cihazda yapılır, tek kişi bulunursa çevirici
     * numarayla açılır (aramayı kullanıcı başlatır), birden çoksa kullanıcı seçer.
     */
    data class RehberdenAra(val ad: String, val mesaj: String? = null) : Eylem()

    /** Mesaj uygulamasını alıcı ve metinle açar (ACTION_SENDTO). Mesajı kullanıcı gönderir. */
    data class MesajTaslagi(val numara: String, val metin: String) : Eylem()

    /** BoruService'in görüntü ekranını açar; yetki orada yeniden denetlenir, sonuç yalnızca bilgidir. */
    data class GoruntuIncele(val kaynak: GoruntuKaynagi) : Eylem()

    /**
     * BoruService'in takvim ekranını açar: yetki orada yeniden denetlenir, Android takvim izni istenir,
     * yalnızca başlık ve saat okunur, sonuç yalnızca bilgidir.
     */
    data class TakvimOku(val ilkGun: Int, val gunSayisi: Int) : Eylem()
}

/** BÖRÜ'nün bir komuta cevabı. */
sealed class Yanit {
    abstract val mesaj: String

    /** Yetki kontrolünden geçti; [eylem] yürütülebilir. */
    data class Yurut(val eylem: Eylem, override val mesaj: String) : Yanit()

    /** Kullanıcıdan açık onay gerekiyor. Onay verilirse komut yeniden işlenmeli. */
    data class OnayGerekli(val yetki: Yetki, override val mesaj: String) : Yanit()

    /** Sadece bilgi; yürütülecek bir şey yok. */
    data class Bilgi(override val mesaj: String) : Yanit()

    /**
     * BÖRÜ bilmiyor; kullanıcı izin verdiyse soru bulut sunucusuna gönderilebilir. İstemci
     * BoruService'in önizleme ekranını [kimlik] ile açar; gönderilecek metin oradan okunur.
     */
    data class BulutOnizleme(val kimlik: String, val gonderilecek: String, override val mesaj: String) : Yanit()
}

/**
 * BÖRÜ çekirdeği: komutu çözer, yetkiyi denetler, eylemi önerir.
 * Hiçbir Android API'sine dokunmaz; bu yüzden JVM üzerinde tam test edilebilir.
 * V2'de BoruService içinde çalışır.
 */
class BoruAsistan(
    private val kapi: IzinKapisi,
    private val simdi: () -> LocalDateTime = LocalDateTime::now,
    private val model: YerelModel = ModelYok,
    private val hafiza: GenelHafiza = BellekGenelHafiza(),
    /** null: özel hafıza bu cihazda yok. BÖRÜ yalnızca YAZABİLİR, okuyamaz (bkz. [OzelHafizaYazici]). */
    private val ozelHafiza: OzelHafizaYazici? = null,
    private val kisayollar: KisayolDeposu = BellekKisayolDeposu(),
    /** Bulut kullanılabilir mi (BoruBulut kurulu)? Varsayılan: hayır. */
    private val bulutVar: () -> Boolean = { false },
    val bulutKuyrugu: BulutKuyrugu = BulutKuyrugu(),
) {
    private val tr = Locale.forLanguageTag("tr")

    /**
     * Önce deterministik kural çözümleyici; yalnızca o anlamazsa yerel model (varsa).
     * Modelin seçtiği araç doğrulanır ve aynı izin kapısından geçer; denetim kaydında
     * "(model)" diye işaretlenir.
     *
     * [cagiran]: denetim kaydına yazılacak istemci (ör. paket adı).
     */
    fun isle(metin: String, uygulamalar: List<Uygulama>, cagiran: String = "yerel"): Yanit {
        // Öğretilen kısayol: tam eşleşme, tek adım genişletme (kısayol kısayola dönüşmez)
        kisayollar.bul(KomutCozumleyici.normalize(metin))?.let { k ->
            val genis = KomutCozumleyici.coz(k.komut, uygulamalar)
            if (kisayolHedefiUygun(genis)) return komutuIsle(genis, "$cagiran (kısayol: ${k.tetik})", uygulamalar)
        }
        val kural = KomutCozumleyici.coz(metin, uygulamalar)
        if (kural != Komut.Anlasilmadi) return komutuIsle(kural, cagiran, uygulamalar)
        // Genel hafızadan soru yanıtı (özel hafıza asla aranmaz)
        if (HafizaArama.soruMu(metin)) {
            val bulunan = HafizaArama.ara(metin, hafiza.hepsi())
            if (bulunan.isNotEmpty()) {
                return Yanit.Bilgi("Hatırladığım:\n" + bulunan.joinToString("\n") { "• ${it.metin}" })
            }
        }
        val cikti = try {
            model.aracSec(metin.take(MODEL_GIRDI_SINIRI), AracSozlesmesi.semaMetni())
        } catch (e: RuntimeException) {
            null // model hatası BÖRÜ'yü düşürmez; "anlayamadım" denir
        }
        val modelKomutu = AracSozlesmesi.coz(cikti, uygulamalar)
        if (modelKomutu == Komut.Anlasilmadi) bulutOnizlemesi(metin, cagiran)?.let { return it }
        return komutuIsle(modelKomutu, "$cagiran (model)", uygulamalar)
    }

    /**
     * Son çare: kullanıcı BULUT yetkisini açtıysa önizleme önerilir. Yalnızca kullanıcının
     * cümlesi gönderilir; hafıza, özel hafıza ve başka bağlam ASLA eklenmez.
     */
    private fun bulutOnizlemesi(metin: String, cagiran: String): Yanit? {
        val gonderilecek = metin.trim().take(BulutSozlesmesi.AZAMI_METIN)
        if (gonderilecek.isEmpty() || !bulutVar() || !kapi.izinliMi(Yetki.BULUT)) return null
        kapi.kontrol(Yetki.BULUT, "$cagiran: bulut önizlemesi")
        val uyari = KisiselBilgiDenetimi.uyarilar(gonderilecek)
            .takeIf { it.isNotEmpty() }?.let { " Dikkat: metin ${it.joinToString(", ")} içeriyor olabilir." } ?: ""
        return Yanit.BulutOnizleme(
            bulutKuyrugu.ekle(gonderilecek),
            gonderilecek,
            "Bunu bilmiyorum. Kendi BÖRÜ sunucuna sormamı ister misin? Göndermeden önce ne gideceğini göstereceğim.$uyari",
        )
    }

    /** Kısayol yalnızca bir eyleme/bilgiye genişleyebilir; öğretme/silme komutlarına değil. */
    private fun kisayolHedefiUygun(k: Komut) = when (k) {
        Komut.Anlasilmadi, Komut.Bos, is Komut.Ogret, is Komut.KisayolSil, Komut.KisayollariGoster,
        is Komut.Unut, Komut.HepsiniUnut -> false
        else -> true
    }

    private fun ogret(k: Komut.Ogret, uygulamalar: List<Uygulama>): Yanit {
        if (k.tetik.isBlank() || k.komut.isBlank()) {
            return Yanit.Bilgi("Şöyle öğretebilirsin: \"öğret: iş = slack aç\" ya da \"iş dediğimde slack aç\".")
        }
        if (k.tetik.length > 40 || k.komut.length > 100) return Yanit.Bilgi("Kısayol çok uzun.")
        // Var olan bir komut kısayolla gölgelenemez ("saat kaç" başka bir şeye dönüşemez)
        if (KomutCozumleyici.coz(k.tetik, uygulamalar) != Komut.Anlasilmadi) {
            return Yanit.Bilgi("\"${k.tetik}\" zaten bildiğim bir komut; başka bir anlam veremem.")
        }
        if (!kisayolHedefiUygun(KomutCozumleyici.coz(k.komut, uygulamalar))) {
            return Yanit.Bilgi("\"${k.komut}\" komutunu anlamadım, bu yüzden kısayol yapamam.")
        }
        return if (kisayollar.ekle(Kisayol(k.tetik, k.komut))) {
            Yanit.Bilgi("Öğrendim: \"${k.tetik}\" dediğinde \"${k.komut}\" yapacağım. Silmek için: \"kısayolu sil ${k.tetik}\".")
        } else {
            Yanit.Bilgi("En fazla 50 kısayol öğrenebilirim; önce birini sil.")
        }
    }

    private fun komutuIsle(k: Komut, cagiran: String, uygulamalar: List<Uygulama>): Yanit =
        when (k) {
            is Komut.UygulamaAc -> yetkiyle(Yetki.UYGULAMA_ACMA, "$cagiran: uygulama aç ${k.uygulama.paket}") {
                Yanit.Yurut(Eylem.UygulamaBaslat(k.uygulama), "${k.uygulama.etiket} açılıyor.")
            }
            is Komut.AyarAc -> yetkiyle(Yetki.AYAR_ACMA, "$cagiran: ayar aç ${k.ayar.name}") {
                // "Ayarlar ayarları açılıyor" değil (Vivo V50 Lite denemesinde görüldü)
                val m = if (k.ayar == Ayar.GENEL) "Ayarlar açılıyor." else "${k.ayar.ad} ayarları açılıyor."
                Yanit.Yurut(Eylem.AyarEkraniAc(k.ayar), m)
            }
            is Komut.AlarmKur -> yetkiyle(Yetki.ALARM_KURMA, "$cagiran: alarm ${saatMetni(k.saat, k.dakika)}") {
                Yanit.Yurut(Eylem.AlarmKur(k.saat, k.dakika), "Alarm ${saatMetni(k.saat, k.dakika)} için kuruluyor.")
            }
            is Komut.ZamanlayiciKur -> yetkiyle(Yetki.ALARM_KURMA, "$cagiran: zamanlayıcı ${k.saniye} sn") {
                Yanit.Yurut(Eylem.ZamanlayiciKur(k.saniye), "${sureMetni(k.saniye)} zamanlayıcı kuruluyor.")
            }
            is Komut.NumaraCevir -> yetkiyle(Yetki.ARAMA, "$cagiran: çevirici") {
                aramaKarari(cagiran) ?: if (kapi.izinliMi(Yetki.ARAMA_BASLATMA)) {
                    kapi.kontrol(Yetki.ARAMA_BASLATMA, "$cagiran: doğrudan arama")
                    Yanit.Yurut(Eylem.AramaBaslat(k.numara), "${k.numara} aranıyor…")
                } else {
                    Yanit.Yurut(Eylem.NumaraCevir(k.numara), "${k.numara} çeviricide hazır. Aramak için yeşil tuşa bas.")
                }
            }
            is Komut.Fener -> yetkiyle(Yetki.FENER, "$cagiran: fener ${if (k.acik) "aç" else "kapat"}") {
                Yanit.Yurut(Eylem.Fener(k.acik), if (k.acik) "Fener açılıyor." else "Fener kapatılıyor.")
            }
            is Komut.Medya -> yetkiyle(Yetki.MEDYA_KONTROL, "$cagiran: medya ${k.islem.name}") {
                Yanit.Yurut(Eylem.MedyaKontrol(k.islem), "${k.islem.ad}.")
            }
            is Komut.TakvimOku -> takvimOku(k.ilkGun, k.gunSayisi, cagiran)
            is Komut.MesajYaz -> mesajYaz(k, cagiran)
            // Niyet modeli takvim isteğini gün bilgisi olmadan verir: bugün
            is Komut.KisiselVeri -> if (k.ne == "takvim") takvimOku(0, 1, cagiran) else yetkiyle(Yetki.KISISEL_VERI, "$cagiran: kişisel veri ${k.ne}") {
                Yanit.Bilgi("İznin kayıtlı. ${k.ne.replaceFirstChar { it.titlecase(tr) }} okuma özelliği henüz geliştirilmedi (V3).")
            }
            Komut.SesliDinleme -> Yanit.Yurut(Eylem.SesliDinlemeBaslat, "Dinliyorum…")
            is Komut.GoruntuIncele -> yetkiyle(goruntuYetkisi(k.kaynak), "$cagiran: görüntü inceleme (${k.kaynak.kod})") {
                Yanit.Yurut(
                    Eylem.GoruntuIncele(k.kaynak),
                    if (k.kaynak == GoruntuKaynagi.KAMERA) "Kamerayla çek, bakayım." else "Bir fotoğraf seç, bakayım.",
                )
            }
            // Rehber kişisel veridir: KISISEL_VERI onayı + (BoruService ekranında) Android rehber izni
            is Komut.IsimleArama -> yetkiyle(Yetki.KISISEL_VERI, "$cagiran: rehberde arama") {
                // Doğrudan arayıp aramayacağına rehber ekranı yetkiye bakarak karar verir
                aramaKarari(cagiran) ?: Yanit.Yurut(Eylem.RehberdenAra(k.ad.take(REHBER_AD_SINIRI)), "Rehberde bakıyorum…")
            }
            Komut.AlarmSaatiEksik -> Yanit.Bilgi("Alarmı hangi saate kurayım? Örnek: \"7 30'a alarm kur\".")
            Komut.ZamanlayiciSuresiEksik -> Yanit.Bilgi("Ne kadarlık? Örnek: \"5 dakikalık zamanlayıcı kur\".")
            is Komut.UygulamaBulunamadi -> Yanit.Bilgi("\"${k.ad}\" adında bir uygulama bulamadım.")
            Komut.SaatSoyle -> Yanit.Bilgi("Saat ${simdi().format(DateTimeFormatter.ofPattern("HH:mm"))}.")
            Komut.TarihSoyle -> Yanit.Bilgi(
                "Bugün " + simdi().format(DateTimeFormatter.ofPattern("d MMMM yyyy EEEE", tr)) + ".",
            )
            is Komut.Hatirla -> hatirla(k)
            Komut.HafizaGoster -> hafizaGoster()
            is Komut.Unut -> when {
                k.sorgu.isBlank() -> Yanit.Bilgi("Neyi unutayım? Örnek: \"süt almayı unut\".")
                else -> when (val n = hafiza.unut(k.sorgu)) {
                    0 -> Yanit.Bilgi("\"${k.sorgu}\" ile ilgili bir şey hatırlamıyorum.")
                    else -> Yanit.Bilgi("$n kaydı unuttum.")
                }
            }
            // Toplu silme geri alınamaz: sesle/yazıyla değil, ekrandaki düğmeyle yapılır.
            Komut.HepsiniUnut -> Yanit.Bilgi(
                "Tüm hafızayı silmek geri alınamaz; bunu yalnızca \"BÖRÜ İzinleri\" ekranındaki düğmeyle yapabilirsin.",
            )
            is Komut.Ogret -> ogret(k, uygulamalar)
            Komut.KisayollariGoster -> kisayollar.hepsi().let { l ->
                if (l.isEmpty()) {
                    Yanit.Bilgi("Henüz kısayol öğretmedin. Örnek: \"öğret: iş = slack aç\".")
                } else {
                    Yanit.Bilgi("Kısayolların:\n" + l.joinToString("\n") { "• ${it.tetik} → ${it.komut}" })
                }
            }
            is Komut.KisayolSil -> if (kisayollar.sil(k.tetik)) {
                Yanit.Bilgi("\"${k.tetik}\" kısayolunu sildim.")
            } else {
                Yanit.Bilgi("\"${k.tetik}\" diye bir kısayol yok.")
            }
            is Komut.Desteklenmiyor -> Yanit.Bilgi(k.neden)
            Komut.Bos -> Yanit.Bilgi("Bir şey yazmadın.")
            Komut.Anlasilmadi -> Yanit.Bilgi(
                "Anlayamadım. Örnek: \"kamera aç\", \"wifi ayarları\", \"7'de alarm kur\".",
            )
        }

    private fun hatirla(k: Komut.Hatirla): Yanit {
        if (k.metin.isBlank()) return Yanit.Bilgi("Neyi hatırlayayım? Örnek: \"hatırla: annemin doğum günü 5 Mayıs\".")
        if (k.metin.length > HAFIZA_KAYIT_SINIRI) return Yanit.Bilgi("Bu çok uzun; en fazla $HAFIZA_KAYIT_SINIRI karakter hatırlayabilirim.")
        val kayit = HafizaKaydi(simdi().atZone(ZoneId.systemDefault()).toInstant().toEpochMilli(), k.metin)
        if (!k.ozel) {
            hafiza.ekle(kayit)
            return Yanit.Bilgi("Tamam, aklımda: “${k.metin}”.")
        }
        val yazici = ozelHafiza
        return if (yazici != null && yazici.ekle(kayit)) {
            Yanit.Bilgi(
                "Özel hafızana şifreli olarak kaydettim. Ben bile okuyamam; görmek için " +
                    "\"BÖRÜ İzinleri → Özel hafıza\" ekranında kimliğini doğrulaman gerekir.",
            )
        } else {
            Yanit.Bilgi("Özel hafıza bu cihazda kullanılamıyor (ekran kilidi gerekli). Hiçbir şey kaydetmedim.")
        }
    }

    private fun hafizaGoster(): Yanit {
        val kayitlar = hafiza.hepsi().takeLast(10)
        val ozelSayi = ozelHafiza?.sayi() ?: 0
        val genel = if (kayitlar.isEmpty()) {
            "Genel hafızamda bir şey yok."
        } else {
            "Hatırladıklarım:\n" + kayitlar.joinToString("\n") { "• ${it.metin}" }
        }
        val ozel = if (ozelSayi > 0) "\nÖzel hafızanda $ozelSayi kayıt var (kilitli; ben okuyamam)." else ""
        return Yanit.Bilgi(genel + ozel)
    }

    /**
     * Doğrudan arama hiç sorulmadıysa bir kez sorulur. "İzin verme" kaydedilir; sonra hep çevirici açılır.
     * null: karar verilmiş, devam et.
     */
    private fun aramaKarari(cagiran: String): Yanit? {
        if (kapi.izinliMi(Yetki.ARAMA_BASLATMA) || kapi.reddedildiMi(Yetki.ARAMA_BASLATMA)) return null
        kapi.kontrol(Yetki.ARAMA_BASLATMA, "$cagiran: doğrudan arama (ilk kez soruluyor)")
        return Yanit.OnayGerekli(
            Yetki.ARAMA_BASLATMA,
            "Söylediğinde doğrudan arayayım mı? Arama 3 saniye sonra başlar, o sürede iptal edebilirsin. " +
                "İzin vermezsen yalnızca çeviriciyi açarım.",
        )
    }

    private fun mesajYaz(k: Komut.MesajYaz, cagiran: String): Yanit {
        val metin = GoruntuAnalizi.guvenliMetin(k.metin).take(MESAJ_SINIRI)
        return if (k.alici.all { it in '0'..'9' }) {
            yetkiyle(Yetki.MESAJ_TASLAGI, "$cagiran: mesaj taslağı") {
                Yanit.Yurut(Eylem.MesajTaslagi(k.alici, metin), "${k.alici} için mesaj taslağı hazır. Göndermek için gönder tuşuna bas.")
            }
        } else {
            // Ad rehberden bulunur: kişisel veri onayı gerekir
            yetkiyle(Yetki.KISISEL_VERI, "$cagiran: rehberden mesaj alıcısı") {
                Yanit.Yurut(Eylem.RehberdenAra(k.alici.take(REHBER_AD_SINIRI), metin), "Rehberde bakıyorum…")
            }
        }
    }

    // Takvim kişisel veridir: KISISEL_VERI onayı + (BoruService ekranında) Android takvim izni
    private fun takvimOku(ilkGun: Int, gunSayisi: Int, cagiran: String): Yanit =
        yetkiyle(Yetki.KISISEL_VERI, "$cagiran: takvim okuma") {
            Yanit.Yurut(
                Eylem.TakvimOku(ilkGun.coerceIn(0, TAKVIM_AZAMI_ILK_GUN), gunSayisi.coerceIn(1, TAKVIM_AZAMI_GUN)),
                "Takvime bakıyorum…",
            )
        }

    private inline fun yetkiyle(yetki: Yetki, neden: String, devam: () -> Yanit): Yanit =
        if (kapi.kontrol(yetki, neden)) {
            devam()
        } else {
            Yanit.OnayGerekli(yetki, "Bunun için iznin gerekiyor: ${yetki.aciklama}. İzin veriyor musun?")
        }

    companion object {
        /** Kamera ile çekim KAMERA, galeriden seçim DOSYA yetkisi ister. */
        fun goruntuYetkisi(kaynak: GoruntuKaynagi) = if (kaynak == GoruntuKaynagi.KAMERA) Yetki.KAMERA else Yetki.DOSYA

        const val REHBER_AD_SINIRI = 60
        const val MESAJ_SINIRI = 300
        const val TAKVIM_AZAMI_ILK_GUN = 6
        const val TAKVIM_AZAMI_GUN = 7

        /** Modele gönderilen kullanıcı metninin üst sınırı (karakter). */
        const val MODEL_GIRDI_SINIRI = 500

        /** Tek bir hafıza kaydının üst sınırı (karakter). */
        const val HAFIZA_KAYIT_SINIRI = 300

        fun saatMetni(saat: Int, dakika: Int) = "%02d:%02d".format(saat, dakika)

        fun sureMetni(saniye: Int): String {
            val s = saniye / 3600
            val d = (saniye % 3600) / 60
            val sn = saniye % 60
            val parcalar = listOfNotNull(
                "$s saat".takeIf { s > 0 },
                "$d dakika".takeIf { d > 0 },
                "$sn saniye".takeIf { sn > 0 },
            )
            // Ünlü uyumu: saatlik, saniyelik ama dakikalık
            val ek = if (parcalar.last().endsWith("dakika")) "lık" else "lik"
            return parcalar.joinToString(" ") + ek
        }
    }
}
