# 2. Sistem Klasör Yapısı

## 2.1 Bu depo (YILDIZTECH)

```
YILDIZTECH/
├── server/ai/                      Python BÖRÜ: araştırma çekirdeği, eğitim, web/CLI (mevcut)
├── database/                       Python BÖRÜ verisi (model sürümde, kişisel veriler değil)
├── docs/                           Python BÖRÜ belgeleri (MIMARI.md, TERMUX.md)
└── turkos/                         TÜRKOS işletim sistemi
    ├── README.md · DURUM.md
    ├── settings.gradle.kts         Gradle kökü: boru-core, BoruService, TurkosLauncher
    ├── gradlew, gradle/            Gradle sarmalayıcısı
    ├── docs/                       01–06 mimari ve plan belgeleri
    ├── boru/
    │   ├── core/                   BÖRÜ çekirdeği — saf Kotlin, Android'e bağımlı değil
    │   │   ├── Android.bp          java_library "turkos-boru-core"
    │   │   └── src/main/kotlin/tech/yildiz/turkos/boru/
    │   │       ├── BoruAsistan.kt  Komut → yetki denetimi → Yanit/Eylem
    │   │       ├── komut/          KomutCozumleyici (Türkçe kural tabanlı)
    │   │       ├── guvenlik/       IzinKapisi, Yetki, denetim kaydı
    │   │       ├── protokol/       Protokol: yanıtın doğrulamalı kodlanması
    │   │       └── ses/            SesTanima: güvenli sesli komut akışı
    │   └── protocol/               IBoruService.aidl (istemci + servis paylaşır)
    ├── services/
    │   └── BoruService/            V2 — BÖRÜ sistem servisi (ayrı APK, tech.yildiz.turkos.boru)
    │       └── src/main/java/.../servis/
    │           ├── BoruService.kt          AIDL bağlı servis
    │           ├── IzinOnayActivity.kt     tek onay yeri
    │           ├── SesliKomutActivity.kt   bas-konuş, tr-TR
    │           ├── IzinlerActivity.kt      izinleri geri alma, denetim kaydı
    │           └── BoruCekirdegi.kt        süreç içi tek BÖRÜ örneği
    ├── apps/
    │   └── TurkosLauncher/         Ana ekran: BoruService istemcisi + eylem yürütücü
    └── aosp/
        ├── device/turkos/          AOSP ağacına device/turkos olarak bağlanır
        │   ├── AndroidProducts.mk  lunch hedefleri
        │   ├── common/turkos.mk    Tüm TÜRKOS cihazlarının ortak tanımı
        │   ├── common/overlay/     Framework kaynak katmanları
        │   ├── common/sepolicy/    BoruService SELinux taslağı (etkin değil)
        │   └── cf_x86_64/          Cuttlefish referans hedefi
        └── scripts/                setup_build_env.sh, sync.sh, link_turkos.sh, build.sh
```

## 2.2 İleride eklenecek dizinler

```
turkos/
├── boru/
│   ├── inference/                  V3 — yerel model çalıştırıcı (C++/NDK)
│   └── memory/                     V3 — şifreli hafıza kütüphanesi
├── apps/TurkosSystemUI/            V5
├── aosp/device/turkos/<cihaz>/     V2 — fiziksel referans cihaz
└── ota/                            V5 — güncelleme sunucusu ve imzalama araçları (anahtarsız!)
```

## 2.3 AOSP ağacındaki karşılıkları

| Bu depoda | AOSP ağacında |
|---|---|
| `turkos/aosp/device/turkos` | `device/turkos` |
| `turkos/apps/TurkosLauncher` | `packages/apps/TurkosLauncher` |
| `turkos/services/BoruService` | `packages/services/BoruService` |
| `turkos/boru` (core + protocol) | `vendor/turkos/boru` |
| `turkos/apps/TurkosSystemUI` (V5) | `packages/apps/TurkosSystemUI` |

Bağlar `turkos/aosp/scripts/link_turkos.sh` ile kurulur.

## 2.4 Adlandırma

- Paket kökü: `tech.yildiz.turkos.*`
- Kod içi adlar Türkçe (`KomutCozumleyici`, `IzinKapisi`); Android/Kotlin API adları olduğu gibi.
- Dosya adlarında Türkçe karakter kullanılmaz (derleme araçları ve farklı dosya sistemleriyle uyum).
