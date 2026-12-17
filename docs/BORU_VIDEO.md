# 🎬 BÖRÜ Video

*Yunex Teknoloji — Geleceği geliştiriyoruz.*

BÖRÜ'den ayrı kurulan, videoyu **telefonda** düzenleyen uygulama (`android/video`, paket
`tech.yildiz.boru.video`). İnternet izni yoktur: video hiçbir yere gönderilmez. Düzenleme ve
dışa aktarma Android'in Media3 Transformer kütüphanesiyle telefonun donanım kodlayıcısında yapılır.

## Ekran

- **Üst:** logo, klip sayısı · süre · oran, ↶ Geri al (son 40 değişiklik), ⬆️ Dışa aktar.
- **Önizleme:** tüm proje canlı oynar (Media3 CompositionPlayer): kırpma, hız, filtre, efekt,
  geçiş, döndürme, yazı, oran ve müzik önizlemede görünür; altta oynat/durdur, konum çubuğu ve
  süre. Oynarken klip şeridindeki seçim ilerler. Telefon canlı önizlemeyi desteklemezse
  otomatik olarak **basit önizlemeye** geçilir: klipler (video ve fotoğraf) sırayla oynar, müzik
  seçilen bölümüyle birlikte çalar, hız ve ses seviyesi uygulanır; efekt ve filtreler yalnızca
  dışa aktarılan videoda görünür. "Basit önizleme" rozetine dokununca nedeni gösterilir.
- **Klip şeridi:** genişlik süreyle orantılı; köşedeki küçük simgeler o klipte efekt/filtre/yazı
  olduğunu gösterir, klipler arasındaki mavi nokta geçişi açar; ＋ ile video eklenir.
- **Araç çubuğu** (BÖRÜ'nün kendi vektör simgeleri): Kırp · Böl (oynatma konumundan) · Hız
  (0,25x–4x) · Ses · Efekt · Filtre · Yazı · Geçiş · Döndür · Oran · Müzik · Çoğalt · Sola · Sağa
  · Sil. Seçilen araç başlıklı bir panelde açılır.
- **Efektler (klip başına, 14):** yakınlaş, uzaklaş, sağa kay, yukarı kay (kayan kamera),
  zıpla, nabız, sarsıntı, flaş, eski film, ayna, rüya, ışık, renk döngüsü, kalp atışı;
  "Tüm kliplere uygula".
- **Filtreler:** siyah beyaz, sepya, sıcak, soğuk, canlı, soluk, parlak, kontrast, negatif.
- **Geçişler (tüm klipler arası):** kararma (videonun başına/sonuna da yumuşak giriş-çıkış),
  yakınlaşma.
- **Yazı katmanları (klip başına, birden çok):** 8 renk, 3 stil (koyu kutu, sade, renkli
  kutu), boyut; Üst/Orta/Alt ya da önizlemede **parmakla sürükleyerek** istenen yere konur.
- **Çıkartmalar:** 24 emoji (🐺 dahil); dokununca eklenir, sürüklenir, boyutlanır.
- **Müzik bölümü:** başlangıç/bitiş kaydırıcıları, "▶ Bu bölümü dinle", "Videoya sığdır",
  "Tamamı"; seçilen bölüm video boyunca tekrarlanır.
- **Ses:** klip sesi %0–%200 (kaydırıcı), müzik sesi %0–%100. Ses panelinde **Ses ekle**:
  📱 Cihazdan (dosya seçici) ya da 🌐 İnternetten (Pixabay müzik/ses efektleri, Free Music
  Archive, Freesound tarayıcıda açılır; indirip dönünce eklemen önerilir). BÖRÜ Video'nun
  kendisi internete çıkmaz. Basit önizlemede eklenen müzik duyulmaz, dışa aktarılan videoda vardır.
- **Fotoğraflar:** video ile birlikte seçilebilir ya da "Fotoğraflardan video" ile slayt
  gösterisi yapılır; her fotoğrafın süresi 1–30 sn (Kırp → süre, "Tüm fotoğraflara uygula").
  Efekt → Yakınlaş fotoğrafı canlandırır.
- **Projelerim:** düzenleme kendiliğinden kaydedilir (telefonun uygulama alanına; videolar
  kopyalanmaz, yalnızca adresleri saklanır). Boş ekranda "Son projeler", logoya dokununca tüm
  liste; uzun basınca yeniden adlandır / sil. Geri tuşu projeyi kaydedip listeye döner. Bir
  dosya silinmiş ya da taşınmışsa proje açılırken atlanır ve söylenir.
- **Dışa aktar:** kalite (otomatik ≤1080p, 1080p, 720p · WhatsApp için ideal, 480p) → Galeri →
  Filmler/BÖRÜ Video; sonra Paylaş / Aç.

## 0.5.0 ile gelenler

- **Zaman çizelgesi:** ortada sabit beyaz oynatma çizgisi, saniye cetveli, gerçek karelerden
  film şeridi. İki parmakla yakınlaş/uzaklaş, kaydırınca video o kareye gider (scrubbing),
  "Sığdır" tüm projeyi ekrana sığdırır. Seçili klibin iki kenarındaki beyaz tutamaçlar
  sürüklenerek kırpılır (anlık süre etiketi). Altında satırlar: üst video (mor), sesler
  (seslendirme yeşil, efekt turuncu, dosya mavi), müzik. Basılı tutup sürükleyince zamanı değişir.
- **🎙️ Seslendir:** oynatma çizgisinden başlayarak video oynarken mikrofona konuş; kayıt
  sırasında video ve müzik kısılır, video bitince kayıt kendiliğinden durur. Mikrofon izni ilk
  kullanımda istenir.
- **🔔 Ses efektleri:** uygulamanın içinde gelen 10 ses (ding, pop, vınn, bip, davul, alkış,
  zil, deklanşör, boing, ta-da; `android/video/araclar/ses_efektleri.py` ile sentezlendi, telif
  yok) ya da cihazdan/internetten ses; oynatma çizgisine eklenir, ses seviyesi 0–%200.
- **Yazı animasyonları ve zamanlı yazı:** giriş (solma, kayma, büyüme, daktilo, zıplama) ve
  çıkış (solma, kayma, küçülme); yazı/çıkartma klibin yalnızca bir bölümünde görünebilir
  (Başı/Sonu "şimdi", "Tüm klip").
- **🌫️ Bulanık arka plan:** oran dışında kalan boşluklar videonun bulanık hâliyle dolar.
- **⏪ Ters:** klibi tersten oynatan yeni bir video üretir (en çok 30 sn, sessiz).
- **❄️ Donuk kare:** oynatma konumundaki kareyi 1–5 sn donuk fotoğraf olarak araya koyar.
- **📈 Hız eğrisi:** montaj, kahraman, hızlan, yavaşla, ritim — hız klip içinde parça parça değişir.
- **🖼️ Üst video (resim içinde resim):** ana videonun üstüne ikinci video/fotoğraf; konum
  köşeleri ya da önizlemede sürükleme, boyut, zaman aralığı.
- **🧩 Şablonlar (8):** doğum günü, gezi, hikâye, anı, enerjik, sinematik, romantik, başarı —
  tek dokunuşla oran, efekt, filtre, geçiş, başlık, çıkartma ve açılış sesi; ↶ ile geri alınır.
  Boş ekranda "Şablonla başla". BÖRÜ'ye "doğum günü şablonuyla video yap" demek de olur.
- **📝 Altyazı:** "BÖRÜ ile otomatik": onay verirsen kliplerin yalnızca sesi (görüntü değil)
  BÖRÜ uygulamasına verilir, BÖRÜ onu Groq Whisper ile yazıya döker ve satırlar zamanlı yazı
  olarak eklenir. BÖRÜ Video'nun kendisi yine internete çıkmaz (ses, dışa açık olmayan bir
  sağlayıcıdan geçici okuma izniyle yalnızca BÖRÜ paketine verilir). "Şu ana elle" de var.

## BÖRÜ ile birlikte

- BÖRÜ'de 📎 → ✂️ Video düzenle (BÖRÜ Video) uygulamayı açar.
- Sözle: "videonun ilk 5 saniyesini kes, sesini kapat", "videoyu 2 kat hızlandır ve siyah beyaz
  yap", "bu videoyu tiktok için dikey yap, üste "Merhaba" yazısı ekle", "videoyu 10 ile 25.
  saniye arasını al", "videoyu küçült", "videoya yakınlaşma efekti ekle", "klipler arasına kararma geçişi koy",
  "videoya sepya filtre uygula", "fotoğraflarımdan video yap, her fotoğraf 2 saniye olsun",
  "videonun sesini %50 yap", "müziğin sesini %30 yap", "videoya sarı yazıyla "Merhaba" ekle".
  BÖRÜ Video'da açık bir proje varsa ayarların ona mı yeni projeye mi uygulanacağı sorulur. BÖRÜ isteği ayarlara çevirir (`server/ai/core/video_duzen.py`),
  BÖRÜ Video bu ayarlarla açılır, video seçilince ayarlar uygulanır. Dışa aktarmayı her zaman
  kullanıcı başlatır. Soru cümleleri ("video nasıl kesilir?") normal soru olarak cevaplanır.
- Galeride bir videoda Paylaş ya da Düzenle → BÖRÜ Video.

## Derleme

```bash
cd android
./gradlew :video:assembleRelease   # video/build/outputs/apk/release/video-release.apk
```

Sürüm `android/video/build.gradle.kts` içinde (`videoSurum`, `videoDerleme`). BÖRÜ ile aynı imza
anahtarıyla imzalanır.

## Ekran görüntüleri (cihazsız)

`./gradlew :video:testReleaseUnitTest` Robolectric ile arayüzü çizer ve
`android/video/build/ekran/*.png` dosyalarını üretir (yalnızca göz kontrolü; video oynatılmaz).
Örnek: [0.5.0](boru-video/ekran-0.5.0.jpg), [0.3.0](boru-video/ekran-0.3.0.jpg), [0.2.0](boru-video/ekran-0.2.0.jpg).

## Bilinen sınırlar (0.5.0)

- Gerçek telefonda henüz denenmedi; dışa aktarma hızı, canlı önizleme ve desteklenen biçimler
  telefonun kodlayıcısına bağlıdır. Özellikle denenmesi gerekenler: üst video ve bulanık arka
  planın dışa aktarımı (Media3 çok katmanlı birleştirici), ters video kodlayıcısı, mikrofon
  kaydı, otomatik altyazı (Groq Whisper), ses efektlerinin dışa aktarılan videoda duyulması.
- Canlı önizleme katmanlı projeyi açamazsa önce katmansız denenir, olmazsa basit önizlemeye
  geçilir; basit önizlemede üst video ve bulanık arka plan küçük resimle gösterilir.
- Ters video sessizdir ve en çok 30 saniyedir. Geçiş tüm klipler için tektir.
- Otomatik altyazı için BÖRÜ'nün kurulu ve Groq anahtarının girilmiş olması gerekir; ses
  25 MB'ı geçemez.
- Fotoğrafların yönü (EXIF) Media3'e bırakıldı; telefonda denenmedi.
