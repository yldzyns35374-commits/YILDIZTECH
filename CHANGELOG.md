# Değişiklik Günlüğü

## 0.6.1 — Onarım ve oyun
- Düzeltme: bulut anahtarı yokken bilinmeyen her soruda çökme (`err` tanımsız)
- Düzeltme: `flask-httpauth` bağımlılıklara eklendi (temiz kurulumda web açılmıyordu)
- Düzeltme: `/health` şifresiz; Docker sağlık kontrolü artık 401 almıyor
- Web API: `400` / `413` cevapları geri geldi; `text` ve eski `q` alanı, `reply` ve `answer` cevabı birlikte
- Bulut: `BORU_CLOUD_MODEL` ile model seçimi, okunur hata mesajları (`API hatası 401`, `Bağlantı hatası`)
- Belgeler Groq ve web girişine göre güncellendi; eskimiş testler bugünkü kodla uyumlu (124 test geçiyor)
- Yeni: **Kızak Kapışması** oyunu (`oyun/`), `oyun aç` komutu ve `/oyun` sayfası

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
