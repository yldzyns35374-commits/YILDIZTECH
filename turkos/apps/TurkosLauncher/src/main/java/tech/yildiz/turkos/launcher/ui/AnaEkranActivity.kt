package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ResolveInfo
import android.graphics.drawable.Drawable
import android.net.Uri
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.provider.Settings
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.GridView
import android.widget.ImageButton
import android.widget.ImageView
import android.widget.PopupMenu
import android.widget.TextView
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.komut.Uygulama
import tech.yildiz.turkos.launcher.R

/**
 * TÜRKOS ana ekranı: uygulama ızgarası + BÖRÜ komut çubuğu + mikrofon.
 *
 * BÖRÜ'nün beyni ve izinleri BoruService'tedir; BÖRÜ ile konuşma [BoruOturumu]'ndadır
 * (asistan paneli de aynı sınıfı kullanır).
 */
class AnaEkranActivity : Activity() {

    private lateinit var oturum: BoruOturumu
    private lateinit var yanitAlani: TextView
    /** Tüm başlatılabilir uygulamalar ve arama kutusuna göre görünenler. */
    private var tumUygulamalar: List<UygulamaOgesi> = emptyList()
    private var uygulamalar: List<UygulamaOgesi> = emptyList()
    private lateinit var izgara: GridView
    private lateinit var aramaKutusu: EditText

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.ana_ekran)

        yanitAlani = findViewById(R.id.boru_yanit)
        oturum = BoruOturumu(
            this,
            object : BoruOturumu.Dinleyici {
                override fun goster(metin: String) {
                    yanitAlani.text = metin
                }
            },
        )
        if (!oturum.baglan()) yanitAlani.setText(R.string.servis_yok)

        izgara = findViewById(R.id.uygulamalar)
        // Simgeye dokunmak doğrudan kullanıcı eylemidir; BÖRÜ'den geçmez.
        izgara.setOnItemClickListener { _, _, konum, _ ->
            oturum.yurut(Eylem.UygulamaBaslat(uygulamalar[konum].uygulama))
        }
        izgara.setOnItemLongClickListener { _, gorunum, konum, _ ->
            uygulamaMenusu(gorunum, uygulamalar[konum].uygulama)
            true
        }
        aramaKutusu = findViewById(R.id.uygulama_ara)
        aramaKutusu.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) = Unit
            override fun afterTextChanged(s: Editable?) = izgarayiGuncelle()
        })

        val girdi = findViewById<EditText>(R.id.boru_girdi)
        val gonder = {
            val metin = girdi.text.toString()
            girdi.text.clear()
            oturum.gonder(metin, sesli = false)
        }
        findViewById<Button>(R.id.boru_gonder).setOnClickListener { gonder() }
        findViewById<ImageButton>(R.id.boru_mikrofon).setOnClickListener { oturum.sesliKomutBaslat() }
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

    override fun onDestroy() {
        oturum.kapat()
        super.onDestroy()
    }

    private fun uygulamalariYukle() {
        val pm = packageManager
        val niyet = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        tumUygulamalar = pm.queryIntentActivities(niyet, PackageManager.MATCH_ALL)
            .filter { it.activityInfo.packageName != packageName }
            .map { UygulamaOgesi.from(it, pm) }
            .distinctBy { it.uygulama.paket }
            .sortedBy { it.uygulama.etiket.lowercase() }
        izgarayiGuncelle()
    }

    private fun izgarayiGuncelle() {
        val ogeler = tumUygulamalar.associateBy { it.uygulama }
        uygulamalar = UygulamaFiltresi.filtrele(tumUygulamalar.map { it.uygulama }, aramaKutusu.text.toString())
            .mapNotNull { ogeler[it] }
        izgara.adapter = UygulamaAdapter(this, uygulamalar)
    }

    /** Uzun basma: uygulama bilgisi ve kaldırma (sistem onay penceresiyle). */
    private fun uygulamaMenusu(baglanti: View, uygulama: Uygulama) {
        PopupMenu(this, baglanti).apply {
            menu.add(0, MENU_BILGI, 0, R.string.uygulama_bilgisi)
            menu.add(0, MENU_KALDIR, 1, R.string.kaldir)
            setOnMenuItemClickListener { oge ->
                val niyet = when (oge.itemId) {
                    MENU_BILGI -> Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
                    else -> Intent(Intent.ACTION_DELETE)
                }.setData(Uri.fromParts("package", uygulama.paket, null))
                try {
                    startActivity(niyet)
                } catch (e: ActivityNotFoundException) {
                    yanitAlani.setText(R.string.acilamadi)
                }
                true
            }
            show()
        }
    }

    @Deprecated("Platform Activity API'si; androidx kullanılmadığı için bilinçli.")
    override fun onActivityResult(istek: Int, sonuc: Int, veri: Intent?) {
        super.onActivityResult(istek, sonuc, veri)
        oturum.sonucIsle(istek, sonuc, veri)
    }

    @Deprecated("Ana ekranda geri tuşu yalnızca aramayı temizler.")
    override fun onBackPressed() {
        if (aramaKutusu.text.isNotEmpty()) aramaKutusu.text.clear()
    }

    private companion object {
        const val MENU_BILGI = 1
        const val MENU_KALDIR = 2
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
