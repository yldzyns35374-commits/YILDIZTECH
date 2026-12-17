# BoruService SELinux politikası — TASLAK

**Durum: derlenmedi, etkin değil.** `turkos.mk` içindeki `PRODUCT_PRIVATE_SEPOLICY_DIRS`
satırı yorum halindedir.

Amaç: BoruService, platform anahtarıyla imzalı olduğu için varsayılan olarak geniş yetkili
`platform_app` alanına düşer. Bu taslak onu daha dar bir `boru_app` alanına alır.
V2'de BoruService'in yaptıkları sıradan bir uygulamanınkilerle sınırlıdır (bağlı servis,
mikrofon, kendi verisi), bu yüzden alan `untrusted_app` benzeri tutulmuştur.

Etkinleştirme adımları (AOSP ağacında):
1. Satırı aç, `m selinux_policy` ile derle.
2. Cuttlefish'te `adb shell ps -Z | grep boru` → `u:r:boru_app:s0` görülmeli.
3. `adb logcat | grep avc` ile reddedilen erişimleri topla; kural eklemeden önce
   her birinin gerçekten gerekli olduğunu doğrula. `permissive` alan kullanılmaz.
