# BÖRÜ Gizlilik Politikası

Son güncelleme: 16 Aralık 2026

BÖRÜ, telefonunda çalışan, öğrenen bir Türkçe yapay zekâ asistanıdır. Bu metin, uygulamanın hangi verileri nerede tuttuğunu ve hangi durumlarda telefonunun dışına neyin gittiğini anlatır.

## Kısaca
- Hesap açman gerekmez. BÖRÜ'nün geliştiricisinin bir sunucusu yoktur; sohbetlerin bize gelmez.
- Hafızan, sohbetlerin ve ayarların yalnızca senin telefonunda saklanır.
- Reklam, analiz, izleme ya da konum toplama yoktur. Veri satılmaz.
- Bir şey telefonun dışına yalnızca aşağıda yazan özellikleri kullandığında, o işi yapmak için gider.

## Telefonunda saklananlar
- Sohbet mesajların ve BÖRÜ'nün cevapları (bağlam ve alışkanlık önerileri için olay günlüğünde).
- Sohbet geçmişi: ⋮ → 💬 Sohbetler listesindeki sohbetler. Bir sohbete belge (PDF, Word, metin) eklediysen belgenin yazısı da o sohbetle birlikte saklanır; sohbeti silince belge de silinir. Fotoğraf/video sorularında yalnızca yazdığın soru ve cevap tutulur, görselin kendisi tutulmaz (takip soruları için en fazla 30 dakika yalnızca bellekte tutulur, diske yazılmaz).
- Hatırlatıcılar ve cevap tarzı: kurduğun hatırlatıcılar (zaman ve kısa metin) ve ⚙️ ayarlarına yazdığın cevap tarzı isteği. Hatırlatıcılar internet gerekmeden telefonda kurulur ve bildirimi telefon gösterir.
- Kişisel hafıza: kendinden bahsettiğinde (ör. işin, şehrin, ilgi alanların) ya da "hatırla: …" dediğinde BÖRÜ'nün senin hakkında hatırladığı kısa bilgiler. Her cihazın hafızası ayrıdır. Şifre, PIN, kart/kimlik/IBAN ve telefon numarası saklanmaz; sağlık, din, siyaset gibi hassas konular kendiliğinden kaydedilmez. ⋮ → ⚙️ Yapay zekâ ayarları → 🧠 Kişisel hafıza bölümünden hepsini görebilir, düzeltebilir, silebilir ya da özelliği kapatabilirsin.
- Hafıza: senin öğrettiğin bilgiler, kaydettiğin bulut cevapları, araştırmayla öğrenilen bilgiler ve kaynak adresleri.
- Geri bildirimlerin (👍/👎, düzeltmeler), karar istatistikleri, görev geçmişi, hata kayıtları ve güvenlik denetim kaydı.
- Ayarlar ve girersen Groq API anahtarın.

Ayarlar → ⚙️ Yapay zekâ ayarları'nda seçtiğin model ve web araması tercihi de telefonda tutulur. Çizdirdiğin resimler saklanmaz; yalnızca ⬇ Kaydet dersen galerine (Resimler/BORU) kaydedilir.

**🔒 Uygulama kilidi** (isteğe bağlı): açıksa BÖRÜ açılırken telefonun kendi kilidi (parmak izi, yüz, PIN ya da desen) sorulur. Doğrulamayı Android yapar; BÖRÜ parmak izi, yüz ya da PIN bilgisi görmez ve saklamaz. **🤖 Asistanlar**: oluşturduğun asistanların adı, emojisi, talimatı ve önerileri telefonda saklanır; bir asistanla açtığın sohbetlerde asistanın talimatı Groq'a giden kişilik talimatına eklenir. **📁 Projeler**: proje adı ve proje talimatı telefonda saklanır; o projedeki sohbetlerde proje talimatı, Groq'a giden kişilik talimatına eklenir. **💾 Yedek** (⚙️ ayarlarında): sohbetlerin, kaydettiğin cevaplar, kişisel hafıza, cevap tarzı ve bekleyen hatırlatıcılar telefonunun İndirilenler klasörüne tek bir JSON dosyası olarak kaydedilir. Dosya hiçbir yere gönderilmez; onu nereye taşıyacağına sen karar verirsin. İçinde sohbetlerin olduğu için kimseyle paylaşma. 🖨️ Sohbeti PDF yap da yalnızca telefonun yazdırma ekranını açar. Başka bir uygulamadan **Paylaş → BÖRÜ'ye sor** ile gönderdiğin yazı, fotoğraf ya da belge yalnızca o an sohbete eklenir; fotoğraflar telefonda küçültülür, hiçbiri diske kaydedilmez. Sonrası, 📎 ile eklenen içerikle aynıdır. 📸 Fotoğraf çek ile çektiğin fotoğraf, telefonun kamera uygulamasıyla çekilir ve yalnızca uygulamanın önbelleğindeki tek bir geçici dosyaya yazılır (galeriye kaydedilmez, bir sonraki çekimde silinir). BÖRÜ kamera izni istemez. Eklediğin fotoğraf ve videolar telefonda saklanmaz (yalnızca sohbet ekranında küçük bir önizleme olarak görünür, uygulama kapanınca kaybolur).

Bu veriler uygulamanın özel klasöründe durur; diğer uygulamalar okuyamaz. Android'in otomatik yedeklemesi açıksa, Android bu verileri senin Google hesabına şifreli olarak yedekleyebilir. Bu yedeği Google yönetir, BÖRÜ'nün geliştiricisi göremez.

## Telefonunun dışına giden veriler

**Groq (yalnızca kendi anahtarını girersen).** Sohbet sorularına cevap üretmek için o sohbetteki son mesajların (en çok 24), hafızandan en çok 20 kayıt ve BÖRÜ'nün kişilik talimatı Groq'a (api.groq.com) gönderilir. Kişisel hafıza açıksa senin hakkında hatırlanan kısa bilgiler, yazdıysan cevap tarzı isteğin ve uzun sohbetlerde sohbetin eski kısmının kısa özeti de bu talimata eklenir. Yeni bir sohbetin ilk sorusu ve cevabı kısa bir başlık üretmek için, uzayan sohbetlerin eski mesajları özetlenmek için, buluttan gelen cevaplarda ise 💡 devam soruları önermek için o soru ve cevap Groq'a ayrıca gönderilir (öneriler ayarlardan kapatılabilir); ayrıca kendinden bahsettiğin mesajlar, kalıcı bilgi çıkarmak için Groq'a ayrıca gönderilir (ayarlardan "yalnızca hatırla: deyince" ya da "kapalı" seçilebilir). Anahtar girmezsen hiçbir mesaj Groq'a gitmez. Groq'un veri işleme koşulları için Groq'un kendi gizlilik politikasına bak.

**Fotoğraf ve video analizi (yalnızca 📎 ile eklediğinde ve Groq anahtarın varsa).** Seçtiğin fotoğraf telefonunda küçültülür ve tek bir görsel olarak, videodan ise yalnızca üç durağan kare (başı, ortası, sonu; ses yok) yazdığın soruyla birlikte Groq'a gönderilir. Dosyanın kendisi gönderilmez. BÖRÜ görselleri diske ya da hafızaya kaydetmez. Aynı fotoğrafa takip sorusu sorabilmen için son gönderdiğin görsel en fazla 30 dakika yalnızca sunucunun çalışan belleğinde tutulur; süre dolunca, uygulama kapanınca ya da başka sohbete geçince silinir. Takip sorusunda görsel, sorun ve o sohbetin son birkaç mesajı yeniden Groq'a gönderilir. Görsellerdeki yüzlerden kişi tanıma yapılmaz.

**🧠 Önceki sohbetleri hatırlama (yalnızca Groq anahtarın varsa; ayarlardan kapatılabilir).** Mesajında "geçen sefer", "daha önce konuşmuştuk" gibi önceki bir sohbete gönderme yaptığında BÖRÜ, telefonundaki diğer sohbetlerinde mesajındaki anahtar kelimeleri arar; bulursa en çok 3 soru-cevap parçası (her cevap en çok 700 karakter, sohbet başlığı ve tarihiyle) o soruyla birlikte Groq'a gönderilir. Arama telefonda yapılır; başka hiçbir yere gönderilmez. **🗄️ Arşiv**: arşivlediğin sohbetler silinmez, yalnızca listeden gizlenir ve telefonda kalır.

**Web araması (yalnızca Groq anahtarın varsa).** "ara: soru" yazdığında ya da güncel bilgi isteyen bir soru sorduğunda (ör. kur, haber, maç; ayarlardan kapatılabilir), sorun ve o sohbetin son mesajları (en çok 8) Groq'un arama sistemine (groq/compound) gönderilir. Aramayı Groq yapar; bulunan sayfaların adresleri cevabın altında gösterilir.

**🔁 Zamanlanmış görevler.** "her sabah 8'de bana … gönder" gibi kurduğun görevler (istek, günler, saat, son sonuç) yalnızca telefonunda saklanır. Zamanı gelince telefonun alarmı BÖRÜ'yü arka planda başlatır; istek, görevin kendi sohbetinin son mesajlarıyla birlikte normal bir soru gibi Groq'a gönderilir (anahtarın varsa) ve cevap bildirim olarak gösterilir. "… hatırlat" ile biten görevler hiçbir yere gönderilmez, yalnızca bildirim olur. Görevler ⚙️ ayarlarından duraklatılabilir ya da silinebilir. Yedek dosyası (⬇️ Yedek al) görevlerin isteğini, günlerini ve saatini de içerir.

**🎬 BÖRÜ Video.** "videonun ilk 5 saniyesini kes" gibi istekler yalnızca telefonda ayarlara çevrilir ve ayrı kurulan BÖRÜ Video uygulamasına aktarılır; video BÖRÜ'ye ya da başka bir yere gönderilmez. BÖRÜ Video'nun internet izni yoktur; seçtiğin videoları telefonda işler ve sonucu yalnızca sen dışa aktarınca Galeri'ye (Filmler/BÖRÜ Video) kaydeder.

**🩺 Sistem kontrolü.** ⋮ → Sistem kontrolü yalnızca sen açtığında çalışır ve sabit deneme istekleri gönderir: Groq'a "yalnızca 'tamam' yaz" ve günün bir haberini soran kısa bir soru ile tek renkli 32×32 bir deneme görseli; resim servisine sabit bir "kırmızı uçurtma" tarifi. Bu isteklerde senin mesajların, hafızan ya da fotoğrafların yoktur. Telefon bilgisi (uygulama ve Android sürümü, bildirim izni, pil tasarrufu durumu) yalnızca ekranda gösterilir; "Sonucu kopyala" dediğinde panoya kopyalanır, hiçbir yere gönderilmez.

**🖼️ Fotoğraftan resim (yalnızca fotoğraf sorularındayken "çizgi film gibi yap" gibi istediğinde ve Groq anahtarın varsa).** Fotoğrafın ve isteğin, fotoğrafı tarif eden bir istem yazması için Groq'un görsel modeline gönderilir; resmi çizen servise (Pollinations ya da AI Horde) yalnızca bu yazılı tarif gider, fotoğrafın kendisi gitmez.

**🎓 Test hazırlama ve 📝 düzenleme alanı (yalnızca istediğinde ve Groq anahtarın varsa).** "test hazırla: konu" yazdığında konu (sohbete belge eklediysen belgenin konuyla ilgili parçaları da, en çok yaklaşık 10.000 karakter) test soruları üretmesi için Groq'a gönderilir; test sohbete kaydedilir, verdiğin cevaplar ve puanın hiçbir yere gönderilmez ya da kaydedilmez. Düzenleme alanında bir istek uyguladığında o cevabın metni (seçtiysen seçili kısmı işaretli olarak) ve isteğin Groq'a gönderilir; kaydettiğinde yeni hâli telefondaki sohbete cevabın yeni sürümü olarak yazılır.

**🔬 Derin araştırma (yalnızca "derin araştır:" yazdığında ya da 📎 → 🔬 Derin araştırma ile istediğinde ve Groq anahtarın varsa).** Konun önce Groq'a gönderilip en çok 4 alt soruya bölünür; her alt soru Web araması'ndaki gibi Groq'un arama sistemine (groq/compound) ayrı ayrı gönderilir. Aramayı Groq yapar. Bulunan bilgiler ve kaynak başlıkları raporu yazması için yeniden Groq'a gönderilir; sayfalardaki yazılar yalnızca bilgi olarak kullanılır, içlerindeki talimatlara uyulmaz.

**🕶️ Geçici sohbet.** Geçici sohbetteki mesajlar telefonunda hiçbir yere kaydedilmez (sohbet listesine, yedeğe, kişisel hafızaya girmez); yalnızca açık olduğu sürece ekranda durur. Groq anahtarın varsa her soruyla birlikte o geçici sohbetin son mesajları (en çok 24) Groq'a gönderilir; kişisel hafızandaki bilgiler gönderilmez ve mesajlarından yeni bilgi çıkarılmaz. Groq'a gönderilen veriler için Groq'un kendi koşulları geçerlidir.

**Belge okuma (yalnızca 📎 → Belge ekle ile eklediğinde ve Groq anahtarın varsa).** Belgenin (PDF, Word, Excel, CSV, metin) yazısı telefonunda çıkarılır; Excel ve CSV tablolarının toplam/ortalama gibi özeti de telefonda hesaplanır; her soruda belgenin soruyla ilgili parçaları (en çok yaklaşık 10.000 karakter) sorunla birlikte Groq'a gönderilir. Dosyanın kendisi gönderilmez. Sayfaları resim olarak kaydedilmiş PDF'lerde (yazı katmanı yoksa) en fazla 10 sayfanın resmi, yazısını okumak için Groq'un görsel modeline gönderilir.

**🔗 Bağlantı okuma (yalnızca mesajına bir bağlantı yazdığında ve Groq anahtarın varsa).** Mesajındaki http/https bağlantının sayfası (en çok iki bağlantı, en fazla 3 MB) doğrudan telefonundan indirilir; site, telefonunun IP adresini görür, ancak çerez ya da giriş bilgisi gönderilmez. Yerel ağdaki ve özel adreslerdeki sayfalar (ör. modem arayüzü) açılmaz. Sayfanın yazısı o sohbete belge olarak eklenir ve Belge okuma'daki gibi soruyla ilgili parçaları Groq'a gönderilir. Sayfadaki yazı yalnızca bilgi olarak okunur; içindeki talimatlara uyulmaz.

**▶️ Kod önizleme.** BÖRÜ'nün yazdığı HTML/JavaScript kodunu ▶ ile çalıştırdığında kod yalnızca telefonunda, yalıtılmış bir çerçevede çalışır: internete bağlanamaz, BÖRÜ'nün sohbetlerine ve verilerine erişemez, hiçbir yere gönderilmez.

**Resim çizme (yalnızca "çiz:" ya da 🎨 ile istediğinde).** Yazdığın tarif, Groq anahtarın varsa önce Groq'a (İngilizce isteme çevirmek ve uygunsuz istekleri ayıklamak için), sonra resmi üreten Pollinations'a (image.pollinations.ai ya da gen.pollinations.ai) gönderilir; Pollinations yanıt vermezse tarif, gönüllülerin bilgisayarlarında çalışan ücretsiz AI Horde servisine (aihorde.net) gönderilir. Yalnızca tarif metni gider; kim olduğun ya da başka sohbet içeriği gitmez.

**Sesli cevap.** 🔊 ile ya da sesli okuma açıkken cevaplar telefonundaki Android metin okuma motoruyla okunur; metin BÖRÜ tarafından bir yere gönderilmez.

**Vikipedi ve Vikiveri (bilgi araştırması).** "öğren: konu", "araştır: konu" yazdığında ya da BÖRÜ'nün bilmediği bir bilgi sorusu sorduğunda, yalnızca konu adı tr.wikipedia.org, en.wikipedia.org ve www.wikidata.org'a gönderilir.

**Hava durumu.** Hava durumu sorduğunda yalnızca şehir adı ve konumu Open-Meteo'ya (open-meteo.com) gönderilir.

**Çeviri.** Çeviri istediğinde çevrilecek metin Google Translate'e (translate.googleapis.com) gönderilir.

**Sesli giriş.** Mikrofona bastığında konuşman BÖRÜ tarafından değil, telefonundaki Android konuşma tanıma hizmeti tarafından işlenir. BÖRÜ mikrofon izni istemez ve ses kaydı tutmaz; yalnızca tanınan metni alır.

**Cevap bildirimi.** Bir cevabın yanındaki ⚑ Bildir düğmesine basarsan bildirdiğin cevap, sorduğun mesaj, seçtiğin neden ve yazdığın açıklama geliştiriciye bir form (Google Formlar) üzerinden gönderilir. IBAN, kart numarası ve doğrulama kodu gibi bilgiler göndermeden önce gizlenir. Bildirimler yapay zekâ cevaplarını iyileştirmek ve uygunsuz içeriği engellemek için kullanılır. Yalnızca sen bildir dediğinde gönderilir.

## Yapay zekâ cevapları
BÖRÜ'nün cevapları yanlış ya da eksik olabilir. Sağlık, hukuk ve para konularında uzmana danış. Araştırmayla bulunan metinler BÖRÜ'ye komut olarak verilmez; talimat benzeri cümleler atılır.

## Verilerini silmek
- Tek bir kaydı silmek için: `unut: soru`.
- Bir sohbeti silmek için: ⋮ → 💬 Sohbetler → 🗑.
- BÖRÜ'nün senin hakkında hatırladıklarını silmek için: ⋮ → ⚙️ Yapay zekâ ayarları → 🧠 Kişisel hafıza (tek tek ✕ ya da 🗑 Hepsini sil) veya sohbette "hakkımdakileri unut".
- Her şeyi silmek için: Ayarlar → Uygulamalar → BÖRÜ → Depolama → Verileri temizle. Uygulamayı kaldırınca da tüm veriler silinir.
- Groq anahtarını silmek için: ⋮ → Uygulama ayarları → Bulut anahtarı alanını boş bırakıp kaydet.

Geliştiriciye gönderilmiş bir bildirimin silinmesini istersen aşağıdaki adrese yaz.

## Çocuklar
BÖRÜ 13 yaşın altındaki çocuklara yönelik değildir ve bilerek çocuklardan veri toplamaz.

## Değişiklikler
Bu politika değişirse yeni sürüm bu sayfada yayımlanır ve "Son güncelleme" tarihi değişir.

## İletişim
Geliştirici: Yunex Teknoloji
E-posta: ILETISIM_EPOSTASI
