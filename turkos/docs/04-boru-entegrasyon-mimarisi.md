# 4. BÖRÜ AI Entegrasyon Mimarisi

> BÖRÜ'nün TÜRKOS içinde nasıl çalıştığı, neye erişebildiği ve neye **erişemediği**.

## 4.1 İstek akışı

```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant Y as Yüzey (Launcher / asistan)
    participant C as Komut çözümleyici
    participant M as Zekâ motoru (V3)
    participant I as İzin kapısı
    participant E as Yürütücü
    K->>Y: "WhatsApp'ı aç"
    Y->>C: metin + kurulu uygulamalar
    alt kural eşleşti
        C-->>Y: Komut.UygulamaAc(WhatsApp)
    else anlaşılamadı (V3)
        C->>M: metin
        M-->>C: izin listesinden bir eylem (ya da "bilmiyorum")
    end
    Y->>I: kontrol(UYGULAMA_ACMA)
    alt izinli
        I-->>Y: evet (+ denetim kaydı)
        Y->>E: Eylem.UygulamaBaslat
    else hassas ve onaysız
        I-->>Y: hayır (+ denetim kaydı)
        Y->>K: "İznin gerekiyor. İzin veriyor musun?"
        K->>Y: İzin ver (açık dokunuş)
        Y->>I: kullaniciOnayladi()
    end
```

V1'de bu akışın kural tabanlı kısmı **çalışır durumda**: `BoruAsistan.isle()` çözümler,
denetler ve bir `Yanit` döndürür; Android'e dokunan tek yer `AnaEkranActivity`'dir.

## 4.2 Süreç modeli (sürümlere göre)

| Sürüm | BÖRÜ nerede çalışır | Neden |
|---|---|---|
| **V1** | Launcher içinde kütüphane (`launcher/boru`) | En basit çalışan prototip |
| **V2** | Ayrı **BoruService** APK'sı; AIDL arayüzü; Launcher ve asistan yüzeyi istemci | Tek beyin, çok yüzey; ayrı süreç = ayrı SELinux alanı |
| **V3** | BoruService + yerel çıkarım süreci (`boru_inference`, C++) | Model belleğini ve çökmelerini ana servisten yalıtmak |
| **V4** | BoruService ayrıcalıklı (privileged) + izin listesine alınmış sistem API'leri | Wi-Fi aç/kapa, pil/performans profilleri |

V2 AIDL taslağı:

```aidl
package tech.yildiz.turkos.boru;

interface IBoruService {
    /** Metni işler; eylem gerekiyorsa çağırana önerir, kendisi yürütmez. */
    BoruYanit isle(String metin);
    /** Kullanıcının açık onayı. Yalnızca SystemUI/Launcher imzasıyla çağrılabilir. */
    void onayla(String yetki);
    List<DenetimKaydi> denetimKaydi(int sinir);
}
```

Servise bağlanmak `tech.yildiz.turkos.permission.BORU` iznini gerektirir
(`protectionLevel="signature"`): yalnızca TÜRKOS anahtarıyla imzalı uygulamalar bağlanabilir.

## 4.3 Yetki modeli

| Yetki | Hassas | Varsayılan | Örnek |
|---|---|---|---|
| `UYGULAMA_ACMA` | hayır | açık | "kamerayı aç" |
| `AYAR_ACMA` | hayır | açık | "wifi ayarları" |
| `MIKROFON` | **evet** | kapalı | "beni dinle" (V2) |
| `KAMERA` | **evet** | kapalı | görüntü algılama (V3) |
| `KISISEL_VERI` | **evet** | kapalı | "rehberimi göster" (V3) |
| `DOSYA` | **evet** | kapalı | belge özetleme (V3) |

Kurallar (V1'de kodda uygulanmış ve test edilmiştir):
- Hassas yetki için kayıt yoksa sonuç **ret**tir.
- Hassas yetkiyi yalnızca kullanıcı arayüzündeki açık onay açar; BÖRÜ'nün kendisi açamaz.
- Her `kontrol`, `onay`, `geri al` denetim kaydına yazılır.
- BÖRÜ'nün Android düzeyinde de mikrofon/kamera izni yoktur: Launcher manifestinde
  tehlikeli izin bulunmaz. V2'de BoruService mikrofon iznini alacak, ancak ilk kullanımda
  hem Android'in hem BÖRÜ'nün onay penceresi gösterilecek.

Kullanıcının ızgaradaki bir simgeye dokunması BÖRÜ eylemi değildir, doğrudan kullanıcı
eylemidir; izin kapısından geçmez.

## 4.4 Zekâ motoru (V3)

- **Yerel model:** mobilde çalışabilen, Türkçe destekli küçük bir dil modeli, nicemlenmiş
  (4-bit) olarak. Çıkarım altyapısı adayları: **llama.cpp** (GGUF) veya **ONNX Runtime**
  (GenAI). Seçim, referans cihazda ölçülen gecikme, bellek ve pil tüketimine göre
  yapılacak; şu an hiçbir model doğrulanmadı.
- **Niyet modeli:** Python tarafındaki niyet sınıflandırıcısının yeniden eğitilip ONNX'e
  aktarılmış hali; kural çözümleyicisinden sonra, dil modelinden önce çalışır (hızlı, ucuz).
- **Araç çağırma sözleşmesi:** model serbest metin eylem üretemez; yalnızca
  `{"eylem": "<izin listesindeki ad>", "parametreler": {...}}` biçiminde bir seçim yapar.
  Çıktı şemaya göre doğrulanır; geçersizse "anlayamadım" denir. Doğrulanan eylem yine
  izin kapısından geçer.
- **Bulut:** varsayılan kapalı. Kullanıcı açarsa, her bulut isteğinden önce hangi verinin
  gönderileceği gösterilir; özel hafıza **asla** buluta gönderilmez.

## 4.5 Hafıza (V3)

| Bölüm | İçerik | Koruma |
|---|---|---|
| Genel hafıza | Öğretilen bilgiler, tercihler, düzeltmeler | Uygulama özel depolama + dosya tabanlı şifreleme (Android FBE) |
| Özel hafıza | Kullanıcının "özel" işaretlediği bilgiler | Ayrı SQLite; anahtar Keystore'da, `setUserAuthenticationRequired(true)`, mümkünse StrongBox |

Özel hafızaya erişim için BiometricPrompt (parmak izi veya cihaz parolası) gerekir;
anahtar kimlik doğrulama olmadan çözülemediğinden BÖRÜ servisi de, root olmayan bir
saldırgan da içeriği okuyamaz.

## 4.6 Öğrenme ve güvenli kendini geliştirme

1. **Kullanıcı onaylı öğrenme:** BÖRÜ yalnızca kullanıcının onayladığı örneklerden öğrenir
   (mevcut Python BÖRÜ'deki `düzelt:` / `öğret:` modeli). Öğrenilen her şey listelenebilir
   ve silinebilir.
2. **Alışkanlık öğrenme (V4):** varsayılan kapalı; açıldığında yalnızca cihazda, toplu
   istatistik olarak (ör. "sabah 8'de genelde haritalar açılıyor"), ham içerik saklanmaz.
3. **Kendini geliştirme sınırı:** BÖRÜ kendi kodunu veya izin listesini **değiştiremez**.
   Önerdiği iyileştirmeler (yeni kural, yeniden eğitilmiş model) şu yoldan geçer:
   öneri → izole ortamda değerlendirme → otomatik testler → geliştirici incelemesi →
   imzalı sürüm → OTA. Model dosyaları da imzalıdır; imzası tutmayan model yüklenmez.

## 4.7 Sesli iletişim (V2)

- Konuşma tanıma: Android `SpeechRecognizer` (cihaz üstü mod, API 31+); Türkçe cihaz üstü
  model yoksa açık kaynak Türkçe model (Vosk / whisper.cpp) değerlendirilecek.
- Sesli yanıt: Android `TextToSpeech`, `tr-TR` sesi.
- "Hey BÖRÜ" gibi sürekli dinleme **V2 kapsamında değildir**; yalnızca düğmeye basınca
  dinleme. Sürekli dinleme, düşük güçlü anahtar kelime algılama ve ayrı onay gerektirir.
