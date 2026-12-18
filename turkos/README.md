# TÜRKOS — Yerli Yapay Zekâ İşletim Sistemi

AOSP tabanlı, Türkçe öncelikli, BÖRÜ AI merkezli bir işletim sistemi. Proje aşamalı ilerler:
önce sağlam bir temel, sonra V1'den V5'e.

> **Şu anki durum: V2 kodu yazıldı.** BoruService (BÖRÜ sistem servisi), bas-konuş Türkçe
> sesli komut ve TÜRKOS Launcher derleniyor ve testleri geçiyor; **gerçek cihazda henüz
> denenmedi**. Sistem imajı **derlenmedi**. Ayrıntı: [DURUM.md](DURUM.md)

## Belgeler

1. [Teknik mimari](docs/01-teknik-mimari.md)
2. [Klasör yapısı](docs/02-klasor-yapisi.md)
3. [AOSP geliştirme ortamı](docs/03-aosp-gelistirme-ortami.md)
4. [BÖRÜ AI entegrasyon mimarisi](docs/04-boru-entegrasyon-mimarisi.md)
5. [Test ve güvenlik planı](docs/05-test-ve-guvenlik-plani.md)
6. [Sürüm yol haritası](docs/06-yol-haritasi.md)
7. [Referans cihaz: Redmi Note 12 Pro 5G](docs/07-referans-cihaz.md)

## Çalışan prototip: TÜRKOS Launcher + BoruService

İki uygulama: **BoruService** (BÖRÜ'nün beyni, izinleri ve mikrofonu) ve
**TÜRKOS Launcher** (ana ekran; BÖRÜ'ye yazı ya da sesle komut verir, eylemi yürütür).

| Söylediğin / yazdığın | BÖRÜ'nün yaptığı |
|---|---|
| `kamerayı aç`, `WhatsApp'ı başlat`, `hesap makinesini çalıştır` | Uygulamayı açar |
| `wifi ayarları`, `bluetooth`, `parlaklık`, `pil`, `konum`, `ayarlar` | İlgili ayar ekranını açar |
| `akşam 8'e alarm kur`, `beni 6 buçukta uyandır` | Saat uygulamasında alarmı kurar |
| `5 dakikalık zamanlayıcı`, `1 saat 30 dakika geri sayım` | Zamanlayıcı kurar |
| `112'yi ara`, `0555 123 45 67'yi ara` | Çeviriciyi numarayla açar; aramayı **sen** başlatırsın |
| `müziği durdur`, `sonraki şarkı`, `sesi kıs`, `sessize al` | Medya ve ses düzeyini kontrol eder |
| `saat kaç`, `bugün ayın kaçı` | Söyler (sesli sorduysan sesli) |
| 🎤 düğmesi | Bas-konuş. İlk seferde BÖRÜ ve Android izin ister |
| `rehberimi göster` | **İzin ister**; özellik V3'te |
| `whatsapp'ı kapat`, `annemi ara` | Neden yapamadığını açıklar (V3/V4) |

İzinleri görmek ve geri almak için uygulama listesindeki **BÖRÜ İzinleri**.

```bash
cd turkos
./gradlew test assembleDebug
adb install -r services/BoruService/build/outputs/apk/debug/BoruService-debug.apk   # önce bu
adb install -r apps/TurkosLauncher/build/outputs/apk/debug/TurkosLauncher-debug.apk
```

Herhangi bir Android 10+ cihazda/emülatörde çalışması hedeflenir; HOME seçiminde
"TÜRKOS"u seçin. Sesli komut için cihazda bir konuşma tanıma hizmeti gerekir.
