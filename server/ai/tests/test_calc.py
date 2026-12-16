import pytest

from server.ai.core.calc import calculate
from server.ai.core.entities import extract_city


@pytest.mark.parametrize(
    "text,expected",
    [
        ("5 + 3", "5 + 3 = 8"),
        ("10 / 4", "10 / 4 = 2.5"),
        ("7 x 6 kaç eder?", "7 * 6 = 42"),
        ("2,5 + 1", "2.5 + 1 = 3.5"),
        ("4 / 0", "4 / 0 = Sıfıra bölünemez!"),
    ],
)
def test_calculate(text, expected):
    assert calculate(text) == expected


@pytest.mark.parametrize("text", ["tarih 2026-12-13 nedir", "merhaba 5", "ali 3 + 4 veli", ""])
def test_calculate_rejects_non_math(text):
    assert calculate(text) is None


@pytest.mark.parametrize(
    "text,city",
    [
        ("eskişehir hava nasıl", "eskişehir"),
        ("Isparta hava nasıl", "ısparta"),
        ("Ankara'da hava nasıl", "ankara"),
        ("istanbulda hava", "istanbul"),
        ("devam et hava durumu", None),
        ("bugün hava nasıl", None),
    ],
)
def test_extract_city(text, city):
    assert extract_city(text) == city
