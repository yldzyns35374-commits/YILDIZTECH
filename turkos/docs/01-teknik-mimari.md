# 1. TÜRKOS Teknik Mimari Belgesi

> Sürüm 0.2 · Aralık 2026 · Durum: **V2 (BoruService + sesli komut) yazıldı; cihazda doğrulanmadı**

## 1.1 Kapsam ve gerçekçi çerçeve

TÜRKOS, AOSP (Android Open Source Project) üzerine kurulan, Türkçe öncelikli ve BÖRÜ AI
merkezli bir işletim sistemi dağıtımıdır. "Bağımsız işletim sistemi" hedefi **aşamalıdır**:

| Katman | V1'de | V5 hedefi |
|---|---|---|
| Linux çekirdeği, sürücüler, HAL | AOSP/üretici olduğu gibi | Referans cihaz için bakımı yapılan çekirdek dalı |
| Android framework | Yalnızca kaynak katmanları (overlay) | TÜRKOS sistem servisleri (BoruService vb.) |
| Sistem arayüzü | AOSP SystemUI | Özel TÜRKOS SystemUI |
| Başlatıcı | **TÜRKOS Launcher** | TÜRKOS Launcher (olgun) |
| Yapay zekâ | Kural tabanlı BÖRÜ komutları | Yerel model + izinli bulut + şifreli hafıza |
| Güncelleme | Elle yükleme | İmzalı A/B OTA, geri alma |

Çekirdeği ve sürücüleri sıfırdan yazmak hedef değildir: bu, donanım üreticilerinin kapalı
sürücüleri nedeniyle gerçekçi değildir ve güvenliği zayıflatır. Bağımsızlık; arayüz, yapay
zekâ, sistem servisleri, güncelleme altyapısı ve imza anahtarlarının bizde olmasıyla sağlanır.

## 1.2 Katmanlı mimari

```mermaid
flowchart TB
    subgraph K["Kullanıcı katmanı"]
        L[TÜRKOS Launcher]
        UI[TÜRKOS SystemUI · V5]
        AS[BÖRÜ asistan yüzeyi · V2]
        APP[Uygulamalar]
    end
    subgraph B["BÖRÜ katmanı"]
        KC[Komut çözümleyici<br/>kural tabanlı, deterministik]
        IK[İzin kapısı + denetim kaydı]
        YZ[Zekâ motoru · V3<br/>yerel model / izinli bulut]
        HF[Hafıza · V3<br/>genel + şifreli özel]
        YR[Eylem yürütücü]
    end
    subgraph S["TÜRKOS sistem servisleri"]
        BS[BoruService · V2<br/>AIDL, imza izniyle korunur]
        KY[Kaynak/pil yöneticisi · V4]
        OTA[Güncelleme istemcisi · V5]
    end
    subgraph A["AOSP"]
        FW[Android framework]
        SE[SELinux · Keystore · Verified Boot]
        KR[Linux çekirdeği + HAL]
    end
    L & AS --> BS
    BS --> KC --> IK --> YR
    KC -. anlaşılamadı .-> YZ --> IK
    YZ <--> HF
    YR --> FW
    KY & OTA --> FW
    FW --> SE --> KR
```

## 1.3 Temel tasarım ilkeleri

1. **Deterministik önce, olasılıksal sonra.** Sistem eylemleri (uygulama aç, ayar değiştir)
   önce kural tabanlı çözümleyiciden geçer. Yapay zekâ modeli yalnızca anlaşılamayan
   cümlelerde devreye girer ve **yalnızca izin listesindeki eylemlerden birini seçebilir**;
   kabuk komutu, serbest kod veya keyfi API çağrısı üretemez.
2. **Her eylem izin kapısından geçer.** Hassas yetkiler (mikrofon, kamera, kişisel veri,
   dosyalar) varsayılan kapalıdır ve yalnızca kullanıcının arayüzdeki açık onayıyla açılır.
   Her karar denetim kaydına yazılır. (Uygulandı: `boru/core/.../IzinKapisi.kt`; V2'de
   onay yalnızca BoruService'in kendi ekranından verilebilir.)
3. **En az yetki.** Launcher hiçbir tehlikeli Android izni istemez. BoruService ayrı bir
   süreçte, kendi SELinux alanında, yalnızca imza izniyle bağlanılabilir çalışır.
4. **Yerel önce, bulut isteğe bağlı.** Bulut bağlantısı varsayılan **kapalıdır**
   (`ro.turkos.boru.cloud_default=off`). Açıldığında hangi verinin gönderildiği gösterilir.
5. **Kriptografik gizlilik.** "BÖRÜ bile özel hafızaya yetkisiz erişemez" kuralı yazılım
   kontrolüyle değil, anahtarla sağlanır: özel hafıza anahtarı Android Keystore'da
   `setUserAuthenticationRequired(true)` ile tutulur; parmak izi/parola olmadan çözülemez.
6. **Tek kaynak, iki derleme.** TÜRKOS uygulamaları hem Gradle (hızlı geliştirme, birim
   testi) hem AOSP `Android.bp` ile derlenir. Bu yüzden androidx gibi platform dışı
   bağımlılıklar V1'de kullanılmaz.

## 1.4 Bileşenler

| Bileşen | Konum | Dil | Sürüm | Durum |
|---|---|---|---|---|
| TÜRKOS Launcher | `turkos/apps/TurkosLauncher` | Kotlin | V1–V2 | BoruService istemcisi, mikrofon, TTS; derleniyor |
| BÖRÜ çekirdeği (çözümleyici, izin kapısı, protokol, ses akışı) | `turkos/boru/core` | Kotlin | V1–V2 | 36 birim testi |
| BÖRÜ protokolü (AIDL) | `turkos/boru/protocol` | AIDL | V2 | Yazıldı, derleniyor |
| BoruService | `turkos/services/BoruService` | Kotlin | V2 | Yazıldı, derleniyor; cihazda denenmedi |
| Ürün/cihaz tanımı | `turkos/aosp/device/turkos` | Make | V1 | Yazıldı, AOSP'de derlenmedi |
| Derleme betikleri | `turkos/aosp/scripts` | Bash | V1 | Yazıldı; `link_turkos.sh` sınandı |
| BÖRÜ araştırma çekirdeği | `server/ai` | Python | mevcut | Çalışıyor (120 test) |
| Yerel model çalıştırıcı | `turkos/boru/inference` | C++/Kotlin | V3 | Planlandı |
| TÜRKOS SystemUI | `turkos/apps/TurkosSystemUI` | Kotlin | V5 | Planlandı |

### Mevcut Python BÖRÜ'nün rolü

`server/ai` altındaki Python BÖRÜ (sinir ağı, hafıza, hibrit bulut) cihaz üzerinde
çalışmaz; AOSP imajında Python yorumlayıcısı yoktur ve olması da istenmez. Rolü:

- **Araştırma ve eğitim ortamı:** niyet verisi (`training/intents.json`), Türkçe
  normalleştirme ve eşleştirme deneyleri burada yapılır.
- **Model kaynağı:** V3'te eğitilen niyet/dil modelleri ONNX'e aktarılıp cihaza taşınır.
- **İsteğe bağlı yardımcı sunucu:** kullanıcının kendi sunucusunda bulut zekâsı.

## 1.5 Referans cihaz stratejisi

"Donanım doğrulanmadan geniş cihaz desteği iddia edilmez" kuralı gereği:

1. **Aşama A (V1–V2): Cuttlefish** — Google'ın resmi sanal Android cihazı. Donanım gerekmez,
   CI'da çalıştırılabilir. Hedef: `turkos_cf_x86_64`.
2. **Aşama B (V2–V3): Tek fiziksel referans cihaz.** Seçim ölçütleri: kilidi açılabilir
   önyükleyici, AOSP/GSI desteği, güncel çekirdek kaynakları, yedek parça bulunabilirliği.
   **Karar (Aralık 2026): Redmi Note 12 Pro 5G** (arm64, MediaTek). Plan ve doğrulanacak
   özellikler: `07-referans-cihaz.md`. Seçenekler:
   - Project Treble uyumlu bir cihazda **TÜRKOS GSI** (Generic System Image) — en geniş
     donanım yelpazesi, üretici sürücüleri değiştirilmeden kullanılır.
   - AOSP cihaz ağacı yayımlanan bir cihaz (2025'ten itibaren Google'ın Pixel cihaz
     ağaçlarını AOSP'de yayımlama politikası değişti; seçim anında doğrulanmalı).
3. **Aşama C (V5):** Referans cihazda tam doğrulama sonrası ikinci cihaz.

## 1.6 Bilinen kısıtlar

- Android'de sıradan bir uygulama başka uygulamaları **kapatamaz**, Wi-Fi'yi doğrudan
  açıp kapatamaz (Android 10+). V1 bu yüzden ayar ekranlarını açar; doğrudan kontrol
  V4'te ayrıcalıklı BoruService ile gelecektir. Prototip bunu kullanıcıya açıkça söyler.
- Cihaz üstü Türkçe konuşma tanıma her cihazda bulunmayabilir; V2'de alternatif
  (ör. Vosk veya whisper.cpp Türkçe modeli) değerlendirilecek.
- AOSP derlemesi ≥ 400 GB disk ve ≥ 64 GB RAM önerir; bu bulut geliştirme ortamında
  yapılamadı (bkz. `03-aosp-gelistirme-ortami.md`).
