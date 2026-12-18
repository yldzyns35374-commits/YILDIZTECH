"""BÖRÜ V6 - Alışkanlık öğrenme.

Sensör verilerinden örüntü çıkarır:
- Hangi saatte ne yapıyorsun?
- Hangi günde ne yapıyorsun?
- Hangi Wi-Fi'de ne yapıyorsun?
"""

import re
from collections import Counter
from datetime import datetime

from server.ai.core.sensor_log import get_recent

# cihaz.wifi_bilgisi() çıktısı: "📶 WiFi: <ssid> | IP: ... | Hız: ..."
_SSID = re.compile(r"WiFi:\s*([^|]+?)\s*(?:\||$)")


def wifi_adi(info: str) -> str | None:
    """Kayıttaki Wi-Fi bilgisinden ağ adını (SSID) çıkarır; yoksa None."""
    m = _SSID.search(info or "")
    return m.group(1) if m else None


def analyze(hours: int = 24 * 7) -> dict:
    """Son N saatin sensör verilerini analiz eder."""
    records = get_recent(hours=hours)
    if not records:
        return {"total": 0, "by_hour": {}, "by_day": {}, "by_type": {}, "by_wifi": {}}

    by_hour: Counter = Counter()
    by_day: Counter = Counter()
    by_type: Counter = Counter()
    by_wifi: Counter = Counter()

    for rec in records:
        try:
            ts = datetime.fromisoformat(rec["ts"])
        except (KeyError, ValueError):
            continue
        by_hour[ts.hour] += 1
        by_day[ts.strftime("%A")] += 1
        by_type[rec.get("type", "?")] += 1
        if rec.get("type") == "wifi":
            ssid = wifi_adi(rec.get("data", {}).get("info", ""))
            if ssid:
                by_wifi[ssid] += 1

    return {
        "total": len(records),
        "by_hour": dict(by_hour.most_common()),
        "by_day": dict(by_day.most_common()),
        "by_type": dict(by_type.most_common()),
        "by_wifi": dict(by_wifi.most_common()),
    }


def get_patterns() -> list[dict]:
    """Örüntüleri döndürür: en sık saatler, günler, türler."""
    a = analyze()
    patterns = []
    if a["total"] == 0:
        return patterns

    for hour, count in list(a["by_hour"].items())[:3]:
        patterns.append(
            {
                "type": "hour",
                "value": hour,
                "count": count,
                "text": f"Saat {hour:02d}:00 civarı aktifsin ({count} kayıt)",
            }
        )

    for day, count in list(a["by_day"].items())[:2]:
        patterns.append(
            {
                "type": "day",
                "value": day,
                "count": count,
                "text": f"{day} günleri daha aktifsin ({count} kayıt)",
            }
        )

    for t, count in list(a["by_type"].items())[:3]:
        patterns.append(
            {
                "type": "event_type",
                "value": t,
                "count": count,
                "text": f"En sık '{t}' türünde kayıt var ({count})",
            }
        )

    return patterns


def predict(now: datetime | None = None) -> str:
    """Şu an ne yapacağını tahmin eder."""
    now = now or datetime.now()
    a = analyze()
    if a["total"] == 0:
        return "Henüz yeterli veri yok. Biraz daha kayıt biriktirelim."

    hour = now.hour
    day = now.strftime("%A")
    hour_count = a["by_hour"].get(hour, 0)
    day_count = a["by_day"].get(day, 0)

    parts = [f"Şu an saat {hour:02d}:00, {day}."]
    if hour_count:
        parts.append(f"Bu saatte {hour_count} kez aktiftin.")
    if day_count:
        parts.append(f"{day} günleri toplam {day_count} kayıt var.")

    if hour_count >= 3:
        parts.append("Bu saatte genelde aktifsin.")
    elif hour_count == 0:
        parts.append("Bu saatte genelde aktif değilsin.")

    return " ".join(parts)
