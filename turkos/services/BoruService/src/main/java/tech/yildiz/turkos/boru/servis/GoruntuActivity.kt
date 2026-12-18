package tech.yildiz.turkos.boru.servis

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.os.Build
import android.os.Bundle
import android.provider.MediaStore
import android.widget.TextView
import java.io.InputStream
import java.util.concurrent.Executors
import tech.yildiz.turkos.boru.BoruAsistan
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.goruntu.Goruntu
import tech.yildiz.turkos.boru.goruntu.GoruntuAnalizi
import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi

/**
 * Kullanıcının başlattığı görüntü incelemesi. Görüntüyü BÖRÜ kendisi almaz:
 *  - KAMERA: sistemin kamera uygulaması açılır, kullanıcı çeker (BoruService'in CAMERA izni YOKTUR),
 *  - GALERİ: sistemin fotoğraf seçicisi açılır, kullanıcı TEK bir fotoğraf seçer (depolama izni YOKTUR).
 *
 * Yetki (KAMERA / DOSYA) burada YENİDEN denetlenir ve denetim kaydına yazılır. Görüntü yalnızca
 * bellekte incelenir, saklanmaz, ağa gitmez; kamera dosyası inceleme biter bitmez silinir.
 * Sonuç her zaman [Yanit.Bilgi]'dir: karekoddaki bağlantı bile açılmaz.
 */
class GoruntuActivity : Activity() {
    private val arkaPlan = Executors.newSingleThreadExecutor()
    private var kaynak: GoruntuKaynagi? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setFinishOnTouchOutside(false)
        setContentView(TextView(this).apply { setText(R.string.goruntu_bekleniyor); setPadding(48, 48, 48, 48) })
        val k = GoruntuKaynagi.kodla(intent.getStringExtra(EK_KAYNAK)) ?: return bitir(getString(R.string.goruntu_gecersiz))
        kaynak = k
        if (savedInstanceState != null) return // kamera/seçici açıkken yeniden oluşturuldu; sonuç bekleniyor
        val yetki = BoruAsistan.goruntuYetkisi(k)
        if (!BoruCekirdegi.kapi(this).kontrol(yetki, "görüntü ekranı: ${k.kod}")) {
            return bitir(getString(R.string.goruntu_izin_kapali, yetki.aciklama))
        }
        try {
            startActivityForResult(if (k == GoruntuKaynagi.KAMERA) kameraNiyeti() else seciciNiyeti(), ISTEK)
        } catch (e: ActivityNotFoundException) {
            bitir(getString(if (k == GoruntuKaynagi.KAMERA) R.string.goruntu_kamera_yok else R.string.goruntu_secici_yok))
        }
    }

    private fun kameraNiyeti(): Intent {
        GoruntuSaglayici.temizle(this)
        return Intent(MediaStore.ACTION_IMAGE_CAPTURE)
            .putExtra(MediaStore.EXTRA_OUTPUT, GoruntuSaglayici.URI)
            .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            .also { it.clipData = ClipData.newRawUri("", GoruntuSaglayici.URI) }
    }

    private fun seciciNiyeti(): Intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
        Intent(MediaStore.ACTION_PICK_IMAGES)
    } else {
        Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE)
    }

    @Deprecated("Activity sonuç API'si; androidx kullanılmıyor")
    override fun onActivityResult(istek: Int, sonuc: Int, veri: Intent?) {
        if (istek != ISTEK) return
        val k = kaynak
        if (sonuc != RESULT_OK || k == null) {
            GoruntuSaglayici.temizle(this)
            setResult(RESULT_CANCELED)
            finish()
            return
        }
        val secilen = veri?.data
        if (k == GoruntuKaynagi.GALERI && secilen == null) return bitir(getString(R.string.goruntu_okunamadi))
        val uygulama = applicationContext
        arkaPlan.execute {
            val mesaj = try {
                val g = oku {
                    if (k == GoruntuKaynagi.KAMERA) GoruntuSaglayici.dosya(uygulama).inputStream()
                    else contentResolver.openInputStream(secilen!!)
                }
                g?.let { GoruntuAnalizi.ozet(GoruntuAnalizi.analiz(it)) } ?: getString(R.string.goruntu_okunamadi)
            } catch (e: Exception) {
                getString(R.string.goruntu_okunamadi)
            } finally {
                GoruntuSaglayici.temizle(uygulama)
            }
            runOnUiThread { bitir(mesaj) }
        }
    }

    private fun bitir(mesaj: String) {
        setResult(RESULT_OK, Intent().putExtras(BoruCekirdegi.bundle(Yanit.Bilgi(mesaj))))
        finish()
    }

    override fun onDestroy() {
        if (isFinishing) GoruntuSaglayici.temizle(this)
        arkaPlan.shutdown()
        super.onDestroy()
    }

    companion object {
        const val EK_KAYNAK = "boru.goruntu_kaynagi"
        private const val ISTEK = 1
        private const val MAKS_KENAR = 1600

        /**
         * Önce yalnızca boyut okunur; çok büyük görüntü örnekleme ile küçültülür (bellek taşması
         * ve "sıkıştırma bombası" koruması). Karekod için 1600 piksel yeterlidir.
         */
        fun oku(ac: () -> InputStream?): Goruntu? {
            val sinir = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            // inJustDecodeBounds ile decodeStream her zaman null döner; boyut sinir'e yazılır
            (ac() ?: return null).use { BitmapFactory.decodeStream(it, null, sinir) }
            if (sinir.outWidth <= 0 || sinir.outHeight <= 0) return null
            var ornek = 1
            while (maxOf(sinir.outWidth, sinir.outHeight) / ornek > MAKS_KENAR) ornek *= 2
            val secenek = BitmapFactory.Options().apply { inSampleSize = ornek; inPreferredConfig = Bitmap.Config.ARGB_8888 }
            val bmp = ac()?.use { BitmapFactory.decodeStream(it, null, secenek) } ?: return null
            return try {
                if (bmp.width > Goruntu.MAKS_KENAR || bmp.height > Goruntu.MAKS_KENAR) return null
                val p = IntArray(bmp.width * bmp.height)
                bmp.getPixels(p, 0, bmp.width, 0, 0, bmp.width, bmp.height)
                Goruntu(bmp.width, bmp.height, p)
            } finally {
                bmp.recycle()
            }
        }
    }
}
