# YILDIZTECH AI — Proje Durumu

**Sürüm:** 0.10.0 · **Testler:** 237 geçiyor, 1 bilinen (xfail) · **Kapsam:** %84 (hedef %90) · **Lint:** temiz

## Tamamlananlar
- BÖRÜ V1–V4: kurallar, SQLite hafıza, akıllı eşleştirme, sıfırdan sinir ağı, öğrenme, hibrit (yerel + Claude), karakter
- Ortak çekirdek (`core/boru_brain.py`): terminal ve web aynı beyin
- Paketleme (`boru`, `boru-web`, `boru-train`), Docker, CI, güvenli varsayılanlar
- Dokümantasyon: README.md, docs/MIMARI.md, docs/TERMUX.md, CHANGELOG.md

## Doğrulanmadı / dikkat
- Dockerfile gerçek bir Docker ortamında derlenmedi (geliştirme ortamında Docker servisi yoktu)
- Claude API çağrısı gerçek anahtarla denenmedi; istek/hata yönetimi sahte yanıtlarla test edildi
- CI matrisi (Python 3.10/3.12/3.13) GitHub'da henüz çalıştırılmadı; yerelde 3.13 ile test edildi
- Çeviri, Google'ın resmi olmayan uç noktasını kullanır

## OLS yol haritası
- [x] OLS-1 Kalıcı hafıza · [x] OLS-2 Araştırma · [x] OLS-3 Deneyim/geri bildirim · [x] OLS-4 Değerlendirme · [ ] OLS-5 Onaylı gelişim · [ ] OLS-6 7/24 çalışma (bkz. docs/OLS_TASARIM.md)

## Bilinen sorunlar
- `adın ne` gibi cümleler sinir ağında `kimlik` niyetine gidiyor ve sinir ağı hafızadan önce çalıştığı için, hafızaya öğretilmiş bu soru gölgelenebilir (testte xfail)
- Bulut katmanı Groq kullanıyor; eski belgelerdeki "Claude API" ifadeleri güncellendi
- Web için oturum başına beyin yok (tek paylaşılan beyin)

## Sıradaki
Hedef mimari ve 1.0 yol haritası: **docs/HEDEF_MIMARI.md**
- [x] Faz 0 · Temel: bağımlılık, testlerin gerçek veriden yalıtılması, varsayılan parolanın kaldırılması, temizlik
- Kapsamı %90'a çıkarmak (kalan: `arac.py`, `cihaz.py`, `ses.py`, `sensor_daemon.py`)
- Faz 1 · 🔐 Güvenlik: anayasa, cihaz eşleştirme, token, TOTP
- Faz 2 · 🧠 Karar çekirdeği: aday tabanlı yönlendirici (V5), `neden` komutu, dil modeli soyutlaması
