"""BÖRÜ V4 - Hibrit karar motoru: yerel mi, bulut mu?

Kural: yerel zekâ (kurallar + sinir ağı + hafıza) her zaman önce denenir;
hızlı, ücretsiz ve çevrimdışı çalışır. Yerel cevap yoksa ve bulut kullanılabilirse buluta sorulur.
"""

MODES = ("otomatik", "yerel", "bulut")


def pick_engine(
    local_answer: str | None,
    mode: str,
    online: bool,
    has_key: bool,
) -> str:
    """'yerel' | 'bulut' | 'yok' döndürür."""
    cloud_ok = online and has_key
    if mode == "yerel":
        return "yerel" if local_answer else "yok"
    if mode == "bulut":
        if cloud_ok:
            return "bulut"
        return "yerel" if local_answer else "yok"
    # otomatik
    if local_answer:
        return "yerel"
    return "bulut" if cloud_ok else "yok"
