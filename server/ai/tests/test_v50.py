"""Proje geliştirici: imzalı APK (depo sırrı mühürleme, workflow_dispatch, kalıcı anahtar)."""

import base64
import hashlib
import io
import json
import zipfile

import pytest

from server.ai.core import github_derleme as gd
from server.ai.core import muhur
from server.ai.core import proje_gelistir as pg
from server.ai.tests import test_v45 as t45

nacl_public = pytest.importorskip("nacl.public")

ANAHTAR = base64.b64encode(b"PKCS12-sahte-anahtar").decode()


class SahteImzaliGitHub(t45.SahteGitHub):
    def __init__(self, sonuclar=("success",), anahtar_uret=True):
        super().__init__(sonuclar)
        self.ozel = nacl_public.PrivateKey.generate()
        self.sirlar: dict[str, str] = {}
        self.dispatch = []
        self.silinen = []
        self.anahtar_uret = anahtar_uret

    def __call__(self, istek, zaman_asimi):
        url, yontem = istek.full_url, istek.get_method()
        yol = url.replace(gd.API, "")
        govde = json.loads(istek.data) if istek.data else {}

        def j(kod, veri):
            self.istekler.append((yontem, url, istek.get_header("Authorization")))
            return kod, json.dumps(veri).encode(), {}

        if yol.endswith("/actions/secrets/public-key"):
            return j(
                200, {"key_id": "k1", "key": base64.b64encode(bytes(self.ozel.public_key)).decode()}
            )
        if "/actions/secrets/" in yol and yontem == "PUT":
            assert govde["key_id"] == "k1"
            kutu = nacl_public.SealedBox(self.ozel)
            self.sirlar[yol.rsplit("/", 1)[-1]] = kutu.decrypt(
                base64.b64decode(govde["encrypted_value"])
            ).decode()
            return j(201, {})
        if yol.endswith("/dispatches"):
            self.dispatch.append((yol, govde))
            return j(204, {})
        if "/actions/runs?head_sha=" in yol:
            kod, _g, b = super().__call__(istek, zaman_asimi)
            self.calisma["name"] = "BÖRÜ imzalı APK"
            debug = {"id": 999, "name": "BÖRÜ APK", "status": "completed", "conclusion": "success"}
            return kod, json.dumps({"workflow_runs": [debug, self.calisma]}).encode(), b
        if "/actions/runs/" in yol and yol.endswith("/artifacts"):
            eserler = [{"id": 5, "name": "apk"}]
            if self.anahtar_uret and "BORU_IMZA_ANAHTARI" not in self.sirlar:
                eserler.insert(0, {"id": 4, "name": "imza-anahtari"})
            return j(200, {"artifacts": eserler})
        if yol.endswith("/actions/artifacts/4/zip"):
            return 302, b"", {"Location": "https://indir.example/imza"}
        if yol.endswith("/actions/artifacts/5/zip"):
            return 302, b"", {"Location": "https://indir.example/apk5"}
        if yol.startswith("/repos/") and "/actions/artifacts/" in yol and yontem == "DELETE":
            self.silinen.append(yol.rsplit("/", 1)[-1])
            return j(204, {})
        if url == "https://indir.example/imza":
            return 200, t45._zip({"boru.jks.b64": ANAHTAR + "\n"}), {}
        if url == "https://indir.example/apk5":
            return (
                200,
                t45._zip({"app-release.apk": b"IMZALI!", "x/app-release-unsigned.apk": b"?"}),
                {},
            )
        return super().__call__(istek, zaman_asimi)


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BORU_GITHUB_ANAHTARI", "ghp_test")

    def kur(**k):
        sahte = SahteImzaliGitHub(**k)
        monkeypatch.setattr(gd, "_ac", sahte)
        return sahte, t45._kayitli_proje()

    return kur


def _derle(pd, model=None):
    return gd.apk_derle(
        1, pd, pg.Isler(), model=model or t45.Model(), bekle=lambda s: None, imzali=True
    )


# ------------------------------------------------------------------ mühür


def test_x25519_rfc7748_vektoru():
    a = bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
    beklenen = "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a"
    assert muhur.acik_anahtar(a).hex() == beklenen


@pytest.mark.parametrize("n", [0, 1, 15, 16, 17, 63, 64, 65, 1000, 4096])
def test_muhur_pynacl_ile_acilir(n):
    ozel = nacl_public.PrivateKey.generate()
    mesaj = hashlib.sha256(str(n).encode()).digest() * (n // 32 + 1)
    mesaj = mesaj[:n]
    sifreli = muhur.muhurle(mesaj, bytes(ozel.public_key))
    assert len(sifreli) == n + 48
    assert nacl_public.SealedBox(ozel).decrypt(sifreli) == mesaj


def test_muhur_her_seferde_farkli():
    ozel = nacl_public.PrivateKey.generate()
    a = muhur.muhurle(b"gizli", bytes(ozel.public_key))
    b = muhur.muhurle(b"gizli", bytes(ozel.public_key))
    assert a != b and b"gizli" not in a


# ------------------------------------------------------------------ imzalı derleme


def test_ilk_imzali_derleme_anahtar_uretir_ve_saklar(ortam):
    gh, pd = ortam()
    sonuc = _derle(pd)
    assert "İmzalı APK hazır" in sonuc
    assert pd.apk_al(1) == ("uyg-app-release-imzali.apk", b"IMZALI!")
    _, durum = pd.al(1)
    imza = durum["imza"]
    assert imza["anahtar"] == ANAHTAR and len(imza["parola"]) >= 20
    # sırlar deponun açık anahtarıyla mühürlendi; GitHub tarafı açınca doğru değerler çıkıyor
    assert gh.sirlar == {"BORU_IMZA_PAROLA": imza["parola"], "BORU_IMZA_ANAHTARI": ANAHTAR}
    # tek kullanımlık anahtar eseri GitHub'dan silindi
    assert gh.silinen == ["4"]
    assert gh.dispatch == [("/repos/kurt/boru-uyg/actions/workflows/boru-imzali.yml/dispatches",
                            {"ref": "main"})]  # fmt: skip
    yollar = [e["path"] for e in gh.agac]
    assert ".github/workflows/boru-imzali.yml" in yollar
    # parola hiçbir isteğin gövdesinde açık metin olarak gitmez
    assert all(imza["parola"] not in str(i) for i in gh.istekler)


def test_ikinci_derleme_ayni_anahtari_kullanir(ortam):
    gh, pd = ortam(sonuclar=("success", "success"))
    _derle(pd)
    _, ilk = pd.al(1)
    gh.sirlar.clear()
    gh.silinen.clear()
    _derle(pd)
    _, ikinci = pd.al(1)
    assert ikinci["imza"] == ilk["imza"]
    assert gh.sirlar == {"BORU_IMZA_PAROLA": ilk["imza"]["parola"], "BORU_IMZA_ANAHTARI": ANAHTAR}
    assert gh.silinen == []


def test_hata_duzeltilip_imzali_tekrar_denenir(ortam):
    gh, pd = ortam(sonuclar=("failure", "success"))
    duzeltme = (
        "ÖZET: foo tanımlandı\n=== DOSYA: app/src/main/java/a/MainActivity.kt\n"
        '<<<<<<< ARA\nprintln("x")\n=======\nprintln("foo")\n>>>>>>> YENİ\n'
    )
    sonuc = _derle(pd, t45.Model(duzeltme))
    assert "İmzalı APK hazır" in sonuc and "1 derleme hatasını" in sonuc
    assert len(gh.dispatch) == 2


def test_android_olmayan_proje(ortam, monkeypatch):
    monkeypatch.setattr(gd, "_ac", SahteImzaliGitHub())
    pd = t45._kayitli_proje({"P/app.py": "print(1)\n"}, sohbet=2)
    assert "yalnızca Android" in gd.apk_derle(2, pd, pg.Isler(), bekle=lambda s: None, imzali=True)


def test_imza_paketi():
    ad, bayt = gd.imza_paketi("Uyg.zip", {"anahtar": ANAHTAR, "parola": "p@ss"})
    assert ad.endswith("-imza-anahtari.zip")
    with zipfile.ZipFile(io.BytesIO(bayt)) as z:
        assert z.read("boru.jks") == b"PKCS12-sahte-anahtar"
        assert "p@ss" in z.read("BENI_OKU.txt").decode()


def test_is_akisi_imzali():
    yaml = pytest.importorskip("yaml")
    p = t45._proje()
    metin = pg.imzali_is_akisi(p)
    veri = yaml.safe_load(metin)
    assert list(veri[True]) == ["workflow_dispatch"]  # yalnızca BÖRÜ başlatır
    assert "BORU_IMZA_ANAHTARI" in metin and "android.injected.signing.store.file" in metin
    assert "retention-days: 1" in metin


def test_is_akisi_baslat_gec_taninirsa_tekrar(monkeypatch):
    kodlar = [404, 422, 204]
    monkeypatch.setattr(gd, "_istek", lambda *a, **k: (kodlar.pop(0), {}))
    gd.is_akisi_baslat("kurt/d", "boru-imzali.yml", "main", bekle=lambda s: None)
    assert kodlar == []


# ------------------------------------------------------------------ komutlar


@pytest.mark.parametrize(
    "metin,beklenen",
    [
        ("imzalı apk yap", "imzali"),
        ("İmzalı APK derle", "imzali"),
        ("imzalı apk onaylıyorum", "imzali_onay"),
        ("imza anahtarını ver", "imza_indir"),
        ("imza dosyasını indir", "imza_indir"),
        ("apk yap", "apk"),
    ],
)
def test_komutlar(metin, beklenen):
    assert pg.komut_coz(metin)[0] == beklenen
