"""Groq (OpenAI uyumlu) bulut dil modeli. Saf Python: yalnızca urllib."""

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable

from server.ai.dil.temel import ModelCevabi

API_HOST = "api.groq.com"
API_URL = f"https://{API_HOST}/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"
# Groq, varsayılan Python User-Agent'ını engelleyebiliyor
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Mobile Safari/537.36"
)


def _azami_token() -> int:
    try:
        return max(64, int(os.environ.get("BORU_MAX_TOKENS", "2048")))
    except ValueError:
        return 2048


def api_anahtari() -> str | None:
    return os.environ.get("GROQ_API_KEY") or None


class GroqModeli:
    ad = "groq"
    yetenekler = frozenset({"sohbet", "arac_cagirma", "json", "uzun_baglam"})
    yerel = False  # mesajlar Groq sunucularına gider

    def __init__(
        self, model: str | None = None, max_tokens: int | None = None, sicaklik: float = 0.7
    ):
        self._model = model
        # Uzun açıklama ve kod için yeterli; BORU_MAX_TOKENS ile değiştirilir
        self.max_tokens = max_tokens or _azami_token()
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

    def akis(
        self,
        mesajlar: list[dict],
        parca: Callable[[str], None],
        iptal: Callable[[], bool] = lambda: False,
        zaman_asimi: float = 60.0,
    ) -> ModelCevabi:
        """Cevabı parça parça üretir (stream). Her parça geldikçe parca() çağrılır.

        iptal() True dönerse akış kesilir; o ana kadar gelen metin döner.
        """
        key = api_anahtari()
        if not key:
            return ModelCevabi(None, "GROQ_API_KEY yok", self.ad)
        payload = json.dumps(
            {
                "model": self.model,
                "messages": mesajlar,
                "max_tokens": self.max_tokens,
                "temperature": self.sicaklik,
                "stream": True,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            API_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        parcalar: list[str] = []
        try:
            with urllib.request.urlopen(req, timeout=zaman_asimi) as resp:
                for ham in resp:
                    if iptal():
                        break
                    satir = ham.decode("utf-8", errors="ignore").strip()
                    if not satir.startswith("data:"):
                        continue
                    veri = satir[5:].strip()
                    if veri == "[DONE]":
                        break
                    try:
                        secim = json.loads(veri)["choices"][0]
                    except (ValueError, KeyError, IndexError):
                        continue
                    metin = (secim.get("delta") or {}).get("content") or ""
                    if metin:
                        parcalar.append(metin)
                        parca(metin)
        except urllib.error.HTTPError as e:
            govde = e.read().decode("utf-8", errors="ignore")
            return ModelCevabi(None, f"HTTP {e.code}: {govde[:200]}", self.ad)
        except Exception as e:  # ağ koparsa gelen kısım yine de kullanılır
            if not parcalar:
                return ModelCevabi(None, f"Hata: {e}", self.ad)
        return ModelCevabi("".join(parcalar).strip() or None, "", self.ad)
