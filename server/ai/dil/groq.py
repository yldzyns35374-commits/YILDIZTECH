"""Groq (OpenAI uyumlu) bulut dil modeli. Saf Python: yalnızca urllib."""

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable

from server.ai.dil.temel import ModelCevabi

API_HOST = "api.groq.com"
API_URL = f"https://{API_HOST}/openai/v1/chat/completions"
MODELS_URL = f"https://{API_HOST}/openai/v1/models"
DEFAULT_MODEL = "openai/gpt-oss-120b"
# İnternette arama yapan Groq sistemi (aramayı Groq sunucusu yapar, aynı anahtar yeter)
WEB_MODELI = "groq/compound"
WEB_MODELI_YEDEK = "groq/compound-mini"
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


def _model_yok_mu(hata: str) -> bool:
    """Model kaldırıldı / adı yanlış: varsayılana dönülebilir."""
    h = hata.lower()
    return h.startswith(("http 404", "http 400")) and (
        "model" in h and ("not found" in h or "decommission" in h or "does not exist" in h)
    )


def _istek(url: str, key: str, govde: dict | None = None, akis: bool = False):
    basliklar = {"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT}
    veri = None
    if govde is not None:
        veri = json.dumps(govde).encode("utf-8")
        basliklar["Content-Type"] = "application/json"
    if akis:
        basliklar["Accept"] = "text/event-stream"
    return urllib.request.Request(
        url, data=veri, headers=basliklar, method="POST" if govde is not None else "GET"
    )


def modelleri_getir(zaman_asimi: float = 8.0) -> list[str] | None:
    """Groq'ta bu anahtarla kullanılabilen modeller (alınamazsa None)."""
    key = api_anahtari()
    if not key:
        return None
    try:
        with urllib.request.urlopen(_istek(MODELS_URL, key), timeout=zaman_asimi) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return sorted(m["id"] for m in data.get("data", []) if m.get("active", True))
    except Exception:
        return None


def _kaynaklari_topla(mesaj: dict) -> list[dict]:
    """groq/compound cevabındaki arama sonuçlarından https kaynakları (en çok 5)."""
    kaynaklar: list[dict] = []
    gorulen: set[str] = set()
    for arac in mesaj.get("executed_tools") or []:
        sonuc = (arac or {}).get("search_results") or {}
        liste = sonuc.get("results") if isinstance(sonuc, dict) else sonuc
        for r in liste or []:
            if not isinstance(r, dict):
                continue
            url = str(r.get("url") or "").strip()
            if not url.startswith("https://") or url in gorulen:
                continue
            gorulen.add(url)
            baslik = " ".join(str(r.get("title") or url).split())[:90]
            kaynaklar.append({"baslik": baslik, "url": url})
    return kaynaklar[:5]


def web_ara(mesajlar: list[dict], zaman_asimi: float = 60.0) -> tuple[str | None, list[dict], str]:
    """İnternette arayarak cevap verir: (cevap, kaynaklar, hata)."""
    key = api_anahtari()
    if not key:
        return None, [], "GROQ_API_KEY yok"
    hata = ""
    for model in (WEB_MODELI, WEB_MODELI_YEDEK):
        govde = {"model": model, "messages": mesajlar, "max_tokens": _azami_token()}
        try:
            with urllib.request.urlopen(_istek(API_URL, key, govde), timeout=zaman_asimi) as r:
                data = json.loads(r.read().decode("utf-8"))
            mesaj = data["choices"][0]["message"]
            metin = (mesaj.get("content") or "").strip()
            if metin:
                return metin, _kaynaklari_topla(mesaj), ""
            hata = "boş cevap"
        except urllib.error.HTTPError as e:
            hata = f"HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:200]}"
            if e.code not in (400, 404, 429, 503):
                break
        except Exception as e:
            hata = f"Hata: {e}"
            break
    return None, [], hata


class GroqModeli:
    ad = "groq"
    yetenekler = frozenset({"sohbet", "arac_cagirma", "json", "uzun_baglam"})
    yerel = False  # mesajlar Groq sunucularına gider

    def __init__(
        self,
        model: str | None = None,
        max_tokens: int | None = None,
        sicaklik: float = 0.7,
        ekstra: dict | None = None,
    ):
        self._model = model
        # Uzun açıklama ve kod için yeterli; BORU_MAX_TOKENS ile değiştirilir
        self.max_tokens = max_tokens or _azami_token()
        self.sicaklik = sicaklik
        self.ekstra = dict(ekstra or {})  # ör. {"reasoning_effort": "high"}

    @property
    def model(self) -> str:
        from server.ai.core import ayarlar  # döngüsel içe aktarmayı önlemek için burada

        return self._model or ayarlar.model() or os.environ.get("BORU_CLOUD_MODEL") or DEFAULT_MODEL

    def hazir_mi(self) -> bool:
        return api_anahtari() is not None

    def tamamla(self, mesajlar: list[dict], zaman_asimi: float = 30.0) -> ModelCevabi:
        model = self.model
        cevap = self._tamamla(mesajlar, zaman_asimi, model)
        if self._ekstrasiz_dene(cevap):
            cevap = self._tamamla(mesajlar, zaman_asimi, model)
        if not cevap.metin and model != DEFAULT_MODEL and _model_yok_mu(cevap.hata):
            # Seçilen model Groq'tan kalkmış olabilir: varsayılanla bir kez daha dene
            cevap = self._tamamla(mesajlar, zaman_asimi, DEFAULT_MODEL)
        return cevap

    def _ekstrasiz_dene(self, cevap: ModelCevabi) -> bool:
        """Model ek parametreyi (ör. reasoning_effort) kabul etmediyse onsuz bir kez daha."""
        if cevap.metin or not self.ekstra or not cevap.hata.startswith("HTTP 400"):
            return False
        if not any(k in cevap.hata for k in self.ekstra):
            return False
        self.ekstra = {}
        return True

    def _tamamla(self, mesajlar: list[dict], zaman_asimi: float, model: str) -> ModelCevabi:
        key = api_anahtari()
        if not key:
            return ModelCevabi(None, "GROQ_API_KEY yok", self.ad)
        govde = {
            "model": model,
            "messages": mesajlar,
            "max_tokens": self.max_tokens,
            "temperature": self.sicaklik,
            **self.ekstra,
        }
        req = _istek(API_URL, key, govde)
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
        model = self.model
        cevap = self._akis(mesajlar, parca, iptal, zaman_asimi, model)
        if self._ekstrasiz_dene(cevap):
            cevap = self._akis(mesajlar, parca, iptal, zaman_asimi, model)
        if not cevap.metin and model != DEFAULT_MODEL and _model_yok_mu(cevap.hata):
            cevap = self._akis(mesajlar, parca, iptal, zaman_asimi, DEFAULT_MODEL)
        return cevap

    def _akis(self, mesajlar, parca, iptal, zaman_asimi: float, model: str) -> ModelCevabi:
        key = api_anahtari()
        if not key:
            return ModelCevabi(None, "GROQ_API_KEY yok", self.ad)
        govde = {
            "model": model,
            "messages": mesajlar,
            "max_tokens": self.max_tokens,
            "temperature": self.sicaklik,
            "stream": True,
            **self.ekstra,
        }
        req = _istek(API_URL, key, govde, akis=True)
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
