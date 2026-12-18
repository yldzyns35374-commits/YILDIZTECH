package tech.yildiz.turkos.launcher.ui

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ResolveInfo
import android.graphics.drawable.Drawable
import android.media.AudioManager
import android.net.Uri
import android.os.Bundle
import android.provider.AlarmClock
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
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.komut.Uygulama
import tech.yildiz.turkos.launcher.R
import tech.yildiz.turkos.launcher.boru.BoruAdresi
import tech.yildiz.turkos.launcher.boru.BoruIstemcisi
import tech.yildiz.turkos.launcher.boru.Seslendirici
import tech.yildiz.turkos.launcher.boru.boruYanit

/**
 * TÜRKOS ana ekranı: uygulama ızgarası + BÖRÜ komut çubuğu + mikrofon.
 *
 * V2: BÖRÜ'nün beyni ve izinleri BoruService'tedir. Bu ekran yalnızca
 *  - metni servise gönderir, sesli komut ekranını açar,
 *  - onay gerekiyorsa BoruService'in onay ekranını açar (onayı kendisi VEREMEZ),
 *  - servisin önerdiği eylemi ön planda yürütür.
 */
class AnaEkranActivity : Activity() {

    private lateinit var boru: BoruIstemcisi
    private lateinit var seslendirici: Seslendirici
    private lateinit var yanitAlani: TextView
    /** Tüm başlatılabilir uygulamalar ve arama kutusuna göre görünenler. */
    private var tumUygulamalar: List<UygulamaOgesi> = emptyList()
    private var uygulamalar: List<UygulamaOgesi> = emptyList()
    private lateinit var izgara: GridView
    private lateinit var aramaKutusu: EditText

    /** Onay bekleyen komut: onay gelince yeniden gönderilir. */
    private var bekleyenMetin: String? = null
    private var bekleyenSesli = false

    /** Son sesli komutta tanınan cümle; kullanıcı BÖRÜ'nün ne duyduğunu görsün. */
    private var sonSesliMetin: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.ana_ekran)

        yanitAlani = findViewById(R.id.boru_yanit)
        seslendirici = Seslendirici(this)
        boru = BoruIstemcisi(this)
        if (!boru.baglan()) yanitAlani.setText(R.string.servis_yok)

        izgara = findViewById(R.id.uygulamalar)
        // Simgeye dokunmak doğrudan kullanıcı eylemidir; BÖRÜ'den geçmez.
        izgara.setOnItemClickListener { _, _, konum, _ ->
            yurut(Eylem.UygulamaBaslat(uygulamalar[konum].uygulama))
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
            gonder(metin, sesli = false)
        }
        findViewById<Button>(R.id.boru_gonder).setOnClickListener { gonder() }
        findViewById<ImageButton>(R.id.boru_mikrofon).setOnClickListener { sesliKomutBaslat() }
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
        boru.kapat()
        seslendirici.kapat()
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

    // --- BÖRÜ ile konuşma ---

    private fun gonder(metin: String, sesli: Boolean) {
        if (!boru.bagli) {
            yanitAlani.setText(R.string.servis_yok)
            return
        }
        boru.isle(metin) { yanit -> isle(yanit, metin, sesli) }
    }

    private fun isle(yanit: Yanit?, metin: String, sesli: Boolean) {
        when (yanit) {
            null -> goster(getString(R.string.yanit_bozuk), sesli)
            is Yanit.Bilgi -> goster(yanit.mesaj, sesli)
            is Yanit.Yurut -> {
                goster(yanit.mesaj, sesli && yanit.eylem != Eylem.SesliDinlemeBaslat)
                yurut(yanit.eylem)
            }
            is Yanit.OnayGerekli -> {
                bekleyenMetin = metin
                bekleyenSesli = sesli
                goster(yanit.mesaj, sesli)
                baslatSonuclu(BoruAdresi.izinOnay(yanit.yetki.name), ISTEK_ONAY)
            }
        }
    }

    private fun goster(mesaj: String, sesli: Boolean) {
        val duyulan = sonSesliMetin
        yanitAlani.text = if (sesli && !duyulan.isNullOrBlank()) "“$duyulan”\n$mesaj" else mesaj
        if (!sesli) sonSesliMetin = null
        if (sesli) seslendirici.konus(mesaj)
    }

    private fun sesliKomutBaslat() {
        seslendirici.sus()
        baslatSonuclu(BoruAdresi.sesliKomut(), ISTEK_SES)
    }

    private fun baslatSonuclu(niyet: Intent, istek: Int) {
        try {
            startActivityForResult(niyet, istek)
        } catch (e: ActivityNotFoundException) {
            yanitAlani.setText(R.string.servis_yok)
        } catch (e: SecurityException) {
            yanitAlani.setText(R.string.servis_yok)
        }
    }

    @Deprecated("Platform Activity API'si; androidx kullanılmadığı için bilinçli.")
    override fun onActivityResult(istek: Int, sonuc: Int, veri: Intent?) {
        super.onActivityResult(istek, sonuc, veri)
        when (istek) {
            ISTEK_ONAY -> {
                val metin = bekleyenMetin
                bekleyenMetin = null
                if (sonuc == RESULT_OK && metin != null) {
                    gonder(metin, bekleyenSesli)
                } else {
                    goster(getString(R.string.izin_reddedildi), bekleyenSesli)
                }
            }
            ISTEK_SES -> {
                if (sonuc != RESULT_OK || veri == null) return // kullanıcı iptal etti
                val metin = veri.getStringExtra(BoruAdresi.EK_METIN)
                sonSesliMetin = metin
                isle(veri.extras?.boruYanit(), metin ?: "", sesli = true)
            }
        }
    }

    // --- Eylem yürütme (ön planda, kullanıcı görürken) ---

    private fun yurut(eylem: Eylem) {
        if (eylem == Eylem.SesliDinlemeBaslat) {
            sesliKomutBaslat()
            return
        }
        if (eylem is Eylem.MedyaKontrol) {
            medya(eylem.islem)
            return
        }
        val niyet: Intent? = when (eylem) {
            is Eylem.UygulamaBaslat -> packageManager.getLaunchIntentForPackage(eylem.uygulama.paket)
            is Eylem.AyarEkraniAc -> Intent(ayarEylemi(eylem.ayar))
            // EXTRA_SKIP_UI=false: saat uygulaması açılır, kullanıcı alarmı görür.
            is Eylem.AlarmKur -> Intent(AlarmClock.ACTION_SET_ALARM)
                .putExtra(AlarmClock.EXTRA_HOUR, eylem.saat)
                .putExtra(AlarmClock.EXTRA_MINUTES, eylem.dakika)
                .putExtra(AlarmClock.EXTRA_MESSAGE, "BÖRÜ")
                .putExtra(AlarmClock.EXTRA_SKIP_UI, false)
            is Eylem.ZamanlayiciKur -> Intent(AlarmClock.ACTION_SET_TIMER)
                .putExtra(AlarmClock.EXTRA_LENGTH, eylem.saniye)
                .putExtra(AlarmClock.EXTRA_MESSAGE, "BÖRÜ")
                .putExtra(AlarmClock.EXTRA_SKIP_UI, false)
            // ACTION_DIAL: yalnızca numara yazılır, aramayı kullanıcı başlatır. CALL_PHONE izni yok.
            is Eylem.NumaraCevir -> Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", eylem.numara, null))
            Eylem.SesliDinlemeBaslat, is Eylem.MedyaKontrol -> null
        }
        try {
            if (niyet == null) throw ActivityNotFoundException()
            startActivity(niyet.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (e: ActivityNotFoundException) {
            yanitAlani.setText(R.string.acilamadi)
        }
    }

    /** Medya tuşu olayı ve ses düzeyi: izin gerektirmez, sistem ses arayüzünü gösterir. */
    private fun medya(islem: MedyaIslem) {
        val ses = getSystemService(AudioManager::class.java) ?: return
        fun tus(kod: Int) {
            ses.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, kod))
            ses.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, kod))
        }
        fun duzey(yon: Int) = try {
            ses.adjustStreamVolume(AudioManager.STREAM_MUSIC, yon, AudioManager.FLAG_SHOW_UI)
        } catch (e: SecurityException) {
            // Rahatsız Etmeyin açıkken bazı cihazlar sessize almayı reddeder
            yanitAlani.setText(R.string.acilamadi)
        }
        when (islem) {
            MedyaIslem.OYNAT -> tus(KeyEvent.KEYCODE_MEDIA_PLAY)
            MedyaIslem.DURAKLAT -> tus(KeyEvent.KEYCODE_MEDIA_PAUSE)
            MedyaIslem.SONRAKI -> tus(KeyEvent.KEYCODE_MEDIA_NEXT)
            MedyaIslem.ONCEKI -> tus(KeyEvent.KEYCODE_MEDIA_PREVIOUS)
            MedyaIslem.SES_ARTIR -> duzey(AudioManager.ADJUST_RAISE)
            MedyaIslem.SES_AZALT -> duzey(AudioManager.ADJUST_LOWER)
            MedyaIslem.SESSIZ -> duzey(AudioManager.ADJUST_MUTE)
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

    @Deprecated("Ana ekranda geri tuşu yalnızca aramayı temizler.")
    override fun onBackPressed() {
        if (aramaKutusu.text.isNotEmpty()) aramaKutusu.text.clear()
    }

    internal companion object {
        const val ISTEK_ONAY = 10
        const val ISTEK_SES = 11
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
