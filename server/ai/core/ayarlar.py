"""Uygulama içinden değiştirilen yapay zekâ ayarları (model, web araması).

Ayarlar veri klasöründe `memory/ayarlar.json` dosyasında durur; yalnızca sahip
(yonetim yetkisi) değiştirebilir. Uygulamadaki seçim ortam değişkeninden önce gelir.
"""

import json
import logging
import threading

from server.ai.core import config

log = logging.getLogger(__name__)

WEB_ARAMA_MODLARI = ("otomatik", "komutla", "kapali")

# Groq'ta seçilebilen sohbet modelleri (Groq'un kendi listesiyle karşılaştırılır)
MODELLER: list[dict] = [
    {
        "id": "openai/gpt-oss-120b",
        "ad": "GPT-OSS 120B",
        "aciklama": "En güçlü, varsayılan. Akıl yürütme ve uzun cevaplar",
    },
    {
        "id": "llama-3.3-70b-versatile",
        "ad": "Llama 3.3 70B",
        "aciklama": "Dengeli, Türkçesi iyi, hızlı",
    },
    {
        "id": "moonshotai/kimi-k2-instruct-0905",
        "ad": "Kimi K2",
        "aciklama": "Kod ve uzun metinlerde güçlü",
    },
    {
        "id": "qwen/qwen3-32b",
        "ad": "Qwen3 32B",
        "aciklama": "Matematik ve mantıkta iyi",
    },
    {
        "id": "openai/gpt-oss-20b",
        "ad": "GPT-OSS 20B",
        "aciklama": "En hızlı, kısa sorular için",
    },
]
KIMLIKLER = {m["id"] for m in MODELLER}

_kilit = threading.Lock()


def _yol():
    return config.data_path("memory", "ayarlar.json")


def oku() -> dict:
    try:
        veri = json.loads(_yol().read_text(encoding="utf-8"))
        return veri if isinstance(veri, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        log.warning("ayarlar.json okunamadı; varsayılanlar kullanılıyor")
        return {}


def yaz(**degisen) -> dict:
    with _kilit:
        veri = oku()
        for k, v in degisen.items():
            if v is None:
                veri.pop(k, None)
            else:
                veri[k] = v
        yol = _yol()
        yol.parent.mkdir(parents=True, exist_ok=True)
        gecici = yol.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        gecici.replace(yol)
        return veri


def model() -> str | None:
    """Uygulamada seçilen model (yoksa None: ortam değişkeni ya da varsayılan)."""
    m = oku().get("model")
    return m if isinstance(m, str) and m else None


def web_arama() -> str:
    m = oku().get("web_arama", "otomatik")
    return m if m in WEB_ARAMA_MODLARI else "otomatik"


ONERI_MODLARI = ("acik", "kapali")


def oneriler() -> str:
    """💡 Cevabın altında devam soruları önerilsin mi."""
    m = oku().get("oneriler", "acik")
    return m if m in ONERI_MODLARI else "acik"


def gecmis_sohbet() -> str:
    """🧠 "Geçen sefer…" gibi atıflarda önceki sohbetlere bakılsın mı."""
    m = oku().get("gecmis_sohbet", "acik")
    return m if m in ONERI_MODLARI else "acik"
