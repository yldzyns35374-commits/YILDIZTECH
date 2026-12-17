package tech.yildiz.turkos.boru.protokol

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.guvenlik.Yetki
import tech.yildiz.turkos.boru.komut.Ayar
import tech.yildiz.turkos.boru.komut.MedyaIslem
import tech.yildiz.turkos.boru.komut.Uygulama

class ProtokolTest {
    private val ornekler = listOf(
        Yanit.Bilgi("Saat 09:05."),
        Yanit.OnayGerekli(Yetki.KISISEL_VERI, "İzin?"),
        Yanit.Yurut(Eylem.UygulamaBaslat(Uygulama("Kamera", "com.android.camera2")), "açılıyor"),
        Yanit.Yurut(Eylem.AyarEkraniAc(Ayar.WIFI), "wifi"),
        Yanit.Yurut(Eylem.AlarmKur(7, 30), "alarm"),
        Yanit.Yurut(Eylem.ZamanlayiciKur(300), "zamanlayıcı"),
        Yanit.Yurut(Eylem.NumaraCevir("112"), "arama"),
        Yanit.Yurut(Eylem.SesliDinlemeBaslat, "dinle"),
        Yanit.Yurut(Eylem.MedyaKontrol(MedyaIslem.SES_AZALT), "medya"),
    )

    @Test
    fun herYanitGidipDonebilir() {
        ornekler.forEach { assertEquals(it, Protokol.coz(Protokol.kodla(it))) }
    }

    private fun bozuk(degisiklik: MutableMap<String, String>.() -> Unit, temel: Yanit = ornekler[2]) =
        Protokol.coz(Protokol.kodla(temel).toMutableMap().apply(degisiklik))

    @Test
    fun bozukYanitlarReddedilir() {
        assertNull(bozuk({ this["surum"] = "99" }))
        assertNull(bozuk({ remove("mesaj") }))
        assertNull(bozuk({ this["tur"] = "sil" }))
        assertNull(bozuk({ this["eylem"] = "kabuk" }))
        assertNull(bozuk({ this["paket"] = "../../etc" }))
        assertNull(bozuk({ this["yetki"] = "KOK" }, ornekler[1]))
        assertNull(bozuk({ this["ayar"] = "GIZLI" }, ornekler[3]))
        assertNull(bozuk({ this["saat"] = "24" }, ornekler[4]))
        assertNull(bozuk({ this["saniye"] = "0" }, ornekler[5]))
        assertNull(bozuk({ this["islem"] = "KAPAT" }, ornekler[8]))
        assertNull(Protokol.coz(emptyMap()))
    }

    @Test
    fun aramaNumarasinaOzelKodSizamaz() {
        // *#06# gibi MMI/USSD kodları tel: URI'sine giremez
        assertNull(bozuk({ this["numara"] = "*#06#" }, ornekler[6]))
        assertNull(bozuk({ this["numara"] = "112;rm" }, ornekler[6]))
        assertNull(bozuk({ this["numara"] = "12" }, ornekler[6]))
    }
}
