package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ResolveInfo
import android.graphics.drawable.Drawable
import android.os.Bundle
import android.provider.Settings
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.GridView
import android.widget.ImageView
import android.widget.TextView
import tech.yildiz.turkos.launcher.R
import tech.yildiz.turkos.launcher.boru.Ayar
import tech.yildiz.turkos.launcher.boru.BoruAsistan
import tech.yildiz.turkos.launcher.boru.Eylem
import tech.yildiz.turkos.launcher.boru.Uygulama
import tech.yildiz.turkos.launcher.boru.Yanit
import tech.yildiz.turkos.launcher.guvenlik.IzinDeposu
import tech.yildiz.turkos.launcher.guvenlik.IzinKapisi
import tech.yildiz.turkos.launcher.guvenlik.Yetki

/** TÜRKOS ana ekranı: uygulama ızgarası + BÖRÜ komut çubuğu. */
class AnaEkranActivity : Activity() {

    private lateinit var asistan: BoruAsistan
    private lateinit var kapi: IzinKapisi
    private lateinit var yanitAlani: TextView
    private var uygulamalar: List<UygulamaOgesi> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.ana_ekran)

        kapi = IzinKapisi(TercihIzinDeposu(this))
        asistan = BoruAsistan(kapi)
        yanitAlani = findViewById(R.id.boru_yanit)

        val girdi = findViewById<EditText>(R.id.boru_girdi)
        val gonder = { gonder(girdi) }
        findViewById<Button>(R.id.boru_gonder).setOnClickListener { gonder() }
        girdi.setOnEditorActionListener { _, actionId, event ->
            val enter = event?.keyCode == KeyEvent.KEYCODE_ENTER && event.action == KeyEvent.ACTION_DOWN
            if (actionId == EditorInfo.IME_ACTION_SEND || enter) {
                gonder()
                true
            } else {
                false
            }
        }
    }

    override fun onResume() {
        super.onResume()
        uygulamalariYukle()
    }

    private fun uygulamalariYukle() {
        val pm = packageManager
        val niyet = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        uygulamalar = pm.queryIntentActivities(niyet, PackageManager.MATCH_ALL)
            .filter { it.activityInfo.packageName != packageName }
            .map { UygulamaOgesi.from(it, pm) }
            .sortedBy { it.uygulama.etiket.lowercase() }
        val izgara = findViewById<GridView>(R.id.uygulamalar)
        izgara.adapter = UygulamaAdapter(this, uygulamalar)
        izgara.setOnItemClickListener { _, _, konum, _ ->
            yurut(Eylem.UygulamaBaslat(uygulamalar[konum].uygulama))
        }
    }

    private fun gonder(girdi: EditText) {
        val metin = girdi.text.toString()
        girdi.text.clear()
        isle(metin)
    }

    private fun isle(metin: String) {
        when (val yanit = asistan.isle(metin, uygulamalar.map { it.uygulama })) {
            is Yanit.Yurut -> {
                yanitAlani.text = yanit.mesaj
                yurut(yanit.eylem)
            }
            is Yanit.OnayGerekli -> onayIste(yanit.yetki, yanit.mesaj) { isle(metin) }
            is Yanit.Bilgi -> yanitAlani.text = yanit.mesaj
        }
    }

    /** Hassas yetkiler YALNIZCA burada, kullanıcının açık dokunuşuyla verilir. */
    private fun onayIste(yetki: Yetki, mesaj: String, onaylaninca: () -> Unit) {
        AlertDialog.Builder(this)
            .setTitle(R.string.izin_baslik)
            .setMessage(mesaj)
            .setPositiveButton(R.string.izin_ver) { _, _ ->
                kapi.kullaniciOnayladi(yetki)
                onaylaninca()
            }
            .setNegativeButton(R.string.izin_verme) { _, _ ->
                yanitAlani.setText(R.string.izin_reddedildi)
            }
            .show()
    }

    private fun yurut(eylem: Eylem) {
        val niyet = when (eylem) {
            is Eylem.UygulamaBaslat -> packageManager.getLaunchIntentForPackage(eylem.uygulama.paket)
            is Eylem.AyarEkraniAc -> Intent(ayarEylemi(eylem.ayar))
        }
        try {
            if (niyet == null) throw ActivityNotFoundException()
            startActivity(niyet.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (e: ActivityNotFoundException) {
            yanitAlani.setText(R.string.acilamadi)
        }
    }

    private fun ayarEylemi(ayar: Ayar): String = when (ayar) {
        Ayar.WIFI -> Settings.ACTION_WIFI_SETTINGS
        Ayar.BLUETOOTH -> Settings.ACTION_BLUETOOTH_SETTINGS
        Ayar.EKRAN -> Settings.ACTION_DISPLAY_SETTINGS
        Ayar.SES -> Settings.ACTION_SOUND_SETTINGS
        Ayar.PIL -> Settings.ACTION_BATTERY_SAVER_SETTINGS
        Ayar.KONUM -> Settings.ACTION_LOCATION_SOURCE_SETTINGS
        Ayar.GENEL -> Settings.ACTION_SETTINGS
    }

    @Deprecated("Ana ekranda geri tuşu hiçbir şey yapmaz.")
    override fun onBackPressed() = Unit
}

/** İzin kararlarını uygulamanın özel SharedPreferences dosyasında saklar. */
class TercihIzinDeposu(context: Context) : IzinDeposu {
    private val tercihler = context.getSharedPreferences("boru_izinler", Context.MODE_PRIVATE)

    override fun oku(): Map<Yetki, Boolean> =
        Yetki.entries.filter { tercihler.contains(it.name) }
            .associateWith { tercihler.getBoolean(it.name, false) }

    override fun yaz(yetki: Yetki, izinli: Boolean) {
        tercihler.edit().putBoolean(yetki.name, izinli).apply()
    }
}

class UygulamaOgesi(val uygulama: Uygulama, val simge: Drawable) {
    companion object {
        fun from(info: ResolveInfo, pm: PackageManager) = UygulamaOgesi(
            Uygulama(info.loadLabel(pm).toString(), info.activityInfo.packageName),
            info.loadIcon(pm),
        )
    }
}

private class UygulamaAdapter(
    private val context: Context,
    private val ogeler: List<UygulamaOgesi>,
) : BaseAdapter() {
    override fun getCount() = ogeler.size
    override fun getItem(position: Int) = ogeler[position]
    override fun getItemId(position: Int) = position.toLong()

    override fun getView(position: Int, convertView: View?, parent: ViewGroup): View {
        val gorunum = convertView
            ?: View.inflate(context, R.layout.uygulama_ogesi, null)
        val oge = ogeler[position]
        gorunum.findViewById<ImageView>(R.id.simge).setImageDrawable(oge.simge)
        gorunum.findViewById<TextView>(R.id.etiket).text = oge.uygulama.etiket
        gorunum.contentDescription = oge.uygulama.etiket
        return gorunum
    }
}
