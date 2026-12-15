"""BÖRÜ V6 - Sensör kaydı (arka plan veri toplama).

Wi-Fi, konum ve olayları JSONL dosyasına kaydeder.
Aşama 5 (alışkanlık öğrenme) için veri toplar.
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
SENSOR_PATH = BASE_DIR / "database" / "sensors.jsonl"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _append(record: dict) -> None:
    SENSOR_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SENSOR_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def log_wifi() -> dict:
    """Wi-Fi durumunu kaydeder."""
    try:
        from server.ai.core import cihaz
        info = cihaz.wifi_bilgisi()
    except Exception as e:
        info = f"Hata: {e}"
    record = {
        "ts": _now(),
        "type": "wifi",
        "data": {"info": info},
    }
    _append(record)
    return record


def log_location() -> dict:
    """Konumu kaydeder."""
    try:
        from server.ai.core import cihaz
        info = cihaz.konum()
    except Exception as e:
        info = f"Hata: {e}"
    record = {
        "ts": _now(),
        "type": "location",
        "data": {"info": info},
    }
    _append(record)
    return record


def log_event(event_type: str, data: dict) -> dict:
    """Genel olay kaydı."""
    record = {
        "ts": _now(),
        "type": event_type,
        "data": data,
    }
    _append(record)
    return record


def get_recent(hours: int = 24) -> list[dict]:
    """Son N saatin olaylarını döndürür."""
    if not SENSOR_PATH.exists():
        return []
    cutoff = datetime.now() - timedelta(hours=hours)
    records = []
    with open(SENSOR_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                ts = datetime.fromisoformat(rec["ts"])
                if ts >= cutoff:
                    records.append(rec)
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
    return records


def stats() -> dict:
    """Sensör kayıt istatistikleri."""
    if not SENSOR_PATH.exists():
        return {"total": 0, "by_type": {}}
    total = 0
    by_type: dict[str, int] = {}
    with open(SENSOR_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                total += 1
                t = rec.get("type", "?")
                by_type[t] = by_type.get(t, 0) + 1
            except json.JSONDecodeError:
                continue
    return {"total": total, "by_type": by_type}
