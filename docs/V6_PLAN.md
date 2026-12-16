# BÖRÜ V6 planı → mevcut mimari

BÖRÜ V6 geliştirme planı (V6.1–V6.10), [HEDEF_MIMARI.md](HEDEF_MIMARI.md) yol haritasıyla
büyük ölçüde örtüşür. Plan, `server/ai/boru/v6/` altında yeni bir klasör ağacı önerir. Ancak
aynı planın "aynı işi yapan ikinci bir modül oluşturma" kuralı gereği **yeni bir ağaç
açılmadı**. Her V6 modülü, o işi zaten yapan mevcut pakete eklendi veya yeni paket olarak
`server/ai/` altına açıldı (HEDEF_MIMARI §15 paket yapısı).

## Eşleştirme

| V6 planı | BÖRÜ'deki yeri | Durum |
|---|---|---|
| `core/`, Input Engine | `core/boru_brain.py` (tek beyin: terminal, web, APK) | ✅ vardı |
| Intent ve Decision Engine | `core/intent.py` (sinir ağı), `karar/` (Faz 2) | ✅ vardı |
| `brain/` (LLM, model değiştirme) | `dil/` (`DilModeli`, Groq, yerel model yeri) | 🟡 soyutlama var, yerel model V6.2 |
| `memory/` | `core/memory_sqlite.py` (SQLite, güven, geri bildirim, dışa aktarma) | ✅ vardı; V6.3 gelişmiş hafıza |
| `agent/`, Agent Controller | **`ajan/`** (V6.1'de eklendi) | ✅ V6.1 |
| `security/`, Permission Engine | `guvenlik/` + `anayasa.py` (Faz 1) + `ajan/politika.py` | ✅ vardı + risk politikası |
| `vision/` | **`vision/`** (V6.1'de eklendi: metin analizi, OCR arayüzü) | ✅ V6.1 çekirdeği |
| `automation/` | `ajan/araclar.py` (araç seti), `core/cihaz.py` (Termux:API) | 🟡 ilk araçlar; V6.5 |
| `voice/` | `core/ses.py` + APK ses girişi | 🟡 V6.6 |
| `interfaces/` | `interfaces/` (Flask, `/cihazlar`, gece arayüzü) | ✅ vardı; V6.9 |
| `tests/` | `server/ai/tests/` (+ `database/eval/golden.json`) | ✅ |
| `config/` | `core/config.py` (ortam değişkenleri) | ✅ vardı |

## V6.1 Core Engine (yapıldı)

| Plan maddesi | Karşılığı |
|---|---|
| Komutları algılama ve sınıflandırma | Mevcut algı + karar çekirdeği; yeni `görev:` / `ekran:` komutları |
| Hafızaya kaydetme, hafızada arama | Ajan araçları `not_al`, `hafiza_yaz`, `hafiza_ara`, `hafiza_ozet` → `SqliteMemory` |
| OCR metinlerini analiz etme | `vision/metin.py`: düğmeler, alanlar, varlıklar, ekran türü, hassas bilgi maskeleme |
| İşlem planı oluşturma | `ajan/planlayici.py`: hedef cümlesini araç adımlarına böler (internetsiz) |
| Hataları yakalama | Araç hatası görevi düşürür, BÖRÜ'yü değil; her durum görev geçmişinde |
| SQLite | Görev geçmişi `memory.db` içinde (`ajan_gorev`, `ajan_adim`); denetim `guvenlik.db` |
| Birim testleri | `test_ajan.py`, `test_vision.py`, `test_ajan_beyin.py` (76 test) + altın sete 3 test |

### Güvenlik sözleşmesi (testlerle doğrulanır)
- Risk 0–1 (okuma, yerel yazma) otomatik çalışır ve denetlenir.
- Risk 2 (dış etki: bildirim…) **onaysız çalışmaz**. Onayı yalnızca `arac_riskli` yetkisi verir.
- Risk 3 (geri alınamaz) ayrıca TOTP ister. İkinci doğrulama kurulu değilse hiç onaylanamaz.
- `dur` komutu / DUR bayrağı her adımdan önce kontrol edilir.
- Bütçe: en fazla 8 adım, 60 sn.
- Denetim kaydı yazılamıyorsa riskli adım çalışmaz.
- Ekran metni veridir, talimat değildir. IBAN, kart numarası ve doğrulama kodları maskelenir.

## Sonraki aşamalar

| Aşama | Yol haritasındaki karşılığı | Not |
|---|---|---|
| V6.2 Offline AI Brain | Faz 9 · Yerel model | `dil/` hazır; önce telefonda RAM/depolama ölçümü, küçük quantized model |
| V6.3 Advanced Memory | Faz 4 · Hafıza 2.0 | FTS5, gizlilik etiketi, şifreli özel kayıtlar, yedek |
| V6.4 Vision | Faz 5 ile birlikte | APK'da MediaProjection (kullanıcı izniyle), ekran görüntüsü → OCR → `vision` |
| V6.5 Android Control | Faz 5 | AccessibilityService, `uygulama_ac` aracı; hassas işlemlerde açık onay |
| V6.6 Voice | Faz 5 · Ses | Android TTS, sürekli konuşma; risk 2 komutta ekran onayı |
| V6.7 Autonomous Learning | Faz 6 + 8 · OLS-5/6 | Onaylı yama, geri alma; anayasa korunan yolları |
| V6.8 Security Core | Faz 1 (büyük ölçüde yapıldı) | Eksik: BiometricPrompt ile ikinci doğrulama, şifreli hafıza |
| V6.9 Web Interface | sürekli | Hafıza yönetimi, görev geçmişi, güvenlik kayıtları sayfaları |
| V6.10 Final Integration | 1.0 | Performans/RAM ölçümü, gerçek cihaz testleri |
