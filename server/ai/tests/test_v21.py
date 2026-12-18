"""Sohbet sayfası: tablo/formül görünümü, yazı boyutu, Android paylaşımı (sayfa içeriği)."""

import base64

import pytest

from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

BASIC = "Basic " + base64.b64encode(b"sahip:sifre").decode()


@pytest.fixture
def istemci(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    return web.app.test_client()


def test_sayfada_yeni_ozellikler(istemci):
    html = istemci.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert 'id="yazi-boyutu"' in html and "boru_yazi_boyutu" in html
    assert "function tabloYap" in html and "blockquote" in html
    assert "function latexDuz" in html and "'×'" in html
    assert "paylasilanAl" in html and "__boruPaylasilanVar" in html
    assert 'capture="environment"' in html and "/v1/oneriler" in html


def test_sayfa_betigi_python_kacislari_dogru(istemci):
    """JS düzenli ifadeleri Python dizesinde çift ters bölüyle yazılmalı (tek bölü kaybolur)."""
    html = istemci.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert r"/\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}/g" in html
    assert r"const satirlar = matematik(parca).split('\n');" in html
