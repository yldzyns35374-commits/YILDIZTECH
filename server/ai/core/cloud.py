"""BÖRÜ V6 - Bulut zekâsı: Groq API istemcisi (OpenAI-compatible, saf Python)."""

import json
import logging
import os
import socket
import urllib.error
import urllib.request

API_HOST = "api.groq.com"
API_URL = f"https://{API_HOST}/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"
log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Senin adın BÖRÜ'sün. YILDIZTECH projesinin Türkçe yapay zeka asistanısın. "
    "Kullanıcıya 'sen' diye hitap et. Kendinden bahsederken 'BÖRÜ' de, 'Sen' deme. "
    "Kısa, net ve samimi cevap ver; cevapların en fazla birkaç cümle olsun. "
    "Emin olmadığında uydurma, bilmediğini söyle."
)


def get_api_key() -> str | None:
    return os.environ.get("GROQ_API_KEY") or None


def model_name() -> str:
    return os.environ.get("BORU_CLOUD_MODEL") or DEFAULT_MODEL


def is_online(timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((API_HOST, 443), timeout=timeout):
            return True
    except OSError:
        return False


def build_messages(history: list[tuple[str, str]], limit: int = 8) -> list[dict]:
    messages: list[dict] = []
    for who, text in history[-limit:]:
        role = "user" if who in ("Sen", "Kullanıcı") else "assistant"
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] += "\n" + text
        else:
            messages.append({"role": role, "content": text})
    while messages and messages[0]["role"] != "user":
        messages.pop(0)
    return messages


def ask_cloud(
    history: list[tuple[str, str]],
    facts: dict[str, str] | None = None,
    system: str | None = None,
    timeout: float = 30.0,
) -> tuple[str | None, str | None]:
    """(cevap, None) ya da (None, hata mesajı) döndürür."""
    key = get_api_key()
    if not key:
        return None, "GROQ_API_KEY yok"

    messages = [{"role": "system", "content": system or SYSTEM_PROMPT}]
    if facts:
        fact_text = "\n".join(f"- {k}: {v}" for k, v in list(facts.items())[:20])
        if fact_text:
            messages.append({"role": "system", "content": f"Hafızadaki bilgiler:\n{fact_text}"})
    messages.extend(build_messages(history))

    payload = json.dumps(
        {
            "model": model_name(),
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.7,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        API_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore") if e.fp else ""
        log.warning("Bulut API hatası %s: %s", e.code, body[:300])
        return None, f"API hatası {e.code}"
    except (urllib.error.URLError, OSError) as e:
        return None, f"Bağlantı hatası: {getattr(e, 'reason', e)}"
    except ValueError:
        return None, "Bulut cevabı okunamadı"
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None, "Bulut cevabı beklenmedik biçimde"
    if not content or not content.strip():
        return None, "Bulut boş cevap verdi"
    return content.strip(), None
