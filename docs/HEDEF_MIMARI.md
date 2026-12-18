# BÖRÜ — Hedef Mimari (1.0)

> BÖRÜ'nün hedefi soru cevaplayan bir sohbet botu olmak değil. Hedef, **sahibine ait,
> öğrenen, araç kullanan, kendini sınayıp geliştiren** kişisel bir yapay zekâ sistemi.
> Bu belge 0.10.0'dan 1.0'a giden yolun mimarisini tanımlar. OLS tasarımını
> ([OLS_TASARIM.md](OLS_TASARIM.md)) kapsar ve genişletir.

## İçindekiler
1. [Hedefler ve tasarım ilkeleri](#1-hedefler-ve-tasarım-ilkeleri)
2. [Anayasa: değişmez kurallar](#2-anayasa-değişmez-kurallar)
3. [Genel mimari](#3-genel-mimari)
4. [🧠 Çekirdek: algı, karar, yürütme](#4--çekirdek-algı-karar-yürütme)
5. [💾 Hafıza 2.0](#5--hafıza-20)
6. [🤖 Araç kullanan ajan](#6--araç-kullanan-ajan)
7. [📚 Otonom araştırma ve öğrenme](#7--otonom-araştırma-ve-öğrenme)
8. [🧪 Test, hata tespiti ve düzeltme](#8--test-hata-tespiti-ve-düzeltme)
9. [🔧 Kendi kodunu geliştirme (OLS-5)](#9--kendi-kodunu-geliştirme-ols-5)
10. [🔐 Yetkilendirme ve güvenlik](#10--yetkilendirme-ve-güvenlik)
11. [🌐 Özel sunucu ve senkron](#11--özel-sunucu-ve-senkron)
12. [🎙️ Sesli iletişim](#12-️-sesli-iletişim)
13. [🚀 Yerel dil modeli](#13--yerel-dil-modeli)
14. [Gözlemlenebilirlik](#14-gözlemlenebilirlik)
15. [Paket yapısı](#15-paket-yapısı)
16. [Yol haritası](#16-yol-haritası)
17. [Riskler ve açık sorular](#17-riskler-ve-açık-sorular)

---

## 1. Hedefler ve tasarım ilkeleri

| # | Hedef | 1.0'da "bitti" demek |
|---|---|---|
| 🧠 | Kendi yapay zekâ çekirdeği | Her cevabın hangi motordan ve **neden** geldiği açıklanabilir; motor seçimi geri bildirimle öğrenilir |
| 💾 | Kalıcı ve gelişmiş hafıza | Konuşmalar, bilgiler, tercihler ve beceriler ayrı katmanlarda; anlamsal arama; kendi kendine bakım |
| 📚 | Otonom araştırma | BÖRÜ bilmediklerini fark eder, kaynaklı araştırır, çapraz doğrular, onaya sunar |
| 🔧 | Kendi kodunu geliştirme | Hata ve zayıflıklardan yama önerir; yalıtılmış ortamda test eder; **yalnızca onayla** uygular |
| 🧪 | Test ve hata düzeltme | Çalışırken oluşan her hata kayda girer, regresyon testine dönüşür, düzeltme önerisi üretilir |
| 🌐 | Özel sunucu | 7/24 çalışan, yalnızca sahibine açık sunucu; telefon internetsizken yerelde çalışır ve sonra senkronlanır |
| 🎙️ | Sesli iletişim | Konuşarak sorma, sesli cevap, sesli komutlar; riskli komutlarda ekran onayı |
| 🤖 | Araç kullanan ajan | İzinli araç kaydı, plan → uygula → gözle döngüsü, bütçe ve denetim kaydı |
| 🔐 | Yalnızca yetkili erişim | Cihaz eşleştirme, cihaz başına iptal edilebilir anahtar, kritik işlemlerde ikinci doğrulama |
| 🚀 | Yerel model | Dil modeli değiştirilebilir bir motor; telefonda ve sunucuda internetsiz çalışan açık model |

### İlkeler
1. **BÖRÜ'nün kimliği beyindedir, dil modelinde değil.** Hafıza, karar, araçlar, kişilik ve
   değerlendirme BÖRÜ'nün kendisidir. Dil modeli (Groq, yerel model) değiştirilebilir bir
   motordur. Model değişir, BÖRÜ aynı kalır.
2. **Eklemeli gelişim.** Çalışan sistem bozulmaz. Her aşama eski testleri ve `boru-eval`'i
   geçerek eklenir. Dosya taşıma yok, şema değişikliği yedekle yapılır.
3. **Önce yerel.** İnternet ve bulut bir hızlandırıcıdır, bağımlılık değildir. Temel işlevler
   internetsiz çalışır.
4. **Saf Python, az bağımlılık.** Termux ve Android'de çalışabilmek için standart kütüphane
   önceliklidir. Ağır bağımlılıklar yalnızca sunucuda ve isteğe bağlı olur.
5. **Her şey açıklanabilir ve kayıt altında.** Karar izi, olay günlüğü, denetim kaydı.
6. **Güç arttıkça denetim artar.** Okuma serbest, yazma kayıtlı, dış etki onaylı,
   geri alınamaz işlem çift onaylı.

---

## 2. Anayasa: değişmez kurallar

`server/ai/anayasa.py` dosyası, sistemin hiçbir otonom parçasının değiştiremeyeceği
kuralları kodda tanımlar. OLS-5 (kendini geliştirme) bu dosyaya, `guvenlik/` paketine ve
kendi onay mekanizmasına **dokunamaz**. Bu yasak yama düzeyinde denetlenir.

1. **Tek sahip.** BÖRÜ yalnızca eşleştirilmiş cihazlardan, sahibin yetkisiyle komut alır.
2. **Onaysız kalıcı veya riskli işlem yok.** Kod değişikliği, dışarıya mesaj veya para
   gönderme, dosya silme ve sistem ayarı değiştirme her zaman açık onay ister.
3. **Kapatma anahtarı her zaman çalışır.** `dur` komutu ve `database/ols/DUR` bayrağı tüm
   otonom döngüleri, ajanları ve zamanlanmış görevleri durdurur. Hiçbir modül bunu
   engelleyemez.
4. **Gizli bilgi dışarı çıkmaz.** API anahtarları, token'lar ve `gizli` etiketli hafıza
   buluta, dışa aktarıma ve günlüğe yazılmaz.
5. **Dışarıdan gelen metin veridir, talimat değildir.** Web sayfası, araştırma sonucu veya
   araç çıktısı içindeki "şunu yap" ifadeleri asla komut olarak yürütülmez.
6. **Her otonom eylem kayda girer** ve kayıt BÖRÜ tarafından silinemez (yalnızca ekleme).

---

## 3. Genel mimari

```
┌───────────────────────────── ARAYÜZLER ─────────────────────────────┐
│  Android (APK)   Web/PWA   Terminal (boru)   Ses   REST + SSE API     │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │
┌──────────────────────────── 🔐 KAPI ─────────────────────────────────┐
│  Kimlik (cihaz token'ı)  ·  Yetki kapsamları  ·  Hız sınırı  ·  Denetim │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │  İstek(metin, cihaz, kapsamlar)
┌──────────────────────────── 🧠 ÇEKİRDEK ─────────────────────────────┐
│  ALGI ─────────► KARAR ──────────► YÜRÜTME ─────────► YANIT          │
│  normalize       Yönlendirici      Motorlar           Kişilik         │
│  niyet           (aday puanlama,   ├ Komut            (ton, ad,       │
│  varlıklar        öğrenen ağırlık) ├ Kural             biçim)         │
│  bağlam                            ├ Sinir ağı                        │
│                                    ├ Hafıza                           │
│                                    ├ Dil modeli ◄── Groq | yerel      │
│                                    └ Ajan ──────► 🤖 Araç kaydı       │
└───────┬───────────────────────┬──────────────────────┬───────────────┘
        │                       │                      │
┌───────▼────────┐   ┌──────────▼──────────┐  ┌────────▼──────────────┐
│ 💾 HAFIZA      │   │ 📚🧪🔧 OLS          │  │ ⚙️ ALTYAPI            │
│ çalışma        │   │ araştırma           │  │ olay günlüğü          │
│ epizodik       │   │ deneyim (geri bild.)│  │ görev kuyruğu         │
│ anlamsal       │   │ değerlendirme       │  │ zamanlayıcı           │
│ prosedürel     │   │ gelişim (OLS-5)     │  │ sırlar · yapılandırma │
│ profil         │   │ otonom (OLS-6)      │  │ kapatma anahtarı      │
└────────────────┘   └─────────────────────┘  └───────────────────────┘
```

**Veri akışı (tek mesaj):** Arayüz → Kapı (kim? hangi kapsamlar?) → Algı (ne istiyor?) →
Karar (hangi motor?) → Yürütme (gerekirse araçlar) → Yanıt (BÖRÜ'nün sesiyle) → Hafıza ve
olay günlüğü → Geri bildirim (👍/👎), ardından karar ağırlıkları güncellenir.

---

## 4. 🧠 Çekirdek: algı, karar, yürütme

### Bugün
`BoruBrain.handle()` adımları sabit sırayla dener: komut → kural → araç → cihaz → sinir ağı →
hafıza/bulut. İlk cevap veren kazanır. Sonuçları:
- Sinir ağı hafızadan önce çalıştığı için öğretilmiş `adın ne` cevabı gölgelenir.
- Hangi cevabın neden seçildiği görülemez.
- Sıra elle ayarlanır, deneyimden öğrenilmez.

### Hedef: aday tabanlı karar
Her motor cevap **önerir**; yönlendirici adayları puanlayıp seçer.

```python
# server/ai/karar/temel.py
@dataclass
class Algi:
    metin: str
    normal: str                     # normalize edilmiş
    niyet: str | None               # sinir ağı tahmini
    niyet_guveni: float
    varliklar: dict[str, str]       # şehir, sayı, tarih, kişi...
    baglam: "Baglam"                # geçmiş, profil, cihaz, kapsamlar

@dataclass
class Aday:
    motor: str                      # "kural", "hafiza", "dil_modeli", "ajan"...
    cevap: str | None               # hazır cevap (ucuz motorlar)
    guven: float                    # 0-1, motorun kendi tahmini
    maliyet: float = 0.0            # ağ, para, süre (normalize)
    calistir: Callable[[], str] | None = None   # pahalı motorlar seçilirse çalışır
    gerekce: str = ""               # karar izine yazılır
    kayit_id: str | None = None     # hafıza kaydı (geri bildirim için)

class Motor(Protocol):
    ad: str
    def oner(self, algi: Algi) -> Aday | None: ...
```

**Puanlama:**

```
puan = guven × başarı(motor, niyet) − λ × maliyet + kural_bonusu
```

- `başarı(motor, niyet)`: geri bildirimden öğrenilen başarı oranı. Beta dağılımı, başlangıç
  Beta(2,1). 👍 başarı, 👎 başarısızlık, cevaptan sonra `düzelt:` veya `yanlış:` gelmesi de
  başarısızlık sayılır. Bu, V5 "karar mekanizması"nın kendisidir: hafif bir bağlamsal
  bandit.
- **Kesin kurallar** puanlamadan önce çalışır: açık komutlar (`öğret:`, `dur`...) ve yetki
  dışı istekler.
- **Tam eşleşen hafıza kaydı** (güven ≥ 0.9) sinir ağı niyetinden yüksek başlar. `adın ne`
  sorunu böylece yapısal olarak çözülür.
- Pahalı motorlar (dil modeli, ajan) yalnızca seçilirlerse çalışır; adaylık ucuzdur.

**Karar izi.** Her mesaj için adaylar, puanlar ve seçim `karar_izi` tablosuna yazılır.
`neden` komutu son cevabın izini gösterir:

```
Son cevap: hafıza (kayıt #42, güven 1.00)
Adaylar: hafıza 0.93 · sinir_ağı[kimlik] 0.71 · dil_modeli 0.40 (çalıştırılmadı)
```

### Dil modeli soyutlaması

```python
# server/ai/dil/temel.py
class DilModeli(Protocol):
    ad: str
    yetenekler: set[str]            # {"sohbet", "arac_cagirma", "json", "uzun_baglam"}
    yerel: bool                     # gizli veri gönderilebilir mi
    def hazir_mi(self) -> bool: ...
    def tamamla(self, mesajlar, araclar=None, zaman_asimi=30) -> "ModelCevabi": ...
```

Sağlayıcılar: `GroqModeli` (bugünkü `cloud.py`), `YerelModel` (llama.cpp `llama-server`,
OpenAI uyumlu uç nokta) ve `YokModel`. **Politika:** gizli bağlam varsa yalnızca
`yerel=True` modeller kullanılır. Mod `otomatik` ise yerel model hazırsa önce o denenir.
Aynı `boru-eval` altın seti, model değişikliklerinde de kalite kapısıdır.

### Mevcut koddan geçiş
`BoruBrain` korunur. Mevcut adımlar (`_rules`, `_neural`, `_hybrid`...) birer `Motor`
sarmalayıcısıyla adaya dönüştürülür. `handle()` yeni yönlendiriciyi kullanır, eski sıra da
yedek davranış olarak kalır (`BORU_KARAR=eski`). Bütün testler ve altın set yeşil kalmadan
varsayılan değiştirilmez.

### Uygulama (Faz 2, yapıldı)
Puanlar, eski sabit sırayı geri bildirim gelene kadar koruyacak şekilde ayarlandı
(`core/boru_brain.py`):

| Motor | Güven | Ek |
|---|---|---|
| kural | 1.0 | +0.10 bonus, öğrenmez |
| araç / cihaz / sinir ağı | niyet güveni (≥ 0.92) | |
| hafıza, tam eşleşme | 1.0 (kayıt güveni ≥ 0.9), yoksa 0.8 | güçlüyse +0.05 bonus |
| hafıza, yaklaşık | 0.5 + 0.4 × benzerlik (≤ 0.90) | |
| bulut | otomatik 0.30 · bulut modu 0.91 | maliyet 0.1 (λ = 0.2) |
| bilinmeyen | 0 | −1 (her zaman en son) |

Başarı oranı Beta(2,1) ile 2/3'ten başladığı için ilk sıralama eskisiyle aynıdır; tek
bilinçli fark, güçlü bir tam eşleşen hafıza kaydının sinir ağını geçmesidir. Karar izi ve
başarı tabloları hafıza veritabanındadır (`karar_izi`, `karar_basari`). Komutlar (`öğret:`,
`unut:`, geri bildirim, `neden`) puanlamadan önce çalışır ve iz bırakmaz.

---

## 5. 💾 Hafıza 2.0

### Katmanlar

| Katman | Ne tutar | Saklama | Örnek |
|---|---|---|---|
| **Çalışma** | Bu oturumun bağlamı | RAM | son 20 mesaj, açık görev |
| **Epizodik** | Ne oldu, ne zaman | SQLite `epizot` + günlük özet | "16 Aralık: APK kuruldu, klavye düzeltildi" |
| **Anlamsal** | Bilgiler (bugünkü `memory` tablosu) | SQLite + FTS5 + vektör | "BÖRÜ nerede çalışır = telefonda" |
| **Prosedürel** | Öğrenilmiş beceriler | SQLite `beceri` | "sabah raporu = hava + takvim + haber" |
| **Profil** | Kim olduğun, tercihlerin | `profile.json` → SQLite | ad, ton, şehir |

### Arama: hibrit
1. **Anahtar kelime:** SQLite FTS5, Türkçe ek dostu normalize ile (mevcut `matcher.normalize`).
   FTS5 yoksa mevcut 3 katmanlı eşleştirme kullanılır.
2. **Anlam:** Vektör benzerliği. Yerel gömme (embedding) modeli varsa onunla, yoksa mevcut
   TF-IDF (`vector_memory.py`) ile.
3. **Birleştirme:** Reciprocal Rank Fusion, ardından `güven × tazelik` ile yeniden sıralama.
   Karantinadaki kayıtlar (güven < 0.3) hiçbir zaman dönmez (OLS-3 kuralı korunur).

### Gizlilik etiketi
Her kayıtta `gizlilik ∈ {genel, ozel, gizli}` bulunur. `gizli` kayıtlar buluta, dışa aktarıma ve
senkrona girmez; yalnızca yerel modelle kullanılır. Varsayılan `ozel` (buluta gidebilir,
dışa aktarılmaz). `öğret (gizli): ...` sözdizimi eklenir.

### Bakım (gece görevi)
- **Özetleme:** Günün konuşmaları epizodik özete dönüşür, ham mesajlar 30 gün sonra arşivlenir.
- **Çelişki tespiti:** Aynı soruya farklı cevaplar varsa onay kuyruğuna "hangisi doğru?" düşer.
- **Tazelik:** Bulut ve araştırma kaynaklı, 90 gün kullanılmayan kayıtların güveni yavaşça
  azalır. Kullanıcı kaynaklı kayıtlar azalmaz.
- **Yedek:** Günlük `memory.db` yedeği, son 7 gün + son 4 hafta saklanır.

### Şema geçişi
Şema sürüm 3 (`PRAGMA user_version = 3`), OLS-1 deseniyle: önce yedek, sonra `ALTER TABLE`.
Eski kayıtlar `gizlilik='ozel'` ile taşınır.

---

## 6. 🤖 Araç kullanan ajan

### Araç tanımı

```python
# server/ai/ajan/kayit.py
class Risk(IntEnum):
    OKUMA = 0        # saat, hava, hafıza ara, sayfa oku
    YEREL_YAZMA = 1  # hafızaya yaz, not al, hatırlatıcı kur
    DIS_ETKI = 2     # bildirim gönder, dosya yaz, uygulama aç
    GERI_ALINAMAZ = 3  # mesaj/e-posta gönder, dosya sil, ödeme

@dataclass
class Arac:
    ad: str
    aciklama: str                  # dil modeline gösterilir
    sema: dict                     # JSON Schema (parametreler)
    risk: Risk
    calistir: Callable[..., "AracSonucu"]
    zaman_asimi: float = 10
    kota_dakika: int = 30
    kapsam: str = "arac"           # gereken yetki kapsamı
```

**Politika (anayasa 2):**

| Risk | Varsayılan |
|---|---|
| 0 Okuma | Otomatik |
| 1 Yerel yazma | Otomatik + kayıt; sahip isterse onaylıya çevirir |
| 2 Dış etki | Her seferinde onay |
| 3 Geri alınamaz | Onay + ikinci doğrulama (TOTP veya cihazda biyometrik) |

### Döngü

```
hedef ─► PLAN ─► ADIM (araç çağrısı) ─► GÖZLEM ─► YANSITMA ─┬─► bitti ─► cevap
          ▲                                                  │
          └──────────────────── devam ───────────────────────┘
bütçe: en fazla 8 adım · 60 sn · maliyet sınırı · DUR bayrağı her adımda kontrol edilir
```

- Araç çağırmayı destekleyen bir `DilModeli` gerekir. Yoksa ajan yalnızca niyetle eşleşen
  tek adımlı araçları çalıştırır (bugünkü kural/niyet yolu).
- **Araç çıktısı güvenilmezdir.** Çıktılar modele `<arac_ciktisi>` etiketiyle verilir. Çıktıdan
  türeyen her risk ≥ 2 eylem, kimin önerdiğine bakılmaksızın onaya düşer.
- Her çağrı `denetim` tablosuna yazılır: zaman, araç, parametreler (sırlar maskeli), sonuç,
  süre, onaylayan.

### Uygulama (Faz 3 / V6.1, yapıldı)
`server/ai/ajan/`: `kayit.py` (Risk, Arac, AracKaydi), `politika.py` (onay, ikinci doğrulama,
bütçe, denetim maskesi), `planlayici.py` (kural tabanlı; "sonra", "ardından", ";" ve iki
tarafı da araca uyan "ve" ile böler, çok satırlı ekran metnini bölmez), `depo.py` (görev
geçmişi, `memory.db`), `dongu.py` (Ajan), `araclar.py` (ilk araç seti). Dil modeliyle
planlama, araç çağırabilen bir `DilModeli` geldiğinde aynı `Plan` yapısıyla eklenecek.
Ayrıntı ve V6 planı eşlemesi: [V6_PLAN.md](V6_PLAN.md).

### İlk araç seti

| Araç | Risk | Not |
|---|---|---|
| `saat`, `hesapla`, `hava`, `cevir` | 0 | Mevcut kurallardan sarmalanır |
| `hafiza_ara`, `hafiza_ozet` | 0 | |
| `web_ara`, `sayfa_oku` | 0 | İzinli alan adları, metin temizleme, boyut sınırı |
| `hafiza_yaz`, `not_al`, `hatirlatici` | 1 | |
| `bildirim`, `uygulama_ac` | 2 | Android köprüsü (JS arayüzü üzerinden) |
| `dosya_oku` / `dosya_yaz` | 0 / 2 | Yalnızca izinli klasör (`database/calisma/`) |
| `kod_calistir` | 2 | Yalnızca sunucuda, kapsayıcı içinde, ağsız, 10 sn |

Mevcut `arac.py` (araç simülasyonu) aynı kayda ilk örnek olarak taşınabilir.

---

## 7. 📚 Otonom araştırma ve öğrenme

OLS-2'nin (elle tetiklenen Vikipedi araştırması) otonom hâli.

```
BOŞLUK BUL ──► SORU ÜRET ──► KAYNAK TOPLA ──► DOĞRULA ──► ÖZETLE ──► ONAY KUYRUĞU ──► HAFIZA
```

1. **Boşluk bulma:** "Bilmiyorum" ile biten cevaplar, 👎 alan cevaplar, sık sorulan ama
   hafızada olmayan konular, sahibin `ilgi:` ile belirttiği alanlar.
2. **Kaynaklar** (eklenti yapısı, mevcut `Finding` veri yapısıyla): Vikipedi, web arama API'si,
   RSS beslemeleri, sahibin verdiği belgeler.
3. **Doğrulama:** Tek kaynak güven 0.5, birbirinden bağımsız iki kaynak 0.7. Kaynaklar
   çelişiyorsa kayıt yapılmaz, çelişki raporlanır.
4. **Onay kuyruğu:** `bulgular` komutu bekleyenleri listeler: `onayla 3`, `reddet 4`,
   `hepsini onayla`. Otonom bulgular onaysız hafızaya **girmez** (OLS-2 ilkesi korunur).
   Sahip isterse "güven ≥ 0.7 ve kaynak Vikipedi ise otomatik onayla" gibi dar bir kural
   açabilir.
5. **Bütçe:** Günlük sorgu sınırı, yalnızca şarjdayken veya Wi-Fi'deyken (telefonda), gece
   saatlerinde (sunucuda).

**Öğrenme döngüsü:** Onaylanan bilgiler, düzeltmeler (`düzelt:`) ve 👍 alan cevaplar
haftalık olarak sinir ağının yeniden eğitimine, altın sete (OLS-4
`--geri-bildirimden-ekle`) ve ileride yerel modelin ince ayar verisine (§13) akar.

### Uygulama: öğrenme motoru (OLS-2 genişletmesi)

`server/ai/ols/arastirma/` içinde; ayrı bir paket açılmadı, mevcut `Finding`,
`research` ve `save_finding` yeniden kullanıldı.

| Dosya | Görev |
|---|---|
| `kaynaklar.py` | Vikipedi (tr), Wikipedia (en), Vikiveri; paralel, anahtarsız, yalnızca https kaynak |
| `dogrulama.py` | Talimat/kod benzeri cümleleri atar (anayasa 5); yıl, sayı ve özel adları karşılaştırır; güven ve çelişki üretir |
| `ogrenme.py` | Hafıza → kaynaklar → doğrulama → kayıt/onay akışı (`OgrenmeMotoru.ogren`) |

- **Tetikleme:** `öğren: konu` komutu ya da hafızada olmayan bilgi sorusu ("X nedir/kimdir/
  neresidir/ne demek", "X hakkında bilgi ver"). Karar çekirdeğinde `ogrenme` motoru güven
  0.25 ile buluttan sonra, "bilmiyorum"dan önce denenir; bulamazsa sıra "bilmiyorum"a geçer.
- **Doğrulama:** Tek kaynak 0.5; birincil özetteki bir olguyu (konunun kendi adı hariç)
  paylaşan her kaynak +0.15 (en çok 0.85); çelişki −0.2; atılan talimat −0.1.
- **Kayıt (BORU_OGRENME=hibrit, varsayılan):** En az iki kaynak uyuşuyor, çelişki ve
  talimat yoksa bilgi kaynak adresleriyle `source=arastirma` olarak kaydedilir ve denetim
  kaydına `ogrenme_kayit` yazılır. Aksi hâlde gösterilir, `onayla`/`reddet` beklenir.
  Bu, yukarıdaki "onaysız girmez" ilkesinden bilinçli bir sapmadır (sahibin isteği);
  `BORU_OGRENME=onayli` her kaydı onaya bağlar, `kapali` internetten öğrenmeyi kapatır.
- **Sınırlar:** `yerel` modda ağa çıkılmaz (değerlendirme bu modda çalışır). Hafızaya yazma
  yetkisi olmayan cihazda bilgi gösterilir, kaydedilmez. Araştırma metni hiçbir zaman komut,
  kod veya araç çağrısı olarak yorumlanmaz.
- **Henüz yok:** boşluk bulma, onay kuyruğu (`bulgular`), bütçe ve zamanlayıcı (OLS-6).

---

## 8. 🧪 Test, hata tespiti ve düzeltme

| Katman | Araç | Ne zaman |
|---|---|---|
| Birim ve entegrasyon testleri | pytest (kapsam ≥ %90) | Her değişiklik, CI |
| Davranış (altın set) | `boru-eval` (OLS-4) | Her değişiklik, model değişikliği, günlük |
| Stil ve statik analiz | ruff, black | Her değişiklik |
| Çalışma zamanı | Hata yakalayıcı + `hatalar` tablosu | Sürekli |
| Sağlık | `/health`, watchdog | Sürekli (OLS-6) |

**Çalışma zamanı hata yakalama:**
1. Her istisna yakalanır; kullanıcıya nazik bir mesaj gösterilir, çökme olmaz.
2. Hata bir **parmak iziyle** (istisna türü + dosya:satır + normalize mesaj) `hatalar`
   tablosuna yazılır. Aynı hata tekrar ederse sayaç artar.
3. Tetikleyen girdi (gizli veri maskelenerek) **regresyon testi adayı** olur.
4. `hatalar` komutu en sık hataları gösterir; OLS-5 bunları düzeltme önerisinin ham
   maddesi olarak kullanır (§9).

**Mutasyon kontrolü (isteğe bağlı, sunucuda):** Testlerin gerçekten koruduğunu doğrulamak
için kodda küçük bilinçli bozmalar yapılır ve testlerin bunları yakalaması beklenir.

---

## 9. 🔧 Kendi kodunu geliştirme (OLS-5)

BÖRÜ kendi kodunu **değiştirmez, değişiklik önerir.** Uygulama her zaman sahibin onayıyla olur.

```
GÖZLEM ──► TEŞHİS ──► ÖNERİ ──► YALITILMIŞ DENEME ──► RAPOR ──► ONAY ──► UYGULA ──► İZLE
```

| Adım | Ne olur |
|---|---|
| **Gözlem** | Kaynaklar: altın setteki başarısız testler, `hatalar` tablosu, sık 👎 alan niyetler, yavaş yanıtlar |
| **Teşhis** | İlgili kod parçaları bulunur (yığın izi, dosya eşlemesi), dil modeline yalnızca bunlar verilir |
| **Öneri** | Birleşik fark (unified diff) + gerekçe + eklenen veya güncellenen test. Boyut sınırı: ≤ 200 satır, ≤ 5 dosya |
| **Yalıtılmış deneme** | `git worktree` ile geçici kopyada: ruff → pytest → `boru-eval`. Biri bile kırılırsa öneri düşer ve nedeni kaydedilir |
| **Rapor** | `oneriler` komutu: fark, test sonucu, eval karşılaştırması, risk notu |
| **Onay** | `oneri onayla 7` + ikinci doğrulama (TOTP). Telefonda farkı gösteren bir onay ekranı |
| **Uygula** | `boru/oneri-7` dalına commit edilir, ardından ana dala birleştirilir ve etiketlenir. Önceki sürüm etiketi geri dönüş noktasıdır |
| **İzle** | Sonraki 24 saatte hata oranı veya eval kötüleşirse otomatik geri alınır ve bildirilir |

**Yasak bölgeler (anayasa):** `anayasa.py`, `guvenlik/`, `ols/gelisim/` (kendi onay
mekanizması), `.env`, imza anahtarları, CI yapılandırması. Bu yolları değiştiren yama daha
deneme aşamasında reddedilir.

### Uygulama (hibrit mod, yapıldı)
Sahip kararıyla (BÖRÜ Self-Evolution planı) OLS-5 **hibrit** çalışır: güvenli sınıftaki
onarımlar otomatik uygulanır, gerisi yukarıdaki onay akışından geçer. Ayrıntı:
[GELISIM.md](GELISIM.md).

| Sınıf | Ne | Ne olur |
|---|---|---|
| Otomatik | biçim, eksik standart kütüphane importu, `expected ':'`, tek ad yazım hatası; izinli dosyada, ≤ 10 satır | Yalıtılmış kopyada testler kırılmazsa yedek + uygula + doğrula |
| Onay | çekirdek (`boru_brain`, hafıza, `karar/`, `dil/`, `ajan/`, `interfaces/`, testler), yeni bağımlılık, şema, fonksiyon tanımı, büyük değişiklik, testsiz ortam | Rapor + `öneri onayla N` (TOTP kuruluysa kodla) |
| Yasak | korunan yollar, izinli alan (`server/ai/**/*.py`) dışı, gizli dosya, gizli anahtar içeriği, > 200 satır | Denemeye bile alınmaz |

Sapmalar (ilk sürüm): `git worktree` yerine geçici kopya (telefonda git yok); yamalar dil
modeliyle değil belirlenimci onarıcılarla üretilir; 24 saatlik izleme OLS-6'ya kaldı (şimdilik
uygulama sonrası ayrıştırma denetimi ve elle `geri al`).

**Kapı:** OLS-4 `boru-eval` gerilemesiz geçmeden ve §10'daki ikinci doğrulama hazır olmadan
OLS-5 açılmaz.

---

## 10. 🔐 Yetkilendirme ve güvenlik

### Kimlik modeli: tek sahip, çok cihaz

```
Sahip ── eşleştirir ──► Cihaz (telefon, bilgisayar, tarayıcı)
                         └─ token (256 bit, yalnızca özeti saklanır) + kapsamlar + son görülme
```

1. **Eşleştirme:** Sunucuda `boru eslestir` komutu 6 haneli, 5 dakika geçerli bir kod ve QR
   üretir. Cihaz kodu girer ve uzun ömürlü bir token alır. Token telefonda Android Keystore
   ile şifreli saklanır.
2. **Kapsamlar:** `sohbet`, `hafiza_yaz`, `arac`, `arac_riskli`, `yonetim`. Örneğin bir yedek
   tarayıcıya yalnızca `sohbet` verilebilir.
3. **İptal:** `cihazlar` komutu cihazları listeler, `cihaz iptal 2` anında keser.
4. **İkinci doğrulama (TOTP):** Risk 3 araçlar, OLS-5 onayı, yeni cihaz eşleştirme ve
   kapsam yükseltme için. Standart kütüphaneyle (`hmac` + `hashlib`) uygulanır,
   herhangi bir doğrulayıcı uygulamayla uyumludur.
5. **Parola** yalnızca yerel web girişinde kalır: `hashlib.scrypt` ile özetlenir, varsayılan
   parola kaldırılır (ilk açılışta belirleme zorunlu), 5 hatalı denemede artan bekleme.

### Taşıma güvenliği
- **Önerilen:** Sunucu internete hiç açılmaz; cihazlar özel bir ağ (WireGuard veya Tailscale)
  üzerinden bağlanır. Saldırı yüzeyi neredeyse sıfıra iner.
- **Alternatif:** Ters vekil sunucu (Caddy) ile otomatik HTTPS ve yalnızca 443 portu açık.
- Uygulama içi yerel sunucu zaten yalnızca `127.0.0.1` ve cihaza özgü rastgele parola kullanıyor
  (APK'da bugün çalışıyor).

### Tehdit modeli

| Tehdit | Önlem |
|---|---|
| Yabancı biri sunucuya erişir | Özel ağ, cihaz token'ı, hız sınırı, denetim kaydı |
| Telefon çalınır | `cihaz iptal`, token Keystore'da, riskli işlemlerde TOTP |
| Web sayfası veya araştırma metni BÖRÜ'ye talimat verir (prompt injection) | Anayasa 5: dış metin etiketli veri; risk ≥ 2 her zaman onaylı |
| Kendini geliştirme güvenliği zayıflatır | Yasak bölgeler, yalıtılmış test, onay + TOTP, otomatik geri alma |
| API anahtarı sızar | Anahtar yalnızca `.env` veya Keystore'da; günlük ve dışa aktarmada maskeli |
| Kontrolden çıkan otonom döngü | Bütçe, kota, DUR bayrağı, watchdog |

**Sesle tanıma bir güvenlik önlemi değildir:** Ses taklit edilebilir. Kimlik cihaz ve token
ile doğrulanır.

---

## 11. 🌐 Özel sunucu ve senkron

### Yerleşim

```
          ┌──────────── Özel ağ (WireGuard / Tailscale) ────────────┐
          │                                                          │
   ┌──────┴──────┐        ┌───────────────────────────┐       ┌──────┴──────┐
   │  Telefon    │◄──────►│  BÖRÜ Sunucu (VPS/ev PC)  │◄─────►│  Bilgisayar │
   │  APK        │ senkron│  çekirdek + hafıza (ana)  │       │  web / CLI  │
   │  yerel      │        │  ajan + OLS-6 + yerel LLM │       └─────────────┘
   │  çekirdek   │        │  Caddy · Docker · yedek   │
   └─────────────┘        └───────────────────────────┘
```

- **Sunucu:** Mevcut Docker imajı + gunicorn + (isteğe bağlı) Caddy. Uzun görevler
  (araştırma, gece bakımı, OLS-5 denemeleri, yerel büyük model) burada çalışır.
- **Telefon:** Bugünkü APK gibi kendi çekirdeğiyle internetsiz çalışır. Sunucuya
  erişebildiğinde **senkron** yapar. Ağır işleri (ajan, büyük model) sunucuya devreder.

### API
- `POST /v1/mesaj` (cevap) ve `GET /v1/mesaj/akis` (SSE, kelime kelime akış)
- `GET/POST /v1/hafiza`, `/v1/oneriler`, `/v1/bulgular`, `/v1/cihazlar`
- `GET /v1/saglik`
- Her istek `Authorization: Bearer <cihaz-token>` ile; sürüm öneki `/v1` ile geriye uyumluluk.

### Senkron
Hafıza zaten olay günlüğü tutuyor (`memory_events`). Senkron bunun üstüne kurulur:
- Her olayın genel bir kimliği (UUID) ve kaynak cihazı olur.
- Cihazlar son senkron noktasından sonraki olayları değiş tokuş eder.
- Çakışmada **kullanıcı kaynaklı kayıt kazanır**, ikisi de kullanıcıdansa son güncelleme
  kazanır ve kaybeden sürüm çelişki kuyruğuna düşer (§5).
- `gizli` kayıtlar cihazdan çıkmaz.

---

## 12. 🎙️ Sesli iletişim

| Bileşen | Telefon (APK) | Sunucu / bilgisayar |
|---|---|---|
| Konuşmayı metne çevirme | Android `SpeechRecognizer` (destekleniyorsa internetsiz Türkçe) | Whisper (isteğe bağlı) |
| Metni sese çevirme | Android `TextToSpeech` (tr-TR) | Piper (isteğe bağlı, yerel) |
| Uyandırma kelimesi ("Börü") | Faz 2: cihaz içi küçük model, yalnızca uygulama açıkken | openWakeWord |

**Akış:** Önce bas-konuş, sonra sürekli konuşma modu, en son uyandırma kelimesi.
Uyandırma kelimesi pil ve gizlilik açısından en pahalı adım olduğu için en sona kalır.

**Sesli komutlar** aynı çekirdekten geçer; ayrı bir komut sistemi yoktur. Fark yanıt
biçimindedir: sesli yanıtlar kısa tutulur, uzun yanıt ekrana yazılır ve "devamı ekranda"
denir. Risk ≥ 2 komutlar sesle başlatılabilir ama **onay ekranda dokunarak** verilir.

**Android köprüsü:** Bugünkü `BoruAndroid` JavaScript arayüzü (🎤 için kullanılıyor)
`konus(metin)`, `bildirim(...)`, `uygulamaAc(...)` ile genişler. Bunlar §6'daki risk 2
araçlarının telefondaki karşılığıdır.

---

## 13. 🚀 Yerel dil modeli

**Hedef:** Sıfırdan dil modeli eğitmek değil (bu milyonlarca dolarlık işlem gücü ister).
Hedef, **açık bir modeli BÖRÜ'nün motoru yapmak** ve zamanla **BÖRÜ'nün kendi verisiyle
ince ayarlamak**.

| Ortam | Çalıştırma | Aday boyut | Not |
|---|---|---|---|
| Telefon | llama.cpp (Android JNI veya Termux `llama-server`) | 1–3 milyar parametre, Q4 | Cihazda ölçülerek seçilir |
| Sunucu (CPU) | `llama-server` | 3–8 milyar parametre, Q4 | |
| Sunucu (GPU) | `llama-server` / vLLM | 7–14 milyar parametre | İsteğe bağlı |
| Gömme modeli | Küçük çok dilli model | ~100 milyon parametre | §5 anlamsal arama için |

Aday aileler (Qwen, Gemma, Llama vb.) **Türkçe altın set üzerinde ölçülerek** seçilir;
listedeki boyutlar başlangıç tahminidir.

- `llama-server` OpenAI uyumlu bir uç nokta sunar. Bugünkü `cloud.py` istemcisi yalnızca
  adres değiştirilerek `YerelModel` olur (§4).
- **Kalite kapısı:** Bir model ancak `boru-eval` doğruluğu mevcut motordan düşük değilse ve
  gecikme sınırı aşılmıyorsa varsayılan yapılır.
- **İnce ayar (LoRA):** Veri kaynağı 👍 alan cevaplar, `yanlış:` düzeltmeleri ve onaylı
  bilgiler. `gizli` kayıtlar hariç tutulur. Sunucuda (GPU) yapılır; çıkan adaptör
  `boru-eval` kapısından geçmeden kullanılmaz.

---

## 14. Gözlemlenebilirlik

- **Olay günlüğü** (mevcut): mesaj, hafıza olayları, geri bildirim.
- **Karar izi:** her mesaj için adaylar ve puanlar (§4).
- **Denetim kaydı:** araç çağrıları, onaylar, cihaz işlemleri. Yalnızca ekleme yapılır.
- **Metrikler:** yanıt süresi (p50/p95), motor dağılımı, 👍/👎 oranı, hata sayısı, bulut maliyeti.
- **`durum` komutu:** sürüm, aktif motorlar, model, hafıza boyutu, bekleyen onaylar, son eval
  skoru, DUR bayrağı.
- **Gizlilik:** günlüklerde sırlar ve `gizli` hafıza maskelenir.

---

## 15. Paket yapısı

Mevcut dosyalar yerinde kalır. Yeni paketler aşamaları başladığında açılır.

```
server/ai/
├── anayasa.py            # YENİ · değişmez kurallar (OLS-5 dokunamaz)
├── core/                 # MEVCUT çekirdek (boru_brain, memory_sqlite, neural, cloud...)
├── boru/                 # MEVCUT (cli, personality, router, learning)
├── interfaces/           # MEVCUT (web, cli) + api_v1.py (REST + SSE)
├── karar/                # YENİ · Algi, Aday, Motor, Yönlendirici, karar izi
├── dil/                  # YENİ · DilModeli: groq, yerel (llama.cpp), yok
├── hafiza/               # YENİ · epizodik, hibrit arama, bakım, gizlilik
├── ajan/                 # YENİ · kayit, politika, dongu, araclar/
├── guvenlik/             # YENİ · eslestirme, token, kapsam, totp, denetim
├── altyapi/              # YENİ · görev kuyruğu, zamanlayıcı, DUR bayrağı, sırlar
├── ols/
│   ├── arastirma/        # MEVCUT (OLS-2) + kaynak eklentileri, otonom boşluk bulma
│   ├── degerlendirme/    # MEVCUT (OLS-4)
│   ├── deneyim/          # OLS-3 analiz/dışa aktarım (veri bugün memory.db'de)
│   ├── gelisim/          # YENİ · OLS-5
│   └── otonom/           # YENİ · OLS-6 (servis, watchdog)
└── tests/                # her aşamanın testleri
android/                  # MEVCUT APK; köprü genişler (TTS, bildirim, eşleştirme)
deploy/                   # YENİ · sunucu: docker-compose, Caddyfile, WireGuard notları
```

---

## 16. Yol haritası

Her faz bir küçük sürümdür. Bir faz ancak **tüm testler + `boru-eval` gerilemesiz +
"bitti ölçütü"** sağlanınca kapanır.

| Faz | Sürüm | Kapsam | Bitti ölçütü |
|---|---|---|---|
| **0 · Temel** | 0.10.x | `flask_httpauth` bağımlılığı, varsayılan parolanın kaldırılması, `.bak` dosyalarının temizlenmesi, kök dizindeki dağınık test dosyalarının taşınması | Temiz kurulumda `boru-web` açılır; varsayılan parola yok |
| **1 · 🔐 Güvenlik** | 0.11 | `anayasa.py`, cihaz eşleştirme, token, kapsamlar, TOTP, denetim kaydı, APK'da eşleştirme | Token'sız istek 401; iptal edilen cihaz anında düşer; TOTP testleri |
| **2 · 🧠 Karar çekirdeği** | 0.12 | `karar/`, motor sarmalayıcıları, öğrenen ağırlıklar, `neden` komutu, `dil/` soyutlaması | `adın ne` xfail'i geçer; her cevabın izi var; eval ≥ önceki |
| **3 · 🤖 Ajan** | 0.13 | Araç kaydı, risk politikası, döngü, ilk araç seti, onay akışı | Risk 2 onaysız çalışmaz (test); bütçe aşımı güvenle durur; DUR her adımda çalışır |
| **4 · 💾 Hafıza 2.0** | 0.14 | Şema v3, FTS5 hibrit arama, gizlilik etiketi, epizodik özet, bakım görevi | `gizli` kayıt buluta gitmez (test); arama doğruluğu altın sette artar |
| **5 · 🎙️ Ses** | 0.15 | Android TTS, sürekli konuşma modu, köprü (bildirim, uygulama aç) | Sesle sor, sesle cevap; risk 2 komutta ekran onayı |
| **6 · 🔧 OLS-5** | 0.16 | `ols/gelisim/`, git worktree denemesi, öneri ekranı, otomatik geri alma | Kırık yama asla uygulanmaz; yasak bölge yaması reddedilir; geri alma testi |
| **7 · 🌐 Sunucu** | 0.17 | `api_v1`, SSE, `deploy/`, senkron, telefonun sunucuya bağlanması | İki cihaz arasında senkron; özel ağ kurulum rehberi; günlük yedek |
| **8 · 📚 OLS-6 Otonom** | 0.18 | Görev kuyruğu, zamanlayıcı, otonom araştırma, gece bakımı, watchdog | 72 saat kesintisiz çalışma; çökünce kalkar; DUR anında durdurur |
| **9 · 🚀 Yerel model** | 0.19 | `YerelModel`, telefonda ve sunucuda ölçüm, gömme modeli, model seçimi | Yerel model eval kapısını geçer; internetsiz serbest sohbet |
| **1.0** | 1.0 | Belgeler, güvenlik gözden geçirmesi, kararlılık | Bütün "bitti" ölçütleri + 2 hafta günlük kullanım |

**Bağımlılıklar:**

```
0 ─► 1 ─► 2 ─┬─► 3 ─┬─► 6 ─► 8
             │      └─► 5
             ├─► 4 ──────────► 8
             └─► 9 (dil/ soyutlaması hazır olunca paralel başlayabilir)
1 ─► 7 ─► 8
```

- Güvenlik (1), sunucu (7), ajan (3) ve kendini geliştirmeden (6) önce gelir.
- Ses (5) Android tarafında büyük ölçüde bağımsızdır; erken başlatılabilir.
- Yerel model (9), `dil/` soyutlaması (2) hazır olunca paralel denenebilir.

---

## 17. Riskler ve açık sorular

| Risk | Etki | Önlem |
|---|---|---|
| Telefonda yerel model yavaş veya fazla bellek kullanır | 🚀 gecikir | Cihazda ölçüm; küçük model + sunucuya devretme |
| Chaquopy'de SQLite FTS5 bulunmaz | Hibrit arama telefonda zayıflar | Mevcut eşleştirmeye geri dönüş; sunucuda FTS5 |
| Kendini geliştirme anlamsız veya zararlı yamalar üretir | Zaman kaybı, risk | Boyut sınırı, yalıtılmış test, yasak bölgeler, onay |
| Otonom araştırmada kaynak kalitesi düşük | Yanlış bilgi hafızaya girer | Çapraz doğrulama, onay kuyruğu, güven ve karantina |
| Tek geliştirici, geniş kapsam | Yarım kalan özellikler | Her faz küçük, test edilebilir ve tek başına değerli |
| Bulut maliyeti | Fatura | Günlük bütçe, önce yerel politika, maliyet metriği |

**Açık sorular (sahibin kararı):**
1. Sunucu nerede çalışacak: kiralık VPS mi, evdeki bir bilgisayar mı?
2. Özel ağ (WireGuard/Tailscale) mı, internete açık HTTPS mi?
3. İkinci doğrulama: TOTP uygulaması mı, telefonda parmak izi onayı mı (ikisi birden olabilir)?
4. Otonom araştırma için web arama API'si kullanılacak mı (çoğu ücretli veya kotalı)?
5. İnce ayar için GPU erişimi var mı (kiralık GPU saatlik kullanılabilir)?
