package tech.yildiz.turkos.boru.servis

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import java.io.File
import tech.yildiz.turkos.boru.BoruAsistan
import tech.yildiz.turkos.boru.model.ModelYok
import tech.yildiz.turkos.boru.model.NiyetModeli
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.DosyaDenetimDeposu
import tech.yildiz.turkos.boru.hafiza.DosyaGenelHafiza
import tech.yildiz.turkos.boru.hafiza.DosyaKisayolDeposu
import tech.yildiz.turkos.boru.hafiza.OzelHafizaDeposu
import tech.yildiz.turkos.boru.guvenlik.IzinDeposu
import tech.yildiz.turkos.boru.guvenlik.IzinKapisi
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Uygulama
import tech.yildiz.turkos.boru.protokol.Protokol

/**
 * BoruService sürecindeki tek BÖRÜ örneği. Servis, onay ekranı ve sesli komut ekranı
 * aynı süreçte çalışır ve AYNI izin kapısını paylaşır.
 */
object BoruCekirdegi {
    const val IZIN_BORU = "tech.yildiz.turkos.permission.BORU"

    @Volatile private var kapiOrnegi: IzinKapisi? = null
    @Volatile private var asistanOrnegi: BoruAsistan? = null
    @Volatile private var hafizaOrnegi: DosyaGenelHafiza? = null
    @Volatile private var ozelOrnegi: OzelHafizaDeposu? = null
    @Volatile private var kisayolOrnegi: DosyaKisayolDeposu? = null

    @Synchronized
    fun kapi(context: Context): IzinKapisi =
        kapiOrnegi ?: IzinKapisi(
            TercihIzinDeposu(context.applicationContext),
            // Uygulamanın özel dizini (noBackupFilesDir): yedeğe girmez, başka uygulama okuyamaz.
            denetim = DosyaDenetimDeposu(File(context.applicationContext.noBackupFilesDir, "boru_denetim.log")),
        ).also { kapiOrnegi = it }

    @Synchronized
    fun asistan(context: Context): BoruAsistan =
        asistanOrnegi ?: BoruAsistan(
            kapi(context),
            // Cihaz üstü niyet modeli: APK'daki veriden ilk kullanımda eğitilir; yoksa yalnızca kurallar
            model = NiyetModeli.yerlesik() ?: ModelYok,
            hafiza = hafiza(context),
            // BÖRÜ'ye özel hafızanın yalnızca YAZMA yüzü verilir
            ozelHafiza = ozelHafiza(context),
            kisayollar = kisayollar(context),
            bulutVar = { bulutKurulu(context.applicationContext) },
        ).also { asistanOrnegi = it }

    const val BULUT_PAKETI = "tech.yildiz.turkos.boru.bulut"

    fun bulutNiyeti(): Intent = Intent("tech.yildiz.turkos.boru.bulut.BAGLAN").setPackage(BULUT_PAKETI)

    fun bulutAyarNiyeti(): Intent = Intent().setClassName(BULUT_PAKETI, "tech.yildiz.turkos.bulut.AyarActivity")

    /** BoruBulut kurulu mu? Değilse BÖRÜ bulutu hiç önermez. */
    fun bulutKurulu(context: Context): Boolean =
        context.packageManager.resolveService(bulutNiyeti(), 0) != null

    @Synchronized
    fun kisayollar(context: Context): DosyaKisayolDeposu =
        kisayolOrnegi ?: DosyaKisayolDeposu(File(context.applicationContext.noBackupFilesDir, "boru_kisayollar.txt"))
            .also { kisayolOrnegi = it }

    @Synchronized
    fun hafiza(context: Context): DosyaGenelHafiza =
        hafizaOrnegi ?: DosyaGenelHafiza(File(context.applicationContext.noBackupFilesDir, "boru_hafiza.txt"))
            .also { hafizaOrnegi = it }

    /** Şifreli özel hafıza deposu. Okuma yüzü yalnızca [OzelHafizaActivity]'de kullanılır. */
    @Synchronized
    internal fun ozelHafiza(context: Context): OzelHafizaDeposu =
        ozelOrnegi ?: OzelHafizaDeposu(
            File(context.applicationContext.noBackupFilesDir, "boru_ozel_hafiza.txt"),
            OzelAnahtar::acikAnahtar,
            // Tümü tek kimlik doğrulama süresi içinde çözülebilsin diye sınırlı
            sinir = 100,
        ).also { ozelOrnegi = it }

    /** Yalnızca testler için: süreç içi BÖRÜ örneğini sıfırlar. */
    @Synchronized
    internal fun testIcinSifirla() {
        kapiOrnegi = null
        asistanOrnegi = null
        hafizaOrnegi = null
        ozelOrnegi = null
        kisayolOrnegi = null
    }

    /** Uygulama adlarını servis kendisi okur; istemcinin gönderdiği listeye güvenilmez. */
    fun uygulamalar(context: Context): List<Uygulama> {
        val pm = context.packageManager
        val niyet = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        return pm.queryIntentActivities(niyet, PackageManager.MATCH_ALL)
            .map { Uygulama(it.loadLabel(pm).toString(), it.activityInfo.packageName) }
            .distinctBy { it.paket }
    }

    fun isle(context: Context, metin: String, cagiran: String): Yanit =
        asistan(context).isle(metin, uygulamalar(context), cagiran)

    fun bundle(yanit: Yanit): Bundle = Bundle().apply {
        Protokol.kodla(yanit).forEach { (k, v) -> putString(Protokol.ONEK + k, v) }
    }
}

/** İzin kararları BoruService'in özel SharedPreferences dosyasında. Yedeğe girmez. */
@SuppressLint("ApplySharedPref") // commit bilinçli: onay hemen diske yazılmalı
class TercihIzinDeposu(context: Context) : IzinDeposu {
    private val tercihler = context.getSharedPreferences("boru_izinler", Context.MODE_PRIVATE)

    override fun oku(): Map<Yetki, Boolean> =
        Yetki.entries.filter { tercihler.contains(it.name) }
            .associateWith { tercihler.getBoolean(it.name, false) }

    override fun yaz(yetki: Yetki, izinli: Boolean) {
        // commit(): onay hemen diske yazılsın, süreç ölse bile kaybolmasın
        tercihler.edit().putBoolean(yetki.name, izinli).commit()
    }
}
