# BÖRÜ Kendini Geliştirme Motoru (OLS-5, hibrit mod)

BÖRÜ kendi kaynak kodunu tarar, hataları bulur, düzeltme üretir, düzeltmeyi projenin
yalıtılmış bir kopyasında test eder. Güvenli düzeltmeleri yedek alarak kendisi uygular;
kritik değişiklikleri rapor edip onayını bekler. Her adım değiştirilemez denetim kaydına
yazılır ve geri alınabilir.

## Akış

```
TARA ─► YAMA ─► POLİTİKA ─► YALITILMIŞ DENEME ─┬─ güvenli ─► YEDEK ─► UYGULA ─► DOĞRULA
                                                 └─ kritik  ─► RAPOR ─► SAHİP ONAYI ─► …
```

## Kullanım

| Sohbet (yönetim yetkisi) | Terminal | Ne yapar |
|---|---|---|
| `kendini tara` | `boru-gelisim tara` | Kodu tarar, hiçbir şeyi değiştirmez |
| `kendini onar` | `boru-gelisim onar` | Güvenli onarımları uygular, gerisini önerir |
| `neden çalışmıyorsun` | `boru-gelisim hatalar` | Son hatalar + teşhis (sohbette onarımı da başlatır) |
| `öneriler` / `öneri 3` | `boru-gelisim oneriler` / `goster 3` | Liste / rapor ve fark |
| `öneri onayla 3 [TOTP]` | `boru-gelisim onayla 3` | Onaylı uygula |
| `öneri reddet 3` | `boru-gelisim reddet 3` | Reddet (aynı yama tekrar önerilmez) |
| `geri al 3 [zorla]` | `boru-gelisim geri-al 3 [--zorla]` | Yedekten geri yükle |
| | `boru-gelisim gunluk dosya.log` | Günlükteki traceback'leri çözümle |

REST (yönetim yetkisi): `GET /v1/gelisim`, `GET /v1/gelisim/<no>`, `POST /v1/gelisim/onar`,
`POST /v1/gelisim/<no>/onayla|reddet|geri-al`.

Mod: `BORU_GELISIM_MODU=hibrit` (varsayılan) · `oneri` (her şey onaylı) · `kapali`.

## Güvenlik

- **İzinli alan:** yalnızca `server/ai/**/*.py`. `..`, mutlak yol ve sembolik bağ reddedilir.
- **Yasak:** `anayasa.py`, `guvenlik/`, `ols/gelisim/` (BÖRÜ kendi onay mekanizmasını
  değiştiremez), `.env`, anahtar dosyaları, CI.
- **Yalıtılmış deneme:**
  - Kopyaya hafıza, profil, sensör günlüğü ve güvenlik veritabanı alınmaz.
  - Testler ayrı süreçte koşar: 900 sn zaman aşımı, CPU/bellek/dosya sınırı, API anahtarsız
    ortam, kapalı ağ vekili.
  - Yamasız tabanda geçen hiçbir test kırılmamalı.
- **Testsiz ortamda otomatik uygulama yok.** APK'da pytest bulunmadığı için orada her öneri
  onaylı olur.
- **Bütünlük:**
  - Uygulamadan önce dosyanın SHA-256 özeti yamanın tabanıyla eşleşmeli.
  - Yedek doğrulanır, yazma atomiktir.
  - Geri alma, dosya sonradan elle değiştirildiyse `zorla` ister.
- **Bayat öneri:** Onaylanan öneri bayatsa (başka dosyalar değiştiyse) yeniden test edilir.
- **DUR bayrağı** her yamadan önce kontrol edilir. Denetim kaydı yazılamazsa hiçbir şey
  uygulanmaz.
- **Çalışma zamanı hataları:**
  - BÖRÜ'yü çökertmez.
  - Parmak iziyle `hatalar` tablosuna yazılır; gizli bilgiler maskelenir.
  - Onarımın ham maddesi olur.

## Plan dosya adları → BÖRÜ'deki karşılığı

| Plan | Burada |
|---|---|
| `evolution_engine.py` | `ols/gelisim/motor.py` |
| `code_analyzer.py`, `error_detector.py` | `ols/gelisim/analiz.py` |
| `patch_generator.py` | `ols/gelisim/onarici.py` |
| `patch_validator.py`, `change_classifier.py`, `policy.py` | `ols/gelisim/politika.py` |
| `sandbox.py`, `test_runner.py` | `ols/gelisim/deneme.py` |
| `backup_manager.py`, `rollback_manager.py` | `ols/gelisim/yedek.py` |
| `approval_manager.py` | `motor.py` (`onayla`/`reddet`) + `depo.py` (öneriler) |
| `audit_logger.py` | mevcut `guvenlik/` denetim kaydı (yalnızca ekleme) |
| `server/ai/learning/*` | mevcut `ols/arastirma/` (OLS-2); doğrulama ve çapraz kaynak: sonraki aşama |

## Sınırlar (dürüst durum)

- Yamalar dil modeliyle değil, dört belirlenimci onarıcıyla üretilir: biçim, eksik import,
  `expected ':'`, tek ad yazım hatası. Mantık hatalarını (ör. sıfıra bölme) bulur ve
  raporlar, ama düzeltme üretmez.
- Gerçek projede her yamanın denemesi tüm test setini koşar (yaklaşık 2 dk).
- Uygulama sonrası 24 saatlik izleme (OLS-6) henüz yok.
- APK'daki kod kurulumla gelen kopyadır; orada yapılan değişiklikler uygulama
  güncellemesinde silinir. Kalıcı geliştirme Termux veya Linux kurulumunda yapılır.
