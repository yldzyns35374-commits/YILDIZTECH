"""🎬 BÖRÜ Video 0.4.0: basit önizlemede fotoğraf + müzik oynatma, müzik bölümü seçme, yeni efektler."""

import re
from pathlib import Path

import pytest

from server.ai.core import video_duzen
from server.ai.core.video_duzen import coz

KOK = Path(__file__).resolve().parents[3]
JAVA = KOK / "android/video/src/main/java/tech/yildiz/boru/video"


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


def test_basit_onizleme_fotograf_ve_muzik_oynatir():
    o = _oku("Onizleyici.java")
    # fotoğrafta oynat tuşu artık çalışır: zaman sayacı ilerler, klip bitince sıradakine geçilir
    assert "if (k.resim) {\n            konum += gecen;" in o
    assert "private void sonrakiKlip()" in o
    # müzik basit önizlemede de çalar, seçilen bölümde kalır
    assert "private void muzikHazirla()" in o and "proje.muzikSonMs(" in o
    # neden basit önizleme: kullanıcıya gösterilebilir
    assert "String basitNeden()" in o
    assert "onizleyici.basitNeden()" in _oku("AnaEkran.java")


def test_muzik_bolumu_secilir_ve_disa_aktarilir():
    p = _oku("Proje.java")
    for alan in ("muzikBasMs", "muzikBitisMs", '"muzikBas"', '"muzikBitis"'):
        assert alan in p
    d = _oku("Disari.java")
    assert "setStartPositionMs(p.muzikBasMs)" in d and "setEndPositionMs(p.muzikBitisMs)" in d
    ana = _oku("AnaEkran.java")
    assert "▶ Bu bölümü dinle" in ana and "Videoya sığdır" in ana


def test_yeni_efektler_uygulamada_ve_bordu():
    ef = _oku("Efektler.java")
    kimlikler = re.findall(r'"(\w+)"', re.search(r"EFEKTLER = \{([^}]*)\}", ef).group(1))
    assert len(kimlikler) >= 15
    adlar = re.findall(r'"([^"]+)"', re.search(r"EFEKT_ADLARI = \{([^}]*)\}", ef).group(1))
    aciklamalar = re.findall(
        r'"([^"]*)"', re.search(r"EFEKT_ACIKLAMALARI = \{([^}]*)\}", ef).group(1)
    )
    assert len(kimlikler) == len(adlar) == len(aciklamalar)
    assert set(kimlikler) == {"yok", *video_duzen.EFEKTLER}
    assert set(video_duzen.EFEKTLER) == set(video_duzen.EFEKT_ADLARI)


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("videoya flaş efekti ekle", {"efekt": "flas"}),
        ("videoya eski film efekti ekle", {"efekt": "eski_film"}),
        ("videoyu eski film gibi yap", {"filtre": "soluk"}),
        ("videoya kalp atışı efekti ekle", {"efekt": "kalp_atisi"}),
        ("videoya renk döngüsü efekti ekle", {"efekt": "renk_dongu"}),
        ("videoya zıplama efekti ekle", {"efekt": "zipla"}),
        (
            "fotoğraflarımdan video yap, sağa kayma efekti ekle",
            {"slayt": True, "efekt": "saga_kay"},
        ),
    ],
)
def test_yeni_efektler_sozle(metin, beklenen):
    assert coz(metin) == beklenen


def test_tum_kliplere_uygula():
    ana = _oku("AnaEkran.java")
    assert ana.count("Tüm kliplere uygula") >= 2
