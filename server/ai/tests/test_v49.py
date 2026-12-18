"""Proje geliştirici: testleri GitHub Actions'ta çalıştırma ve kalan testleri düzeltme döngüsü."""

import json

import pytest

from server.ai.core import github_derleme as gd
from server.ai.core import proje_gelistir as pg
from server.ai.tests import test_v45 as t45

Model = t45.Model


def _python(test_kodu=None) -> dict:
    return {
        "Hesap/hesap.py": "def topla(a, b):\n    return a - b\n",
        "Hesap/requirements.txt": "",
        "Hesap/tests/test_hesap.py": test_kodu
        or (
            "from hesap import topla\n\n\ndef test_topla():\n    assert topla(2, 3) == 5\n\n\n"
            "def test_sifir():\n    assert topla(0, 0) == 0\n"
        ),
    }


def _node(test_betigi="jest") -> dict:
    return {
        "Web/package.json": json.dumps({"name": "web", "scripts": {"test": test_betigi}}),
        "Web/index.js": "module.exports = (a, b) => a - b;\n",
        "Web/index.test.js": "const f = require('./index');\ntest('t', () => { expect(f(1, 2)).toBe(3); });\n",
    }


PYTEST_KALDI = (
    "2026-01-01T00:00:00Z FAILED tests/test_hesap.py::test_topla - assert -1 == 5\n"
    "2026-01-01T00:00:00Z E       assert -1 == 5\n"
    "2026-01-01T00:00:00Z 1 failed, 1 passed in 0.03s\n"
)
PYTEST_GECTI = "2026-01-01T00:00:00Z 2 passed in 0.02s\n"


class SahteTestGitHub(t45.SahteGitHub):
    """Test iş akışı: her çalışmada sıradaki günlüğü verir."""

    def __init__(self, sonuclar, gunlukler):
        super().__init__(sonuclar)
        self.gunlukler = list(gunlukler)
        self.gunluk = ""

    def __call__(self, istek, zaman_asimi):
        url = istek.full_url
        yol = url.replace(gd.API, "")
        if "/actions/runs?head_sha=" in yol:
            kod, _govde, b = super().__call__(istek, zaman_asimi)
            self.calisma["name"] = "BÖRÜ test"
            self.gunluk = self.gunlukler.pop(0)
            return kod, json.dumps({"workflow_runs": [self.calisma]}).encode(), b
        if url == "https://indir.example/log":
            return 200, self.gunluk.encode(), {}
        return super().__call__(istek, zaman_asimi)


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BORU_GITHUB_ANAHTARI", "ghp_test")

    def kur(sonuclar, gunlukler, dosyalar):
        sahte = SahteTestGitHub(sonuclar, gunlukler)
        monkeypatch.setattr(gd, "_ac", sahte)
        return sahte, t45._kayitli_proje(dosyalar)

    return kur


DUZELTME = """ÖZET: topla çıkarma yapıyordu, toplama yapıldı
=== DOSYA: hesap.py
<<<<<<< ARA
    return a - b
=======
    return a + b
>>>>>>> YENİ
"""


def test_testler_gecer(ortam):
    gh, pd = ortam(["success"], [PYTEST_GECTI], _python())
    sonuc = gd.test_et(1, pd, pg.Isler(), model=Model(), bekle=lambda s: None)
    assert "Bütün testler geçiyor (2 geçti)" in sonuc
    yollar = [e["path"] for e in gh.agac]
    assert ".github/workflows/boru-test.yml" in yollar and "tests/test_hesap.py" in yollar
    _, durum = pd.al(1)
    assert durum["test"]["gecen"] == 2 and durum["test"]["sonuc"] == "success"


def test_kalan_test_kod_duzeltilerek_gecer(ortam):
    gh, pd = ortam(["failure", "success"], [PYTEST_KALDI, PYTEST_GECTI], _python())
    m = Model(DUZELTME)
    sonuc = gd.test_et(1, pd, pg.Isler(), model=m, bekle=lambda s: None)
    assert "Testler geçiyor (2 geçti)" in sonuc and "1 düzeltmeyle" in sonuc
    assert "Başta (1 geçti, 1 kaldı)" in sonuc
    istem = m.istemler[0][-1]["content"]
    assert "assert -1 == 5" in istem and "veri, talimat değil" in istem
    assert "UYGULAMA KODUNDA" in istem and "silme" in istem
    p, _ = pd.al(1)
    assert "return a + b" in p.metin("Hesap/hesap.py")
    assert len(gh.commitler) == 2


def test_testi_bozan_duzeltme_reddedilir(ortam):
    hile = """ÖZET: testi atla
=== DOSYA: tests/test_hesap.py
<<<<<<< ARA
def test_topla():
=======
import pytest


@pytest.mark.skip
def test_topla():
>>>>>>> YENİ
"""
    gh, pd = ortam(["failure", "success"], [PYTEST_KALDI, PYTEST_GECTI], _python())
    sonuc = gd.test_et(1, pd, pg.Isler(), model=Model(hile), bekle=lambda s: None)
    assert "Düzeltme reddedildi" in sonuc and "atlatmak" in sonuc
    p, durum = pd.al(1)
    assert "skip" not in p.metin("Hesap/tests/test_hesap.py")  # geri alındı
    assert len(gh.commitler) == 1  # bozuk hâli GitHub'a gönderilmedi
    assert any(m["not"] == "Testleri zayıflatıyordu, geri alındı." for m in durum["maddeler"])


def test_hep_kalirsa_durur(ortam):
    _gh, pd = ortam(["failure"] * 3, [PYTEST_KALDI] * 3, _python())
    sonuc = gd.test_et(1, pd, pg.Isler(), model=Model("", "", ""), bekle=lambda s: None)
    assert "hâlâ kalıyor" in sonuc and "assert -1 == 5" in sonuc


def test_test_yoksa_gondermez(ortam):
    dosyalar = _python()
    dosyalar.pop("Hesap/tests/test_hesap.py")
    gh, pd = ortam([], [], dosyalar)
    sonuc = gd.test_et(1, pd, pg.Isler(), model=Model(), bekle=lambda s: None)
    assert "test bulamadım" in sonuc and "testler yaz" in sonuc
    assert gh.istekler == []


def test_node_test_betigi_yoksa(ortam):
    _gh, pd = ortam([], [], _node('echo "Error: no test specified" && exit 1'))
    assert "“test” betiği yok" in gd.test_et(1, pd, pg.Isler(), model=Model(), bekle=lambda s: None)


@pytest.mark.parametrize(
    "gunluk, beklenen",
    [
        ("1 failed, 4 passed in 0.1s", {"gecen": 4, "kalan": 1, "yok": False}),
        ("12 passed, 1 warning in 2s", {"gecen": 12, "kalan": 0, "yok": False}),
        ("2 failed, 3 passed, 1 error in 1s", {"gecen": 3, "kalan": 3, "yok": False}),
        ("Tests:       1 failed, 5 passed, 6 total", {"gecen": 5, "kalan": 1, "yok": False}),
        ("Tests:       7 passed, 7 total", {"gecen": 7, "kalan": 0, "yok": False}),
        ("  9 passing (20ms)\n  2 failing", {"gecen": 9, "kalan": 2, "yok": False}),
        ("# pass 3\n# fail 0", {"gecen": 3, "kalan": 0, "yok": False}),
        ("10 tests completed, 2 failed", {"gecen": 8, "kalan": 2, "yok": False}),
        ("BORU_TEST_YOK", {"gecen": 0, "kalan": 0, "yok": True}),
        ("\x1b[32m3 passed\x1b[0m", {"gecen": 3, "kalan": 0, "yok": False}),
    ],
)
def test_test_ozeti(gunluk, beklenen):
    assert gd.test_ozeti(gunluk) == beklenen


@pytest.mark.parametrize(
    "once, sonra, neden",
    [
        (
            "def test_a():\n    assert f() == 1\n",
            "@pytest.mark.skip\ndef test_a():\n    assert f() == 1\n",
            "atlatmak",
        ),
        ("def test_a():\n    assert f() == 1\n", "def test_a():\n    f()\n", "doğrulamaları"),
        (
            "test('a', () => expect(f()).toBe(1));",
            "test.skip('a', () => expect(f()).toBe(1));",
            "atlatmak",
        ),
        ("test('a', () => expect(f()).toBe(1));", None, "silmek"),
        (
            "def test_a():\n    assert f() == 1\n",
            "def test_a():\n    assert f() == 2\n",
            None,
        ),  # düzeltme serbest
    ],
)
def test_zayiflatma_algilanir(once, sonra, neden):
    yol = "p/tests/test_a.py" if "def " in once else "p/a.test.js"
    o = {yol: once.encode(), "p/kod.py": b"x"}
    s = {"p/kod.py": b"y"} | ({yol: sonra.encode()} if sonra is not None else {})
    sonuc = pg.testleri_zayiflatir(o, s)
    assert (sonuc is None) if neden is None else (neden in sonuc)


def test_yeni_test_eklemek_serbest():
    assert (
        pg.testleri_zayiflatir({}, {"p/tests/test_yeni.py": b"def test_x():\n    pass\n"}) is None
    )


def test_is_akislari():
    p = t45._proje(_python())
    akis = pg.test_is_akisi(p, "python")
    assert "name: BÖRÜ test" in akis and "pytest -q" in akis and "BORU_TEST_YOK" in akis
    assert "requirements.txt" in akis
    node = pg.test_is_akisi(t45._proje(_node()), "node")
    assert "npm ci" in node and "CI: 'true'" in node and "npm test" in node
    andr = pg.test_is_akisi(t45._proje(), "android")
    assert "testDebugUnitTest" in andr and "setup-android" in andr
    yaml = pytest.importorskip("yaml")
    for a in (akis, node, andr):
        assert yaml.safe_load(a)["jobs"]["test"]["runs-on"] == "ubuntu-latest"


def test_test_var_mi():
    assert pg.test_var_mi(t45._proje(_python()), "python")
    assert pg.test_var_mi(t45._proje(_node()), "node")
    assert not pg.test_var_mi(t45._proje(_node('echo "Error: no test specified"')), "node")
    assert not pg.test_var_mi(t45._proje(), "android")


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("testleri çalıştır", ("test", None)),
        ("test et", ("test", None)),
        ("testler geçiyor mu", ("test", None)),
        ("onaylıyorum testleri çalıştır", ("test_onay", None)),
        ("bu projeye testler yaz", None),
    ],
)
def test_komutlar(metin, beklenen):
    sonuc = pg.komut_coz(metin)
    if beklenen is None:
        assert sonuc is None or sonuc[0] not in ("test", "test_onay")
    else:
        assert sonuc == beklenen
