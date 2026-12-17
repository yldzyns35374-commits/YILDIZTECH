# Rapor: Android sürüm 13: web araması, belge, ses, resim, model seçimi

Raporda önerilen beş özelliğin hepsi eklendi. `BORU-0.10.0-13-tam.apk`'yı eskisinin üstüne kur; hafızan ve sohbetlerin silinmez.

## Yeni özellikler ve kullanımı

| Özellik | Nasıl |
|---|---|
| 🌐 **Canlı web araması** | `ara: dolar kuru` yaz. Ya da doğrudan sor: "bugün maç var mı", "son dakika haberleri". Güncel bilgi isteyen sorularda BÖRÜ kendisi arar. Cevabın altında tıklanabilir kaynaklar çıkar |
| 📄 **Belge okuma** | 📎 → **Belge ekle**. PDF, Word, TXT ya da CSV, en fazla 10 MB. Önce kısa özet gelir, sonra "Belgeye soru sor…" kutusundan istediğini sor. Cevaplarda sayfa numarası verir |
| 🔊 **Sesli cevap** | Her cevabın altında 🔊 var, tekrar basınca durur. Mikrofonla sorarsan cevabı kendiliğinden okur. Her cevabı okusun istersen: ⋮ → ⚙️ Yapay zekâ ayarları → "Cevapları sesli oku" |
| 🎨 **Resim çizme** | `çiz: karlı dağda uluyan bir kurt` yaz ya da 📎 → **Resim çiz**. ⬇ Kaydet ile resim galeriye (Resimler/BORU) gider |
| 🧠 **Model seçimi** | ⋮ → ⚙️ Yapay zekâ ayarları. 5 model var: GPT-OSS 120B (varsayılan), Llama 3.3 70B, Kimi K2, Qwen3 32B, GPT-OSS 20B. Aynı yerden web araması da ayarlanır: otomatik / yalnızca "ara:" ile / kapalı |

## Telefonda 5 dakikalık kontrol
1. `ara: bugün dolar kaç TL` yaz. Kaynaklı bir cevap gelmeli.
2. Bir PDF ekle, ardından "bunu 3 maddede özetle" yaz.
3. Bir cevaptaki 🔊'e bas. Türkçe okumalı.
   - Ses çıkmazsa: telefon Ayarları → Erişilebilirlik → Metin okuma → Türkçe sesi indir.
4. `çiz: deniz kenarında bir kurt` yaz.
5. ⚙️ ayarlardan modeli **Llama 3.3 70B** yap ve bir soru sor.

## Dürüst not
- ✅ Testler:
  - 620 test geçiyor (35'i yeni), kapsam %97, altın set 38/38.
  - Arayüzün hepsi tarayıcıda denendi: ayarlar, belge yükleme, resim, sesli okuma, sesle sorunca otomatik okuma.
  - PDF okuma gerçek PDF kütüphanesiyle test edildi.
- ✅ APK derlendi (versionCode 100013). PDF kütüphanesi (pypdf) APK'nın içinde.
- ⚠️ **Gerçek servislerle denenmedi.** Bu çalışma ortamından Groq'a ve Pollinations'a bağlanılamıyor. Web araması, belge cevabı, resim çizme ve model listesi sahte yanıtlarla test edildi. Telefonda ilk denemede belli olacak.
- ⚠️ **Resim çizme:** Ücretsiz resim servisi (Pollinations) 2026'da anahtarsız kullanımı kısıtlamış olabilir. Hata verirse:
  - enter.pollinations.ai'dan ücretsiz anahtar al, bana yaz.
  - Uygulama ayarlarına anahtar alanı eklerim.
- ⚠️ **Web araması kotası:** Groq'un arama sistemi ücretsiz katmanda sınırlı olabilir. Sınıra takılırsa BÖRÜ normal cevaba döner.
- ⚠️ **Telefonda denenmeyenler:** Sesli okuma ve galeriye kaydetme cihazda denenmedi.
- Bilerek yapılmayanlar:
  - **Çizilen resimler sohbet geçmişinde saklanmaz** (yer kaplamasın diye). Sohbette yalnızca "resim çizildi" notu kalır.
  - **Taranmış (fotoğraf) PDF'lerin yazısı okunamaz.** BÖRÜ böyle bir PDF'te bunu söyler ve sayfayı fotoğraf olarak göndermeni önerir.

## Teknik özet
- `dil/groq.py`:
  - `web_ara()`: groq/compound, yedek olarak compound-mini, `executed_tools` içinden kaynaklar.
  - `modelleri_getir()`.
  - Seçilen model kalkmışsa varsayılana döner.
- Çekirdek modüller:
  - `core/ayarlar.py`: `memory/ayarlar.json`; model, web araması.
  - `core/web_arama.py`: `ara:` komutu ve güncel bilgi sezgisi.
  - `core/belge.py`: PDF (pypdf), DOCX (standart kütüphane), metin; ilgili parça seçimi.
  - `core/sohbet_deposu.py`: `belge` tablosu, sohbet başına en fazla 5 belge.
- `vision/resim_uret.py`: Pollinations, Groq ile istem hazırlama ve süzgeç.
- `interfaces/web.py`:
  - Yeni uç noktalar: `/v1/belge`, `/v1/resim`, `GET/POST /v1/ayarlar`.
  - Belgeli sohbette sorular `belge_sor`'a gider; komutlar normal beyne gider.
- `MainActivity.java`:
  - TextToSpeech (`konus`, `sus`), MediaStore'a kaydetme (`resimKaydet`).
  - Manifest'e `TTS_SERVICE` sorgusu eklendi.
