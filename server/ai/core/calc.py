"""Basit hesaplama: yalnızca metnin tamamı bir işlemse çalışır (tarihlerle karışmaz)."""

import re

MATH_PATTERN = re.compile(
    r"^(-?\d+(?:[.,]\d+)?)\s*([+\-*/x×÷])\s*(-?\d+(?:[.,]\d+)?)"
    r"\s*(?:=|\?|kaç eder\??|kaçtır\??|nedir\??)?$",
    re.IGNORECASE,
)


def _fmt(n: float) -> str:
    return str(int(n)) if n == int(n) else str(round(n, 6))


def calculate(text: str) -> str | None:
    """'5 + 3' -> '5 + 3 = 8'; işlem değilse None."""
    m = MATH_PATTERN.match(text.strip())
    if not m:
        return None
    a = float(m.group(1).replace(",", "."))
    b = float(m.group(3).replace(",", "."))
    op = {"x": "*", "×": "*", "÷": "/"}.get(m.group(2).lower(), m.group(2))
    if op == "/" and b == 0:
        return f"{_fmt(a)} / 0 = Sıfıra bölünemez!"
    result = {"+": a + b, "-": a - b, "*": a * b}.get(op) if op != "/" else a / b
    return f"{_fmt(a)} {op} {_fmt(b)} = {_fmt(result)}"
