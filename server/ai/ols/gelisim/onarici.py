"""Yama üretici: bir bulgudan dar kapsamlı, belirlenimci (deterministic) bir düzeltme üretir.

Dil modeli kullanılmaz; her onarım türü tek ve denetlenebilir bir dönüşümdür:
- bicim: satır sonu boşlukları, CRLF, dosya sonu satır sonu
- eksik_import: `import modul` ekler (yalnızca standart kütüphane)
- sozdizimi: "expected ':'" hatasında satır sonuna ':' ekler
- yazim: tek bir adı (token düzeyinde, yalnızca o satırda) benzer tanımlı adla değiştirir

Üretilen yama ayrıştırılamıyorsa (ast) üretilmez. Uygulanıp uygulanmayacağına politika,
yalıtılmış deneme ve gerekirse sahip karar verir.
"""

import ast
import difflib
import hashlib
import io
import tokenize
from dataclasses import dataclass
from pathlib import Path

from server.ai.ols.gelisim.analiz import Bulgu

_BLOK_BASLARI = ("def ", "async def ", "class ", "if ", "elif ", "else", "for ", "async for ",
                 "while ", "try", "except", "finally", "with ", "async with ", "match ", "case ")  # fmt: skip


def ozet(metin: str) -> str:
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


@dataclass
class Yama:
    dosya: str
    tur: str
    aciklama: str
    eski: str
    yeni: str
    bulgu: Bulgu

    @property
    def eski_ozet(self) -> str:
        return ozet(self.eski)

    @property
    def yeni_ozet(self) -> str:
        return ozet(self.yeni)

    @property
    def fark(self) -> str:
        return "".join(
            difflib.unified_diff(
                self.eski.splitlines(keepends=True),
                self.yeni.splitlines(keepends=True),
                fromfile=f"a/{self.dosya}",
                tofile=f"b/{self.dosya}",
            )
        )


def _ayristirilir(kaynak: str) -> bool:
    try:
        ast.parse(kaynak)
        return True
    except SyntaxError:
        return False


def _bicim(kaynak: str) -> tuple[str, str] | None:
    yeni = kaynak.replace("\r\n", "\n")
    yeni = "\n".join(s.rstrip() for s in yeni.split("\n"))
    yeni = yeni.rstrip("\n") + "\n" if yeni.strip() else ""
    return (
        (yeni, "biçim düzeltildi (satır sonu boşlukları / satır sonları)")
        if yeni != kaynak
        else None
    )


def _eksik_import(kaynak: str, modul: str) -> tuple[str, str] | None:
    agac = ast.parse(kaynak)
    if any(
        isinstance(d, ast.Import) and any(a.name.split(".")[0] == modul for a in d.names)
        for d in agac.body
    ):
        return None
    # En üst düzeydeki son importtan sonra; yoksa belge dizgesinden ve __future__ sonrasına
    ekle_sonra, import_var = 0, False
    for d in agac.body:
        if isinstance(d, ast.Import | ast.ImportFrom):
            ekle_sonra, import_var = d.end_lineno, True
        elif ekle_sonra == 0 and isinstance(d, ast.Expr) and isinstance(d.value, ast.Constant):
            ekle_sonra = d.end_lineno
        else:
            break
    satirlar = kaynak.splitlines(keepends=True)
    if ekle_sonra and satirlar and not satirlar[ekle_sonra - 1].endswith("\n"):
        satirlar[ekle_sonra - 1] += "\n"
    # Belge dizgesinden sonraki ilk import bir boş satırla ayrılır
    satirlar.insert(
        ekle_sonra, f"import {modul}\n" if import_var or not ekle_sonra else f"\nimport {modul}\n"
    )
    return "".join(satirlar), f"eksik `import {modul}` eklendi"


def _iki_nokta(kaynak: str, satir_no: int) -> tuple[str, str] | None:
    satirlar = kaynak.splitlines(keepends=True)
    if not 1 <= satir_no <= len(satirlar):
        return None
    satir = satirlar[satir_no - 1]
    govde = satir.rstrip("\r\n")
    son = satir[len(govde) :]
    kod, yorum = govde, ""
    if "#" in govde:  # basit: dizge içindeki # nadir; sonuç ast ile doğrulanır
        kod, yorum = govde.split("#", 1)
        yorum = "  #" + yorum
    if not kod.strip().startswith(_BLOK_BASLARI) or kod.rstrip().endswith(":"):
        return None
    satirlar[satir_no - 1] = kod.rstrip() + ":" + yorum + son
    return "".join(satirlar), f"{satir_no}. satırın sonuna eksik ':' eklendi"


def _yazim(kaynak: str, satir_no: int, yanlis: str, dogru: str) -> tuple[str, str] | None:
    try:
        tokenlar = list(tokenize.generate_tokens(io.StringIO(kaynak).readline))
    except (tokenize.TokenError, SyntaxError):
        return None
    hedef = [
        t
        for t in tokenlar
        if t.type == tokenize.NAME and t.string == yanlis and t.start[0] == satir_no
    ]
    if not hedef:
        return None
    satirlar = kaynak.splitlines(keepends=True)
    satir = satirlar[satir_no - 1]
    for t in reversed(hedef):  # sütunlar kaymasın diye sondan başa
        bas, son = t.start[1], t.end[1]
        satir = satir[:bas] + dogru + satir[son:]
    satirlar[satir_no - 1] = satir
    return "".join(satirlar), f"{satir_no}. satırda '{yanlis}' → '{dogru}'"


def yama_uret(kok: Path, bulgu: Bulgu) -> Yama | None:
    """Bulgu için yama üretir; güvenli bir onarım yoksa None."""
    yol = Path(kok) / bulgu.dosya
    try:
        eski = yol.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None

    sonuc: tuple[str, str] | None = None
    if bulgu.tur == "bicim":
        sonuc = _bicim(eski)
    elif bulgu.tur == "eksik_import" and _ayristirilir(eski):
        sonuc = _eksik_import(eski, bulgu.ayrinti["modul"])
    elif bulgu.tur == "sozdizimi" and "expected ':'" in bulgu.mesaj:
        sonuc = _iki_nokta(eski, bulgu.satir)
    elif bulgu.tur == "yazim":
        sonuc = _yazim(eski, bulgu.satir, bulgu.ayrinti["yanlis"], bulgu.ayrinti["dogru"])

    if sonuc is None:
        return None
    yeni, aciklama = sonuc
    if yeni == eski or not _ayristirilir(yeni):
        return None
    return Yama(bulgu.dosya, bulgu.tur, aciklama, eski, yeni, bulgu)
