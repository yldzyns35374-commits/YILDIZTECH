# 🎬 BÖRÜ Video

*Geliştirici: Yunex Teknoloji — Geleceği geliştiriyoruz.*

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

## 0.13.0 ile gelenler

- **✂️ Arkayı sil** (araç çubuğu; üst video panelinde de var). Arka plan seçenekleri: bulanık, siyah, beyaz, yeşil perde, mavi, fotoğraf; üst videoda bunlara ek olarak saydam. “👁️ Bu kareyi önizle” ile sonuç görülür. Etki dışa aktarılan videoda uygulanır.
- **🎯 Otomatik kadraj** (Kadraj aracı): “🎯 Kişiyi takip et” videodaki kişiyi her 200 ms’de bulur ve kadrajı onu ortada tutacak biçimde yumuşakça kaydırır. Kamera ani kıpırtıları izlemez, çok hızlı da kaymaz. “📱 Akıllı dikey video” projeyi 9:16 yapar ve bunu tüm kliplere uygular. Telefonda, internetsiz çalışır; arka plan silmedeki kişi ayırma modeli kullanılır. BÖRÜ ile sözle: “videoyu akıllı dikey yap”, “videoda kişiyi takip et”, “beni ortada tut”.
- **🎤 Karaoke altyazı** (Altyazı aracı): otomatik altyazıda Whisper’ın kelime zamanları da alınır. Üç tür var: “🎤 Vurgu” konuşulan kelimeyi sarıya boyar (yazı sarıysa yeşile). “🌈 Dolum” söylenen kelimeleri sırayla renklendirir. “💬 Tek kelime” yalnız o anki kelimeyi büyük gösterir. Elle yazılan ya da sonradan düzenlenen altyazılarda süre kelimelere harf sayısıyla paylaştırılır. BÖRÜ ile sözle: “videodaki altyazıyı karaoke yap”, “videoda altyazıyı tek kelime yap”.
- **🔇 Boşlukları kes** (araç çubuğu): konuşmadaki duraklamaları bulur ve klibi bunlar çıkarılmış parçalara böler. Düzeyler: 🌙 Hafif (1 sn’den uzun), ✂️ Normal (0,6 sn), ⚡ Sıkı (0,35 sn; kısa nefesler dahil). Otomatik altyazısı olan kliplerde “ıı, eee, şey” gibi dolgu sözcükleri de kesilir. Yazılar, altyazılar ve karaoke kelimeleri yeni parçalara taşınır. Eşik kaydın kendi gürültü tabanından seçilir; sürekli müzikte kesmez. Ses telefonda çözümlenir. BÖRÜ ile sözle: “videodaki sessiz yerleri kes”, “videodaki boşlukları sil”.
- **Nasıl çalışır:**
  - `ArkaSil` (Media3 GlEffect) her karede görüntüyü ≤256 px okur (glReadPixels).
  - `KisiAyirici` görüntüyü 256×256'ya ölçekler; `Sinir` (saf Java, çok çekirdekli) kişi olasılık maskesini çıkarır.
  - Maske, en çok saniyede 15 kez hesaplanır ve %35 önceki kareyle karıştırılır.
  - Maske dokuya yüklenir; gölgelendirici, kenarı smoothstep ile yumuşatarak kişiyi seçilen arka planla birleştirir.
- **Model:** MediaPipe selfie_segmenter (float16, Apache 2.0; `assets/kisi_ayir_LISANS.txt`). `araclar/model_donustur.py` ile “BNN1” biçimine çevrilir; DEQUANTIZE adımları dönüştürmede çözülür.
- **Doğrulama:**
  - `SinirTest`: çıktı LiteRT ile karşılaştırılır; en büyük fark 4·10⁻⁵. Yerelde gerçek bir portrede kişi/arka plan kararı %100 aynı.
  - Bu bilgisayarda kare başına ~46 ms sürer; telefonda daha yavaştır, bu yüzden dışa aktarma uzar.

## 0.12.0 ile gelenler

- **🧹 Gürültü azalt** (Ses paneli, ses klipleri): Kapalı / Hafif / Güçlü, “Tüm kliplere uygula”. Spektral gürültü azaltma cihazda çalışır: STFT 512 / %50 örtüşme, en düşük düzey izleyerek gürültü tabanı, karar yönlendirmeli Wiener kazancı, 80 Hz yüksek geçiren süzgeç. Yalnız dışa aktarmada duyulur. Gecikme 512 örnektir (~11 ms), görüntüyle uyum fark edilmez.
- BÖRÜ: “videodaki gürültüyü azalt”, “rüzgar sesini tamamen temizle”, “gürültü azaltmayı kapat”.

## 0.11.0 ile gelenler

- **↔️ Aynala / ↕️ Baş aşağı** (Döndür paneli): önizlemede ve dışa aktarmada; “Tüm kliplere uygula”.
- **◆ Renk geçişi:** Ayarla panelinde başlangıç ve bitiş renk ayarı. Klip boyunca ara değer alınır, vinyet sabit kalır. Hazırlar: siyah beyazdan renkliye, akşama doğru. Dışa aktarmada zamana bağlı renk matrisiyle uygulanır.
- **⛶ Tam ekrana büyü / ⤡ küçül:** üst video (PiP) için oynatma çizgisinden başlayan, en çok 0,7 sn süren ana kare geçişi.
- BÖRÜ: “videoyu aynala”, “baş aşağı aynala”, “siyah beyazdan renkliye geçir”, “akşama doğru karart”.

## 0.10.0 ile gelenler

- **🎤 Ses değiştirici** (SesDegistir.java): perde için Media3 SonicAudioProcessor; yankı (230 ms,
  geri beslemeli), telefon (300–3400 Hz biquad bant + tanh doyma) ve robot (60 Hz halka
  modülasyonu + 9 ms tarak) kendi 16 bit PCM işlemcimizle. Basit önizlemede yalnız perde duyulur.
- **🗣️ Yazıyı seslendir:** Android TextToSpeech.synthesizeToFile ile WAV (uygulamanın kendi
  klasöründe), Türkçe ses yoksa varsayılan dil. İnternet izni gerekmez; manifestte yalnızca
  metin okuma hizmetini görebilmek için TTS_SERVICE sorgusu var.

## 0.9.0 ile gelenler

- **〰️ Ses dalgası:** dosyanın sesi bir kez çözülür (10 ms RMS → 40 ms tepe, karekök sıkıştırma),
  müzik satırında kullanılan bölüm tekrarıyla, ses kliplerinde ve video kartlarının altında çizilir.
- **🐺 Çıkartma kategorileri** ve **🔁 sürekli hareket** (Katman.surekli; anim() beşinci değer
  olarak dönme açısını verir, ölçek ve kayma da etkilenir).
- **↔️ Sürükleyerek sıralama:** klip kartına basılı tut (350 ms), sürükle, bırak.

## 0.8.0 ile gelenler

- **🥁 Ritim:** müzik seçilince ses MediaCodec ile çözülür, 10 ms'lik enerji zarfından başlangıç
  gücü çıkarılır, tempo öz ilintiyle (70–180 BPM) bulunur ve her vuruş yakınındaki tepeye
  oturtularak izlenir. Vuruşlar projeye kaydedilir; müzik değişince geçersiz olur.
- **Ritme göre kes:** her klibin bitişi, şimdiki süresine en yakın vuruşa (ya da her 2./4. vuruşa)
  çekilir; hız ve hız eğrisi hesaba katılır, video kaynağından uzun yapılmaz.
- **🧲 Mıknatıs:** taşıma ve sağ kırpma tutamağında; eşik ekranda yaklaşık 10 dp.

## 0.7.0 ile gelenler

- **🟩 Yeşil perde:** üst video panelinde açılır; perde rengi (Yeşil, Mavi, Beyaz, Siyah) ve
  hassasiyet seçilir. Renk farkı YCbCr'de ölçülür, kenarlar yumuşatılır, yeşil taşma bastırılır.
  Yalnızca dışa aktarılan videoda görünür (önizleme yüzeyine uygulanamaz).
- **🖼️ Üst video şekli ve hareketi:** kare, yuvarlak köşe, daire; kenar rengi; açı; ◆ ana kareler
  (oynatma çizgisinde pencereyi taşı/büyüt, "Bu ana ekle"). Ana kare varken pencereyi sürüklemek
  o anın ana karesini günceller.
- **🌑 Vinyet:** Ayarla panelinde yedinci kaydırıcı; GPU gölgelendiricisiyle dışa aktarılır,
  basit önizlemede radyal geçişle gösterilir.
- **🌊 Yumuşak başla/bitir:** Ses panelinde klibin kendi sesi için, ses kliplerinde her ses için
  (0,5–3 sn).
- **✨ Hazır yazı stilleri:** tek dokunuşla renk, kutu, yazı tipi, kenar, gölge ve giriş animasyonu.

## 0.6.0 ile gelenler

- **🎨 Ayarla:** parlaklık, kontrast, doygunluk, sıcaklık, renk tonu, solgunluk (−100…+100),
  "✨ Otomatik iyileştir", "Tüm kliplere uygula". Filtre ve ayarlar tek bir renk matrisinde
  birleşir; basit önizlemede fotoğraflarda da görünür.
- **Filtreler (13):** yeni sinema (turuncu-camgöbeği), gece mavisi, pastel, altın saat; her
  filtrede **yoğunluk** kaydırıcısı.
- **🔀 Geçişler (8):** kararma, yakınlaşma, beyaz flaş, yana kayma, yukarı kayma, dönerek,
  uzaklaşma, bulanıklaşma. Her klip sınırına **ayrı** geçiş (zaman çizelgesinde klipler
  arasındaki düğme) ya da hepsine birden; süre 0,25 / 0,4 / 0,7 / 1 sn.
- **✂️ Kadraj:** yakınlaştır (%100–300) ve kaydır; "Doldur" oran boşluğu kalmayacak kadar
  yakınlaştırır.
- **🔤 Yazı:** 7 yazı tipi (modern, klasik, dar, kalın, daktilo, el yazısı, eğlenceli), kenar
  çizgisi (6 renk), gölge, açı. Yazı artık BÖRÜ'nün kendi çizicisiyle çizilir: önizlemedeki
  yazı dışa aktarılan videodakinin aynısıdır.
- **◆ Ana kare animasyonu:** oynatma çizgisini bir ana getir, yazıyı/çıkartmayı yerleştir, ◆'ye
  dokun; başka bir anda tekrarla. Konum, boyut ve açı aradaki yolda yumuşakça değişir. Ana
  kareli yazıyı taşıyınca o anın ana karesi güncellenir.
- **🌊 Müzik:** yumuşak başla / yumuşak bitir (1–5 sn); "Konuşurken müziği kıs": seslendirme
  sırasında müzik kendiliğinden %25'e iner.
- **Dışa aktar:** çözünürlük, kare hızı (kaynağınki / 30 / 24), kalite (standart / yüksek bit
  hızı) ve tahmini dosya boyutu.
- **↷ Yinele** (geri alınanı yeniden uygula).
- **Şablonlar (10):** yeni 🎥 Vlog ve 🌃 Gece neon; hepsi artık klip başına geçiş, renk ayarı,
  yazı tipi/kenar, hareketli başlık (ana kare) ve müzik yumuşatması kullanıyor.
- BÖRÜ sözle: "videonun parlaklığını artır", "videoyu otomatik iyileştir", "videoyu tam ekran
  yap", "klipler arasına dönerek geçiş koy, geçiş süresi 0,7 saniye", "videoya müziği yavaşça
  başlat ve yavaşça bitir", "videoya el yazısı kenarlı "Merhaba" yazısı ekle", "videoyu 24 fps yap".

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
Örnek: [0.10.0](boru-video/ekran-0.10.0.jpg), [0.9.0](boru-video/ekran-0.9.0.jpg), [0.8.0](boru-video/ekran-0.8.0.jpg), [0.7.0](boru-video/ekran-0.7.0.jpg), [0.6.0](boru-video/ekran-0.6.0.jpg), [0.5.0](boru-video/ekran-0.5.0.jpg), [0.3.0](boru-video/ekran-0.3.0.jpg), [0.2.0](boru-video/ekran-0.2.0.jpg).

## Bilinen sınırlar (0.6.0)

- Gerçek telefonda henüz denenmedi; dışa aktarma hızı, canlı önizleme ve desteklenen biçimler
  telefonun kodlayıcısına bağlıdır. Özellikle denenmesi gerekenler: üst video ve bulanık arka
  planın dışa aktarımı (Media3 çok katmanlı birleştirici), ters video kodlayıcısı, mikrofon
  kaydı, otomatik altyazı (Groq Whisper), ses efektlerinin dışa aktarılan videoda duyulması.
- Canlı önizleme katmanlı projeyi açamazsa önce katmansız denenir, olmazsa basit önizlemeye
  geçilir; basit önizlemede üst video ve bulanık arka plan küçük resimle gösterilir.
- Ters video sessizdir ve en çok 30 saniyedir.
- Geçişler klipler üst üste binmeden yapılır (önceki klip çıkarken sonraki girer).
- Basit önizlemede renk ayarı yalnızca fotoğraflarda, geçişler hiç görünmez; dışa aktarılan
  videoda hepsi vardır. Müzik yumuşatması ve kısma telefonda denenmeli (Media3 ses zarfı).
- Otomatik altyazı için BÖRÜ'nün kurulu ve Groq anahtarının girilmiş olması gerekir; ses
  25 MB'ı geçemez.
- Fotoğrafların yönü (EXIF) Media3'e bırakıldı; telefonda denenmedi.
