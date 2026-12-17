# 🎬 BÖRÜ Video

BÖRÜ'den ayrı kurulan, videoyu **telefonda** düzenleyen uygulama (`android/video`, paket
`tech.yildiz.boru.video`). İnternet izni yoktur: video hiçbir yere gönderilmez. Düzenleme ve
dışa aktarma Android'in Media3 Transformer kütüphanesiyle telefonun donanım kodlayıcısında yapılır.

## Ekran

- **Üst:** logo, klip sayısı · süre · oran, ↶ Geri al (son 40 değişiklik), ⬆️ Dışa aktar.
- **Önizleme:** tüm proje canlı oynar (Media3 CompositionPlayer): kırpma, hız, filtre, efekt,
  geçiş, döndürme, yazı, oran ve müzik önizlemede görünür; altta oynat/durdur, konum çubuğu ve
  süre. Oynarken klip şeridindeki seçim ilerler. Telefon canlı önizlemeyi desteklemezse
  otomatik olarak **basit önizlemeye** (seçili klip, "Basit önizleme" rozeti) geçilir; dışa
  aktarılan video yine tüm ayarları içerir.
- **Klip şeridi:** genişlik süreyle orantılı; köşedeki küçük simgeler o klipte efekt/filtre/yazı
  olduğunu gösterir, klipler arasındaki mavi nokta geçişi açar; ＋ ile video eklenir.
- **Araç çubuğu** (BÖRÜ'nün kendi vektör simgeleri): Kırp · Böl (oynatma konumundan) · Hız
  (0,25x–4x) · Ses · Efekt · Filtre · Yazı · Geçiş · Döndür · Oran · Müzik · Çoğalt · Sola · Sağa
  · Sil. Seçilen araç başlıklı bir panelde açılır.
- **Efektler (klip başına):** yakınlaş, uzaklaş (yavaş kamera hareketi), nabız (ritimli
  büyüme), sarsıntı (el kamerası), ayna, rüya (yumuşak bulanıklık), ışık (ritimli parlama).
- **Filtreler:** siyah beyaz, sepya, sıcak, soğuk, canlı, soluk, parlak, kontrast, negatif.
- **Geçişler (tüm klipler arası):** kararma (videonun başına/sonuna da yumuşak giriş-çıkış),
  yakınlaşma.
- **Dışa aktar:** kalite (otomatik ≤1080p, 1080p, 720p · WhatsApp için ideal, 480p) → Galeri →
  Filmler/BÖRÜ Video; sonra Paylaş / Aç.

## BÖRÜ ile birlikte

- BÖRÜ'de 📎 → ✂️ Video düzenle (BÖRÜ Video) uygulamayı açar.
- Sözle: "videonun ilk 5 saniyesini kes, sesini kapat", "videoyu 2 kat hızlandır ve siyah beyaz
  yap", "bu videoyu tiktok için dikey yap, üste "Merhaba" yazısı ekle", "videoyu 10 ile 25.
  saniye arasını al", "videoyu küçült", "videoya yakınlaşma efekti ekle", "klipler arasına kararma geçişi koy",
  "videoya sepya filtre uygula". BÖRÜ isteği ayarlara çevirir (`server/ai/core/video_duzen.py`),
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
Örnek: [boru-video/ekran-0.2.0.jpg](boru-video/ekran-0.2.0.jpg).

## Bilinen sınırlar (0.2.0)

- Gerçek telefonda henüz denenmedi; dışa aktarma hızı, canlı önizleme ve desteklenen biçimler
  telefonun kodlayıcısına bağlıdır.
- Geçiş tüm klipler için tektir; çıkartma, ses seviyesi ayarı, birden çok yazı, proje kaydetme yok.
