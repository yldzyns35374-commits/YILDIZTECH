"""🔗 Bağlantı okuma (SSRF korumalı) ve 📊 tablo grafiği (sayfa)."""

import base64
import io
import socket
import urllib.error

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import baglanti, boru_brain
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

H = {"Authorization": "Basic " + base64.b64encode(b"sahip:sifre").decode()}

SAYFA = (
    "<html><head><title>Kelebekler | Doğa</title><style>.x{}</style>"
    "<script>alert('gizli')</script></head><body><nav>Menü Giriş</nav>"
    "<article><h1>Kelebeklerin Göçü</h1><p>"
    + "Kral kelebekleri her yıl binlerce kilometre göç eder. " * 12
    + "</p><ul><li>Birinci madde</li><li>İkinci &amp; son</li></ul></article>"
    "<footer>Telif</footer></body></html>"
)


def _adres(ip):
    def sahte(host, *a, **k):
        if isinstance(ip, Exception):
            raise ip
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0))]

    return sahte


class _Yanit(io.BytesIO):
    def __init__(self, govde: bytes, tur: str, url: str):
        super().__init__(govde)
        self.headers = {"Content-Type": tur}
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class _Acici:
    def __init__(self, yanit=None, hata=None):
        self.yanit, self.hata, self.istekler = yanit, hata, []

    def open(self, istek, timeout=None):
        self.istekler.append(istek)
        if self.hata:
            raise self.hata
        return self.yanit


@pytest.fixture
def genel(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", _adres("93.184.216.34"))


def _acici(monkeypatch, **k):
    a = _Acici(**k)
    monkeypatch.setattr(baglanti.urllib.request, "build_opener", lambda *h: a)
    return a


def test_bul():
    m = "Şuna bak: https://ornek.com/a?b=1, sonra (http://x.org/y). Bir de https://ornek.com/a?b=1"
    assert baglanti.bul(m) == ["https://ornek.com/a?b=1", "http://x.org/y"]
    assert baglanti.bul("bağlantı yok ftp://a.com") == []
    assert len(baglanti.bul("https://a.com https://b.com https://c.com")) == 2


@pytest.mark.parametrize(
    "url,ip,mesaj",
    [
        ("ftp://ornek.com/x", "93.184.216.34", "http/https"),
        ("file:///etc/passwd", "93.184.216.34", "http/https"),
        ("http://kul:sifre@ornek.com/", "93.184.216.34", "şifre"),
        ("http://ornek.com:8080/", "93.184.216.34", "port"),
        ("http://ornek.com:99999/", "93.184.216.34", "bozuk"),
        ("http://localhost/", "127.0.0.1", "Yerel"),
        ("http://modem/", "192.168.1.1", "Yerel"),
        ("http://10.0.0.5/", "10.0.0.5", "Yerel"),
        ("http://169.254.169.254/latest", "169.254.169.254", "Yerel"),
        ("http://[::1]/", "::1", "Yerel"),
        ("http://yok.invalid/", OSError("yok"), "Yerel"),
    ],
)
def test_denetle_reddeder(monkeypatch, url, ip, mesaj):
    monkeypatch.setattr(socket, "getaddrinfo", _adres(ip))
    with pytest.raises(baglanti.BaglantiHatasi, match=mesaj):
        baglanti.denetle(url)


def test_denetle_genel(genel):
    assert baglanti.denetle("https://ornek.com/yol?q=1") == "https://ornek.com/yol?q=1"
    assert baglanti.denetle("http://ornek.com:80/") == "http://ornek.com:80/"


def test_yonlendirme_ozel_adrese_engellenir(monkeypatch):
    adresler = {"ornek.com": "93.184.216.34", "ic.local": "192.168.0.10"}
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda h, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (adresler[h], 0))],
    )
    y = baglanti._Yonlendirme()
    istek = baglanti.urllib.request.Request("https://ornek.com/a")
    with pytest.raises(baglanti.BaglantiHatasi, match="Yerel"):
        y.redirect_request(istek, None, 302, "Found", {}, "http://ic.local/admin")
    yeni = y.redirect_request(istek, None, 302, "Found", {}, "https://ornek.com/b")
    assert yeni.full_url == "https://ornek.com/b"


def test_html_yazi():
    baslik, metin = baglanti.html_yazi(SAYFA)
    assert baslik == "Kelebekler | Doğa"
    assert "## Kelebeklerin Göçü" in metin and "- İkinci & son" in metin
    assert "alert" not in metin and ".x{}" not in metin
    assert "Menü" not in metin and "Telif" not in metin  # article yeterince uzun
    _, kisa = baglanti.html_yazi("<body><nav>Menü</nav><main><p>kısa</p></main></body>")
    assert "Menü" in kisa  # ana bölüm kısaysa tüm sayfa


def test_oku_html(monkeypatch, genel):
    a = _acici(
        monkeypatch,
        yanit=_Yanit(SAYFA.encode("utf-8"), "text/html; charset=utf-8", "https://ornek.com/k"),
    )
    s = baglanti.oku("https://ornek.com/k")
    assert s.baslik == "Kelebekler | Doğa" and "göç eder" in s.metin
    assert s.url == "https://ornek.com/k"
    assert "Mozilla" in a.istekler[0].get_header("User-agent")


def test_oku_karakter_seti(monkeypatch, genel):
    govde = ("<meta charset='windows-1254'><p>" + "Çiğdem şöyle ağır. " * 5 + "</p>").encode(
        "cp1254"
    )
    _acici(monkeypatch, yanit=_Yanit(govde, "text/html", "https://ornek.com/"))
    assert "Çiğdem şöyle" in baglanti.oku("https://ornek.com/").metin


def test_oku_duz_yazi_ve_pdf(monkeypatch, genel):
    _acici(monkeypatch, yanit=_Yanit(("satır " * 30).encode(), "text/plain", "https://o.com/n.txt"))
    s = baglanti.oku("https://o.com/n.txt")
    assert s.baslik == "n.txt" and s.metin.startswith("satır")
    monkeypatch.setattr("server.ai.core.belge._pdf", lambda b: ("PDF içeriği " * 10, 2))
    _acici(monkeypatch, yanit=_Yanit(b"%PDF-1.4 ...", "application/pdf", "https://o.com/r.pdf"))
    s = baglanti.oku("https://o.com/r.pdf")
    assert s.baslik == "r.pdf" and "PDF içeriği" in s.metin


@pytest.mark.parametrize(
    "k,mesaj",
    [
        ({"hata": urllib.error.HTTPError("u", 404, "yok", {}, None)}, "HTTP 404"),
        ({"hata": urllib.error.URLError("dns")}, "ulaşılamadı"),
        ({"hata": baglanti.BaglantiHatasi("Yerel ağ")}, "Yerel ağ"),
        ({"yanit": _Yanit(b"\x89PNG....", "image/png", "https://o.com/r.png")}, "image/png"),
        ({"yanit": _Yanit(b"<html><body></body></html>", "text/html", "https://o.com")}, "yazı"),
        ({"yanit": _Yanit(b"a" * (3 * 1024 * 1024 + 2), "text/plain", "https://o.com")}, "büyük"),
    ],
)
def test_oku_hatalar(monkeypatch, genel, k, mesaj):
    _acici(monkeypatch, **k)
    with pytest.raises(baglanti.BaglantiHatasi, match=mesaj):
        baglanti.oku("https://o.com/x")


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: ("Normal cevap", ""))
    belge_cagrilari = []

    def sahte_belge(history, baglam, **k):
        belge_cagrilari.append((history[-1][1], baglam))
        return "Sayfaya göre kelebekler göç eder.", ""

    monkeypatch.setattr(boru_brain, "belge_cevabi", sahte_belge)
    okunanlar = []

    def sahte_oku(url):
        okunanlar.append(url)
        if "bozuk" in url:
            raise baglanti.BaglantiHatasi("Site HTTP 404 döndürdü.")
        if "patlak" in url:
            raise RuntimeError("beklenmedik")
        return baglanti.Sayfa(url, "Kelebekler", "Kral kelebekleri göç eder. " * 20)

    monkeypatch.setattr(baglanti, "oku", sahte_oku)
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client(), okunanlar, belge_cagrilari, b


def test_baglanti_sohbette_okunur(ortam):
    c, okunanlar, belge_cagrilari, _ = ortam
    r = c.post("/ask", json={"text": "https://ornek.com/kelebek", "sohbet": None}, headers=H)
    j = r.get_json()
    assert okunanlar == ["https://ornek.com/kelebek"]
    assert j["baglanti"] == [{"url": "https://ornek.com/kelebek", "baslik": "Kelebekler"}]
    assert "göç eder" in j["reply"] and "bağlantıdaki sayfaya" in j["reply"]
    soru, baglam = belge_cagrilari[-1]
    assert "özetle" in soru and "Kral kelebekleri" in baglam
    sid = j["sohbet"]
    belgeler = c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["belgeler"]
    assert belgeler[0]["ad"] == "🔗 Kelebekler"
    # kayıtlı mesaj kullanıcının yazdığıdır (özet isteği eklenmez)
    mesajlar = SohbetDeposu().mesajlar(sid)
    assert mesajlar[0]["metin"] == "https://ornek.com/kelebek"
    # takip sorusu yeniden indirmeden belgeden cevaplanır
    r = c.post("/ask", json={"text": "kaç km göç ediyorlar", "sohbet": sid}, headers=H)
    assert len(okunanlar) == 1 and belge_cagrilari[-1][0] == "kaç km göç ediyorlar"
    assert "baglanti" not in r.get_json()


def test_baglanti_sorulu_mesaj(ortam):
    c, _, belge_cagrilari, _ = ortam
    c.post(
        "/ask",
        json={"text": "https://ornek.com/k bu sayfada kaç tür var?", "sohbet": None},
        headers=H,
    )
    assert belge_cagrilari[-1][0] == "https://ornek.com/k bu sayfada kaç tür var?"


def test_baglanti_acilamazsa(ortam):
    c, _, belge_cagrilari, _ = ortam
    r = c.post("/ask", json={"text": "https://bozuk.com/x özetle", "sohbet": None}, headers=H)
    j = r.get_json()
    assert j["reply"].startswith("🔗 Bağlantıyı açamadım: Site HTTP 404")
    assert j["baglanti"] == [] and j["baglanti_hata"][0]["url"] == "https://bozuk.com/x"
    assert not belge_cagrilari
    r = c.post("/ask", json={"text": "https://patlak.com", "sohbet": None}, headers=H)
    assert "Sayfa okunamadı" in r.get_json()["reply"]
    # biri açılır biri açılmazsa açılandan cevap + hata bilgisi
    r = c.post(
        "/ask", json={"text": "https://bozuk.com https://iyi.com", "sohbet": None}, headers=H
    )
    j = r.get_json()
    assert len(j["baglanti"]) == 1 and len(j["baglanti_hata"]) == 1 and belge_cagrilari


def test_baglanti_okunmayan_durumlar(ortam, monkeypatch):
    c, okunanlar, _, b = ortam
    # sohbetsiz istek
    c.post("/ask", json={"text": "https://ornek.com"}, headers=H)
    # komut
    c.post("/ask", json={"text": "öğret: site = https://ornek.com", "sohbet": None}, headers=H)
    # yerel mod
    b.mode = "yerel"
    c.post("/ask", json={"text": "https://ornek.com", "sohbet": None}, headers=H)
    b.mode = "otomatik"
    # anahtar yok
    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.setattr(web.cloud, "get_api_key", lambda: None)
    c.post("/ask", json={"text": "https://ornek.com", "sohbet": None}, headers=H)
    assert okunanlar == []


def test_baglanti_akista_durum(ortam):
    c, _, _, _ = ortam
    r = c.post("/ask/akis", json={"text": "https://ornek.com", "sohbet": None}, headers=H)
    govde = r.get_data(as_text=True)
    assert "🔗 Bağlantıyı okuyorum" in govde and '"baglanti"' in govde


def test_sayfa_baglanti_ve_grafik():
    for parca in ("baglantiCipi", "grafikCiz", "📊", "tabloVerisi", "son.baglanti"):
        assert parca in SOHBET_HTML, parca
