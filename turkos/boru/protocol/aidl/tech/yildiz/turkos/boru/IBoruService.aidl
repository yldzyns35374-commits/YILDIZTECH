// BÖRÜ sistem servisi arayüzü (TÜRKOS V2).
//
// Güvenlik:
//  - Servise bağlanmak tech.yildiz.turkos.permission.BORU iznini gerektirir
//    (protectionLevel="signature": yalnızca TÜRKOS anahtarıyla imzalı uygulamalar).
//  - Arayüzde izin VERME yöntemi bilerek YOKTUR. Hassas yetki onayı yalnızca
//    BoruService'in kendi IzinOnayActivity ekranında, kullanıcının dokunuşuyla alınır.
//  - Servis eylemi YÜRÜTMEZ; önerir. Ön plandaki istemci yürütür.
package tech.yildiz.turkos.boru;

interface IBoruService {
    /** Protokol sürümü; istemci uyumsuzsa bağlanmaz. Bkz. Protokol.SURUM. */
    int protokolSurumu();

    /**
     * Türkçe metni işler. Dönen Bundle, Protokol.kodla() ile üretilmiş
     * düz String anahtar/değer çiftleridir; Protokol.coz() ile okunur.
     */
    Bundle isle(String metin);

    /** Son denetim kayıtları, en yeni sonda. Her satır: "zamanMs|yetki|sonuç|neden". */
    List<String> denetimKaydi(int sinir);
}
