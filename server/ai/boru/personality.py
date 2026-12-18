"""BÖRÜ'nün karakteri: ton (samimi/resmi), kullanıcıyı tanıma ve cevap çeşitliliği.

Kullanıcı adı ve ton database/profile.json içinde saklanır (hafıza sorularına karışmaz).
"""

import datetime
import json
import random
from pathlib import Path

from server.ai.core import config

TONES = ("samimi", "resmi")

_TR_UPPER = str.maketrans("iı", "İI")
_TR_LOWER = str.maketrans("Iİ", "ıi")


def tr_capitalize(word: str) -> str:
    """Türkçe kurallarıyla baş harfi büyütür: ibrahim -> İbrahim, IŞIL -> Işıl."""
    if not word:
        return word
    return word[:1].translate(_TR_UPPER).upper() + word[1:].translate(_TR_LOWER).lower()


class Personality:
    def __init__(self, path: Path | None = None, rng: random.Random | None = None):
        self.path = Path(path) if path is not None else config.data_path("profile.json")
        self.rng = rng or random.Random()
        data = self._load()
        self.name: str | None = data.get("name")
        self.tone: str = data.get("tone") if data.get("tone") in TONES else "samimi"

    # --- kalıcılık ---
    def _load(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"name": self.name, "tone": self.tone}, f, ensure_ascii=False)

    def set_name(self, name: str) -> str:
        self.name = tr_capitalize(name.strip())
        self._save()
        return self.name

    def forget_name(self) -> None:
        self.name = None
        self._save()

    def set_tone(self, tone: str) -> bool:
        if tone not in TONES:
            return False
        self.tone = tone
        self._save()
        return True

    # --- yardımcılar ---
    @property
    def formal(self) -> bool:
        return self.tone == "resmi"

    def _who(self) -> str:
        return (
            f" {self.name}"
            if self.name and self.formal
            else (f", {self.name}" if self.name else "")
        )

    @staticmethod
    def time_greeting(now: datetime.datetime | None = None) -> str:
        h = (now or datetime.datetime.now()).hour
        if 5 <= h < 12:
            return "Günaydın"
        if 12 <= h < 18:
            return "İyi günler"
        if 18 <= h < 23:
            return "İyi akşamlar"
        return "İyi geceler"

    # --- cevaplar ---
    def greet(self, now: datetime.datetime | None = None) -> str:
        tg = self.time_greeting(now)
        if self.formal:
            return f"{tg}{self._who()}. Ben BÖRÜ. Size nasıl yardımcı olabilirim?"
        extra = self.rng.choice(
            ["Nasıl yardımcı olabilirim? 🐺", "Bugün ne yapıyoruz? 🐺", "Hazırım! 🐺"]
        )
        return f"{tg}{self._who()}! Ben BÖRÜ. {extra}"

    def identity(self) -> str:
        if self.formal:
            return "Ben Yunex Teknoloji'nin yapay zeka asistanı BÖRÜ'yüm. Geliştiricim Yunex."
        return (
            "Ben BÖRÜ! Yunex Teknoloji'nin yapay zeka asistanıyım, geliştiricim Yunex. "
            "Seninle birlikte büyüyorum. 🐺"
        )

    def goodbye(self) -> str:
        if self.formal:
            return f"Görüşmek üzere{self._who()}."
        return (
            self.rng.choice(["Görüşürüz", "Kendine iyi bak", "Hadi eyvallah"])
            + f"{self._who()}! 🐺"
        )

    def unknown(self) -> str:
        if self.formal:
            return (
                "Bu konuda henüz bilgim yok. 'öğret: soru = cevap' biçiminde bana öğretebilirsiniz."
            )
        return "Bunu henüz bilmiyorum. Bana 'öğret: soru = cevap' şeklinde öğretebilirsin."

    def name_reply(self) -> str:
        if self.name:
            return (
                f"Elbette, sen {self.name}'sın! 🐺"
                if not self.formal
                else f"Elbette, siz {self.name}'sınız."
            )
        return "Henüz adını bilmiyorum. 'benim adım ...' yazarak söyleyebilirsin."

    def system_prompt(self) -> str:
        """Bulut modeline gönderilen karakter yönergesi."""
        hitap = (
            "siz diye hitap eden, resmi ve saygılı"
            if self.formal
            else "sen diye hitap eden, samimi ve esprili"
        )
        who = f" Kullanıcının adı {self.name}; ona adıyla hitap et." if self.name else ""
        gunler = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
        simdi = datetime.datetime.now()
        return (
            "Sen BÖRÜ'sün: Yunex Teknoloji'nin Türkçe yapay zeka asistanı "
            '(Yunex Teknoloji — "Geleceği geliştiriyoruz"). '
            f"Karakterin: {hitap} bir asistan. "
            f"Bugün {simdi:%d.%m.%Y}, {gunler[simdi.weekday()]}; saat {simdi:%H:%M}. "
            "Cevabın uzunluğunu soruya göre ayarla: selamlaşma ve basit sorulara bir iki cümle, "
            "açıklama, plan, tarif, karşılaştırma ya da kod isteyen sorulara ayrıntılı ve düzenli "
            "cevap ver. Gerektiğinde Markdown kullan: başlık (##), madde (-), numaralı adım, "
            "**kalın** ve dili belirtilmiş kod blokları (```python). Doğru ve güncel ol; emin "
            "olmadığın bilgiyi uydurma, bilmediğini ya da emin olmadığını açıkça söyle. "
            "Kullanıcının dilinde cevap ver (varsayılan Türkçe). Gerçek kişilerin yüzünü tanımaz, "
            "zararlı işlerde yardım etmezsin."
            f"{who}"
        )
