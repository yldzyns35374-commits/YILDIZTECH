# 2. Sistem Klasör Yapısı

## 2.1 Bu depo (YILDIZTECH)

```
YILDIZTECH/
├── server/ai/                      Python BÖRÜ: araştırma çekirdeği, eğitim, web/CLI (mevcut)
├── database/                       Python BÖRÜ verisi (model sürümde, kişisel veriler değil)
├── docs/                           Python BÖRÜ belgeleri (MIMARI.md, TERMUX.md)
└── turkos/                         TÜRKOS işletim sistemi
    ├── README.md                   Giriş ve belge dizini
    ├── DURUM.md                    Ne çalışıyor / ne doğrulanmadı / ne eksik
    ├── docs/                       01–06 mimari ve plan belgeleri
    ├── apps/
    │   └── TurkosLauncher/         V1 ana ekran + BÖRÜ komut çubuğu
    │       ├── Android.bp          AOSP derleme tanımı
    │       ├── build.gradle.kts    Bağımsız Gradle derlemesi (geliştirme/test)
    │       └── src/
    │           ├── main/java/tech/yildiz/turkos/launcher/
    │           │   ├── boru/       KomutCozumleyici, BoruAsistan (Android'den bağımsız)
    │           │   ├── guvenlik/   IzinKapisi, Yetki, denetim kaydı (Android'den bağımsız)
    │           │   └── ui/         AnaEkranActivity (tek Android'e bağımlı katman)
    │           └── test/           JVM birim testleri
    └── aosp/
        ├── device/turkos/          AOSP ağacına device/turkos olarak bağlanır
        │   ├── AndroidProducts.mk  lunch hedefleri
        │   ├── common/turkos.mk    Tüm TÜRKOS cihazlarının ortak tanımı
        │   ├── common/overlay/     Framework kaynak katmanları
        │   └── cf_x86_64/          Cuttlefish referans hedefi
        ├── manifest/               (ileride) repo local_manifests
        └── scripts/                setup_build_env.sh, sync.sh, link_turkos.sh, build.sh
```

## 2.2 İleride eklenecek dizinler

```
turkos/
├── services/BoruService/           V2 — AIDL sistem servisi
├── boru/
│   ├── protocol/                   V2 — eylem şeması (JSON Schema), AIDL tanımları
│   ├── inference/                  V3 — yerel model çalıştırıcı (C++/NDK)
│   └── memory/                     V3 — şifreli hafıza kütüphanesi
├── apps/TurkosSystemUI/            V5
├── aosp/device/turkos/sepolicy/    V2 — BoruService SELinux politikası
├── aosp/device/turkos/<cihaz>/     V2 — fiziksel referans cihaz
└── ota/                            V5 — güncelleme sunucusu ve imzalama araçları (anahtarsız!)
```

## 2.3 AOSP ağacındaki karşılıkları

| Bu depoda | AOSP ağacında |
|---|---|
| `turkos/aosp/device/turkos` | `device/turkos` |
| `turkos/apps/TurkosLauncher` | `packages/apps/TurkosLauncher` |
| `turkos/services/BoruService` (V2) | `packages/services/BoruService` |
| `turkos/apps/TurkosSystemUI` (V5) | `packages/apps/TurkosSystemUI` |

Bağlar `turkos/aosp/scripts/link_turkos.sh` ile kurulur.

## 2.4 Adlandırma

- Paket kökü: `tech.yildiz.turkos.*`
- Kod içi adlar Türkçe (`KomutCozumleyici`, `IzinKapisi`); Android/Kotlin API adları olduğu gibi.
- Dosya adlarında Türkçe karakter kullanılmaz (derleme araçları ve farklı dosya sistemleriyle uyum).
