package tech.yildiz.turkos.boru.hafiza

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.util.Base64
import javax.crypto.Cipher

class HafizaTest {
    @get:Rule val klasor = TemporaryFolder()

    private companion object {
        // Yazılım RSA anahtarı; cihazda bunun yerine Keystore anahtarı kullanılır.
        val ANAHTAR: KeyPair = KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair()
        val BASKA: KeyPair = KeyPairGenerator.getInstance("RSA").apply { initialize(2048) }.generateKeyPair()
    }

    private fun cozucu(kp: KeyPair): (ByteArray) -> ByteArray = { sarili ->
        Cipher.getInstance(HibritSifre.RSA_DONUSUMU).run {
            init(Cipher.DECRYPT_MODE, kp.private, HibritSifre.OAEP)
            doFinal(sarili)
        }
    }

    @Test
    fun genelHafizaDosyadaKalirVeKacislanir() {
        val dosya = klasor.newFile("genel.txt")
        DosyaGenelHafiza(dosya).apply {
            ekle(HafizaKaydi(1, "Annemin doğum günü 5 Mayıs"))
            ekle(HafizaKaydi(2, "sekme\tve\nsatır \\ ters"))
        }
        val yeniden = DosyaGenelHafiza(dosya).hepsi()
        assertEquals(listOf("Annemin doğum günü 5 Mayıs", "sekme\tve\nsatır \\ ters"), yeniden.map { it.metin })
        assertEquals(2, dosya.readLines().size)
    }

    @Test
    fun unutEkToleransliEslesir() {
        val h = BellekGenelHafiza().apply {
            ekle(HafizaKaydi(1, "süt al"))
            ekle(HafizaKaydi(2, "Ali'nin numarası 0555"))
            ekle(HafizaKaydi(3, "sütlaç tarifi"))
        }
        assertEquals(1, h.unut("sütü")) // "süt" eşleşir, "sütlaç" eşleşmez
        assertEquals(listOf("Ali'nin numarası 0555", "sütlaç tarifi"), h.hepsi().map { it.metin })
        assertEquals(0, h.unut("Veli"))
        assertEquals(1, h.unut("alinin numarasi"))
    }

    @Test
    fun hibritSifreGidisDonus() {
        val kayit = HafizaKaydi(1734500000000, "Banka PIN'im değil, sadece ipucu: kedinin adı")
        val sifreli = HibritSifre.sifrele(HibritSifre.duzMetin(kayit), ANAHTAR.public)
        assertEquals(HibritSifre.SURUM, sifreli[0])
        assertFalse("düz metin şifreli veride görünmemeli", String(sifreli, Charsets.ISO_8859_1).contains("kedinin"))
        val duz = HibritSifre.coz(sifreli, cozucu(ANAHTAR))!!
        assertEquals(kayit, HibritSifre.kayit(duz))
        // Her şifreleme farklı (rastgele AES anahtarı ve IV)
        assertNotEquals(
            Base64.getEncoder().encodeToString(sifreli),
            Base64.getEncoder().encodeToString(HibritSifre.sifrele(HibritSifre.duzMetin(kayit), ANAHTAR.public)),
        )
    }

    @Test
    fun yanlisAnahtarVeOynanmisVeriCozulemez() {
        val sifreli = HibritSifre.sifrele("gizli".toByteArray(), ANAHTAR.public)
        assertNull(HibritSifre.coz(sifreli, cozucu(BASKA)))
        for (i in listOf(3, sifreli.size / 2, sifreli.size - 1)) {
            val oynanmis = sifreli.copyOf().also { it[i] = (it[i].toInt() xor 1).toByte() }
            assertNull("bayt $i değişince çözülmemeli", HibritSifre.coz(oynanmis, cozucu(ANAHTAR)))
        }
        assertNull(HibritSifre.coz(byteArrayOf(), cozucu(ANAHTAR)))
        assertNull(HibritSifre.coz(byteArrayOf(2, 0, 1), cozucu(ANAHTAR)))
        assertNull(HibritSifre.coz(sifreli.copyOf(20), cozucu(ANAHTAR)))
    }

    @Test
    fun ozelDepoYalnizcaAcikAnahtarlaYazar() {
        val dosya = klasor.newFile("ozel.txt")
        val depo = OzelHafizaDeposu(dosya, { ANAHTAR.public })
        assertTrue(depo.ekle(HafizaKaydi(1, "hastane randevum salı")))
        assertTrue(depo.ekle(HafizaKaydi(2, "ikinci")))
        assertEquals(2, depo.sayi())
        assertFalse("dosyada düz metin olmamalı", dosya.readText().contains("hastane"))
        // Çözme yalnızca özel anahtarla (cihazda: kimlik doğrulamadan sonra Keystore)
        val cozulen = depo.sifreliKayitlar().map { HibritSifre.kayit(HibritSifre.coz(it, cozucu(ANAHTAR))!!)!!.metin }
        assertEquals(listOf("hastane randevum salı", "ikinci"), cozulen)
        assertTrue(depo.sil(0))
        assertEquals(1, depo.sayi())
    }

    @Test
    fun anahtarYoksaOzelKayitYazilmaz() {
        val dosya = klasor.newFile("ozel2.txt")
        val depo = OzelHafizaDeposu(dosya, { null })
        assertFalse(depo.ekle(HafizaKaydi(1, "x")))
        assertEquals(0, depo.sayi())
        assertArrayEquals(ByteArray(0), dosya.readBytes())
    }
}
