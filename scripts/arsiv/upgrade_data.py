"""BÖRÜ V4 - Tek komutla veri artırımı + eğitim + test.

Kullanım:
    python -m server.ai.training.upgrade_data
"""

import json

from server.ai.core.intent import IntentClassifier, load_training_data

INTENTS_PATH = "server/ai/training/intents.json"

# Tüm sınıflar için maksimum varyasyonlar
NEW_DATA = {
    "selam": [
        "merhaba", "selam", "selamlar", "slm", "mrb", "hey", "hi",
        "merhaba börü", "selam börü", "selamlar börü", "hey börü",
        "günaydın", "iyi günler", "iyi akşamlar", "iyi geceler",
        "günaydın börü", "iyi günler börü", "iyi akşamlar börü",
        "naber", "ne haber", "nasılsın", "nasıl gidiyor",
        "merhaba nasılsın", "selam naber", "hey selam",
        "selam dostum", "merhaba dostum", "merhabalar", "meraba",
        "hoş geldin", "hoş bulduk", "selamün aleyküm",
        "selam canım", "günaydınlar", "merhaba canım",
        "hey dostum", "selam arkadaş", "merhaba arkadaş",
        "selamlar efendim", "merhaba efendim", "hoş geldiniz",
    ],
    "kimlik": [
        "sen kimsin", "kimsin", "adın ne", "ismin ne",
        "adın nedir", "ismin nedir", "senin ismin ne",
        "adınız ne", "isminiz ne", "sen nesin",
        "börü kim", "börü nedir", "kendini tanıt",
        "kim tarafından yapıldın", "seni kim yaptı",
        "ne işe yararsın", "yapay zeka mısın", "robot musun",
        "insan mısın", "nesin sen", "kendinden bahset",
        "sen kimsin börü", "kimsin sen börü", "adın ne senin",
        "senin adın ne", "ismin ne senin", "börü sen kimsin",
        "börü nesin", "sen kimsin ya", "kendini anlat",
        "bana kendini tanıt", "kimsiniz", "siz kimsiniz",
        "adınız nedir", "isminiz nedir", "hangi yapay zekasın",
        "hangi botsun", "yapay zeka mısın sen", "robot musun sen",
    ],
    "cikis": [
        "çık", "çıkış", "exit", "quit", "kapat", "bitir", "q",
        "görüşürüz", "hoşça kal", "bay bay", "kendine iyi bak",
        "ben gidiyorum", "çıkıyorum", "sonra görüşürüz",
        "güle güle", "iyi geceler", "çıkış yap", "ben kaçtım",
        "hadi bye", "görüşmek üzere", "kapat artık", "bitir artık",
        "çıkabilir miyim", "artık gideyim", "hoşçakal", "baybay",
        "görüşürüz sonra", "ben çıktım", "hadi görüşürüz",
        "kendine dikkat et", "hoşça kalın", "güle güle görüşürüz",
        "artık kapat", "sistemden çık", "uygulamayı kapat",
        "sohbeti bitir", "konuşmayı bitir", "artık yeter çıkayım",
        "ben gidiyorum görüşürüz", "hadi hoşça kal",
    ],
    "saat": [
        "saat kaç", "saat kaç oldu", "şu an saat kaç",
        "saati söyler misin", "saat kaçta", "saati göster",
        "şimdi saat kaç", "saat bilgisi ver", "saat ne",
        "zaman ne", "şu an saat", "saat kaçtır",
        "saat kaç şu anda", "kaç saat oldu", "zamanı söyle",
        "saat durumu", "saat göstergesi", "saat kaç lütfen",
        "şu saat kaç", "şimdi saat", "saat kaç acaba",
        "saati öğrenebilir miyim", "saat kaç oldu acaba",
        "şu anki saat", "güncel saat", "saat bilgisi",
        "saat kaç göster", "kaç oldu saat", "zaman kaç",
        "saat kaç söyle", "saat kaç bakalım", "saati söyle",
        "şimdi kaç", "saat kaçtır acaba", "zaman ne durumda",
    ],
    "tarih": [
        "bugün ne", "bugün hangi gün", "tarih ne",
        "bugünün tarihi ne", "hangi gündeyiz", "bugün ayın kaçı",
        "ayın kaçı", "yıl kaç", "bugün günlerden ne",
        "tarihi söyle", "bugün ne günü", "hangi aydayız",
        "şu an hangi tarih", "takvim ne diyor",
        "bugün günlerden ne", "bugün tarih ne", "tarih kaç",
        "günlerden ne", "ayın kaçı bugün", "yıl kaç oldu",
        "bugün ayın kaçı acaba", "hangi gün bugün", "ne tarih",
        "şu anki tarih", "güncel tarih", "tarih bilgisi",
        "bugünün tarihi", "tarihi göster",
        "hangi yıldayız", "hangi aymış", "bugün ayın kaçıymış",
    ],
    "hava": [
        "hava nasıl", "hava durumu", "bugün hava nasıl",
        "hava kaç derece", "sıcaklık kaç", "yağmur yağacak mı",
        "hava tahmini", "hava raporu", "dışarısı nasıl",
        "şemsiye almalı mıyım", "hava soğuk mu", "hava sıcak mı",
        "dışarı çıkabilir miyim", "hava nasıl gidiyor",
        "ankara hava nasıl", "istanbul hava nasıl", "izmir hava nasıl",
        "hava durumu ne", "hava durumu göster", "hava bilgisi",
        "bugün hava nasıl olacak", "yarın hava nasıl",
        "hava tahmini ne", "hava nasıl acaba",
        "dışarısı soğuk mu", "dışarısı sıcak mı",
        "hava durumu nasıl", "hava kaç derece acaba",
        "sıcaklık ne", "hava durumu bilgisi",
        "hava nasıl bugün", "yağmur var mı",
        "hava raporu göster", "şu an hava nasıl",
        "hava ne durumda", "konyada hava nasıl",
        "bursa hava nasıl", "antalya hava nasıl",
    ],
    "yardim": [
        "yardım", "yardım et", "ne yapabilirsin",
        "neler yapabiliyorsun", "komutlar neler",
        "yardım menüsü", "özelliklerin neler",
        "neler biliyorsun", "hangi komutlar var",
        "nasıl kullanılır", "yeteneklerin neler",
        "nasıl çalışıyorsun", "kullanım kılavuzu",
        "bana yardım et", "yardım lazım", "destek olur musun",
        "ne yapabilirim", "komut listesi", "komutları göster",
        "yardım eder misin", "bana yardım eder misin",
        "yardıma ihtiyacım var", "ne yapabilirsin ki",
        "özelliklerini göster", "yeteneklerini göster",
        "komutları listele", "nasıl kullanabilirim",
        "yardım menüsünü göster", "bana yol göster",
        "ne işe yararsın", "komutların neler",
        "yardım bilgisi", "kullanım bilgisi",
        "nasıl çalışırsın", "özellikler neler",
    ],
    "hafiza_sayisi": [
        "hafıza sayısı", "kaç bilgi biliyorsun",
        "hafızanda ne var", "kaç kayıt var",
        "hafıza durumu", "ne kadar bilgi var",
        "kaç şey biliyorsun", "hafıza boyutu", "kaç öğe var",
        "ne kadar şey öğrendin", "hafızanda kaç şey var",
        "bilgi sayısı", "kaç tane kayıt var",
        "hafıza doluluk", "ne kadar veri var",
        "kaç bilgi kaydettin", "hafıza sayısı ne",
        "hafızamda kaç kayıt var", "kaç bilgi var",
        "hafıza durumu ne", "hafızanda kaç bilgi var",
        "kaç şey öğrendin", "hafıza bilgisi", "hafıza raporu",
        "kaç kayıt biliyorsun", "hafızanda ne kadar bilgi var",
        "bilgi sayısı kaç", "kayıt sayısı",
        "hafıza istatistiği", "kaç tane bilgi var",
    ],
    "gecmis": [
        "ne konuştuk", "önceki konuşmalar", "sohbet geçmişi",
        "daha önce ne dedin", "hatırlıyor musun",
        "geçmişi göster", "ne konuşmuştuk", "son mesajlar",
        "konuşma geçmişi", "biraz önce ne dedim",
        "ne söylemiştim", "önceki mesajlar",
        "geçmiş konuşmalar", "ne konuştuk hatırlıyor musun",
        "sohbeti özetle", "ne konuştuk acaba",
        "geçmişi gösterir misin", "konuşma geçmişini göster",
        "önceki konuşmaları göster", "ne konuşmuştuk acaba",
        "son konuşmalar ne", "hatırlıyor musun ne konuştuk",
        "geçmiş mesajlar", "konuşma geçmişi ne",
        "sohbeti hatırlıyor musun", "daha önce ne konuştuk",
        "önceki sohbetler", "geçmiş sohbetler",
        "ne konuştuğumuzu hatırlıyor musun",
        "son sohbetimiz neydi", "biraz önce ne konuşuyorduk",
        "geçmişi hatırla", "sohbet geçmişini göster",
    ],
    "arac_calistir": [
        "araba çalıştır", "motoru çalıştır", "aracı başlat",
        "araba çalışsın", "motoru başlat", "aracı çalıştır",
        "araba hazırla", "kontak aç", "aracı hazırla", "motoru aç",
        "araba başlat", "çalıştır arabayı", "motoru ateşle",
        "motoru devreye al", "araba çalıştır lütfen",
        "motoru başlat lütfen", "kontak aç lütfen",
        "araba hazır olsun", "aracı başlat lütfen",
        "motor çalışsın", "araba çalışsın artık",
        "kontak açalım", "motoru çalıştıralım",
        "araba çalıştırır mısın", "aracı çalıştır lütfen",
        "motoru başlatır mısın", "araba başlasın",
        "kontak aç artık", "motoru çalıştır artık",
        "araba çalıştır artık",
    ],
    "arac_durdur": [
        "araba durdur", "aracı durdur", "araba dursun",
        "motoru durdur", "kontak kapat", "aracı kapat",
        "arabayı kapat", "araba kapansın", "motoru kapa",
        "motoru kapat", "motoru kapatır mısın",
        "motoru kapat lütfen", "arabayı durdur", "durdur",
        "kapat", "araba çalışmasın", "motoru kapat artık",
        "aracı durdur lütfen", "arabayı kapat artık",
        "motoru durdur lütfen", "kontak kapat lütfen",
        "motor kapansın", "araba dursun artık",
        "aracı kapat lütfen", "kontak kapatır mısın",
        "arabayı durdur lütfen", "motoru kapat artık lütfen",
        "araba artık çalışmasın", "motoru durdur artık",
    ],
    "arac_hizlan": [
        "ilerle", "gaza bas", "hızlan", "araba ilerle",
        "sür", "arabayı sür", "git", "gaz ver", "hızlan araba",
        "yola çık", "arabayı hareket ettir", "gaza basalım",
        "ilerle araba", "hızlan biraz", "daha hızlı",
        "araba git", "aracı sür", "yola devam",
        "gaza bas arabayı", "hızlan gidelim", "hareket et",
        "araba hareket et", "hızlan artık", "gaz ver biraz",
        "araba ilerlesin", "yola çıkalım", "sürmeye başla",
        "aracı hareket ettir", "gaza bas artık",
        "hızlan gidelim", "ilerle artık", "gaza basalım artık",
        "araba ilerlesin artık", "daha hızlı git",
        "hızlan lütfen", "gaza bas lütfen", "ilerle lütfen",
        "yola çıkalım artık",
    ],
    "arac_fren": [
        "fren yap", "yavaşla", "araba yavaşlasın",
        "fren bas", "yavaşla biraz", "hızı düşür",
        "fren yapalım", "yavaş git", "yavaşla araba",
        "fren yap lütfen", "hızını azalt", "yavaşla artık",
        "frenle", "yavaşla dostum", "hız düşür", "yavaşlat",
        "biraz yavaşla", "çok hızlı gidiyorum yavaşla",
        "yavaşlamam lazım", "yavaşla lütfen", "fren bas lütfen",
        "hızı düşür lütfen", "yavaş git lütfen",
        "araba yavaşlasın lütfen", "hızını azalt lütfen",
        "fren yapalım artık", "yavaşla artık lütfen",
        "hız düşür lütfen", "yavaşlat lütfen",
        "biraz yavaşla lütfen", "fren yap artık",
        "yavaşla canım", "hızı azalt lütfen",
    ],
    "arac_don": [
        "sağa dön", "sola dön", "sağa kır", "sola kır",
        "sağa dönelim", "sola dönelim", "sağ yap", "sol yap",
        "direksiyonu sağa kır", "direksiyonu sola kır",
        "sağa çevir", "sola çevir", "sağa dön lütfen",
        "sola dön lütfen", "araba sağa dönsün",
        "araba sola dönsün", "sağa dönüyorum",
        "sola dönüyorum", "sağ tarafa dön", "sol tarafa dön",
        "sağa dönelim mi", "sola dönelim mi", "sağa bak",
        "sola bak", "sağa dön artık", "sola dön artık",
        "sağa dönelim artık", "sola dönelim artık",
        "sağa kır lütfen", "sola kır lütfen",
        "sağa çevir lütfen", "sola çevir lütfen",
        "sağa dön canım", "sola dön canım",
        "sağ tarafa kır", "sol tarafa kır",
    ],
    "arac_durum": [
        "araba durumu", "araç durumu", "hız kaç",
        "ne kadar hızlıyım", "araba ne durumda",
        "motor durumu", "araç ne durumda", "hızım ne",
        "neredeyim arabada", "vites kaç", "arabanın durumu",
        "durum raporu", "araba ne halde", "araç raporu",
        "aracın durumu", "araba bilgisi",
        "motor çalışıyor mu", "hızım kaç", "hız ne kadar",
        "kaç km", "kaç km/s", "hız göstergesi",
        "ne kadar hızlı", "hız durumu", "araba ne yapıyor",
        "hız göstergesi ne", "vites kaçta",
        "araba bilgisi ver", "durum nedir",
        "aracın durumu ne", "motor durumu ne",
        "hız ne alemde", "araba raporu", "şu an hızım",
        "vites durumu", "motor ne durumda",
        "aracın raporu", "hız raporu", "araba kontrol",
        "durum raporu ver", "araba durumu nedir",
        "hızım ne kadar", "kaç km hızla gidiyorum",
        "vites ne", "motor durumu nasıl", "hız durumu ne",
        "araba bilgisi verir misin", "vites kaçtır",
    ],
    "cihaz_pil": [
        "pil ne kadar", "pil durumu", "şarj ne kadar",
        "batarya ne kadar", "pil seviyesi", "şarj durumu",
        "batarya durumu", "pil kaç", "şarj kaç",
        "pil bilgisi", "batarya bilgisi", "pil yüzdesi",
        "şarj yüzdesi", "batarya yüzdesi", "pil ne durumda",
        "şarj ne durumda", "batarya ne durumda",
        "pil seviyesi ne", "şarj seviyesi", "batarya seviyesi",
        "pil doluluk", "şarj doluluk", "batarya doluluk",
        "pil ne kadar dolu", "şarj ne kadar dolu",
        "batarya ne kadar dolu", "pil durumu ne",
        "şarj durumu ne", "batarya durumu ne",
        "pil kaç yüzde", "şarj kaç yüzde",
        "pil göstergesi", "batarya göstergesi",
        "şarj göstergesi", "pil kontrol",
    ],
    "cihaz_wifi": [
        "wifi bilgisi", "wifi durumu", "hangi wifi",
        "wifi bağlı mı", "internet var mı", "ip adresim ne",
        "wifi adı ne", "bağlı olduğum ağ", "wifi göster",
        "ağ bilgisi", "wifi durumu ne", "hangi ağdayım",
        "bağlı olduğum wifi", "internet bağlantısı var mı",
        "wifi bilgisi ver", "ip adresim kaç",
        "ağ durumu", "bağlı ağ bilgisi", "wifi kontrol",
        "hangi wifi ağındayım", "hangi ağa bağlıyım",
        "hangi wifi'deyim", "hangi ağdayım ben",
        "hangi ağa bağlı", "hangi wifi bağlı", "hangi ağ",
        "bağlı olduğum ağ hangisi", "wifi ağı ne",
        "ağ adı ne", "wifi bağlantı durumu",
        "wifi sinyal durumu", "ağ bağlantısı",
        "ip adresi ne", "ip adresim nedir", "wifi ağ adı",
    ],
    "cihaz_konum": [
        "neredeyim", "konumum ne", "konumumu göster",
        "nerede olduğumu söyle", "bulunduğum yer",
        "konum bilgisi", "gps açık mı",
        "haritada neredeyim", "konumum nerede",
        "neredeyim ben", "bulunduğum yer neresi",
        "konum bilgisi ver", "gps durumu",
        "konumumu söyle", "şu an neredeyim",
        "konum ne", "konumum nerede", "neredeyim acaba",
        "konum bilgisi verir misin", "gps durumu ne",
        "konumum nedir", "şu anki konumum",
        "güncel konumum", "bulunduğum konum",
        "konum raporu", "konum göstergesi",
        "nerede olduğumu söyler misin", "konumumu paylaş",
        "konum ne alemde",
    ],
    "cihaz_ses": [
        "sesi aç", "sesi kıs", "ses seviyesi", "sesi ayarla",
        "sesi yükselt", "sesi azalt", "ses kaç", "ses durumu",
        "sesi kapat", "ses seviyesini artır",
        "ses seviyesini azalt", "sesi sonuna kadar aç",
        "sesi yarıya indir", "sesi 5 yap", "sesi 10 yap",
        "ses seviyesi 8 olsun", "sesi aç lütfen",
        "sesi kıs lütfen", "sesi yükselt lütfen",
        "sesi azalt lütfen", "ses seviyesi ne",
        "ses ne durumda", "sesi fulle", "sesi sıfırla",
        "sesi kapat lütfen", "sesi açabilir misin",
        "sesi kısabilir misin", "sesi yükseltir misin",
        "sesi azaltır mısın", "ses seviyesi kaç",
        "ses durumu ne", "ses seviyesi nedir",
        "sesi ayarlar mısın", "sesi değiştir",
        "ses göstergesi", "ses seviyesi göster",
        "sesi maksimum yap", "sesi minimum yap",
    ],
    "cihaz_fener": [
        "feneri aç", "feneri kapat", "fener yak", "flaş aç",
        "flaş kapat", "ışık aç", "ışık kapat", "fener durumu",
        "feneri aç lütfen", "feneri kapat lütfen",
        "fener yakar mısın", "feneri kapatır mısın",
        "ışığı aç", "ışığı kapat", "ışık yak", "ışığı yak",
        "flaşı aç", "flaşı kapat", "flaş yak",
        "fener aç", "fener kapat", "feneri açabilir misin",
        "feneri kapatabilir misin", "ışığı açar mısın",
        "ışığı kapatır mısın", "feneri yak", "feneri söndür",
        "ışığı aç lütfen", "ışığı kapat lütfen",
        "fener ne durumda", "fener açık mı",
        "flaş açık mı", "el fenerini aç",
        "el fenerini kapat", "feneri aç artık",
        "feneri kapat artık",
    ],
    "cihaz_titresim": [
        "titreşim ver", "titre", "titreşim", "telefonu titret",
        "kısa titreşim", "uzun titreşim",
        "titreşim verir misin", "telefonu titretir misin",
        "kısa titreşim ver", "uzun titreşim ver",
        "titreşim çalıştır", "titreşim başlat", "titreşim yap",
        "telefon titresin", "cihaz titresin",
        "kısa titret", "uzun titret", "titreşim ver lütfen",
        "telefonu titret lütfen", "titreşim modu",
        "titreşim aç", "titreşim kapat", "titreşim testi",
        "titreşim test et", "telefonu titretir misin lütfen",
        "titreşim verir misin lütfen",
        "kısa titreşim verir misin",
        "uzun titreşim verir misin", "titreşim çalışır mı",
    ],
    "cihaz_bildirim": [
        "bildirim gönder", "bildirim at", "notifikasyon gönder",
        "uyarı gönder", "mesaj gönder bildirim",
        "bildirim gönderir misin", "bildirim atar mısın",
        "bildirim yolla", "bildirim gönder lütfen",
        "bildirim at lütfen", "uyarı gönder lütfen",
        "notifikasyon at", "bildirim çal", "bildirim çal lütfen",
        "bildirim sesi çal", "bildirim göster",
        "bildirim oluştur", "bildirim yarat",
        "bildirim test et", "bildirim testi",
        "uyarı çal", "uyarı ver", "uyarı göster",
        "bildirim gelmiş gibi yap", "sahte bildirim gönder",
        "test bildirimi gönder",
    ],
    "diger": [
        "python kodu yaz", "şiir yaz", "hikaye anlat",
        "şaka yap", "matematik problemi çöz",
        "ingilizce öğret", "felsefe yap",
        "bana bir şey söyle", "ilginç bir şey anlat",
        "hayat nasıl gidiyor", "moralim bozuk",
        "bugün canım sıkılıyor", "sıkıldım",
        "ne yapmalıyım", "bana tavsiye ver",
        "bir fıkra anlat", "bana hikaye anlat",
        "şarkı sözü yaz", "mektup yaz",
        "ödevime yardım et", "bir sorum var",
        "bir şey soracağım", "yardımcı olur musun",
        "bir konuda fikrini söyle",
        "hayat hakkında ne düşünüyorsun",
        "bana ilham ver", "motivasyon sözü söyle",
        "bir alıntı yap", "şiir oku",
        "tarihi bir olay anlat", "bilim hakkında konuşalım",
        "sanat hakkında ne düşünüyorsun", "müzik öner",
        "film öner", "kitap öner", "yemek tarifi ver",
        "bir bulmaca sor", "bilmece sor", "oyun oynayalım",
        "sohbet edelim", "muhabbet edelim", "biraz konuşalım",
        "nasılsın", "naber", "ne haber",
        "sohbet eder misin", "muhabbet eder misin",
        "konuşalım mı", "biraz sohbet edelim",
        "hadi sohbet edelim",
    ],
}


def add_data():
    """Tüm sınıflara yeni verileri ekler (tekrarsız)."""
    with open(INTENTS_PATH, encoding="utf-8") as f:
        d = json.load(f)
    added_total = 0
    for label, examples in NEW_DATA.items():
        existing = set(d.get(label, []))
        added = [ex for ex in examples if ex not in existing]
        d[label] = d.get(label, []) + added
        added_total += len(added)
        print(f"  {label:18} +{len(added):2} → {len(d[label]):3} örnek")
    with open(INTENTS_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print(f"\n✅ {added_total} yeni örnek eklendi. Toplam: {sum(len(v) for v in d.values())} örnek")
    return d


def train():
    """Modeli yeniden eğitir."""
    data = load_training_data()
    clf, hist = IntentClassifier.train(
        data,
        epochs=300,
        lr=0.05,
        momentum=0.5,
        dropout=0.1,
        l2=1e-4,
    )
    clf.save()
    print(f"\n✅ Eğitim tamamlandı: loss {hist[0]:.3f} → {hist[-1]:.3f}")


def test():
    """Kapsamlı test."""
    m = IntentClassifier.load()
    tests = [
        ("merhaba", "selam"), ("selamlar", "selam"), ("günaydın", "selam"),
        ("sen kimsin", "kimlik"), ("adın ne", "kimlik"),
        ("çık", "cikis"), ("görüşürüz", "cikis"),
        ("saat kaç", "saat"), ("bugün hangi gün", "tarih"),
        ("hava nasıl", "hava"), ("yardım", "yardim"),
        ("hafıza sayısı", "hafiza_sayisi"), ("ne konuştuk", "gecmis"),
        ("araba çalıştır", "arac_calistir"), ("motoru kapat", "arac_durdur"),
        ("ilerle", "arac_hizlan"), ("yavaşla", "arac_fren"),
        ("sağa dön", "arac_don"), ("hız kaç", "arac_durum"),
        ("pil ne kadar", "cihaz_pil"), ("wifi bilgisi", "cihaz_wifi"),
        ("neredeyim", "cihaz_konum"), ("sesi aç", "cihaz_ses"),
        ("feneri aç", "cihaz_fener"), ("titreşim ver", "cihaz_titresim"),
        ("bildirim gönder", "cihaz_bildirim"), ("şiir yaz", "diger"),
    ]
    passed = 0
    print("\n📊 Test sonuçları:")
    for t, expected in tests:
        intent, conf = m.predict(t)
        ok = intent == expected and conf >= 0.92
        if ok:
            passed += 1
        mark = "✅" if ok else ("⚠️" if intent == expected else "❌")
        print(f"  {mark} {t!r:25} -> {intent:18} conf={conf:.4f}")
    print(f"\n🎯 {passed}/{len(tests)} test geçti")
    return passed, len(tests)


if __name__ == "__main__":
    print("🐺 BÖRÜ V4 Geliştirme")
    print("=" * 50)
    print("\n📦 Veri ekleniyor...")
    add_data()
    print("\n🧠 Eğitim başlıyor...")
    train()
    print("\n🔍 Test ediliyor...")
    test()
    print("\n✅ Tüm işlemler tamamlandı!")
