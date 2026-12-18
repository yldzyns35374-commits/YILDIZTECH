package tech.yildiz.turkos.boru.protokol

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import tech.yildiz.turkos.boru.Eylem
import tech.yildiz.turkos.boru.Yanit
import tech.yildiz.turkos.boru.goruntu.GoruntuKaynagi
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
        Yanit.Yurut(Eylem.GoruntuIncele(GoruntuKaynagi.KAMERA), "kamera"),
        Yanit.Yurut(Eylem.GoruntuIncele(GoruntuKaynagi.GALERI), "galeri"),
        Yanit.Yurut(Eylem.RehberdenAra("annemi"), "rehber"),
        Yanit.Yurut(Eylem.NumaraCevir("+905551112233"), "uluslararası"),
        Yanit.Yurut(Eylem.TakvimOku(1, 1), "takvim"),
        Yanit.Yurut(Eylem.Fener(true), "fener"),
        Yanit.Yurut(Eylem.Fener(false), "fener kapat"),
        Yanit.Yurut(Eylem.AramaBaslat("05551112233", "Annem"), "arama başlat"),
        Yanit.Yurut(Eylem.AramaBaslat("112"), "arama başlat adsız"),
        Yanit.Yurut(Eylem.RehberdenAra("anneme", "Geliyorum"), "rehber mesaj"),
        Yanit.Yurut(Eylem.MesajTaslagi("05551112233", ""), "mesaj"),
    )

    @Test
    fun mesajNumarasiVeUzunlukDenetlenir() {
        val m = Protokol.kodla(Yanit.Yurut(Eylem.MesajTaslagi("112", "x"), "x")).toMutableMap()
        assertNull(Protokol.coz(m.toMutableMap().also { it["numara"] = "*21#" }))
        assertNull(Protokol.coz(m.toMutableMap().also { it["mesaj_metni"] = "x".repeat(301) }))
        assertNull(Protokol.coz(m.toMutableMap().also { it.remove("mesaj_metni") }))
        val a = Protokol.kodla(Yanit.Yurut(Eylem.AramaBaslat("112"), "x")).toMutableMap()
        assertNull(Protokol.coz(a.toMutableMap().also { it["numara"] = "*#06#" }))
    }

    @Test
    fun takvimAraligiSinirli() {
        val m = Protokol.kodla(Yanit.Yurut(Eylem.TakvimOku(0, 7), "x")).toMutableMap()
        for ((alan, deger) in listOf("gun_sayisi" to "8", "gun_sayisi" to "0", "ilk_gun" to "7", "ilk_gun" to "-1", "ilk_gun" to "x")) {
            assertNull("$alan=$deger", Protokol.coz(m.toMutableMap().also { it[alan] = deger }))
        }
    }

    @Test
    fun rehberAdiSinirliVeArtiYalnizcaBasta() {
        val m = Protokol.kodla(Yanit.Yurut(Eylem.RehberdenAra("x"), "x")).toMutableMap()
        m["ad"] = "a".repeat(61)
        assertNull(Protokol.coz(m))
        val n = Protokol.kodla(Yanit.Yurut(Eylem.NumaraCevir("112"), "x")).toMutableMap()
        n["numara"] = "0555+123"
        assertNull(Protokol.coz(n))
    }

    @Test
    fun bilinmeyenGoruntuKaynagiReddedilir() {
        val m = Protokol.kodla(Yanit.Yurut(Eylem.GoruntuIncele(GoruntuKaynagi.KAMERA), "x")).toMutableMap()
        m["kaynak"] = "ekran"
        assertNull(Protokol.coz(m))
    }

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

    @Test
    fun bulutOnizlemesiGidisDonusVeDogrulama() {
        val y = tech.yildiz.turkos.boru.Yanit.BulutOnizleme("0123456789abcdef0123456789abcdef", "Kuantum nedir", "Sorayım mı?")
        assertEquals(y, Protokol.coz(Protokol.kodla(y)))
        val m = Protokol.kodla(y)
        for (bozuk in listOf(
            m + ("kimlik" to "../../etc"), m + ("kimlik" to "0123"), m + ("gonderilecek" to ""),
            m + ("gonderilecek" to "x".repeat(501)), m - "kimlik",
        )) {
            assertEquals(null, Protokol.coz(bozuk))
        }
    }
}
