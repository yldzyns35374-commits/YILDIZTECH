"""Groq (OpenAI uyumlu) bulut dil modeli. Saf Python: yalnızca urllib."""

import json
import os
import urllib.error
import urllib.request

from server.ai.dil.temel import ModelCevabi

API_HOST = "api.groq.com"
API_URL = f"https://{API_HOST}/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"
# Groq, varsayılan Python User-Agent'ını engelleyebiliyor
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Mobile Safari/537.36"
)


def api_anahtari() -> str | None:
    return os.environ.get("GROQ_API_KEY") or None


class GroqModeli:
    ad = "groq"
    yetenekler = frozenset({"sohbet", "arac_cagirma", "json", "uzun_baglam"})
    yerel = False  # mesajlar Groq sunucularına gider

    def __init__(self, model: str | None = None, max_tokens: int = 512, sicaklik: float = 0.7):
        self._model = model
        self.max_tokens = max_tokens
        self.sicaklik = sicaklik

    @property
    def model(self) -> str:
        return self._model or os.environ.get("BORU_CLOUD_MODEL") or DEFAULT_MODEL

    def hazir_mi(self) -> bool:
        return api_anahtari() is not None

    def tamamla(self, mesajlar: list[dict], zaman_asimi: float = 30.0) -> ModelCevabi:
        key = api_anahtari()
        if not key:
            return ModelCevabi(None, "GROQ_API_KEY yok", self.ad)
        payload = json.dumps(
            {
                "model": self.model,
                "messages": mesajlar,
                "max_tokens": self.max_tokens,
                "temperature": self.sicaklik,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            API_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=zaman_asimi) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return ModelCevabi(data["choices"][0]["message"]["content"].strip(), "", self.ad)
        except urllib.error.HTTPError as e:
            govde = e.read().decode("utf-8", errors="ignore")
            return ModelCevabi(None, f"HTTP {e.code}: {govde[:200]}", self.ad)
        except Exception as e:  # ağ, zaman aşımı, bozuk JSON: hepsi "cevap yok"
            return ModelCevabi(None, f"Hata: {e}", self.ad)
