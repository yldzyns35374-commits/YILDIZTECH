# 4. BÖRÜ AI Entegrasyon Mimarisi

> BÖRÜ'nün TÜRKOS içinde nasıl çalıştığı, neye erişebildiği ve neye **erişemediği**.

## 4.1 İstek akışı

```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant L as Launcher (istemci)
    participant S as BoruService
    participant C as Çözümleyici + izin kapısı
    participant M as Zekâ motoru (V3)
    participant O as Onay ekranı (BoruService)
    K->>L: "WhatsApp'ı aç" (yazı ya da ses)
    L->>S: isle(metin) · AIDL
    S->>C: metin + servisin okuduğu uygulama listesi
    opt anlaşılamadı (V3)
        C->>M: metin
        M-->>C: izin listesinden bir eylem ya da "bilmiyorum"
    end
    alt izinli
        C-->>S: Yurut(UygulamaBaslat) + denetim kaydı
        S-->>L: Bundle
        L->>L: Protokol.coz() doğrular, ön planda yürütür
    else hassas ve onaysız
        C-->>S: OnayGerekli(yetki) + denetim kaydı
        S-->>L: Bundle
        L->>O: startActivityForResult
        O->>K: "BÖRÜ izin istiyor"
        K->>O: İzin ver (açık dokunuş)
        O->>C: kullaniciOnayladi() — onayı YALNIZCA bu ekran yazar
        O-->>L: RESULT_OK
        L->>S: isle(metin) yeniden
    end
```

V1'de bu akış Launcher'ın içindeydi. **V2'de** çözümleyici ve izin kapısı BoruService'e
taşındı; Launcher yalnızca istemci ve yürütücüdür.

## 4.2 Süreç modeli (sürümlere göre)

| Sürüm | BÖRÜ nerede çalışır | Neden |
|---|---|---|
| **V1** | Launcher içinde kütüphane | En basit çalışan prototip |
| **V2** ✅ | Ayrı **BoruService** APK'sı; AIDL arayüzü; Launcher ve asistan yüzeyi istemci | Tek beyin, çok yüzey; ayrı süreç = ayrı SELinux alanı |
| **V3** | BoruService + yerel çıkarım süreci (`boru_inference`, C++) | Model belleğini ve çökmelerini ana servisten yalıtmak |
| **V4** | BoruService ayrıcalıklı (privileged) + izin listesine alınmış sistem API'leri | Wi-Fi aç/kapa, pil/performans profilleri |

### V2'de uygulanan yapı ✅

```mermaid
flowchart LR
    subgraph L["TurkosLauncher (istemci)"]
        UI[Ana ekran + mikrofon]
        Y[Eylem yürütücü<br/>uygulama, ayar, alarm, çevirici]
        T[Sesli yanıt · tr-TR TTS]
    end
    subgraph B["BoruService (ayrı APK, ayrı süreç)"]
        S[BoruService<br/>IBoruService.Stub]
        O[IzinOnayActivity<br/>TEK onay yeri]
        V[SesliKomutActivity<br/>bas-konuş]
        I[IzinlerActivity<br/>geri alma + denetim kaydı]
        C[(boru-core<br/>çözümleyici + izin kapısı)]
    end
    UI -- "isle(metin) · AIDL" --> S --> C
    UI -- startActivityForResult --> O --> C
    UI -- startActivityForResult --> V --> C
    I --> C
    S -- Bundle yanıt --> Y
    V -- yanıt + tanınan metin --> Y
    Y --> T
```

Gerçek AIDL (`turkos/boru/protocol/aidl/.../IBoruService.aidl`):

```aidl
interface IBoruService {
    int protokolSurumu();
    Bundle isle(String metin);              // Protokol.kodla() ile düz anahtar/değer
    List<String> denetimKaydi(int sinir);
}
```

Taslaktan farkı (bilinçli güvenlik kararı): **`onayla()` yöntemi kaldırıldı.** Taslakta
istemci, kullanıcı adına onay verebiliyordu; yani imzalı herhangi bir TÜRKOS uygulaması
hata ya da kötüye kullanımla kullanıcıya sormadan mikrofon iznini açabilirdi. V2'de
onay yalnızca BoruService'in kendi `IzinOnayActivity` ekranında, kullanıcının dokunuşuyla
izin kapısına yazılır. İstemci yalnızca bu ekranı açabilir, sonucu değiştiremez.

Diğer savunmalar:
- Servise ve onay/ses ekranlarına `signature` korumalı `tech.yildiz.turkos.permission.BORU`
  izni olmadan erişilemez. Servis her çağrıda izni ayrıca denetler
  (`enforceCallingPermission`) ve çağıranın paket adını denetim kaydına yazar.
- Uygulama listesini servis kendisi okur; istemcinin gönderdiği listeye güvenmez.
- Komut uzunluğu 500 karakterle sınırlı.
- İstemci, gelen yanıtı `Protokol.coz()` ile doğrular: bilinmeyen eylem, geçersiz paket
  adı, aralık dışı saat, rakam dışı karakter içeren telefon numarası (`*#06#` gibi
  MMI/USSD kodları) → yanıt reddedilir, hiçbir şey yürütülmez.
- Onay ve ses ekranlarında `filterTouchesWhenObscured`: üstte başka bir pencere varken
  "İzin ver" dokunuşu yok sayılır (tapjacking koruması).

## 4.3 Yetki modeli

| Yetki | Hassas | Varsayılan | Örnek |
|---|---|---|---|
| `UYGULAMA_ACMA` | hayır | açık | "kamerayı aç" |
| `AYAR_ACMA` | hayır | açık | "wifi ayarları" |
| `ALARM_KURMA` | hayır | açık | "7'de alarm kur", "5 dakikalık zamanlayıcı" (V2) |
| `MEDYA_KONTROL` | hayır | açık | "müziği durdur", "sesi kıs" (V2) |
| `ARAMA` | hayır | açık | "112'yi ara": yalnızca çevirici açılır, aramayı kullanıcı başlatır (V2) |
| `MIKROFON` | **evet** | kapalı | sesli komut (V2) |
| `KAMERA` | **evet** | kapalı | "karekodu oku", "kamerayla bak": sistem kamera uygulamasıyla çekilen görüntüyü incelemek (V3) |
| `KISISEL_VERI` | **evet** | kapalı | "annemi ara": rehberde isimle arama (V3); "rehberimi göster" |
| `DOSYA` | **evet** | kapalı | "bu resimde ne var": kullanıcının seçicide seçtiği TEK fotoğrafı incelemek (V3) |
| `AG_SES_TANIMA` | **evet** | kapalı | Cihaz üstü Türkçe tanıma yoksa sesin ağ tabanlı tanıyıcıya gitmesi (V2) |
| `BULUT` | **evet** | kapalı | Anlaşılmayan soruyu kullanıcının kendi BÖRÜ sunucusuna sormak; her gönderimde ayrıca önizleme (V3) |

Kurallar (V1'de kodda uygulanmış ve test edilmiştir):
- Hassas yetki için kayıt yoksa sonuç **ret**tir.
- Hassas yetkiyi yalnızca kullanıcı arayüzündeki açık onay açar; BÖRÜ'nün kendisi açamaz.
- Her `kontrol`, `onay`, `geri al` denetim kaydına yazılır.
- Launcher'da hiçbir tehlikeli Android izni yoktur. Mikrofon iznini (`RECORD_AUDIO`)
  yalnızca BoruService ister. İlk sesli komutta önce BÖRÜ'nün, sonra Android'in onay
  penceresi gösterilir.

Kullanıcının ızgaradaki bir simgeye dokunması BÖRÜ eylemi değildir, doğrudan kullanıcı
eylemidir; izin kapısından geçmez.

## 4.4 Zekâ motoru (V3)

- **Yerel model:** mobilde çalışabilen, Türkçe destekli küçük bir dil modeli, nicemlenmiş
  (4-bit) olarak. Çıkarım altyapısı adayları: **llama.cpp** (GGUF) veya **ONNX Runtime**
  (GenAI). Seçim, referans cihazda ölçülen gecikme, bellek ve pil tüketimine göre
  yapılacak; şu an hiçbir model doğrulanmadı.
- **Niyet modeli** ✅ *(kodda, testli; cihazda ölçülmedi)*: `boru/core/.../model/NiyetModeli.kt`.
  Plandan sapma: ONNX yerine **saf Kotlin çok terimli Naive Bayes** (kelime + kelime içi harf
  üçlüleri). Gerekçe: yerel çalışma zamanı gerektirmez, ikili model dosyası yoktur, eğitim
  verisi (`niyet_egitim.tsv`, ~260 cümle) okunabilir ve APK'nın içindedir. Model ilk
  kullanımda milisaniyeler içinde eğitilir. `YerelModel` arayüzüyle bağlanır, yani çıktısı
  aynı araç sözleşmesinden ve izin kapısından geçer.
  - Model **yalnızca niyeti** seçer. Saat, süre ve numara kuralla çıkarılır; çıkarılamazsa
    eylem yoktur (model sayı uyduramaz). Uygulama adı cümleden alınır ve yalnızca kurulu
    uygulamalarla eşlenir.
  - Üç kapı: eğitilmiş "anlamadım" sınıfı; olasılık eşiği (0,9); kelimelerin en az yarısı
    tanınmalı. Parametreler yalnızca eğitim verisinde **5 katlı çapraz doğrulamayla** seçildi:
    alan dışında yanlış eylemi en aza indiren ayar (doğruluk %59, alan dışında yanlış eylem
    4/40).
  - **Ayrılmış küme** (model yazılmadan önce yazıldı, 66 cümle): yalnız kurallar 37 (%56) →
    kurallar + model 57 (%86); alan dışı 15 soruda yanlış eylem **0**. Alan içinde 3 yanlış
    eylem: 2× "durdur" → "oynat", 1× Chrome → Wi-Fi ayarı. Hatalı cümleler eğitime taşındı,
    yerlerine 10 yeni cümle eklendi; bunların ilk ölçümü 8/10, alan dışında yanlış eylem 0/2.
    Bu ölçüm bir kural hatasını da buldu ("buçuğa"), düzeltildi.
  - **Sınırlar:** iki küme de aynı geliştirici tarafından yazıldı; gerçek kullanıcı cümleleriyle
    ölçülmedi. "Duraklat/oynat" karışması bilinen zayıflıktır. Modelin yanlış eylemi en kötü
    ihtimalle zararsız bir eylemdir (yanlış ayar ekranı, müzik çalma). Hassas işlemler yine
    onay ister; numara ve saat cümlede yoksa üretilemez.
- **Araç çağırma sözleşmesi** ✅ *(kodda, testli; gerçek model henüz yok)*: model serbest
  metin eylem üretemez; yalnızca `{"arac": "<izin listesindeki ad>", "parametreler": {...}}`
  biçiminde bir seçim yapar (`boru/core/.../model/AracSozlesmesi.kt`). Çıktı kısıtlı bir JSON
  ayrıştırıcıyla (dizi/ondalık yok, uzunluk ve derinlik sınırlı, yinelenen anahtar reddi)
  okunur ve şemaya göre doğrulanır. Bilinmeyen araç, eksik/fazla parametre, aralık dışı değer
  ya da JSON etrafında metin olursa "anlayamadım" denir. Model paket adı veremez; uygulama
  yalnızca kurulu uygulamalar arasında adla eşlenir. Doğrulanan araç bir `Komut`'a çevrilir
  ve kural çözümleyicinin komutlarıyla **aynı izin kapısından** geçer. Denetim kaydında
  "(model)" olarak işaretlenir.
- **Sıra:** önce deterministik kural çözümleyici; yalnızca o anlamazsa model çağrılır.
  `YerelModel` arayüzünün varsayılanı `ModelYok`'tur. Modele giden metin 500 karakterle
  sınırlıdır; model hatası BÖRÜ'yü düşürmez. Çalışma zamanı, çıktıyı dilbilgisiyle
  kısıtlamalıdır (llama.cpp GBNF); koddaki doğrulama ikinci savunma hattıdır.
- **Bulut:** varsayılan kapalı. Kullanıcı açarsa, her bulut isteğinden önce hangi verinin
  gönderileceği gösterilir; özel hafıza **asla** buluta gönderilmez.

## 4.5 Hafıza ✅ kodda (çekirdek testli; Keystore kısmı cihazda doğrulanmadı)

| Bölüm | İçerik | Koruma | BÖRÜ okuyabilir mi? |
|---|---|---|---|
| Genel hafıza | "hatırla: …", "unutma: …", "not al …" | BoruService özel dizini (`noBackupFilesDir`, yedeğe girmez) + Android dosya tabanlı şifreleme | Evet; "ne hatırlıyorsun" ile gösterir |
| Özel hafıza | "özel olarak hatırla …", "gizlice hatırla …" | Kayıt başına AES-256-GCM; AES anahtarı Keystore RSA-2048 **açık** anahtarıyla sarılı (OAEP) | **Hayır.** Yalnızca yazabilir ve sayabilir |

**"BÖRÜ AI bile özel hafızaya yetkisiz erişemez" kuralı nasıl sağlanıyor:**
1. **Tür düzeyinde:** `BoruAsistan` özel hafızayı yalnızca `OzelHafizaYazici` arayüzüyle görür
   (`ekle`, `sayi`). Bu arayüzde okuma yöntemi yoktur; şifreli veriye bile erişemez.
2. **Kriptografik olarak:** BÖRÜ yalnızca açık anahtarla şifreler. Çözmek için Android
   Keystore'daki özel anahtar gerekir. Bu anahtar dışarı çıkarılamaz ve yalnızca kullanıcı
   kimliğini doğruladıktan sonraki 30 saniye içinde kullanılabilir (parmak izi/yüz ya da cihaz
   PIN/deseni). Ekran kilidi yoksa anahtar üretilmez ve özel hafıza kapalı kalır. Bu durumda
   özel bilgi genel hafızaya da **yazılmaz**.
3. **Arayüzde:** Çözme kodu yalnızca `OzelHafizaActivity`'de çalışır. Bu ekran dışa açık
   değildir, yalnızca "BÖRÜ İzinleri" ekranından açılır ve BiometricPrompt başarılı olunca
   çözer. `FLAG_SECURE` ile ekran görüntüsü alınamaz; ekrandan çıkılınca çözülmüş metin silinir.

**Bilinen sınırlar (dürüst not):**
- Süre sınırlı Keystore anahtarlarında telefonun kilidini açmak da kimlik doğrulaması sayılır.
  Kriptografik pencere bu yüzden "son 30 sn'de kilit açıldıysa" demektir. Kod düzeyindeki
  sınır (yalnızca kendi doğrulama penceremizden sonra çözme) bunu kapatır, ama kötü niyetli
  bir BoruService sürümü bunu atlayabilirdi. İşlem başına doğrulama (CryptoObject) her kayıt
  için ayrı onay isteyeceğinden şimdilik seçilmedi. V3'te tek bir sarılı ana anahtar
  tasarımıyla yeniden değerlendirilecek.
- Kayıt sayısı (dosyadaki satır sayısı) şifreli değildir; içerik ve zaman şifrelidir.
- Root yetkisi olan bir saldırgan, kimlik doğrulama penceresinde Keystore'u kullanabilir.
  Bu, Android güvenlik modelinin dışındadır.
- Tüm hafızayı silme sesle yapılamaz; yalnızca ekrandaki düğmeyle, onay penceresinden sonra yapılır.

## 4.6 Öğrenme ve güvenli kendini geliştirme

1. **Kullanıcı onaylı öğrenme** ✅ *(kodda, testli)*: BÖRÜ yalnızca kullanıcının açıkça
   söylediğinden öğrenir. Arka planda gözlem yapmaz.
   - **Hafızadan yanıt:** "hatırla: annemin doğum günü 5 Mayıs" → "annemin doğum günü ne zaman?"
     sorusuna kayıt aynen gösterilir. Yalnızca soru biçimli cümlelerde ve yalnızca genel
     hafızada aranır; içerik kelimelerinin yarısından fazlası eşleşmezse yanıt yoktur
     (uydurma yok). Sıra: kural çözümleyici → hafıza → yerel model.
   - **Kısayollar:** "öğret: iş = slack aç" ya da "iş dediğimde slack aç". Kısayol yalnızca
     metin genişletmesidir. Genişleyen komut kural çözümleyiciden ve **aynı izin kapısından**
     geçer, denetimde "(kısayol: iş)" olarak görünür. Var olan bir komut gölgelenemez
     ("saat kaç" yeniden tanımlanamaz). Hedef öğretme, silme ya da anlaşılmayan bir komut
     olamaz. Genişletme tek adımdır; en fazla 50 kısayol tutulur.
   - Öğrenilen her şey "BÖRÜ İzinleri" ekranında listelenir ve silinebilir. Sesle de
     silinebilir ("kısayolu sil iş", "sütü unut").
2. **Alışkanlık öğrenme (V4):** varsayılan kapalı; açıldığında yalnızca cihazda, toplu
   istatistik olarak (ör. "sabah 8'de genelde haritalar açılıyor"), ham içerik saklanmaz.
3. **Kendini geliştirme sınırı:** BÖRÜ kendi kodunu veya izin listesini **değiştiremez**.
   Önerdiği iyileştirmeler (yeni kural, yeniden eğitilmiş model) şu yoldan geçer:
   öneri → izole ortamda değerlendirme → otomatik testler → geliştirici incelemesi →
   imzalı sürüm → OTA. Model dosyaları da imzalıdır; imzası tutmayan model yüklenmez.

## 4.6.1 İsteğe bağlı bulut bağlantısı (V3) ✅ kodda, testli; cihazda ve gerçek sunucuyla doğrulanmadı

BÖRÜ'nün anlamadığı bir cümle, kullanıcı isterse **kullanıcının kendi** BÖRÜ sunucusuna
(`server/ai`, `POST /ask`) sorulabilir. Tasarımın ilkesi: hiçbir şey kullanıcı onu
**görmeden ve tek tek onaylamadan** cihazdan çıkmaz.

```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant L as Launcher
    participant S as BoruService (INTERNET izni YOK)
    participant O as Önizleme (BoruService)
    participant B as BoruBulut (yalnızca INTERNET)
    participant Y as Kullanıcının sunucusu (https)
    K->>L: "kuantum bilgisayar nedir"
    L->>S: isle(metin)
    S->>S: kural + hafıza + model anlamadı; BULUT yetkisi açık mı?
    S-->>L: BulutOnizleme(kimlik) — metin kuyrukta, 5 dk, tek kullanımlık
    L->>O: kimlik (metin taşınmaz)
    O->>K: gidecek metnin TAMAMI + hedef sunucu + kişisel bilgi uyarısı
    K->>O: Gönder
    O->>S: yetkiyi yeniden denetle + denetim kaydı
    O->>B: sor(metin) · IBoruBulut (BORU_BULUT signature izni)
    B->>Y: POST /ask {"text": ...} · Basic auth · yönlendirme izlenmez
    Y-->>B: {"answer"/"reply": ...}
    B-->>O: yanıt
    O-->>L: Yanit.Bilgi — yalnızca metin
```

- **Varsayılan kapalı, iki kat onay:** `BULUT` hassas yetkisi yalnızca "BÖRÜ İzinleri"
  ekranından açılır. Açık olsa bile **her** gönderim ayrıca önizleme ekranında "Gönder"e
  dokunmayı gerektirir; yetki gönderim anında yeniden denetlenir.
- **Ayrı APK:** İnternet izni yalnızca `BoruBulut`'tadır. BoruService ve Launcher'ın
  internet izni yoktur. BoruBulut yalnızca `tech.yildiz.turkos.boru` paketinin çağrılarını
  kabul eder; servis ve ayar ekranı `BORU_BULUT` (signature) iznisiz açılamaz.
- **Önizlenen = gönderilen:** Gidecek metin istemciden değil BoruService'teki kuyruktan
  okunur; istemci yalnızca 128 bitlik rastgele bir kimlik taşır. İstek tek kullanımlıktır;
  "Gönderme" de isteği siler. Yalnızca kullanıcının cümlesi gider (en çok 500 karakter);
  hafıza, uygulama listesi, konum veya cihaz bilgisi gitmez.
- **Kişisel bilgi uyarısı:** e-posta, IBAN, T.C. kimlik ve telefon numarası benzeri
  diziler önizlemede uyarı olarak gösterilir. Bu bir **uyarıdır, filtre değildir**; karar
  kullanıcınındır.
- **Yanıt yalnızca bilgidir:** Sunucudan gelen yanıt asla eyleme dönüşmez. Önizleme her zaman
  `Yanit.Bilgi` döndürür; Launcher bu istekte eylem içeren bir yanıtı reddeder (testli).
  Böylece ele geçirilmiş bir sunucu cihazda uygulama açamaz, numara çeviremez.
- **Taşıma:** yalnızca `https` (`usesCleartextTraffic=false`, adreste kullanıcı bilgisi,
  sorgu veya parça reddedilir), yönlendirme izlenmez, 10 sn zaman aşımı, yanıt en çok
  16 KB okunur, sunucu hata gövdesi kullanıcıya gösterilmez.
- **Kimlik bilgisi:** sunucu kullanıcı adı/şifresi BoruBulut'un özel uygulama depolamasında
  (SharedPreferences, `allowBackup=false`) tutulur. Şifre **düz metin saklanmaz**: Android
  Keystore'daki çıkarılamaz bir AES-256-GCM anahtarıyla (`boru_bulut_sifre`) şifrelenir.
  Keystore kullanılamıyorsa şifre hiç kaydedilmez ve kullanıcıya söylenir. Eski sürümden kalan
  düz metin şifre ilk okumada şifrelenip silinir. Anahtar kullanıcı doğrulaması istemez (şifre
  her istekte gerekir); bu nedenle kilidi açık, kök erişimli bir cihazda saldırgan uygulama
  adına çözdürebilir. Bu kalan risk kabul edilmiştir. Keystore'un gerçek cihazda çalışması
  doğrulanmadı (Robolectric Keystore'u taklit etmez; testler sahte kasayla).
- **Kullanıcıya açıklama:** Önizleme, sunucunun soruyu kendi ayarına göre başka bir yapay
  zekâ hizmetine iletebileceğini söyler. Bu, kullanıcının sunucusundaki ayardır; TÜRKOS
  bunu denetleyemez.
- **Sunucu tarafı:** `server/ai` varsayılan olarak `127.0.0.1` üzerinde HTTP dinler. Telefondan
  erişmek için önüne TLS sonlandıran bir ters vekil (ör. Caddy/nginx) konmalıdır; düz HTTP
  adresi ayar ekranında reddedilir.

## 4.7 Sesli iletişim (V2) ✅ uygulandı, cihazda doğrulanmadı

Akış `SesTanima.karar()` ile yönetilir (saf Kotlin, birim testli):

```mermaid
flowchart TD
    A[Mikrofon düğmesi] --> B{BÖRÜ MIKROFON onayı?}
    B -- yok --> B1[BÖRÜ onay penceresi] --> B
    B -- var --> C{Android RECORD_AUDIO?}
    C -- yok --> C1[Android izin penceresi] --> C
    C -- var --> D{Cihaz üstü Türkçe?}
    D -- var --> E[Cihaz üstü tanıma<br/>ses cihazdan çıkmaz]
    D -- yok --> F{Tanıma hizmeti var mı?}
    F -- yok --> X[Bu cihazda konuşma tanıma yok]
    F -- var --> G{AG_SES_TANIMA onayı?}
    G -- yok --> G1[Ayrı onay: ses internete gidecek] --> G
    G -- var --> H[Ağ tabanlı tanıma]
    E -- dil hatası --> F
    E & H --> R[BÖRÜ çekirdeği işler → yanıt Launcher'a]
```

- **Dil:** `tr-TR`. Android 13+ cihazlarda `checkRecognitionSupport` ile kurulu cihaz
  üstü diller sorulur. Android 12'de cihaz üstü tanıyıcı denenir, dil hatası gelirse ağ
  moduna (ayrı onayla) geçilir. Android 10–11'de cihaz üstü API yoktur.
- **Bas-konuş:** mikrofon yalnızca sesli komut penceresi görünürken açıktır; pencere
  arka plana düşerse dinleme iptal edilir. Ses kaydedilmez, saklanmaz.
- **Sesli yanıt:** Launcher, sesli sorulan komutun yanıtını Android `TextToSpeech` ile
  `tr-TR` olarak okur. Cihazda Türkçe ses yoksa yalnızca yazılı yanıt gösterilir.
- **Kapsam dışı (V3+):** "Hey BÖRÜ" gibi sürekli dinleme; açık kaynak Türkçe modelle
  (Vosk / whisper.cpp) tamamen yerel tanıma (cihaz üstü hizmeti olmayan cihazlar için).

## 4.8 Asistan paneli (V2) ✅ uygulandı, cihazda doğrulanmadı

Güç veya ana ekran tuşuna uzun basınca ekranın altında BÖRÜ paneli açılır
(`TurkosLauncher` → `AsistanPaneliActivity`). Kulaklık düğmesine uzun basma
(`VOICE_COMMAND`) da aynı paneli açar.

**Neden `ACTION_ASSIST`, neden `VoiceInteractionService` değil:** Android'in tam asistan API'si
(`VoiceInteractionService`), meta verisinde bir `recognitionService` de zorunlu tutar (AOSP
`VoiceInteractionServiceInfo`: "No recognitionService specified"). Kullanıcı bu asistanı
seçince sistemin varsayılan konuşma tanıyıcısı da o hizmete geçer. BÖRÜ'nün kendi tanıması
dahil, `SpeechRecognizer` kullanan her uygulama BÖRÜ'nün tanıyıcısına yönlenirdi. Bunun
için tam bir tanıma motoru (V3, yerel model) gerekir. Android'in asistan rolü,
`ACTION_ASSIST` etkinliği sunan uygulamaları da kabul eder. Bu yol V2'nin ihtiyacını ek
karmaşıklık olmadan karşılar. Ekran içeriğini okuma ("bu ekranda ne var?") bilinçli olarak
YOKTUR. Bu, ancak ayrı bir onay modeliyle V3'te ele alınabilir.

**Güvenlik:**
- Etkinlik dışa açıktır; herhangi bir uygulama paneli açabilir. Bu yüzden panel **mikrofonu
  kendiliğinden açmaz**. Dinleme yalnızca kullanıcı mikrofon düğmesine dokununca başlar
  (düğme `filterTouchesWhenObscured` ile korunur). Ardından BoruService'in olağan onay ve
  izin akışı işler.
- Komutun sonucu paneli başlatan uygulamaya dönmez. Panel eylemi kendisi, kullanıcının
  gözü önünde yürütür.
- Ana ekran ve panel aynı `BoruOturumu` sınıfını kullanır. Onay akışı, bozuk yanıtta
  eylemsizlik ve ön planda yürütme tek yerde tanımlıdır.

**Varsayılan:** TÜRKOS imajında `config_defaultAssistant` katmanıyla varsayılan asistan
olarak ayarlanır (`aosp/device/turkos/common/overlay`). Kullanıcı Ayarlar → Varsayılan
uygulamalar → Dijital asistan bölümünden değiştirebilir. Standart Android'de TÜRKOS
Launcher kuruluysa aynı menüden elle seçilebilir. **Uzun basma davranışı cihaz ve sürüm
ayarlarına bağlıdır; cihazda denenmedi.**

## 4.9 Görüntü inceleme (V3, ilk adım) ✅ kodda, testli; cihazda doğrulanmadı

Kullanıcı başlatır ("karekodu oku", "kamerayla bak", "bu resimde ne var"). BÖRÜ görüntüyü
kendisi almaz:

- **Kamera:** sistemin kamera uygulaması açılır, kullanıcı çeker. Fotoğraf, BoruService'in
  dışa kapalı sağlayıcısındaki tek bir dosyaya, yalnızca o çekim için verilen geçici URI
  izniyle yazılır. **BoruService'in `CAMERA` izni yoktur.**
- **Galeri:** sistemin fotoğraf seçicisi (Android 13+ `ACTION_PICK_IMAGES`) açılır, kullanıcı
  tek bir fotoğraf seçer. **Depolama izni yoktur**; BÖRÜ yalnızca seçilen fotoğrafı görür.
- Yetki: kamera için `KAMERA`, galeri için `DOSYA` (hassas, varsayılan kapalı). Görüntü
  ekranında yetki **yeniden** denetlenir ve denetim kaydına yazılır. Birinin onayı diğerini açmaz.
- Görüntü yalnızca bellekte incelenir (en çok 1600 piksel kenara küçültülür), saklanmaz,
  ağa gitmez. Kamera dosyası inceleme biter bitmez silinir (vazgeçilince de).
- **Yapabildikleri:** karekod ve barkod okuma (ZXing; QR, Data Matrix, Aztec, EAN, UPC,
  Code 128/39), baskın renkler, karanlık görüntü uyarısı.
- **Yapamadıkları:** nesne, yüz ve sahne tanıma; yazı okuma (OCR). Bunlar cihaz üstü bir ML
  çalışma zamanı (ör. TFLite/ONNX) ve model dosyası ister. Referans cihazda (Redmi Note 12
  Pro 5G) gecikme ve bellek ölçülmeden eklenmeyecek. Kullanıcıya her seferinde "nesne tanıma
  ve yazı okuma henüz yok" denir.
- **Karekod içeriği güvenilmez veridir:** yalnızca metin olarak gösterilir. Bağlantı, `tel:`,
  `intent:` vb. **açılmaz**, "açmadım, adresi kontrol et" denir. Wi-Fi karekodunun şifresi
  gösterilmez. Görünmez/yön değiştiren Unicode karakterler atılır, metin 300 karakterle
  sınırlanır. Sonuç her zaman `Yanit.Bilgi`'dir. Launcher bu istekte eylem içeren bir sonucu
  reddeder (testli).
- Renk adları kaba bir HSV eşlemesidir. Gerçek fotoğraflarda ışığa duyarlıdır, kalibre edilmedi.

## 4.10 İsimle arama (V3) ✅ kodda, testli; cihazda doğrulanmadı

"annemi ara", "Ahmet'i ara", "Zeynep Yılmaz'ı ara":

1. Çekirdek `KISISEL_VERI` yetkisini ister (hassas, varsayılan kapalı). Onaylanınca Launcher,
   BoruService'in `RehberActivity` ekranını açar. Yetki orada **yeniden** denetlenir ve kaydedilir.
2. Android'in `READ_CONTACTS` izni **yalnızca bu ekranda** ve BÖRÜ onayından **sonra** istenir.
   Rehbere yazma izni yoktur.
3. Rehberden yalnızca **ad ve numara** sütunları okunur. Eşleştirme cihazda yapılır
   (`RehberEslestirme`: Türkçe ekler çıkarılır, "ahmedi" → "ahmet", "zeynebi" → "zeynep").
   Hiçbir şey saklanmaz, ağa gitmez.
4. Tek eşleşmede çevirici numarayla açılır (`ACTION_DIAL`): **aramayı kullanıcı başlatır**.
   Birden çok eşleşmede kullanıcı listeden seçer. Eşleşme yoksa bilgi verilir.
5. `*` veya `#` içeren rehber numaraları (USSD/MMI) elenir. Uluslararası numaralar için
   yalnızca baştaki `+` kabul edilir. Launcher bu ekrandan çevirici ya da doğrudan arama dışında
   bir eylem kabul etmez (testli).

### 4.10.1 Doğrudan arama ✅ kodda, testli; cihazda doğrulanmadı

Kullanıcı isteği: "ara dediğimde arasın". Varsayılan hâlâ yalnızca çeviricidir; doğrudan arama
ayrı bir hassas yetkidir (`ARAMA_BASLATMA`):

1. İlk "… ara" komutunda BÖRÜ bir kez sorar. "İzin ver" → bundan sonra doğrudan arar.
   "İzin verme" **kaydedilir** (`IzinKapisi.kullaniciReddetti`), aynı komut çeviriciyle sürer ve
   bir daha sorulmaz. BÖRÜ İzinleri ekranından her an değiştirilebilir.
2. Arama BoruService'in `AramaActivity` ekranında yapılır: yetki **yeniden** denetlenir, Android'in
   `CALL_PHONE` izni yalnızca burada istenir. Launcher'da telefon izni yoktur.
3. **3 saniyelik geri sayım** ve büyük bir "İptal" düğmesi: yanlış duyulan bir komutun yanlış
   kişiyi araması önlenebilir. Kullanıcı ekrandan çıkarsa (ana tuş, gelen arama) arama başlamaz.
4. Yetki ya da telefon izni yoksa veya arama başlatılamazsa çevirici **aynı numarayla** açılır;
   Launcher başka bir numarayı kabul etmez (testli). Numara yalnızca rakamdır: `*#06#` gibi
   kodlar çalıştırılamaz. Acil numaralarda Android çeviriciyi açar.

## 4.11 Takvim okuma (V3) ✅ kodda, testli; cihazda doğrulanmadı

"bugün takvimimde ne var", "yarınki randevularım", "öbür gün ajandamda ne var",
"bu hafta etkinliklerim neler":

1. Çekirdek gün aralığını kuralla çıkarır (bugün/yarın/öbür gün; "bu hafta" = önümüzdeki 7 gün)
   ve `KISISEL_VERI` yetkisini ister. Niyet modelinden gelen gün bilgisiz takvim isteği "bugün" sayılır.
2. Onaylanınca Launcher BoruService'in `TakvimActivity` ekranını açar. Yetki orada **yeniden**
   denetlenir, ardından Android'in `READ_CALENDAR` izni istenir. Takvime yazma izni yoktur;
   "takvime ekle/sil/iptal et" komutları "desteklenmiyor" yanıtı alır.
3. `CalendarContract.Instances` tablosundan yalnızca **başlık, başlangıç, bitiş, tüm gün**
   sütunları okunur. Konum, katılımcı ve açıklama okunmaz. Hiçbir şey saklanmaz, ağa gitmez.
4. `TakvimOzeti` (çekirdek, testli) etkinlikleri seçili günlere süzer ve Türkçe bir liste yapar.
   Tüm gün etkinlikleri Android'de UTC gece yarısıyla saklandığı için tarihleri UTC'de
   değerlendirilir; böylece İstanbul'da (UTC+3) bir gün kayması olmaz. En çok 10 satır gösterilir.
   Başlıklardaki denetim ve yön değiştiren karakterler temizlenir.
5. Sonuç **yalnızca bilgidir**: Launcher bu ekrandan gelen eylem içeren bir yanıtı yürütmez (testli).

## 4.12 Mesaj taslağı (V3) ✅ kodda, testli; cihazda doğrulanmadı

"anneme mesaj at geliyorum", "Ahmet'e mesaj gönder: yoldayım", "anneme yoldayım diye mesaj at",
"0555 111 22 33'e mesaj yaz selam":

1. BÖRÜ **mesaj göndermez**. Yalnızca mesaj uygulaması alıcı ve metinle açılır
   (`ACTION_SENDTO`, `smsto:`); göndermeyi kullanıcı yapar. `SEND_SMS` izni yoktur.
2. Metin kullanıcının **özgün yazımıyla** alınır (büyük harf, Türkçe harfler korunur). Metnin içi
   komut olarak çözümlenmez: "ahmete mesaj at beni ara" bir arama başlatmaz.
   Denetim ve yön değiştiren karakterler atılır, en çok 300 karakter.
3. Alıcı numaraysa yetki `MESAJ_TASLAGI` (hassas değil; yalnızca taslak). Alıcı bir adsa rehber
   gerekir: `KISISEL_VERI` onayı → `RehberActivity` (4.10) aynı eşleştirmeyle kişiyi bulur ve
   mesaj taslağı döner.
4. Launcher rehber ekranından yalnızca **istediği türde** sonucu kabul eder: mesaj istendiyse
   **aynı metinli** mesaj taslağı, arama istendiyse yalnızca çevirici (testli). Launcher yeniden
   oluşturulursa bekleyen metin kaybolur ve sonuç güvenli tarafta reddedilir.
5. Mesaj **okuma** yoktur ("mesajlarımı göster" hâlâ "henüz geliştirilmedi" yanıtı alır).

## 4.13 El feneri (V3) ✅ kodda, testli; cihazda doğrulanmadı

"feneri aç", "el fenerini yak", "flaşı kapat": Launcher arka kameranın flaşını
`CameraManager.setTorchMode` ile açar/kapatır (yoksa flaşlı ilk kamera). **Kamera izni gerekmez,
kamera açılmaz, görüntü alınmaz.** Yetki `FENER` (hassas değil). Flaş yoksa ya da kamera başka bir
uygulamadaysa Türkçe bilgi verilir. Not: Android, feneri açan uygulamanın süreci kapanırsa feneri
kapatabilir; Launcher ana ekran olduğu için genellikle açık kalır (cihazda ölçülecek).

