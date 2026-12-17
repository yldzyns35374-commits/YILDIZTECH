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
Örnek: [0.3.0](boru-video/ekran-0.3.0.jpg), [0.2.0](boru-video/ekran-0.2.0.jpg).

## Bilinen sınırlar (0.4.0)

- Gerçek telefonda henüz denenmedi; dışa aktarma hızı, canlı önizleme ve desteklenen biçimler
  telefonun kodlayıcısına bağlıdır.
- Geçiş tüm klipler için tektir; yazı/çıkartma tüm klip boyunca görünür (bir kısmı için klibi böl).
- Fotoğrafların yönü (EXIF) Media3'e bırakıldı; telefonda denenmedi.
