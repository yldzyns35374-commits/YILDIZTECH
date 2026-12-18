# 7. Referans cihaz: Redmi Note 12 Pro 5G

> Karar (18 Aralık 2026): TÜRKOS'un ilk fiziksel referans cihazı **Xiaomi Redmi Note 12 Pro 5G**.
> "Donanım doğrulanmadan geniş cihaz desteği iddia edilmez" kuralı gereği bu belgedeki
> cihaz özellikleri, cihazdan **ölçülene kadar varsayımdır**.

## 7.1 Bilinenler ve doğrulanması gerekenler

| Özellik | Beklenen (kamuya açık bilgiye göre) | Durum |
|---|---|---|
| Kod adı | `ruby` (Note 12 Pro **4G** farklı bir cihazdır, Note 12 Pro+ da ayrıdır) | ⏳ `ro.product.device` ile doğrulanacak |
| Yonga | MediaTek Dimensity 1080 (arm64) | ⏳ `ro.board.platform` |
| Çıkış sürümü | Android 12 (MIUI 13); sonradan Android 13/14 ve HyperOS güncellemeleri | ⏳ cihazdaki sürüm okunacak |
| Project Treble / dinamik bölümler | Android 12 ile çıkan cihazlarda zorunlu → GSI'ye uygun olmalı | ⏳ `ro.treble.enabled`, `ro.boot.dynamic_partitions` |
| Önyükleyici kilidi | Xiaomi'nin resmî kilit açma süreciyle açılabilir; bekleme süresi ve hesap koşulları bölgeye ve işletim sistemi sürümüne göre değişir | ⏳ kilit açma anındaki güncel koşullar kontrol edilecek |

`aosp/scripts/cihaz_bilgisi.sh` bu değerleri cihazdan **yalnızca okur**. Çıktısı 7.4'e işlenir.

**Önemli sonuç:** cihaz **arm64**'tür. Şimdiki AOSP hedefi `turkos_cf_x86_64` (Cuttlefish) bu
cihazda çalışmaz; ayrı bir `arm64` GSI hedefi gerekir: `turkos_gsi_arm64` (yazıldı, **derlenmedi ve denenmedi**, bkz. Aşama 3).
MediaTek cihazlar için resmî AOSP cihaz ağacı yoktur. Bu yüzden ilk yol **GSI**'dir:
üreticinin `vendor` bölümü (sürücüler) olduğu gibi kalır, yalnızca `system` bölümü TÜRKOS olur.

## 7.2 Aşamalar (riskten risksize değil, risksizden riskliye)

### Aşama 1: Kilit açmadan, stok yazılımda uygulama testleri (risk yok, hemen yapılabilir)

TÜRKOS uygulamaları sıradan APK'lardır (minSdk 29). Stok MIUI/HyperOS üzerinde kurulup
`docs/05` içindeki elle kabul testleri yapılabilir. Bu aşamada telefonda kalıcı bir değişiklik olmaz.
Uygulamalar kaldırılınca her şey eski haline döner.

1. Geliştirici seçenekleri → USB hata ayıklama. MIUI'de ayrıca "USB üzerinden yükle"
   seçeneği gerekebilir (Mi hesabı isteyebilir).
2. `aosp/scripts/cihaz_bilgisi.sh > cihaz.txt` → çıktıyı 7.4'e işle.
3. CI'ın `turkos-debug-apk` çıktısını indir ve **bu sırayla** kur (imza izinleri için):
   ```bash
   adb install BoruService-debug.apk
   adb install BoruBulut-debug.apk      # isteğe bağlı (bulut)
   adb install TurkosLauncher-debug.apk
   ```
   Üçü aynı hata ayıklama anahtarıyla imzalanmış olmalıdır. Aynı CI çalışmasından indirilenler öyledir.
4. Ana ekran uygulaması olarak TÜRKOS'u seç (MIUI varsayılan başlatıcı değiştirmeyi
   bölgeye göre kısıtlayabilir; ölçülecek). Ayarlar → Varsayılan uygulamalar → Dijital asistan
   → TÜRKOS.
5. Ölçülecekler: cihaz üstü Türkçe konuşma tanıma var mı (yoksa BÖRÜ ağ tanıma için ayrı
   onay ister), komut derleminin sesle doğruluğu, tr-TR TTS sesi, uzun basmanın paneli açması,
   Keystore + biyometri (özel hafıza), niyet modelinin ilk eğitim süresi.

**Bu aşamada doğrulanamayanlar:** sistem imajı, SELinux, `config_defaultAssistant`
katmanı, sistem imzası. Bunlar Aşama 3'e kalır.

### Aşama 2: Önyükleyici kilidini açma (geri alınması zor, TÜM VERİ SİLİNİR)

- Önce tam yedek alınır. Kilit açma telefonu sıfırlar.
- Yalnızca Xiaomi'nin resmî aracı kullanılır. Gayriresmî "kilit açma servisleri" kullanılmaz.
- Kilit açıkken doğrulanmış önyükleme (AVB) uyarı gösterir; bazı bankacılık/ödeme
  uygulamaları çalışmayabilir. Garanti koşulları bölgeye göre değişir.
- Bu adım geliştiricinin (cihaz sahibinin) açık kararıyla atılır. Belgede "yapıldı" diye
  işaretlenmeden önce stok yazılıma geri dönüş yolu (resmî fastboot ROM) indirilmiş ve
  doğrulanmış olmalıdır.

### Aşama 3: TÜRKOS GSI (arm64)

- Hedef: `turkos_gsi_arm64` ürünü (`aosp/device/turkos/gsi_arm64/turkos_gsi_arm64.mk`):
  AOSP'nin arm64 GSI'si (`aosp_arm64.mk`) + `device/turkos/common`. Lunch:
  `turkos_gsi_arm64-trunk_staging-userdebug` (`TURKOS_TARGET=... aosp/scripts/build.sh`).
  **Ürün tanımı yazıldı ama AOSP ağacında derlenmedi.** Bu ortamda AOSP ağacı yok. Taban ürünün
  adı/yolu ve TÜRKOS uygulamalarının (product_specific) system imajına girmesi ilk derlemede
  doğrulanacak.
- AOSP'siz yapılabilen denetim: `aosp/scripts/urun_denetimi.sh` ürün listesini, dosya adı ile
  `PRODUCT_NAME` eşleşmesini, ortak ürünün miras alındığını ve lunch seçeneklerini denetler (CI'da).
- Ön karar: `aosp/scripts/gsi_uygunlugu.sh`, `adb shell getprop` çıktısından arm64, Treble ve
  dinamik bölüm koşullarına bakar; vendor VNDK sürümünü ve kilit durumunu bildirir.
  `cihaz_bilgisi.sh` bunu en sonda kendiliğinden çalıştırır. "Engel yok" sonucu donanımın
  çalışacağı anlamına **gelmez**. Testleri uydurma örnek girdilerle yapıldı (`aosp/scripts/test/`).
- Yazılımın yüklenmesi `fastboot` ile `system` bölümüne yapılır (dinamik bölümlerde
  `fastbootd` kipinde). Kesin komutlar cihazdan okunan bölüm düzenine göre yazılacak.
- GSI'lerde sık görülen sorunlar (kamera, parmak izi, VoLTE, parlaklık) bu cihazda
  **ölçülecek** ve 7.4'e yazılacak. Çalışmayan donanım için "destekleniyor" denmez.

### Aşama 4 (yalnızca gerekirse): cihaz ağacı

GSI ile kabul edilemez bir eksik çıkarsa, `ruby` için topluluk/üretici çekirdek kaynakları
ve cihaz ağacı araştırılır. Bu, V3 sonrasına kalır.

## 7.3 Depoda yapılacaklar

- [x] Salt okunur cihaz bilgisi betiği (`aosp/scripts/cihaz_bilgisi.sh`)
- [x] `aosp/device/turkos/gsi_arm64/` ürün tanımı (yazıldı; **AOSP'de derlenmedi**)
- [x] AOSP'siz ürün tanımı denetimi + GSI ön kararı betikleri (CI'da testli)
- [ ] `turkos_gsi_arm64` ilk AOSP derlemesi (AOSP ağacı ve güçlü bir derleme makinesi gerekli)
- [ ] Aşama 1 ölçümleri → bu belgeye ve `DURUM.md`'ye

## 7.4 Ölçülen değerler

Henüz ölçülmedi. `cihaz_bilgisi.sh` çıktısı buraya işlenecek.

## 7.5 Referans dışı cihazlarda denemeler

Bu denemeler destek iddiası değildir; yalnızca gözlemdir.

| Cihaz | Tarih | Kurulum | Gözlem |
|---|---|---|---|
| Vivo V50 Lite (Android 15, stok) | 18.12.2026 | Debug APK'lar, kilit açmadan | Kurulum sorunsuz, genel izlenim olumlu (kullanıcı bildirimi). Ayrıntılı test sonuçları bekleniyor |
