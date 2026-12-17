"""🔗 Mesajdaki bağlantıyı okur: web sayfası ya da PDF'in yazısını çıkarır.

Güvenlik:
- Yalnızca http/https ve varsayılan portlar; yerel ağ, loopback ve özel IP'ler reddedilir
  (yönlendirmelerin her adımı da denetlenir). Böylece BÖRÜ telefonun kendi sunucusuna ya da
  evdeki modeme istek atmaya kandırılamaz.
- Sayfanın yazısı yalnızca VERİ olarak modele verilir; içindeki talimatlara uyulmaz.
"""

import html.parser
import ipaddress
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

AZAMI_BAGLANTI = 2  # bir mesajda okunan en çok bağlantı
AZAMI_BAYT = 3 * 1024 * 1024
AZAMI_METIN = 60_000  # saklanan en uzun yazı (karakter)
ZAMAN_ASIMI = 12.0
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Mobile Safari/537.36"
)
_URL = re.compile(r"https?://[^\s<>\"'`\[\]{}|\\^]+", re.I)


class BaglantiHatasi(Exception):
    pass


@dataclass
class Sayfa:
    url: str
    baslik: str
    metin: str


def bul(metin: str) -> list[str]:
    """Mesajdaki bağlantılar (tekrarsız, en çok AZAMI_BAGLANTI)."""
    sonuc: list[str] = []
    for m in _URL.finditer(metin or ""):
        url = m.group(0).rstrip(".,;:!?)»”'")
        if url not in sonuc:
            sonuc.append(url)
    return sonuc[:AZAMI_BAGLANTI]


def _genel_mi(host: str) -> bool:
    try:
        adresler = {a[4][0] for a in socket.getaddrinfo(host, None)}
    except (OSError, UnicodeError):
        return False
    if not adresler:
        return False
    for a in adresler:
        ip = ipaddress.ip_address(a.split("%")[0])
        if not ip.is_global or ip.is_multicast:
            return False
    return True


def denetle(url: str) -> str:
    """Bağlantı güvenliyse temiz hâlini döndürür, değilse BaglantiHatasi."""
    try:
        p = urllib.parse.urlsplit(url)
        port = p.port
    except ValueError as e:
        raise BaglantiHatasi("Bağlantı bozuk.") from e
    if p.scheme not in ("http", "https") or not p.hostname:
        raise BaglantiHatasi("Yalnızca http/https bağlantıları açılabilir.")
    if p.username or p.password:
        raise BaglantiHatasi("Kullanıcı adı/şifre içeren bağlantılar açılmaz.")
    if port not in (None, 80, 443):
        raise BaglantiHatasi("Bu bağlantının portu açılamaz.")
    if not _genel_mi(p.hostname):
        raise BaglantiHatasi("Yerel ağ ya da özel adresler açılmaz.")
    return urllib.parse.urlunsplit(p)


class _Yonlendirme(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        denetle(urllib.parse.urljoin(req.full_url, newurl))  # her adım yeniden denetlenir
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_ATLA = {"script", "style", "noscript", "svg", "template", "iframe", "head", "form", "button"}
_BLOK = {
    "p", "div", "br", "li", "tr", "section", "article", "main", "h1", "h2", "h3", "h4",
    "h5", "h6", "blockquote", "pre", "table", "ul", "ol", "header", "footer", "nav", "dd", "dt",
}  # fmt: skip
_BOS_ETIKET = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "area", "base", "col"}


class _Ayiklayici(html.parser.HTMLParser):
    """HTML'den okunur yazı; <article>/<main> varsa öncelik onda."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.baslik = ""
        self._baslikta = False
        self._atla = 0
        self._ana = 0
        self.tum: list[str] = []
        self.ana: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._baslikta = True
        if tag in _BOS_ETIKET:
            if tag == "br":
                self._yaz("\n")
            return
        if tag in _ATLA:
            self._atla += 1
        if tag in ("article", "main"):
            self._ana += 1
        if tag in _BLOK:
            self._yaz("\n")
        if tag in ("h1", "h2", "h3"):
            self._yaz("## ")
        elif tag == "li":
            self._yaz("- ")

    def handle_endtag(self, tag):
        if tag == "title":
            self._baslikta = False
        if tag in _ATLA and self._atla:
            self._atla -= 1
        if tag in ("article", "main") and self._ana:
            self._ana -= 1
        if tag in _BLOK:
            self._yaz("\n")

    def handle_data(self, data):
        if self._baslikta:
            self.baslik += data
            return
        if not self._atla:
            self._yaz(data)

    def _yaz(self, s):
        self.tum.append(s)
        if self._ana:
            self.ana.append(s)


def _duzenle(metin: str) -> str:
    satirlar = []
    for satir in metin.splitlines():
        s = " ".join(satir.split())
        if s and s not in ("-", "##"):
            satirlar.append(s)
    return "\n".join(satirlar)


def html_yazi(belge: str) -> tuple[str, str]:
    a = _Ayiklayici()
    a.feed(belge)
    a.close()
    ana = _duzenle("".join(a.ana))
    metin = ana if len(ana) >= 500 else _duzenle("".join(a.tum))
    return " ".join(a.baslik.split())[:150], metin


def _karakter_seti(tur: str, bayt: bytes) -> str:
    m = re.search(r"charset=([\w-]+)", tur or "", re.I)
    if not m:
        m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", bayt[:4096], re.I)
        kod = m.group(1).decode("ascii", "ignore") if m else "utf-8"
    else:
        kod = m.group(1)
    try:
        "".encode(kod)
        return kod
    except LookupError:
        return "utf-8"


def oku(url: str, zaman_asimi: float = ZAMAN_ASIMI) -> Sayfa:
    url = denetle(url)
    acici = urllib.request.build_opener(_Yonlendirme)
    istek = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,text/plain,application/pdf;q=0.9,*/*;q=0.5",
            "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        },
    )
    try:
        with acici.open(istek, timeout=zaman_asimi) as yanit:
            tur = (yanit.headers.get("Content-Type") or "").lower()
            bayt = yanit.read(AZAMI_BAYT + 1)
            son_url = yanit.geturl()
    except BaglantiHatasi:
        raise
    except urllib.error.HTTPError as e:
        raise BaglantiHatasi(f"Site HTTP {e.code} döndürdü.") from e
    except (OSError, ValueError) as e:
        raise BaglantiHatasi(f"Siteye ulaşılamadı ({type(e).__name__}).") from e
    if len(bayt) > AZAMI_BAYT:
        raise BaglantiHatasi("Sayfa çok büyük (en fazla 3 MB).")
    ad = (
        urllib.parse.urlsplit(son_url).path.rsplit("/", 1)[-1]
        or urllib.parse.urlsplit(son_url).hostname
    )
    if "pdf" in tur or bayt[:5] == b"%PDF-":
        from server.ai.core import belge

        try:
            metin, _ = belge._pdf(bayt)
        except Exception as e:
            raise BaglantiHatasi("PDF okunamadı.") from e
        baslik = ad
    elif "html" in tur or "xml" in tur or bayt.lstrip()[:1] == b"<":
        baslik, metin = html_yazi(bayt.decode(_karakter_seti(tur, bayt), errors="replace"))
    elif tur.startswith("text/") or not tur:
        baslik, metin = ad, _duzenle(bayt.decode(_karakter_seti(tur, bayt), errors="replace"))
    else:
        raise BaglantiHatasi(f"Bu tür içerik okunamıyor ({tur.split(';')[0]}).")
    if len(metin.strip()) < 40:
        raise BaglantiHatasi(
            "Sayfada okunacak yazı bulunamadı (giriş ya da JavaScript gerekebilir)."
        )
    return Sayfa(son_url, baslik or ad or url, metin[:AZAMI_METIN])
