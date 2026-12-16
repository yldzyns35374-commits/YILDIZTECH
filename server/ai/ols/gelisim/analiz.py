"""Kod tarayıcı ve hata dedektörü (yalnızca standart kütüphane: Termux/Android'de de çalışır).

Bulgu kaynakları:
1. Statik tarama: sözdizimi hataları, eksik standart kütüphane importları, olası yazım hataları
   (tanımsız ad, tanımlı bir ada çok benziyor), biçim sorunları.
2. Çalışma zamanı: `hatalar` tablosundaki yığın izleri ve günlük dosyalarındaki traceback'ler.

Analiz kodu ÇALIŞTIRMAZ; yalnızca okur (ast, tokenize).
"""

import ast
import builtins
import difflib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from server.ai.ols.gelisim.politika import IZINLI_KOK, YolHatasi, proje_yolu

AZAMI_DOSYA_BAYT = 500_000
_YERLESIK = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__path__"}
_ATLA = ("__pycache__", ".venv", "venv", "build", "dist", ".git")


@dataclass
class Bulgu:
    tur: str  # sozdizimi | eksik_import | yazim | bicim | calisma_zamani
    dosya: str  # proje köküne göre
    satir: int
    mesaj: str
    ayrinti: dict = field(default_factory=dict)

    @property
    def anahtar(self) -> tuple:
        return (self.tur, self.dosya, self.satir, self.mesaj)


# ------------------------------------------------------------------ statik tarama
class _Adlar(ast.NodeVisitor):
    """Modülde bağlanan (tanımlanan) ve yüklenen adlar (kapsam ayrımı yapmadan, temkinli)."""

    def __init__(self):
        self.baglanan: set[str] = set()
        self.yuklenen: list[tuple[str, int, int, bool]] = []  # ad, satır, sütun, öznitelik tabanı
        self.yildiz = False
        self.dinamik = False  # globals()/exec/__getattr__: tanımsız ad tespiti güvenilmez

    def visit_Import(self, n):
        for a in n.names:
            self.baglanan.add((a.asname or a.name).split(".")[0])

    def visit_ImportFrom(self, n):
        for a in n.names:
            if a.name == "*":
                self.yildiz = True
            self.baglanan.add(a.asname or a.name)

    def _tanim(self, n):
        self.baglanan.add(n.name)
        if n.name == "__getattr__":
            self.dinamik = True
        self.generic_visit(n)

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _tanim

    def visit_arg(self, n):
        self.baglanan.add(n.arg)

    def visit_Name(self, n):
        if isinstance(n.ctx, ast.Store | ast.Del):
            self.baglanan.add(n.id)
        else:
            self.yuklenen.append((n.id, n.lineno, n.col_offset, False))
            if n.id in ("globals", "locals", "exec", "eval", "vars"):
                self.dinamik = True

    def visit_Attribute(self, n):
        if isinstance(n.value, ast.Name) and isinstance(n.value.ctx, ast.Load):
            self.yuklenen.append((n.value.id, n.value.lineno, n.value.col_offset, True))
            return
        self.generic_visit(n)

    def visit_ExceptHandler(self, n):
        if n.name:
            self.baglanan.add(n.name)
        self.generic_visit(n)

    def visit_MatchAs(self, n):
        if n.name:
            self.baglanan.add(n.name)
        self.generic_visit(n)

    def visit_Global(self, n):
        self.baglanan.update(n.names)

    visit_Nonlocal = visit_Global

    def visit_alias(self, n):  # pragma: no cover - Import/ImportFrom zaten işler
        pass


def kaynak_tara(goreli: str, kaynak: str) -> list[Bulgu]:
    """Tek dosyanın kaynağını tarar."""
    bulgular = _bicim_bulgulari(goreli, kaynak)
    try:
        agac = ast.parse(kaynak, filename=goreli)
    except SyntaxError as e:
        bulgular.append(
            Bulgu(
                "sozdizimi",
                goreli,
                e.lineno or 1,
                e.msg,
                {"sutun": e.offset or 0, "metin": (e.text or "").rstrip("\n")},
            )
        )
        return bulgular

    adlar = _Adlar()
    adlar.visit(agac)
    if adlar.yildiz or adlar.dinamik:
        return bulgular  # tanımsız ad analizi bu dosyada güvenilir değil
    bilinen = adlar.baglanan | _YERLESIK
    goruldu: set[str] = set()
    for ad, satir, sutun, oznitelik in adlar.yuklenen:
        if ad in bilinen or ad in goruldu:
            continue
        goruldu.add(ad)
        if oznitelik and ad in sys.stdlib_module_names and not ad.startswith("_"):
            bulgular.append(
                Bulgu("eksik_import", goreli, satir, f"'{ad}' içe aktarılmamış", {"modul": ad})
            )
            continue
        benzer = difflib.get_close_matches(ad, sorted(adlar.baglanan | _YERLESIK), n=2, cutoff=0.8)
        if len(benzer) == 1:
            bulgular.append(
                Bulgu(
                    "yazim",
                    goreli,
                    satir,
                    f"'{ad}' tanımsız; '{benzer[0]}' mi demek istedin?",
                    {"yanlis": ad, "dogru": benzer[0], "sutun": sutun},
                )
            )
    return bulgular


def _bicim_bulgulari(goreli: str, kaynak: str) -> list[Bulgu]:
    sorunlar = []
    if "\r\n" in kaynak:
        sorunlar.append("CRLF satır sonu")
    satirlar = kaynak.split("\n")
    sonda_bosluk = [i + 1 for i, s in enumerate(satirlar) if s.rstrip("\r") != s.rstrip()]
    if sonda_bosluk:
        sorunlar.append(f"satır sonunda boşluk ({len(sonda_bosluk)} satır)")
    if kaynak and not kaynak.endswith("\n"):
        sorunlar.append("dosya sonunda satır sonu yok")
    if not sorunlar:
        return []
    ilk = sonda_bosluk[0] if sonda_bosluk else len(satirlar)
    return [Bulgu("bicim", goreli, ilk, "; ".join(sorunlar))]


def python_dosyalari(kok: Path) -> list[str]:
    kok = Path(kok).resolve()
    taban = kok / IZINLI_KOK
    if not taban.is_dir():
        return []
    sonuc = []
    for yol in sorted(taban.rglob("*.py")):
        if any(p in _ATLA for p in yol.relative_to(kok).parts):
            continue
        try:
            sonuc.append(proje_yolu(kok, yol))
        except YolHatasi:
            continue
    return sonuc


def kod_tara(kok: Path, dosyalar: list[str] | None = None) -> list[Bulgu]:
    """Projedeki (veya verilen) Python dosyalarını tarar."""
    kok = Path(kok).resolve()
    bulgular: list[Bulgu] = []
    for goreli in dosyalar if dosyalar is not None else python_dosyalari(kok):
        try:
            goreli = proje_yolu(kok, goreli)
        except YolHatasi:
            continue
        yol = kok / goreli
        if not yol.is_file() or yol.stat().st_size > AZAMI_DOSYA_BAYT:
            continue
        try:
            kaynak = yol.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        bulgular.extend(kaynak_tara(goreli, kaynak))
    return bulgular


# ------------------------------------------------------------------ çalışma zamanı
_CERCEVE = re.compile(r'^\s*File "(?P<dosya>[^"]+)", line (?P<satir>\d+)', re.MULTILINE)
_SON_SATIR = re.compile(r"^(?P<tur>[A-Za-z_][\w.]*(?:Error|Exception|Warning|Exit|Interrupt))"
                        r"(?::\s?(?P<mesaj>.*))?$", re.MULTILINE)  # fmt: skip
_ONERI = re.compile(r"name '(?P<yanlis>\w+)' is not defined\. Did you mean: '(?P<dogru>\w+)'")


@dataclass
class YiginIzi:
    tur: str
    mesaj: str
    cerceveler: list[tuple[str, int]]  # (dosya, satır), en içteki sonda


def traceback_coz(metin: str) -> list[YiginIzi]:
    """Günlük metnindeki Python traceback'lerini ayrıştırır."""
    izler = []
    for blok in re.split(r"(?=^Traceback \(most recent call last\):)", metin, flags=re.MULTILINE):
        if not blok.startswith("Traceback"):
            continue
        cerceveler = [(m["dosya"], int(m["satir"])) for m in _CERCEVE.finditer(blok)]
        sonlar = list(_SON_SATIR.finditer(blok))
        if not cerceveler or not sonlar:
            continue
        son = sonlar[-1]
        izler.append(YiginIzi(son["tur"], (son["mesaj"] or "").strip(), cerceveler))
    return izler


def iz_bulgusu(kok: Path, iz: YiginIzi) -> Bulgu | None:
    """Yığın izinin projeye ait en içteki çerçevesinden bir bulgu üretir."""
    kok = Path(kok).resolve()
    for dosya, satir in reversed(iz.cerceveler):
        try:
            goreli = proje_yolu(kok, dosya)
        except YolHatasi:
            # Başka bir makinedeki yol olabilir: 'server/ai/...' kısmından eşle
            i = dosya.replace("\\", "/").find(IZINLI_KOK)
            if i < 0:
                continue
            try:
                goreli = proje_yolu(kok, dosya.replace("\\", "/")[i:])
            except YolHatasi:
                continue
        if not goreli.startswith(IZINLI_KOK) or not (kok / goreli).is_file():
            continue
        ayrinti = {"istisna": iz.tur}
        tur = "calisma_zamani"
        if m := _ONERI.search(iz.mesaj):
            tur, ayrinti = "yazim", {**ayrinti, "yanlis": m["yanlis"], "dogru": m["dogru"]}
        elif (
            iz.tur == "NameError"
            and (m := re.search(r"name '(\w+)' is not defined", iz.mesaj))
            and m.group(1) in sys.stdlib_module_names
        ):
            tur, ayrinti = "eksik_import", {**ayrinti, "modul": m.group(1)}
        return Bulgu(tur, goreli, satir, f"{iz.tur}: {iz.mesaj}", ayrinti)
    return None
