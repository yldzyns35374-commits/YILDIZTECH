# 6. Sürüm Geliştirme Yol Haritası

Her sürümün bir **çıkış ölçütü** vardır; ölçüt karşılanmadan sonraki sürüme geçilmez.
Süreler küçük bir ekip (1–3 kişi) için kaba tahmindir ve donanım seçimine bağlıdır.

## V0 — Temel (bu commit) ✅ büyük ölçüde tamam

- [x] Mimari, klasör yapısı, geliştirme ortamı, BÖRÜ entegrasyonu, test/güvenlik planı belgeleri
- [x] TÜRKOS Launcher prototipi (Kotlin): uygulama ızgarası, BÖRÜ komut çubuğu, izin kapısı
- [x] Kotlin birim testleri; Python BÖRÜ testleri onarıldı (120/120)
- [x] AOSP ürün tanımı (`turkos_cf_x86_64`) ve betikler — **AOSP'de derlenmedi**
- [ ] Launcher'ın gerçek cihaz/emülatörde elle denenmesi

## V1 — Temel sistem (tahmini 2–3 ay)

- Bir AOSP etiketinde `turkos_cf_x86_64` imajının derlenmesi ve Cuttlefish'te açılması
- TÜRKOS Launcher varsayılan ana ekran; Launcher3 kaldırılmış
- Türkçe sistem dili ve saat dilimi varsayılan; Türkçe çeviri eksiklerinin listesi
- Temel uygulamalar: AOSP'nin Telefon, Mesajlar, Kamera, Galeri, Ayarlar uygulamaları
  (yeniden yazmak yerine Türkçe ve tema uyumu)
- Launcher: ~~arama~~ ✅, ~~uzun basma menüsü~~ ✅, uygulama çekmecesi, simge paketleri
- CI: Gradle + Python + betik kontrolleri; AOSP derlemesi için kendi sunucumuzda gece derlemesi
- **Çıkış ölçütü:** 5.1'deki V1 kabul testleri Cuttlefish'te geçer.

## V2 — BÖRÜ entegrasyonu 🟡 kod yazıldı, cihazda doğrulanmadı

- [x] BoruService: ayrı APK, AIDL, `signature` izni, onay yalnızca servis ekranında
- [x] Bas-konuş Türkçe konuşma tanıma (cihaz üstü öncelikli, ağ tanıma ayrı onaylı)
- [x] Türkçe sesli yanıt (Android TTS)
- [x] Komutlar: uygulama aç, ayar ekranları, alarm, zamanlayıcı, çeviricide numara
- [x] İzinleri görme/geri alma ekranı ve denetim kaydı
- [ ] Cihazda/emülatörde elle kabul testleri (bkz. 05, "V2 elle kabul testleri")
- [x] Asistan paneli (güç/ana ekran tuşuna uzun basma — `ACTION_ASSIST`; neden `VoiceInteractionService` değil: bkz. 04 §4.8) — **cihazda denenmedi**
- [x] Medya kontrolü (oynat/duraklat/sonraki/önceki, ses aç/kıs/sessiz)
- [ ] BoruService SELinux alanının etkinleştirilmesi (AOSP derlemesi gerekli)
- [x] Denetim kaydının kalıcı saklanması (özel dizinde dosya, son 500 kayıt)
- [x] Komut çözümleyici bulanık testi (5.000 rastgele girdi; bir çökme buldu, düzeltildi)
- [x] Robolectric ile Android bileşen testleri (servis, onay, ses akışı, yürütücü, asistan paneli — 33 test)
- [ ] UI Automator testleri (emülatör/cihaz gerekli)
- [x] Türkçe komut derlemi ve doğruluk testi (ana 75 cümle; ayarlanmamış ayrılmış küme ilk ölçümde %97,5) — gerçek konuşma tanıma çıktısıyla ölçüm cihazda yapılacak
- [x] Fiziksel referans cihaz seçimi: **Redmi Note 12 Pro 5G** (bkz. `07-referans-cihaz.md`)
- [ ] Aşama 1: stok yazılımda APK'larla elle kabul testleri (kilit açmadan)
- [x] `turkos_gsi_arm64` ürün tanımı + AOSP'siz denetim + GSI ön karar betiği — **derlenmedi**
- [ ] Aşama 3: TÜRKOS GSI (arm64) ilk derleme ve cihazda ilk açılış
- **Çıkış ölçütü:** referans cihazda 30 temel Türkçe komut ≥ %95 doğru; izin
  penceresi olmadan hiçbir hassas işlem yapılamadığı testle gösterilir.

## V3 — Yapay zekâ sistemi (tahmini 4–6 ay)

- Yerel çıkarım (llama.cpp veya ONNX Runtime) — referans cihazda ölçüme dayalı seçim
- [x] Cihaz üstü Türkçe niyet modeli (saf Kotlin Naive Bayes; ONNX yerine): ayrılmış kümede kurallar %56 → kurallar+model %86, alan dışında yanlış eylem 0/15 — **gerçek kullanıcı cümleleriyle ölçülmedi**
- [x] Araç çağırma sözleşmesi ve şema doğrulaması (kısıtlı JSON, izin listesi, aynı izin kapısı; `YerelModel` arayüzü) — **gerçek model bağlanmadı**
- [x] Genel + şifreli özel hafıza (BÖRÜ yalnızca yazabilir; Keystore + BiometricPrompt ile okuma) — **Keystore/biyometri kısmı cihazda doğrulanmadı**
- [x] Kullanıcı onaylı öğrenme (hafızadan soru yanıtlama, öğretilen kısayollar); öğrenilenleri görüntüleme/silme (BÖRÜ İzinleri ekranı)
- [x] İsteğe bağlı bulut bağlantısı (varsayılan kapalı, her gönderimde önizleme, internet izni ayrı `BoruBulut` APK'sında, yanıt yalnızca bilgi) — **gerçek sunucu ve cihazla denenmedi; sunucu şifresi Keystore ile şifreli (cihazda doğrulanmadı)**
- [x] Görüntü inceleme (ilk adım): kullanıcı başlatır, cihaz üstü karekod/barkod okuma ve renkler; BÖRÜ'de kamera/depolama izni yok — **cihazda denenmedi**
- [x] İsimle arama (rehber; KISISEL_VERI + Android izni, yalnızca çevirici) — **cihazda denenmedi**
- [x] El feneri ("feneri aç/kapat"; kamera izni yok) — **cihazda denenmedi**
- [x] Doğrudan arama (ayrı hassas yetki, bir kez sorulur; 3 sn iptal edilebilir geri sayım) — **cihazda denenmedi**
- [x] Mesaj taslağı (numara ya da rehberden ad; SMS izni yok, gönderen kullanıcı) — **cihazda denenmedi**
- [x] Takvim okuma (bugün/yarın/bu hafta; KISISEL_VERI + Android izni, yalnızca başlık ve saat, yazma yok) — **cihazda denenmedi**
- [ ] Nesne tanıma ve yazı okuma (OCR): cihaz üstü ML çalışma zamanı, referans cihazda ölçümle
- **Çıkış ölçütü:** internet kapalıyken BÖRÜ temel sorulara cevap verir; özel hafızanın
  kimlik doğrulamasız okunamadığı testle gösterilir; model yanıt gecikmesi hedefi
  referans cihazda ölçülüp belgelenir.

## V4 — Sistem zekâsı (tahmini 4 ay)

- BoruService'in ayrıcalıklı sürümü: Wi-Fi/Bluetooth/rahatsız etmeyin doğrudan kontrolü
- Pil ve performans profilleri; uyarlanabilir öneriler (cihazda, varsayılan kapalı)
- Kullanıcı tanımlı otomasyonlar ("eve gelince sessize al") — her biri açık onaylı
- Proaktif bildirimler: günlük sınırlı, kapatılabilir, nedeni gösterilir
- **Çıkış ölçütü:** pil optimizasyonunun etkisi ölçülür (öncesi/sonrası); hiçbir otomasyon
  onaysız çalışmaz.

## V5 — Tam sürüm (tahmini 6 ay)

- Özel TÜRKOS SystemUI (durum çubuğu, hızlı ayarlar, bildirim paneli)
- İmzalı A/B OTA altyapısı (güncelleme sunucusu + istemci), geri alma koruması
- Kendi AVB anahtarlarımızla doğrulanmış önyükleme; kurtarma modu
- Üretim imzalı imaj ve referans cihaz için kurulum paketi + kurulum belgesi
- Aylık AOSP güvenlik yaması süreci
- **Çıkış ölçütü:** referans cihazda temiz kurulum → OTA → bozuk güncellemede geri dönüş
  uçtan uca test edilir; CTS alt kümesi geçer.

## Sürekli işler

- Türkçe çeviri kalitesi ve erişilebilirlik (TalkBack, büyük yazı)
- Güvenlik bültenleri, bağımlılık güncellemeleri
- `DURUM.md` her sürümde güncellenir: ne çalışıyor, ne doğrulanmadı, ne eksik
