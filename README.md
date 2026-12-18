# 🐺 BÖRÜ AI — Yunex Teknoloji

**Geliştirici:** Yunex Teknoloji

*Geleceği geliştiriyoruz.*

Türkçe konuşan, kullandıkça öğrenen, **yerel + bulut hibrit** yapay zeka asistanı.
İnternet yokken kendi sinir ağı ve hafızasıyla çalışır; internet ve API anahtarı varsa Claude'la desteklenir.
Termux (Android), Linux ve Docker üzerinde çalışır (Python 3.10+).

## Özellikler

| Katman | Ne yapar |
|---|---|
| **Kurallar** | Selam, saat, tarih, matematik, çeviri, hava durumu (Open-Meteo) |
| **Sinir ağı (V3)** | Sıfırdan yazılmış küçük MLP (saf Python). Cümlenin *niyetini* anlar: "şimdi saati söylesene" → saat |
| **Hafıza (V2)** | SQLite. `öğret: soru = cevap`; Türkçe ek dostu 3 katmanlı benzerlik eşleştirme |
| **Öğrenme** | `düzelt: cümle = niyet` ve `yeniden eğit` ile model kullanıcıdan öğrenir |
| **Hibrit zekâ (V4)** | Önce yerel; cevap yoksa ve internet/anahtar varsa Claude. `kaydet` ile bulut cevabı hafızaya alınır |
| **Karakter** | Samimi/resmi ton, kullanıcı adını hatırlama, saate göre selam |
| **Sohbet** | Akan cevap ve ⏹ durdur, Markdown + kod kopyalama, sohbet geçmişi (✎ yeni sohbet, ⋮ → 💬 Sohbetler), 📎 fotoğraf/video analizi |
| **Yetenekler** | `ara:` canlı web araması (kaynaklı), 📄 PDF/Word ile sohbet, 🔊 sesli cevap, `çiz:` resim üretme, ⚙️ uygulamadan model seçimi |
| **Arayüzler** | Terminal (`boru`), web/PWA + sesli giriş (`boru-web`), REST API |

## Hızlı başlangıç

```bash
git clone <depo-adresi> YILDIZTECH && cd YILDIZTECH
python -m venv .venv && source .venv/bin/activate
pip install -e .
boru                 # terminal
boru-web             # web arayüzü: http://127.0.0.1:8000
```

Bulut zekâsı isteğe bağlıdır:

```bash
cp .env.example .env     # BORU_PASS=... (zorunlu) ve isteğe bağlı GROQ_API_KEY=...
```

Termux için adım adım: [docs/TERMUX.md](docs/TERMUX.md). Docker için aşağıya bakın.

## Komutlar

| Komut | Açıklama |
|---|---|
| `öğret: soru = cevap` | Hafızaya bilgi ekler |
| `düzelt: cümle = niyet` | Yanlış anlaşılan cümleyi düzeltir (`niyetler` ile liste) |
| `yeniden eğit` | Sinir ağını düzeltmeler ve hafıza ile yeniden eğitir (~2 sn) |
| `kaydet` | Son bulut cevabını hafızaya alır |
| `mod: otomatik\|yerel\|bulut` | Hibrit modu; `mod` durumu gösterir |
| `ton: samimi\|resmi` | Konuşma tonu |
| `benim adım ...` / `adım ne` / `adımı unut` | Kullanıcıyı tanıma |
| `neden` | Son cevabın nereden geldiğini ve diğer adayları gösterir |
| `karar özeti` | 👍/👎'den öğrenilen başarı oranları (motor / niyet) |
| `görev: <hedef>` | Çok adımlı iş: `görev: 5 * 7 hesapla ve not al`, `görev: pil durumu sonra bildirim gönder` |
| `onayla <no>` / `reddet <no>` | Onay bekleyen görev adımı (dış etkili işler her zaman onay ister) |
| `görevler` | Son görevler ve durumları |
| `ekran: <metin>` | Ekran/OCR metnini çözümler: düğmeler, alanlar, varlıklar; hassas bilgiyi maskeler |
| 📎 Fotoğraf / Video ekle | BÖRÜ ne gördüğünü anlatır (Groq görsel model; videodan 3 kare, ses yok). Yazdığın metin soruya dönüşür |
| `öğren: konu` | Hafızaya bakar, yoksa Vikipedi (tr/en) ve Vikiveri'yi karşılaştırır; doğrulananı kaynağıyla kaydeder, kalanını onaya sunar (`BORU_OGRENME=hibrit/onayli/kapali`) |
| `kendini onar` / `neden çalışmıyorsun` | Kodunu tarar, güvenli hataları test edip düzeltir, kritik olanları önerir (yönetim yetkisi; bkz. docs/GELISIM.md) |
| `öneriler` / `öneri onayla N` / `geri al N` | Kod değişikliği önerileri, onay ve geri alma |
| `dur` | Acil durdurma: ajan ve otonom işler durur (`boru-guvenlik devam` ile kalkar) |
| `yardım`, `hafıza sayısı`, `ne konuştuk`, `çık` | Genel |

## Ayarlar (ortam değişkenleri)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `GROQ_API_KEY` | — | Boşsa bulut kapalı |
| `BORU_CLOUD_MODEL` | `openai/gpt-oss-120b` | Bulut modeli |
| `BORU_MAX_TOKENS` | `2048` | Bulut cevabının en uzun hâli (token) |
| `BORU_RESIM_ANAHTARI` | — | Pollinations anahtarı (enter.pollinations.ai, ücretsiz). Boşsa anahtarsız uç nokta denenir, o da düşerse AI Horde |
| `BORU_HORDE_ANAHTARI` | anonim | AI Horde anahtarı (isteğe bağlı; anonim sıra yavaştır) |
| `BORU_USER` / `BORU_PASS` | `yunus` / — | Web girişi. **`BORU_PASS` zorunlu**: yoksa `boru-web` açılmaz (en az 8 karakter önerilir) |
| `BORU_DATA_DIR` | `database/` | Veri klasörü (hafıza, profil, model) |
| `BORU_HOST` | `127.0.0.1` | Web adresi. `0.0.0.0` ağa açar |
| `BORU_PORT` | `8000` | Web portu |
| `BORU_MAX_MESSAGE` | `1000` | Mesaj uzunluk sınırı |
| `BORU_RATE_LIMIT` | `30` | IP başına dakikada mesaj (0 = sınırsız). Bu cihazın kendisi (127.0.0.1) sınırlanmaz |
| `BORU_SAHIP_YALNIZ_YEREL` | kapalı | `1`: sahip parolası yalnızca bu cihazdan geçer; uzaktan yalnızca eşleştirilmiş cihazlar (token) |
| `BORU_IZINLI_AGLAR` | — | Yalnızca bu ağlardan istek kabul edilir, ör. `127.0.0.0/8,100.64.0.0/10` (Tailscale) |
| `BORU_KARAR` | `yeni` | `eski`: Faz 2 öncesi sabit sıra (karar çekirdeği kapalı, yedek) |
| `BORU_LOG_LEVEL` | `WARNING` | Günlük düzeyi |

## REST API

```bash
curl -X POST localhost:8000/ask -H 'content-type: application/json' -d '{"q":"saat kaç"}'
# {"answer":"Şu an saat 21:52."}
curl localhost:8000/health        # parolasız: yalnızca {"status":"ok"}
```

Akan cevap ve sohbet geçmişi:

```bash
curl -N -X POST localhost:8000/ask/akis -H 'content-type: application/json' -d '{"q":"bir şiir yaz","sohbet":null}'
# {"tur":"parca","metin":"..."}  … satır satır …  {"tur":"son","reply":"...","sohbet":3}
curl localhost:8000/v1/sohbetler            # sohbet listesi; GET/DELETE /v1/sohbetler/3
```

Belge, resim ve ayarlar:

```bash
curl -X POST localhost:8000/v1/belge -d '{"ad":"rapor.pdf","veri":"<base64>","soru":"özetle","sohbet":null}' -H 'content-type: application/json'
curl -X POST localhost:8000/v1/resim -d '{"tarif":"karlı dağda bir kurt"}' -H 'content-type: application/json'   # {"resim":"data:image/jpeg;base64,..."}
curl localhost:8000/v1/ayarlar                                     # model listesi; POST {"model":"...","web_arama":"otomatik|komutla|kapali"} (yalnızca sahip)
```

`sohbet` alanı yoksa eski davranış (kayıt yok); `null` yeni sohbet açar; bir numara o sohbete ekler (yalnızca kendi cihazının sohbeti).

`400` boş mesaj · `401` giriş yok · `403` yetki yok · `413` çok uzun · `429` hız sınırı.

### Cihaz eşleştirme (token ile erişim)

```bash
boru-guvenlik eslestir --ad Tablet            # 6 haneli, 5 dk geçerli kod
boru-guvenlik eslestir --kapsam sohbet        # yalnızca soru sorabilen cihaz
boru-guvenlik cihazlar                        # eşleşen cihazlar
boru-guvenlik iptal 3                         # erişimi hemen kes
boru-guvenlik denetim                         # silinemez denetim kaydı
boru-guvenlik totp-kur                        # iki adımlı doğrulama
boru-guvenlik dur / devam                     # acil durdurma bayrağı
```

Kod, tarayıcıdan da üretilebilir: sahip olarak `http://SUNUCU:8000/cihazlar` (sohbetteki 🔐) sayfası kod üretir, cihazları listeler ve iptal eder. Yeni cihazda `http://SUNUCU:8000/c` aç, kodu gir; token cihazda saklanır. API ile:

```bash
curl -X POST SUNUCU:8000/v1/eslestir -H 'content-type: application/json' -d '{"kod":"123456","ad":"Laptop"}'
# {"token":"boru_…","cihaz_id":1,"kapsamlar":["sohbet","hafiza_yaz"]}
curl -X POST SUNUCU:8000/ask -H 'authorization: Bearer boru_…' -H 'content-type: application/json' -d '{"q":"saat kaç"}'
```

Yetkiler: `sohbet` (soru sor), `hafiza_yaz` (öğret/unut/düzelt), `arac`, `arac_riskli`, `yonetim` (cihaz eşleştirme/iptal). Parola ile giriş sahiptir ve tüm yetkilere sahiptir.

## Docker

```bash
cp .env.example .env
docker compose up --build        # http://127.0.0.1:8000
```

Veriler (hafıza, model, profil) `boru-data` volume'unda kalıcıdır.

## Geliştirme

```bash
pip install -e ".[dev]"
ruff check server && black --check server
boru-eval                        # BÖRÜ'yü altın soru setiyle ölç (gerileme uyarısı)
pytest --cov                     # kapsam eşiği: %90
python -m server.ai.training.train   # niyet modelini yeniden eğit
```

Hedef mimari (1.0 yol haritası): [docs/HEDEF_MIMARI.md](docs/HEDEF_MIMARI.md) · Mimari ve tasarım kararları: [docs/MIMARI.md](docs/MIMARI.md) · OLS planı: [docs/OLS_TASARIM.md](docs/OLS_TASARIM.md) · Değişiklikler: [CHANGELOG.md](CHANGELOG.md)

## Güvenlik ve gizlilik

- Web arayüzü varsayılan olarak **yalnızca bu cihazdan** erişilebilir. Her istek ya sahip parolası (`BORU_PASS`) ya da eşleştirilmiş bir cihazın token'ı ister; `BORU_PASS` yoksa sunucu açılmaz. Ağa açacaksanız (`BORU_HOST=0.0.0.0`) bunu Tailscale gibi özel bir ağ üzerinden yapın: bağlantı HTTPS değildir.
- `.env` (API anahtarı) ve `database/guvenlik/` (cihazlar, denetim kaydı) sürüm kontrolüne girmez. Token'lar yalnızca özet olarak saklanır.
- Bulut modundayken mesajlarınız ve hafıza içeriği Groq API'sine gönderilir. Tamamen yerel çalışmak için `mod: yerel` kullanın veya anahtarı boş bırakın.
- Çeviri özelliği Google'ın **resmi olmayan** ücretsiz uç noktasını kullanır; haber verilmeden değişebilir.

## Bilinen sınırlar

- Web arayüzü tek ortak sohbet oturumu tutar (tek kullanıcı için tasarlandı).
- Sinir ağı küçüktür: yalnızca tanımlı niyetleri ayırt eder; serbest sohbet için bulut modu gerekir.
