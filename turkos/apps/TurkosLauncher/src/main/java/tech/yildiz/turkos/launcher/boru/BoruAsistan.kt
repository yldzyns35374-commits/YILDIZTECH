package tech.yildiz.turkos.launcher.boru

import tech.yildiz.turkos.launcher.guvenlik.IzinKapisi
import tech.yildiz.turkos.launcher.guvenlik.Yetki
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

/** Android tarafının yürüteceği somut eylem. */
sealed class Eylem {
    data class UygulamaBaslat(val uygulama: Uygulama) : Eylem()
    data class AyarEkraniAc(val ayar: Ayar) : Eylem()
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
}

/**
 * BÖRÜ'nün TÜRKOS içindeki V1 çekirdeği: komutu çözer, yetkiyi denetler, eylemi önerir.
 * Hiçbir Android API'sine dokunmaz; bu yüzden JVM üzerinde tam test edilebilir.
 */
class BoruAsistan(
    private val kapi: IzinKapisi,
    private val simdi: () -> LocalDateTime = LocalDateTime::now,
) {
    private val tr = Locale.forLanguageTag("tr")

    fun isle(metin: String, uygulamalar: List<Uygulama>): Yanit =
        when (val k = KomutCozumleyici.coz(metin, uygulamalar)) {
            is Komut.UygulamaAc -> yetkiyle(Yetki.UYGULAMA_ACMA, "uygulama aç: ${k.uygulama.paket}") {
                Yanit.Yurut(Eylem.UygulamaBaslat(k.uygulama), "${k.uygulama.etiket} açılıyor.")
            }
            is Komut.AyarAc -> yetkiyle(Yetki.AYAR_ACMA, "ayar aç: ${k.ayar.name}") {
                Yanit.Yurut(Eylem.AyarEkraniAc(k.ayar), "${k.ayar.ad} ayarları açılıyor.")
            }
            is Komut.KisiselVeri -> yetkiyle(Yetki.KISISEL_VERI, "kişisel veri: ${k.ne}") {
                Yanit.Bilgi("İznin kayıtlı. ${k.ne.replaceFirstChar { it.titlecase(tr) }} okuma özelliği henüz geliştirilmedi (V3).")
            }
            Komut.SesliDinleme -> yetkiyle(Yetki.MIKROFON, "sesli komut") {
                Yanit.Bilgi("İznin kayıtlı. Sesli komut henüz geliştirilmedi (V2).")
            }
            is Komut.UygulamaBulunamadi -> Yanit.Bilgi("\"${k.ad}\" adında bir uygulama bulamadım.")
            Komut.SaatSoyle -> Yanit.Bilgi("Saat ${simdi().format(DateTimeFormatter.ofPattern("HH:mm"))}.")
            Komut.TarihSoyle -> Yanit.Bilgi(
                "Bugün " + simdi().format(DateTimeFormatter.ofPattern("d MMMM yyyy EEEE", tr)) + ".",
            )
            is Komut.Desteklenmiyor -> Yanit.Bilgi(k.neden)
            Komut.Bos -> Yanit.Bilgi("Bir şey yazmadın.")
            Komut.Anlasilmadi -> Yanit.Bilgi(
                "Anlayamadım. Örnek: \"kamera aç\", \"wifi ayarları\", \"saat kaç\".",
            )
        }

    private inline fun yetkiyle(yetki: Yetki, neden: String, devam: () -> Yanit): Yanit =
        if (kapi.kontrol(yetki, neden)) {
            devam()
        } else {
            Yanit.OnayGerekli(yetki, "Bunun için iznin gerekiyor: ${yetki.aciklama}. İzin veriyor musun?")
        }
}
