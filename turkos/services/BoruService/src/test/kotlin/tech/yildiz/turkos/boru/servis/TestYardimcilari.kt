package tech.yildiz.turkos.boru.servis

import android.app.Application
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.pm.ApplicationInfo
import android.content.pm.ResolveInfo
import android.content.pm.ServiceInfo
import android.os.Bundle
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.protokol.Protokol

val uygulama: Application get() = RuntimeEnvironment.getApplication()

/** Paket yöneticisine başlatılabilir sahte bir uygulama ekler. */
fun sahteUygulamaEkle(etiket: String, paket: String) {
    val bilgi = ResolveInfo().apply {
        nonLocalizedLabel = etiket
        activityInfo = ActivityInfo().apply {
            packageName = paket
            name = "$paket.Ana"
            applicationInfo = ApplicationInfo().apply { packageName = paket }
        }
    }
    shadowOf(uygulama.packageManager).addResolveInfoForIntent(
        Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),
        bilgi,
    )
}

/** Cihazda (ağ tabanlı) bir konuşma tanıma hizmeti varmış gibi gösterir. */
fun tanimaHizmetiEkle(paket: String = "com.ornek.tanima", sinif: String = "$paket.Servis") {
    val bilgi = ResolveInfo().apply {
        serviceInfo = ServiceInfo().apply {
            packageName = paket
            name = sinif
            applicationInfo = ApplicationInfo().apply { packageName = paket }
        }
    }
    shadowOf(uygulama.packageManager).addResolveInfoForIntent(
        Intent("android.speech.RecognitionService"),
        bilgi,
    )
}

fun Bundle.yanit(): Yanit? = Protokol.coz(
    keySet().filter { it.startsWith(Protokol.ONEK) }
        .associate { it.removePrefix(Protokol.ONEK) to getString(it)!! },
)
