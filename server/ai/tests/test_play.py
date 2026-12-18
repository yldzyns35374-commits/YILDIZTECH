"""Google Play sürümü: dağıtım ayarı, cevap bildirme, gizlilik sayfası, kod değişikliği kapalı."""

import base64
import io
import urllib.parse

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import config
from server.ai.core import icerik_bildirimi as ib
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import GuvenlikDeposu
from server.ai.interfaces import web

BASIC = "Basic " + base64.b64encode(b"sahip:sifre").decode()
FORM = "https://docs.google.com/forms/d/e/abc/formResponse|entry.1|entry.2|entry.3"


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("BORU_BILDIRIM_FORMU", raising=False)
    monkeypatch.setenv("BORU_DATA_DIR", str(tmp_path))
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
    return web.app.test_client(), depo, tmp_path


# --- dağıtım ---
@pytest.mark.parametrize(
    "deger,beklenen,android",
    [("play", "play", True), ("TAM", "tam", True), ("", "sunucu", False), ("x", "sunucu", False)],
)
def test_dagitim(monkeypatch, deger, beklenen, android):
    monkeypatch.setenv("BORU_DAGITIM", deger)
    assert config.dagitim() == beklenen and config.android_mi() is android


def test_play_menusunde_cihaz_esleme_yok(ortam, monkeypatch):
    c, _, _ = ortam
    monkeypatch.setenv("BORU_DAGITIM", "play")
    html = c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert 'href="/cihazlar"' not in html and 'href="/gizlilik"' in html
    monkeypatch.setenv("BORU_DAGITIM", "tam")
    assert 'href="/cihazlar"' in c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)


# --- gizlilik ---
def test_play_surumunde_onay_rozeti_yok(ortam, monkeypatch):
    c, _, _ = ortam
    rozet = 'd="M7.5 12.3l3 3 6-6.3"'
    monkeypatch.setenv("BORU_DAGITIM", "play")
    assert rozet not in c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    monkeypatch.setenv("BORU_DAGITIM", "tam")
    assert rozet in c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)


def test_play_manifesti_bildirim_iznini_kaldirmaz():
    from pathlib import Path

    kok = Path(__file__).resolve().parents[3]
    manifest = (kok / "android/app/src/play/AndroidManifest.xml").read_text(encoding="utf-8")
    for izin in ("POST_NOTIFICATIONS", "RECEIVE_BOOT_COMPLETED"):
        assert f'permission.{izin}" tools:node="remove"' not in manifest
    assert 'REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" tools:node="remove"' in manifest


def test_gizlilik_sayfasi_girissiz_acilir(ortam):
    c, _, _ = ortam
    r = c.get("/gizlilik")
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "<h1>BÖRÜ Gizlilik Politikası</h1>" in html
    assert "<li>" in html and "<b>Groq" in html and "<script" not in html.lower()


def test_gizlilik_dosyasi_yoksa_404(ortam, monkeypatch, tmp_path):
    c, _, _ = ortam
    monkeypatch.setattr(web, "GIZLILIK_DOSYASI", tmp_path / "yok.md")
    assert c.get("/gizlilik").status_code == 404


def test_basit_markdown_kacis_yapar():
    html = web.basit_markdown("# Başlık\n- <script>x</script> **kalın**\n\nmetin `kod`")
    assert "&lt;script&gt;" in html and "<b>kalın</b>" in html
    assert html.endswith("<p>metin <code>kod</code></p>") and "</ul>" in html
    assert web.basit_markdown("- son madde").endswith("</ul>")


# --- cevap bildirme ---
def test_form_ayari():
    assert ib.form_ayari(FORM)[1:] == ("entry.1", "entry.2", "entry.3")
    assert ib.form_ayari("") is None
    assert ib.form_ayari("http://docs.google.com/x|entry.1|entry.2|entry.3") is None
    assert ib.form_ayari("https://kotu.example/x|entry.1|entry.2|entry.3") is None
    assert ib.form_ayari("https://docs.google.com/x|a|entry.2|entry.3") is None
    assert ib.form_ayari("https://docs.google.com/x|entry.1|entry.2") is None


def test_depo_maskeler_ve_listeler(tmp_path):
    d = ib.BildirimDeposu(tmp_path / "b.db")
    no = d.ekle("yanlis", "Cevap", soru="IBAN TR33 0006 1005 1978 6457 8413 26", aciklama="a")
    kayit = d.kayit(no)
    assert "1978 6457" not in kayit["soru"] and kayit["iletildi"] == 0
    d.iletildi_isaretle(no)
    assert d.liste()[0]["iletildi"] == 1 and d.kayit(999) is None
    with pytest.raises(ValueError):
        d.ekle("saçma", "x")
    with pytest.raises(ValueError):
        d.ekle("diger", "  ")


def test_ilet_form_gonderir(monkeypatch):
    gonderilen = {}

    class Yanit(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def sahte(istek, timeout):
        gonderilen["url"], gonderilen["govde"] = istek.full_url, istek.data.decode()
        return Yanit()

    monkeypatch.setattr(ib.urllib.request, "urlopen", sahte)
    kayit = {"neden": "uygunsuz", "cevap": "kötü", "soru": "s", "aciklama": "neden"}
    assert ib.ilet(kayit, ib.form_ayari(FORM))
    alanlar = urllib.parse.parse_qs(gonderilen["govde"])
    assert alanlar["entry.1"] == ["kötü"] and alanlar["entry.3"] == ["s"]
    assert alanlar["entry.2"] == ["Uygunsuz ya da rahatsız edici: neden"]
    assert not ib.ilet(kayit, None)

    def hata(*a, **k):
        raise OSError("ağ yok")

    monkeypatch.setattr(ib.urllib.request, "urlopen", hata)
    assert not ib.ilet(kayit, ib.form_ayari(FORM))


def test_bildir_form_varsa_iletir(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_BILDIRIM_FORMU", FORM)
    monkeypatch.setattr(ib, "ilet", lambda kayit, ayar: True)
    d = ib.BildirimDeposu(tmp_path / "b.db")
    no, iletilecek = ib.bildir(d, "diger", "cevap", arka_planda=False)
    assert iletilecek and d.kayit(no)["iletildi"] == 1
    monkeypatch.setattr(ib, "ilet", lambda kayit, ayar: False)
    no, _ = ib.bildir(d, "diger", "cevap", arka_planda=False)
    assert d.kayit(no)["iletildi"] == 0


def test_bildir_arka_planda(tmp_path, monkeypatch):
    monkeypatch.setenv("BORU_BILDIRIM_FORMU", FORM)
    calisti = []
    monkeypatch.setattr(
        ib.threading,
        "Thread",
        lambda target, **k: type("T", (), {"start": lambda self: calisti.append(target)})(),
    )
    _, iletilecek = ib.bildir(ib.BildirimDeposu(tmp_path / "b.db"), "diger", "c")
    assert iletilecek and len(calisti) == 1


def test_bildir_endpoint(ortam):
    c, depo, _ = ortam
    h = {"Authorization": BASIC}
    r = c.post("/v1/bildir", json={"neden": "yanlis", "cevap": "2+2=5", "soru": "2+2?"}, headers=h)
    veri = r.get_json()
    assert r.status_code == 200 and veri["tamam"] and not veri["iletilecek"]
    assert "telefonda kaydedildi" in veri["mesaj"]
    assert ib.BildirimDeposu().liste()[0]["cevap"] == "2+2=5"
    assert depo.denetim(1)[0]["olay"] == "icerik_bildirimi"
    assert c.post("/v1/bildir", json={"neden": "x", "cevap": "a"}, headers=h).status_code == 400
    assert c.post("/v1/bildir", json={"neden": "diger", "cevap": ""}, headers=h).status_code == 400
    assert c.post("/v1/bildir", json={"neden": "diger", "cevap": "a"}).status_code == 401


def test_bildir_endpoint_form_ile(ortam, monkeypatch):
    c, _, _ = ortam
    monkeypatch.setenv("BORU_BILDIRIM_FORMU", FORM)
    monkeypatch.setattr(ib, "ilet", lambda kayit, ayar: True)
    # İletim iş parçacığı test bitmeden, sahte ilet() yerindeyken çalışsın (ağa çıkmasın)
    monkeypatch.setattr(
        ib.threading,
        "Thread",
        lambda target, **k: type("T", (), {"start": lambda self: target()})(),
    )
    r = c.post(
        "/v1/bildir", json={"neden": "diger", "cevap": "a"}, headers={"Authorization": BASIC}
    )
    assert "geliştiriciye" in r.get_json()["mesaj"]


def test_sohbet_sayfasinda_bildir_dugmesi(ortam):
    c, _, _ = ortam
    html = c.get("/", headers={"Authorization": BASIC}).get_data(as_text=True)
    assert "bildir-pencere" in html and "/v1/bildir" in html and 'data-neden="tehlikeli"' in html
    # Kaynak bağlantıları tıklanabilir; yalnızca https, metin HTML olarak yorumlanmaz
    assert "function metniYaz" in html and "/https:\\/\\//g" not in html
    assert "const URL_DESENI = /https:" in html


# --- bilinmeyen cevabın nedeni ---
def test_bilinmeyen_nedenini_soyler(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr("server.ai.core.boru_brain.get_api_key", lambda: None)
    b = BoruBrain(SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality())
    monkeypatch.setenv("BORU_DAGITIM", "play")
    assert "Uygulama ayarları" in b.handle("arabam bozuldu").hint
    monkeypatch.setenv("BORU_DAGITIM", "sunucu")
    assert "GROQ_API_KEY" in b.handle("arabam bozuldu").hint
    b.mode = "yerel"
    assert "mod: otomatik" in b.handle("arabam bozuldu").hint
    b.mode = "otomatik"
    monkeypatch.setattr("server.ai.core.boru_brain.get_api_key", lambda: "gsk_x")
    monkeypatch.setattr("server.ai.core.boru_brain.is_online", lambda: False)
    assert b.handle("arabam bozuldu").hint == ""


# --- kendini geliştirme kapalıyken kod değişmez ---
def test_gelisim_kapaliyken_onay_uygulanmaz(tmp_path):
    from server.ai.ols.gelisim import GelisimDeposu, GelisimMotoru

    m = GelisimMotoru(kok=tmp_path, depo=GelisimDeposu(tmp_path / "g.db"), mod="kapali")
    assert "uygulanmaz" in m.onayla(1)
