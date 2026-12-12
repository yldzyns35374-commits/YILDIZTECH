k# YILDIZTECH AI — Proje Durumu

**Son güncelleme:** 13 Aralık 2026, gece

## ✅ Tamamlananlar

- [x] Modüler yapı (core/, interfaces/, tests/)
- [x] 20 test geçiyor (pytest)
- [x] Git versiyon kontrolü
- [x] pyproject.toml yapılandırması
- [x] venv sanal ortam
- [x] JSON hafıza (database/memory/memory.json)
- [x] 3 katmanlı akıllı eşleştirme (normalize + tokenize + similarity)
- [x] Türkçe karakter desteği (ç→c, ı→i, vs.)
- [x] Önek tabanlı kök bulma (truncate)
- [x] Flask web arayüzü (server/ai/interfaces/web.py)
- [x] JSON API endpoint (/ask, /health)
- [x] CLI arayüzü (server/ai/interfaces/cli.py)

## 🟡 Devam Eden

- [ ] Tarayıcıda görsel test (curl çalışıyor, tarayıcı sorunlu)
  - Sunucu 200 OK dönüyor
  - HTML doğru geliyor
  - API çalışıyor
  - Sorun: tarayıcı görüntüleme

## 📋 Sırada Bekleyenler

- [ ] SQLite hafıza (JSON yerine)
- [ ] README.md yazımı
- [ ] Test kapsamı %100 (pytest-cov)
- [ ] Docker
- [ ] Kullanıcı sistemi

## 🚀 Çalıştırma Komutları

### Sunucu
```bash
cd ~/YILDIZTECH
source .venv/bin/activate
python -m server.ai.interfaces.web
# Tarayıcı: http://127.0.0.1:5000
