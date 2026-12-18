package tech.yildiz.turkos.boru.model

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import kotlin.random.Random

class KisitliJsonTest {
    @Test
    fun gecerliNesne() {
        val n = KisitliJson.nesne(""" { "a": "b\"c\u00e7", "s": -42, "t": true, "y": null, "i": {"x": 0} } """)!!
        assertEquals("b\"cç", n["a"])
        assertEquals(-42L, n["s"])
        assertEquals(true, n["t"])
        assertNull(n["y"])
        assertEquals(mapOf("x" to 0L), n["i"])
    }

    @Test
    fun reddedilenler() {
        val gecersiz = listOf(
            "", "[]", "\"dize\"", "{", "{}x", "{} {}", "{\"a\":1,}", "{\"a\" 1}", "{a:1}", "{'a':1}",
            "{\"a\":1,\"a\":2}", // yinelenen anahtar
            "{\"a\":1.5}", "{\"a\":1e3}", "{\"a\":012}", "{\"a\":-}", "{\"a\":1234567890123456789}",
            "{\"a\":[1]}", "{\"a\":tru}", "{\"a\":\"\\x\"}", "{\"a\":\"\\u12\"}", "{\"a\":\"satır\nsonu\"}",
            "{\"a\":{\"b\":{\"c\":{\"d\":{}}}}}", // derinlik 5
            "{\"a\":\"" + "x".repeat(KisitliJson.AZAMI_UZUNLUK) + "\"}",
        )
        for (g in gecersiz) assertNull("kabul edilmemeliydi: ${g.take(60)}", KisitliJson.nesne(g))
    }

    @Test
    fun derinlikSinirindaKabul() {
        assertEquals(1, KisitliJson.nesne("{\"a\":{\"b\":{\"c\":{}}}}")!!.size)
    }

    @Test
    fun rastgeleGirdideAslaIstisnaYok() {
        val r = Random(20261218)
        val harfler = "{}[]\":,\\/ntfrue0123456789-.eE ağ\u0000\n"
        repeat(20_000) {
            val s = String(CharArray(r.nextInt(0, 60)) { harfler[r.nextInt(harfler.length)] })
            KisitliJson.nesne(s) // istisna fırlatmamalı
        }
    }
}
