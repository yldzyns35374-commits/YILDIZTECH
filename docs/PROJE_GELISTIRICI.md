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
