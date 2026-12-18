"""BÖRÜ Video 0.15: karaoke altyazı (Whisper kelime zamanları, kelime kelime vurgu)."""

import json
from pathlib import Path

import pytest

from server.ai.core.video_duzen import coz, ozet
from server.ai.dil import altyazi
from server.ai.tests.test_v39 import _Cevap

JAVA = Path(__file__).resolve().parents[3] / "android/video/src/main/java/tech/yildiz/boru/video"


def _k(w, s, e):
    return {"word": w, "start": s, "end": e}


def test_kelime_zamanlari_satirlara_baglanir():
    bolumler = [{"bas": 0.0, "son": 2.0, "metin": " Merhaba, arkadaşlar!"}]
    kel = [_k("Merhaba", 0.1, 0.6), _k("arkadaşlar", 0.8, 1.7)]
    r = altyazi.bol(bolumler, kelimeler=kel)
    assert r == [{"bas": 0.1, "son": 1.7, "metin": "Merhaba, arkadaşlar!",
                  "kelimeler": [[0.1, 0.6], [0.8, 1.7]]}]  # fmt: skip


def test_uzun_bolum_bolunur_ve_satir_sinirlari_gercek_zamandan():
    metin = "bugün sizlere çok güzel bir yerden deniz kenarından sesleniyorum"
    jetonlar = metin.split()
    kel = [_k(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate(jetonlar)]
    r = altyazi.bol([{"bas": 0.0, "son": 5.0, "metin": metin}], kelimeler=kel)
    assert len(r) >= 2 and all(len(s["metin"]) <= altyazi.AZAMI_HARF for s in r)
    assert " ".join(s["metin"] for s in r) == metin
    for s in r:
        assert len(s["kelimeler"]) == len(s["metin"].split())
        assert s["bas"] == s["kelimeler"][0][0] and s["son"] == s["kelimeler"][-1][1]
    assert r[1]["bas"] == pytest.approx(len(r[0]["metin"].split()) * 0.5)


def test_eslesmeyen_kelimeler_komsulardan_doldurulur():
    # Whisper bir kelimeyi farklı yazmış, bir kelime eksik
    bolumler = [{"bas": 0.0, "son": 4.0, "metin": "bir iki üç dört"}]
    kel = [_k("bir", 0.0, 0.5), _k("İKİ.", 1.0, 1.5), _k("dört", 3.0, 3.5)]
    z = altyazi.bol(bolumler, kelimeler=kel)[0]["kelimeler"]
    assert z[0] == [0.0, 0.5] and z[1] == [1.0, 1.5] and z[3] == [3.0, 3.5]
    assert 1.5 <= z[2][0] <= z[2][1] <= 3.0  # “üç” boşluğa yerleşti


def test_kelimeler_bolumlere_dagitilir():
    bolumler = [
        {"bas": 0.0, "son": 1.0, "metin": "selam"},
        {"bas": 1.0, "son": 2.0, "metin": "nasılsın"},
    ]
    kel = [_k("selam", 0.1, 0.8), _k("nasılsın", 1.1, 1.9)]
    r = altyazi.bol(bolumler, kelimeler=kel)
    assert [s["kelimeler"] for s in r] == [[[0.1, 0.8]], [[1.1, 1.9]]]


def test_kelime_zamani_yoksa_eski_bicim():
    r = altyazi.bol([{"bas": 0, "son": 1, "metin": "Selam"}])
    assert r == [{"bas": 0.0, "son": 1.0, "metin": "Selam"}]


def test_istek_kelime_zamani_ister(tmp_path, monkeypatch):
    ses = tmp_path / "ses.m4a"
    ses.write_bytes(b"\x00" * 50)
    monkeypatch.setenv("GROQ_API_KEY", "gsk_deneme")
    istekler = []

    def sahte(istek, timeout):
        istekler.append(istek)
        return _Cevap(json.dumps({
            "segments": [{"start": 0.0, "end": 1.0, "text": " Selam dostum"}],
            "words": [_k("Selam", 0.0, 0.4), _k("dostum", 0.5, 0.9)],
        }).encode())  # fmt: skip

    monkeypatch.setattr(altyazi.urllib.request, "urlopen", sahte)
    r = altyazi.yaziya_dok(str(ses))
    assert r["segmentler"][0]["kelimeler"] == [[0.0, 0.4], [0.5, 0.9]]
    govde = istekler[0].data.decode("latin-1")
    assert govde.count('name="timestamp_granularities[]"') == 2 and "\r\n\r\nword\r\n" in govde


@pytest.mark.parametrize(
    "metin, tur",
    [
        ("videodaki altyazıyı karaoke yap", "vurgu"),
        ("videoda konuşulan kelimeyi vurgula", "vurgu"),
        ("videoda altyazı kelime kelime dolsun yap", "dolum"),
        ("videoda altyazıyı tek kelime yap", "kelime"),
        ("videoda karaoke altyazıyı kapat", "yok"),
    ],
)
def test_karaoke_komutu(metin, tur):
    a = coz(metin)
    assert a == {"karaoke": tur}
    assert ozet(a)[0].startswith("🎤")


def test_java_baglantilari():
    ana = (JAVA / "AnaEkran.java").read_text(encoding="utf-8")
    assert '"kelimeler"' in ana and "Karaoke.ADLAR" in ana and 'a.has("karaoke")' in ana
    assert "Karaoke.etkin" in (JAVA / "Disari.java").read_text(encoding="utf-8")
    katman = (JAVA / "Katman.java").read_text(encoding="utf-8")
    assert '"karaoke"' in katman and '"kelimeler"' in katman
