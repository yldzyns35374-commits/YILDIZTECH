# YILDIZTECH AI — Proje Durumu

**Sürüm:** 0.5.0 · **Testler:** 118 geçiyor · **Kapsam:** %95 · **Lint/format:** temiz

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

## Sıradaki
- V5: karar mekanizması (hangi motorun neden seçildiğini öğrenme)
- `command_engine` / `response_engine` ayrımı
- Web için oturum başına beyin (çok kullanıcı)
