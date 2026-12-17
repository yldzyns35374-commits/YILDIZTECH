# 3. AOSP Tabanlı Geliştirme Ortamı

İki ayrı ortam vardır; günlük işin çoğu birincisinde yapılır.

| Ortam | Ne için | Gereksinim | Süre |
|---|---|---|---|
| **A. Uygulama ortamı** (Gradle) | Launcher/BÖRÜ kodu, birim testleri, APK | JDK 17+, Android SDK 35 | dakikalar |
| **B. AOSP ortamı** | Sistem imajı, overlay, SELinux, OTA | x86_64 Linux, ≥ 64 GB RAM, ≥ 400 GB SSD | ilk derleme saatler |

## 3.1 A — Uygulama ortamı

```bash
# Android SDK (komut satırı araçları) kuruluysa:
cd turkos
echo "sdk.dir=$ANDROID_HOME" > local.properties
./gradlew test             # boru-core JVM birim testleri (emülatör gerekmez)
./gradlew assembleDebug    # iki APK: BoruService + TurkosLauncher
./gradlew lintDebug

# Cihaza/emülatöre kur. SIRA ÖNEMLİ: önce BoruService (BORU iznini o tanımlar).
# Launcher önce kurulursa izin verilmez; o zaman Launcher'ı yeniden kurun.
adb install -r services/BoruService/build/outputs/apk/debug/BoruService-debug.apk
adb install -r apps/TurkosLauncher/build/outputs/apk/debug/TurkosLauncher-debug.apk
adb shell cmd package set-home-activity tech.yildiz.turkos.launcher/.ui.AnaEkranActivity
```

İki APK da aynı makinede aynı hata ayıklama anahtarıyla imzalandığı için `signature`
izni çalışır. Farklı makinelerde derlenen APK'lar birbirine bağlanamaz (bilinçli).

Bu ortam, AOSP derlemeden önce TÜRKOS Launcher'ı herhangi bir Android 10+ cihazda veya
standart Android emülatöründe denemeyi sağlar.

## 3.2 B — AOSP ortamı

Önerilen: Ubuntu 22.04/24.04 LTS, x86_64, NVMe SSD. (Gereksinimler için güncel resmi kaynak:
source.android.com → "Hardware and software requirements".)

```bash
# 1) Paketler ve repo aracı
turkos/aosp/scripts/setup_build_env.sh

# 2) Kaynakları indir (~150+ GB) ve TÜRKOS'u ağaca bağla
AOSP_DIR=~/aosp AOSP_BRANCH=android-latest-release turkos/aosp/scripts/sync.sh

# 3) Derle (ilk derleme makineye göre 2–6 saat)
turkos/aosp/scripts/build.sh

# 4) Cuttlefish sanal cihazda çalıştır (cuttlefish-base/-user paketleri ve KVM gerekir)
turkos/aosp/scripts/build.sh --calistir
```

`link_turkos.sh`, bu depodaki `turkos/aosp/device/turkos` ve `turkos/apps/TurkosLauncher`
dizinlerini AOSP ağacına **sembolik bağ** olarak ekler. Kod tek yerde (bu Git deposunda)
yaşar; AOSP ağacının içinde değişiklik yapılmaz. İleride çok sayıda AOSP projesine yama
gerektiğinde `turkos/aosp/manifest/` altına bir `local_manifests` XML'i eklenecek.

## 3.3 Sürüm ve dal politikası

- Geliştirme sırasında `android-latest-release` manifest dalı kullanılabilir.
- Her TÜRKOS sürümü **sabit bir AOSP etiketine** bağlanır ve etiket `DURUM.md`'ye yazılır;
  böylece derlemeler tekrarlanabilir olur.
- AOSP güvenlik bültenleri aylık izlenir; V5'ten itibaren güvenlik yamaları için takvim.

## 3.4 İmza anahtarları

- Geliştirmede AOSP **test anahtarları** kullanılır (`build/make/target/product/security`).
  Bu anahtarlar herkese açıktır; test anahtarlı imaj **asla** son kullanıcıya verilmez.
- Sürüm anahtarları (platform, shared, media, networkstack, releasekey, AVB) çevrimdışı bir
  makinede üretilir; **bu depoya hiçbir zaman girmez**. `.gitignore` ve CI gizli tarama
  bunu denetler.

## 3.5 Bu bulut ortamında ne denendi?

| Adım | Sonuç |
|---|---|
| Android SDK 35 + build-tools kurulumu | ✅ yapıldı |
| Gradle: boru-core testleri, iki APK, lint | ✅ (bkz. `DURUM.md`) |
| `link_turkos.sh` (sahte AOSP dizinine) | ✅ çalıştı; var olan gerçek dizine dokunmayı reddediyor |
| Betiklerde `bash -n` + `shellcheck` | ✅ temiz |
| `repo sync` / AOSP derlemesi / Cuttlefish | ❌ **yapılmadı**: android.googlesource.com bu ortamın ağ izin listesinde değil; ayrıca disk/RAM yetersiz |
