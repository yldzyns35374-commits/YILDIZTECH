"""BÖRÜ - Ses tanıma (Termux API ile).

Mikrofonla konuşmayı metne çevirir. termux-dialog speech kullanır.
"""

import json
import subprocess


def dinle(timeout: int = 15) -> tuple[bool, str]:
    """Mikrofonu dinler, metne çevirir. (başarılı, metin) döndürür."""
    try:
        result = subprocess.run(
            ["termux-dialog", "speech"],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            return False, result.stderr.strip() or "Ses tanınamadı."
        out = result.stdout.strip()
        if not out:
            return False, "Ses algılanamadı."
        try:
            d = json.loads(out)
            text = d.get("text", "").strip()
            if not text:
                return False, "Ses algılanamadı."
            return True, text
        except json.JSONDecodeError:
            return True, out
    except FileNotFoundError:
        return False, "termux-api kurulu değil."
    except subprocess.TimeoutExpired:
        return False, "Ses zaman aşımına uğradı."
    except Exception as e:
        return False, f"Hata: {e}"
