# 5. Test ve Güvenlik Planı

## 5.1 Test piramidi

| Düzey | Araç | Kapsam | Ne zaman | Durum |
|---|---|---|---|---|
| Birim (Kotlin) | JUnit 4, JVM | Komut çözümleyici, izin kapısı, BÖRÜ asistanı, protokol doğrulama, ses akışı kararı | her commit (CI) | ✅ 90 test |
| Birim (Python) | pytest | `server/ai` araştırma çekirdeği | her commit (CI) | ✅ 141 test, kapsam %90 |
| Kabuk betikleri | `bash -n`, shellcheck | `turkos/aosp/scripts` | her commit (CI) | ✅ V1'de var |
| Android lint | `lintDebug` | Manifest, kaynaklar, API düzeyleri | her commit (CI) | ✅ V1'de var |
| Android bileşen (JVM) | Robolectric 4.14 | BoruService binder (izinli/izinsiz istemci, uzunluk sınırı, kalıcı denetim), onay ekranı (onay/ret/geri/geçersiz yetki, tapjacking bayrağı), sesli komut akışı (taklit tanıyıcıyla 7 senaryo), Launcher yürütücüsü (alarm/zamanlayıcı/çevirici/ayar intent'leri, onay akışı, bozuk yanıt), asistan paneli (kendiliğinden dinlememe, ACTION_ASSIST yönlendirmesi), hafıza servisi (kalıcılık, Keystore yokken güvenli devre dışı kalma, FLAG_SECURE, kısayollar) | her commit (CI) | ✅ 40 test |
| Arayüz (cihazda) | UI Automator | Ana ekran, BÖRÜ çubuğu, izin penceresi, servis bağlantısı | V2 | ⏳ emülatör (KVM) gerekli; yazılmadı. Robolectric gerçek sistem servislerini, gerçek mikrofonu, imza doğrulamasını ve süreçler arası binder'ı **sınamaz** |
| Sistem | `atest`, Cuttlefish önyükleme testi | İmaj açılıyor mu, Launcher HOME mu, dil tr-TR mi | V1 sonu | ⏳ (AOSP ortamı gerekli) |
| Uyumluluk | CTS/VTS alt kümesi | Uygulama uyumluluğu bozulmadı mı | V2'den itibaren sürüm öncesi | ⏳ |
| Komut derlemi | `komut_derlemi.tsv` (ana) + `komut_derlemi_ayrilmis.tsv` (ayarlanmamış) | Türkçe cümle → komut doğruluğu; ana ≥ %95, ayrılmış ≥ %80 eşiği | her commit (CI) | ✅ 75/75, ayrılmış ilk ölçüm 39/40 |
| Bulanık test | Sabit tohumlu rastgele girdi (JUnit, ek bağımlılık yok); ileride Jazzer | Komut çözümleyici + protokol + izin kapısı: çökme, determinizm, onaysız hassas yetki | V2 | ✅ `SaglamlikTest` |
| Performans | Macrobenchmark, `dumpsys batterystats` | Açılış süresi, model gecikmesi, pil | V3–V4 | ⏳ |

**Bitti tanımı (her modül):** birim testleri yazılmış ve geçiyor, CI yeşil, lint temiz,
belge güncel, bilinen kısıtlar `DURUM.md`'de yazılı. Çalışmayan kod "tamamlandı" sayılmaz.

### V2 elle kabul testleri (cihazda / emülatörde)

Robolectric karşılığı olanlar ✔ ile işaretli: mantık JVM'de doğrulandı, ama cihazdaki
davranış yine de elle denenmelidir.

1. BoruService sonra Launcher kurulur; "kamera aç" çalışır (servis bağlantısı).
2. BoruService kaldırılınca Launcher çökmez, "BÖRÜ servisine bağlanılamadı" der.
3. Başka anahtarla imzalı bir test uygulaması `bindService` yaptığında `SecurityException` alır.
4. ✔ Mikrofon düğmesi → BÖRÜ onayı → Android izni → "Dinliyorum…"; "Hayır" denince mikrofon açılmaz.
5. ✔ Dinlerken ana ekran tuşuna basılırsa dinleme durur (gizlilik göstergesi söner).
6. ✔ Cihaz üstü Türkçe yoksa ayrı "ses internete gidecek" onayı çıkar; reddedilirse dinlenmez.
7. ✔ "7'de alarm kur" saat uygulamasını 07:00 alarmıyla açar; "112'yi ara" yalnızca çeviriciyi açar.
8. "BÖRÜ İzinleri" ekranında mikrofon kapatılınca bir sonraki sesli komutta tekrar onay istenir.
9. Sesli sorulan "saat kaç" yanıtı Türkçe okunur (cihazda tr-TR TTS sesi varsa).
10. Ayarlar → Dijital asistan → TÜRKOS seçilir; güç/ana ekran tuşuna uzun basınca BÖRÜ paneli
    açılır. Panel mikrofonu kendiliğinden açmaz ✔; "7'de alarm kur" saat uygulamasını açıp
    paneli kapatır ✔.
11. `adb shell am start -a android.intent.action.ASSIST` (başka uygulama taklidi) paneli açar
    ama gizlilik göstergesi yanmaz (mikrofon açılmaz) ✔.

### Özel hafıza elle kabul testleri (cihazda; Keystore Robolectric'te yok)

1. Ekran kilidi yokken "özel olarak hatırla x" → "kullanılamıyor"; genel hafızada da `x` yok.
2. Ekran kilidi varken aynı komut → "şifreli kaydettim"; `run-as` ile
   `no_backup/boru_ozel_hafiza.txt` incelenir, düz metin görünmez.
3. "ne hatırlıyorsun" özel içeriği göstermez, yalnızca sayısını söyler.
4. BÖRÜ İzinleri → Özel hafıza → kimlik doğrulama iptal edilirse hiçbir kayıt görünmez.
5. Doğrulama başarılıysa kayıtlar görünür; ekran görüntüsü alınamaz (FLAG_SECURE); ana ekrana
   dönülüp geri gelinince yeniden kilitlidir.
6. Yeni parmak izi eklendikten sonra kayıtlar hâlâ açılabilir (`setInvalidatedByBiometricEnrollment(false)`).

### Bulut elle kabul testleri (cihazda + kendi sunucunla)

Hazırlık: `server/ai` önüne TLS'li bir ters vekil kurulur; BÖRÜ İzinleri → "Sunucu
ayarları" ekranında `https://...` adresi, kullanıcı adı ve şifre girilir.

1. Yetki kapalıyken anlaşılmayan bir soru → "anlamadım"; sunucu günlüğünde istek **yok**.
2. Yetki açık → önizleme açılır, metin ve hedef sunucu doğru görünür; "Gönderme" → sunucu
   günlüğünde istek yok ✔.
3. "Gönder" → sunucunun yanıtı metin olarak görünür ✔; BÖRÜ İzinleri denetim kaydında
   "bulut gönderimi: <sunucu>" satırı vardır ✔.
4. Önizleme ekranı açıkken geri tuşu → istek silinir; aynı kimlikle `adb shell am start` →
   "geçerli değil" ✔.
5. Sunucu `{"answer": "..."}` yerine bir eylem gibi görünen metin döndürse bile cihazda
   hiçbir uygulama açılmaz ✔.
6. `http://` adres kaydedilmeye çalışılınca ayar ekranı reddeder ✔; yanlış şifre →
   "kullanıcı adı veya şifre yanlış" ✔; 3xx yönlendiren sunucu izlenmez ✔.
7. Uçak modunda gönderim → zaman aşımı/bağlantı hatası, çökme yok.
8. `adb shell dumpsys package tech.yildiz.turkos.boru | grep INTERNET` → boş;
   `tech.yildiz.turkos.boru.bulut` için `android.permission.INTERNET` var.

### Görüntü inceleme elle kabul testleri (cihazda)

1. Yetki kapalıyken "karekodu oku" → BÖRÜ onay penceresi; "Hayır" → kamera açılmaz.
2. İzin verilince sistem kamera uygulaması açılır; bir karekod çekilince içeriği görünür ✔.
   `run-as tech.yildiz.turkos.boru ls cache/goruntu` → boş ✔.
3. Bağlantı içeren karekod → "açmadım" uyarısı; tarayıcı açılmaz ✔.
4. Wi-Fi karekodu → ağ adı görünür, şifre görünmez ✔.
5. "bu resimde ne var" → fotoğraf seçici; seçilen fotoğrafın renkleri söylenir, "nesne tanıma
   henüz yok" denir ✔. Seçiciden geri dönülünce "bakmadım" ✔.
6. `dumpsys package tech.yildiz.turkos.boru` → `android.permission.CAMERA` ve depolama izni YOK.
7. 50 MP'lik bir fotoğraf seçilince uygulama çökmez (örnekleme ile küçültme).

### İsimle arama elle kabul testleri (cihazda)

1. "annemi ara" → BÖRÜ kişisel veri onayı; "Hayır" → rehber okunmaz ✔.
2. Onay → Android rehber izni sorulur; reddedilirse numara söyleme önerilir ✔.
3. Tek eşleşme → çevirici numarayla açılır, arama BAŞLAMAZ ✔.
4. Aynı adlı iki kişi → seçim listesi; seçilen numara çeviricide ✔.
5. BÖRÜ İzinleri → denetim kaydında "rehber ekranı" satırı ✔.

### Doğrudan arama elle kabul testleri (cihazda)

1. İlk "annemi ara" → (kişisel veri onayından sonra) "doğrudan arayayım mı?" sorusu ✔.
2. "İzin verme" → çevirici açılır; sonraki "ara" komutları bir daha sormaz ✔.
3. "İzin ver" → Android telefon izni → 3 sn geri sayım → arama başlar ✔.
4. Geri sayımda "İptal" ya da ana tuş → arama BAŞLAMAZ ✔.
5. BÖRÜ İzinleri'nden "doğrudan aramak" kapatılınca yeniden yalnızca çevirici ✔.

### Mesaj taslağı elle kabul testleri (cihazda)

1. "0555 111 22 33'e mesaj at Selam" → mesaj uygulaması numara ve "Selam" ile açılır, mesaj GİTMEZ ✔.
2. "anneme mesaj at Geliyorum" → kişisel veri onayı → rehber → taslak "Geliyorum" ile açılır ✔.
3. Aynı adlı iki kişi → "kime yazayım" listesi ✔.
4. "ahmete mesaj at beni ara" → arama başlamaz, metin "beni ara" ✔.

### Takvim elle kabul testleri (cihazda)

1. "bugün takvimimde ne var" → BÖRÜ kişisel veri onayı; "Hayır" → takvim okunmaz ✔.
2. Onay → Android takvim izni sorulur; reddedilirse "Takvim izni verilmedi" ✔.
3. Bugüne saatli ve tüm gün etkinlik ekle → ikisi de doğru günde, saatler yerel saatle ✔.
4. "yarın takvimimde ne var" bugünün etkinliğini göstermez ✔.
5. "takvime toplantı ekle" → desteklenmiyor; takvim değişmez ✔.

### V1 kabul testleri (Cuttlefish'te, elle sonra otomatik)

1. İmaj açılır; ilk açılışta sistem dili Türkçe, saat dilimi Europe/Istanbul.
2. HOME tuşu TÜRKOS Launcher'ı açar; Launcher3 imajda yoktur.
3. "kamera aç", "wifi ayarları", "saat kaç" beklenen sonucu verir.
4. "beni dinle", "rehberimi göster" izin penceresi açar; "Hayır" denince hiçbir şey olmaz.
5. `adb shell dumpsys package tech.yildiz.turkos.launcher` hiçbir tehlikeli izin göstermez.

## 5.2 Tehdit modeli (özet)

| Varlık | Tehdit | Önlem | Sürüm |
|---|---|---|---|
| Kişisel veriler, mikrofon, kamera | BÖRÜ'nün izinsiz erişimi | İzin kapısı (varsayılan ret), Android izinleri, denetim kaydı | V1 ✅ / V2 |
| Özel hafıza | BÖRÜ servisi veya kötü amaçlı uygulama tarafından okunması | Keystore anahtarı + kullanıcı kimlik doğrulaması zorunlu | V3 |
| BÖRÜ eylemleri | İstem enjeksiyonu (ör. bir web sayfası/mesajın modele komut vermesi) | Model yalnızca izin listesinden eylem seçer; hassas eylemler her seferinde onay; dış içerik "veri" olarak etiketlenir | V3 |
| BoruService | Başka uygulamaların servise bağlanıp eylem yaptırması | `signature` korumalı izin, her çağrıda `enforceCallingPermission`, çağıran paket denetim kaydında; SELinux alanı taslak | V2 ✅ (SELinux ⏳) |
| İzin onayı | İmzalı bir istemcinin kullanıcı yerine onay vermesi | AIDL'de onay yöntemi yok; onay yalnızca BoruService ekranında | V2 ✅ |
| Onay penceresi | Tapjacking (üstüne şeffaf pencere çizip "İzin ver"e bastırma) | `filterTouchesWhenObscured` | V2 ✅ |
| Eylem yanıtı | Bozuk/sahte yanıtla istenmeyen eylem, `tel:` ile MMI/USSD kodu çalıştırma | `Protokol.coz()` doğrulaması, numara yalnızca rakam, ACTION_DIAL (CALL_PHONE yok) | V2 ✅ |
| Mikrofon | Arka planda dinleme, sesin habersiz buluta gitmesi | Bas-konuş, ekran görünmezse iptal; ağ tanıma ayrı onay | V2 ✅ |
| Bulut | Verinin habersiz gönderilmesi, önizlenenden farklı metnin gitmesi, sunucunun cihazda eylem yaptırması, anahtar sızıntısı | Varsayılan kapalı hassas yetki + her gönderimde önizleme; metin servisin kuyruğundan, tek kullanımlık kimlikle; yanıt yalnızca bilgi; internet izni yalnızca ayrı `BoruBulut` APK'sında; yalnızca https, yönlendirme yok. Sunucu şifresi Keystore AES-GCM ile şifreli; Keystore yoksa kaydedilmez | V3 ✅ (Keystore cihazda ⏳) |
| Rehber | Rehberin izinsiz okunması, toplu dışarı aktarılması, rehberdeki USSD kodunun çeviriciye gitmesi | KISISEL_VERI + Android READ_CONTACTS (ikisi de kullanıcı onayı), yalnızca ad+numara sütunu, bellekte eşleştirme, saklama/ağ yok, `*`/`#` elenir, yalnızca çevirici açılır | V3 ✅ |
| Doğrudan arama | Yanlış duyulan komutla istenmeyen arama, ücretli numara, USSD kodu, Launcher'a telefon izni verilmesi | Ayrı hassas yetki (bir kez sorulur, ret kaydedilir); arama yalnızca BoruService ekranında, yetki yeniden denetlenir + CALL_PHONE; 3 sn iptal edilebilir geri sayım, ekrandan çıkınca iptal; numara yalnızca rakam; düşüşte yalnızca aynı numarayla çevirici | V3 ✅ |
| Mesaj taslağı | Habersiz SMS gönderimi (ücret, dolandırıcılık), metindeki sözcüklerle başka komut çalıştırma, rehber ekranından beklenmeyen eylem | SMS izni yok, yalnızca `ACTION_SENDTO` taslağı (gönderen kullanıcı); metin çözümlenmez, temizlenir ve sınırlanır; numara yalnızca rakam; Launcher yalnızca aynı metinli taslağı kabul eder | V3 ✅ |
| Takvim | Takvimin izinsiz okunması, ayrıntıların (konum, katılımcı) sızması, takvimin değiştirilmesi, başlıkla ekran sahteciliği | KISISEL_VERI + Android READ_CALENDAR, yalnızca başlık/zaman sütunları, yazma izni yok, saklama/ağ yok, başlıklar temizlenir, sonuç yalnızca bilgi | V3 ✅ |
| Kamera / fotoğraflar | Görüntünün izinsiz alınması, saklanması; karekoddaki zararlı bağlantının açılması | BÖRÜ'de CAMERA/depolama izni yok: sistem kamera uygulaması ve seçici, kullanıcı başlatır; KAMERA/DOSYA yetkisi her seferinde denetlenir; görüntü yalnızca bellekte, dosya hemen silinir; karekod içeriği yalnızca metin, bağlantı açılmaz, Wi-Fi şifresi gösterilmez | V3 ✅ |
| Sistem imajı | Kurcalanmış imaj/önyükleme | Android Verified Boot (AVB) kendi anahtarlarımızla, kilitli önyükleyici | V5 |
| Güncellemeler | Sahte veya eski (downgrade) güncelleme | İmzalı OTA, A/B bölümler, geri alma koruması (rollback index) | V5 |
| İmza anahtarları | Sızıntı | Çevrimdışı üretim, depoya asla girmez, CI gizli tarama | V1'den itibaren kural |
| Web arayüzü (`server/ai`) | Yetkisiz erişim, kaba kuvvet | HTTP Basic + gömülü şifre yok, hız sınırı, varsayılan 127.0.0.1 | ✅ (bu commit'te sertleştirildi) |

## 5.3 Güvenlik kontrol listesi (her sürüm öncesi)

- [ ] Yeni izin veya yetki eklendiyse `04-boru-entegrasyon-mimarisi.md` tablosu güncellendi
- [ ] Manifestte yeni tehlikeli izin yok veya gerekçesi yazıldı
- [ ] SELinux'ta `permissive` alan yok (V2+)
- [ ] Depoda gizli bilgi yok (anahtar, şifre, token) — CI gizli tarama yeşil
- [ ] Bağımlılık güvenlik taraması (pip-audit, Gradle bağımlılık denetimi) temiz
- [ ] Test anahtarlı imaj dağıtılmıyor
- [ ] Bulut varsayılanı hâlâ kapalı
- [ ] Denetim kaydı yeni eylemleri kapsıyor

## 5.4 Bu commit'te bulunan ve düzeltilen güvenlik sorunları

1. **Gömülü varsayılan web şifresi** (`server/ai/interfaces/web.py`: kullanıcı/şifre koda
   yazılıydı). Kaldırıldı; `BORU_PASS` yoksa her açılışta rastgele geçici şifre üretilir.
   Bunu doğrulayan bir test eklendi.
2. **API hata gövdesinin kullanıcıya sızması** (bulut hatasında sunucu yanıtının ilk 200
   karakteri gösteriliyordu). Artık yalnızca durum kodu gösteriliyor.
3. **Tarayıcı taklidi yapan User-Agent** (bulut isteği kendini Chrome olarak tanıtıyordu).
   Dürüst bir istemci adıyla değiştirildi.

4. **Boş binder ile çökme** (`BoruIstemcisi.onServiceConnected`): servis boş binder
   döndürürse başlatıcı `NullPointerException` ile çöküyordu — HOME uygulaması çökünce
   ana ekran döngüye girer. Robolectric testleri ilk çalıştırmada buldu; artık bağlantı
   kurulmamış sayılıyor (`onNullBinding` de ele alındı) ve bunu bir test sınıyor.

5. **API 33 gerektiren çağrı** (`InputStream.readNBytes`, BoruBulut yanıt okuması):
   minSdk 29 cihazlarda çökerdi. Lint yakaladı; sınırlı okuma döngüsüyle değiştirildi.

6. **Görüntü hiç okunamıyordu** (`GoruntuActivity.oku`): `inJustDecodeBounds` ile
   `BitmapFactory.decodeStream` her zaman `null` döndürür; kod bunu hata sayıyordu. Cihazda
   her görüntü "okunamadı" olurdu. Gerçek PNG çözen Robolectric testi (yerel grafik kipi) buldu.

> Not: Eski web şifresi Git geçmişinde durmaktadır. Bu şifre başka bir yerde de
> kullanıldıysa değiştirilmelidir.
