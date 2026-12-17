package tech.yildiz.turkos.launcher.boru

import android.content.Context
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * BÖRÜ'nün sesli yanıtı (Android TextToSpeech, tr-TR).
 * Cihazda Türkçe ses yoksa sessizce devre dışı kalır; [kullanilabilir] false olur.
 */
class Seslendirici(context: Context) : TextToSpeech.OnInitListener {
    private val tts = TextToSpeech(context.applicationContext, this)

    @Volatile var kullanilabilir = false
        private set

    override fun onInit(durum: Int) {
        if (durum != TextToSpeech.SUCCESS) return
        val sonuc = tts.setLanguage(Locale.forLanguageTag("tr-TR"))
        kullanilabilir = sonuc != TextToSpeech.LANG_MISSING_DATA && sonuc != TextToSpeech.LANG_NOT_SUPPORTED
    }

    fun konus(metin: String) {
        if (kullanilabilir) tts.speak(metin, TextToSpeech.QUEUE_FLUSH, null, "boru")
    }

    fun sus() {
        tts.stop()
    }

    fun kapat() {
        tts.shutdown()
    }
}
