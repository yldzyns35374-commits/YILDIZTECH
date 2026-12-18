# TÜRKOS — Durum Raporu

**Aşama:** V3 sürüyor (V2 kodu tamam, cihazda doğrulanmadı) · **Tarih:** 18 Aralık 2026

## Bu ortamda gerçekten çalıştırılıp doğrulananlar

| Ne | Sonuç |
|---|---|
| `boru-core` birim testleri | ✅ **142/142** (BoruAsistan 34, RehberEşleştirme 5, TakvimÖzeti 6, GörüntüAnalizi 10, NiyetModeli 6, KomutCozumleyici 15, Öğrenme 7, IzinKapisi 7, DosyaDenetimDeposu 6, Hafıza 6, Bulut 5, SesTanima 6, SayiKelimeleri 4, HafizaKomutlari 4, KisitliJson 4, AracSozlesmesi 4, Protokol 8, Sağlamlık 3, Komut derlemi 2) |
| **Türkçe komut derlemi** (V2 çıkış ölçütünün metin → komut adımı) | ✅ Ana derlem 96/96 (hafıza, görüntü ve kısayol komutları dahil). İlk ölçüm 62/74 (%83,8) idi: yazıyla sayılar ("yedide", "yarım saat"), rakama yapışık ekler ("7de", "112yi"), "önceki şarkıya geç" düzeltildi. **Ayrılmış küme** (çözümleyici ona bakılarak ayarlanmadı) ilk ölçümde **39/40 (%97,5)**. Not: iki derlemi de aynı geliştirici yazdı; gerçek kullanıcı cümleleri ve gerçek konuşma tanıma çıktısıyla ölçüm referans cihazda yapılacak |
| Bulanık sağlamlık testi | ✅ 5.000 rastgele girdi (sabit tohum): çökme yok, deterministik, protokolden bozulmadan geçer, onaysız hassas yetki verilmez. **İlk çalıştırmada gerçek bir çökme buldu** (Int'e sığmayan sayı), düzeltildi |
| GitHub CI (`CI` + `TÜRKOS` iş akışları) | ✅ push'larda yeşil (Python testleri, Gradle test/lint/APK, betik kontrolleri) |
| Launcher birim testleri (`UygulamaFiltresi`) | ✅ 5/5 |
| **Robolectric Android bileşen testleri** (JVM üzerinde gerçek Activity/Service yaşam döngüsü) | ✅ **105/105**: BoruService binder 6, onay ekranı 4, sesli komut akışı 7 (taklit konuşma tanıyıcı), hafıza servisi 7, bulut önizleme 7, binder üzerinden niyet modeli 1, görüntü ekranı 8 (gerçek PNG çözümü), rehber ekranı 7, arama ekranı 6 (geri sayım, iptal, ekrandan çıkınca iptal, izinsiz çeviriciye düşme, USSD reddi), takvim ekranı 5, ses hizmeti yedekleme 3, BoruBulut istemci 7 (yerel sahte HTTP sunucusu) + servis 4 + şifreli ayar 4, Launcher yürütücüsü 22, asistan paneli 7. Testlerin gerçekten hata yakaladığı, koda bilerek konan iki hatayla denendi. **İlk çalıştırmada gerçek bir çökme buldu** (boş binder → HOME çöküyordu), düzeltildi |
| APK'larda androidx yok | ✅ dex taramasıyla doğrulandı (AndroidX yalnızca test bağımlılığı; AOSP `Android.bp` ile aynı kaynaklar derlenir) |
| `assembleDebug` | ✅ `BoruService`, `BoruBulut` ve `TurkosLauncher` debug APK'ları |
| `lintDebug` (üç uygulama) | ✅ hata yok; bilgi amaçlı uyarılar: API<31 yedek kuralı (allowBackup=false zaten kapatıyor), compound drawable |
| APK izinleri (`aapt2`) | ✅ Launcher: yalnızca `BORU` (signature) + `SET_ALARM`, `REQUEST_DELETE_PACKAGES` (normal). BoruService: `RECORD_AUDIO`, `READ_CONTACTS` (yalnızca isimle aramada, BÖRÜ onayından sonra), `READ_CALENDAR` (yalnızca takvim okumada, BÖRÜ onayından sonra; yazma izni yok), `CALL_PHONE` (yalnızca doğrudan aramada, BÖRÜ onayından sonra, 3 sn iptal edilebilir geri sayımla), `USE_BIOMETRIC`, `BORU_BULUT` (internet, kamera ve depolama izni YOK). BoruBulut: yalnızca `INTERNET`. Başka izin yok |
| `link_turkos.sh` | ✅ 5 bağ (device, launcher, BoruService, BoruBulut, boru) sahte AOSP ağacında kuruldu |
| Betikler: `bash -n` + `shellcheck` | ✅ temiz |
| Betik testleri (`aosp/scripts/test/betik_testleri.sh`) | ✅ 8/8: ürün tanımı denetimi (iki ürün tutarlı; bilerek bozulmuş tanımda yanlış `PRODUCT_NAME` ve olmayan lunch ürünü yakalanıyor), GSI ön kararı (uydurma örnek girdilerle: arm64/Treble/dinamik bölüm, CRLF, boş girdi) |
| Python BÖRÜ (`server/ai`) | ✅ 141/141 test, kapsam %90,7 (eşik tekrar %90) |

| **V3 temeli: araç çağırma sözleşmesi** | ✅ Model çıktısı kısıtlı JSON + izin listesiyle doğrulanır, aynı izin kapısından geçer; 20.000 rastgele girdide ayrıştırıcı istisna fırlatmadı. **Gerçek bir yerel model yok**: varsayılan `ModelYok` |

| **Hafıza** (genel + şifreli özel) | ✅ Çekirdek: komutlar, kalıcı genel hafıza, RSA-OAEP + AES-GCM hibrit şifreleme (yazılım anahtarıyla gidiş-dönüş, yanlış anahtar ve oynanmış veri reddi test edildi). BÖRÜ özel hafızayı tür düzeyinde okuyamaz. Servis: Keystore olmayan ortamda özel hafıza güvenle kapalı kalıyor, özel bilgi genel hafızaya düşmüyor |

| **Onaylı öğrenme** | ✅ Hafızadan soru yanıtlama (uydurmasız, yalnızca genel hafıza) ve öğretilen kısayollar. Kısayol izin kapısını atlayamıyor, var olan komutu gölgeleyemiyor (testli). Testler bir sıralama hatası buldu ("öğret: sil = her şeyi unut" silme sanılıyordu), düzeltildi |

| **İsteğe bağlı bulut** | ✅ Varsayılan kapalı yetki + her gönderimde önizleme; önizlenen metin = gönderilen metin (servis kuyruğundan, tek kullanımlık kimlik); yetki gönderimde yeniden denetleniyor; sunucu yanıtı asla eyleme dönüşmüyor (Launcher'da sahte eylem yanıtıyla test edildi); istemci yalnızca https, yönlendirme izlemez, 401/429/3xx doğru eşleniyor. Lint gerçek bir hata buldu (API 33 gerektiren `readNBytes`), düzeltildi |

| **Türkçe niyet modeli** | ✅ Saf Kotlin Naive Bayes, APK içindeki ~260 cümleden ilk kullanımda eğitilir. Parametreler çapraz doğrulamayla seçildi. **Ayrılmış küme** (model yazılmadan önce yazıldı): yalnız kurallar 37/66 → kurallar+model 57/66; alan dışı 15 soruda yanlış eylem 0. Alan içinde 3 yanlış eylem (2× durdur→oynat). Yeni eklenen 10 cümlede 8/10. Ölçüm bir kural hatası buldu ("buçuğa" → 19:00), düzeltildi. 5.000 rastgele girdide çıktı hep geçerli JSON |

| **Görüntü inceleme** | ✅ Kullanıcı başlatır; sistem kamera uygulaması / fotoğraf seçici (BÖRÜ'de kamera ve depolama izni yok). Gerçek karekod PNG'si dosyadan ve seçiciden okunup çözüldü; bağlantı açılmıyor, Wi-Fi şifresi gösterilmiyor, dosya inceleme sonrası siliniyor, KAMERA onayı galeriyi açmıyor. Testler gerçek bir hata buldu (her görüntü "okunamadı" oluyordu), düzeltildi. **Nesne tanıma ve OCR yok** |

| **İsimle arama** | ✅ "annemi ara" → KISISEL_VERI onayı → Android rehber izni → yalnızca ad+numara okunur, Türkçe eklerle eşleşir; tek kişide çevirici, çok kişide seçim listesi. Sahte rehber sağlayıcısıyla Robolectric testi; USSD içeren numaralar eleniyor |
| **El feneri** | ✅ "feneri aç/kapat", "flaşı kapat" → arka flaş; kamera izni yok, kamera açılmıyor. Robolectric sahte kamerayla testli (ön/arka ayrımı, flaşsız cihaz) |
| **Doğrudan arama** | ✅ Kullanıcı isteğiyle: "annemi ara" artık izin verildiyse doğrudan arıyor. Ayrı hassas yetki, ilk seferde bir kez soruluyor, "izin verme" kaydediliyor (sonra hep çevirici). Arama BoruService ekranında 3 sn iptal edilebilir geri sayımla; telefon izni yalnızca orada. Robolectric'te testli, cihazda denenmedi |
| **Mesaj taslağı** | ✅ "anneme mesaj at geliyorum" / numaraya mesaj → mesaj uygulaması taslakla açılır, **gönderen kullanıcı** (SMS izni yok). Metin özgün yazımla, içindeki komut sözcükleri çözümlenmez. Launcher rehberden yalnızca aynı metinli taslağı kabul ediyor (testli) |
| **Takvim okuma** | ✅ "bugün/yarın/bu hafta takvimimde ne var" → KISISEL_VERI onayı → Android takvim izni → yalnızca başlık ve saat okunur; tüm gün etkinliklerinde saat dilimi kayması yok (testli). Yazma komutları reddediliyor. Sahte takvim sağlayıcısıyla Robolectric testi |

## Gerçek cihazda ilk deneme

| Cihaz | Ne yapıldı | Sonuç |
|---|---|---|
| Vivo V50 Lite (Android 15, stok yazılım; referans cihaz DEĞİL) | Kullanıcının ekran kaydı (18 Aralık 2026). **Kurulu olan, V2 öncesi eski Launcher sürümüydü** (yanıt metinlerinden anlaşıldı) | Ana ekran olarak çalıştı. Yazılı komutlarla Wi-Fi/Bluetooth/genel ayarlar, kamera ve bir uygulama açıldı, saat doğru söylendi. "10 45 e alarm kur" ve "QR ile tara" anlaşılmadı: bu komutlar o eski sürümde yok (güncel kodda ikisi de doğru çözülüyor). Görülen hata: "Ayarlar ayarları açılıyor" → düzeltildi. Güncel sürümde mikrofon düğmesi "İnternet bağlantısıyla ilgili bir sorun oldu" dedi (klavyenin sesli yazması çalışırken). Olası neden: varsayılan tanıma hizmeti. Düzeltme: hizmet hatasında kurulu diğer tanıma hizmetleri (Google önce) sırayla deneniyor, son mesaj hata kodunu ve denenen hizmetleri gösteriyor. **Cihazda yeniden denenmedi.** Güncel APK'larla (BoruService dahil) yeniden denenecek |

## Doğrulanmayanlar (yazıldı, çalıştırılamadı)

| Ne | Neden |
|---|---|
| **Uygulamaların cihazda/emülatörde çalışması** — gerçek mikrofon, gerçek konuşma hizmeti, imza izninin süreçler arası uygulanması, TTS sesi, saat/çevirici uygulamalarının yanıtı | Bu ortamda KVM yok, emülatör çalışmıyor. Mantık Robolectric ile sınandı, ama Robolectric bunları taklit eder, doğrulamaz. **İlk iş:** `docs/05` içindeki "V2 elle kabul testleri" |
| Cihaz üstü Türkçe tanımanın gerçek cihazlarda bulunup bulunmadığı | Cihaza ve kurulu konuşma hizmetine bağlı; ölçülmedi |
| AOSP `Android.bp` dosyaları (`turkos-boru-core`, `BoruService`, Launcher, AIDL filegroup) | AOSP ağacı indirilemedi |
| SELinux taslağı (`aosp/device/turkos/common/sepolicy`) | Derlenmedi; bilinçli olarak etkin değil |
| Özel hafızanın Keystore anahtarı, BiometricPrompt akışı, FLAG_SECURE'un gerçek etkisi | Robolectric Keystore'u taklit etmez; cihaz gerekli. Elle testler: `docs/05` "Özel hafıza elle kabul testleri" |
| Bulut: gerçek sunucuyla TLS bağlantısı, imza izninin iki APK arasında uygulanması | Ağ ve cihaz gerekli; istemci yerel sahte sunucuyla sınandı. Elle testler: `docs/05` "Bulut elle kabul testleri". Sunucu şifresi artık Keystore AES-GCM ile şifreleniyor; gerçek Keystore cihazda denenmedi (testler sahte kasayla: düz metin saklanmıyor, Keystore yoksa kaydedilmiyor, eski düz metin taşınıyor) |
| Görüntü inceleme: gerçek kamera uygulamalarının `EXTRA_OUTPUT`'a yazması, gerçek fotoğraflarda karekod okuma oranı, renk adlarının doğruluğu, `zxing-core` AOSP modül adı | Cihaz ve AOSP ağacı gerekli. Elle testler: `docs/05` "Görüntü inceleme elle kabul testleri" |
| Niyet modelinin gerçek kullanıcı cümleleri ve konuşma tanıma çıktısıyla doğruluğu, cihazda ilk eğitim süresi | Cihaz ve gerçek kullanıcılar gerekli; iki derlemi de aynı geliştirici yazdı |
| **Referans cihaz: Redmi Note 12 Pro 5G** | Seçildi; özellikleri henüz cihazdan okunmadı. İlk adım (risksiz): `aosp/scripts/cihaz_bilgisi.sh` + stok yazılımda APK testleri, bkz. `docs/07` |
| Asistan paneli: güç/ana ekran uzun basmasının paneli açması, `config_defaultAssistant` katmanı | Cihaz/AOSP gerekli. Panel mantığı ve `ACTION_ASSIST` yönlendirmesi Robolectric ile sınandı |

## V2'de oluşturulan / değişen dosyalar

| Dosya / dizin | Ne |
|---|---|
| `settings.gradle.kts`, `build.gradle.kts` | Gradle kökü `turkos/` altına taşındı; 3 modül |
| `boru/core/` | BÖRÜ çekirdeği Launcher'dan ayrıldı (saf Kotlin) + `Android.bp` |
| `boru/core/.../komut/KomutCozumleyici.kt` | + alarm, zamanlayıcı, çeviricide numara, isimle arama (V3'e yönlendirir) |
| `boru/core/.../guvenlik/IzinKapisi.kt` | + `ALARM_KURMA`, `ARAMA`, `AG_SES_TANIMA`; iş parçacığı güvenli |
| `boru/core/.../guvenlik/DenetimDeposu.kt` | Kalıcı denetim kaydı (dosya, sınırlı, atomik sıkıştırma) |
| Launcher arama + uzun basma | Türkçe duyarsız uygulama arama; "Uygulama bilgisi" / "Kaldır" (sistem onayıyla) |
| Medya komutları | "müziği durdur", "sonraki şarkı", "sesi kıs"; Launcher medya tuşu/ses düzeyi |
| `boru/core/.../protokol/Protokol.kt` | Yanıtın Bundle'a doğrulamalı kodlanması |
| `boru/core/.../ses/SesTanima.kt` | Güvenli sesli komut akışı kararı, Türkçe hata mesajları |
| `boru/protocol/` | `IBoruService.aidl` + AOSP filegroup |
| `services/BoruService/` | Servis, `IzinOnayActivity`, `SesliKomutActivity`, `IzinlerActivity` |
| `apps/TurkosLauncher/` | Servis istemcisi, mikrofon düğmesi, TTS, yeni eylemler |
| `aosp/device/turkos/common/turkos.mk` | `BoruService` imaja eklendi |
| `aosp/scripts/link_turkos.sh` | + BoruService ve boru bağları |
| `docs/01, 02, 03, 04, 05, 06`, `README.md` | V2'ye göre güncellendi |

## Henüz tamamlanmayan özellikler

- **V2'den kalanlar:** UI Automator testleri (bulanık test ve Robolectric bileşen testleri yapıldı),
  SELinux alanının etkinleştirilmesi, referans cihazda (Redmi Note 12 Pro 5G) ölçüm, `turkos_gsi_arm64` ürününün AOSP'de derlenmesi
  (ürün tanımı yazıldı ve durağan olarak denetleniyor, ama hiç derlenmedi ve cihazda denenmedi)
- **V1'den kalanlar:** sistem imajı derlenmedi; Launcher'da ayrı uygulama çekmecesi, simge paketleri yok
  (arama kutusu ve uzun basma menüsü eklendi)
- **V3:** büyük yerel dil modeli (sözleşme ve küçük niyet modeli hazır), rehber ve takvim dışı kişisel veri (mesajlar), nesne tanıma ve OCR, tamamen yerel (Vosk/whisper) ses tanıma
- **V4–V5:** uygulama kapatma, doğrudan Wi-Fi kontrolü, SystemUI, OTA, doğrulanmış önyükleme

## Bilinen kısıtlar

- Sayılar yazıyla söylenirse ("yedi buçukta") alarm anlaşılmaz; tanıyıcılar genellikle
  rakam döndürür ("7 buçukta"), ancak bu cihazda doğrulanmadı.
- Launcher, BoruService'ten **önce** kurulursa BORU iznini alamaz; Launcher yeniden kurulmalı.

## Python BÖRÜ

V6 modüllerine (`cihaz`, `ses`, `arac`, `sensor_log`, `habit`, `sensor_daemon`, `entities`)
21 test eklendi; kapsam %71 → %90,7, eşik %90'a geri alındı. Testler `habit.py`'de
gerçek bir hata buldu: Wi-Fi ağ adı yerine "WiFi:" etiketi sayılıyordu ve koda gömülü bir
ağ adı aranıyordu; düzeltildi.
