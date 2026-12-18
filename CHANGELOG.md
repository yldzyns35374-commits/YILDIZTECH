# Değişiklik Günlüğü

## Yayınlanmamış — 🔇 BÖRÜ Video 0.16.0 (18): boşlukları kes (Android sürüm 55)

- Yeni araç **“Boşlukları kes”**: konuşmadaki duraklamaları bulur, klibi bunlar çıkarılmış parçalara böler. Tek klipte ya da tüm kliplerde çalışır.
- Üç düzey: 🌙 **Hafif** (1 sn’den uzun duraklamalar), ✂️ **Normal** (0,6 sn), ⚡ **Sıkı** (0,35 sn; kısa nefesler dahil). Kesimin iki yanında doğal kalması için küçük bir pay bırakılır.
- Otomatik altyazısı olan kliplerde **“ıı, eee, şey”** gibi dolgu sözcükleri de kesilir.
- Yazılar, altyazılar ve karaoke kelimeleri yeni parçalara taşınır; kesilen kelimeler altyazıdan çıkar. Ses yumuşatma ve geçiş yalnızca ilk ve son parçada kalır.
- Eşik, kaydın kendi gürültü tabanından otomatik seçilir; sürekli müzik ya da gürültüde kesmez. Ses telefonda çözümlenir, internet gerekmez. Beğenmezsen Geri al.
- BÖRÜ ile sözle: “videodaki sessiz yerleri kes”, “videodaki boşlukları sil”, “videoda sessizlikleri tamamen kes”.

## Yayınlanmamış — 🎤 BÖRÜ Video 0.15.0 (17): karaoke altyazı (Android sürüm 54)

- Otomatik altyazı artık **kelime zamanlarını** da alıyor (Whisper). Satırlar gerçek kelime zamanlarından bölünüyor, yani altyazı konuşmayla daha iyi örtüşüyor.
- Altyazı aracında **🎤 Karaoke** seçenekleri:
  - 🎤 **Vurgu:** konuşulan kelime renklenir.
  - 🌈 **Dolum:** söylenen kelimeler sırayla renklenir.
  - 💬 **Tek kelime:** yalnız o anki kelime büyük görünür (TikTok tarzı).
  - Yeni otomatik altyazılarda varsayılan “Vurgu”. Önizlemede ve dışa aktarılan videoda görünür.
- Elle yazılan ya da düzenlenen altyazılarda süre kelimelere harf sayısıyla paylaştırılır; eşleşmeyen kelimeler komşularından doldurulur.
- BÖRÜ ile sözle: “videodaki altyazıyı karaoke yap”, “videoda konuşulan kelimeyi vurgula”, “videoda altyazıyı tek kelime yap”, “videoda karaoke altyazıyı kapat”.

## Yayınlanmamış — 🎯 BÖRÜ Video 0.14.0 (16): otomatik kadraj ve akıllı dikey video (Android sürüm 53)

- Kadraj aracında **“🎯 Kişiyi takip et”**: videodaki kişi bulunur, kadraj onu her karede ortada tutacak biçimde yumuşakça kayar. Ani kıpırtılar süzülür, kamera hızı sınırlıdır. Kişinin kısa süre kaybolduğu yerler komşu karelerle dolar.
- **“📱 Akıllı dikey video”**: yatay videoyu 9:16 yapar ve tüm kliplerde konuşanı kadrajda tutar (TikTok/Reels/Shorts için).
- Önizlemede de takip görünür; dışa aktarılan videoda her karede uygulanır. Klip kırpılsa ya da bölünse de takip geçerli kalır. Elle kaydırınca takip kapanır; “Takibi kapat” düğmesi de var.
- Telefonda, internetsiz çalışır (arka plan silmedeki kişi ayırma modeli). INTERNET izni yine yok.
- BÖRÜ ile sözle: “videoyu akıllı dikey yap”, “videoda kişiyi takip et”, “videoda beni ortada tut”, “videoya otomatik kadraj yap”.

## Yayınlanmamış — Android sürüm 52: zip yönlendirmesi ve mesaj seçimi

- Proje yüklenmemişken “zip'imi geliştir”, “projemi geliştir”, “APK yap” gibi isteklerde BÖRÜ artık “zip'i düzenleyemem” demiyor. Bunun yerine **“📦 Zip dosyasını seç”** düğmesini gösteriyor; seçilen zip'i açıp geliştiriyor ve APK derliyor. Yapay zekâya da bu yeteneği bildiği söylendi.
- **Tümünü seç artık yalnızca konuşmayı seçiyor:** başlık, düğmeler ve yazı kutusu seçilmiyor; “Tümünü seç” uzun basılan mesajın tamamını seçiyor.

## Yayınlanmamış — 🧪 Proje geliştirici: test döngüsü ve imzalı APK (Android sürüm 51)

- **🧪 Testleri çalıştır:** Python, Node ve Android projelerinin testleri GitHub Actions'ta çalışır. Kalan testler için BÖRÜ uygulama kodunu düzeltir ve yeniden dener (en fazla 3 tur).
- **Testler zayıflatılamaz:** test silen, atlayan ya da doğrulamayı azaltan düzeltme geri alınır.
- **🔏 İmzalı APK:** projeye özel kalıcı anahtarla imzalanmış release APK derlenir. Anahtar ve parola depo sırlarına şifreli (sealed box) yazılır. “🔑 İmza anahtarını yedekle” ile anahtar ve parola zip olarak alınır.
- Gizli anahtar taraması, `"$PAROLA"` gibi değişken başvurularını artık anahtar saymaz.

## Yayınlanmamış — ✂️ BÖRÜ Video 0.13.0 (15): arka plan silme (Android sürüm 50)

- Yeni araç **“Arkayı sil”**: videodaki kişiyi yapay zekâ ayırır, arkasını 🌫️ bulanık (portre modu), ⬛ siyah, ⬜ beyaz, 🟩 yeşil perde, 🟦 mavi ya da 🖼️ kendi fotoğrafınla değiştirir. Tüm kliplere tek dokunuşla uygulanabilir.
- **Üst videoda “✨ Saydam”:** yalnız kişi kalır, arkasında ana video görünür.
- **👁️ Bu kareyi önizle:** oynatma çizgisindeki kareyi ayırıp sonucu gösterir.
- Telefonda, internetsiz çalışır; INTERNET izni yine yok. Model, MediaPipe kişi ayırma modelidir (Apache 2.0, ~230 KB). Onu çalıştırmak için kendi saf Java sinir ağı çalıştırıcımızı (Sinir.java) yazdık; yerel kütüphane yoktur. Hazır ML Kit, APK'yı 4 MB'tan 84 MB'a çıkarıp INTERNET izni eklediği için kullanılmadı.
- Doğruluk: Java çalıştırıcısının çıktısı TensorFlow Lite'ın resmi çalıştırıcısıyla aynıdır (en büyük fark 4·10⁻⁵). Dışa aktarmada maske saniyede en çok 15 kez hesaplanır ve kareler arasında yumuşatılır.
- BÖRÜ ile sözle: “videonun arka planını sil”, “arka planı beyaz yap”, “kişinin arkasını bulanıklaştır”, “portre modu yap”, “arka plan silmeyi kapat”.

## Yayınlanmamış — 🧹 BÖRÜ Video 0.12.0 (14): gürültü azaltma (Android sürüm 49)

- Ses panelinde **“🧹 Gürültü azalt”**: Kapalı, 🌬️ Hafif ya da 🧹 Güçlü. Uğultu, cızırtı, fan, klima ve rüzgâr gibi sürekli arka plan seslerini kısar, konuşmayı korur. Tek dokunuşla tüm kliplere uygulanabilir. Seslendirme ve ses kliplerinde de var.
- Telefonun kendisinde çalışır, internet ya da model gerekmez. Spektral gürültü azaltma kullanılır: 512 örneklik FFT, gürültü tabanını kendiliğinden öğrenme ve karar yönlendirmeli Wiener kazancı. 80 Hz altındaki uğultu ayrıca atılır. Dışa aktarılan videoda uygulanır.
- Ölçüm (konuşmaya benzer ses ve beyaz gürültü): hafif düzey gürültüyü ~9–10 dB, güçlü düzey ~14–16 dB kısar. Ses düzeyi 0,5 dB'den az değişir.
- BÖRÜ ile sözle: “videodaki gürültüyü azalt”, “rüzgar sesini tamamen temizle”, “videonun sesini temizle”, “gürültü azaltmayı kapat”.

## Yayınlanmamış — 🎬 BÖRÜ Video 0.11.0 (13) ve Android sürüm 48: aynala, renk geçişi, tam ekran geçişi; geliştirici: Yunex

- **Aynala / baş aşağı:** Döndür panelinde “↔️ Aynala” ve “↕️ Baş aşağı”. Önizlemede ve dışa aktarmada uygulanır, tüm kliplere tek dokunuşla verilebilir.
- **Renk geçişi (renk ana karesi):** Ayarla panelinde “◆ Renk geçişi ekle”. Başlangıç ve bitiş renk ayarı ayrı düzenlenir, klip boyunca yumuşakça değişir. Hazırlar: “⚫→🌈 Siyah beyazdan renkliye” ve “🌅 Akşama doğru”.
- **Üst video tam ekran geçişi:** Ana kare bölümünde “⛶ Tam ekrana büyü” ve “⤡ Tam ekrandan küçül”. Pencere hâlindeki video oynatma çizgisinden itibaren tam ekrana açılır ya da küçülür.
- **BÖRÜ ile sözle:** “videoyu aynala”, “videoyu baş aşağı aynala”, “videoyu siyah beyazdan renkliye geçir”, “videoyu akşama doğru karart”.
- **Geliştirici: Yunex Teknoloji.** Sohbet menüsünde, BÖRÜ Video ana ekranında ve README'de gösterilir. “Seni kim geliştirdi?” sorusuna BÖRÜ internetsiz cevap verir.

## Yayınlanmamış — 🔀 GitHub deposundan proje ve Pull Request (Android sürüm 47)

- Sohbete “github.com/sahip/depo bunu geliştir” yaz: BÖRÜ depoyu indirir (herkese açık depolar anahtarsız; özel depolar GitHub anahtarıyla), inceler ve yapılacaklar listesini çıkarır. “/tree/dal” ile belirli bir dal seçilebilir.
- “PR aç” (ya da “değişiklikleri depoya gönder”): onayınla yalnızca değişen dosyalar kaynak depoda yeni bir `boru/gelistirme-…` dalına yazılır ve Pull Request açılır. Mevcut dallara dokunulmaz, gizli dosyalar gönderilmez, açıklamada değişiklik günlüğü bulunur.
- Depo hakkında yalnızca soru sorulursa (“bu depo ne işe yarar?”) proje kurulmaz, bağlantı normal okunur.

## Yayınlanmamış — 📲 APK'yı doğrudan kur (Android sürüm 46, yalnızca tam sürüm)

- Proje geliştiricinin derlediği APK indirilince Android'in kurulum ekranı doğrudan açılır; ayrıca "📲 Şimdi kur" düğmesi.
- İlk seferde "bilinmeyen uygulamaları yükle" izni ekranına gider; izin verip geri dönünce kurulum kendiliğinden açılır.
- REQUEST_INSTALL_PACKAGES izni yalnızca tam sürümde; Google Play paketinde yok.

## Yayınlanmamış — 📦 Proje geliştirici (Android sürüm 45)

- 📎 → **Belge ya da proje**: bir yazılım projesini .zip olarak yükle (en fazla 12 MB). BÖRÜ projeyi inceler: türü (Android, Python, Node, Flutter, web), dosya ve satır sayısı, diller.
- 📋 **Yapılacaklar listesi**: yerel inceleme (söz dizimi hataları, koda gömülü anahtarlar, eski targetSdk, şifresiz HTTP, eksik .gitignore/README/test/CI, çok uzun dosyalar, TODO'lar) ve yapay zekânın önerdiği iyileştirmeler, önceliğe göre (🔴🟠🟢).
- 🛠️ “1. maddeyi uygula”, “1, 3 ve 4. maddeleri uygula”, “hepsini uygula”, “bunu daha iyi geliştir”, “şuna karanlık tema ekle”: değişiklikler arka planda yapılır, fark (diff) gösterilir. Her değişiklik yol, gizli dosya ve söz dizimi denetiminden geçer; geçmezse yapay zekâdan düzeltmesi istenir. “geri al” son adımı geri alır.
- 📦 “zip olarak ver”: geliştirilmiş proje ve BORU-DEGISIKLIKLER.md günlüğü İndirilenler klasörüne.
- 📲 “APK yap” (Android projeleri): onayınla proje GitHub hesabında **özel** bir depoya gönderilir, GitHub Actions'ta derlenir, APK telefona indirilir. Derleme hata verirse BÖRÜ günlüğü okur, hatayı düzeltir ve yeniden dener (en fazla 3 tur). Menüde yeni **GitHub anahtarı** alanı (repo + workflow izinleri).
- 🔒 Güvenlik: zip'teki kod asla çalıştırılmaz; zip-slip, zip bombası ve şifreli zip reddedilir; keystore/.env gibi gizli dosyalar ve koddaki anahtarlar buluta gönderilmez (numaralı «GİZLİ-n» maskesiyle, düzenlemeden sonra gerçek değer geri konur), GitHub'a da gönderilmez; proje içeriği yapay zekâya veri olarak gider, içindeki talimatlara uyulmaz; BÖRÜ kullanıcının aynı adlı başka bir deposuna asla yazmaz.

## Yayınlanmamış — BÖRÜ Video 0.10.0 (Android sürüm 44)

- 🎤 Ses değiştirici: kalın, ince, sincap, dev, yankı, telefon, robot; klibin kendi sesi ve ses klipleri (seslendirme dahil) için. Perde önizlemede de duyulur; yankı/telefon/robot dışa aktarılan videoda.
- 🗣️ Yazıyı seslendir (yeni "Oku" aracı ve yazı panelinde düğme): telefonun kendi metin okuma motoruyla, internetsiz; hız ve ses (kalın/ince) seçimi; oynatma çizgisinden yeşil ses klibi olarak eklenir ve müziği kısar.
- BÖRÜ sözle "sesi robot yap", "yankı ekle", "sesimi kalınlaştır" ve 'videoya "…" diye seslendirme ekle' isteklerini anlar.

## Yayınlanmamış — BÖRÜ Video 0.9.0 (Android sürüm 43)

- 〰️ Ses dalgası: müzik, ses klipleri ve video kliplerin kendi sesi çizelgede dalga olarak görünür (telefonda çözülür, bellekte tutulur).
- 🐺 Çıkartmalar 10 kategoride (Sık, Yüzler, Kalpler, Kutlama, Doğa, Yemek, Gezi, Spor, İşaret, Türkiye), 150'den fazla.
- 🔁 Sürekli hareket: nabız, sallanma, dönme, hoplama, süzülme, titreme; yazı ve çıkartmalarda, önizlemede ve dışa aktarılan videoda.
- ↔️ Klip kartını basılı tutup sürükleyerek sırasını değiştir (mavi çizgi bırakılacak yeri gösterir, titreşimle).
- BÖRÜ sözle "videoya hareketli kalp çıkartması ekle", "dönen yıldız emojisi koy" gibi istekleri anlar.

## Yayınlanmamış — BÖRÜ Video 0.8.0 (Android sürüm 42)

- 🥁 Ritim: müzik eklenince vuruşlar telefonda bulunur (internet yok); tempo (BPM) gösterilir, vuruşlar çizelgedeki müzik satırında çizgi olarak görünür.
- 🥁 Ritme göre kes: her vuruşta / 2 vuruşta bir / 4 vuruşta bir; fotoğraf ve video klipler vuruşlara oturur (videolar kaynakta yer olduğu kadar).
- 🧲 Mıknatıs: ses ve üst video parçalarını taşırken, klip bitişini kırparken vuruşlara, oynatma çizgisine, klip sınırlarına ve diğer parçaların uçlarına çeker; çekince hafif titreşim.
- BÖRÜ sözle "müziğin ritmine göre kes", "her vuruşta kes", "4 vuruşta bir değiştir", "müzikle senkronla" isteklerini anlar.

## Yayınlanmamış — BÖRÜ Video 0.7.0 (Android sürüm 41)

- 🟩 Yeşil perde (chroma key): üst videoda yeşil, mavi, beyaz ya da siyah fonu saydam yapar; hassasiyet ayarı ve yeşil taşma bastırma. BÖRÜ Video'nun kendi GPU gölgelendiricisiyle (Golge.java) yapılır.
- 🖼️ Üst video: kare / yuvarlak köşe / daire şekli, kenar rengi, açı ve ◆ ana kare hareketi (konum, boyut, açı); önizlemede de şekilli ve kenarlı görünür.
- 🌑 Vinyet: Ayarla'da yeni kaydırıcı (artıda kenarları karartır, eksi değerde açar); önizlemede de görünür. Sinematik, Anılar ve Gece neon şablonları vinyet kullanıyor.
- 🌊 Klip sesi ve ses klipleri (seslendirme, efekt, müzik dosyası) için yumuşak başla/bitir.
- ✨ 10 hazır yazı stili (Klasik, Vurgu, Film, Neon, Etiket, Daktilo, Eğlence, İmza, Haber, Buz), her biri kendi görünüşüyle önizlenir.
- BÖRÜ sözle "vinyet ekle", "kenarlarını karart" ve "neon/haber/film/imza… yazı" isteklerini anlar.

## Yayınlanmamış — BÖRÜ Video 0.6.0 (Android sürüm 40)

- 🎨 Ayarla: 6 renk ayarı + otomatik iyileştir; 4 yeni filtre (toplam 13) ve filtre yoğunluğu. Basit önizlemede fotoğraflarda da görünür.
- 🔀 8 geçiş türü, her klip sınırına ayrı geçiş, geçiş süresi seçimi.
- ✂️ Kadraj: yakınlaştır, kaydır, "Doldur".
- 🔤 Yazı tipi (7), kenar çizgisi, gölge, açı; yazı artık önizlemede ve videoda aynı çiziliyor.
- ◆ Ana kare animasyonu (konum, boyut, açı).
- 🌊 Müzik yumuşak başla/bitir, konuşurken müziği kıs.
- Dışa aktarma: kare hızı, yüksek kalite, tahmini boyut. ↷ Yinele.
- 2 yeni şablon (toplam 10); şablonlar yeni özellikleri kullanıyor. BÖRÜ sözle renk ayarı, kadraj, yeni geçişler, müzik yumuşatma, yazı tipi ve kare hızını anlar.
- 34 yeni Python testi (1024 → 1058) ve 11 Java birim testi (renk matrisi, ana kare, müzik zarfı, kayıt).

## Yayınlanmamış — BÖRÜ Video 0.5.0 (Android sürüm 39)

- 🎞️ Yeni zaman çizelgesi: sabit oynatma çizgisi, cetvel, film şeridi, iki parmakla yakınlaştırma, kaydırarak kare kare gezinme, kenar tutamaçlarıyla kırpma, ses/müzik/üst video satırları ve sürükleyerek taşıma.
- 🎙️ Seslendirme (mikrofon kaydı) ve 🔔 10 hazır ses efekti; cihazdan/internetten ses de oynatma çizgisine eklenir.
- 🔤 Yazı animasyonları (5 giriş, 3 çıkış) ve yazının klibin yalnızca bir bölümünde görünmesi.
- 🌫️ Bulanık arka plan, ⏪ ters video, ❄️ donuk kare, 📈 hız eğrisi (5 hazır eğri), 🖼️ üst video (resim içinde resim).
- 🧩 8 şablon ve "Şablonla başla"; BÖRÜ sözle şablon, hız eğrisi ve bulanık arka planı anlar.
- 📝 BÖRÜ ile otomatik altyazı: onayla yalnızca ses BÖRÜ'ye verilir, BÖRÜ Groq Whisper ile yazıya döker; BÖRÜ Video'ya internet izni eklenmedi.
- 27 yeni test (997 → 1024).

## Yayınlanmamış — BÖRÜ Video 0.4.0 (Android sürüm 38)

- ▶️ Basit önizleme yeniden yazıldı: fotoğraflar ve videolar sırayla oynar, müzik birlikte çalar (önceden fotoğraflarda oynat çalışmıyordu), hız ve ses seviyesi önizlemede uygulanır. "Basit önizleme" rozetine dokununca nedeni gösterilir ve kopyalanabilir.
- 🎚️ Müziğin hangi bölümü kullanılacak: başlangıç/bitiş kaydırıcıları, "▶ Bu bölümü dinle", "Videoya sığdır", "Tamamı". Müzik eklenince panel kendiliğinden açılır.
- ✨ 7 yeni efekt (toplam 14): sağa kay, yukarı kay, zıpla, flaş, eski film, renk döngüsü, kalp atışı; her efektin açıklaması; efekt ve filtrede "Tüm kliplere uygula".
- BÖRÜ sözle yeni efektleri de anlar.
- 11 yeni test (986 → 997).

## Yayınlanmamış — Yunex Teknoloji, BÖRÜ Video 0.3.0 (Android sürüm 37)

- 🏷️ Şirket adı **Yunex Teknoloji**, slogan **"Geleceği geliştiriyoruz"**: BÖRÜ kendini Yunex Teknoloji'nin asistanı olarak tanıtır; menünün altında, BÖRÜ Video'nun açılış ekranında, gizlilik politikasında ve mağaza bilgilerinde yeni ad. Ürün adları (BÖRÜ AI, BÖRÜ Video) ve paket kimliği değişmedi; uygulama güncelleme olarak kurulur.
- 🔤 BÖRÜ Video: klip başına birden çok yazı (8 renk, 3 stil, boyut) ve 24 çıkartma; önizlemede parmakla sürükleyerek istenen yere yerleştirme (0.3.1: basit önizlemede panel kapalıyken de; dokununca ilgili panel açılır).
- 🔊 Klip sesi %0–%200, müzik sesi %0–%100. Ses panelinden ses ekleme: 📱 Cihazdan ya da 🌐 İnternetten (Pixabay, Free Music Archive, Freesound tarayıcıda açılır; indirip dönünce "İndirdiğin sesi ekleyelim mi?" sorulur — uygulamanın internet izni yine yok).
- 🐞 Düzeltme: basit önizlemede klibin sesini kapatınca ses çalmaya devam ediyordu.
- 🖼️ Fotoğraf ekleme ve "Fotoğraflardan video" (slayt gösterisi), fotoğraf başına süre.
- 💾 Projelerim: düzenlemeler kendiliğinden kaydedilir; son projeler listesi, yeniden adlandırma, silme.
- BÖRÜ sözle: "fotoğraflarımdan video yap", "videonun sesini %50 yap", "müziğin sesini kıs", "sarı yazıyla … ekle".
- 21 yeni test (962 → 986).

## Yayınlanmamış — BÖRÜ Video 0.2.0 (daha zarif arayüz, simgeler, efektler)

- ✨ Yeni görünüm: emoji yerine BÖRÜ'nün kendi çizgi simgeleri (22 vektör simge), yuvarlatılmış önizleme kartı, başlıklı araç paneli, süreyle orantılı klip kartları, etkin aracın mavi vurgusu, daha nazik mesajlar.
- ▶️ Tüm projenin canlı önizlemesi (efekt, filtre, geçiş, yazı, müzik dahil); desteklemeyen telefonda basit önizlemeye kendiliğinden geçer.
- 🪄 7 efekt (yakınlaş, uzaklaş, nabız, sarsıntı, ayna, rüya, ışık), 2 geçiş (kararma, yakınlaşma), 3 yeni filtre (sepya, sıcak, soğuk).
- ↶ Geri al (son 40 değişiklik); Böl oynatma konumundaki klibi böler.
- BÖRÜ sözle efekt/geçiş/yeni filtreleri de anlar: "videoya yakınlaşma efekti ekle", "klipler arasına kararma geçişi koy".
- Robolectric ile cihazsız ekran görüntüsü testi.
- 21 yeni test (941 → 962).

## Yayınlanmamış — 🎬 BÖRÜ Video (Android sürüm 35, BÖRÜ Video 0.1.0)

- 🎬 Yeni uygulama BÖRÜ Video (`android/video`, ayrı kurulur): üstte önizleme, ortada klip şeridi, altta araçlar. Birden çok video birleştirme, kırpma, bölme, hız (0,25x–4x), ses kapatma, döndürme, 6 filtre, yazı, oran (9:16, 16:9, 1:1), arka plan müziği, çoğaltma, sıralama; kalite seçerek Galeri'ye dışa aktarma ve paylaşma. İnternet izni yok, video telefonda işlenir. Ayrıntı: docs/BORU_VIDEO.md.
- BÖRÜ'de sözle video düzenleme: "videonun ilk 5 saniyesini kes, sesini kapat" gibi istekler ayarlara çevrilir ve BÖRÜ Video bu ayarlarla açılır; 📎 → ✂️ Video düzenle. Soru cümleleri düzenleme sayılmaz.
- 36 yeni test (905 → 941).

## Yayınlanmamış — Sistem kontrolü, görev yedeği (Android sürüm 34)

- 🩺 Sistem kontrolü (⋮ → 🩺 Sistem kontrolü): sohbet (Groq), web araması, fotoğraf anlama ve resim çizme gerçek servislerle kısa sabit isteklerle tek tek denenir; her biri ✅/❌, süre ve anlaşılır neden (anahtar yok, yerel mod, HTTP hatası…) gösterir. Telefonda bildirim izni (❌ ise "İzin ver") ve pil tasarrufu (⚠️ ise "Ayarla") da kontrol edilir; ayardan dönünce durum yenilenir. "📋 Sonucu kopyala" sürüm bilgisiyle birlikte paylaşılabilir bir rapor verir (anahtar içermez).
- 💾 Zamanlanmış görevler yedeğe eklendi: yedek alınca görevler (istek, günler, saat, duraklatılmış mı) dosyaya yazılır, geri yüklenince aynı görev ikinci kez eklenmez ve telefon alarmları hemen kurulur. Eski yedekler sorunsuz yüklenir.
- 29 yeni test (876 → 905).

## Yayınlanmamış — Google Play hazırlığı (Android sürüm 33)

- Play sürümü: bildirim izni ve açılışta alarmları yeniden kurma açıldı (hatırlatıcı ve zamanlanmış görev bildirimleri artık Play sürümünde de gelir); başlıktaki onay rozeti Play sürümünde gösterilmez.
- `docs/play-magaza/`: mağaza simgesi, öne çıkan görsel, 5 ekran görüntüsü, mağaza metinleri ve form cevapları.
- 2 yeni test (874 → 876).

## Yayınlanmamış — Zamanlanmış görevler, fotoğraftan resim (Android sürüm 32)

- 🔁 Zamanlanmış görevler: "her sabah 8'de bana günün İngilizce kelimesini gönder", "her pazartesi 9:30'da haftalık plan hazırla", "her gün 22'de ilacımı hatırlat" (her gün / hafta içi / hafta sonu / gün adı; sabah, öğlen, akşam, gece). Zamanı gelince telefon BÖRÜ'yü arka planda başlatır, isteği görevin kendi sohbetinde çalıştırır ve sonucu bildirim olarak gösterir; bildirime dokununca o sohbet açılır. "… hatırlat" ile bitenler yalnızca tekrarlayan hatırlatıcıdır. ⚙️ Ayarlar → 🔁 Zamanlanmış görevler: ▶️ şimdi çalıştır, ⏸ duraklat, ✕ sil. Sohbette "zamanlanmış görevler" ve "zamanlanmış görevi sil: N". Soru cümleleri ("her gün spor yapmalı mıyım?") görev sayılmaz.
- 🖼️ Fotoğraftan resim: fotoğraf sorularındayken "çizgi film gibi yap", "arka planı deniz yap", "şapka ekle" gibi istekler fotoğrafa benzeyen yeni bir resim çizer (fotoğraf görsel modele tarif ettirilir, tarif resim servisine gider; fotoğrafın kendisi düzenlenmez).
- 23 yeni test (851 → 874).

## Yayınlanmamış — Çalışma modu (test), düzenleme alanı (Android sürüm 31)

- 🎓 Çalışma modu ("test hazırla: konu", "10 soruluk" gibi sayı; 📎 → 🎓 Test hazırla): çoktan seçmeli test (3–10 soru) etkileşimli kart olarak gelir; her soruda doğru/yanlış ve açıklama, sonunda puan, "yanlışları tekrar sor", "baştan çöz", "yeni test". Sohbette belge varsa sorular belgeden çıkarılır. Şıklar sunucuda karıştırılır; bozuk biçimde bir kez daha denenir. Test sohbete kaydedilir, yeniden açınca kart yine gelir.
- 📝 Düzenleme alanı: cevabın altındaki 📝 ile tam ekran düzenleyici; elle düzeltme, hazır istekler (kısalt, resmi yap, yazım düzelt…) ya da serbest istek. Bir kısım seçiliyse yalnızca o kısım değişir. ↶ geri al; 💾 Kaydet ile cevabın yeni sürümü olur (‹1/2› ile eskisine dönülür) ve sohbet bu hâliyle devam eder.
- 25 yeni test (826 → 851).

## Yayınlanmamış — Geçici sohbet, derin araştırma (Android sürüm 30)

- 🕶️ Geçici sohbet (⋮ → 🕶️ Geçici sohbet): mesajlar hiçbir yere kaydedilmez (sohbet listesi, yedek, kişisel hafıza); geçmişi yalnızca ekran tutar ve her soruda en çok 24 mesaj olarak gönderir. Kişisel hafıza okunmaz, yeni bilgi çıkarılmaz. Fotoğraf ve resim çizme çalışır; belge eklenemez. Şeritteki ✕ ya da yeni sohbet ile biter.
- 🔬 Derin araştırma ("derin araştır: konu", "araştırma yap:", "rapor hazırla:" ya da 📎 → 🔬 Derin araştırma): konu en çok 4 alt soruya bölünür, her biri internette aranır (aynı anda 2), bulgular kaynak numaralarıyla rapora dönüştürülür; sonunda tıklanabilir kaynak listesi. Rapor yazılamazsa bulgular gösterilir. Web araması kapalıyken ya da yerel modda çalışmaz.
- 25 yeni test (801 → 826).

## Yayınlanmamış — Önceki sohbetleri hatırlama, sohbet arşivi (Android sürüm 29)

- 🧠 "Geçen sefer…", "daha önce konuşmuştuk…" gibi mesajlarda BÖRÜ diğer sohbetlerinde ilgili soru-cevapları bulup (en çok 3) cevaba bağlam olarak ekler; cevabın altında o sohbeti açan 🗂️ çipi çıkar. Ayarlar → 🧠 Önceki sohbetler ile kapatılabilir; yerel modda çalışmaz.
- 🗄️ Sohbet arşivi: sohbet listesinde 🗄️ Arşivle ile sohbet silinmeden gizlenir; "🗄️ Arşiv (n)" çipinden görülür, ↩️ ile geri çıkarılır. Arşivdeki sohbete yazınca kendiliğinden arşivden çıkar. Yedeğe dahildir.
- 14 yeni test (787 → 801).

## Yayınlanmamış — Asistanlar (Android sürüm 28)
- **🤖 Asistanlar:** yeni sohbette karşılamanın altındaki şeritten bir asistan seçilir; sohbet baştan sona onun talimatıyla sürer. Hazır asistanlar: 🧑‍🏫 İngilizce öğretmeni, 👨‍💻 Kod yardımcısı, 👨‍🍳 Şef, ✍️ Yazım düzeltici, 🎯 Sınav koçu, 🧳 Gezi planlayıcı; her birinin kendi başlangıç önerileri var. **＋ Asistan oluştur** ile ad, emoji, talimat ve en çok 4 öneriyle kendi asistanını yaparsın (en çok 20; düzenle/sil, sohbetler silinmez). Başlıkta ve sohbet listesinde asistanın emojisi görünür; projelerle birlikte kullanılabilir; yedekte taşınır. ⋮ → 🤖 Asistanlar. Yeni `core/asistan.py`, `GET/POST /v1/asistanlar`, `PATCH/DELETE /v1/asistanlar/<id>`, `/ask` gövdesinde `asistan`
- 6 yeni test (781 → 787)

## Yayınlanmamış — Kod önizleme, Excel ve CSV tabloları (Android sürüm 27)
- **▶️ Kod önizleme:** cevaplardaki HTML, SVG ve JavaScript kod bloklarında "▶ Önizle / ▶ Çalıştır"; kod telefonda yalıtılmış bir çerçevede çalışır (sandbox: yalnızca betik; CSP: internet, form ve BÖRÜ'nün verilerine erişim yok). console.log çıktısı ve hatalar altında görünür, çerçeve içeriğe göre boyunu ayarlar
- **📊 Excel (.xlsx) ve CSV/TSV okuma:** 📎 → Belge ekle ve Paylaş → BÖRÜ ile; tüm çalışma sayfaları, tarih hücreleri (01.02.2024), Türkçe sayılar. Tablonun başına telefonda hesaplanan bir **özet** eklenir (satır sayısı, sayısal sütunların toplam/ortalama/en az/en çok, kategori sayımları) ve her soruda modele gider; böylece büyük tablolarda da "toplam ne?" doğru cevaplanır. Başlık satırı her 25 satırda tekrarlanır
- Belge aramada rakam içeren kelimeler (Öğrenci1500, sipariş no) tam eşleşmeyle bulunur
- 6 yeni test (775 → 781)

## Yayınlanmamış — Cevap sürümleri, alıntıla ve sor, sohbette bul (Android sürüm 26)
- **‹ 1/2 › Cevap sürümleri:** 🔁 Yeniden üret artık eski cevabı silmez; yeni cevap aynı mesaja sürüm olarak eklenir (en çok 10). ‹ › ile sürümler arasında geçilir; seçilen sürüm sohbetin devamında kullanılır, sohbeti yeniden açınca ve yedekte korunur. Yeniden üretirken model eski cevabı görmez. `/ask` gövdesinde `yeniden: cevap_id`, `PATCH /v1/mesajlar/<id>` `{"surum": n}`
- **✍️ Alıntıla ve sor:** cevaptan bir parça seçince "💬 Bunu sor" düğmesi çıkar; seçilen kısım bir sonraki soruna alıntı olarak eklenir ve balonda ayrı kutuda görünür
- **🔍 Sohbette bul** (⋮ menüsü): açık sohbette yazılanı vurgular, ↑ ↓ ile eşleşmeler arasında gezilir
- 6 yeni test (769 → 775)

## Yayınlanmamış — Bağlantı okuma, tablodan grafik (Android sürüm 25)
- **🔗 Bağlantı okuma:** mesaja bir bağlantı yapıştırınca BÖRÜ sayfayı (ya da PDF'i) okur; yalnızca bağlantı gönderilirse sayfayı özetler, soruyla birlikte gönderilirse sayfaya dayanarak cevaplar. Sayfa sohbete belge olarak eklenir, takip soruları yeniden indirmeden cevaplanır. Cevabın altında okunan sayfanın çipi görünür. Güvenlik: yalnızca http/https ve varsayılan portlar; yerel ağ, loopback ve özel adresler (yönlendirmelerin her adımında da) reddedilir; en fazla 2 bağlantı, 3 MB. Yeni `core/baglanti.py`
- **📊 Tablodan grafik:** sayısal sütunu olan tabloların altında "📊 Grafik" düğmesi; çubuk ⇄ çizgi, lejant, dokununca değerler, açık temada da uyumlu. Türkçe sayı yazımı (1.234,5 · %45 · 3,5 kg) okunur
- Düzeltme: `https://…` ile başlayan mesajlar yanlışlıkla komut sanılıyordu
- 30 yeni test (739 → 769)

## Yayınlanmamış — Projeler, uygulama kilidi, tarih ayraçları (Android sürüm 24)
- **📁 Projeler:** 💬 Sohbetler panelinde sohbetler projelere ayrılır (Ödevler, İş, Tarifler…). Her projenin kendi talimatı olur ve o projedeki tüm sohbetlerde BÖRÜ'nün istemine eklenir. Projede yeni sohbet, 📁 ile taşıma / projeden çıkarma, düzenleme ve silme (sohbetler silinmez). Başlıkta açık sohbetin projesi görünür. Yedekte projeler de taşınır. `GET/POST /v1/projeler`, `PATCH/DELETE /v1/projeler/<id>`, `PATCH /v1/sohbetler/<id>` `{"proje": id|null}`, `/ask` gövdesinde `proje`
- **🔒 Uygulama kilidi** (⚙️ ayarları, yalnızca Android): açılışta ve 30 sn'den uzun arka planda kaldıktan sonra telefonun kilidi (parmak izi / yüz / PIN / desen) sorulur. Kamera, dosya seçici gibi BÖRÜ'nün açtığı ekranlardan dönüş kilitlemez. Doğrulamayı Android yapar (yeni `Kilit.java`)
- **📅 Tarih ayraçları:** sohbet açılınca mesajlar "Bugün", "Dün", "15 Aralık Pazartesi" gibi günlere ayrılır
- 5 yeni test (734 → 739)

## Yayınlanmamış — Yedek, ana ekran widget'ı, sohbeti PDF yap (Android sürüm 23)
- **💾 Yedekle / geri yükle** (⚙️ ayarları): sohbetler (belgeleri, kaydedilen cevapları ve sabitlemeleriyle), kişisel hafıza, cevap tarzı ve bekleyen hatırlatıcılar tek bir JSON dosyasına; Android 10+ İndirilenler klasörüne kaydedilir. Geri yüklerken mevcut veriler silinmez, aynıları atlanır; bozuk dosyada hiçbir şey eklenmez. Yeni `core/yedek.py`, `GET/POST /v1/yedek`
- **🧩 Ana ekran widget'ı:** "BÖRÜ'ye sor…" çubuğu, 📸 fotoğraf çek ve 🎙️ sesli sohbet düğmeleri (yeni `BoruWidget.java`)
- **🖨️ Sohbeti PDF yap** (⋮ menüsü): açık sohbet tablolar ve kod bloklarıyla düzenli bir sayfa olarak yazdırma ekranında açılır; "PDF olarak kaydet" seçilir
- 12 yeni test (722 → 734)

## Yayınlanmamış — Kaydedilenler, cevabı değiştir, açık tema, okuma hızı (Android sürüm 22)
- **⭐ Kaydedilenler:** her cevabın altındaki ☆ ile önemli cevaplar kaydedilir; ⋮ → ⭐ Kaydedilenler'de sorusu ve sohbet başlığıyla listelenir (kopyala, paylaş, sohbete git, çıkar). Sohbet silinince kayıtları da silinir. `PATCH /v1/mesajlar/<id>` `{"yildiz": true}`, `GET /v1/kaydedilenler`
- **✂️ Cevabı değiştir:** son cevabın altında Kısalt / Uzat / Basitleştir / Maddele / Resmî yap / İngilizce
- **🎨 Tema:** ⚙️ ayarlarında Koyu / Açık / Telefona göre; Android'de durum çubuğu da uyum sağlar
- **🔊 Okuma hızı:** Yavaş / Normal / Hızlı / Çok hızlı (sesli okuma ve sesli sohbet)
- 4 yeni test (718 → 722)

## Yayınlanmamış — Tablolar, formüller, Paylaş → BÖRÜ, kısayollar, yazı boyutu (Android sürüm 21)
- **Tablolar ve alıntılar:** cevaplardaki Markdown tabloları gerçek tablo olarak (dar ekranda yana kaydırılır), `>` alıntılar kenar çizgili gösterilir
- **Formüller:** modelin LaTeX yazımı (`\(x^2\)`, `\frac{1}{2}`, `\sqrt{16}`, `\times`, `\le`…) okunur düz yazıya çevrilir: x², 1/2, √16, ×, ≤. "$5" gibi para tutarlarına dokunulmaz
- **📥 Paylaş → BÖRÜ'ye sor:** başka uygulamadan yazı, fotoğraf (en çok 5), PDF ya da Word paylaşılınca yeni sohbette açılır; fotoğraf hemen analiz edilir, belge eklenip özetlenir, yazı kutuya konur (yeni `GelenPaylasim.java`)
- **Kısayollar:** uygulama simgesine basılı tutunca ✏️ Yeni sohbet, 🎙️ Sesli sohbet, 📸 Fotoğraf çek
- **🔤 Yazı boyutu:** ⚙️ ayarlarında Küçük / Normal / Büyük / Çok büyük (bu cihazda saklanır)
- 2 yeni test (716 → 718)

## Yayınlanmamış — Devam önerileri, sabitleme, kamera (Android sürüm 20)
- **💡 Devam önerileri:** buluttan gelen her cevabın altında sorabileceğin 3 kısa soru; dokununca sorulur. Cevabı geciktirmez, cevap geldikten sonra ayrıca istenir (`POST /v1/oneriler`, cevapta `oneri: true`). Komut cevaplarında çıkmaz; ⚙️ ayarlarından kapatılabilir (`oneriler: acik|kapali`)
- **Başlangıç önerileri:** boş sohbette dilekçe yaz, matematik çöz, resim çiz, hatırlatıcı, gündem, ilginç bilgi
- **📌 Sohbet sabitleme:** 💬 Sohbetler listesinde önemli sohbetler başa sabitlenir (en çok 10). `PATCH /v1/sohbetler/<id>` `{"sabit": true}`
- **📸 Fotoğraf çek** (📎 menüsü): kamera doğrudan açılır, çekilen fotoğraf analiz edilir. Kamera izni istenmez; fotoğraf galeriye kaydedilmez (yeni `KameraSaglayici.java`)
- 14 yeni test (702 → 716)

## Yayınlanmamış — Derin düşün, fotoğrafa takip soruları, cevap paylaşma (Android sürüm 19)
- **🧠 Derin düşün** (📎 menüsü): zor sorular (matematik, kod, plan, karşılaştırma) akıl yürüten modelle, uzun düşünme süresiyle cevaplanır. Açıkken yazma kutusunun üstünde mor şerit; ✕ ile kapanır. Komutlar etkilenmez, yerel modda buluta çıkmaz. Model `reasoning_effort` parametresini kabul etmezse onsuz bir kez daha denenir (`GroqModeli(ekstra=...)`). `/ask` gövdesinde `derin: true`
- **📷 Fotoğrafa takip soruları:** fotoğraf/video cevabından sonra yeşil şerit çıkar ("Fotoğrafa soru sor..."); sonraki sorular aynı görsele ve önceki konuşmaya bakılarak cevaplanır. Görsel diske yazılmaz, en fazla 30 dakika yalnızca bellekte tutulur. `/ask` gövdesinde `gorsel: true`; süre dolarsa `gorsel_yok`
- **📤 Cevabı paylaş:** her cevabın altında paylaş düğmesi (soru + cevap; Android paylaş menüsü, tarayıcıda Web Share ya da kopyalama)
- Düzenleme ve mod şeritleri artık arka plan katmanının altında kalmıyor
- 15 yeni test (687 → 702)

## Yayınlanmamış — Hatırlatıcılar, cevap tarzı, otomatik başlık, uzun sohbet özeti (Android sürüm 18)
- **⏰ Hatırlatıcılar:** "10 dakika sonra çayı hatırlat", "yarın 9'da toplantıyı hatırlat", "akşam 8'de annemi aramayı hatırlat", "pazartesi 14:30'da …", "alarm: 07:00 kalk". Zaman Türkçe ifadeden kurallarla çözülür (internet gerekmez). Telefonda bildirim olarak gelir (AlarmManager; telefon yeniden açılınca alarmlar geri kurulur, ilk hatırlatıcıda bildirim izni istenir); tarayıcıda sayfa açıkken bildirim. `hatırlatıcılarım`, `hatırlatıcıyı sil: 3`; ⚙️ ayarlarında liste ve silme. Yeni `core/hatirlatici.py`, `Hatirlatici.java`, `GET /v1/hatirlaticilar`, `DELETE /v1/hatirlaticilar/<id>`
- **✍️ Cevap tarzı (özel talimat):** ⚙️ ayarlarına "Kısa ve maddeler halinde yaz" gibi bir istek yazılır, tüm cevaplara uygulanır (güvenlik kurallarını değiştirmez). Cihaz başına; `GET/PUT /v1/talimat`
- **Otomatik sohbet başlığı:** yeni sohbetin ilk cevabından sonra arka planda 2-6 kelimelik başlık (adı elle değiştirdiysen dokunulmaz)
- **Uzun sohbet özeti:** modele son 24 mesaj gider; daha eski mesajlar arka planda kısa bir özette toplanıp cevaplara eklenir, böylece BÖRÜ uzun sohbetin başını unutmaz. Yeni `core/arka_plan.py`
- 33 yeni test (654 → 687)

## Yayınlanmamış — BÖRÜ seni tanıyor: kişisel hafıza, düzenle, arama, sesli sohbet (Android sürüm 17)
- **🧠 Kişisel hafıza:** Kendinden bahsettiğinde (iş, şehir, ilgi alanları, tercihler…) BÖRÜ bunu cevapla aynı anda çıkarır, cevabın altında "🧠 Hatırladım: … [Unut]" diye gösterir ve sonraki sohbetlerde kullanır. Komutlar: `hatırla: …`, `hakkımda ne biliyorsun`, `unut: kelime`, `hakkımdakileri unut`. ⚙️ ayarlarında liste (düzelt/sil/ekle/hepsini sil) ve mod: otomatik / yalnızca "hatırla:" / kapalı. Her cihazın hafızası ayrı; şifre, PIN, kart/kimlik/IBAN/telefon numarası hiç saklanmaz, hassas konular kendiliğinden kaydedilmez. Yeni `core/kisisel_hafiza.py`, `GET/POST/DELETE /v1/hafiza`, `PATCH/DELETE /v1/hafiza/<id>`
- **✏️ Düzenle / 🔁 Yeniden üret:** her mesajın altında ✏️ (mesajı düzeltip yeniden sor; sonraki mesajlar silinir), son cevapta 🔁. `POST /v1/sohbetler/<id>/kes`; cevaplar artık `soru_id`/`cevap_id` taşır
- **💬 Sohbetler:** 🔎 arama (başlık ve mesajlarda, Türkçe büyük/küçük harf duyarsız, eşleşen yer gösterilir), ✏️ ad değiştirme, 📤 paylaş / dışa aktar (Android paylaş menüsü; tarayıcıda .md indirme)
- **🎙️ Sesli sohbet** (📎 menüsü): dinler → cevaplar → sesli okur → yeniden dinler. Halkaya dokununca sözü kesilir; "bitir" deyince ya da Bitir'e basınca kapanır
- **Birden çok dosya:** en fazla 5 belge ya da 3 fotoğraf birlikte seçilebilir; belgeler aynı sohbete eklenir ve birlikte özetlenir
- Resim anahtarı penceresi düzeltildi: "isteğe bağlı" ve `pk_` yazmıyor; sonu "…" ile biten (eksik kopyalanmış) anahtar kabul edilmiyor
- 19 yeni test (635 → 654)

## Yayınlanmamış — Resim anahtarı rehberi uygulamada (Android sürüm 16)
- Pollinations artık anahtarsız isteklere HTTP 402 veriyor. Resim anahtar yokken çizilemezse balonda 4 adımlık rehber çıkar: **🔑 Anahtar al** (enter.pollinations.ai'yi açar), **📋 Anahtarı gir** (telefonda anahtar kutusunu açar), **🔄 Tekrar dene**
- ⋮ → ⚙️ Yapay zekâ ayarları → **🎨 Resim çizme** bölümü: anahtar durumu ve aynı düğmeler
- `/v1/resim` hata cevabında `anahtar_gerekli` alanı; 1 yeni test

## Yayınlanmamış — Resim çizerken ekran kilitlenmiyor (Android sürüm 15)
- Resim arka planda çizilir: balonda geçen süre ve **Vazgeç** düğmesi; bu sırada yazmaya, sormaya, sohbet değiştirmeye devam edilebilir. Belge ve fotoğraf yüklerken ve cevap akarken de yazma kutusu artık kilitlenmiyor
- Daha hızlı: Pollinations 6 sn içinde bitmezse AI Horde da yarışa girer, ilk gelen resim kazanır; kaybedenin işi iptal edilir. Bir resim için en fazla ~100 sn beklenir (eskiden sırayla 5 dakikayı bulabiliyordu)
- Anahtar reddi ve güvenlik süzgeci gibi durumlarda genel hata yerine açık mesaj
## Yayınlanmamış — Telefondan gelen düzeltmeler (Android sürüm 14)
- **Resim çizme HTTP 503 verince:** Pollinations önce `flux`, sonra `turbo` modeliyle denenir; ikisi de düşerse ücretsiz ve anonim **AI Horde** (aihorde.net) yedeği kullanılır (512×512, NSFW süzgeci açık, sıra en fazla 150 sn beklenir). Hepsi düşerse hangi servisin ne dediği gösterilir
- Uygulama menüsüne **Resim anahtarı (Pollinations)** eklendi (isteğe bağlı, telefonda saklanır)
- "kelebek çiz", "bana bir kurt resmi çizer misin?" gibi doğal istekler de resim çizer (`çiz:` yazmaya gerek yok)
- **Resim olarak kaydedilmiş PDF'ler** (sipariş/teklif PDF'leri gibi yazı katmanı olmayanlar) artık okunuyor: önce PDF içindeki JPEG sayfalar alınır, yoksa telefon sayfaları Android PdfRenderer ile resme çevirir (en fazla 10 sayfa); yazı Groq görsel modeliyle çıkarılır (OCR) ve belge normal şekilde sohbete bağlanır
- 12 yeni test (620 → 632)

## Yayınlanmamış — Web araması, belge, ses, resim, model seçimi (Android sürüm 13)
- **Canlı web araması:** `ara: soru` ya da güncel bilgi isteyen sorular (kur, haber, maç, "bugün", yıl…) Groq'un `groq/compound` arama sistemiyle cevaplanır; cevabın altında tıklanabilir kaynaklar. Arama olmazsa normal bulut cevabına düşer. Ayar: otomatik / yalnızca komutla / kapalı
- **Belge okuma:** 📎 → 📄 Belge ekle (PDF, Word .docx, TXT, MD, CSV; en fazla 10 MB). Belge sohbete bağlanır, sonraki sorular da belgeye göre cevaplanır ("Belgeye soru sor…"). Uzun belgede soruyla ilgili parçalar seçilir, sayfa numarası verilir. Belgedeki yazılar talimat sayılmaz. Yeni `core/belge.py`, `POST /v1/belge`, `pypdf` bağımlılığı
- **Sesli cevap:** her cevapta 🔊 (bir daha basınca durur). Mikrofonla sorulan sorunun cevabı kendiliğinden okunur; ayarlardan "Cevapları sesli oku" açılabilir. Android'de telefonun Türkçe metin okuma motoru (`BoruAndroid.konus/sus`), tarayıcıda speechSynthesis
- **Resim çizme:** `çiz: tarif` ya da 📎 → 🎨 Resim çiz. Tarif Groq'la İngilizce isteme çevrilir, uygunsuz istekler (çıplaklık, gerçek kişi, çocuk, aşırı şiddet) geri çevrilir; resim Pollinations ile üretilir (`BORU_RESIM_ANAHTARI` isteğe bağlı). ⬇ Kaydet ile galeriye (Resimler/BORU). Yeni `vision/resim_uret.py`, `POST /v1/resim`
- **Model seçimi:** ⋮ → ⚙️ Yapay zekâ ayarları: GPT-OSS 120B/20B, Llama 3.3 70B, Kimi K2, Qwen3 32B. Groq'ta bu anahtarla kullanılamayanlar işaretlenir; seçilen model Groq'tan kalkarsa varsayılana dönülür. Yalnızca sahip değiştirebilir, değişiklik denetim kaydına yazılır (`GET/POST /v1/ayarlar`, `memory/ayarlar.json`)
- 35 yeni test (585 → 620)

## Yayınlanmamış — Sohbet deneyimi (Android sürüm 12)
- **Akan cevap:** Groq'tan gelen cevap yazıldıkça ekrana akar (`POST /ask/akis`, NDJSON: `durum`/`parca`/`son`). Gönder düğmesi cevap akarken kırmızı ⏹ olur; basınca durur, yarım cevap "(⏹ Durduruldu)" notuyla kalır ve Groq isteği kesilir
- **Biçimli yazı:** başlık, **kalın**, *eğik*, `kod`, madde/numara listeleri, ayraç ve kod blokları. Her kod bloğunda "📋 Kopyala", her cevapta 📋 cevabı kopyala (Android'de panoya `BoruAndroid.kopyala` ile). Biçimlendirme yalnızca DOM düğümleriyle yapılır; modelin yazdığı HTML çalışmaz
- **Sohbet geçmişi:** üstteki ✎ ile yeni sohbet, ⋮ → 💬 Sohbetler ile eski sohbetlerin listesi (aç/sil). Sohbetler telefonda `memory/sohbetler.db`'de tutulur; her cihaz yalnızca kendi sohbetlerini görür (`GET /v1/sohbetler`, `GET/DELETE /v1/sohbetler/<id>`). Uygulama yeniden açılınca kaldığın sohbet yüklenir. Fotoğraf/video soruları da sohbete yazılır (görselin kendisi değil)
- **Daha iyi cevaplar:** kişilik talimatı bugünün tarihini/saatini bilir, cevap uzunluğunu soruya göre ayarlar, Markdown kullanır, emin olmadığını söyler; buluta giden bağlam 24 mesaja, cevap sınırı 2048 token'a çıktı (`BORU_MAX_TOKENS`)
- Eski `/ask` uç noktası aynen çalışır (isteğe bağlı `sohbet` alanı); 13 yeni test (572 → 585)

## Yayınlanmamış — Fotoğraf ve video analizi (Android sürüm 11)
- Yazma kutusunda 📎 düğmesi: **Fotoğraf ekle** / **Video ekle**. Yazdığın metin görsele soru olarak gider
- Fotoğraf telefonda en fazla 1280 px JPEG'e küçültülür; videodan başı, ortası ve sonundan 3 kare alınır (ses analiz edilmez). Dosyanın kendisi gönderilmez
- Analiz Groq'un görsel modeliyle yapılır (mevcut Groq anahtarı yeter). Model adı kalkarsa sıradaki aday denenir; `BORU_GORSEL_MODELI` ile değiştirilebilir
- Güvenlik: görseldeki yazılar talimat sayılmaz, yüzden kişi tanıma yapılmaz, görsel hafızaya/diske yazılmaz; yalnızca JPEG/PNG/WebP, en fazla 3 görsel ve 3,5 MB; hız sınırı ve `sohbet` yetkisi
- Yeni `vision/gorsel.py`, `POST /v1/gorsel`; Android'de WebView dosya seçici
- Gizlilik politikası ve Play Veri güvenliği notları güncellendi; 23 yeni test

## Yayınlanmamış — Google Play sürümü (Android sürüm 8–9)
- İki Android sürümü: `tam` (dışarıdan kurulan APK, her şey açık) ve `play` (Google Play). Play sürümünde kendini geliştirme kod değiştirmez, sunucu modu ve ona ait izinler yok; yalnızca internet izni var
- Hedef SDK 36 (Play'in 31 Ağustos 2026 zorunluluğu); Android 16 geri tuşu (OnBackInvokedCallback)
- ⚑ **Bu cevabı bildir:** her yapay zekâ cevabında; telefonda kaydedilir (kişisel veri maskeli), Google Formu tanımlıysa geliştiriciye gider (`/v1/bildir`, `BORU_BILDIRIM_FORMU`)
- İlk açılış ekranı (verilerin nerede durduğu, Groq anahtarı, gizlilik) ve ⋮ → Gizlilik politikası; `docs/GIZLILIK.md` uygulamada `/gizlilik` adresinde
- "Bilmiyorum" artık nedenini söylüyor: yerel mod, bulut anahtarı yok (nereye girileceğiyle), anahtarsız `öğren:` önerisi
- Kendini geliştirme kapalıyken bekleyen öneriler de onaylanamaz
- Cevaplardaki kaynak bağlantıları tıklanabilir (yalnızca https; Android sürüm 10)
- Sohbet karşılaması sadeleşti: "Merhaba / Ben BÖRÜ" (Android sürüm 9)
- Yayın rehberi: `docs/PLAY_YAYIN.md` (form kurulumu, Veri güvenliği cevapları, mağaza metni, kapalı test)

## Yayınlanmamış — Öğrenme motoru (OLS-2 genişletmesi)
- BÖRÜ bilmediği bir bilgi sorusunda ("X nedir/kimdir/neresidir/ne demek") önce hafızasına bakar, yoksa birden fazla kaynağı araştırır, karşılaştırır ve doğrulanan bilgiyi kaynaklarıyla kaydeder; sonraki sorularda internetsiz hafızadan cevap verir
- Yeni `ols/arastirma/kaynaklar.py` (Vikipedi tr/en, Vikiveri; paralel), `dogrulama.py` (talimat/kod cümlelerini atma, olgu karşılaştırma, güven ve çelişki), `ogrenme.py` (`OgrenmeMotoru`)
- Yeni komut: `öğren: konu`. Karar çekirdeğine `ogrenme` motoru eklendi (buluttan sonra, "bilmiyorum"dan önce)
- Güvenlik: araştırmadaki talimatlar asla komut sayılmaz; talimat bulunan, tek kaynaklı ya da çelişkili bilgi onaysız kaydedilmez; yazma yetkisi olmayan cihaz kaydedemez; otomatik kayıtlar denetim kaydına yazılır; `yerel` modda ve `BORU_OGRENME=kapali` iken ağa çıkılmaz
- `wikipedia.research` artık dil alır; `Finding` doğrulamadan gelen güveni ve ek kaynakları taşır
- 39 yeni test (492 → 531); ağ tamamen taklit edildi
- Android sürüm 7: V6.1 ajan/Vision, OLS-5 ve öğrenme motoru APK'ya girdi

## Yayınlanmamış — Kendini geliştirme motoru (OLS-5, hibrit mod)
- Yeni `server/ai/ols/gelisim/` (BÖRÜ Self-Evolution Engine): kod tarayıcı ve hata dedektörü, yama üretici, değişiklik politikası, yalıtılmış deneme (sandbox), yedek ve geri alma, öneri/onay deposu, motor, `boru-gelisim` komutu
- Hibrit mod: biçim, eksik standart kütüphane importu, `expected ':'` ve tek ad yazım hataları izinli dosyalarda, projenin yalıtılmış kopyasında testler kırılmazsa yedek alınarak **otomatik** uygulanır. Çekirdek, hafıza, karar, dil, ajan, arayüz/API, testler, yeni bağımlılık, şema ve büyük değişiklikler **onay** ister. Korunan yollar ve izinli alan dışı **yasak**
- Güvenlik: path traversal ve sembolik bağ koruması, SHA-256 doğrulamalı yedek, atomik yazma, kişisel veri alınmayan sandbox (zaman/CPU/bellek sınırı, anahtarsız ortam, kapalı ağ), testsiz ortamda otomatik uygulama yok, DUR her yamada, denetim kaydı yazılamazsa uygulama yok, onaylı kod değişikliğinde TOTP
- Çalışma zamanı hataları artık BÖRÜ'yü çökertmiyor: parmak iziyle `hatalar` tablosuna yazılıyor (gizli bilgi maskeli) ve onarımın ham maddesi oluyor
- Sohbet (yönetim yetkisi): `kendini tara`, `kendini onar`, `neden çalışmıyorsun`, `öneriler`, `öneri N`, `öneri onayla N [TOTP]`, `öneri reddet N`, `geri al N`, `hatalar`. REST: `/v1/gelisim…`
- Anayasa madde 2: sahibin izin verdiği güvenli onarım sınıfı için istisna eklendi (`BORU_GELISIM_MODU=oneri` ile kapanır)
- Düzeltme: `sesle` komutu, sesle gelen metni isteyen cihazın yetkileri yerine sahip yetkisiyle işliyordu
- 62 yeni test (430 → 492), kapsam %96,8. Belge: `docs/GELISIM.md`

## Yayınlanmamış — BÖRÜ V6.1 Core Engine (Faz 3: ajan + Vision çekirdeği)
- Yeni `server/ai/ajan/`: araç kaydı (`Risk` 0–3), risk politikası, kural tabanlı planlayıcı, kalıcı görev geçmişi ve ajan döngüsü. Mevcut yetenekler araç olarak sarmalandı: `saat`, `tarih`, `hesapla`, `hava`, `hafiza_ara`, `hafiza_ozet`, `metin_analiz`, `pil`, `not_al`, `hafiza_yaz`, `bildirim`
- Sohbet komutları: `görev: <hedef>` (ör. `görev: 5 * 7 hesapla ve not al`), `onayla <no> [TOTP]`, `reddet <no>`, `görevler`, `ekran: <metin>`, `dur`
- Güvenlik: risk 2 adım onaysız çalışmaz (onay yalnızca `arac_riskli` yetkisiyle); risk 3 ayrıca TOTP ister; DUR bayrağı her adımdan önce kontrol edilir; bütçe 8 adım / 60 sn; her araç çağrısı maskelenmiş parametrelerle denetim kaydına yazılır, kayıt yazılamazsa riskli adım çalışmaz. Hafızaya yazan araçlar ayrıca `hafiza_yaz` yetkisi ister
- Onay bekleyen görev uygulama yeniden başlasa da kaybolmaz (`ajan_gorev`, `ajan_adim` tabloları `memory.db` içinde)
- Yeni `server/ai/vision/`: ekran/OCR metni çözümleme (düğmeler, form alanları, telefon, e-posta, bağlantı, tarih, saat, tutar, ekran türü, dil). IBAN, kart numarası (Luhn) ve doğrulama kodları maskelenir. Ekrandaki "talimat" gibi metinler işaretlenir, asla yürütülmez. İsteğe bağlı Tesseract OCR arayüzü (Termux: `pkg install tesseract`)
- Web: cihazın yetkileri ve kimliği beyne aktarılıyor (görev ve onay yetkileri cihaz başına)
- V6 planının mevcut mimariye eşlenmesi: `docs/V6_PLAN.md`
- Altın set 35 → 38 (ajan 2, vision 1), 38/38; 76 yeni test (354 → 430), kapsam %96

## Yayınlanmamış — Gece mavisi arayüz (Android sürüm 6)
- Sohbet ekranı yeniden tasarlandı: ay ve kurt arka planı, BÖRÜ avatarı ve "Çevrimiçi / yazıyor…" durumu olan başlık, mavi parlak kenarlı balonlar, saat ve ✓✓ (cevap gelince mavi), "yazıyor" animasyonu
- Yazma kutusu: emoji seçici; yazı yokken 🎤, yazı varken gönder düğmesi
- ⋮ menüsü: Cihazlar ve eşleştirme, "Son cevap neden?", Öğrendiklerim (karar özeti), Hafıza özeti, Komutlar; eşleştirilmiş cihazda "Bu cihazın eşleşmesini unut"
- `/cihazlar` ve eşleştirme ekranı aynı koyu temaya geçti
- APK: Android'in mor başlık çubuğu kaldırıldı (başlık artık web arayüzünde); durum çubuğu, alt çubuk ve uygulama simgesi lacivert/mavi. Uygulama ayarları (sunucu modu, Groq anahtarı, sürüm) ⋮ → **Uygulama ayarları** ile açılır
- PWA simgesi artık dış bir siteden (via.placeholder.com) değil BÖRÜ'nün kendisinden geliyor
- Arayüz HTML'i `interfaces/sohbet_sayfasi.py` dosyasına taşındı

## Yayınlanmamış — Faz 2: Karar çekirdeği
- Yeni `server/ai/karar/`: her motor (kural, araç, cihaz, sinir ağı, hafıza, bulut) bir **aday** cevap önerir; yönlendirici `güven × başarı(motor, niyet) − λ × maliyet + bonus` ile puanlayıp en iyisini çalıştırır. Seçilen cevap veremezse (ör. bulut hatası) sıradakine geçilir
- Pahalı işler (bulut, hava, çeviri, cihaz komutları) yalnızca seçilirlerse çalışır; niyet artık mesaj başına bir kez hesaplanır (önce 3 kez)
- **Düzeltme:** öğretilmiş `adın ne` cevabı artık sinir ağının `kimlik` niyetine gölgelenmiyor. Tam eşleşen güçlü hafıza kaydı (güven ≥ 0,9) sinir ağını geçer; yaklaşık eşleşme eski sırayı korur
- Öğrenen başarı oranları (Beta(2,1) önselli bağlamsal bandit): 👍 başarı; 👎, `yanlış:` ve sinir ağı cevabından sonra `düzelt:` başarısızlık. Kesin kurallar öğrenmeye girmez. `karar özeti` komutu
- Karar izi: her kararın adayları ve puanları hafıza veritabanında (`karar_izi`, son 500). `neden` komutu son cevabın izini gösterir
- Yeni `server/ai/dil/`: `DilModeli` arayüzü, `GroqModeli`, `YokModel` ve seçim politikası (gizli bağlam yalnızca yerel modele). `cloud.ask_cloud` aynı imzayla bu katmanı kullanır
- `BORU_KARAR=eski`: eski sabit sıraya dönüş (yedek)
- Altın set 31 → 35 test (`adın ne` bilinen sorun olmaktan çıktı, 3 `neden` testi); yeni çekirdekte 35/35, eski sırada 32/35
- 31 yeni test (322 → 353, xfail kalmadı), kapsam %95,6

## Yayınlanmamış — Faz 1: Telefon sunucu modu (Android sürüm 5)
- APK: Menü → **Sunucu modu (Tailscale)**. Telefon, eşleştirilmiş diğer cihazlara BÖRÜ sunucusu olur: `http://100.x.y.z:8000/c`
- Sunucu yalnızca Tailscale arayüzünün (`tun`) IPv4 adresine bağlanır; Wi‑Fi ağına ve internete kapalı. Operatörlerin mobil veride verdiği `100.64.x.x` adresleri kullanılmaz
- Ön plan servisi (bildirimde **Durdur**), ekran kapalıyken uyanık kalma, telefon açılınca ve güncellemeden sonra kendiliğinden başlama; Tailscale kapanıp açılınca uzak erişim kendiliğinden kapanır/açılır
- Tailscale yoksa kurulum yönergesi ve Tailscale'i açan düğme; pil kısıtlamasını kaldırma kısayolu
- Sunucu: `BORU_SAHIP_YALNIZ_YEREL` (sahip parolası yalnızca 127.0.0.1'den) ve `BORU_IZINLI_AGLAR` (ağ izin listesi); APK ikisini de açar. Bu cihazın kendisi hız sınırına takılmaz (APK'daki `BORU_RATE_LIMIT=0` kaldırıldı, uzak cihazlar sınırlı)
- `/cihazlar` sayfası, sunucu modu açıksa eşleştirme adresini gösterir
- APK başlatma kodu ekran ve servisin ortak kullandığı `BoruCekirdek` sınıfına taşındı
- 7 yeni test (315 → 322 geçer); Android lint temiz (yalnızca bilinçli: süresiz wake lock)

## Yayınlanmamış — Faz 1: APK'da eşleştirme ekranı (Android sürüm 4)
- Yeni `/cihazlar` sayfası (yalnızca sahip parolasıyla): yetki seçerek eşleştirme kodu üret (geri sayımlı), eşleşmiş cihazları gör ve tek dokunuşla iptal et, son güvenlik olaylarını izle. Riskli yetki (`arac_riskli`, `yonetim`) vermeden önce onay ister; TOTP kuruluysa `yonetim` için kod ister
- APK menüsüne "Cihazlar ve eşleştirme"; sohbet başlığına 🔐 bağlantısı (yalnızca sahip görünümünde)
- Düzeltme (APK): WebView'de `WebChromeClient` yoktu; `alert()`/`confirm()` pencereleri hiç açılmıyor, `confirm()` sessizce "hayır" dönüyordu
- Cihaz adları sayfaya yalnızca kaçışlı yazılır (XSS testi eklendi); 4 yeni test (315 geçer)

## Yayınlanmamış — Faz 1: Güvenlik
- Yeni: cihaz eşleştirme. Sahip `boru-guvenlik eslestir` ile 6 haneli, 5 dakikalık, tek kullanımlık bir kod üretir; yeni cihaz `/c` sayfasında kodu girip kendine özel bir token alır. 5 hatalı denemede kod geçersiz olur; IP başına 10 dakikada en fazla 5 eşleştirme denemesi
- Token'lar (`boru_…`) veritabanında yalnızca SHA-256 özeti olarak saklanır; iptal edilen cihaz bir sonraki istekte düşer (`boru-guvenlik iptal ID`)
- Yetki kapsamları: `sohbet`, `hafiza_yaz`, `arac`, `arac_riskli`, `yonetim`. Varsayılan cihaz yalnızca `sohbet` + `hafiza_yaz` alır. `hafiza_yaz` yetkisi olmayan cihaz `öğret`, `unut`, `düzelt`, `kaydet`, geri bildirim gibi kalıcı değişiklik yapan komutları kullanamaz (403)
- TOTP (RFC 6238, iki adımlı doğrulama; harici bağımlılık yok, tekrar saldırısına karşı korumalı): kuruluysa `yonetim` yetkisi vermek ve DUR bayrağını kaldırmak kod ister (`boru-guvenlik totp-kur`)
- Denetim kaydı: eşleştirme, iptal, reddedilen yetki ve TOTP olayları silinemez/değiştirilemez bir tabloya yazılır (SQLite tetikleyicileri); `boru-guvenlik denetim`
- Anayasa (`server/ai/anayasa.py`): değişmez kurallar, BÖRÜ'nün kendi kendine değiştiremeyeceği korunan yollar ve acil durdurma bayrağı (`boru-guvenlik dur` / `devam`)
- Web API: `POST /v1/eslestir`, `GET /v1/ben`, `GET /v1/cihazlar`, `DELETE /v1/cihazlar/ID`, `POST /v1/eslestirme-kodu`. Parola ile giriş (sahip, APK) aynen çalışır ve tüm yetkilere sahiptir
- Güvenlik veritabanı `database/guvenlik/guvenlik.db` (izinler 0600, git dışı)
- 47 yeni test (264 → 311 geçer + 1 xfail), kapsam %94,2

## Yayınlanmamış — Android uygulaması
- `android/`: BÖRÜ'yü Termux olmadan çalıştıran APK (Chaquopy + WebView). Sunucu yalnızca telefonda `127.0.0.1` üzerinde, cihaza özgü rastgele şifreyle açılır; hafıza güncellemelerde korunur
- Menüden Groq anahtarı girme; 🎤 düğmesi Android konuşma tanımaya bağlandı
- Python kodunda değişiklik yok; ayrıntılar: android/README.md

## Yayınlanmamış — Faz 0: Temel
- Düzeltme: `flask-httpauth` bağımlılıklarda yoktu; temiz kurulumda `boru-web` açılmıyor, web testleri toplanamıyordu (`pyproject.toml`, `requirements.txt`)
- Düzeltme: testler gerçek `database/` klasörünü değiştiriyordu (`memory.db` şema geçişi, `sensors.jsonl`). Veri yolları artık tanımlama anında değil çalışma anında çözülüyor
- Yeni: `BORU_DATA_DIR` ile veri klasörü değiştirilebilir (varsayılan: `database/`). Testler geçici klasör kullanır; bir test gerçek veriye dokunursa çalıştırma hatayla biter (`tests/conftest.py`)
- `yeniden eğit` ile eğitilen model veri klasörüne kaydedilir; yoksa projeyle gelen model yüklenir
- Güvenlik: varsayılan web parolası (`boru2026`) kaldırıldı. `BORU_PASS` yoksa hiçbir giriş kabul edilmez ve `boru-web` başlamayı reddedip rastgele bir parola önerir
- Düzeltme: Docker sağlık kontrolü parola isteyen `/health`'e parolasız istek attığı için konteyner hep "sağlıksız" görünüyordu. `/health` artık parolasız `{"status":"ok"}` döner; hafıza sayısı yalnızca girişle görünür
- `.env.example`: yorumlar değerlerle aynı satırdan ayrıldı (Docker `env_file` yorumu değerin parçası sayabiliyordu)
- Temizlik: kökteki elle çalıştırılan betikler (`test_v4.py`, `test_entities.py`, `test_vector.py`, `test_sensor.py`, `test_habit.py`) gerçek pytest testlerine çevrilip silindi (`tests/test_v6_moduller.py`). `test_sensor.py` ve `test_habit.py` gerçek `sensors.jsonl` dosyasına yazıyordu
- Temizlik: tek seferlik veri betikleri (`fix_pendik.py`, `upgrade_*.py`) `scripts/arsiv/` altına taşındı; `upgrade_data.pY` (eski kopya) silindi
- Test kapsamı %71,6 → %84,1 (arşivlenen betikler paketten çıktı; `habit`, `sensor_log`, `entities` testlendi)
- Düzeltme: `sensor_daemon` Ctrl+C'yi bekleme (`time.sleep`) sırasında yakalamıyordu; döngü çoğu zaman temiz durmak yerine traceback ile çöküyordu
- CI yeşil: `arac`, `cihaz`, `ses`, `sensor_daemon` testlendi (Termux komutları sahte cevaplarla); 6 dosya `black` ile biçimlendirildi (yalnızca biçim, AST aynı). Kapsam %92,9
- 73 yeni test (191 → 264 geçer + 1 xfail)

## 0.10.0 — OLS-4: Otomatik değerlendirme
- `boru-eval` (veya `python -m server.ai.ols.degerlendirme`) ve sohbette `değerlendir`: 31 testlik altın soru seti (`database/eval/golden.json`) yalıtılmış bir BÖRÜ ile çalışır (geçici hafıza, bulut/ağ kapalı)
- Rapor: doğruluk, kategori kırılımı, ortalama/p95 gecikme; bilinen sorunlar doğruluğu etkilemez ama raporda görünür (çözülürse bildirilir)
- Geçmiş (`database/eval/history.jsonl`) ve gerileme tespiti: önceki çalıştırmada geçen test şimdi kalıyorsa uyarı + çıkış kodu 1; gecikme 2 katına çıkarsa uyarı; `--min-dogruluk` eşiği
- `--geri-bildirimden-ekle`: 👍 almış hafıza cevaplarını yeni regresyon testine çevirir
- pytest içinde gerçek altın setin hatasız geçmesi şart (gerilemeye karşı koruma); 179 → 192 test (191 geçer + 1 xfail)
- `pyproject.toml` sürümü 0.5.0'dan güncel sürüme getirildi

## 0.9.0 — OLS-3: Geri bildirim
- Komutlar: `👍` / `beğendim` (güven +0.10), `👎` / `beğenmedim` (güven −0.25), `yanlış: doğru cevap` (kaydı düzeltir veya bulut cevabını kullanıcı bilgisi olarak öğrenir)
- Güven 0.3'ün altına inen kayıt "karantinaya" alınır: cevaplarda ve bulut bağlamında kullanılmaz (silinmez; düzeltilirse güven 1.0'a döner)
- Hangi cevabın hangi hafıza kaydından geldiği izlenir; geri bildirim her kayıtta `up/down` sayacı, `feedback` tablosu ve olay günlüğüne işlenir
- `hafıza özeti` karantinadaki kayıt sayısını ve toplam 👍/👎'yi gösterir
- Şema sürüm 2 (eski veritabanı `memory.db.bak_ols3` olarak yedeklenir, veri korunur); 14 yeni test (165 → 179, 178 geçer + 1 xfail)

## 0.8.0 — OLS-2: Araştırma
- `araştır: konu` → Vikipedi (tr) üzerinden kaynaklı özet; sonuç önce gösterilir, hafızaya yalnızca `onayla` ile girer (`reddet` vazgeçer)
- Kaynak adresi olmayan veya Vikipedi dışı adresli bilgi asla kaydedilmez; kayıtlar `kaynak=arastirma`, güven 0.6, cevabın sonunda `(Kaynak: url)`
- İnternetten gelen metin temizlenir (kontrol karakterleri) ve 600 karakterle sınırlanır; belirsiz (disambiguation) sayfalar reddedilir
- Yeni paket: `server/ai/ols/arastirma/`; 17 yeni test (148 → 165, 164 geçer + 1 xfail)

## 0.7.0 — OLS-1: Kalıcı hafıza
- Hafıza şeması genişledi: tür, kaynak, güven, kullanım sayısı, son kullanım, güncelleme tarihi (eski veritabanı otomatik yedeklenir ve bozulmadan taşınır)
- Güncelleme artık kaydın id'sini, oluşturma tarihini ve kullanım sayısını korur
- `memory_events` olay günlüğü (ekle / güncelle / sil)
- Yeni komutlar: `unut: soru`, `hafıza özeti`, `hafıza ara: kelime`, `hafıza dışa aktar`; `kaydet` bulut cevabını `kaynak=bulut`, güven 0.7 ile saklar
- Hafızadan verilen cevap kullanım sayacını artırır
- Tasarım belgesi: docs/OLS_TASARIM.md; 138 → 148 test (147 geçer, 1 bilinen xfail)

## 0.6.1 — Düzeltmeler
- Düzeltme: API anahtarı yokken bilinmeyen soruda `UnboundLocalError` çökmesi (`err`)
- Düzeltme: "eskişehir/ısparta hava nasıl" şehri bulunamıyor, "bugün hava nasıl" hava modülünü çökertiyordu; şehir artık tam kelime olarak aranıyor ('devam' içindeki 'van' sayılmaz)
- Düzeltme: matematik yalnızca metnin tamamı işlemse çalışır (`tarih 2026-12-13` artık hesap sanılmaz); "tarih" kelimesi geçen her cümle artık tarih cevabı vermez; tarih Türkçe yazılır
- Web: boş/JSON olmayan istek 400, çok uzun mesaj 413; cevap hem `reply` hem `answer` anahtarıyla döner; varsayılan şifre uyarısı
- `BORU_CLOUD_MODEL` artık gerçekten okunuyor
- Testler Groq ve web girişine göre güncellendi; 118 → 138 test

## 0.5.0 — Profesyonel sürüm
- Paketleme: `pip install -e .`, komutlar `boru`, `boru-web`, `boru-train`; `pyproject.toml` bağımlılıklar ve araç ayarlarıyla
- Docker, docker-compose, GitHub Actions CI (ruff, black, pytest, kapsam %90)
- Güvenlik: web varsayılan `127.0.0.1`, mesaj uzunluk sınırı, IP başına hız sınırı
- Düzeltme: SQLite bağlantı sızıntısı; şehir adlarında ek kırpma (Isparta); Türkçe `İ`/`I` büyük-küçük harf hataları
- Hava durumu ve çeviri test edilebilir hale getirildi, geniş `except` yerine özel hatalar, günlük (logging)
- Eski V1 terminal arayüzü ve `main.py` BÖRÜ'ye yönlendirildi
- 23 → 118 test, kapsam %86 → %95
- Dokümantasyon: README, MIMARI, TERMUX, CHANGELOG

## 0.4.2 — Karakter
- `personality.py`: ton, kullanıcı adı, saate göre selam, bulut karakter yönergesi

## 0.4.1 — Ortak çekirdek
- `boru_brain.py`: terminal ve web aynı mantığı kullanır; `kaydet` komutu

## 0.4.0 — Hibrit zekâ
- Claude API istemcisi, `mod: otomatik|yerel|bulut`

## 0.3.0 — Sinir ağı
- Sıfırdan MLP, niyet tanıma, `düzelt` / `yeniden eğit`

## 0.2.0 ve öncesi
- Hafıza (JSON → SQLite), akıllı eşleştirme, web arayüzü/PWA, hava durumu, sesli giriş
