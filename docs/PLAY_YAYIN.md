# BÖRÜ'yü Google Play'de yayımlama

Bu rehber, Play sürümünün (`play` flavor) yayına hazırlanmasını adım adım anlatır.
Kodla ilgili kısımlar hazır; Play Console adımlarını hesap sahibi yapar.

## Play sürümü neyi farklı yapar

| | `tam` (dışarıdan kurulan APK) | `play` (Google Play) |
|---|---|---|
| Kendini geliştirme (OLS-5) | Açık (hibrit) | **Kapalı**: tarama var, kod değişikliği yok (Play: uygulama kendi kodunu Play dışında değiştiremez) |
| Sunucu modu (Tailscale) | Var | Yok (ön plan servisi, açılışta başlama, pil istisnası izinleri yok) |
| Cihaz eşleştirme menüsü | Var | Yok |
| İzinler | İnternet + sunucu modu izinleri | İnternet, bildirim (hatırlatıcı ve zamanlanmış görev), açılışta alarmları yeniden kurma, biyometrik kilit |
| Başlıktaki onay rozeti (✔) | Var | Yok (Play'de yanıltıcı sayılabilir) |
| Bu cevabı bildir (⚑) | Var | Var (form tanımlıysa geliştiriciye gider) |
| İlk açılış ekranı ve gizlilik | Var | Var |
| Hedef SDK | 36 | 36 (Play zorunluluğu: 31 Ağustos 2026'dan beri API 36) |

Derleme:

```bash
cd android
./gradlew bundlePlayRelease -PboruBildirimFormu="https://docs.google.com/forms/d/e/<kimlik>/formResponse|entry.<cevap>|entry.<neden>|entry.<soru>"
# Çıktı: app/build/outputs/bundle/playRelease/app-play-release.aab
./gradlew assembleTamRelease   # kendi telefonun için tam sürüm APK
```

`versionCode` her yüklemede artmalı: `app/build.gradle.kts` içindeki `androidBuild`
sayısını bir artır (pyproject sürümü değişince 1'e döner).

## 1. Bildirim formu (yapay zekâ içerik kuralı)

Play, üretken yapay zekâ kullanan uygulamaların kullanıcının uygunsuz cevabı uygulamadan
çıkmadan **geliştiriciye** bildirebilmesini ister. BÖRÜ'nün sunucusu olmadığı için
bildirimler bir Google Formu'na gider:

1. forms.google.com → boş form. Üç "Kısa yanıt / Paragraf" sorusu: **Cevap**, **Neden**, **Soru**.
2. ⋮ → **Önceden doldurulmuş bağlantı al** → her alana bir şey yaz → bağlantıyı kopyala.
   Bağlantıdaki `entry.123456` gibi üç numarayı sırayla not et.
3. Formun adresindeki `/viewform` kısmını `/formResponse` yap.
4. Derlemede `-PboruBildirimFormu="<formResponse adresi>|entry.<Cevap>|entry.<Neden>|entry.<Soru>"`
   ver (ya da `android/gradle.properties` dosyasına `boruBildirimFormu=...` yaz).
5. Yanıtlar formun **Yanıtlar** sekmesine düşer. Bunları düzenli oku: Play, bildirimlerin
   içerik denetiminde kullanılmasını bekliyor.

Form tanımlı değilse bildirimler yalnızca telefonda kaydedilir; bu Play için yeterli değildir.

## 2. Gizlilik politikası

- Metin: `docs/GIZLILIK.md` (uygulamada ⋮ → Gizlilik politikası ve `/gizlilik`).
- Yayından önce **`ILETISIM_EPOSTASI`** yerine geliştirici e-postasını yaz.
- Play Console'a herkese açık bir adres gerekir. Depo herkese açık olduğu için bu dal
  `main`'e birleşince şu adres kullanılabilir:
  `https://github.com/yldzyns35374-commits/YILDIZTECH/blob/main/docs/GIZLILIK.md`

## 3. Play Console adımları

1. **Geliştirici hesabı:** play.google.com/console → 25 $ tek seferlik ücret, kimlik doğrulama.
2. **Uygulama oluştur:** ad "BÖRÜ", varsayılan dil Türkçe, tür Uygulama, ücretsiz.
3. **Uygulama imzalama:** Play App Signing'i aç. Yükleme anahtarı olarak mevcut
   `boru-release.jks` kullanılır (kaybetme; yedeğini güvenli bir yerde tut).
4. **Kapalı test (kişisel hesaplarda zorunlu):** Test → Kapalı test → en az **12 test
   kullanıcısı**, **14 gün** kesintisiz. Ardından üretim erişimi için başvuru.
5. **AAB yükle:** `app-play-release.aab`.
6. Aşağıdaki formları doldur, mağaza kaydını hazırla, incelemeye gönder.

## 4. Uygulama içeriği formları

**Uygulama erişimi:** Tüm özellikler kısıtlamasız kullanılabilir (giriş yok). Bulut
özellikleri için kullanıcının kendi Groq anahtarı gerekir; inceleme ekibine "anahtarsız
yerel mod ve bilgi araştırması çalışır" notu düş.

**Reklamlar:** Hayır.

**İçerik derecelendirmesi:** Anket → "Yapay zekâ ile içerik üretir" ve "kullanıcılar arası
etkileşim yok". Beklenen sonuç genel kitle / 12+ civarı.

**Hedef kitle:** 13 yaş ve üstü (çocuklara yönelik değil).

**Veri güvenliği (Data safety)** — önerilen cevaplar:

| Soru | Cevap |
|---|---|
| Uygulama kullanıcı verisi topluyor ya da paylaşıyor mu? | Evet |
| Aktarılan veriler şifreleniyor mu? | Evet (tüm dış istekler HTTPS) |
| Kullanıcı verisinin silinmesini isteyebilir mi? | Evet (uygulama verisini temizleme; bildirim silme için e-posta) |
| **Mesajlar → Diğer uygulama içi mesajlar** | Paylaşılıyor: Groq'a (kullanıcı kendi anahtarını girerse, uygulama işlevi). Toplanmıyor (geliştiriciye gelmez), isteğe bağlı |
| **Uygulama etkinliği → Diğer kullanıcı tarafından oluşturulan içerik** | Toplanıyor: kullanıcı ⚑ ile bildirdiğinde cevap ve mesaj geliştiriciye gider. Amaç: uygulama işlevi, kötüye kullanımın önlenmesi. İsteğe bağlı |
| **Fotoğraflar ve videolar → Fotoğraflar, Videolar** | Paylaşılıyor: kullanıcı 📎 ile eklediğinde Groq'a (fotoğraf küçültülmüş; videodan 3 kare). Toplanmıyor, saklanmıyor, isteğe bağlı. Amaç: uygulama işlevi |
| **Dosyalar ve belgeler → Dosyalar ve belgeler** | Paylaşılıyor: kullanıcı 📎 → Belge ekle dediğinde belgenin ilgili yazı parçaları Groq'a. Belge yazısı telefonda sohbetle saklanır, geliştiriciye gelmez. İsteğe bağlı. Amaç: uygulama işlevi |
| **Mesajlar → Diğer** (resim tarifi) | Paylaşılıyor: `çiz:` ile istenen tarif Groq'a ve Pollinations'a. Toplanmıyor, isteğe bağlı |
| Konum, kişiler, ses, finans, sağlık, tanımlayıcılar | Hayır |

Not: Resim çizme Play'in "üretken yapay zekâ" politikasına girer. Uygunsuz istekler hem yerel süzgeçle hem Groq'la geri çevrilir, Pollinations'a `safe=true` gönderilir ve her resim cevabında ⚑ Bildir vardır. Yayından önce tekrar gözden geçir.

Notlar: Vikipedi/Vikiveri, Open-Meteo ve Google Translate'e giden konu adı, şehir ve çeviri
metni kullanıcı isteğiyle anlık yapılan ve saklanmayan istekler; Play'in "kullanıcının
başlattığı aktarım" tanımına uyar. Emin olmazsan "Mesajlar"a ekleyip açıklamada belirt.

**Hassas izinler:** Yok. Play sürümünün izinleri: internet, bildirim gösterme (`POST_NOTIFICATIONS`), telefon açılınca alarmları yeniden kurma (`RECEIVE_BOOT_COMPLETED`) ve biyometrik kilit. Pil istisnası, ön plan servisi ve uyanık tutma izinleri Play sürümünde yok.

**Yapay zekâ:** "Üretken yapay zekâ" beyanı: evet; kullanıcı bildirimi uygulama içinde (⚑).

## 5. Mağaza kaydı (taslak)

**Kısa açıklama (80 karakter):**
> Telefonunda çalışan, öğrenen Türkçe yapay zekâ asistanı. Hafızan sende kalır.

**Tam açıklama:**
> BÖRÜ, telefonunda çalışan ve seninle birlikte öğrenen bir Türkçe asistan.
>
> • Öğret, unutmasın: "öğret: soru = cevap" ile ona bilgi kazandır; hafıza yalnızca senin telefonunda durur.
> • Bilmediğini araştırır: Vikipedi ve Vikiveri'yi karşılaştırır, doğrulanan bilgiyi kaynağıyla kaydeder.
> • İstersen bulut: kendi ücretsiz Groq anahtarınla sohbet sorularına da cevap verir. Anahtarsız tamamen yerel çalışır.
> • Görevler: "görev: 5 * 7 hesapla ve not al" gibi çok adımlı işler; riskli adımlar senin onayın olmadan yapılmaz.
> • Fotoğraf ve video analizi: 📎 ile ekle, BÖRÜ ne gördüğünü anlatsın (Groq anahtarıyla).
> • Ekran metni analizi, hava durumu, çeviri, hesap makinesi, sesli giriş.
> • Hesap yok, reklam yok, izleme yok.
>
> Yapay zekâ cevapları yanlış olabilir; sorunlu bir cevabı ⚑ ile bildirebilirsin.

**Görseller ve güncel mağaza metinleri:** `docs/play-magaza/` (simge 512×512, öne çıkan görsel
1024×500, 5 telefon ekran görüntüsü 1080×1920, `MAGAZA_BILGILERI.md`). Bu bölümdeki taslağın
yerine oradaki metinler kullanılır.

**Kategori:** Verimlilik. **İletişim e-postası:** zorunlu.

## 6. Bilinen sınırlar

- Play sürümü gerçek cihazda ve Play incelemesinde henüz denenmedi.
- Uygulama adının "BÖRÜ" olarak Play'de uygun olup olmadığını (benzer adlı uygulamalar)
  Play Console'da kontrol et.
- Telefondaki dışarıdan kurulu sürüm ile Play sürümü aynı paket adını kullanır, ama
  Play kendi imzasıyla imzalar: Play sürümünü kurmadan önce eskisini kaldırman gerekir.
  Kaldırınca hafıza silinir. `hafıza dışa aktar` dosyayı uygulamanın kendi klasörüne
  yazdığı için kaldırmaya dayanmaz; hafızayı telefon dışına aktarma (paylaş/indir) henüz yok.
