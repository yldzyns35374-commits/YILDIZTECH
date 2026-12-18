# BÖRÜ Android (APK)

BÖRÜ'yü Termux olmadan, tek bir uygulama olarak çalıştırır. APK, Python
çekirdeğini ([Chaquopy](https://chaquo.com/chaquopy/)) ve `server/` kodunu
içinde taşır. Uygulama açılınca BÖRÜ'nün web sunucusu telefonda yalnızca
`127.0.0.1` üzerinde başlar ve ekranda mevcut web arayüzü görünür.

## Nasıl çalışır

| Konu | Ayrıntı |
|---|---|
| İnternetsiz | Kurallar, sinir ağı ve hafıza telefonda çalışır |
| Bulut | ⋮ → Uygulama ayarları → **Bulut anahtarı (Groq)**. Anahtar yalnızca telefonda saklanır |
| Cihazlar | ⋮ → **Cihazlar ve eşleştirme**: kod üret, cihazları listele/iptal et |
| Sunucu modu | ⋮ → Uygulama ayarları → **Sunucu modu (Tailscale)**: telefon, eşleştirilmiş diğer cihazlarına BÖRÜ sunucusu olur (aşağıya bak) |
| Hafıza | `database/` uygulamanın özel klasöründedir; güncellemede korunur |
| Güvenlik | Yerel sunucu her kurulumda rastgele şifre kullanır, diğer uygulamalar erişemez |
| Ses | 🎤 düğmesi Android'in konuşma tanıma ekranını açar (Türkçe) |
| Gereksinim | Android 8.0+, 64 bit cihaz (arm64) |

Bilinen sınırlar:
- `pil`, `fener`, `konum` gibi Termux API komutları uygulamada çalışmaz
  (BÖRÜ "Termux API kurulu değil" der).
- APK'ya kişisel veri konmaz (hafıza, profil). Hafızanı taşımak için
  `hafıza dışa aktar` / `öğret:` komutlarını kullan.

## Sunucu modu (Tailscale)

Telefonu kendi cihazların için 7/24 BÖRÜ sunucusu yapar. Ücretsizdir; port
açmak, alan adı veya sertifika gerekmez.

1. Telefona ve diğer cihazlarına **Tailscale** kur, hepsinde aynı hesapla bağlan.
2. BÖRÜ'de sağ üstteki ⋮ → Uygulama ayarları → **Sunucu modu (Tailscale)**. Ekrandaki adresi not al
   (ör. `http://100.101.102.103:8000/c`).
3. ⋮ → **Cihazlar ve eşleştirme** → **Kod üret**.
4. Diğer cihazda adresi aç, 6 haneli kodu gir. Bitti.

Nasıl korunur:
- Sunucu **yalnızca Tailscale arayüzünün** (`tun`) adresine bağlanır: bulunduğun
  Wi‑Fi ağı ya da internet erişemez. Bağlantıyı Tailscale (WireGuard) şifreler.
  Bazı operatörlerin mobil veride verdiği `100.64.x.x` adresleri kullanılmaz.
- Python tarafında ikinci kat: yalnızca `127.0.0.1` ve Tailscale ağlarından
  (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`) gelen istek kabul edilir.
- Telefonun kendi şifresi (sahip) **uzaktan geçmez**; uzaktan yalnızca
  eşleştirilmiş cihazlar kendi token'ı ve yetkileriyle girer.
- Tailscale kapanırsa uzak erişim de kapanır; açılınca kendiliğinden geri gelir.

Çalışır kalması için:
- Kalıcı bir bildirim görünür ("BÖRÜ sunucu modu"); **Durdur** ile kapanır.
- Telefon kilitliyken de cevap vermesi için ilk açılışta **Pil ayarı** ile pil
  kısıtlamasını kaldır. vivo'da ayrıca: Ayarlar → Pil → Arka planda yüksek güç
  tüketimi → BÖRÜ'ye izin ver.
- Telefon yeniden başlarsa veya uygulama güncellenirse sunucu modu kendiliğinden açılır.

## Derleme

Gerekenler: JDK 17+, Android SDK (platform 35, build-tools 35), Python 3.13
(Chaquopy paketleri kurmak için kullanır).

```bash
cd android
echo "sdk.dir=$ANDROID_HOME" > local.properties
./gradlew assembleTamRelease
# çıktı: app/build/outputs/apk/tam/release/app-tam-release.apk (kendi telefonun: her şey açık)
./gradlew bundlePlayRelease
# çıktı: app/build/outputs/bundle/playRelease/app-play-release.aab (Google Play; bkz. docs/PLAY_YAYIN.md)
```

İki sürüm var: `tam` (sunucu modu, kendini geliştirme) ve `play` (Play kuralları gereği
kod değiştirme ve sunucu modu yok, yalnızca internet izni). Hedef SDK 36.

Sürüm `pyproject.toml`'dan okunur (0.10.0 → versionCode 1000). Yeni bir APK'nın
eskisinin üzerine kurulabilmesi için **sürümü artır**.

## İmza anahtarı (önemli)

`boru-release.jks` ve `keystore.properties` APK'yı imzalar. Bunlar depoya
girmez (`.gitignore`). **Güvenli bir yere yedekle:** anahtar kaybolursa
yeni APK eskisinin üzerine kurulamaz; uygulamayı silip yeniden kurmak gerekir
ve telefondaki hafıza silinir. Anahtar yoksa derleme debug anahtarıyla imzalanır.
