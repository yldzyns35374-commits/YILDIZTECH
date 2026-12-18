"""BÖRÜ V3 - Niyet yönlendirici: sinir ağının bulduğu niyeti cevaba çevirir."""

import datetime
import re

from server.ai.core.intent import UNKNOWN, IntentClassifier
from server.ai.core.weather import get_weather

CONFIDENCE_THRESHOLD = 0.92

HELP_TEXT = (
    "Komutlar:\n - öğret: soru = cevap\n - hava durumu: [şehir] hava nasıl?\n"
    " - çeviri: 'hello' ne demek?\n - hafıza sayısı\n - saat kaç?\n - 5 + 3\n"
    " - ne konuştuk?\n - araştır: konu (sonra onayla / reddet)\n - öğren: konu (kaynakları karşılaştırır, doğrulananı kaydeder)\n - ara: soru (internette güncel arama, kaynaklı)\n - derin araştır: konu (alt sorulara bölüp arar, kaynaklı rapor)\n - test hazırla: konu (çoktan seçmeli test; 10 soruluk da yazabilirsin)\n - çiz: tarif (resim üretir)\n - değerlendir (kendini sına)\n - 👍 / 👎 (beğendim / beğenmedim) / yanlış: doğru cevap\n - unut: soru\n - hafıza özeti / hafıza ara: kelime / hafıza dışa aktar\n - görev: 5 * 7 hesapla ve not al (sonra onayla N / reddet N)\n - görevler / ekran: metin / dur\n - her sabah 8'de bana ... gönder (zamanlanmış görev) / zamanlanmış görevler\n - 📎 fotoğraf / video / belge (PDF) ekle (bulut anahtarıyla analiz)\n - videonun ilk 5 saniyesini kes, sesini kapat (BÖRÜ Video'da açılır)\n - kendini onar / neden çalışmıyorsun / öneriler / geri al N\n - düzelt: cümle = niyet\n - niyetler\n - yeniden eğit\n - mod: otomatik/yerel/bulut\n - benim adım ...\n - ton: samimi/resmi\n - kaydet (son bulut cevabı)\n - çık"
)

_SKIP_WORDS = {
    "da",
    "de",
    "ta",
    "te",
    "ne",
    "bugün",
    "yarın",
    "ki",
    "mi",
    "mı",
    "mu",
    "mü",
    "bu",
    "şu",
}


def extract_city(text: str, default: str = "İstanbul") -> str:
    """'ankara hava nasıl' -> 'ankara'. Şehir bulunamazsa varsayılanı döndürür."""
    words = re.sub(r"[^\w\s']", "", text).split()
    lowered = [w.lower() for w in words]
    if "hava" in lowered:
        for i in range(lowered.index("hava") - 1, -1, -1):
            if lowered[i] not in _SKIP_WORDS:
                return words[i]
    # "konyada hava" gibi olmayan cümlelerde: apostrof ekli kelimeyi dene (izmir'de)
    for w in words:
        if "'" in w and w.split("'")[0]:
            return w
    return default


def classify(clf: IntentClassifier | None, text: str) -> tuple[str, float]:
    if clf is None:
        return UNKNOWN, 0.0
    intent, conf = clf.predict(text)
    if intent == UNKNOWN or conf < CONFIDENCE_THRESHOLD:
        return UNKNOWN, conf
    return intent, conf


GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]  # fmt: skip


def respond(intent: str, text: str, memory_count: int, history: list) -> tuple[str, bool] | None:
    """(cevap, çıkılsın_mı) döndürür; niyet tanınmazsa None."""
    now = datetime.datetime.now()
    if intent == "selam":
        return "Merhaba! Ben BÖRÜ. Sana nasıl yardımcı olabilirim? 🐺", False
    if intent == "kimlik":
        return "Ben Yunex Teknoloji'nin yapay zeka asistanı BÖRÜ'yüm. Geliştiricim Yunex.", False
    if intent == "yardim":
        return HELP_TEXT, False
    if intent == "saat":
        return f"Şu an saat {now.strftime('%H:%M')}.", False
    if intent == "tarih":
        return f"Bugün {now.day} {AYLAR[now.month - 1]} {now.year}, {GUNLER[now.weekday()]}.", False
    if intent == "hafiza_sayisi":
        return f"Hafızamda {memory_count} adet bilgi var.", False
    if intent == "gecmis":
        if not history:
            return "Henüz konuşmadık.", False
        lines = "\n".join(f"  {k}: {v}" for k, v in history[-15:])
        return f"Son konuşmalar:\n{lines}", False
    if intent == "hava":
        return get_weather(extract_city(text)), False
    if intent == "cikis":
        return "Görüşürüz! 🐺", True
    return None
