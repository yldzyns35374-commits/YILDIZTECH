"""🎬 BÖRÜ Video 0.5.0: zaman çizelgesi, seslendirme, ses efektleri, yazı animasyonu, donuk kare,
bulanık arka plan, ters oynatma, hız eğrisi, resim içinde resim, şablonlar ve BÖRÜ ile altyazı."""

import io
import json
import re
import urllib.error
from pathlib import Path

import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, video_duzen
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.video_duzen import coz, ozet
from server.ai.dil import altyazi
from server.ai.guvenlik.depo import GuvenlikDeposu
from server.ai.interfaces import web

KOK = Path(__file__).resolve().parents[3]
VIDEO = KOK / "android/video"
JAVA = VIDEO / "src/main/java/tech/yildiz/boru/video"
BORU = KOK / "android/app/src/main"
H = {"Authorization": "Basic c2FoaXA6c2lmcmU="}


def _oku(ad: str) -> str:
    return (JAVA / ad).read_text(encoding="utf-8")


def _dizi(kaynak: str, ad: str) -> list[str]:
    return re.findall(r'"([^"]*)"', re.search(ad + r" = \{([^}]*)\}", kaynak).group(1))


# ------------------------------------------------------------ uygulama ile BÖRÜ uyumu


def test_sablon_kimlikleri_uygulamayla_ayni():
    s = _oku("Sablonlar.java")
    kimlikler = re.findall(r'new Sablon\("(\w+)"', s)
    assert len(kimlikler) >= 8
    assert set(kimlikler) == set(video_duzen.SABLONLAR) == set(video_duzen.SABLON_ADLARI)


def test_egri_kimlikleri_uygulamada_var():
    k = _oku("Klip.java")
    egriler = _dizi(k, "EGRILER")
    assert len(egriler) == len(_dizi(k, "EGRI_ADLARI"))
    assert set(video_duzen.EGRILER) <= set(egriler)
    assert k.count("{") and "long kaynaktanCikti(" in k and "long ciktidanKaynak(" in k


def test_uygulama_yeni_anahtarlari_karsilar():
    ana = _oku("AnaEkran.java")
    for anahtar in ("sablon", "egri", "arka"):
        assert f'a.has("{anahtar}")' in ana, anahtar


@pytest.mark.parametrize(
    ("metin", "beklenen"),
    [
        ("doğum günü videosu yap", {"sablon": "dogum_gunu"}),
        ("gezi şablonuyla video hazırla", {"sablon": "gezi"}),
        ("mezuniyet videosu hazırla", {"sablon": "basari"}),
        ("romantik şablonu uygula videoya", {"sablon": "romantik"}),
        ("videoyu yavaş hızlı yavaş yap", {"egri": "montaj"}),
        ("videoyu hızlı yavaş hızlı yap", {"egri": "kahraman"}),
        ("videoyu dikey yap, arka planı bulanık olsun", {"arka": "bulanik", "oran": "9:16"}),
        ("bu videoyu 2 kat hızlandır", {"hiz": 2.0}),
    ],
)
def test_yeni_sozlu_komutlar(metin, beklenen):
    assert coz(metin) == beklenen


@pytest.mark.parametrize(
    "metin", ["doğum günü ne zaman", "gezi videosu nasıl yapılır?", "tatildeyim"]
)
def test_sablon_olmayanlar(metin):
    assert coz(metin) is None


def test_ozet_yeni_satirlar():
    s = ozet({"sablon": "dogum_gunu", "egri": "montaj", "arka": "bulanik"})
    assert "🧩 Şablon: 🎂 Doğum günü" in s
    assert "📈 Hız eğrisi: yavaş-hızlı-yavaş" in s
    assert "🌫️ Boşluklar bulanık arka planla dolacak" in s


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda *a, **k: "bulut")
    b = BoruBrain(
        SqliteMemory(tmp_path / "m.db"), classifier=None, personality=Personality(tmp_path / "p.j")
    )
    monkeypatch.setattr(web, "brain", b)
    monkeypatch.setattr(web, "_depo", GuvenlikDeposu(tmp_path / "g.db"))
    monkeypatch.setattr(web, "users", {"sahip": web.generate_password_hash("sifre")})
    web._hits.clear()
    return web.app.test_client()


def test_sablon_sohbetten(ortam):
    j = ortam.post(
        "/ask", json={"text": "doğum günü videosu yap", "sohbet": None}, headers=H
    ).get_json()
    assert j["video_duzen"] == {"sablon": "dogum_gunu"}
    assert "Doğum günü" in j["reply"] and "şablon kendiliğinden uygulanır" in j["reply"]


# ------------------------------------------------------------ otomatik altyazı (BÖRÜ tarafı)


class _Cevap(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_altyazi_bolumler(tmp_path, monkeypatch):
    ses = tmp_path / "ses.m4a"
    ses.write_bytes(b"\x00" * 100)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_deneme")
    istekler = []

    def sahte(istek, timeout):
        istekler.append(istek)
        govde = {
            "text": "Merhaba",
            "segments": [
                {"start": 0.0, "end": 1.5, "text": " Merhaba arkadaşlar"},
                {
                    "start": 1.5,
                    "end": 6.0,
                    "text": " bugün sizlere çok güzel bir yerden, deniz kenarından sesleniyorum",
                },
            ],
        }
        return _Cevap(json.dumps(govde).encode())

    monkeypatch.setattr(altyazi.urllib.request, "urlopen", sahte)
    r = altyazi.yaziya_dok(str(ses))
    seg = r["segmentler"]
    assert seg[0] == {"bas": 0.0, "son": 1.5, "metin": "Merhaba arkadaşlar"}
    assert len(seg) >= 3 and all(len(s["metin"]) <= altyazi.AZAMI_HARF for s in seg)
    assert seg[-1]["son"] == pytest.approx(6.0, abs=0.02)
    # istek: Whisper, Türkçe, zamanlı cevap, anahtar başlıkta
    i = istekler[0]
    assert i.full_url == altyazi.SES_URL and i.get_header("Authorization") == "Bearer gsk_deneme"
    govde = i.data.decode("latin-1")
    for parca in (
        'name="model"',
        altyazi.MODEL,
        "verbose_json",
        'name="language"',
        "tr",
        'filename="ses.m4a"',
    ):
        assert parca in govde


def test_altyazi_hatalari(tmp_path, monkeypatch):
    ses = tmp_path / "ses.m4a"
    ses.write_bytes(b"\x00" * 10)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert "anahtar" in altyazi.yaziya_dok(str(ses))["hata"]
    monkeypatch.setenv("GROQ_API_KEY", "gsk_x")
    assert "okunamadı" in altyazi.yaziya_dok(str(tmp_path / "yok.m4a"))["hata"]

    def yetkisiz(istek, timeout):
        raise urllib.error.HTTPError(istek.full_url, 401, "x", {}, None)

    monkeypatch.setattr(altyazi.urllib.request, "urlopen", yetkisiz)
    assert "geçersiz" in altyazi.yaziya_dok(str(ses))["hata"]
    monkeypatch.setattr(altyazi, "AZAMI_BAYT", 5)
    assert "25 MB" in altyazi.yaziya_dok(str(ses))["hata"]


def test_bol_kisa_satirlara_dokunmaz():
    assert altyazi.bol(
        [{"bas": 1, "son": 2, "metin": "  Selam  "}, {"bas": 2, "son": 3, "metin": " "}]
    ) == [{"bas": 1.0, "son": 2.0, "metin": "Selam"}]


def test_boru_altyazi_kopru_ve_izin_ekrani():
    kopru = (BORU / "python/boru_android.py").read_text(encoding="utf-8")
    assert "def altyazi(" in kopru and "yaziya_dok" in kopru
    man = (BORU / "AndroidManifest.xml").read_text(encoding="utf-8")
    assert ".AltyaziEtkinligi" in man and "tech.yildiz.boru.ALTYAZI" in man
    e = (BORU / "java/tech/yildiz/boru/AltyaziEtkinligi.java").read_text(encoding="utf-8")
    # BÖRÜ de ayrıca onay ister; yalnızca BÖRÜ Video'nun sağlayıcısından gelen ses kabul edilir
    assert "Devam edilsin mi?" in e and '"tech.yildiz.boru.video.ses"' in e
    assert "f.delete()" in e  # geçici kopya silinir


# ------------------------------------------------------------ BÖRÜ Video


def test_video_internetsiz_ve_ses_yalniz_boruye():
    man = (VIDEO / "src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    assert "android.permission.INTERNET" not in man
    assert "android.permission.RECORD_AUDIO" in man
    saglayici = re.search(r"<provider[^>]*SesSaglayici[^>]*/>", man, re.S).group(0)
    assert 'android:exported="false"' in saglayici and 'grantUriPermissions="true"' in saglayici
    ana = _oku("AnaEkran.java")
    # ses yalnızca BÖRÜ paketine, kullanıcı onayından sonra gider
    assert ana.count(".setPackage(BORU_PAKETI)") == 2 and '"Onaylıyorum"' in ana


def test_hazir_sesler_paketli():
    hazir = _dizi(_oku("SesKlibi.java"), "HAZIR")
    assert len(hazir) == 10 == len(_dizi(_oku("SesKlibi.java"), "HAZIR_ADLARI"))
    raw = VIDEO / "src/main/res/raw"
    for ad in hazir:
        assert (raw / f"{ad}.wav").stat().st_size > 1000, ad
    assert (VIDEO / "araclar/ses_efektleri.py").exists()


def test_zaman_cizelgesi_ve_araclar():
    ana = _oku("AnaEkran.java")
    for parca in (
        "class Kirp implements",
        "class Tasi implements",
        "ScaleGestureDetector",
        "cizelgeyiSigdir",
        "Cizelge.FilmSeridi",
        "Cizelge.Cetvel",
        "otomatikKaydir(",
    ):
        assert parca in ana, parca
    for arac in ("kayit", "sesefekti", "altyazi", "sablon", "ust", "arka", "donuk", "ters"):
        assert f'"{arac}")' in ana, arac
    for ikon in (
        "ic_mikrofon",
        "ic_zil",
        "ic_altyazi",
        "ic_sablon",
        "ic_pip",
        "ic_kar",
        "ic_ters",
        "ic_egri",
        "ic_arka",
    ):
        assert (VIDEO / f"src/main/res/drawable/{ikon}.xml").exists(), ikon


def test_disa_aktarma_katmanlari():
    d = _oku("Disari.java")
    assert "setVideoCompositorSettings(new Birlestirici(" in d  # bulanık arka + üst video
    assert "addGap(basUs)" in d  # ses klipleri yerinde
    assert "class YaziKatmani extends BitmapOverlay" in d and "setAlphaScale(" in d
    assert "egriHizi(" in d
    # katmanlar canlı önizlenemezse önizleme katmansız sürer
    o = _oku("Onizleyici.java")
    assert "katmansiz = true" in o and "dinleyici.katmanlarOnizlenemedi()" in o


def test_katman_zamani_ve_animasyon_kaydedilir():
    k = _oku("Katman.java")
    for alan in ('"bas"', '"bit"', '"giris"', '"cikis"', '"altyazi"', '"sablon"'):
        assert k.count(alan) >= 2, alan
    assert len(_dizi(k, "GIRISLER")) == len(_dizi(k, "GIRIS_ADLARI"))
    assert len(_dizi(k, "CIKISLAR")) == len(_dizi(k, "CIKIS_ADLARI"))
    p = _oku("Proje.java")
    assert '"sesler"' in p and '"ustler"' in p and '"arkaPlan"' in p


def test_ters_ve_donuk_kare():
    t = _oku("Tersine.java")
    assert "createInputSurface()" in t and "MediaMuxer" in t and "AZAMI_MS = 30_000" in t
    ana = _oku("AnaEkran.java")
    assert "private void donukKare()" in ana and "Medya.kare(" in ana


def test_surum():
    g = (VIDEO / "build.gradle.kts").read_text(encoding="utf-8")
    surum = re.search(r'videoSurum = "(\d+)\.(\d+)', g)
    assert (int(surum.group(1)), int(surum.group(2))) >= (0, 5)
