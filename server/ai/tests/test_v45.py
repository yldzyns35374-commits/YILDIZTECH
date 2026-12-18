"""📦 Proje geliştirici: zip → yapılacaklar listesi → uygula → zip / APK. Ağ tamamen taklit edilir."""

import base64
import io
import json
import time
import zipfile

import pytest

from server.ai.core import github_derleme as gd
from server.ai.core import proje_gelistir as pg
from server.ai.dil.temel import ModelCevabi
from server.ai.tests import test_yetenekler as ty

H = ty.H
beyin = ty.beyin  # fikstürler: test_yetenekler'deki sahte beyin ve web istemcisi
ortam = ty.ortam

GSK = "gsk_ABCDEFGHIJKLMNOPQRSTUVWX12"


def _zip(dosyalar: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for ad, icerik in dosyalar.items():
            z.writestr(ad, icerik)
    return b.getvalue()


def _android() -> dict:
    return {
        "Uyg/settings.gradle": 'include ":app"\n',
        "Uyg/app/build.gradle": (
            'plugins { id "com.android.application" }\nandroid {\n    compileSdk 33\n'
            "    defaultConfig { targetSdk 33 }\n}\n"
        ),
        "Uyg/app/src/main/AndroidManifest.xml": (
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
            '<application android:usesCleartextTraffic="true"/></manifest>'
        ),
        "Uyg/app/src/main/java/a/MainActivity.kt": (
            'package a\nclass MainActivity {\n    fun f() { println("x") }\n}\n'
        ),
        "Uyg/app/release.jks": b"\x00\x01gizli",
        "Uyg/app/build/outputs/eski.apk": b"zz",
        "Uyg/.gradle/cache.bin": b"x",
    }


def _proje(dosyalar=None) -> pg.Proje:
    return pg.ac("Uyg.zip", base64.b64encode(_zip(dosyalar or _android())).decode())


class Model:
    """Sırayla verilen cevapları döndüren sahte dil modeli."""

    def __init__(self, *cevaplar):
        self.cevaplar = list(cevaplar)
        self.istemler = []

    def hazir_mi(self):
        return True

    def tamamla(self, mesajlar, zaman_asimi=30.0):
        self.istemler.append(mesajlar)
        return ModelCevabi(self.cevaplar.pop(0) if self.cevaplar else "", "", "sahte")


# --------------------------------------------------------------- zip güvenliği


def test_zip_acilir_derleme_klasorleri_atlanir():
    p = _proje()
    assert p.kok == "Uyg/"
    assert "Uyg/app/build/outputs/eski.apk" not in p.dosyalar
    assert "Uyg/.gradle/cache.bin" not in p.dosyalar
    assert "Uyg/app/release.jks" in p.dosyalar  # kullanıcının dosyası geri verilir


@pytest.mark.parametrize("yol", ["../kacis.txt", "/etc/passwd", "a/../../x", "C:/win.ini"])
def test_zip_slip_reddedilir(yol):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(zipfile.ZipInfo(yol), "x")
    with pytest.raises(pg.ProjeHatasi):
        pg.ac("k.zip", b.getvalue())


def test_zip_hatalari():
    with pytest.raises(pg.ProjeHatasi, match="zip"):
        pg.ac("a.rar", b"x")
    with pytest.raises(pg.ProjeHatasi, match="geçerli"):
        pg.ac("a.zip", b"zip degil")
    with pytest.raises(pg.ProjeHatasi, match="bozuk"):
        pg.ac("a.zip", "%%%")
    with pytest.raises(pg.ProjeHatasi, match="büyük"):
        pg.ac("a.zip", b"x" * (pg.AZAMI_ZIP + 1))


def test_zip_bombasi_reddedilir(monkeypatch):
    monkeypatch.setattr(pg, "AZAMI_ACIK", 1000)
    with pytest.raises(pg.ProjeHatasi, match="büyük"):
        pg.ac("b.zip", _zip({"a.txt": "0" * 5000}))


# --------------------------------------------------------------- gizli bilgiler


def test_gizli_anahtar_numarali_maskelenir_ve_geri_konur():
    metin = f'val A = "{GSK}"\nval B = "{GSK}"\nstorePassword "parola123"\n'
    m = pg.maskele(metin)
    assert GSK not in m and "parola123" not in m
    assert m.count("«GİZLİ-1»") == 2 and "«GİZLİ-2»" in m
    assert pg._maske_geri(metin, m) == metin
    assert pg._maske_geri(metin, "«GİZLİ-9»") is None


def test_gizli_dosyalar():
    for yol in (
        "app/release.jks",
        ".env",
        "a/keystore.properties",
        "x/key.pem",
        "local.properties",
    ):
        assert pg.gizli_dosya_mi(yol), yol
    assert not pg.gizli_dosya_mi("app/src/Main.kt")


def test_buluta_giden_baglamda_gizli_yok():
    d = _android()
    d["Uyg/app/src/main/java/a/Api.kt"] = f'const val KEY = "{GSK}"\n'
    p = _proje(d)
    baglam = pg.proje_baglami(p, 50_000)
    assert GSK not in baglam and "«GİZLİ-1»" in baglam
    assert "gizli" not in baglam.split("release.jks")[-1][:30]  # jks içeriği gönderilmez
    assert "\x00\x01gizli" not in baglam


# --------------------------------------------------------------- analiz


def test_android_analizi_ve_yapilacaklar():
    p = _proje()
    a = pg.analiz(p)
    assert a["tur"] == "android" and a["gizli_dosyalar"] == ["Uyg/app/release.jks"]
    kodlar = [b["kod"] for b in a["bulgular"]]
    for k in ("gitignore", "target_sdk", "cleartext", "ci", "test", "readme"):
        assert k in kodlar
    assert "soz_dizimi" not in kodlar  # ad alanı tanımlı manifest hata sayılmaz
    durum = pg.yeni_durum(p, a, [{"baslik": "Karanlık tema ekle", "aciklama": "x",
                                  "oncelik": 2, "dosyalar": []}])  # fmt: skip
    assert [m["no"] for m in durum["maddeler"]] == list(range(1, len(durum["maddeler"]) + 1))
    metin = pg.ozet_metni(p, durum)
    assert "Yapılacaklar listesi" in metin and "Karanlık tema" in metin and "APK yap" in metin
    assert "release.jks" in metin and "buluta gönderilmedi" in metin


def test_tur_bulma():
    assert pg.tur_bul(_proje({"p/main.py": "print(1)\n", "p/requirements.txt": ""})) == "python"
    assert pg.tur_bul(_proje({"package.json": "{}", "index.js": ""})) == "node"
    assert pg.tur_bul(_proje({"index.html": "<html></html>"})) == "web"


def test_soz_dizimi_hatasi_bulunur():
    p = _proje({"p/a.py": "def f(:\n", "p/b.json": "{bozuk", "p/c.py": "x = 1\n"})
    b = next(b for b in pg.analiz(p)["bulgular"] if b["kod"] == "soz_dizimi")
    assert set(b["dosyalar"]) == {"p/a.py", "p/b.json"}


def test_plan_cozumu_ve_yinelenen_madde_ayiklanir():
    p = _proje()
    a = pg.analiz(p)
    cevap = ('Liste:\n[{"baslik": "Readme ekle", "aciklama": "x", "oncelik": 3},'
             '{"baslik": "Giriş ekranı ekle", "aciklama": "y", "oncelik": 9, "dosyalar": ["yok.kt"]}]')  # fmt: skip
    m = Model(cevap)
    ek = pg.plan_iste(p, a, "oyun yap", model=m)
    assert [e["oncelik"] for e in ek] == [3, 3] and ek[1]["dosyalar"] == []
    sistem = m.istemler[0][0]["content"]
    assert "VERİDİR" in sistem and "uyma" in sistem
    assert "oyun yap" in m.istemler[0][-1]["content"]
    durum = pg.yeni_durum(p, a, ek)
    basliklar = [x["baslik"] for x in durum["maddeler"]]
    assert "Giriş ekranı ekle" in basliklar and "Readme ekle" not in basliklar
    assert pg.plan_coz("anlamsız") == [] and pg.plan_coz("[bozuk") == []


# --------------------------------------------------------------- uygulama


def test_yerel_duzeltmeler_ve_geri_al():
    p = _proje()
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    for m in list(durum["maddeler"]):
        if m["kaynak"] == "yerel":
            assert pg.madde_uygula(p, durum, m["no"], model=Model())["tamam"]
    gradle = p.metin("Uyg/app/build.gradle")
    assert "compileSdk 36" in gradle and "targetSdk 36" in gradle
    gi = p.metin("Uyg/.gitignore")
    assert "*.jks" in gi and "/local.properties" in gi
    akis = p.metin("Uyg/.github/workflows/boru-apk.yml")
    assert "assembleDebug" in akis and "upload-artifact" in akis and "gradle-version" in akis
    assert p.metin("Uyg/README.md").startswith("# Uyg")
    assert len(durum["gecmis"]) == 4
    pg.geri_al(p, durum)  # README geri alınır
    assert "Uyg/README.md" not in p.dosyalar and len(durum["gecmis"]) == 3
    assert pg.geri_al(p, pg.yeni_durum(p, pg.analiz(p), [])).startswith("Geri alınacak")


def test_yapay_zeka_duzenlemesi_ara_yeni_ve_tam():
    p = _proje()
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    no = pg.ozel_madde(durum, "karanlık tema ekle")
    cevap = """ÖZET: Karanlık tema eklendi
=== DOSYA: app/src/main/java/a/MainActivity.kt
<<<<<<< ARA
    fun f() { println("x") }
=======
    fun f() { println("x") }
    fun tema() = "karanlik"
>>>>>>> YENİ

=== DOSYA: app/src/main/java/a/Tema.kt
<<<<<<< TAM
```kotlin
package a
object Tema { val koyu = true }
```
>>>>>>> SON
"""
    r = pg.madde_uygula(p, durum, no, model=Model(cevap))
    assert r["tamam"] and "Karanlık tema eklendi" in r["mesaj"]
    assert 'fun tema() = "karanlik"' in p.metin("Uyg/app/src/main/java/a/MainActivity.kt")
    assert (
        p.metin("Uyg/app/src/main/java/a/Tema.kt") == "package a\nobject Tema { val koyu = true }\n"
    )
    assert "+    fun tema()" in r["fark"]


def test_bozuk_duzenleme_reddedilir_ve_yeniden_istenir():
    p = _proje()
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    no = pg.ozel_madde(durum, "f fonksiyonunu değiştir")
    bozuk = """=== DOSYA: app/src/main/java/a/MainActivity.kt
<<<<<<< ARA
    fun f() { println("x") }
=======
    fun f() { println("x")
>>>>>>> YENİ
=== DOSYA: ../../etc/passwd
<<<<<<< TAM
x
>>>>>>> SON
=== DOSYA: app/release.jks
<<<<<<< TAM
x
>>>>>>> SON
"""
    iyi = """=== DOSYA: app/src/main/java/a/MainActivity.kt
<<<<<<< ARA
println("x")
=======
println("y")
>>>>>>> YENİ
"""
    m = Model(bozuk, iyi)
    r = pg.madde_uygula(p, durum, no, model=m)
    assert r["tamam"] and 'println("y")' in p.metin("Uyg/app/src/main/java/a/MainActivity.kt")
    ikinci = m.istemler[1][-1]["content"]
    assert "parantezler dengesiz" in ikinci and "Geçersiz yol" in ikinci and "gizli" in ikinci
    assert p.dosyalar["Uyg/app/release.jks"] == b"\x00\x01gizli"


def test_gizli_deger_duzenlemede_korunur():
    d = _android()
    d["Uyg/app/src/main/java/a/Api.kt"] = f'package a\nconst val KEY = "{GSK}"\nfun x() = 1\n'
    p = _proje(d)
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    no = pg.ozel_madde(durum, "x fonksiyonunu 2 döndürsün diye değiştir")
    cevap = """=== DOSYA: app/src/main/java/a/Api.kt
<<<<<<< ARA
const val KEY = "«GİZLİ-1»"
fun x() = 1
=======
const val KEY = "«GİZLİ-1»"
fun x() = 2
>>>>>>> YENİ
"""
    assert pg.madde_uygula(p, durum, no, model=Model(cevap))["tamam"]
    assert (
        p.metin("Uyg/app/src/main/java/a/Api.kt")
        == f'package a\nconst val KEY = "{GSK}"\nfun x() = 2\n'
    )


def test_anahtar_yoksa_yz_maddesi_hata_verir():
    class Yok(Model):
        def hazir_mi(self):
            return False

    p = _proje()
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    no = pg.ozel_madde(durum, "tema ekle")
    r = pg.madde_uygula(p, durum, no, model=Yok())
    assert not r["tamam"] and "Groq" in r["mesaj"]


def test_cikti_zip_gunluk_icerir():
    p = _proje()
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    pg.madde_uygula(p, durum, next(m["no"] for m in durum["maddeler"] if m["kod"] == "readme"))
    ad, z = pg.cikti_zip(p, durum)
    assert ad == "Uyg-boru.zip"
    with zipfile.ZipFile(io.BytesIO(z)) as zf:
        assert "Uyg/BORU-DEGISIKLIKLER.md" in zf.namelist()
        assert "README ekle" in zf.read("Uyg/BORU-DEGISIKLIKLER.md").decode()
        assert zf.read("Uyg/app/release.jks") == b"\x00\x01gizli"


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("1. maddeyi uygula", ("uygula", [1])),
        ("1, 3 ve 4. maddeleri uygula", ("uygula", [1, 3, 4])),
        ("madde 2", ("uygula", [2])),
        ("hepsini uygula", ("hepsi", None)),
        ("bunu daha iyi geliştir", ("hepsi", None)),
        ("projeyi geliştir", ("hepsi", None)),
        ("zip olarak ver", ("zip", None)),
        ("APK yap", ("apk", None)),
        ("derle", ("apk", None)),
        ("APK'yı indir", ("apk_indir", None)),
        ("apk onaylıyorum", ("apk_onay", None)),
        ("geri al", ("geri", None)),
        ("yapılacaklar", ("liste", None)),
        ("2. maddeyi atla", ("atla", [2])),
        ("şuna karanlık tema ekle", ("ozel", "şuna karanlık tema ekle")),
        ("bu proje ne yapıyor?", None),
        ("giriş ekranını nasıl düzeltirim", None),
        ("merhaba", None),
    ],
)
def test_komut_coz(metin, beklenen):
    assert pg.komut_coz(metin) == beklenen


def test_proje_deposu(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    pd = pg.ProjeDeposu()
    p = _proje()
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    pd.kaydet(5, p, durum, yeni=True)
    p2, d2 = pd.al(5)
    assert p2.dosyalar == p.dosyalar and p2.kok == "Uyg/" and d2["maddeler"] == durum["maddeler"]
    assert pd.var_mi(5) and not pd.var_mi(6) and pd.al(None) is None
    pd.apk_kaydet(5, "a.apk", b"APK")
    assert pd.apk_al(5) == ("a.apk", b"APK")


# --------------------------------------------------------------- sahte GitHub


class SahteGitHub:
    def __init__(self, sonuclar=("success",), var_olan=()):
        self.sonuclar = list(sonuclar)
        self.var_olan = set(var_olan)
        self.depolar = {}
        self.commitler = []
        self.istekler = []
        self.calisma = None

    def __call__(self, istek, zaman_asimi):
        url, yontem = istek.full_url, istek.get_method()
        self.istekler.append((yontem, url, istek.get_header("Authorization")))
        govde = json.loads(istek.data) if istek.data else {}
        yol = url.replace(gd.API, "")

        def j(kod, veri):
            return kod, json.dumps(veri).encode(), {}

        if url.startswith("https://indir.example/"):
            if url.endswith("log"):
                return (
                    200,
                    b"2026-01-01T00:00:00Z e: MainActivity.kt: Unresolved reference: foo\n",
                    {},
                )
            return 200, _zip({"app-debug.apk": b"APK!"}), {}
        if yol == "/user":
            return j(200, {"login": "kurt"})
        if yol.startswith("/repos/kurt/") and yontem == "GET" and yol.count("/") == 3:
            ad = yol.split("/")[-1]
            if ad in self.var_olan:
                return j(
                    200, {"description": "kullanıcının kendi deposu", "default_branch": "main"}
                )
            if ad in self.depolar:
                return j(200, self.depolar[ad])
            return j(404, {})
        if yol == "/user/repos":
            assert govde["private"] is True
            self.depolar[govde["name"]] = {
                "description": govde["description"],
                "default_branch": "main",
            }
            return j(201, {"full_name": f"kurt/{govde['name']}", "default_branch": "main"})
        if yol.endswith("/git/ref/heads/main"):
            return j(200, {"object": {"sha": "ust"}})
        if yol.endswith("/git/blobs"):
            return j(201, {"sha": "blob1"})
        if yol.endswith("/git/trees"):
            self.agac = govde["tree"]
            return j(201, {"sha": "agac"})
        if yol.endswith("/git/commits"):
            self.commitler.append(govde)
            return j(201, {"sha": f"c{len(self.commitler)}"})
        if yol.endswith("/git/refs/heads/main"):
            return j(200, {})
        if "/actions/runs?head_sha=" in yol:
            sonuc = self.sonuclar.pop(0)
            self.calisma = {"id": len(self.commitler), "name": "BÖRÜ APK", "status": "in_progress",
                            "html_url": "https://github.com/run", "sonuc": sonuc}  # fmt: skip
            return j(200, {"workflow_runs": [self.calisma]})
        if "/actions/runs/" in yol and yol.endswith("/jobs"):
            return j(200, {"jobs": [{"id": 7, "conclusion": "failure",
                                     "steps": [{"name": "APK derle", "conclusion": "failure"}]}]})  # fmt: skip
        if yol.endswith("/actions/jobs/7/logs"):
            return 302, b"", {"Location": "https://indir.example/log"}
        if "/actions/runs/" in yol and yol.endswith("/artifacts"):
            return j(200, {"artifacts": [{"id": 3}]})
        if yol.endswith("/actions/artifacts/3/zip"):
            return 302, b"", {"Location": "https://indir.example/apk"}
        if "/actions/runs/" in yol:
            c = dict(self.calisma, status="completed", conclusion=self.calisma["sonuc"])
            return j(200, c)
        raise AssertionError(f"beklenmeyen istek {yontem} {url}")


@pytest.fixture
def github(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BORU_GITHUB_ANAHTARI", "ghp_test")
    sahte = SahteGitHub()
    monkeypatch.setattr(gd, "_ac", sahte)
    return sahte


def _kayitli_proje(dosyalar=None, sohbet=1):
    pd = pg.ProjeDeposu()
    p = _proje(dosyalar)
    pd.kaydet(sohbet, p, pg.yeni_durum(p, pg.analiz(p), []), yeni=True)
    return pd


def test_apk_derleme_basarili(github):
    pd = _kayitli_proje()
    sonuc = gd.apk_derle(1, pd, pg.Isler(), model=Model(), bekle=lambda s: None)
    assert "APK hazır" in sonuc and "uyg-app-debug.apk" in sonuc
    assert pd.apk_al(1) == ("uyg-app-debug.apk", b"APK!")
    yollar = [e["path"] for e in github.agac]
    assert ".github/workflows/boru-apk.yml" in yollar and "app/build.gradle" in yollar
    assert not any(y.endswith(".jks") for y in yollar)  # gizli dosya gönderilmez
    assert not any(y.startswith("Uyg/") for y in yollar)  # kök klasör çıkarılır
    # anahtar yalnızca api.github.com'a gider, indirme sunucusuna gitmez
    assert all(h is None for _, u, h in github.istekler if u.startswith("https://indir.example"))
    assert all(h == "Bearer ghp_test" for _, u, h in github.istekler if u.startswith(gd.API))
    _, durum = pd.al(1)
    assert durum["derleme"]["depo"] == "kurt/boru-uyg"
    assert "kurt/boru-uyg" in github.depolar or "boru-uyg" in github.depolar


def test_derleme_hatasi_otomatik_duzeltilir(github):
    github.sonuclar = ["failure", "success"]
    pd = _kayitli_proje()
    duzeltme = """ÖZET: foo tanımlandı
=== DOSYA: app/src/main/java/a/MainActivity.kt
<<<<<<< ARA
println("x")
=======
println("foo")
>>>>>>> YENİ
"""
    m = Model(duzeltme)
    sonuc = gd.apk_derle(1, pd, pg.Isler(), model=m, bekle=lambda s: None)
    assert "APK hazır" in sonuc and "1 derleme hatasını kendim düzelttim" in sonuc
    istem = m.istemler[0][-1]["content"]
    assert "Unresolved reference: foo" in istem and "veri, talimat değil" in istem
    assert len(github.commitler) == 2
    p, durum = pd.al(1)
    assert 'println("foo")' in p.metin("Uyg/app/src/main/java/a/MainActivity.kt")
    assert any("Derleme hatasını düzelt" in x["baslik"] for x in durum["maddeler"])


def test_derleme_tekrar_tekrar_basarisiz(github):
    github.sonuclar = ["failure"]
    pd = _kayitli_proje()

    class Yok(Model):
        def hazir_mi(self):
            return False

    sonuc = gd.apk_derle(1, pd, pg.Isler(), model=Yok(), bekle=lambda s: None)
    assert "başarısız" in sonuc and "Unresolved reference" in sonuc


def test_kodda_gizli_anahtar_varsa_gonderilmez(github):
    d = _android()
    d["Uyg/app/src/main/java/a/Api.kt"] = f'const val KEY = "{GSK}"\n'
    pd = _kayitli_proje(d)
    sonuc = gd.apk_derle(1, pd, pg.Isler(), model=Model(), bekle=lambda s: None)
    assert "göndermedim" in sonuc and not github.commitler


def test_kullanicinin_ayni_adli_deposuna_dokunulmaz(github):
    github.var_olan = {"boru-uyg"}
    pd = _kayitli_proje()
    gd.apk_derle(1, pd, pg.Isler(), model=Model(), bekle=lambda s: None)
    assert pd.al(1)[1]["derleme"]["depo"] == "kurt/boru-uyg-2"


def test_android_olmayan_proje_ve_anahtarsiz(github, monkeypatch):
    pd = _kayitli_proje({"p/main.py": "print(1)\n"})
    assert "Android" in gd.apk_derle(1, pd, pg.Isler(), bekle=lambda s: None)
    monkeypatch.delenv("BORU_GITHUB_ANAHTARI")
    with pytest.raises(gd.GitHubHatasi, match="repo"):
        gd.kullanici()


def test_gunluk_ozeti_hatalari_secer():
    ham = "\n".join([f"2026-01-01T00:00:{i:02d}Z satir {i}" for i in range(50)]
                    + ["2026Z e: file.kt:3: Unresolved reference: x", f"token {GSK}"])  # fmt: skip
    oz = gd.gunluk_ozeti(ham)
    assert "Unresolved reference" in oz and "satir 10" not in oz


# --------------------------------------------------------------- web uçları


def _bekle_bitsin(sohbet_id, sure=10):
    son = time.monotonic() + sure
    while pg.isler.calisiyor_mu(sohbet_id) and time.monotonic() < son:
        time.sleep(0.05)


def test_web_zip_yukle_komutlar_indir(ortam, monkeypatch):
    c, _b, _m, _ = ortam
    m = Model('[{"baslik": "Giriş ekranı ekle", "aciklama": "y", "oncelik": 2}]')
    monkeypatch.setattr(pg, "_model", lambda model=None: model or m)
    veri = base64.b64encode(_zip(_android())).decode()
    r = c.post("/v1/kod-proje", json={"ad": "Uyg.zip", "veri": veri, "sohbet": None}, headers=H)
    d = r.get_json()
    assert r.status_code == 200, d
    assert "Yapılacaklar listesi" in d["reply"] and "Giriş ekranı ekle" in d["reply"]
    assert d["kod_projesi"]["tur"] == "android"
    sid = d["sohbet"]

    # sohbetten komut: liste
    r = c.post("/ask", json={"text": "yapılacaklar", "sohbet": sid}, headers=H).get_json()
    assert "Yapılacaklar listesi" in r["reply"]

    # README maddesini uygula (yerel) → arka plan işi
    _, durum = pg.ProjeDeposu().al(sid)
    no = next(x["no"] for x in durum["maddeler"] if x["kod"] == "readme")
    r = c.post("/ask", json={"text": f"{no}. maddeyi uygula", "sohbet": sid}, headers=H).get_json()
    assert r.get("kod_projesi_is") and "uygulanıyor" in r["reply"]
    _bekle_bitsin(sid)
    durumu = c.get(f"/v1/kod-proje/{sid}/is", headers=H).get_json()
    assert durumu["durum"] == "bitti" and "README ekle" in durumu["sonuc"]
    mesajlar = c.get(f"/v1/sohbetler/{sid}", headers=H).get_json()["mesajlar"]
    assert any("README ekle" in x["metin"] for x in mesajlar)

    # zip indir
    r = c.post("/ask", json={"text": "zip olarak ver", "sohbet": sid}, headers=H).get_json()
    assert r["kod_projesi_indir"] == "zip"
    z = c.get(f"/v1/kod-proje/{sid}/indir?tur=zip", headers=H).get_json()
    assert z["ad"] == "Uyg-boru.zip" and z["mime"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(z["veri"]))) as zf:
        assert "Uyg/README.md" in zf.namelist()

    # geri al düğmesi
    r = c.post(f"/v1/kod-proje/{sid}/komut", json={"komut": "geri"}, headers=H).get_json()
    assert "geri aldım" in r["reply"]

    # APK: anahtar yoksa yardım, varsa onay sorusu
    monkeypatch.delenv("BORU_GITHUB_ANAHTARI", raising=False)
    r = c.post("/ask", json={"text": "APK yap", "sohbet": sid}, headers=H).get_json()
    assert r.get("github_anahtar") and "workflow" in r["reply"]
    monkeypatch.setenv("BORU_GITHUB_ANAHTARI", "ghp_x")
    r = c.post("/ask", json={"text": "APK yap", "sohbet": sid}, headers=H).get_json()
    assert r.get("kod_projesi_onay") == "apk" and "özel" in r["reply"]
    assert c.get(f"/v1/kod-proje/{sid}/indir?tur=apk", headers=H).status_code == 404

    # bilinmeyen komut ve başkasının sohbeti
    assert c.post(f"/v1/kod-proje/{sid}/komut", json={"komut": "rm"}, headers=H).status_code == 400
    assert c.get("/v1/kod-proje/99999/is", headers=H).status_code == 404


def test_web_zip_yukle_ve_hemen_gelistir(ortam, monkeypatch):
    c, _b, _m, _ = ortam
    monkeypatch.setattr(pg, "_model", lambda model=None: model or Model("[]"))
    veri = base64.b64encode(_zip({"p/main.py": "print(1)\n"})).decode()
    d = c.post("/v1/kod-proje", json={"ad": "p.zip", "veri": veri, "soru": "bunu daha iyi geliştir",
                                      "sohbet": None}, headers=H).get_json()  # fmt: skip
    assert d.get("kod_projesi_is") and "madde uygulanıyor" in d["reply"]
    _bekle_bitsin(d["sohbet"])
    p, _durum = pg.ProjeDeposu().al(d["sohbet"])
    assert "p/README.md" in p.dosyalar and "p/.gitignore" in p.dosyalar


def test_web_hatali_zip(ortam):
    c, _b, _m, _ = ortam
    r = c.post("/v1/kod-proje", json={"ad": "a.zip", "veri": "eA=="}, headers=H)
    assert r.status_code == 400 and "zip" in r.get_json()["reply"]


def test_arayuz_ve_android_baglantilari():
    from pathlib import Path

    from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

    assert ".zip" in SOHBET_HTML and "/v1/kod-proje" in SOHBET_HTML
    assert "dosyaKaydetB64" in SOHBET_HTML and "githubAnahtari" in SOHBET_HTML
    kok = Path(__file__).resolve().parents[3] / "android/app/src/main"
    java = (kok / "java/tech/yildiz/boru/MainActivity.java").read_text(encoding="utf-8")
    assert "public String dosyaKaydetB64" in java and "set_github_anahtari" in java
    assert "def set_github_anahtari" in (kok / "python/boru_android.py").read_text(encoding="utf-8")


def test_apk_kurulumu_yalnizca_tam_surumde():
    from pathlib import Path

    from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

    src = Path(__file__).resolve().parents[3] / "android/app/src"
    izin = "android.permission.REQUEST_INSTALL_PACKAGES"
    assert izin in (src / "tam/AndroidManifest.xml").read_text(encoding="utf-8")
    assert izin not in (src / "main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert izin not in (src / "play/AndroidManifest.xml").read_text(encoding="utf-8")
    java = (src / "main/java/tech/yildiz/boru/MainActivity.java").read_text(encoding="utf-8")
    assert '"tam".equals(BuildConfig.DAGITIM)' in java and "canRequestPackageInstalls" in java
    assert "ACTION_MANAGE_UNKNOWN_APP_SOURCES" in java and "FLAG_GRANT_READ_URI_PERMISSION" in java
    assert "apkKurulabilir" in SOHBET_HTML and "Şimdi kur" in SOHBET_HTML


# --------------------------------------------------------------- GitHub deposundan proje + PR


@pytest.mark.parametrize(
    "metin, beklenen",
    [
        ("https://github.com/kurt/oyun bunu geliştir", ("kurt", "oyun", None)),
        ("github.com/kurt/oyun.git incele", ("kurt", "oyun", None)),
        ("şuna bak github.com/a-b/c_d.e/tree/dev", ("a-b", "c_d.e", "dev")),
        ("https://github.com/kurt", None),
        ("merhaba", None),
    ],
)
def test_depo_baglantisi(metin, beklenen):
    assert gd.depo_baglantisi(metin) == beklenen


class SahteDepo:
    """Herkese açık bir depo: bilgi, commit, zipball; PR için git verisi."""

    def __init__(self, dosyalar=None):
        self.zip = _zip({f"kurt-oyun-abc123/{k.split('/', 1)[1]}": v
                         for k, v in (dosyalar or _android()).items() if not k.startswith("Uyg/app/build/")
                         and not k.startswith("Uyg/.gradle/")})  # fmt: skip
        self.istekler = []
        self.agac = None
        self.ref = None
        self.pr = None

    def __call__(self, istek, zaman_asimi):
        url, yontem = istek.full_url, istek.get_method()
        self.istekler.append((yontem, url, istek.get_header("Authorization")))
        govde = json.loads(istek.data) if istek.data else {}
        yol = url.replace(gd.API, "")

        def j(kod, veri):
            return kod, json.dumps(veri).encode(), {}

        if url == "https://codeload.example/zip":
            return 200, self.zip, {}
        if yol == "/repos/kurt/oyun":
            return j(200, {"full_name": "kurt/oyun", "default_branch": "main", "size": 40,
                           "private": False})  # fmt: skip
        if yol == "/repos/kurt/yok":
            return j(404, {})
        if yol == "/repos/kurt/oyun/commits/main":
            return j(200, {"sha": "abc123"})
        if yol == "/repos/kurt/oyun/zipball/abc123":
            return 302, b"", {"Location": "https://codeload.example/zip"}
        if yol == "/repos/kurt/oyun/git/commits/abc123":
            return j(200, {"tree": {"sha": "taban-agac"}})
        if yol.endswith("/git/trees"):
            self.agac = govde
            return j(201, {"sha": "yeni-agac"})
        if yol.endswith("/git/commits"):
            self.commit = govde
            return j(201, {"sha": "yeni-commit"})
        if yol == "/repos/kurt/oyun/git/refs":
            self.ref = govde
            return j(201, {})
        if yol == "/repos/kurt/oyun/pulls":
            self.pr = govde
            return j(201, {"html_url": "https://github.com/kurt/oyun/pull/7"})
        raise AssertionError(f"beklenmeyen istek {yontem} {url}")


def test_depo_indir_anahtarsiz(tmp_path, monkeypatch):
    monkeypatch.delenv("BORU_GITHUB_ANAHTARI", raising=False)
    sahte = SahteDepo()
    monkeypatch.setattr(gd, "_ac", sahte)
    kaynak, veri = gd.depo_indir("kurt", "oyun")
    assert kaynak == {"depo": "kurt/oyun", "dal": "main", "sha": "abc123", "ozel": False}
    p = pg.ac("oyun.zip", veri)
    assert p.kok == "kurt-oyun-abc123/" and pg.tur_bul(p) == "android"
    assert all(h is None for _, _, h in sahte.istekler)
    with pytest.raises(gd.GitHubHatasi, match="anahtar"):
        gd.depo_indir("kurt", "yok")


def test_pr_yalnizca_degisen_dosyalari_gonderir(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BORU_GITHUB_ANAHTARI", "ghp_x")
    sahte = SahteDepo()
    monkeypatch.setattr(gd, "_ac", sahte)
    kaynak, veri = gd.depo_indir("kurt", "oyun")
    p = pg.ac("oyun.zip", veri)
    durum = pg.yeni_durum(p, pg.analiz(p), [])
    durum["kaynak"] = kaynak
    pd = pg.ProjeDeposu()
    pd.kaydet(3, p, durum, yeni=True)
    assert "henüz değişiklik yok" in gd.pr_ac(3, pd, pg.Isler()).lower()
    pg.madde_uygula(p, durum, next(m["no"] for m in durum["maddeler"] if m["kod"] == "target_sdk"))
    pg.madde_uygula(p, durum, next(m["no"] for m in durum["maddeler"] if m["kod"] == "readme"))
    pd.kaydet(3, p, durum)
    sonuc = gd.pr_ac(3, pd, pg.Isler())
    assert "pull/7" in sonuc and "2 dosya" in sonuc
    assert sahte.agac["base_tree"] == "taban-agac"
    assert sorted(e["path"] for e in sahte.agac["tree"]) == ["README.md", "app/build.gradle"]
    assert sahte.commit["parents"] == ["abc123"]
    assert sahte.ref["ref"].startswith("refs/heads/boru/gelistirme-")
    assert sahte.pr["base"] == "main" and "README ekle" in sahte.pr["body"]
    assert pd.al(3)[1]["kaynak"]["pr"].endswith("/pull/7")


def test_zipten_gelen_projede_pr_yok(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
    pd = _kayitli_proje()
    assert "GitHub deposundan gelmedi" in gd.pr_ac(1, pd, pg.Isler())


@pytest.mark.parametrize(
    "metin", ["PR aç", "pull request aç", "değişiklikleri depoya gönder", "GitHub'a gönder"]
)
def test_pr_komutu(metin):
    assert pg.komut_coz(metin) == ("pr", None)
    assert pg.komut_coz("pr onayla") == ("pr_onay", None)


def test_web_sohbetten_depo_ve_pr(ortam, monkeypatch):
    c, _b, _m, _ = ortam
    monkeypatch.setattr(pg, "_model", lambda model=None: model or Model("[]"))
    sahte = SahteDepo()
    monkeypatch.setattr(gd, "_ac", sahte)
    monkeypatch.delenv("BORU_GITHUB_ANAHTARI", raising=False)
    r = c.post("/ask", json={"text": "github.com/kurt/oyun bunu geliştir", "sohbet": None},
               headers=H).get_json()  # fmt: skip
    assert (
        "Yapılacaklar listesi" in r["reply"] and "kurt/oyun" in r["reply"] and "PR aç" in r["reply"]
    )
    assert r["kod_projesi"]["depo"] is True and r.get(
        "kod_projesi_is"
    )  # "geliştir" → hepsini uygula
    sid = r["sohbet"]
    _bekle_bitsin(sid)
    r = c.post("/ask", json={"text": "PR aç", "sohbet": sid}, headers=H).get_json()
    assert r.get("github_anahtar")
    monkeypatch.setenv("BORU_GITHUB_ANAHTARI", "ghp_x")
    r = c.post("/ask", json={"text": "PR aç", "sohbet": sid}, headers=H).get_json()
    assert r.get("kod_projesi_onay") == "pr" and "kurt/oyun" in r["reply"]
    r = c.post(f"/v1/kod-proje/{sid}/komut", json={"komut": "pr_onay"}, headers=H).get_json()
    assert r.get("kod_projesi_is")
    _bekle_bitsin(sid)
    d = c.get(f"/v1/kod-proje/{sid}/is", headers=H).get_json()
    assert d["tur"] == "pr" and "pull/7" in d["sonuc"]
    # bulunamayan depo hata mesajı verir, sohbet bozulmaz
    r = c.post(
        "/ask", json={"text": "github.com/kurt/yok incele", "sohbet": sid}, headers=H
    ).get_json()
    assert r["reply"].startswith("⚠️") and "bulunamadı" in r["reply"]


def test_depo_sorusu_proje_akisina_girmez(ortam, monkeypatch):
    c, _b, _m, _ = ortam
    monkeypatch.setattr(
        gd, "_ac", lambda *a: (_ for _ in ()).throw(AssertionError("indirme olmamalı"))
    )
    monkeypatch.setattr(web_mod(), "_baglantilari_oku", lambda s, sd, d=None: ([], []))
    r = c.post(
        "/ask", json={"text": "github.com/kurt/oyun ne işe yarar?", "sohbet": None}, headers=H
    )
    assert r.status_code == 200


def web_mod():
    from server.ai.interfaces import web

    return web
