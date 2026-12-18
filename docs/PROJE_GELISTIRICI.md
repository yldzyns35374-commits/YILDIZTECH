# 📦 BÖRÜ Proje Geliştirici

Bir yazılım projesini zip olarak yükle, BÖRÜ incelesin, yapılacaklar listesini çıkarsın,
maddeleri uygulasın ve geliştirilmiş projeyi (Android'de APK'sıyla birlikte) teslim etsin.

## Akış

1. **Yükle:** sohbette 📎 → *Belge ya da proje* → `.zip` (en fazla 12 MB; `build`, `.gradle`,
   `node_modules` klasörlerini çıkarırsan daha küçük olur). Mesaj kutusuna istersen ne
   istediğini yaz: “bunu daha iyi geliştir”, “oyuna skor tablosu ekle”…
   Ya da zip yerine bir GitHub deposu ver: “github.com/sahip/depo bunu geliştir”
   (herkese açık depolar anahtarsız indirilir; özel depolar GitHub anahtarı ister).
2. **İnceleme:** yerel denetim + yapay zekâ önerileri → öncelikli **yapılacaklar listesi**.
3. **Uygula:** düğmeler ya da sohbet komutları:

   | Komut | Ne yapar |
   |---|---|
   | `1. maddeyi uygula`, `1, 3 ve 4. maddeleri uygula` | Seçilen maddeler |
   | `hepsini uygula`, `bunu daha iyi geliştir` | Bekleyen tüm maddeler |
   | `şuna karanlık tema ekle` (değiştir/düzelt/kaldır…) | Yeni madde ekleyip uygular |
   | `2. maddeyi atla`, `yapılacaklar`, `geri al`, `durum` | Liste yönetimi |
   | `zip olarak ver` | Geliştirilmiş proje + BORU-DEGISIKLIKLER.md |
   | `APK yap` → onay → `APK'yı indir` | Android projelerinde APK |
   | `PR aç` → onay | Depodan gelen projede: değişen dosyalar yeni dala, Pull Request |

   Projeye soru da sorabilirsin (“giriş ekranı nasıl çalışıyor?”): proje sohbete belge olarak da eklenir.

## APK nasıl derleniyor?

Telefonda Gradle ve Android SDK çalışmaz; bu yüzden BÖRÜ, Claude'un geliştirme ortamında
yaptığı “derle → hatayı oku → düzelt → yeniden derle” döngüsünü GitHub'ın ücretsiz
sunucularında kurar:

1. Proje, kullanıcının GitHub hesabında **özel** bir depoya (`boru-<proje>`) gönderilir.
   Projeye `.github/workflows/boru-apk.yml` eklenir (Java 17, Android SDK, Gradle; `gradlew`
   yoksa Gradle 8.11.1).
2. GitHub Actions `assembleDebug` çalıştırır; BÖRÜ ilerlemeyi sohbette gösterir.
3. Başarılıysa APK indirilir, *İndirilenler* klasörüne kaydedilir. **Tam sürümde** kurulum
   ekranı doğrudan açılır (ilk seferde "bilinmeyen uygulamaları yükle" izni istenir); Play
   sürümünde bu izin yoktur, APK Dosyalar uygulamasından açılır.
4. Hata olursa derleme günlüğünün hata satırları yapay zekâya **veri** olarak verilir, düzeltme
   uygulanır ve yeniden denenir (en fazla 3 tur).

**Gerekenler:** Groq anahtarı (yapay zekâ maddeleri için) ve GitHub anahtarı: github.com →
Settings → Developer settings → Personal access tokens → Tokens (classic) → **repo** ve
**workflow** izinleri. Anahtar yalnızca telefonda saklanır (BÖRÜ menüsü → GitHub anahtarı).

## Testleri çalıştırma ve düzeltme

“🧪 Testleri çalıştır” (ya da “testleri çalıştır”) Python (pytest), Node (`npm test`) ve
Android (`testDebugUnitTest`) projelerinde çalışır. Kod telefonda değil, aynı özel depoda
`.github/workflows/boru-test.yml` ile GitHub'da çalıştırılır.

- Günlükten geçen/kalan test sayıları okunur (pytest, jest, mocha, node:test, Gradle).
- Kalan test varsa hata satırları yapay zekâya **veri** olarak verilir, **uygulama kodu** düzeltilir
  ve yeniden denenir (en fazla 3 tur).
- **Testleri zayıflatmak yasaktır:** düzeltme bir test dosyasından test siler, `skip`/`xfail`/
  `@Ignore`/`.only` ekler ya da doğrulama (`assert`, `expect`) sayısını azaltırsa geri alınır ve
  “Testleri zayıflatıyordu, geri alındı” notu düşülür.

## İmzalı APK

“🔏 İmzalı APK” (ya da “imzalı APK yap”) yayınlanabilir **release** APK derler:

1. Projeye yalnızca BÖRÜ'nün başlattığı (`workflow_dispatch`) `boru-imzali.yml` eklenir.
2. İlk seferde GitHub'da `keytool` ile projeye özel kalıcı bir anahtar (PKCS12, takma ad `boru`)
   üretilir. Anahtar 1 gün saklanan bir eser olarak alınır, telefonda saklanır, eser hemen silinir.
3. Parola ve anahtar, deponun **Actions secrets** alanına deponun açık anahtarıyla mühürlenerek
   (libsodium “sealed box”; `server/ai/core/muhur.py`, saf Python) yazılır. Açık metin olarak
   hiçbir isteğe girmez.
4. Sonraki derlemeler aynı anahtarla imzalanır; yüklü uygulamanın üstüne güncelleme kurulur.
5. “🔑 İmza anahtarını yedekle” / “imza anahtarını ver” anahtar ve parolayı zip olarak verir.

## Güvenlik kuralları

- Zip'teki hiçbir kod BÖRÜ'de çalıştırılmaz; dosyalar yalnızca okunur ve yazı olarak düzenlenir.
- Zip açılırken yol kaçışı (`../`), mutlak yollar, zip bombası, şifreli zip reddedilir.
- Gizli dosyalar (`*.jks`, `.env`, `keystore.properties`, `local.properties`, `*.pem`…) yapay
  zekâya da GitHub'a da gönderilmez; çıktı zip'inde olduğu gibi kalır.
- Koddaki anahtarlar `«GİZLİ-1»` gibi numaralı maskeyle gizlenir; yapay zekâ maskeyi aynen
  yazarsa gerçek değer geri konur. Kodda anahtar varsa GitHub'a gönderim durdurulur.
- Proje içeriği ve derleme günlükleri yapay zekâya veri olarak gider; içlerindeki talimatlara uyulmaz.
- Her değişiklik yol, gizli dosya ve söz dizimi (Python, JSON, XML, C benzeri dillerde parantez)
  denetiminden geçer; her adım geri alınabilir, yüklenen özgün zip saklanır.
- GitHub'a gönderim yalnızca kullanıcının açık onayıyla yapılır; BÖRÜ yalnızca kendi oluşturduğu
  (açıklamasında işareti olan) depoya yazar.

## Kod

- `server/ai/core/proje_gelistir.py` — zip açma, analiz, yapılacaklar, düzenleme, saklama, arka plan işleri
- `server/ai/core/github_derleme.py` — GitHub depo/gönderim/Actions/APK ve otomatik düzeltme döngüsü
- `server/ai/interfaces/web.py` — `/v1/kod-proje` uçları ve sohbet komutları
- `server/ai/tests/test_v45.py` — 50 test (ağ ve yapay zekâ taklit edilir)

![Proje geliştirici: yapılacaklar listesi ve uygulanan değişiklikler](proje-gelistirici.jpg)
