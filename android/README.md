# BÖRÜ Android (APK)

BÖRÜ'yü Termux olmadan, tek bir uygulama olarak çalıştırır. APK, Python
çekirdeğini ([Chaquopy](https://chaquo.com/chaquopy/)) ve `server/` kodunu
içinde taşır. Uygulama açılınca BÖRÜ'nün web sunucusu telefonda yalnızca
`127.0.0.1` üzerinde başlar ve ekranda mevcut web arayüzü görünür.

## Nasıl çalışır

| Konu | Ayrıntı |
|---|---|
| İnternetsiz | Kurallar, sinir ağı ve hafıza telefonda çalışır |
| Bulut | Menü → **Bulut anahtarı (Groq)**. Anahtar yalnızca telefonda saklanır |
| Cihazlar | Menü → **Cihazlar ve eşleştirme**: kod üret, cihazları listele/iptal et. Uzak cihazlar sunucu modu (Tailscale) gelince bağlanabilir |
| Hafıza | `database/` uygulamanın özel klasöründedir; güncellemede korunur |
| Güvenlik | Yerel sunucu her kurulumda rastgele şifre kullanır, diğer uygulamalar erişemez |
| Ses | 🎤 düğmesi Android'in konuşma tanıma ekranını açar (Türkçe) |
| Gereksinim | Android 8.0+, 64 bit cihaz (arm64) |

Bilinen sınırlar:
- `pil`, `fener`, `konum` gibi Termux API komutları uygulamada çalışmaz
  (BÖRÜ "Termux API kurulu değil" der).
- APK'ya kişisel veri konmaz (hafıza, profil). Hafızanı taşımak için
  `hafıza dışa aktar` / `öğret:` komutlarını kullan.

## Derleme

Gerekenler: JDK 17+, Android SDK (platform 35, build-tools 35), Python 3.13
(Chaquopy paketleri kurmak için kullanır).

```bash
cd android
echo "sdk.dir=$ANDROID_HOME" > local.properties
./gradlew assembleRelease
# çıktı: app/build/outputs/apk/release/app-release.apk
```

Sürüm `pyproject.toml`'dan okunur (0.10.0 → versionCode 1000). Yeni bir APK'nın
eskisinin üzerine kurulabilmesi için **sürümü artır**.

## İmza anahtarı (önemli)

`boru-release.jks` ve `keystore.properties` APK'yı imzalar. Bunlar depoya
girmez (`.gitignore`). **Güvenli bir yere yedekle:** anahtar kaybolursa
yeni APK eskisinin üzerine kurulamaz; uygulamayı silip yeniden kurmak gerekir
ve telefondaki hafıza silinir. Anahtar yoksa derleme debug anahtarıyla imzalanır.
