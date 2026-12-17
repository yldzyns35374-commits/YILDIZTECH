# TÜRKOS — Yerli Yapay Zekâ İşletim Sistemi

AOSP tabanlı, Türkçe öncelikli, BÖRÜ AI merkezli bir işletim sistemi. Proje aşamalı ilerler:
önce sağlam bir temel, sonra V1'den V5'e.

> **Şu anki durum: V0 (temel).** Mimari belgeler, TÜRKOS Launcher prototipi ve AOSP ürün
> tanımı var. Henüz bir sistem imajı **derlenmedi**. Ayrıntı: [DURUM.md](DURUM.md)

## Belgeler

1. [Teknik mimari](docs/01-teknik-mimari.md)
2. [Klasör yapısı](docs/02-klasor-yapisi.md)
3. [AOSP geliştirme ortamı](docs/03-aosp-gelistirme-ortami.md)
4. [BÖRÜ AI entegrasyon mimarisi](docs/04-boru-entegrasyon-mimarisi.md)
5. [Test ve güvenlik planı](docs/05-test-ve-guvenlik-plani.md)
6. [Sürüm yol haritası](docs/06-yol-haritasi.md)

## İlk prototip: TÜRKOS Launcher

Ana ekran uygulaması. Uygulama ızgarası, saat ve BÖRÜ komut çubuğu içerir.

| Yazdığın | BÖRÜ'nün yaptığı |
|---|---|
| `kamerayı aç`, `WhatsApp'ı başlat`, `hesap makinesini çalıştır` | Uygulamayı açar |
| `wifi ayarları`, `bluetooth`, `parlaklık`, `pil`, `konum`, `ayarlar` | İlgili ayar ekranını açar |
| `saat kaç`, `bugün ayın kaçı` | Söyler |
| `beni dinle`, `rehberimi göster` | **İzin ister.** Onay vermezsen hiçbir şey yapmaz |
| `whatsapp'ı kapat` | Neden yapamadığını açıklar (Android kısıtı; V4'te) |

```bash
cd turkos/apps/TurkosLauncher
./gradlew testDebugUnitTest assembleDebug
adb install -r build/outputs/apk/debug/*.apk
```

Herhangi bir Android 10+ cihazda/emülatörde çalışır; HOME seçiminde "TÜRKOS"u seçin.
