# BÖRÜ OLS — Hedef Tasarım

OLS: BÖRÜ'nün **öğrenen, kendini sınayan ve onayla gelişen** katmanı. Sıfırdan yeni bir sistem değildir; çalışan YILDIZTECH çekirdeğinin üstüne **eklemeli** kurulur.

## İlkeler
1. **Çalışan sistemi bozma.** Her aşama eski testleri geçirerek eklenir; dosya taşıma/yeniden adlandırma yok.
2. **Geriye uyumlu veri.** Şema değişiklikleri otomatik yedek alır ve eski kayıtları korur.
3. **Her şey kayıt altında.** Hafızaya ekleme/güncelleme/silme `memory_events` tablosuna yazılır.
4. **Onay olmadan kalıcı/riskli işlem yok.** Kendi koduna dokunma yalnızca OLS-5'te, yedek + test + gösterilen fark + kullanıcı onayıyla.
5. **Kapatma anahtarı.** Otonom çalışma (OLS-6) tek komutla durdurulabilir.
6. **Gizli bilgi dışarı çıkmaz.** API anahtarları `.env`'de; hafıza dışa aktarımı anahtar içermez.

## Hedef klasör yapısı

Mevcut dosyalar yerinde kalır. Yeni aşamalar kendi paketini yalnızca **başladığında** açar (boş klasör yığını yok).

```
YILDIZTECH/
├── server/ai/
│   ├── core/                  # MEVCUT çekirdek (taşınmaz)
│   │   ├── boru_brain.py      #   ortak beyin / karar sırası
│   │   ├── memory_sqlite.py   #   OLS-1: kalıcı hafıza (genişletildi)
│   │   ├── vector_memory.py   #   benzerlik araması
│   │   └── ...
│   ├── boru/                  # MEVCUT: router, personality, learning, cli
│   ├── interfaces/            # MEVCUT: web (şifreli), CLI girişi
│   └── ols/                   # YENİ — aşama başladıkça dolar
│       ├── arastirma/         #   OLS-2: kaynaklı bilgi toplama
│       ├── deneyim/           #   OLS-3: geri bildirim ve deneyim kaydı
│       ├── degerlendirme/     #   OLS-4: otomatik test ve skor
│       ├── gelisim/           #   OLS-5: onaylı kendini geliştirme
│       └── otonom/            #   OLS-6: 7/24 çalışma, watchdog
├── database/
│   ├── memory/                # memory.db (+ .bak_ols1, dışa aktarımlar)
│   ├── knowledge/             # MEVCUT; OLS-2 kaynaklı notlar
│   ├── experience/            # OLS-3 geri bildirim kayıtları
│   ├── eval/                  # OLS-4 altın soru seti, sonuç geçmişi
│   └── ols/                   # OLS-5/6: öneriler, onay kuyruğu, kapatma bayrağı
├── docs/                      # MIMARI.md, TERMUX.md, OLS_TASARIM.md
└── server/ai/tests/           # her aşamanın testi aynı klasörde
```

## Aşamalar

| Aşama | Hedef | Ana çıktı | Başarı ölçütü |
|---|---|---|---|
| **OLS-1** ✅ | Kalıcı hafıza | Tür/kaynak/güven/kullanım izi, `unut`, `hafıza ara/özeti/dışa aktar`, olay günlüğü, güvenli geçiş | Eski veri bozulmadan taşınır; 10 yeni test |
| **OLS-2** ✅ | Araştırma ve bilgi toplama | `araştır: konu` → Vikipedi'den kaynaklı özet; `onayla` ile hafızaya `kaynak=arastirma` (güven 0.6) | Kaynak URL'siz bilgi kaydedilmez; 17 test |
| **OLS-3** ✅ | Deneyim ve geri bildirim | `👍/👎`, `yanlış: ...`; hangi cevabın hangi kayıttan geldiği izlenir; güven puanı güncellenir | Güven < 0.3 olan kayıt cevaplarda kullanılmaz; 14 test |
| **OLS-4** ✅ | Otomatik test ve değerlendirme | `boru-eval` / `değerlendir`: altın soru seti, doğruluk/gecikme raporu, gerileme uyarısı | Her değişiklikte skor karşılaştırılır; 13 test |
| **OLS-5** | Onaylı kendini geliştirme | BÖRÜ yama **önerir**; yedek + test + fark gösterir; yalnız onayla uygular | Test kırılırsa otomatik geri alınır |
| **OLS-6** | 7/24 otonom çalışma | Termux servis, watchdog, hız sınırı, kapatma bayrağı | Çökünce yeniden kalkar; `dur` komutu her zaman çalışır |

Sıra bağımlıdır: OLS-3 (geri bildirim) ve OLS-4 (değerlendirme) olmadan OLS-5'e geçilmez; OLS-5 olmadan OLS-6 açılmaz.

## OLS-1 veri modeli

`memory` tablosu (eski sütunlar korunur, yenileri eklenir):

| Sütun | Anlam |
|---|---|
| `question`, `answer`, `created_at` | eskisi gibi |
| `kind` | `bilgi` · `tercih` · `deneyim` |
| `source` | `kullanici` · `bulut` · `arastirma` · `sistem` |
| `confidence` | 0–1 (kullanıcı 1.0, bulut 0.7) |
| `uses`, `last_used_at` | cevapta kullanılma sayısı ve zamanı |
| `updated_at` | son güncelleme |

`memory_events`: `ts`, `action` (ekle / güncelle / sil), `question`, `detail`.

Geçiş: eski veritabanı ilk açılışta `memory.db.bak_ols1` olarak yedeklenir, sonra `ALTER TABLE` ile sütunlar eklenir (`PRAGMA user_version = 1`).

## Bilinen risk
Sinir ağı katmanı hafızadan önce çalıştığı için, hafızaya öğretilmiş bazı kısa sorular (ör. `adın ne`) niyet olarak yakalanıp gölgelenebilir. OLS-3 güven puanı bunu ölçmeye başlayacak; çözüm OLS-4 değerlendirme setiyle doğrulanacak.

## OLS-2 notları
- Kaynak: Türkçe Vikipedi (anahtarsız). Başka kaynaklar (haber, belge) ileride aynı `Finding` yapısıyla eklenebilir.
- Güvenlik: Araştırılan metin **güvenilmez veridir**. Hafızaya kaydedilen cevaplar bulut modeline "bilinen bilgi" olarak gönderildiği için, kayıt yalnızca kullanıcı onayıyla ve temizlenmiş metinle yapılır.
- Sınır: Tek kaynak, ilk arama sonucu. Yanlış sayfa gelirse `reddet` yazılır; OLS-3 geri bildirimi bunu öğrenmeye başlayacak.

## OLS-3 notları
- Güven kuralı: 👍 +0.10 (tavan 1.0), 👎 −0.25 (taban 0), eşik 0.3. Kullanıcı bilgisi (1.0) 3 kez 👎 alınca, bulut bilgisi (0.7) 2 kez 👎 alınca karantinaya girer.
- Karantina silme değildir: kayıt durur, yalnızca cevap ve bulut bağlamından çıkar. `yanlış: doğru cevap` kaydı düzeltip güveni 1.0'a döndürür.
- Geri bildirim verisi ayrı klasör yerine hafıza veritabanındaki `feedback` tablosundadır (güven güncellemesiyle aynı işlemde yazılır, tutarsız kalmaz). `database/experience/` ileride dışa aktarım/analiz için ayrılmıştır.
- Kurallardan ve sinir ağından gelen cevaplara 👍/👎 yalnızca kaydedilir; `yanlış:` onlar için reddedilir (niyet düzeltmesi için `düzelt:` komutu).
- OLS-4 bu tabloyu altın soru setinin ham maddesi olarak kullanacak.

## OLS-4 notları
- **Yalıtım:** Değerlendirme gerçek hafızana, internete ve buluta dokunmaz; her test geçici hafızayla yeni bir beyin kullanır. Sonuç yalnızca kodun kalitesini ölçer.
- **Altın set:** `database/eval/golden.json` — `memory` (her teste tohumlanan bilgi) ve `cases` (girdi, isteğe bağlı önceki mesajlar `turns`, beklenti: `equals` / `contains` / `regex` / `not_contains`, isteğe bağlı `known_issue`).
- **Gerileme:** Önceki çalıştırmada geçen bir test şimdi başarısızsa hata kodu 1. Yeni eklenen testler gerileme sayılmaz.
- **Bilinen sorun:** Doğruluğu etkilemez; çözülürse raporda "ÇÖZÜLMÜŞ olabilir" görünür. Şu an: `adın ne` (sinir ağı gölgelemesi).
- **OLS-5 için kapı:** Kendini geliştirme önerisi ancak `boru-eval` gerilemesiz geçerse uygulanabilir.
