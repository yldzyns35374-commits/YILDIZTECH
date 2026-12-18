# Sabah raporu: BÖRÜ'yü ChatGPT/Claude seviyesine yaklaştırma

**Kısa cevap:** BÖRÜ'nün "zekâsı" zaten büyük bir modelden geliyor (Groq, `openai/gpt-oss-120b`). Ben modeli değiştirmedim. Değiştirdiğim şey, ChatGPT ve Claude'u kullanırken hissedilen **deneyim**. Bu gece eklenenler aşağıda. Hepsi **Android sürüm 12** APK'sının içinde.

## Telefonda ne değişti?

| Özellik | Nasıl kullanılır |
|---|---|
| **Akan cevap** | Soru sor: cevap, ChatGPT'deki gibi yazıldıkça ekrana akar. Beklemek yok |
| **⏹ Durdur** | Cevap akarken gönder düğmesi kırmızı ⏹ olur. Basınca durur, yarım cevap kalır |
| **Biçimli yazı** | Başlıklar, **kalın**, listeler ve kod blokları düzgün görünür |
| **Kopyala** | Her kod bloğunun üstünde "📋 Kopyala", her cevabın altında 📋 var |
| **Yeni sohbet** | Üst sağdaki ✎ kalem düğmesi |
| **Sohbet geçmişi** | ⋮ → 💬 Sohbetler. Eski sohbeti aç, devam et ya da 🗑 ile sil. Uygulamayı kapatıp açınca kaldığın sohbet geri gelir |
| **Daha iyi cevaplar** | BÖRÜ bugünün tarihini ve saatini biliyor. Kısa soruya kısa, "anlat" diyene detaylı cevap veriyor. Emin olmadığını söylüyor. Aynı sohbetin son 24 mesajını hatırlıyor (eskiden 8'di). Uzun cevaplar kesilmiyor (2048 token) |

Önceki özellikler aynen duruyor: 📎 fotoğraf/video analizi, tıklanabilir linkler, ⚑ bildir, öğret/öğren, sesli konuşma.

## Senden ricam: telefonda 5 dakikalık kontrol
1. `BORU-0.10.0-12-tam.apk`'yı kur (eskisinin üstüne kurulur, hafızan silinmez).
2. "Bana Python'da bir sayının asal olup olmadığını bulan kod yaz" diye sor:
   - Cevap akarak gelmeli.
   - Kod kutusu görünmeli.
   - "📋 Kopyala" çalışmalı.
3. "Türkiye'nin tarihini uzun uzun anlat" de, cevap akarken ⏹'e bas. Durmalı.
4. ✎ ile yeni sohbet aç, bir şey sor. Sonra ⋮ → 💬 Sohbetler'den eskisine dön.
5. "Bugün günlerden ne?" diye sor. Doğru günü söylemeli.

Bir şey ters giderse ekran görüntüsünü at, düzeltirim.

## Dürüst not: neler doğrulandı, neler doğrulanmadı
- ✅ 585 test geçiyor (13'ü yeni), kapsam %97, altın set 38/38, lint temiz.
- ✅ Gerçek sunucuda, parçaların 0,4 saniye arayla sırayla aktığı ölçüldü.
- ✅ Tarayıcıda şunlar denendi: akış, ⏹ durdurma, biçimli yazı, kopyala düğmeleri, sohbet listesi, yeni sohbet. Modelin yazdığı HTML'nin çalışmadığı da denendi (`<img onerror>` düz yazı olarak görünüyor).
- ✅ APK derlendi (versionCode 100012). Yeni dosyalar içinde.
- ⚠️ Gerçek Groq ile akış **denenmedi**, çünkü bu çalışma ortamından api.groq.com'a erişim yok. Groq'un resmî akış biçimi sahte yanıtla test edildi. Telefonda ilk soruda göreceğiz.
  - Akış bir sebeple çalışmazsa BÖRÜ yine cevap verir, yalnızca tek seferde gelir.
- ⚠️ Telefonda panoya kopyalama (Android köprüsü) cihazda denenmedi.

## Gerçekten ChatGPT/Claude kadar zeki olması için
Arayüz artık o seviyeye yakın. Zekâ ise kullanılan modele bağlı:
- Groq'ta güçlü bir açık model kullanıyoruz (`openai/gpt-oss-120b`). Model şimdilik yalnızca sunucuda `BORU_CLOUD_MODEL` ile değişiyor; istersen uygulama ayarlarına model seçimi eklerim.
- İstersen ileride Claude veya OpenAI anahtarıyla çalışacak bir seçenek ekleyebilirim. Bu ücretli API ister. Karar senin.
- Gerçek ChatGPT'de olup BÖRÜ'de henüz olmayanlar:
  - Web'de canlı arama (şu an Vikipedi ile öğreniyor).
  - Dosya (PDF) okuma.
  - Resim üretme.
  - Sesli cevap (konuşarak okuma).
- Sıradaki adım için bunlardan birini seçebilirsin.

## Teknik özet (geliştirici için)
- `dil/groq.py`: `akis()` (SSE, `stream: true`, iptal). `BORU_MAX_TOKENS`.
- `core/cloud.py`: `ask_cloud(..., parca, iptal)`. Bağlam 24 mesaj.
- `core/sohbet_deposu.py`: `memory/sohbetler.db`. Cihaz bazında yalıtım.
- `interfaces/web.py`:
  - `POST /ask/akis` (NDJSON).
  - `GET /v1/sohbetler`, `GET/DELETE /v1/sohbetler/<id>`.
  - `/ask` ve `/v1/gorsel` isteğe bağlı `sohbet` alanı alır.
- `interfaces/sohbet_sayfasi.py`: güvenli Markdown (yalnızca DOM), akış okuyucu, ⏹, sohbet paneli.
- `MainActivity.java`: `BoruAndroid.kopyala` (ClipboardManager).
- `boru/personality.py`: tarih/saat, uzunluk ve biçim kuralları.
