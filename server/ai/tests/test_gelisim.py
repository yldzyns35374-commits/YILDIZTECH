"""OLS-5 kendini geliştirme: politika, tarama, yama, yalıtılmış deneme, yedek/geri alma, motor."""

import json
import os
import textwrap
import threading
from pathlib import Path

import pytest

from server.ai.ols.gelisim import analiz, deneme, onarici
from server.ai.ols.gelisim import depo as dp
from server.ai.ols.gelisim import motor as mt
from server.ai.ols.gelisim import politika as pl
from server.ai.ols.gelisim.analiz import Bulgu, kaynak_tara, kod_tara, traceback_coz
from server.ai.ols.gelisim.depo import GelisimDeposu
from server.ai.ols.gelisim.motor import GelisimMotoru
from server.ai.ols.gelisim.onarici import yama_uret
from server.ai.ols.gelisim.yedek import CakismaHatasi, Yedekci, YedekHatasi

BOZUK_MODUL = (
    '"""Örnek modül."""\n\n\n'
    "def paketle(veri):   \n"  # bilinçli: satır sonu boşluğu
    "    return json.dumps(veri)\n\n\n"
    "def topla(a, b):\n"
    "    sonuc = a + b\n"
    "    return sonu\n"
)


def yaz(kok: Path, goreli: str, icerik: str) -> Path:
    yol = kok / goreli
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(icerik, encoding="utf-8")
    return yol


@pytest.fixture
def proje(tmp_path):
    kok = tmp_path / "proje"
    for paket in ("server", "server/ai", "server/ai/core", "server/ai/tests"):
        yaz(kok, f"{paket}/__init__.py", "")
    yaz(kok, "pyproject.toml", '[tool.pytest.ini_options]\npythonpath = ["."]\n'
        'testpaths = ["server/ai/tests"]\n')  # fmt: skip
    yaz(kok, "server/ai/yardim.py", BOZUK_MODUL)
    yaz(
        kok,
        "server/ai/tests/test_yardim.py",
        "from server.ai.yardim import paketle, topla\n\n\n"
        "def test_paketle():\n    assert paketle([1]) == '[1]'\n\n\n"
        "def test_topla():\n    assert topla(2, 3) == 5\n",
    )
    return kok


class SahteKosucu:
    """Kopyadaki dosyalara bakarak test sonucu üretir; 'kirici' metin varsa test kırılır."""

    def __init__(self, kirici: str | None = None):
        self.kirici = kirici
        self.cagri = 0

    def __call__(self, kopya: Path) -> deneme.TestSonucu:
        self.cagri += 1
        basarisiz = set()
        if self.kirici:
            for yol in kopya.rglob("*.py"):
                if self.kirici in yol.read_text(encoding="utf-8"):
                    basarisiz.add(f"test::{yol.name}")
        return deneme.TestSonucu(True, gecen=10, basarisiz=basarisiz)


class Denetim(list):
    def __call__(self, olay, **ayrinti):
        self.append(olay)


@pytest.fixture
def motor(proje, tmp_path):
    return GelisimMotoru(
        proje,
        depo=GelisimDeposu(None),
        yedekci=Yedekci(proje, tmp_path / "yedekler"),
        denetci=Denetim(),
        test_kosucu=SahteKosucu(),
        durduruldu_mu=lambda: False,
        mod=pl.HIBRIT,
    )


# ------------------------------------------------------------------ politika
def test_proje_yolu_kacislari_engeller(tmp_path):
    kok = tmp_path / "k"
    yaz(kok, "server/ai/a.py", "")
    assert pl.proje_yolu(kok, "server/ai/a.py") == "server/ai/a.py"
    assert pl.proje_yolu(kok, "server/ai/../ai/a.py") == "server/ai/a.py"
    for kotu in ("../disari.py", "/etc/passwd", "server/../../x.py"):
        with pytest.raises(pl.YolHatasi):
            pl.proje_yolu(kok, kotu)
    os.symlink(tmp_path, kok / "server" / "bag")
    with pytest.raises(pl.YolHatasi, match="bağ"):
        pl.proje_yolu(kok, "server/bag/k/server/ai/a.py")


@pytest.mark.parametrize(
    ("yol", "sinif"),
    [
        ("server/ai/anayasa.py", pl.YASAK),
        ("server/ai/guvenlik/depo.py", pl.YASAK),
        ("server/ai/ols/gelisim/motor.py", pl.YASAK),
        ("server/ai/.env", pl.YASAK),
        ("android/app/x.py", pl.YASAK),
        ("server/ai/notlar.txt", pl.YASAK),
        ("server/ai/core/boru_brain.py", pl.ONAY),
        ("server/ai/interfaces/web.py", pl.ONAY),
        ("server/ai/tests/test_x.py", pl.ONAY),
        ("server/ai/core/calc.py", pl.OTOMATIK),
    ],
)
def test_yol_sinifi(yol, sinif):
    assert pl.yol_sinifi(yol)[0] == sinif


def test_siniflandir():
    dosya = "server/ai/core/calc.py"
    eski = "def f(x):" + "   " + "\n    return x\n"
    assert pl.siniflandir(dosya, "bicim", eski, "def f(x):\n    return x\n").sinif == pl.OTOMATIK
    s = pl.siniflandir(dosya, "eksik_import", "x = 1\n", "import requests\nx = 1\n")
    assert s.sinif == pl.ONAY and "yeni bağımlılık: requests" in s.nedenler
    assert pl.siniflandir(dosya, "eksik_import", "x = 1\n", "import json\nx = 1\n").sinif == (
        pl.OTOMATIK
    )
    s = pl.siniflandir(dosya, "yazim", "q = ''\n", "q = 'CREATE TABLE t (a)'\n")
    assert "veritabanı şeması değişikliği" in s.nedenler
    s = pl.siniflandir(dosya, "yazim", "def f(a):\n    pass\n", "def f(b):\n    pass\n")
    assert s.sinif == pl.ONAY
    s = pl.siniflandir(dosya, "bicim", "x = 1\n", "".join(f"x{i} = {i}\n" for i in range(12)))
    assert s.sinif == pl.ONAY and any("büyük" in n for n in s.nedenler)
    s = pl.siniflandir(dosya, "bicim", "", "".join(f"x{i} = {i}\n" for i in range(300)))
    assert s.sinif == pl.YASAK
    s = pl.siniflandir(dosya, "yazim", "k = ''\n", "k = 'gsk_" + "a" * 30 + "'\n")
    assert s.sinif == pl.YASAK and "gizli" in s.nedenler[0]
    assert pl.siniflandir(dosya, "yeni_ozellik", "x = 1\n", "x = 2\n").sinif == pl.ONAY
    assert pl.siniflandir("server/ai/anayasa.py", "bicim", "a\n", "b\n").sinif == pl.YASAK
    # sözdizimi onarımı 'def' satırına dokunabilir (yalnızca ':' ekler)
    s = pl.siniflandir(dosya, "sozdizimi", "def f()\n    pass\n", "def f():\n    pass\n")
    assert s.sinif == pl.OTOMATIK


@pytest.mark.parametrize(
    ("deger", "beklenen"),
    [(None, pl.HIBRIT), ("oneri", pl.YALNIZ_ONERI), ("KAPALI", pl.KAPALI), ("x", pl.YALNIZ_ONERI)],
)
def test_mod(monkeypatch, deger, beklenen):
    if deger is None:
        monkeypatch.delenv("BORU_GELISIM_MODU", raising=False)
    else:
        monkeypatch.setenv("BORU_GELISIM_MODU", deger)
    assert pl.mod() == beklenen


# ------------------------------------------------------------------ analiz
def test_kaynak_tara_bulgulari():
    bulgular = {b.tur: b for b in kaynak_tara("server/ai/x.py", BOZUK_MODUL)}
    assert bulgular["eksik_import"].ayrinti == {"modul": "json"}
    assert bulgular["yazim"].ayrinti["yanlis"] == "sonu"
    assert bulgular["yazim"].ayrinti["dogru"] == "sonuc"
    assert bulgular["bicim"].satir == 4
    sozdizimi = kaynak_tara("x.py", "def f()\n    pass\n")
    assert sozdizimi[0].tur == "sozdizimi" and sozdizimi[0].mesaj == "expected ':'"


def test_kaynak_tara_bicim_turleri():
    b = kaynak_tara("x.py", "x = 1\r\ny = 2")[0]
    assert "CRLF" in b.mesaj and "satır sonu yok" in b.mesaj


def test_kaynak_tara_temkinli():
    temiz = (
        "import os\nfrom typing import Any\n\n\nclass A:\n    def f(self, x: Any) -> None:\n"
        "        for i in range(x):\n            print(os.sep, i, len([y for y in []]))\n"
        "        try:\n            pass\n        except ValueError as e:\n            del e\n"
        "        global G\n        G = 1\n\n\nmatch 1:\n    case [*rest] as hepsi:\n"
        "        print(rest, hepsi)\n"
    )
    assert kaynak_tara("x.py", temiz) == []
    # yıldızlı import veya dinamik ad üretimi varsa tanımsız ad analizi yapılmaz
    assert kaynak_tara("x.py", "from os import *\nprint(sepp)\n") == []
    assert kaynak_tara("x.py", "globals()['a'] = 1\nprint(a)\n") == []
    assert kaynak_tara("x.py", "def __getattr__(ad):\n    return 1\n\nprint(json.x)\n") == []
    # tek ve belirgin benzer yoksa yazım önerisi yok
    assert kaynak_tara("x.py", "abc = 1\nabd = 2\nprint(abe)\n") == []


def test_kod_tara(tmp_path):
    kok = tmp_path / "k"
    yaz(kok, "server/ai/iyi.py", "x = 1\n")
    yaz(kok, "server/ai/kotu.py", "print(json.dumps(1))\n")
    yaz(kok, "server/ai/__pycache__/c.py", "def (\n")
    yaz(kok, "server/ai/buyuk.py", "x = 1\n" * 100_000)
    (kok / "server/ai/ikili.py").write_bytes(b"\xff\xfe\x00")
    assert analiz.python_dosyalari(tmp_path / "yok") == []
    assert [b.dosya for b in kod_tara(kok)] == ["server/ai/kotu.py"]
    assert kod_tara(kok, ["../disari.py", "server/ai/yok.py"]) == []


GUNLUK = """
2026-12-16 ERROR mesaj
Traceback (most recent call last):
  File "/home/baska/YILDIZTECH/server/ai/yardim.py", line 10, in topla
    return sonu
NameError: name 'sonu' is not defined. Did you mean: 'sonuc'?
gürültü
Traceback (most recent call last):
  File "/usr/lib/python3/json/__init__.py", line 1, in x
ValueError: kötü
Traceback (most recent call last):
  File "server/ai/yardim.py", line 5, in paketle
NameError: name 'json' is not defined
Traceback (most recent call last):
  File "server/ai/yardim.py", line 9, in topla
ZeroDivisionError: division by zero
Traceback (most recent call last):
yarım iz
"""


def test_traceback_coz_ve_iz_bulgusu(proje):
    izler = traceback_coz(GUNLUK)
    assert [i.tur for i in izler] == ["NameError", "ValueError", "NameError", "ZeroDivisionError"]
    yazim = analiz.iz_bulgusu(proje, izler[0])
    assert yazim.tur == "yazim" and yazim.dosya == "server/ai/yardim.py" and yazim.satir == 10
    assert yazim.ayrinti["dogru"] == "sonuc"
    assert analiz.iz_bulgusu(proje, izler[1]) is None  # proje dışı
    assert analiz.iz_bulgusu(proje, izler[2]).tur == "eksik_import"
    assert analiz.iz_bulgusu(proje, izler[3]).tur == "calisma_zamani"
    yabanci = analiz.YiginIzi("X", "", [("/a/server/ai/../../../etc/passwd", 1)])
    assert analiz.iz_bulgusu(proje, yabanci) is None


# ------------------------------------------------------------------ yama üretici
def _yama(kok, goreli, icerik, bulgu):
    yaz(kok, goreli, icerik)
    return yama_uret(kok, bulgu)


def test_yama_turleri(tmp_path):
    g = "server/ai/m.py"
    y = _yama(tmp_path, g, '"""d."""\n\n\ndef f():\n    return json.x\n',
              Bulgu("eksik_import", g, 5, "", {"modul": "json"}))  # fmt: skip
    assert y.yeni.startswith('"""d."""\n\nimport json\n')
    y = _yama(tmp_path, g, "import os\nprint(re.x, os)\n",
              Bulgu("eksik_import", g, 2, "", {"modul": "re"}))  # fmt: skip
    assert y.yeni == "import os\nimport re\nprint(re.x, os)\n"
    y = _yama(tmp_path, g, "print(re.x)", Bulgu("eksik_import", g, 1, "", {"modul": "re"}))
    assert y.yeni == "import re\nprint(re.x)"
    assert (
        _yama(tmp_path, g, "import re\n", Bulgu("eksik_import", g, 1, "", {"modul": "re"})) is None
    )

    y = _yama(tmp_path, g, "if True  # yorum\n    pass\n", Bulgu("sozdizimi", g, 1, "expected ':'"))
    assert y.yeni == "if True:  # yorum\n    pass\n" and "':'" in y.aciklama
    assert _yama(tmp_path, g, "x = (\n", Bulgu("sozdizimi", g, 1, "expected ':'")) is None
    assert _yama(tmp_path, g, "def f()\n", Bulgu("sozdizimi", g, 9, "expected ':'")) is None
    assert _yama(tmp_path, g, "x =\n", Bulgu("sozdizimi", g, 1, "invalid syntax")) is None

    y = _yama(tmp_path, g, "abc = 1\nprint(abd, 'abd')\n",
              Bulgu("yazim", g, 2, "", {"yanlis": "abd", "dogru": "abc"}))  # fmt: skip
    assert y.yeni == "abc = 1\nprint(abc, 'abd')\n"  # dizge içindeki aynı metne dokunmaz
    assert "--- a/server/ai/m.py" in y.fark and y.eski_ozet != y.yeni_ozet
    assert (
        _yama(tmp_path, g, "x = 1\n", Bulgu("yazim", g, 1, "", {"yanlis": "q", "dogru": "x"}))
        is None
    )
    assert (
        _yama(tmp_path, g, "x = '''\n", Bulgu("yazim", g, 1, "", {"yanlis": "x", "dogru": "y"}))
        is None
    )

    assert _yama(tmp_path, g, "x = 1\n", Bulgu("bicim", g, 1, "")) is None  # zaten temiz
    assert _yama(tmp_path, g, "   \n\n", Bulgu("bicim", g, 1, "")).yeni == ""
    assert _yama(tmp_path, g, "x = 1\n", Bulgu("calisma_zamani", g, 1, "")) is None
    assert yama_uret(tmp_path, Bulgu("bicim", "server/ai/yok.py", 1, "")) is None


# ------------------------------------------------------------------ yalıtılmış deneme
def test_kopyala_kisisel_veriyi_almaz(proje, tmp_path):
    yaz(proje, "database/memory/memory.db", "gizli")
    yaz(proje, "database/model/intent_model.json", "{}")
    yaz(proje, "database/profile.json", "{}")
    yaz(proje, "android/app/src/main/python/boru_android.py", "x = 1\n")
    yaz(proje, "android/boru-release.jks", "gizli")
    yaz(proje, "database/ols/gelisim.db", "x")
    yaz(proje, "server/ai/.env", "GROQ_API_KEY=x")
    yaz(proje, "server/ai/ols/gelisim/motor.py", "x = 1\n")  # aynı adlı KOD paketleri kopyalanır
    yaz(proje, "server/ai/guvenlik/depo.py", "x = 1\n")
    yaz(proje, "server/ai/core/memory.py", "x = 1\n")
    kopya = deneme.kopyala(proje, tmp_path / "kopya")
    for var in ("server/ai/ols/gelisim/motor.py", "server/ai/guvenlik/depo.py",
                "server/ai/core/memory.py"):  # fmt: skip
        assert (kopya / var).exists(), var
    assert (kopya / "database/model/intent_model.json").exists()
    assert (kopya / "server/ai/yardim.py").exists()
    assert (kopya / "android/app/src/main/python/boru_android.py").exists()
    for yok in ("database/memory", "database/profile.json", "database/ols", "server/ai/.env",
                "android/boru-release.jks"):  # fmt: skip
        assert not (kopya / yok).exists()


def test_karsilastir():
    T = deneme.TestSonucu
    assert deneme.karsilastir(None, T(True)).durum == deneme.YAPILAMADI
    assert deneme.karsilastir(T(False), T(True)).durum == deneme.YAPILAMADI  # 0 test: kanıt yok
    assert deneme.karsilastir(T(False), T(True, 3, {"x"})).durum == deneme.YAPILAMADI
    kurtaran = deneme.karsilastir(T(False), T(True, 7))
    assert kurtaran.durum == deneme.GECTI and "7 testin hepsi" in kurtaran.ozet
    assert deneme.karsilastir(T(True, 5), T(False, cikti="çöktü")).durum == deneme.KIRILDI
    kirik = deneme.karsilastir(T(True, 5, {"a"}), T(True, 4, {"a", "b"}))
    assert kirik.durum == deneme.KIRILDI and kirik.yeni_basarisiz == ["b"]
    iyi = deneme.karsilastir(T(True, 5, {"a"}), T(True, 6))
    assert iyi.durum == deneme.GECTI and "1 başarısız test düzeldi" in iyi.ozet
    assert iyi.sozluk()["gecen"] == 6


def test_gercek_pytest_yalitilmis_kopyada(proje):
    """Gerçek pytest: tabanda iki test başarısız; eksik import yaması birini düzeltir."""
    taban = deneme.test_et(proje, None)
    assert taban.tamam and taban.gecen == 0 and len(taban.basarisiz) == 2
    bulgu = next(b for b in kod_tara(proje) if b.tur == "eksik_import")
    yamali = deneme.test_et(proje, yama_uret(proje, bulgu))
    assert yamali.gecen == 1
    assert deneme.karsilastir(taban, yamali).durum == deneme.GECTI
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL


def test_gercek_pytest_zaman_asimi_ve_bos(tmp_path):
    kok = tmp_path / "p"
    yaz(kok, "server/ai/tests/test_uyku.py", "import time\n\n\ndef test_u():\n    time.sleep(30)\n")
    sonuc = deneme.pytest_kos(kok, zaman_asimi=2)
    assert not sonuc.tamam and sonuc.cikti == "zaman aşımı"
    bos = tmp_path / "bos"
    yaz(bos, "server/ai/a.py", "")
    assert not deneme.pytest_kos(bos).tamam


def test_test_et_pytest_yok_ve_taban_uyusmazligi(proje, monkeypatch):
    monkeypatch.setattr(deneme, "pytest_var", lambda: False)
    assert deneme.test_et(proje, None) is None
    y = onarici.Yama(
        "server/ai/yardim.py", "bicim", "", "baska taban", "x\n", Bulgu("bicim", "", 1, "")
    )
    sonuc = deneme.test_et(proje, y, SahteKosucu())
    assert not sonuc.tamam and "uyuşmuyor" in sonuc.cikti


# ------------------------------------------------------------------ yedek ve geri alma
def test_yedek_uygula_geri_al(proje, tmp_path):
    yedekci = Yedekci(proje, tmp_path / "y")
    dosya = "server/ai/yardim.py"
    eski = (proje / dosya).read_text(encoding="utf-8")
    with pytest.raises(CakismaHatasi):
        yedekci.uygula(1, dosya, "yanlis-ozet", "x = 1\n")
    klasor = yedekci.uygula(1, dosya, onarici.ozet(eski), "x = 1\n")
    manifest = json.loads((klasor / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["yedek_ozet"] == onarici.ozet(eski)
    assert (proje / dosya).read_text(encoding="utf-8") == "x = 1\n"
    # sonradan elle değiştirildiyse zorla olmadan geri alınmaz
    (proje / dosya).write_text("x = 2\n", encoding="utf-8")
    with pytest.raises(CakismaHatasi):
        yedekci.geri_al(1)
    assert yedekci.geri_al(1, zorla=True) == dosya
    assert (proje / dosya).read_text(encoding="utf-8") == eski
    with pytest.raises(YedekHatasi, match="yedek yok"):
        yedekci.geri_al(99)
    (klasor / "dosya.py.yedek").write_text("bozuk", encoding="utf-8")
    with pytest.raises(YedekHatasi, match="bozulmuş"):
        yedekci.geri_al(1, zorla=True)
    with pytest.raises(pl.YolHatasi):
        yedekci.uygula(2, "../disari.py", "", "")


# ------------------------------------------------------------------ depo
def test_hata_kaydi_parmak_izi_ve_maskeleme():
    depo = GelisimDeposu(None)

    def patlat(n):
        raise ValueError(f"anahtar gsk_{'a' * 20} deneme {n}")

    for n in (1, 2):
        try:
            patlat(n)
        except ValueError as e:
            parmak = depo.hata_kaydet(e)
    hatalar = depo.hatalar()
    assert len(hatalar) == 1 and hatalar[0]["sayi"] == 2 and hatalar[0]["parmak_izi"] == parmak
    assert "gsk_•••" in hatalar[0]["mesaj"] and "a" * 20 not in hatalar[0]["iz"]
    depo.hata_kaydet(RuntimeError("izsiz"))  # traceback'i olmayan istisna
    assert len(depo.hatalar()) == 2


def test_hata_saklama_ve_taban(monkeypatch, tmp_path):
    monkeypatch.setattr(dp, "HATA_SAKLAMA", 2)
    depo = GelisimDeposu(tmp_path / "g.db")
    for i in range(4):
        depo.hata_kaydet(KeyError(f"k{'x' * i}"))
    assert len(depo.hatalar()) == 2
    assert depo.taban("a") is None
    depo.taban_kaydet("a", {"tamam": True})
    assert depo.taban("a") == {"tamam": True}
    with pytest.raises(ValueError):
        depo.oneri_guncelle(1, dosya="x")
    depo.kapat()
    depo.kapat()


# ------------------------------------------------------------------ motor
def test_hibrit_guvenli_onarimlar_otomatik(motor, proje):
    yaz(proje, "server/ai/core/boru_brain.py", "def cevap(x)\n    return x\n")
    sonuc = motor.onar()
    durumlar = {o["dosya"] + ":" + o["tur"]: o["durum"] for o in sonuc.oneriler}
    assert durumlar["server/ai/yardim.py:eksik_import"] == dp.UYGULANDI
    assert durumlar["server/ai/yardim.py:yazim"] == dp.UYGULANDI
    assert durumlar["server/ai/yardim.py:bicim"] == dp.UYGULANDI
    # çekirdek dosya: test geçse de sahip onayı bekler, dosya değişmez
    assert durumlar["server/ai/core/boru_brain.py:sozdizimi"] == dp.ONAY_BEKLIYOR
    assert (proje / "server/ai/core/boru_brain.py").read_text().startswith("def cevap(x)\n")
    yeni = (proje / "server/ai/yardim.py").read_text(encoding="utf-8")
    assert "import json" in yeni and "return sonuc" in yeni and "   \n" not in yeni
    assert "gelisim_uygulandi" in motor._denetci and "Onayını bekleyenler" in sonuc.mesaj
    assert motor.onar().mesaj.startswith("1 bulgu var ama")  # bekleyen öneri dosyayı kilitler


def test_geri_al_ters_sirayla(motor, proje):
    motor.onar()
    uygulanan = [o["id"] for o in motor.depo.oneriler(durum=dp.UYGULANDI)]  # yeniden eskiye
    assert "sonradan değişmiş" in motor.geri_al(uygulanan[-1]) or "değişmiş" in motor.geri_al(
        uygulanan[-1]
    )
    for oneri_id in uygulanan:
        assert "geri aldım" in motor.geri_al(oneri_id)
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL
    assert "Uygulanmış" in motor.geri_al(uygulanan[0])
    assert "gelisim_geri_alindi" in motor._denetci


def test_korunan_yol_yasak_ve_dokunulmaz(motor, proje):
    korunan = yaz(proje, "server/ai/ols/gelisim/x.py", "print(json.dumps(1))\n")
    sonuc = motor.onar(["server/ai/ols/gelisim/x.py"])
    assert sonuc.oneriler[0]["durum"] == dp.YASAKLANDI
    assert korunan.read_text() == "print(json.dumps(1))\n"
    assert motor._kosucu.cagri == 1  # yalnızca taban: yasak yama denemeye bile alınmadı


def test_testi_kiran_yama_uygulanmaz(motor, proje):
    motor._kosucu.kirici = "import json"
    sonuc = motor.onar(["server/ai/yardim.py"])
    kirik = next(o for o in sonuc.oneriler if o["tur"] == "eksik_import")
    assert kirik["durum"] == dp.BASARISIZ and kirik["deneme"]["yeni_basarisiz"]
    assert "import json" not in (proje / "server/ai/yardim.py").read_text(encoding="utf-8")
    # dosya değişmeden aynı başarısız yama bir daha önerilmez
    assert motor.depo.daha_once_denendi(kirik["dosya"], kirik["eski_ozet"], kirik["yeni_ozet"])


def test_yalniz_oneri_ve_kapali_mod(motor, proje):
    motor._mod = pl.YALNIZ_ONERI
    sonuc = motor.onar(["server/ai/yardim.py"])
    assert [o["durum"] for o in sonuc.oneriler] == [dp.ONAY_BEKLIYOR]
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL
    motor._mod = pl.KAPALI
    assert "kapalı" in motor.onar().mesaj


def test_testsiz_ortamda_otomatik_uygulanmaz(motor, proje, monkeypatch):
    motor._kosucu = None
    monkeypatch.setattr(deneme, "pytest_var", lambda: False)
    o = motor.onar(["server/ai/yardim.py"]).oneriler[0]
    assert o["durum"] == dp.ONAY_BEKLIYOR and any("pytest" in n for n in o["nedenler"])
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL


def test_denetim_yoksa_uygulanmaz(motor, proje):
    motor._denetci = None
    o = motor.onar(["server/ai/yardim.py"]).oneriler[0]
    assert o["durum"] == dp.ONAY_BEKLIYOR and "Denetim kaydı" in o["not_"]
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL


def test_dur_bayragi(motor, proje):
    motor._durduruldu_mu = lambda: True
    assert "DUR" in motor.onar().mesaj
    assert (proje / "server/ai/yardim.py").read_text(encoding="utf-8") == BOZUK_MODUL


def test_onay_akisi_totp_ve_ret(motor, proje):
    motor._mod = pl.YALNIZ_ONERI
    oneri_id = motor.onar(["server/ai/yardim.py"]).oneriler[0]["id"]
    motor._totp_kurulu = lambda: True
    motor._totp_dogrula = lambda kod: kod == "123456"
    assert "ikinci doğrulama" in motor.onayla(oneri_id, "000000")
    rapor = motor.onayla(oneri_id, "123456", onaylayan="cihaz#2")
    assert "[uygulandı]" in rapor and "Yedek:" in rapor and "geri al" in rapor
    assert "onaylayan: cihaz#2" in motor.depo.oneri(oneri_id)["not_"]
    assert "Onay bekleyen" in motor.onayla(oneri_id, "123456")
    sonraki = motor.onar(["server/ai/yardim.py"]).oneriler[0]["id"]
    assert "reddettim" in motor.reddet(sonraki)
    assert "Onay bekleyen" in motor.reddet(sonraki)
    assert all(o["id"] != sonraki for o in motor.onar(["server/ai/yardim.py"]).oneriler)


def test_onay_bayat_oneri(motor, proje):
    motor._mod = pl.YALNIZ_ONERI
    oneri_id = motor.onar(["server/ai/yardim.py"]).oneriler[0]["id"]
    (proje / "server/ai/yardim.py").write_text(BOZUK_MODUL + "\n# elle\n", encoding="utf-8")
    assert "değişmiş" in motor.onayla(oneri_id)
    assert motor.depo.oneri(oneri_id)["durum"] == dp.BASARISIZ


def test_onay_baska_dosya_degisince_yeniden_test(motor, proje):
    motor._mod = pl.YALNIZ_ONERI
    oneri_id = motor.onar(["server/ai/yardim.py"]).oneriler[0]["id"]
    yaz(proje, "server/ai/yeni.py", "import json\nx = 1\n")
    motor._kosucu.kirici = "import json"  # artık o yama testleri kırıyor
    assert "yeniden test ettim" in motor.onayla(oneri_id)
    assert motor.depo.oneri(oneri_id)["durum"] == dp.BASARISIZ
    assert "import json" not in (proje / "server/ai/yardim.py").read_text(encoding="utf-8")


def test_calisma_zamani_hatasindan_onarim(motor, proje):
    yaz(proje, "server/ai/hesap.py", "def bol(a, b):\n    return a / b\n")
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location("hesap_t", proje / "server/ai/hesap.py")
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        modul.bol(1, 0)
    except ZeroDivisionError as e:
        motor.depo.hata_kaydet(e)
    bulgular = motor.tara(["server/ai/hesap.py"])
    assert [b.tur for b in bulgular] == ["calisma_zamani"]
    teshis = motor.teshis()
    assert "ZeroDivisionError" in teshis and "server/ai/hesap.py:2" in teshis
    assert "server/ai/yardim.py" in teshis  # statik bulgular da listelenir


def test_rapor_ve_bos_durumlar(motor, proje, tmp_path):
    assert "yok" in motor.rapor(5)
    temiz = GelisimMotoru(tmp_path / "bos", depo=GelisimDeposu(None), durduruldu_mu=lambda: False)
    assert "sorun bulmadım" in temiz.onar().mesaj
    assert "Kayıtlı çalışma zamanı hatası yok" in temiz.teshis() and "sorun yok" in temiz.teshis()


def test_ayni_anda_tek_onarim(motor):
    mt._CALISIYOR.acquire()
    try:
        assert "Zaten bir onarım" in motor.onar().mesaj
    finally:
        mt._CALISIYOR.release()


def test_varsayilan_motor_guvenlik_deposuna_bagli(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path / "veri"))
    m = mt.varsayilan_motor(tmp_path)
    assert m.kok == tmp_path.resolve()
    assert m._denetle("gelisim_test", oneri=1)
    assert m._totp_kurulu() is False and m._totp_dogrula(None) is False


# ------------------------------------------------------------------ CLI
def test_cli(motor, proje, capsys, tmp_path):
    from server.ai.ols.gelisim import cli

    assert cli.main(["tara"], motor=motor) == 1
    assert "eksik import" in capsys.readouterr().out
    motor._mod = pl.YALNIZ_ONERI
    cli.main(["onar"], motor=motor)
    assert "Onarım turu" in capsys.readouterr().out
    cli.main(["oneriler"], motor=motor)
    assert "#1" in capsys.readouterr().out
    cli.main(["goster", "1"], motor=motor)
    assert "--- a/server/ai/yardim.py" in capsys.readouterr().out
    cli.main(["onayla", "1", "--totp", "x"], motor=motor)
    assert "[uygulandı]" in capsys.readouterr().out
    cli.main(["geri-al", "1", "--zorla"], motor=motor)
    assert "geri aldım" in capsys.readouterr().out
    cli.main(["reddet", "7"], motor=motor)
    cli.main(["hatalar"], motor=motor)
    gunluk = tmp_path / "boru.log"
    gunluk.write_text(GUNLUK, encoding="utf-8")
    cli.main(["gunluk", str(gunluk)], motor=motor)
    assert "server/ai/yardim.py:10" in capsys.readouterr().out
    gunluk.write_text("temiz", encoding="utf-8")
    cli.main(["gunluk", str(gunluk)], motor=motor)
    assert "bulunmadı" in capsys.readouterr().out
    bos = GelisimMotoru(tmp_path / "bos", depo=GelisimDeposu(None))
    assert cli.main(["tara"], motor=bos) == 0
    cli.main(["oneriler"], motor=bos)
    assert "Henüz öneri yok" in capsys.readouterr().out


def test_cli_onayla_totp_sorar(motor, monkeypatch, capsys):
    from server.ai.ols.gelisim import cli

    motor._mod = pl.YALNIZ_ONERI
    motor.onar(["server/ai/yardim.py"])
    motor._totp_kurulu = lambda: True
    motor._totp_dogrula = lambda kod: kod == "654321"
    monkeypatch.setattr(cli.getpass, "getpass", lambda _istem: "654321")
    cli.main(["onayla", "1"], motor=motor)
    assert "[uygulandı]" in capsys.readouterr().out


def test_cli_varsayilan_motor(monkeypatch, tmp_path, capsys):
    from server.ai.ols.gelisim import cli

    kok = tmp_path / "k"
    yaz(kok, "server/ai/a.py", "x = 1\n")
    assert cli.main(["--kok", str(kok), "tara"]) == 0


def test_motor_kok_kendi_projesi():
    assert GelisimMotoru(depo=GelisimDeposu(None)).kok == Path(mt.config.BASE_DIR).resolve()


def test_bulgu_anahtari():
    assert Bulgu("a", "b", 1, "m").anahtar == ("a", "b", 1, "m")


def test_textwrap_kullanilmayan_import_yok():
    assert textwrap.dedent("  x") == "x"
    assert threading.Lock
