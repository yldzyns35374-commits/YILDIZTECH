# BÖRÜ Mimarisi

## Karar akışı

Terminal ve web aynı beyni (`core/boru_brain.py`) kullanır. Her mesaj şu sırayla işlenir; ilk cevap veren kazanır.

```mermaid
flowchart TD
    M[Mesaj] --> C{1. Komut mu?<br/>öğret, düzelt, kaydet,<br/>mod, ton, ad, yeniden eğit}
    C -- evet --> R[Cevap]
    C -- hayır --> K{2. Kural mı?<br/>selam, saat, tarih,<br/>matematik, çeviri, hava}
    K -- evet --> R
    K -- hayır --> N{3. Sinir ağı<br/>güven ≥ 0.75?}
    N -- evet --> R
    N -- hayır --> H[4. Hafıza eşleştirme]
    H --> D{pick_engine}
    D -- yerel cevap var --> R
    D -- yok + internet + anahtar --> B[Claude API]
    B --> R
    D -- hiçbiri --> U[Bilmiyorum, öğret]
```

Kurallar bilerek sinir ağından **önce** gelir: deterministik komutlar (ör. `5 + 3`) hiçbir zaman olasılıksal bir tahmine bırakılmaz.

## Modüller

```
server/ai/
├── core/
│   ├── boru_brain.py   Ortak beyin: karar sırası, durum (geçmiş, mod, son bulut cevabı)
│   ├── neural.py       Sıfırdan MLP: seyrek giriş → tanh → softmax, SGD + geri yayılım
│   ├── intent.py       Metin → özellik (karakter 3-gram + 4 harf önek) → niyet; model kaydet/yükle
│   ├── matcher.py      Türkçe normalize + 3 katmanlı benzerlik (tam, kelime kümesi, birleşik skor)
│   ├── memory_sqlite.py  Kalıcı soru-cevap (bağlantılar her işlemde kapanır)
│   ├── hybrid.py       pick_engine(): yerel / bulut / yok kararı (saf fonksiyon)
│   ├── cloud.py        Claude API istemcisi (stdlib urllib, ek bağımlılık yok)
│   ├── weather.py      Open-Meteo; translator.py: çeviri; http.py: ortak JSON GET
│   └── config.py       Ortam değişkeni ayarları
├── boru/
│   ├── router.py       Niyet → cevap, şehir çıkarma, güven eşiği
│   ├── learning.py     Düzeltmeleri kaydet, hafıza sorularını 'diger' olarak ekle, yeniden eğit
│   ├── personality.py  Ton, kullanıcı adı, selam çeşitliliği, bulut karakter yönergesi
│   └── cli.py          Terminal kabuğu
├── interfaces/web.py   Flask kabuğu: /ask, /health, PWA; sınırlar ve hız sınırı
├── training/           intents.json (temel veri) + train.py
└── tests/
database/
├── memory/memory.db    Hafıza (kişisel, sürüme girmez)
├── model/intent_model.json   Eğitilmiş model (sürümde)
├── model/learned.json  Kullanıcı düzeltmeleri (kişisel)
└── profile.json        Ad ve ton (kişisel)
```

## Tasarım kararları

- **Saf Python sinir ağı.** Hedef "kendi sinir ağımız"; ayrıca Termux'ta numpy derlemesi gerektirmez. Giriş ikili ve seyrek olduğu için yalnızca aktif özelliklerin ağırlıkları işlenir: ~190 örnek ~2 saniyede eğitilir.
- **Karakter n-gram + önek özellikleri.** Türkçe sondan eklemelidir ("saatin", "saati", "saatte"); kelime tabanlı yaklaşım ekleri kaçırır, n-gram yakalar.
- **Güven eşiği (0.75) ve `diger` sınıfı.** Emin değilse sinir ağı pas geçer. Hafızaya öğretilen sorular yeniden eğitimde otomatik `diger` örneği olur; sinir ağı kullanıcının öğrettiği bilgiyi "yutmaz".
- **Yerel önce.** Hızlı, ücretsiz, çevrimdışı. Bulut yalnızca yerel cevap yokken (veya `mod: bulut` iken) çağrılır.
- **Bulut istemcisi stdlib.** Tek HTTP çağrısı için SDK bağımlılığı eklenmedi; hata durumunda zarifçe yerel moda düşer.
- **Ayrı profil dosyası.** Ad ve ton, hafıza sorularına karışmaz (eşleştirmeyi, "hafıza sayısı"nı ve buluta giden bağlamı kirletmez).
- **Güvenli varsayılanlar.** Web `127.0.0.1`'de açılır; girdi uzunluğu ve IP başına hız sınırı vardır.

## Test stratejisi

Ağ çağrıları (`urlopen`, `socket`, `get_weather`, `ask_cloud`) testlerde taklit edilir; testler çevrimdışı ve deterministiktir. Sinir ağı, görülmemiş cümlelerle (genelleme) sınanır. `filterwarnings = error::ResourceWarning` kaynak sızıntılarını hata yapar. Kapsam eşiği %90.
