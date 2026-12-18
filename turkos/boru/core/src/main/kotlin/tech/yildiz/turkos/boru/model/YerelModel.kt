package tech.yildiz.turkos.boru.model

/**
 * Cihaz üstü dil modeli arayüzü (V3). Kural çözümleyicinin anlamadığı cümlelerde çağrılır.
 *
 * Uygulama, [AracSozlesmesi] şemasına uyan tek bir JSON nesnesi döndürmelidir. Model ağ
 * erişimi olmadan, cihazda çalışmalıdır. Modelin çıktısı her zaman doğrulanır ve izin
 * kapısından geçer; bu arayüz hiçbir yetki vermez.
 *
 * Şu an gerçek bir model YOKTUR: varsayılan [ModelYok]'tur. Çıkarım altyapısı (llama.cpp /
 * ONNX Runtime) referans cihazda ölçülerek seçilecek (bkz. docs/04 §4.4).
 */
fun interface YerelModel {
    /** @return model çıktısı (JSON metni) ya da model yoksa/başarısızsa null. */
    fun aracSec(kullaniciMetni: String, araclar: String): String?
}

/** Model kurulu değil: her zaman null döner, BÖRÜ yalnızca kural çözümleyiciyle çalışır. */
object ModelYok : YerelModel {
    override fun aracSec(kullaniciMetni: String, araclar: String): String? = null
}
