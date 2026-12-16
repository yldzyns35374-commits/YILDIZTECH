"""İlk araç seti: mevcut BÖRÜ yeteneklerinin sarmalayıcıları (yeni iş mantığı yok).

| Araç         | Risk | Kaynak                          |
|--------------|------|---------------------------------|
| saat, tarih  | 0    | boru/router.respond             |
| hesapla      | 0    | core/calc.calculate             |
| hava         | 0    | core/weather.get_weather        |
| hafiza_ara   | 0    | SqliteMemory.search             |
| hafiza_ozet  | 0    | SqliteMemory.stats              |
| metin_analiz | 0    | vision.analiz_et                |
| pil          | 0    | core/cihaz.pil_durumu (Termux)  |
| not_al       | 1    | SqliteMemory.set                |
| hafiza_yaz   | 1    | SqliteMemory.set                |
| bildirim     | 2    | core/cihaz.bildirim (Termux)    |
"""

import re
from datetime import datetime

from server.ai.ajan.kayit import Arac, AracKaydi, AracSonucu, Risk
from server.ai.boru.router import respond
from server.ai.core import cihaz
from server.ai.core.calc import calculate
from server.ai.core.entities import extract_city
from server.ai.core.matcher import normalize
from server.ai.core.weather import get_weather
from server.ai.guvenlik import kapsam
from server.ai.vision import analiz_et

NOT_UZUNLUGU = 2000
METIN_ANALIZ_ONEKI = r"(?:metni|ekranı|ekrani|ekran metnini|bu metni)\s+analiz\s+et"


def _kalip(desen: str, *gruplar: str):
    """Düzenli ifade eşleştiricisi: adlandırılmış grupları parametre yapar."""
    regex = re.compile(desen, re.IGNORECASE)

    def eslestir(metin: str) -> dict | None:
        m = regex.fullmatch(metin.strip())
        if not m:
            return None
        return {g: (m.group(g) or "").strip() for g in gruplar}

    return eslestir


def _ifade(*ifadeler: str):
    """Normalize edilmiş metin bu ifadelerden biriyse eşleşir (parametresiz)."""
    hedef = {normalize(i) for i in ifadeler}
    return lambda metin: {} if normalize(metin) in hedef else None


def _hesap_eslestir(metin: str) -> dict | None:
    temiz = re.sub(r"^(?:hesapla|hesap)\s*:?\s*", "", metin.strip(), flags=re.IGNORECASE)
    temiz = re.sub(r"\s*(?:hesapla|kaç eder|kac eder|kaçtır|kactir)\s*\??$", "", temiz, flags=re.I)
    return {"ifade": temiz} if calculate(temiz) is not None else None


def _hava_eslestir(metin: str) -> dict | None:
    kucuk = metin.lower()
    if "hava" not in kucuk:
        return None
    return {"sehir": extract_city(metin, default="İstanbul")}


_HAFIZA_ARA = (
    _kalip(r"(?:hafızada|hafizada|hafıza|hafiza)\s+ara\s*:?\s*(?P<sorgu>.+)", "sorgu"),
    _kalip(r"(?:hafızada|hafizada)\s+(?P<sorgu>.+?)\s+ara", "sorgu"),
)


def _hafiza_ara_eslestir(metin: str) -> dict | None:
    return next((p for e in _HAFIZA_ARA if (p := e(metin))), None)


def _cihaz_sonucu(metin: str, basari_isareti: str) -> AracSonucu:
    return AracSonucu(metin.startswith(basari_isareti), metin)


def varsayilan_kayit(hafiza) -> AracKaydi:
    """BÖRÜ'nün ilk araç seti. `hafiza` bir SqliteMemory örneğidir."""

    def saat() -> AracSonucu:
        return AracSonucu(True, respond("saat", "", 0, [])[0])

    def tarih() -> AracSonucu:
        return AracSonucu(True, respond("tarih", "", 0, [])[0])

    def hesapla(ifade: str) -> AracSonucu:
        sonuc = calculate(ifade)
        return AracSonucu(sonuc is not None, sonuc or f"Hesaplayamadım: {ifade}")

    def hava(sehir: str) -> AracSonucu:
        return AracSonucu(True, get_weather(sehir))

    def hafiza_ara(sorgu: str) -> AracSonucu:
        bulunan = hafiza.search(sorgu)
        if not bulunan:
            return AracSonucu(True, f"Hafızada '{sorgu}' ile ilgili kayıt yok.", {"sonuc": []})
        satirlar = "; ".join(f"{h['question']} → {h['answer'][:80]}" for h in bulunan)
        return AracSonucu(True, satirlar, {"sonuc": bulunan})

    def hafiza_ozet() -> AracSonucu:
        s = hafiza.stats()
        return AracSonucu(
            True,
            f"Hafızada {s['total']} kayıt var ({s['untrusted']} güvenilmez).",
            {"istatistik": s},
        )

    def metin_analiz(metin: str) -> AracSonucu:
        analiz = analiz_et(metin)
        return AracSonucu(not analiz.bos, analiz.ozet(), analiz.sozluk())

    def pil() -> AracSonucu:
        return _cihaz_sonucu(cihaz.pil_durumu(), "🔋")

    def not_al(metin: str) -> AracSonucu:
        metin = metin.strip()[:NOT_UZUNLUGU]
        temel = f"not {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        anahtar, n = temel, 2
        while hafiza.get(anahtar) is not None:  # aynı saniyedeki notlar birbirini ezmesin
            anahtar, n = f"{temel} ({n})", n + 1
        hafiza.set(anahtar, metin, kind="bilgi", source="kullanici")
        return AracSonucu(True, f"Not aldım ({anahtar}).", {"anahtar": anahtar})

    def hafiza_yaz(soru: str, cevap: str) -> AracSonucu:
        hafiza.set(soru, cevap, kind="bilgi", source="kullanici")
        return AracSonucu(True, f"Hafızaya yazdım: {soru} → {cevap[:80]}")

    def bildirim(mesaj: str) -> AracSonucu:
        return _cihaz_sonucu(cihaz.bildirim("BÖRÜ", mesaj.strip()[:500]), "🔔")

    return AracKaydi(
        [
            Arac(
                "saat",
                "Şu anki saati söyler.",
                Risk.OKUMA,
                saat,
                _ifade("saat kaç", "saat kaçtır", "saati söyle", "saat"),
            ),
            Arac(
                "tarih",
                "Bugünün tarihini söyler.",
                Risk.OKUMA,
                tarih,
                _ifade("tarih", "bugün ne gün", "tarihi söyle", "bugünün tarihi"),
            ),
            Arac("hesapla", "Matematik işlemi yapar.", Risk.OKUMA, hesapla, _hesap_eslestir),
            Arac("hava", "Bir şehrin hava durumunu getirir.", Risk.OKUMA, hava, _hava_eslestir),
            Arac(
                "hafiza_ara",
                "Hafızada arama yapar.",
                Risk.OKUMA,
                hafiza_ara,
                _hafiza_ara_eslestir,
            ),
            Arac(
                "hafiza_ozet",
                "Hafıza istatistiğini verir.",
                Risk.OKUMA,
                hafiza_ozet,
                _ifade("hafıza özeti", "hafıza durumu"),
            ),
            Arac(
                "metin_analiz",
                "Ekran / OCR metnini çözümler (düğmeler, alanlar, varlıklar, hassas bilgi).",
                Risk.OKUMA,
                metin_analiz,
                _kalip(rf"(?:{METIN_ANALIZ_ONEKI})(?:\s*:\s*(?P<metin>.+))?", "metin"),
                onceki_ciktiyi_al="metin",
                yuk_oneki=METIN_ANALIZ_ONEKI,
                yuk_alani="metin",
            ),
            Arac(
                "pil",
                "Telefonun pil durumunu okur (Termux:API).",
                Risk.OKUMA,
                pil,
                _ifade("pil", "pil durumu", "pil ne kadar", "şarj ne kadar", "pil kaç"),
            ),
            Arac(
                "not_al",
                "Hafızaya not kaydeder.",
                Risk.YEREL_YAZMA,
                not_al,
                _kalip(r"not\s+al(?:\s*:?\s*(?P<metin>.+))?|(?:bunu\s+)?kaydet", "metin"),
                onceki_ciktiyi_al="metin",
                ek_kapsamlar=(kapsam.HAFIZA_YAZ,),
            ),
            Arac(
                "hafiza_yaz",
                "Hafızaya soru = cevap kaydı yazar.",
                Risk.YEREL_YAZMA,
                hafiza_yaz,
                _kalip(
                    r"(?:öğret|ogret|hatırla|hatirla)\s*:\s*(?P<soru>.+?)\s*=\s*(?P<cevap>.+)",
                    "soru",
                    "cevap",
                ),
                ek_kapsamlar=(kapsam.HAFIZA_YAZ,),
            ),
            Arac(
                "bildirim",
                "Telefona bildirim gönderir (Termux:API).",
                Risk.DIS_ETKI,
                bildirim,
                _kalip(
                    r"(?:bana\s+)?bildirim\s+(?:gönder|gonder|at|yolla)(?:\s*:?\s*(?P<mesaj>.+))?",
                    "mesaj",
                ),
                onceki_ciktiyi_al="mesaj",
            ),
        ]
    )
