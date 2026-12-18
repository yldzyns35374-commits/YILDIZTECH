package tech.yildiz.turkos.bulut

import android.app.Activity
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import java.util.concurrent.Executors

/** Sunucu adresi ve kimlik bilgileri. Şifre ekranda gösterilmez, geri okunmaz. */
class AyarActivity : Activity() {
    private val arkaPlan = Executors.newSingleThreadExecutor()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.ayar)
        val ayar = BulutAyarlari(this)
        val adres = findViewById<EditText>(R.id.adres)
        val kullanici = findViewById<EditText>(R.id.kullanici)
        val sifre = findViewById<EditText>(R.id.sifre)
        val durum = findViewById<TextView>(R.id.durum)
        adres.setText(ayar.adres.orEmpty())
        kullanici.setText(ayar.kullanici.orEmpty())

        findViewById<Button>(R.id.kaydet).setOnClickListener {
            val yeniSifre = sifre.text.toString().ifEmpty { ayar.sifre.orEmpty() }
            durum.setText(
                when (ayar.kaydet(adres.text.toString(), kullanici.text.toString(), yeniSifre)) {
                    BulutAyarlari.KayitSonucu.TAMAM -> R.string.kaydedildi
                    BulutAyarlari.KayitSonucu.ADRES_GECERSIZ -> R.string.adres_gecersiz
                    BulutAyarlari.KayitSonucu.GUVENLI_DEPO_YOK -> R.string.guvenli_depo_yok
                },
            )
            sifre.text.clear()
        }
        findViewById<Button>(R.id.dene).setOnClickListener {
            val istemci = ayar.istemci() ?: return@setOnClickListener durum.setText(R.string.adres_gecersiz)
            durum.setText(R.string.deneniyor)
            arkaPlan.execute {
                val sonuc = istemci.sor("merhaba")
                runOnUiThread {
                    durum.text = when (sonuc) {
                        is BulutSonucu.Yanit -> "✓ ${sonuc.metin}"
                        is BulutSonucu.Hata -> "✗ ${sonuc.mesaj}"
                    }
                }
            }
        }
        findViewById<Button>(R.id.sil).setOnClickListener {
            ayar.sil()
            adres.text.clear()
            kullanici.text.clear()
            durum.setText(R.string.silindi)
        }
    }

    override fun onDestroy() {
        arkaPlan.shutdownNow()
        super.onDestroy()
    }
}
