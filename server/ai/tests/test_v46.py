"""BÖRÜ Video 0.11: aynala / baş aşağı, renk geçişi (renk ana karesi), üst videoda tam ekran geçişi."""

from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet
from server.ai.tests import test_yetenekler as ty

KOK = Path(__file__).resolve().parents[3]
beyin = ty.beyin
ortam = ty.ortam
JAVA = KOK / "android/video/src/main/java/tech/yildiz/boru/video"


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("videoyu aynala", {"ayna": "yatay"}),
        ("videoyu ayna görüntüsü yap", {"ayna": "yatay"}),
        ("videoyu dikey çevir", {"ayna": "dikey"}),
        ("videoyu baş aşağı aynala", {"ayna": "dikey"}),
        ("videoyu sağa döndür ve aynala", {"ayna": "yatay", "dondur": 90}),
        ("videoya ayna efekti uygula", {"efekt": "ayna"}),  # eski efekt bozulmadı
        ("videoyu ters çevir", {"dondur": 180}),
    ],
)
def test_aynala(metin, beklenen):
    assert coz(metin) == beklenen


@pytest.mark.parametrize(
    "metin, gecis",
    [
        ("videoyu siyah beyazdan renkliye geçir", "sb_renkli"),
        ("videoda renk siyah beyazdan renkliye geçsin", "sb_renkli"),
        ("videoyu akşama doğru karart", "aksam"),
        ("videoyu gün batımına doğru değiştir", "aksam"),
    ],
)
def test_renk_gecisi(metin, gecis):
    a = coz(metin)
    assert a["renk_gecisi"] == gecis and "filtre" not in a
    assert any("Renk geçişi" in s for s in ozet(a))


def test_siyah_beyaz_filtre_hala_calisir():
    assert coz("videoyu siyah beyaz yap") == {"filtre": "siyah_beyaz"}


def test_java_modeli_ve_disa_aktarma():
    klip = _oku("Klip.java")
    assert "boolean aynaYatay, aynaDikey" in klip and "float[] ayarSon" in klip
    for anahtar in ('"aynaY"', '"aynaD"', '"ayarSon"'):
        assert klip.count(anahtar) >= 2, anahtar  # hem yazılır hem okunur
    assert "k.ayarSon = ayarSon == null ? null : ayarSon.clone()" in klip
    disari = _oku("Disari.java")
    assert "setScale(k.aynaYatay ? -1f : 1f, k.aynaDikey ? -1f : 1f)" in disari
    assert "Renk.gecisEfekti(" in disari
    assert "RgbMatrix) (t, hdr) -> k.renkMatrisi(s.yerel(t)" in _oku("Renk.java")
    oniz = _oku("Onizleyici.java")
    assert "k.aynaYatay ? -1 : 1" in oniz and "renkUygula(k, (konum - bas)" in oniz


def test_java_arayuz_ve_boru_eylemleri():
    ana = _oku("AnaEkran.java")
    for metin in ("↔️ Aynala", "↕️ Baş aşağı", "◆ Renk geçişi ekle", "◆ Bitiş",
                  "⛶ Tam ekrana büyü", "⤡ Tam ekrandan küçül"):  # fmt: skip
        assert metin in ana, metin
    assert '"yatay".equals(a.optString("ayna"))' in ana
    assert 'a.optString("renk_gecisi")' in ana
    assert "static void tamEkranGecisi" in _oku("UstKatman.java")


@pytest.mark.parametrize(
    "soru", ["seni kim geliştirdi", "Seni kim yaptı?", "geliştiricin kim", "geliştiricisi kim"]
)
def test_gelistirici_yunex(soru, beyin):
    b, m = beyin
    r = b.handle(soru)
    assert "Yunex" in r.text and m.mesajlar is None  # model çağrılmadı


def test_gelistirici_sorusu_baska_soruyu_yakalamaz():
    from server.ai.core.boru_brain import _GELISTIRICI_SORUSU as R

    assert not R.search("python'u kim geliştirdi")


def test_imzalarda_gelistirici():
    from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

    assert "Geliştirici: <b>Yunex Teknoloji</b>" in SOHBET_HTML
    assert "Geliştirici: Yunex Teknoloji" in _oku("AnaEkran.java")
