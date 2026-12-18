package tech.yildiz.turkos.boru;

/**
 * BoruService → BoruBulut (yalnızca internet izni olan ayrı uygulama).
 * Yalnızca tech.yildiz.turkos.permission.BORU_BULUT iznine sahip BoruService çağırabilir.
 * Çağrılar ağ isteği yapar; ana iş parçacığından çağrılmamalıdır.
 */
interface IBoruBulut {
    /** Ayarlı sunucunun adı (ör. "boru.ornek.tr"); ayarlanmamışsa null. */
    String hedef();

    /** Kullanıcının onayladığı metni sunucuya gönderir. Sonuç: "yanit" ya da "hata" (String). */
    Bundle sor(String metin);
}
