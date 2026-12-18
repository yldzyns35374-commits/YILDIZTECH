package tech.yildiz.turkos.bulut

import java.io.BufferedInputStream
import java.io.ByteArrayOutputStream
import java.net.InetAddress
import java.net.ServerSocket
import java.net.SocketException
import kotlin.concurrent.thread

/**
 * Testler için en küçük HTTP/1.1 sunucusu (android.jar'da com.sun.net.httpserver yok).
 * Her bağlantıda tek istek okur, [yanitla] ile yanıt verir, bağlantıyı kapatır.
 */
class MiniSunucu(private val yanitla: (govde: String, basliklar: Map<String, String>) -> Triple<Int, Map<String, String>, String>) {
    private val soket = ServerSocket(0, 10, InetAddress.getByName("127.0.0.1"))
    val port: Int get() = soket.localPort

    init {
        thread(isDaemon = true) {
            while (!soket.isClosed) {
                val b = try {
                    soket.accept()
                } catch (e: SocketException) {
                    break
                }
                b.use { baglanti ->
                    val giris = BufferedInputStream(baglanti.getInputStream())
                    val basliklar = mutableMapOf<String, String>()
                    var satir = satirOku(giris) // istek satırı
                    while (true) {
                        satir = satirOku(giris)
                        if (satir.isEmpty()) break
                        val i = satir.indexOf(':')
                        if (i > 0) basliklar[satir.substring(0, i).trim().lowercase()] = satir.substring(i + 1).trim()
                    }
                    val uzunluk = basliklar["content-length"]?.toIntOrNull() ?: 0
                    val govde = String(giris.readNBytes(uzunluk), Charsets.UTF_8)
                    val (kod, ekBasliklar, yanit) = yanitla(govde, basliklar)
                    val bayt = yanit.toByteArray(Charsets.UTF_8)
                    val cikis = baglanti.getOutputStream()
                    val bas = StringBuilder("HTTP/1.1 $kod X\r\nContent-Length: ${bayt.size}\r\nConnection: close\r\n")
                    ekBasliklar.forEach { (k, v) -> bas.append("$k: $v\r\n") }
                    bas.append("\r\n")
                    try {
                        cikis.write(bas.toString().toByteArray(Charsets.UTF_8))
                        cikis.write(bayt)
                        cikis.flush()
                    } catch (e: SocketException) {
                        // istemci zaman aşımıyla kapattı
                    }
                }
            }
        }
    }

    private fun satirOku(g: BufferedInputStream): String {
        val b = ByteArrayOutputStream()
        while (true) {
            val c = g.read()
            if (c == -1 || c == '\n'.code) break
            if (c != '\r'.code) b.write(c)
        }
        return b.toString(Charsets.UTF_8.name())
    }

    fun kapat() = soket.close()
}
