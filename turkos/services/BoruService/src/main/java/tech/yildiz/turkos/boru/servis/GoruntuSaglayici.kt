package tech.yildiz.turkos.boru.servis

import android.content.ContentProvider
import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.net.Uri
import android.os.ParcelFileDescriptor
import java.io.File
import java.io.FileNotFoundException

/**
 * Kamera uygulamasının fotoğrafı yazacağı TEK dosya. Dışa açık değildir; kamera uygulaması
 * yalnızca o çekim için verilen geçici URI iznini kullanabilir. Dosya inceleme biter bitmez silinir.
 * (androidx FileProvider kullanılmaz: TÜRKOS uygulamaları androidx içermez.)
 */
class GoruntuSaglayici : ContentProvider() {
    override fun onCreate() = true

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        // Yalnızca tek, sabit yol: yol geçişi ("../") ya da başka dosya mümkün değil
        if (uri.authority != YETKI || uri.path != "/$DOSYA_ADI") throw FileNotFoundException(uri.toString())
        val f = dosya(context ?: throw FileNotFoundException())
        f.parentFile?.mkdirs()
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.parseMode(mode))
    }

    override fun getType(uri: Uri) = "image/jpeg"
    override fun query(uri: Uri, p: Array<out String>?, s: String?, a: Array<out String>?, o: String?): Cursor? = null
    override fun insert(uri: Uri, values: ContentValues?): Uri? = null
    override fun delete(uri: Uri, s: String?, a: Array<out String>?) = 0
    override fun update(uri: Uri, v: ContentValues?, s: String?, a: Array<out String>?) = 0

    companion object {
        const val YETKI = "tech.yildiz.turkos.boru.goruntu"
        private const val DOSYA_ADI = "son.jpg"
        val URI: Uri = Uri.parse("content://$YETKI/$DOSYA_ADI")

        fun dosya(c: Context) = File(File(c.cacheDir, "goruntu"), DOSYA_ADI)
        fun temizle(c: Context) {
            dosya(c).delete()
        }
    }
}
