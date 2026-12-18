package tech.yildiz.turkos.boru.model

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.Komut
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.komut.Uygulama

class AracSozlesmesiTest {
    private val uygulamalar = listOf(Uygulama("Kamera", "com.android.camera2"), Uygulama("WhatsApp", "com.whatsapp"))

    private fun coz(json: String) = AracSozlesmesi.coz(json, uygulamalar)

    @Test
    fun gecerliAraclar() {
        assertEquals(Komut.UygulamaAc(uygulamalar[1]), coz("""{"arac":"uygulama_ac","parametreler":{"ad":"WhatsApp"}}"""))
        assertEquals(Komut.AyarAc(Ayar.WIFI), coz("""{"arac":"ayar_ac","parametreler":{"ayar":"WIFI"}}"""))
        assertEquals(Komut.AlarmKur(6, 45), coz("""{"arac":"alarm_kur","parametreler":{"saat":6,"dakika":45}}"""))
        assertEquals(Komut.ZamanlayiciKur(90), coz("""{"arac":"zamanlayici_kur","parametreler":{"saniye":90}}"""))
        assertEquals(Komut.NumaraCevir("112"), coz("""{"arac":"numara_cevir","parametreler":{"numara":"112"}}"""))
        assertEquals(Komut.Medya(MedyaIslem.SESSIZ), coz("""{"arac":"medya","parametreler":{"islem":"SESSIZ"}}"""))
        assertEquals(Komut.SaatSoyle, coz("""{"arac":"saat_soyle","parametreler":{}}"""))
        assertEquals(Komut.KisiselVeri("rehber"), coz("""{"arac":"kisisel_veri","parametreler":{"ne":"rehber"}}"""))
    }

    @Test
    fun modelPaketAdiVeremez() {
        // Kurulu olmayan uygulama/paket adı: yalnızca "bulunamadı", asla doğrudan başlatma
        val k = coz("""{"arac":"uygulama_ac","parametreler":{"ad":"com.kotu.uygulama"}}""")
        assertTrue(k.toString(), k is Komut.UygulamaBulunamadi)
        // Ek parametreyle paket dayatma reddedilir
        assertEquals(
            Komut.Anlasilmadi,
            coz("""{"arac":"uygulama_ac","parametreler":{"ad":"Kamera","paket":"com.kotu"}}"""),
        )
    }

    @Test
    fun gecersizCiktilarAnlasilmadiOlur() {
        val gecersiz = listOf(
            null, "", "kamerayı açıyorum", // serbest metin
            """Tamam: {"arac":"saat_soyle","parametreler":{}}""", // JSON etrafında metin
            """{"arac":"dosya_sil","parametreler":{}}""", // izin listesinde yok
            """{"arac":"saat_soyle"}""", // parametreler eksik
            """{"arac":"saat_soyle","parametreler":{},"neden":"x"}""", // fazla anahtar
            """{"arac":"alarm_kur","parametreler":{"saat":24,"dakika":0}}""",
            """{"arac":"alarm_kur","parametreler":{"saat":"7","dakika":0}}""", // tür yanlış
            """{"arac":"alarm_kur","parametreler":{"saat":7}}""",
            """{"arac":"zamanlayici_kur","parametreler":{"saniye":0}}""",
            """{"arac":"zamanlayici_kur","parametreler":{"saniye":86401}}""",
            """{"arac":"numara_cevir","parametreler":{"numara":"*21*5551234#"}}""", // USSD/yönlendirme kodu
            """{"arac":"numara_cevir","parametreler":{"numara":"12"}}""",
            """{"arac":"ayar_ac","parametreler":{"ayar":"GELISTIRICI"}}""",
            """{"arac":"medya","parametreler":{"islem":"sessiz"}}""",
            """{"arac":"kisisel_veri","parametreler":{"ne":"şifreler"}}""",
            """{"arac":"uygulama_ac","parametreler":{"ad":""}}""",
            """{"arac":"anlamadim","parametreler":{}}""",
        )
        for (g in gecersiz) assertEquals("reddedilmeliydi: $g", Komut.Anlasilmadi, AracSozlesmesi.coz(g, uygulamalar))
    }

    @Test
    fun semaTumAraclariVeKisitlariListeler() {
        val sema = AracSozlesmesi.semaMetni()
        for (ad in listOf("uygulama_ac", "ayar_ac", "alarm_kur", "zamanlayici_kur", "numara_cevir", "medya", "kisisel_veri", "anlamadim")) {
            assertTrue(ad, sema.contains("- $ad("))
        }
        assertTrue(sema, sema.contains("saat: tam sayı (0..23)"))
        assertTrue(sema, sema.contains("WIFI"))
    }
}
