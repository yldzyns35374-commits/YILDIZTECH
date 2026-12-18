package tech.yildiz.turkos.boru.servis

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.ComponentName
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognitionService
import android.speech.RecognitionSupport
import android.speech.RecognitionSupportCallback
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.widget.Button
import android.widget.TextView
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.ses.SesDurumu
import tech.yildiz.turkos.boru.ses.SesKarari
import tech.yildiz.turkos.boru.ses.SesTanima
import tech.yildiz.turkos.boru.ses.TanimaModu

/**
 * Bas-konuş sesli komut ekranı. İstemci startActivityForResult ile açar.
 *
 * Akış SesTanima.karar() ile yönetilir: BÖRÜ mikrofon onayı → Android RECORD_AUDIO →
 * cihaz üstü Türkçe → (yoksa) ayrı onayla ağ tabanlı tanıma.
 *
 * Sonuç (RESULT_OK): Protokol ile kodlanmış BÖRÜ yanıtı + [EK_METIN] (tanınan cümle).
 * Kullanıcı iptal ederse RESULT_CANCELED. Mikrofon YALNIZCA bu ekran görünürken açıktır.
 */
class SesliKomutActivity : Activity() {

    private lateinit var durumMetni: TextView
    private lateinit var araSonuc: TextView
    private lateinit var modMetni: TextView

    private var tanici: SpeechRecognizer? = null
    private var pencere: AlertDialog? = null
    private var dinlenenMod: TanimaModu? = null

    /** Android izin penceresi açıkken onStop gelebilir; o sırada iptal edilmez. */
    private var androidIzniSoruluyor = false

    /** null: henüz bilinmiyor (API 33+ denetimi sürüyor). */
    private var cihazUstuTurkce: Boolean? = null

    /** Ağ modunda sırayla denenecek tanıma hizmetleri (null = sistem varsayılanı). */
    private var agHizmetleri: ArrayDeque<String?>? = null
    private var simdikiHizmet: String? = null
    private val denenenler = mutableListOf<String>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.sesli_komut)
        setFinishOnTouchOutside(false)
        durumMetni = findViewById(R.id.durum)
        araSonuc = findViewById(R.id.ara_sonuc)
        modMetni = findViewById(R.id.mod)
        findViewById<Button>(R.id.iptal).setOnClickListener { iptal() }
        cihazUstuDesteginiBelirle()
    }

    // --- 1. Cihaz üstü Türkçe var mı? ---
    private fun cihazUstuDesteginiBelirle() {
        val cihazUstuVar = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
            SpeechRecognizer.isOnDeviceRecognitionAvailable(this)
        when {
            !cihazUstuVar -> { cihazUstuTurkce = false; ilerle() }
            Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU -> turkceDesteginiSor()
            // API 31–32: dil desteği sorulamaz; denenir, dil hatasında ağ moduna önerilir.
            else -> { cihazUstuTurkce = true; ilerle() }
        }
    }

    private fun turkceDesteginiSor() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return
        val gecici = SpeechRecognizer.createOnDeviceSpeechRecognizer(this)
        gecici.checkRecognitionSupport(
            taniNiyeti(),
            mainExecutor,
            object : RecognitionSupportCallback {
                override fun onSupportResult(destek: RecognitionSupport) {
                    gecici.destroy()
                    cihazUstuTurkce = destek.installedOnDeviceLanguages.any { it.startsWith("tr", ignoreCase = true) }
                    ilerle()
                }

                override fun onError(hata: Int) {
                    gecici.destroy()
                    cihazUstuTurkce = false
                    ilerle()
                }
            },
        )
    }

    // --- 2. Güvenli akış ---
    private fun ilerle() {
        if (isFinishing) return
        val kapi = BoruCekirdegi.kapi(this)
        val durum = SesDurumu(
            boruMikrofonIzni = kapi.izinliMi(Yetki.MIKROFON),
            androidMikrofonIzni = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED,
            cihazUstuTurkce = cihazUstuTurkce == true,
            tanimaHizmetiVar = SpeechRecognizer.isRecognitionAvailable(this),
            boruAgTanimaIzni = kapi.izinliMi(Yetki.AG_SES_TANIMA),
        )
        when (val k = SesTanima.karar(durum)) {
            is SesKarari.BoruOnayiGerekli -> onayIste(k.yetki)
            SesKarari.AndroidIzniGerekli -> {
                androidIzniSoruluyor = true
                requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), ISTEK_MIKROFON)
            }
            is SesKarari.Dinle -> dinle(k.mod)
            SesKarari.TanimaYok -> bilgiyleBitir(getString(R.string.tanima_yok))
        }
    }

    private fun onayIste(yetki: Yetki) {
        val aciklama = when (yetki) {
            Yetki.MIKROFON -> "Sesli komut için BÖRÜ mikrofonu dinleyecek. Yalnızca bu pencere açıkken dinler, sesi kaydetmez."
            Yetki.AG_SES_TANIMA -> "Bu cihazda cihaz üstü Türkçe konuşma tanıma yok. Sesin, cihazın konuşma tanıma hizmetine " +
                "(genellikle internet üzerinden) gönderilip metne çevrilmesi gerekiyor."
            else -> "BÖRÜ iznini istiyor."
        }
        pencere = OnayPenceresi.goster(this, yetki, aciklama) { onaylandi ->
            if (onaylandi) ilerle() else iptal()
        }
    }

    override fun onRequestPermissionsResult(istek: Int, izinler: Array<out String>, sonuclar: IntArray) {
        super.onRequestPermissionsResult(istek, izinler, sonuclar)
        if (istek != ISTEK_MIKROFON) return
        androidIzniSoruluyor = false
        if (sonuclar.firstOrNull() == PackageManager.PERMISSION_GRANTED) {
            ilerle()
        } else {
            bilgiyleBitir(getString(R.string.android_izni_reddedildi))
        }
    }

    // --- 3. Dinleme ---
    private fun dinle(mod: TanimaModu) {
        tanici?.destroy()
        dinlenenMod = mod
        val yeni = if (mod == TanimaModu.CIHAZ_USTU && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            simdikiHizmet = "cihaz üstü"
            SpeechRecognizer.createOnDeviceSpeechRecognizer(this)
        } else {
            val sira = agHizmetleri ?: ArrayDeque(SesTanima.hizmetSirasi(kuruluHizmetler())).also { agHizmetleri = it }
            val hizmet = sira.removeFirstOrNull()
            simdikiHizmet = hizmet?.substringBefore('/') ?: "varsayılan"
            hizmet?.let(ComponentName::unflattenFromString)
                ?.let { SpeechRecognizer.createSpeechRecognizer(this, it) }
                ?: SpeechRecognizer.createSpeechRecognizer(this)
        }
        simdikiHizmet?.let { denenenler += it }
        tanici = yeni
        modMetni.setText(if (mod == TanimaModu.CIHAZ_USTU) R.string.mod_cihaz_ustu else R.string.mod_ag)
        yeni.setRecognitionListener(Dinleyici())
        yeni.startListening(taniNiyeti())
    }

    private fun kuruluHizmetler(): List<String> =
        packageManager.queryIntentServices(Intent(RecognitionService.SERVICE_INTERFACE), 0)
            .mapNotNull { it.serviceInfo?.let { si -> ComponentName(si.packageName, si.name).flattenToString() } }

    private fun taniNiyeti() = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
        putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        putExtra(RecognizerIntent.EXTRA_LANGUAGE, SesTanima.DIL)
        putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
        putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3)
        putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
        putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, packageName)
    }

    private inner class Dinleyici : RecognitionListener {
        override fun onReadyForSpeech(params: Bundle?) = durumMetni.setText(R.string.dinliyorum)
        override fun onBeginningOfSpeech() = Unit
        override fun onRmsChanged(rmsdB: Float) = Unit
        override fun onBufferReceived(buffer: ByteArray?) = Unit
        override fun onEndOfSpeech() = durumMetni.setText(R.string.hazirlaniyor)
        override fun onEvent(eventType: Int, params: Bundle?) = Unit

        override fun onPartialResults(kismi: Bundle?) {
            kismi?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                ?.takeIf { it.isNotBlank() }?.let { araSonuc.text = it }
        }

        override fun onResults(sonuclar: Bundle?) {
            val adaylar = sonuclar?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION).orEmpty()
            val guvenler = sonuclar?.getFloatArray(SpeechRecognizer.CONFIDENCE_SCORES)
            val metin = SesTanima.enIyiSonuc(adaylar, guvenler)
            if (metin == null) {
                bilgiyleBitir(SesTanima.hataMesaji(SesTanima.HATA_ESLESME_YOK))
                return
            }
            araSonuc.text = metin
            val yanit = BoruCekirdegi.isle(this@SesliKomutActivity, metin, callingPackage ?: "ses")
            bitir(yanit, metin)
        }

        override fun onError(kod: Int) {
            if (isFinishing) return
            when {
                // Cihaz üstü tanıyıcı Türkçe bilmiyor ya da hizmet hatası: ağ moduna (ayrı onayla) geç.
                dinlenenMod == TanimaModu.CIHAZ_USTU && (SesTanima.dilHatasiMi(kod) || SesTanima.baskaHizmetDenenmeli(kod)) -> {
                    cihazUstuTurkce = false
                    ilerle()
                }
                // Bu hizmet olmadı: kurulu bir sonraki tanıma hizmetini dene (AG_SES_TANIMA onayı zaten var).
                dinlenenMod == TanimaModu.AG && SesTanima.baskaHizmetDenenmeli(kod) && !agHizmetleri.isNullOrEmpty() ->
                    dinle(TanimaModu.AG)
                else -> bilgiyleBitir(
                    SesTanima.hataMesaji(kod) + "\n(Teknik bilgi: hata $kod; denenen: ${denenenler.joinToString(", ")})",
                )
            }
        }
    }

    // --- 4. Sonuç ---
    private fun bitir(yanit: Yanit, metin: String?) {
        val sonuc = Intent().putExtras(BoruCekirdegi.bundle(yanit))
        if (metin != null) sonuc.putExtra(EK_METIN, metin)
        setResult(RESULT_OK, sonuc)
        finish()
    }

    private fun bilgiyleBitir(mesaj: String) = bitir(Yanit.Bilgi(mesaj), null)

    private fun iptal() {
        setResult(RESULT_CANCELED)
        finish()
    }

    override fun onStop() {
        super.onStop()
        // Ekran görünmüyorsa mikrofon açık kalmaz.
        if (!isChangingConfigurations && !isFinishing && !androidIzniSoruluyor) iptal()
    }

    override fun onDestroy() {
        tanici?.destroy()
        tanici = null
        pencere?.setOnCancelListener(null)
        pencere?.dismiss()
        super.onDestroy()
    }

    companion object {
        const val EK_METIN = "boru.taninan_metin"
        private const val ISTEK_MIKROFON = 1
    }
}
