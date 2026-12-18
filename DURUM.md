# BÖRÜ AI (Yunex Teknoloji) — Proje Durumu

**Sürüm:** 0.10.0 · **Testler:** 635 geçiyor · **Kapsam:** %97 · **Altın set:** 38/38 · **CI:** yeşil (Python 3.10/3.12/3.13) · **Lint:** temiz

## Tamamlananlar
- BÖRÜ V1–V4: kurallar, SQLite hafıza, akıllı eşleştirme, sıfırdan sinir ağı, öğrenme, hibrit (yerel + Claude), karakter
- Ortak çekirdek (`core/boru_brain.py`): terminal ve web aynı beyin
- Karar çekirdeği (`karar/`): motorlar aday önerir, yönlendirici puanlar; `neden` her cevabın izini gösterir; başarı oranları 👍/👎'den öğrenilir
- Ajan (`ajan/`, V6.1): `görev:` ile çok adımlı işler; risk politikası, onay akışı, DUR, bütçe, denetim kaydı
- Vision (`vision/`, V6.1): ekran/OCR metni çözümleme, hassas bilgi maskeleme; 📎 fotoğraf ve video analizi (Groq görsel model, videodan 3 kare)
- Öğrenme motoru (`ols/arastirma/`): bilinmeyen soruda hafıza → çok kaynaklı araştırma → çapraz doğrulama → kayıt ya da onay; `öğren: konu`
- Kendini geliştirme (`ols/gelisim/`, OLS-5): kod tarama, yama, yalıtılmış test, yedek/geri alma, onay akışı; çalışma zamanı hataları kayıt altında
- Google Play sürümü (`play` flavor, hedef SDK 36): kod değiştirme ve sunucu modu yok, ⚑ cevap bildirme, ilk açılış ve gizlilik politikası; rehber `docs/PLAY_YAYIN.md`
- Sohbet deneyimi (Android sürüm 12): akan cevap + ⏹ durdur, Markdown ve kod kopyalama, sohbet geçmişi (yeni sohbet, liste, silme), tarih bilen ve uzunluğu ayarlayan kişilik talimatı
- Web araması (groq/compound, kaynaklı), belge okuma (PDF/Word, sohbete bağlı), sesli cevap (Android TTS), resim çizme (Pollinations), uygulamadan model seçimi (Android sürüm 13)
- Paketleme (`boru`, `boru-web`, `boru-train`), Docker, CI, güvenli varsayılanlar
- Dokümantasyon: README.md, docs/MIMARI.md, docs/TERMUX.md, CHANGELOG.md

## Doğrulanmadı / dikkat
- Dockerfile gerçek bir Docker ortamında derlenmedi (geliştirme ortamında Docker servisi yoktu)
- Claude API çağrısı gerçek anahtarla denenmedi; istek/hata yönetimi sahte yanıtlarla test edildi
- Çeviri, Google'ın resmi olmayan uç noktasını kullanır
- Play sürümü ve Android sürüm 8 gerçek cihazda denenmedi (derleme temiz, bildirme akışı tarayıcıda denendi); gizlilik politikasındaki iletişim e-postası ve bildirim formu yayından önce doldurulmalı
- Fotoğraf/video analizi gerçek Groq görsel modeliyle denenmedi (bu ortamdan api.groq.com'a erişim yok); akış tarayıcıda sahte cevapla denendi. Model adları Groq'un 2026 belgelerinden alındı, telefonda ilk denemede doğrulanmalı
- Akan cevap gerçek Groq'la denenmedi (bu ortamdan api.groq.com'a erişim yok); Groq akış biçimi sahte yanıtla test edildi, gerçek Werkzeug sunucusunda parçaların sırayla aktığı doğrulandı, arayüz (akış, durdurma, Markdown, sohbet listesi) tarayıcıda denendi
- Web araması, belge cevapları, resim çizme ve model listesi gerçek servislerle denenmedi (bu ortamdan api.groq.com ve pollinations.ai'ye erişim yok); hepsi sahte yanıtlarla test edildi, arayüz tarayıcıda denendi. PDF okuma gerçek pypdf ile test edildi. Pollinations'ın anahtarsız uç noktası 2026'da kısıtlanmış olabilir: çalışmazsa enter.pollinations.ai'dan ücretsiz anahtar gerekir. Telefonda sesli okuma (TTS) ve galeriye kaydetme cihazda denenmedi
- Öğrenme motoru canlı internetle denenmedi (geliştirme ortamının ağ izin listesinde Vikipedi yok); kaynaklar sahte yanıtlarla test edildi. Doğrulama sezgiseldir (yıl/sayı/özel ad), anlam karşılaştırması yapmaz
- Telefon sunucu modu (Tailscale, ön plan servisi) gerçek cihazda denenmedi: derleme ve Android lint temiz, Python tarafı testli

## OLS yol haritası
- [x] OLS-1 Kalıcı hafıza · [x] OLS-2 Araştırma · [x] OLS-3 Deneyim/geri bildirim · [x] OLS-4 Değerlendirme · [x] OLS-5 Kendini geliştirme (hibrit: güvenli onarım otomatik, kritik değişiklik onaylı) · [ ] OLS-6 7/24 çalışma (bkz. docs/OLS_TASARIM.md)

## Bilinen sorunlar
- Bulut katmanı Groq kullanıyor; eski belgelerdeki "Claude API" ifadeleri güncellendi
- Web için oturum başına beyin yok (tek paylaşılan beyin)

## Sıradaki
Hedef mimari ve 1.0 yol haritası: **docs/HEDEF_MIMARI.md**
- [x] Faz 0 · Temel: bağımlılık, testlerin gerçek veriden yalıtılması, varsayılan parolanın kaldırılması, temizlik
- [x] Faz 1 · 🔐 Güvenlik: anayasa, cihaz eşleştirme, token + yetki kapsamları, TOTP, denetim kaydı, `boru-guvenlik` ve APK'da eşleştirme ekranı (`/cihazlar`), telefon sunucu modu (Tailscale, Android sürüm 5)
- [x] Faz 2 · 🧠 Karar çekirdeği: aday tabanlı yönlendirici (V5), öğrenen başarı oranları, karar izi + `neden`, dil modeli soyutlaması (`dil/`). `adın ne` gölgelenmesi çözüldü
- [x] Faz 3 · 🤖 Ajan (BÖRÜ V6.1 Core Engine): araç kaydı, risk politikası, planlayıcı, onay akışı, ilk araç seti, Vision metin analizi (bkz. docs/V6_PLAN.md)
