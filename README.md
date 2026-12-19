# 🐺 YILDIZTECH AI — BÖRÜ

Türkçe konuşan, kullandıkça öğrenen, **yerel + bulut hibrit** yapay zeka asistanı.
İnternet yokken kendi sinir ağı ve hafızasıyla çalışır; internet ve API anahtarı varsa Groq üzerinden bulut modeliyle desteklenir.
Termux (Android), Linux ve Docker üzerinde çalışır (Python 3.10+).

## Özellikler

| Katman | Ne yapar |
|---|---|
| **Kurallar** | Selam, saat, tarih, matematik, çeviri, hava durumu (Open-Meteo) |
| **Sinir ağı (V3)** | Sıfırdan yazılmış küçük MLP (saf Python). Cümlenin *niyetini* anlar: "şimdi saati söylesene" → saat |
| **Hafıza (V2)** | SQLite. `öğret: soru = cevap`; Türkçe ek dostu 3 katmanlı benzerlik eşleştirme |
| **Öğrenme** | `düzelt: cümle = niyet` ve `yeniden eğit` ile model kullanıcıdan öğrenir |
| **Hibrit zekâ (V4)** | Önce yerel; cevap yoksa ve internet/anahtar varsa bulut (Groq). `kaydet` ile bulut cevabı hafızaya alınır |
| **Karakter** | Samimi/resmi ton, kullanıcı adını hatırlama, saate göre selam |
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
cp .env.example .env     # GROQ_API_KEY=... ve BORU_PASS=... satırlarını doldurun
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
| `yardım`, `hafıza sayısı`, `ne konuştuk`, `çık` | Genel |

## Ayarlar (ortam değişkenleri)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `GROQ_API_KEY` | — | Boşsa bulut kapalı |
| `BORU_CLOUD_MODEL` | `openai/gpt-oss-120b` | Bulut modeli (Groq) |
| `BORU_USER` / `BORU_PASS` | `yunus` / `boru2026` | Web arayüzü girişi. Şifreyi mutlaka değiştirin |
| `BORU_HOST` | `127.0.0.1` | Web adresi. `0.0.0.0` ağa açar |
| `BORU_PORT` | `8000` | Web portu |
| `BORU_MAX_MESSAGE` | `1000` | Mesaj uzunluk sınırı |
| `BORU_RATE_LIMIT` | `30` | IP başına dakikada mesaj (0 = sınırsız) |
| `BORU_LOG_LEVEL` | `WARNING` | Günlük düzeyi |

## REST API

```bash
curl -u kullanici:sifre -X POST localhost:8000/ask -H 'content-type: application/json' -d '{"text":"saat kaç"}'
# {"answer":"Şu an saat 21:52.","reply":"Şu an saat 21:52."}
curl localhost:8000/health     # şifresiz: {"status":"ok"}
```

`text` yerine eski `q` alanı da kabul edilir. `400` boş ya da JSON olmayan mesaj · `401` giriş gerekli · `413` çok uzun · `429` hız sınırı.

## Oyun

`oyun/index.html`: **Kızak Kapışması**, tek dosyalık 3D kızak yarışı (Three.js). Sonsuz seviye: Karlı Şehir, Çam Ormanı, Çöl, İstanbul, Buz Kanyonu, Gece Şehri, Uzay; her turda daha zor. Börü'ye "oyun aç" yazın ya da web arayüzünde `/oyun` adresini açın; dosyayı doğrudan tarayıcıda da açabilirsiniz.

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
pytest --cov                     # kapsam eşiği: %90
python -m server.ai.training.train   # niyet modelini yeniden eğit
```

Mimari ve tasarım kararları: [docs/MIMARI.md](docs/MIMARI.md) · Değişiklikler: [CHANGELOG.md](CHANGELOG.md)

## Güvenlik ve gizlilik

- Web arayüzü varsayılan olarak **yalnızca bu cihazdan** erişilebilir. `BORU_HOST=0.0.0.0` ile ağa açarsanız web arayüzü ve `/ask` kullanıcı adı/şifre ister (`BORU_USER`, `BORU_PASS`). Varsayılan şifreyle ağa açmayın: şifreyi bilen herkes BÖRÜ'yü ve API kredinizi kullanabilir.
- `.env` (API anahtarı), `database/profile.json` (adınız) ve hafıza veritabanı sürüm kontrolüne girmez.
- Bulut modundayken mesajlarınız ve hafıza içeriği Groq API'sine gönderilir. Tamamen yerel çalışmak için `mod: yerel` kullanın veya anahtarı boş bırakın.
- Çeviri özelliği Google'ın **resmi olmayan** ücretsiz uç noktasını kullanır; haber verilmeden değişebilir.

## Bilinen sınırlar

- Web arayüzü tek ortak sohbet oturumu tutar (tek kullanıcı için tasarlandı).
- Sinir ağı küçüktür: yalnızca tanımlı niyetleri ayırt eder; serbest sohbet için bulut modu gerekir.
