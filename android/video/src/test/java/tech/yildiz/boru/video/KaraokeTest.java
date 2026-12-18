package tech.yildiz.boru.video;

import static org.junit.Assert.*;

import org.junit.Test;

public class KaraokeTest {
    @Test
    public void tahminHarfSayisiylaOrantili() {
        long[] z = Karaoke.tahmin("ab abcd", 1000, 1600);
        assertArrayEquals(new long[]{1000, 1200, 1200, 1600}, z);
        assertEquals(0, Karaoke.tahmin("  ", 0, 100).length);
    }

    @Test
    public void etkinKelime() {
        long[] z = {100, 300, 500, 700, 900, 1000};
        assertEquals(-1, Karaoke.etkin(z, 50));
        assertEquals(0, Karaoke.etkin(z, 100));
        assertEquals(0, Karaoke.etkin(z, 400));   // sessizlikte önceki kalır
        assertEquals(1, Karaoke.etkin(z, 650));
        assertEquals(2, Karaoke.etkin(z, 5000));
    }

    @Test
    public void kayitliZamanlarKelimeSayisinaUymazsaTahmin() {
        long[] kayitli = {0, 100, 200, 300};
        assertSame(kayitli, Karaoke.zamanlar("iki kelime", kayitli, 0, 1000));
        // metin düzenlendi: üç kelime oldu
        long[] z = Karaoke.zamanlar("artık üç kelime", kayitli, 0, 1500);
        assertEquals(6, z.length);
        assertEquals(1500, z[5]);
        assertEquals(2, Karaoke.zamanlar("a b", null, 0, 10).length / 2 * 1 + 0);
    }

    @Test
    public void turlerVeRenk() {
        assertTrue(Karaoke.gecerli("vurgu") && Karaoke.gecerli("dolum") && Karaoke.gecerli("kelime"));
        assertFalse(Karaoke.gecerli("yok") || Karaoke.gecerli("x") || Karaoke.gecerli(null));
        assertEquals(Karaoke.TURLER.length, Karaoke.ADLAR.length);
        assertEquals(0xFFFFD60A, Karaoke.vurguRengi(0xFFFFFFFF));
        assertEquals(0xFF3EE06A, Karaoke.vurguRengi(0xFFFFD400));
    }
}
