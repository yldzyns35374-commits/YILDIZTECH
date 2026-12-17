# 🎬 BÖRÜ Video

BÖRÜ'den ayrı kurulan, videoyu **telefonda** düzenleyen uygulama (`android/video`, paket
`tech.yildiz.boru.video`). İnternet izni yoktur: video hiçbir yere gönderilmez. Düzenleme ve
dışa aktarma Android'in Media3 Transformer kütüphanesiyle telefonun donanım kodlayıcısında yapılır.

## Ekran

- **Üst:** BÖRÜ Video başlığı, ⬆️ Dışa aktar.
- **Önizleme:** seçili klip; kırpma aralığında oynar. Hız ve ses önizlemede uygulanır, yazı
  önizlemenin üstünde gösterilir. Filtre, döndürme ve müzik yalnızca dışa aktarınca uygulanır
  (önizlemede rozet olarak görünür).
- **Klip şeridi (zaman çizelgesi):** klipler soldan sağa birleştirilir; ＋ ile video eklenir.
- **Araçlar:** ✂️ Kırp · 🔪 Böl (önizlemedeki konumdan) · ⚡ Hız (0,25x–4x) · 🔇 Ses · 🔄 Döndür ·
  🎨 Filtre (siyah beyaz, canlı, soluk, parlak, kontrast, negatif) · 🔤 Yazı (üst/orta/alt) ·
  📐 Oran (orijinal, 9:16, 16:9, 1:1) · 🎵 Müzik (video boyunca tekrarlanır; videoların kendi sesi
  açık/kapalı) · ⧉ Çoğalt · ◀ ▶ sırayı değiştir · 🗑️ Sil.
- **Dışa aktar:** kalite (otomatik ≤1080p, 1080p, 720p, 480p) → Galeri → Filmler/BÖRÜ Video;
  sonra Paylaş / Aç.

## BÖRÜ ile birlikte

- BÖRÜ'de 📎 → ✂️ Video düzenle (BÖRÜ Video) uygulamayı açar.
- Sözle: "videonun ilk 5 saniyesini kes, sesini kapat", "videoyu 2 kat hızlandır ve siyah beyaz
  yap", "bu videoyu tiktok için dikey yap, üste "Merhaba" yazısı ekle", "videoyu 10 ile 25.
  saniye arasını al", "videoyu küçült". BÖRÜ isteği ayarlara çevirir (`server/ai/core/video_duzen.py`),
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

## Bilinen sınırlar (0.1.0)

- Gerçek telefonda henüz denenmedi; dışa aktarma hızı ve desteklenen biçimler telefonun
  kodlayıcısına bağlıdır.
- Geçiş efekti, çıkartma, ses seviyesi ayarı, birden çok yazı, proje kaydetme yok.
- Önizleme yalnızca seçili klibi oynatır (tüm videonun önizlemesi yok).
