"""Faz 1: web arayüzünde token ile giriş, kapsam denetimi ve boru-guvenlik komutu."""

import base64

import pytest

from server.ai import anayasa
from server.ai.boru.personality import Personality
from server.ai.core.boru_brain import BoruBrain, hafizaya_yazar_mi
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu, cli, totp
from server.ai.interfaces import web

BASIC = "Basic " + base64.b64encode(b"sahip:sifre").decode()


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    brain = BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=None,
        personality=Personality(tmp_path / "p.json"),
    )
    depo = GuvenlikDeposu(tmp_path / "g.db")
    monkeypatch.setattr(web, "brain", brain)
    monkeypatch.setattr(web, "_depo", depo)
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    web._pair_hits.clear()
    return web.app.test_client(), depo, brain


def eslestir(c, depo, kapsamlar=None, ad="Tablet"):
    kod = depo.eslestirme_kodu_olustur(None, kapsamlar)
    r = c.post("/v1/eslestir", json={"kod": kod, "ad": ad})
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def bearer(tok):
    return {"Authorization": f"Bearer {tok}"}


def test_cihaz_sayfasi_herkese_acik_ama_veri_icermez(ortam):
    c, _, _ = ortam
    r = c.get("/c")
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    assert "const TOKEN_MODU = true" in html and "pair-form" in html
    # Sahip sayfası hâlâ parola ister ve token modunda değildir
    assert c.get("/").status_code == 401
    sahip = c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert "const TOKEN_MODU = false" in sahip


def test_eslestirme_ve_token_ile_sohbet(ortam):
    c, depo, _ = ortam
    veri = eslestir(c, depo)
    assert veri["token"].startswith("boru_")
    assert veri["kapsamlar"] == ["sohbet", "hafiza_yaz"]
    r = c.post("/ask", json={"text": "5 + 3"}, headers=bearer(veri["token"]))
    assert r.status_code == 200 and "8" in r.get_json()["reply"]
    ben = c.get("/v1/ben", headers=bearer(veri["token"])).get_json()
    assert ben == {
        "ad": "Tablet",
        "cihaz_id": veri["cihaz_id"],
        "sahip": False,
        "kapsamlar": ["sohbet", "hafiza_yaz"],
    }


def test_gecersiz_token_bearer_ile_reddedilir(ortam):
    c, _, _ = ortam
    r = c.post("/ask", json={"text": "merhaba"}, headers=bearer("boru_sahte"))
    assert r.status_code == 401
    # Tarayıcı parola penceresi açmasın: yanıt Bearer ister, Basic değil
    assert r.headers["WWW-Authenticate"].startswith("Bearer")


def test_iptal_edilen_cihaz_hemen_duser(ortam):
    c, depo, _ = ortam
    veri = eslestir(c, depo)
    r = c.delete(f"/v1/cihazlar/{veri['cihaz_id']}", headers={"Authorization": BASIC})
    assert r.get_json() == {"iptal": True}
    assert c.post("/ask", json={"text": "selam"}, headers=bearer(veri["token"])).status_code == 401
    assert (
        c.delete(f"/v1/cihazlar/{veri['cihaz_id']}", headers={"Authorization": BASIC}).status_code
        == 404
    )


def test_hafiza_yetkisi_olmayan_cihaz_ogretemez(ortam):
    c, depo, brain = ortam
    veri = eslestir(c, depo, kapsamlar={"sohbet"})
    h = bearer(veri["token"])
    r = c.post("/ask", json={"text": "öğret: gizli = sır"}, headers=h)
    assert r.status_code == 403
    assert brain.memory.get("gizli") is None
    assert c.post("/ask", json={"text": "5 + 3"}, headers=h).status_code == 200
    olaylar = [k["olay"] for k in depo.denetim()]
    assert "yetki_reddedildi" in olaylar


def test_sohbet_yetkisi_olmayan_cihaz_soramaz(ortam):
    c, depo, _ = ortam
    veri = eslestir(c, depo, kapsamlar={"hafiza_yaz"})
    r = c.post("/ask", json={"text": "selam"}, headers=bearer(veri["token"]))
    assert r.status_code == 403 and "sohbet" in r.get_json()["hata"]


def test_yonetim_uclari_yetki_ister(ortam):
    c, depo, _ = ortam
    sade = eslestir(c, depo)
    assert c.get("/v1/cihazlar", headers=bearer(sade["token"])).status_code == 403
    assert c.post("/v1/eslestirme-kodu", json={}, headers=bearer(sade["token"])).status_code == 403
    yonetici = eslestir(c, depo, kapsamlar={"sohbet", "yonetim"}, ad="Laptop")
    liste = c.get("/v1/cihazlar", headers=bearer(yonetici["token"])).get_json()["cihazlar"]
    assert {x["ad"] for x in liste} == {"Tablet", "Laptop"}
    assert all("token" not in x for x in liste)


def test_sahip_web_uzerinden_kod_uretir(ortam):
    c, _, _ = ortam
    h = {"Authorization": BASIC}
    r = c.post("/v1/eslestirme-kodu", json={"kapsamlar": "sohbet", "ad": "Saat"}, headers=h)
    assert r.status_code == 201
    kod = r.get_json()["kod"]
    assert len(kod) == 6 and r.get_json()["kapsamlar"] == ["sohbet"]
    veri = c.post("/v1/eslestir", json={"kod": kod}).get_json()
    assert veri["ad"] == "Saat" and veri["kapsamlar"] == ["sohbet"]
    bad = c.post("/v1/eslestirme-kodu", json={"kapsamlar": "uçmak"}, headers=h)
    assert bad.status_code == 400
    assert c.get("/v1/ben", headers=h).get_json()["sahip"] is True


def test_yonetim_kodu_totp_ister(ortam):
    c, depo, _ = ortam
    gizli = depo.totp_kur()
    h = {"Authorization": BASIC}
    istek = {"kapsamlar": "sohbet,yonetim"}
    assert c.post("/v1/eslestirme-kodu", json=istek, headers=h).status_code == 403
    istek["totp"] = totp.kod(gizli)
    assert c.post("/v1/eslestirme-kodu", json=istek, headers=h).status_code == 201
    # Yönetim içermeyen kod TOTP istemez
    assert c.post("/v1/eslestirme-kodu", json={}, headers=h).status_code == 201


def test_yanlis_kod_ve_ip_siniri(ortam):
    c, depo, _ = ortam
    depo.eslestirme_kodu_olustur()
    r = c.post("/v1/eslestir", json={"kod": "000000"})
    assert r.status_code == 400 and r.get_json()["hata"]
    for _ in range(web.ESLESTIRME_LIMITI - 1):
        c.post("/v1/eslestir", json={"kod": "000000"})
    assert c.post("/v1/eslestir", json={"kod": "000000"}).status_code == 429
    assert c.post("/v1/eslestir", data="bozuk").status_code == 429
    assert "eslestirme_sinirlandi" in [k["olay"] for k in depo.denetim()]
    web._pair_hits.clear()
    assert c.post("/v1/eslestir", data="bozuk").status_code == 400
    assert web.eslestirme_limiti("x", now=0) is False


def test_depo_ilk_kullanimda_acilir(monkeypatch, tmp_path):
    monkeypatch.setattr(web, "_depo", None)
    d = web.depo()
    assert d is web.depo()
    assert d.path.parent.name == "guvenlik"


@pytest.mark.parametrize(
    "metin,beklenen",
    [
        ("öğret: a = b", True),
        ("unut: a", True),
        ("düzelt: selam = selamlama", True),
        ("yanlış: doğrusu b", True),
        ("👎", True),
        ("kaydet", True),
        ("Benim adım Ali", True),
        ("ton: resmi", True),
        ("5 + 3", False),
        ("adım ne", False),
        ("hafıza ara: a", False),
        ("merhaba", False),
    ],
)
def test_hafizaya_yazar_mi(metin, beklenen):
    assert hafizaya_yazar_mi(metin) is beklenen


# --- boru-guvenlik komutu ---
def calistir(tmp_path, *argv):
    return cli.main(["--db", str(tmp_path / "g.db"), *argv])


def test_cli_eslestir_listele_iptal(tmp_path, capsys):
    assert calistir(tmp_path, "cihazlar") == 0
    assert "cihaz yok" in capsys.readouterr().out
    assert calistir(tmp_path, "eslestir", "--ad", "Tablet", "--kapsam", "sohbet") == 0
    out = capsys.readouterr().out
    kod = out.split("Eşleştirme kodu: ")[1].split("\n")[0].replace(" ", "")
    depo = GuvenlikDeposu(tmp_path / "g.db")
    cihaz, _ = depo.eslestir(kod)
    assert cihaz.ad == "Tablet"
    assert calistir(tmp_path, "cihazlar") == 0
    assert "Tablet" in capsys.readouterr().out
    assert calistir(tmp_path, "iptal", str(cihaz.id)) == 0
    assert calistir(tmp_path, "iptal", str(cihaz.id)) == 1
    assert calistir(tmp_path, "cihazlar", "--tumu") == 0
    assert "İPTAL" in capsys.readouterr().out
    assert calistir(tmp_path, "denetim", "--son", "10") == 0
    assert "cihaz_iptal" in capsys.readouterr().out


def test_cli_gecersiz_kapsam(tmp_path, capsys):
    assert calistir(tmp_path, "eslestir", "--kapsam", "her_sey") == 2
    assert "Geçerli kapsamlar" in capsys.readouterr().out


def test_cli_totp_akisi(tmp_path, capsys):
    assert calistir(tmp_path, "totp-dene", "--totp", "123456") == 1
    assert calistir(tmp_path, "totp-kur") == 0
    out = capsys.readouterr().out
    gizli = out.split("Anahtar: ")[1].split("\n")[0].strip()
    assert "otpauth://" in out
    # Yönetim yetkisi TOTP ister
    assert calistir(tmp_path, "eslestir", "--kapsam", "yonetim", "--totp", "000000") == 1
    assert calistir(tmp_path, "eslestir", "--kapsam", "yonetim", "--totp", totp.kod(gizli)) == 0
    # Aynı kod ikinci kez geçmez
    assert calistir(tmp_path, "totp-dene", "--totp", totp.kod(gizli)) == 1
    # Kuruluyken yenilemek geçerli kod ister
    assert calistir(tmp_path, "totp-kur", "--totp", "000000") == 1


def test_cli_totp_dene_gecerli(tmp_path, capsys):
    calistir(tmp_path, "totp-kur")
    gizli = capsys.readouterr().out.split("Anahtar: ")[1].split("\n")[0].strip()
    assert calistir(tmp_path, "totp-dene", "--totp", totp.kod(gizli)) == 0
    assert "geçerli" in capsys.readouterr().out


def test_cli_dur_devam(tmp_path, capsys):
    assert calistir(tmp_path, "dur", "--neden", "test") == 0
    assert anayasa.durduruldu_mu()
    assert calistir(tmp_path, "devam") == 0
    assert not anayasa.durduruldu_mu()
    assert calistir(tmp_path, "devam") == 0
    assert "zaten yok" in capsys.readouterr().out


def test_cli_totp_soruyu_gizli_sorar(tmp_path, monkeypatch, capsys):
    calistir(tmp_path, "totp-kur")
    gizli = capsys.readouterr().out.split("Anahtar: ")[1].split("\n")[0].strip()
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": totp.kod(gizli))
    assert calistir(tmp_path, "devam") == 0


# --- sahip için cihaz yönetimi sayfası ---
def test_yonetim_sayfasi_yalnizca_sahibe(ortam):
    c, depo, _ = ortam
    veri = eslestir(c, depo)
    assert c.get("/cihazlar").status_code == 401
    # Token'lı cihaz (yönetim yetkisi olsa bile) bu sayfayı açamaz: yalnızca parola
    assert c.get("/cihazlar", headers=bearer(veri["token"])).status_code == 401
    r = c.get("/cihazlar", headers={"Authorization": BASIC})
    assert r.status_code == 200
    assert r.headers["Cache-Control"] == "no-store"
    html = r.get_data(as_text=True)
    assert "const TOTP_VAR = false" in html
    assert '"yonetim"' in html and "cihaz_eslesti" in html


def test_yonetim_sayfasi_cihaz_adini_kacisli_yazar(ortam):
    c, depo, _ = ortam
    eslestir(c, depo, ad="</script><img src=x onerror=alert(1)>")
    html = c.get("/cihazlar", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert "<img src=x" not in html and "</script><img" not in html


def test_yonetim_sayfasi_totp_durumunu_bilir(ortam):
    c, depo, _ = ortam
    depo.totp_kur()
    html = c.get("/cihazlar", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert "const TOTP_VAR = true" in html


def test_sahip_sohbetinde_yonetim_baglantisi(ortam):
    c, _, _ = ortam
    sahip = c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert 'href="/cihazlar"' in sahip
    assert 'href="/cihazlar"' not in c.get("/c").get_data(as_text=True)


def test_yeni_arayuz_varliklari_yerel(ortam):
    c, _, _ = ortam
    sahip = c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert "Mesaj yaz" in sahip and 'data-komut="neden"' in sahip and 'id="cikis"' not in sahip
    cihaz = c.get("/c").get_data(as_text=True)
    assert 'id="cikis"' in cihaz
    for dosya in ("boru-arka-plan.jpg", "boru-avatar.jpg", "boru-192.png"):
        with c.get(f"/static/{dosya}") as r:
            assert r.status_code == 200 and len(r.data) > 1000
    with c.get("/static/manifest.json") as r:
        manifest = r.get_json()
    # Dış sitelere istek yok: simgeler BÖRÜ'nün kendisinden gelir
    assert all(i["src"].startswith("/static/") for i in manifest["icons"])
    # Sayfa dış siteden kaynak yüklemez (cevaplardaki bağlantıları tanıyan desen hariç)
    for dis in ('src="http', "src='http", 'href="http', "href='http", "url(http", "@import"):
        assert dis not in sahip
