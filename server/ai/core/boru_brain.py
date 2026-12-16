"""BÖRÜ - Ortak beyin. Terminal, web ve Termux aynı mantığı kullanır.

Karar sırası (ilk cevap veren kazanır):
1. Komutlar      (öğret, düzelt, kaydet, yeniden eğit, mod, niyetler, sesle, alışkanlıklarım, ne yapmalıyım)
2. Kurallar      (selam, kimlik, yardım, saat, tarih, matematik, çeviri, hava...)
2.5. Araç        (araba çalıştır, ilerle, sağa dön, fren yap...)
2.6. Cihaz       (pil, wifi, konum, ses, fener, titreşim, bildirim)
3. Sinir ağı     (V5: niyet tanıma, güven eşiği altında pas geçer)
4. Hafıza / bulut (V6: vektör hafıza, yoksa Claude)
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from server.ai.boru.learning import add_example, known_intents, retrain
from server.ai.boru.personality import TONES, Personality
from server.ai.boru.router import HELP_TEXT, classify, respond
from server.ai.core import cihaz
from server.ai.core.arac import Arac
from server.ai.core.calc import calculate
from server.ai.core.cloud import ask_cloud, get_api_key, is_online
from server.ai.core.entities import extract_city, extract_number
from server.ai.core.habit import get_patterns, predict
from server.ai.core.hybrid import MODES, pick_engine
from server.ai.core.intent import IntentClassifier
from server.ai.core.matcher import normalize
from server.ai.core.memory_sqlite import LOW_CONFIDENCE, SqliteMemory
from server.ai.core.sensor_log import log_event
from server.ai.core.ses import dinle
from server.ai.core.translator import translate
from server.ai.core.vector_memory import search as vector_search
from server.ai.core.weather import get_weather
from server.ai.ols.arastirma import research, save_finding

TEACH_PATTERN = re.compile(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", re.IGNORECASE)
FIX_PATTERN = re.compile(r"^düzelt\s*:\s*(.+?)\s*=\s*(\w+)$", re.IGNORECASE)
FORGET_PATTERN = re.compile(r"^unut\s*:\s*(.+)$", re.IGNORECASE)
MEMSEARCH_PATTERN = re.compile(r"^hafıza ara\s*:\s*(.+)$", re.IGNORECASE)
WRONG_PATTERN = re.compile(r"^yanl[ıi][sş]\s*:\s*(.+)$", re.IGNORECASE)
POSITIVE = {"👍", "begendim", "dogru cevap", "iyi cevap"}
NEGATIVE = {"👎", "begenmedim", "yanlis cevap", "kotu cevap"}
RESEARCH_PATTERN = re.compile(r"^ara[sş]t[ıi]r\s*:\s*(.+)$", re.IGNORECASE)
MODE_PATTERN = re.compile(r"^mod\s*:\s*(\w+)$", re.IGNORECASE)
QUOTED_PATTERN = re.compile(r"['\"](.+?)['\"]")
EXIT_WORDS = {"çık", "cik", "çik", "cık", "exit", "exıt", "quit", "q", "kapat", "bitir"}
TIME_PHRASES = {"saat kac", "saat kactir", "su an saat kac", "saat ne"}
DATE_PHRASES = {
    "bugun gunlerden ne",
    "bugun ne gun",
    "bugunun tarihi",
    "tarih ne",
    "tarih",
    "bugun tarih ne",
    "bugun ayin kaci",
}
UNKNOWN_REPLY = "Bunu henüz bilmiyorum. Bana 'öğret: soru = cevap' şeklinde öğretebilirsin."
NAME_SET_PATTERN = re.compile(
    r"^(?:benim\s+)?(?:adım|ismim)\s+(?!ne\b|nedir\b)(\w+)$", re.IGNORECASE
)
TONE_PATTERN = re.compile(r"^ton\s*:\s*(\w+)$", re.IGNORECASE)

# Hafızayı, kişiliği veya modeli kalıcı olarak değiştiren komutlar (yetki: hafiza_yaz)
_YAZAN_KALIPLAR = (
    TEACH_PATTERN,
    FIX_PATTERN,
    FORGET_PATTERN,
    WRONG_PATTERN,
    NAME_SET_PATTERN,
    TONE_PATTERN,
)
_YAZAN_KOMUTLAR = {
    "kaydet",
    "onayla",
    "adımı unut",
    "adimi unut",
    "yeniden eğit",
    "yeniden egit",
    "kendini eğit",
    "hafıza dışa aktar",
    "hafiza disa aktar",
}


def hafizaya_yazar_mi(text: str) -> bool:
    """Mesaj kalıcı bir değişiklik yapan bir komut mu? (öğret, unut, düzelt, geri bildirim…)"""
    text = text.strip()
    low = text.lower()
    if low in _YAZAN_KOMUTLAR or any(p.match(text) for p in _YAZAN_KALIPLAR):
        return True
    key = text if text in ("👍", "👎") else normalize(text)
    return key in POSITIVE or key in NEGATIVE


@dataclass
class Reply:
    text: str
    exit: bool = False
    hint: str = ""

    @property
    def full(self) -> str:
        return f"{self.text}\n\n{self.hint}" if self.hint else self.text


class BoruBrain:
    def __init__(self, memory=None, classifier="auto", mode: str = "otomatik", personality=None):
        self.memory = memory if memory is not None else SqliteMemory()
        self.persona = personality if personality is not None else Personality()
        self.classifier = IntentClassifier.load() if classifier == "auto" else classifier
        self.mode = mode
        self.history: list[tuple[str, str]] = []
        self.last_cloud: tuple[str, str] | None = None
        self.pending_research = None
        self.last_turn: tuple[str, str, str | None, str] | None = None
        self._turn_key: str | None = None
        self._turn_source = "diger"
        self._feedback_turn = False
        self._status: Callable[[str], None] = lambda _msg: None
        self.arac = Arac()

    def handle(self, text: str, on_status: Callable[[str], None] | None = None) -> Reply:
        text = text.strip()
        if not text:
            return Reply("Boş mesaj gönderdin.")
        self._status = on_status or (lambda _msg: None)
        self._turn_key, self._turn_source, self._feedback_turn = None, "diger", False
        self.history.append(("Sen", text))
        log_event("message", {"text": text})

        reply = None
        for step in (
            self._commands,
            self._rules,
            self._arac,
            self._cihaz,
            self._neural,
            self._hybrid,
        ):
            reply = step(text, text.lower())
            if reply:
                break
        reply = reply or Reply(self.persona.unknown())
        if not reply.exit and not self._feedback_turn:
            self.last_turn = (text, reply.text, self._turn_key, self._turn_source)
        if not reply.exit:
            self.history.append(("BÖRÜ", reply.text))
        return reply

    # --- 1. Komutlar ---
    def _commands(self, text: str, low: str) -> Reply | None:
        if low in EXIT_WORDS:
            return Reply(self.persona.goodbye(), exit=True)

        if low == "sesle":
            self._status("🎤 Dinliyorum...")
            ok, text = dinle()
            if not ok:
                return Reply(f"Ses tanınamadı: {text}")
            self._status(f"Ses: {text}")
            return self.handle(text, on_status=self._status)

        if m := FIX_PATTERN.match(text):
            sonuc = add_example(m.group(1), m.group(2))
            return Reply(
                {
                    "eklendi": "Düzeltmeyi öğrendim! Etkili olması için 'yeniden eğit' yaz. 🧠",
                    "zaten_var": "Bu örneği zaten biliyorum.",
                    "gecersiz_niyet": f"Bilmediğim niyet. Seçenekler: {', '.join(known_intents())}",
                    "bos": "Cümle boş olamaz.",
                }[sonuc]
            )

        if low in ("niyetler", "niyet listesi"):
            return Reply(f"Bildiğim niyetler: {', '.join(known_intents())}")

        if low in ("yeniden eğit", "yeniden egit", "kendini eğit"):
            self._status("Yeniden eğitiliyorum... ⏳")
            self.classifier, st = retrain(list(self.memory.all().keys()))
            return Reply(
                f"Bitti! {st['examples']} örnek ({st['learned']} öğrenilmiş), "
                f"doğruluk %{st['accuracy'] * 100:.0f}. 🐺"
            )

        if m := MODE_PATTERN.match(text):
            yeni = m.group(1).lower()
            if yeni in MODES:
                self.mode = yeni
                return Reply(f"Mod: {yeni}. 🐺")
            return Reply(f"Geçerli modlar: {', '.join(MODES)}")

        if low == "mod":
            net = "bağlı" if is_online() else "yok"
            key = "var" if get_api_key() else "yok"
            return Reply(f"Mod: {self.mode} | İnternet: {net} | API anahtarı: {key}")

        if m := NAME_SET_PATTERN.match(text):
            ad = self.persona.set_name(m.group(1))
            return Reply(
                f"Memnun oldum {ad}! Adını hatırlayacağım. 🐺"
                if not self.persona.formal
                else f"Memnun oldum {ad}. Adınızı hatırlayacağım."
            )

        if low in ("adımı unut", "adimi unut"):
            self.persona.forget_name()
            return Reply("Tamam, adını unuttum.")

        if low in ("adım ne", "benim adım ne", "beni tanıyor musun", "ben kimim"):
            return Reply(self.persona.name_reply())

        if m := TONE_PATTERN.match(text):
            yeni = m.group(1).lower()
            if self.persona.set_tone(yeni):
                return Reply(f"Ton: {yeni}." + (" 🐺" if not self.persona.formal else ""))
            return Reply(f"Geçerli tonlar: {', '.join(TONES)}")

        if low == "ton":
            return Reply(f"Ton: {self.persona.tone}")

        if low in ("alışkanlıklarım", "aliskanliklarim", "alışkanlıklar"):
            patterns = get_patterns()
            if not patterns:
                return Reply("Henüz yeterli veri yok. Biraz daha kayıt biriktirelim.")
            lines = "\n".join(f"  • {p['text']}" for p in patterns)
            return Reply(f"📊 Alışkanlıkların:\n{lines}")

        if low in ("ne yapmalıyım", "ne yapmaliyim", "öneri"):
            return Reply(f"🤔 {predict()}")

        if low == "kaydet":
            if not self.last_cloud:
                return Reply("Kaydedilecek bir bulut cevabı yok.")
            q, a = self.last_cloud
            self.memory.set(q, a, source="bulut", confidence=0.7)
            self.last_cloud = None
            return Reply("Bulut cevabını hafızama kaydettim, artık internetsiz de bilirim! 🧠")

        if reply := self._feedback(text):
            return reply

        if low in ("değerlendir", "degerlendir"):
            return self._evaluate()

        if m := RESEARCH_PATTERN.match(text):
            self._status("Araştırıyorum... 🔎")
            finding, err = research(m.group(1))
            if not finding:
                return Reply(err)
            self.pending_research = finding
            return Reply(
                f"📚 {finding.title}\n{finding.summary}\nKaynak: {finding.url}",
                hint="(Hafızaya almak için: onayla — vazgeçmek için: reddet)",
            )

        if low == "onayla":
            if not self.pending_research:
                return Reply("Onaylanacak bir araştırma yok.")
            finding, self.pending_research = self.pending_research, None
            updated = save_finding(self.memory, finding)
            verb = "güncelledim" if updated else "kaydettim"
            return Reply(f"'{finding.topic}' bilgisini kaynağıyla birlikte hafızama {verb}. 🧠")

        if low == "reddet":
            if not self.pending_research:
                return Reply("Reddedilecek bir araştırma yok.")
            self.pending_research = None
            return Reply("Tamam, bu araştırmayı kaydetmedim.")

        if m := FORGET_PATTERN.match(text):
            q = m.group(1).strip()
            if self.memory.delete(q):
                return Reply(f"'{q}' bilgisini unuttum. (Kayıt günlüğüne işlendi)")
            return Reply(f"Hafızamda '{q}' diye bir kayıt bulamadım.")

        if m := MEMSEARCH_PATTERN.match(text):
            hits = self.memory.search(m.group(1))
            if not hits:
                return Reply("Hafızamda eşleşen kayıt bulamadım.")
            lines = "\n".join(f"  • {h['question']} → {h['answer'][:80]}" for h in hits)
            return Reply(f"Hafızamda bulduklarım:\n{lines}")

        if low in ("hafıza özeti", "hafiza ozeti"):
            s = self.memory.stats()
            kinds = ", ".join(f"{k}: {v}" for k, v in s["by_kind"].items()) or "-"
            srcs = ", ".join(f"{k}: {v}" for k, v in s["by_source"].items()) or "-"
            top = "; ".join(f"{q} ({n}x)" for q, n in s["top"]) or "henüz kullanılan yok"
            return Reply(
                f"🧠 Hafıza: {s['total']} kayıt\n  Türler: {kinds}\n  Kaynaklar: {srcs}\n"
                f"  Hiç kullanılmayan: {s['never_used']}\n  En çok kullanılan: {top}\n"
                f"  Güvenilmez (kullanılmıyor): {s['untrusted']}\n"
                f"  Geri bildirim: 👍 {s['feedback']['up']} / 👎 {s['feedback']['down']}"
            )

        if low in ("hafıza dışa aktar", "hafiza disa aktar"):
            path = self.memory.export_json()
            return Reply(f"Hafızayı dışa aktardım: {path}")

        if m := TEACH_PATTERN.match(text):
            self.memory.set(m.group(1).strip(), m.group(2).strip())
            return Reply("Yeni bilgiyi hafızama kaydettim! 🧠")

        return None

    # --- OLS-4: değerlendirme ---
    def _evaluate(self) -> Reply:
        # Geç içe aktarma: değerlendirme paketi BoruBrain'i kullanır (döngüyü önler)
        from server.ai.ols.degerlendirme import (
            detect_regression,
            format_report,
            load_golden,
            load_history,
            run_eval,
            save_run,
        )

        self._status("Kendimi sınıyorum... 🧪")
        try:
            golden = load_golden()
        except (OSError, ValueError, KeyError) as e:
            return Reply(f"Altın soru setini okuyamadım: {e}")
        report = run_eval(golden, classifier=self.classifier)
        history = load_history()
        regression = detect_regression(report, history[-1] if history else None)
        save_run(report)
        return Reply(format_report(report, regression))

    # --- OLS-3: geri bildirim ---
    def _feedback(self, text: str) -> Reply | None:
        stripped = text.strip()
        key = stripped if stripped in ("👍", "👎") else normalize(stripped)
        wrong = WRONG_PATTERN.match(stripped)
        if key not in POSITIVE and key not in NEGATIVE and not wrong:
            return None
        self._feedback_turn = True
        if not self.last_turn:
            return Reply("Henüz değerlendirebileceğim bir cevabım yok.")
        question, answer, mem_key, source = self.last_turn

        if wrong:
            fixed = wrong.group(1).strip()
            if mem_key:
                self.memory.rate(mem_key, -1, question, answer)
                self.memory.set(mem_key, fixed, source="kullanici", confidence=1.0)
                return Reply(f"Düzelttim: '{mem_key}' → '{fixed}'. 🧠")
            if source == "bulut":
                self.memory.log_feedback(question, answer, -1, None, "düzeltildi")
                self.memory.set(question, fixed, source="kullanici", confidence=1.0)
                self.last_cloud = None
                return Reply(f"Öğrendim: '{question}' → '{fixed}'. 🧠")
            return Reply(
                "Bu cevap hafızadan değil, bir kuraldan/niyetten geldi. "
                "Niyeti düzeltmek için 'düzelt: cümle = niyet' yazabilirsin."
            )

        rating = 1 if key in POSITIVE else -1
        if not mem_key:
            self.memory.log_feedback(question, answer, rating)
            if rating > 0:
                return Reply("Teşekkürler, not aldım. 👍")
            return Reply("Not aldım. Doğrusunu 'yanlış: doğru cevap' ile öğretebilirsin.")
        conf = self.memory.rate(mem_key, rating, question, answer)
        if rating > 0:
            return Reply(f"Teşekkürler! Bu bilgiye güvenim arttı (%{round(conf * 100)}). 👍")
        if conf < LOW_CONFIDENCE:
            return Reply(
                "Anlaşıldı, bu bilgiyi artık cevaplarda kullanmayacağım. "
                "Doğrusunu 'yanlış: doğru cevap' ile öğretebilirsin."
            )
        return Reply(
            f"Not aldım, bu bilgiye güvenim azaldı (%{round(conf * 100)}). "
            "Doğrusunu 'yanlış: doğru cevap' ile öğretebilirsin."
        )

    # --- 2. Kurallar ---
    def _rules(self, text: str, low: str) -> Reply | None:
        if low in ("merhaba", "selam"):
            return Reply(self.persona.greet())
        if low in ("sen kimsin", "kimsin"):
            return Reply(self.persona.identity())
        if low == "yardım":
            return Reply(HELP_TEXT)
        if low == "hafıza sayısı":
            return Reply(f"Hafızamda {len(self.memory.all())} adet bilgi var.")
        if low in ("ne konuştuk", "geçmiş"):
            return Reply(respond("gecmis", text, 0, self.history)[0])
        norm = normalize(text)
        if norm in TIME_PHRASES:
            return Reply(respond("saat", text, 0, [])[0])
        if norm in DATE_PHRASES:
            return Reply(respond("tarih", text, 0, [])[0])

        if (sonuc := calculate(text)) is not None:
            return Reply(sonuc)

        if "çevir" in low or "ne demek" in low or "nasıl denir" in low:
            target = "tr" if "türkçe" in low or "ne demek" in low else "en"
            q = QUOTED_PATTERN.search(text)
            metin = (
                q.group(1)
                if q
                else text.split("çevir")[0].split("ne demek")[0].split("nasıl denir")[0].strip()
            )
            if not metin:
                return Reply("Neyi çevirmemi istediğini anlayamadım. Örnek: 'hello ne demek?'")
            self._status("Çeviriyorum... ⏳")
            return Reply(translate(metin, target))

        if "hava" in low and ("nasıl" in low or "durumu" in low):
            self._status("Hava durumunu kontrol ediyorum... ⏳")
            return Reply(get_weather(extract_city(text, default="İstanbul")))

        return None

    # --- 2.5. Araç simülasyonu ---
    def _arac(self, text: str, low: str) -> Reply | None:
        intent, conf = classify(self.classifier, text)
        if conf < 0.92 or not intent.startswith("arac_"):
            return None
        return Reply(self.arac.handle(intent, text))

    # --- 2.6. Cihaz kontrolü ---
    def _cihaz(self, text: str, low: str) -> Reply | None:
        intent, conf = classify(self.classifier, text)
        if conf < 0.92 or not intent.startswith("cihaz_"):
            return None
        if intent == "cihaz_pil":
            return Reply(cihaz.pil_durumu())
        if intent == "cihaz_wifi":
            return Reply(cihaz.wifi_bilgisi())
        if intent == "cihaz_konum":
            return Reply(cihaz.konum())
        if intent == "cihaz_ses":
            seviye = extract_number(text, default=8)
            return Reply(cihaz.ses_ayarla(seviye))
        if intent == "cihaz_fener":
            norm = normalize(text)
            ac = "ac" in norm or "yak" in norm or "on" in norm
            return Reply(cihaz.fener(ac))
        if intent == "cihaz_titresim":
            sure = extract_number(text, default=500)
            return Reply(cihaz.titresim(sure))
        if intent == "cihaz_bildirim":
            return Reply(cihaz.bildirim("BÖRÜ", text))
        return None

    # --- 3. Sinir ağı (V3) ---
    def _neural(self, text: str, low: str) -> Reply | None:
        intent, _conf = classify(self.classifier, text)
        if intent == "selam":
            return Reply(self.persona.greet())
        if intent == "kimlik":
            return Reply(self.persona.identity())
        if intent == "cikis":
            return Reply(self.persona.goodbye(), exit=True)
        result = respond(intent, text, len(self.memory.all()), self.history)
        return Reply(result[0], exit=result[1]) if result else None

    # --- 4. Hafıza + bulut (V4) ---
    def _hybrid(self, text: str, low: str) -> Reply | None:
        reliable = self.memory.all(min_confidence=LOW_CONFIDENCE)
        results = vector_search(text, reliable, top_k=3, threshold=0.3)
        answer = results[0][2] if results else None
        has_key = get_api_key() is not None
        need_cloud = self.mode != "yerel" and has_key and (self.mode == "bulut" or not answer)
        engine = pick_engine(answer, self.mode, is_online() if need_cloud else False, has_key)
        err = ""

        if engine == "bulut":
            self._status("Buluttan düşünüyorum... ☁️")
            cloud_answer, err = ask_cloud(
                self.history, reliable, system=self.persona.system_prompt()
            )
            if cloud_answer:
                self.last_cloud = (text, cloud_answer)
                self._turn_source = "bulut"
                return Reply(cloud_answer, hint="(Hafızama almamı istersen: kaydet)")
            engine = "yerel" if answer else "yok"

        if engine == "yok":
            if err:
                return Reply(f"Buluta ulaşamadım ({err}). {self.persona.unknown()}")
            return Reply(self.persona.unknown())

        if engine == "yerel":
            self._turn_key = self.memory.touch_by_answer(answer)
            self._turn_source = "hafiza"
            return Reply(answer)
        return None
