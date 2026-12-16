# Değişiklik Günlüğü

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
