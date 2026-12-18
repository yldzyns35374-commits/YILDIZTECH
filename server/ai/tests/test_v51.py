"""Proje yokken zip/APK isteği: BÖRÜ “yapamam” demez, zip seçtirir; sohbet seçimi."""

import pytest

from server.ai.core import cloud
from server.ai.core import proje_gelistir as pg
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML


@pytest.mark.parametrize(
    "metin",
    [
        'Android projenin zip\'ini yükle ve "bunu geliştir" ✏️',
        "zip dosyamı geliştir",
        "Zip'i düzenleyebilir misin?",
        "projemi geliştir",
        "APK yap",
        "imzalı apk yap",
        "uygulamamı apk yap",
        "bu zipten apk yap",
    ],
)
def test_zip_yonlendirmesi(metin):
    assert pg.zip_yonlendirmesi_mi(metin)


@pytest.mark.parametrize(
    "metin",
    [
        "python'da zip dosyası nasıl açılır",
        "zip nedir",
        "merhaba",
        "apk nedir",
        "bugün hava nasıl",
        "",
    ],
)
def test_zip_yonlendirmesi_degil(metin):
    assert not pg.zip_yonlendirmesi_mi(metin)


def test_yonlendirme_metni_yapamam_demez():
    m = pg.ZIP_YONLENDIRME
    assert "Zip dosyasını seç" in m and "APK" in m
    assert "mümkün değil" not in m and "bulut" not in m.lower()


def test_sistem_istemi_yetenegi_bilir():
    assert "zip" in cloud.SYSTEM_PROMPT and "APK" in cloud.SYSTEM_PROMPT
    assert "asla söyleme" in cloud.SYSTEM_PROMPT


def test_web_proje_yokken_zip_sec(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    from server.ai.interfaces import web

    class S:
        gecici = None
        yeniden = False
        sohbet_id = 77
        metin = "zip dosyamı geliştir ve apk yap"

    r = web._kod_projesi_komutu(S())
    assert r is not None and r.ek == {"zip_sec": True}
    S.metin = "merhaba"
    assert web._kod_projesi_komutu(S()) is None


def test_arayuz_zip_dugmesi_ve_secim_siniri():
    assert "son.zip_sec" in SOHBET_HTML and "Zip dosyasını seç" in SOHBET_HTML
    assert "user-select: none" in SOHBET_HTML and "selectAllChildren" in SOHBET_HTML
