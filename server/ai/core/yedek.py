"""💾 Yedekle / geri yükle: bir cihazın sohbetleri, kaydedilen cevapları, kişisel hafızası,
cevap tarzı ve bekleyen hatırlatıcıları tek bir JSON dosyasında.

Yedek yalnızca kullanıcının telefonunda kalır (kendisi nereye gönderirse oraya gider).
Geri yüklerken mevcut veriler silinmez; yedektekiler eklenir, aynıları atlanır.
"""

import datetime as dt
import re

from server.ai.core.hatirlatici import Cozum, HatirlaticiDeposu, HatirlaticiHatasi
from server.ai.core.kisisel_hafiza import HafizaHatasi, KisiselHafiza
from server.ai.core.sohbet_deposu import ROLLER, SohbetDeposu
from server.ai.core.zamanli_gorev import AZAMI_ISTEM, GorevDeposu, GorevHatasi
from server.ai.core.zamanli_gorev import Cozum as GorevCozumu

UYGULAMA = "BÖRÜ"
SURUM = 1
AZAMI_SOHBET = 2000
AZAMI_MESAJ = 5000  # sohbet başına
AZAMI_METIN = 200_000  # karakter (mesaj ya da belge)
_ZAMAN = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}$")


class YedekHatasi(ValueError):
    pass


def disa_aktar(
    cihaz_id: int | None,
    sd: SohbetDeposu,
    hafiza: KisiselHafiza,
    hatirlaticilar: HatirlaticiDeposu,
    gorevler: GorevDeposu | None = None,
) -> dict:
    veri = {
        "uygulama": UYGULAMA,
        "surum": SURUM,
        "tarih": dt.datetime.now().isoformat(timespec="seconds"),
        "projeler": [{"ad": p["ad"], "talimat": p["talimat"]} for p in sd.projeler(cihaz_id)],
        "asistanlar": [
            {k: a[k] for k in ("ad", "emoji", "talimat", "oneriler")}
            for a in sd.asistanlar(cihaz_id)
        ],
        "sohbetler": sd.disa_aktar(cihaz_id),
        "hafiza": [{"metin": b["metin"], "kaynak": b["kaynak"]} for b in hafiza.liste(cihaz_id)],
        "talimat": hafiza.talimat(cihaz_id),
        "hatirlaticilar": [
            {"zaman": h["zaman"], "metin": h["metin"]} for h in hatirlaticilar.bekleyenler(cihaz_id)
        ],
    }
    if gorevler is not None:
        veri["gorevler"] = [
            {k: g[k] for k in ("istem", "tur", "gunler", "saat", "dakika", "aktif")}
            for g in gorevler.liste(cihaz_id)
        ]
    return veri


def _gorev(g) -> GorevCozumu | None:
    """🔁 Yedekteki görevi denetler; bozuksa None."""
    if not isinstance(g, dict):
        return None
    istem, tur, gunler = g.get("istem"), g.get("tur"), g.get("gunler")
    saat, dakika = g.get("saat"), g.get("dakika")
    if (
        not isinstance(istem, str)
        or not istem.strip()
        or tur not in ("istem", "hatirlat")
        or not isinstance(gunler, str)
        or not gunler
        or not set(gunler) <= set("0123456")
        or len(set(gunler)) != len(gunler)
        or any(not isinstance(x, int) or isinstance(x, bool) for x in (saat, dakika))
        or not (0 <= saat <= 23 and 0 <= dakika <= 59)
    ):
        return None
    return GorevCozumu(istem.strip()[:AZAMI_ISTEM], "".join(sorted(gunler)), saat, dakika, tur)


def _metin(x, sinir: int = AZAMI_METIN) -> str:
    if not isinstance(x, str):
        raise YedekHatasi("Yedek dosyası bozuk.")
    return x[:sinir]


def _zaman(x) -> str:
    simdi = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return x.replace("T", " ") if isinstance(x, str) and _ZAMAN.match(x) else simdi


def _sohbet(s) -> dict:
    if not isinstance(s, dict) or not isinstance(s.get("mesajlar"), list):
        raise YedekHatasi("Yedek dosyası bozuk.")
    mesajlar = []
    for m in s["mesajlar"][:AZAMI_MESAJ]:
        if not isinstance(m, dict) or m.get("rol") not in ROLLER:
            raise YedekHatasi("Yedek dosyası bozuk.")
        mesaj = {
            "rol": m["rol"],
            "metin": _metin(m.get("metin")),
            "ts": _zaman(m.get("ts")),
            "yildiz": int(m.get("yildiz") is True or m.get("yildiz") == 1),
        }
        surumler = m.get("surumler")
        if m["rol"] == "BÖRÜ" and isinstance(surumler, list):
            surumler = [_metin(x) for x in surumler if isinstance(x, str)]
            surumler = surumler[-SohbetDeposu.AZAMI_SURUM :]
            if len(surumler) > 1:
                surum = m.get("surum")
                if not isinstance(surum, int) or isinstance(surum, bool):
                    surum = len(surumler) - 1
                surum = min(max(surum, 0), len(surumler) - 1)
                mesaj.update(surumler=surumler, surum=surum, metin=surumler[surum])
        mesajlar.append(mesaj)
    belgeler = []
    for b in (s.get("belgeler") or [])[: SohbetDeposu.AZAMI_BELGE]:
        if not isinstance(b, dict):
            raise YedekHatasi("Yedek dosyası bozuk.")
        sayfa = b.get("sayfa")
        belgeler.append(
            {
                "ad": _metin(b.get("ad"), 200),
                "metin": _metin(b.get("metin")),
                "sayfa": sayfa if isinstance(sayfa, int) and not isinstance(sayfa, bool) else 0,
            }
        )
    baslik = _metin(s.get("baslik") or "Sohbet", 80).strip() or "Sohbet"
    return {
        "baslik": baslik,
        "olusturma": _zaman(s.get("olusturma")),
        "guncelleme": _zaman(s.get("guncelleme")),
        "sabit": s.get("sabit") in (1, True),
        "arsiv": s.get("arsiv") in (1, True),
        "proje": s["proje"][:40] if isinstance(s.get("proje"), str) else None,
        "asistan": s["asistan"][:60] if isinstance(s.get("asistan"), str) else "",
        "mesajlar": mesajlar,
        "belgeler": belgeler,
    }


def ice_aktar(
    cihaz_id: int | None,
    veri,
    sd: SohbetDeposu,
    hafiza: KisiselHafiza,
    hatirlaticilar: HatirlaticiDeposu,
    gorevler: GorevDeposu | None = None,
) -> dict:
    """Yedeği ekler; ne kadarının eklendiğini döndürür. Bozuk dosyada hiçbir şey eklenmez."""
    if not isinstance(veri, dict) or veri.get("uygulama") != UYGULAMA:
        raise YedekHatasi("Bu bir BÖRÜ yedek dosyası değil.")
    if veri.get("surum") != SURUM:
        raise YedekHatasi("Bu yedek BÖRÜ'nün başka bir sürümünden; uygulamayı güncelle.")
    ham = veri.get("sohbetler") or []
    if not isinstance(ham, list) or len(ham) > AZAMI_SOHBET:
        raise YedekHatasi("Yedek dosyası bozuk ya da çok büyük.")
    sohbetler = [_sohbet(s) for s in ham]  # önce hepsi doğrulanır
    sonuc = {"sohbet": 0, "atlanan_sohbet": 0, "hafiza": 0, "hatirlatici": 0, "talimat": False}
    mevcut_projeler = {p["ad"] for p in sd.projeler(cihaz_id)}
    for p in veri.get("projeler") or []:
        if not isinstance(p, dict) or not isinstance(p.get("ad"), str):
            continue
        try:
            if p["ad"].strip() not in mevcut_projeler:
                sd.proje_olustur(cihaz_id, p["ad"], _metin(p.get("talimat") or "", 2000))
        except (ValueError, YedekHatasi):
            continue
    mevcut_asistanlar = {a["ad"] for a in sd.asistanlar(cihaz_id)}
    for a in veri.get("asistanlar") or []:
        if not isinstance(a, dict) or not isinstance(a.get("ad"), str):
            continue
        try:
            if a["ad"].strip() not in mevcut_asistanlar:
                sd.asistan_olustur(
                    cihaz_id, a["ad"], a.get("emoji"), a.get("talimat"), a.get("oneriler")
                )
        except ValueError:
            continue
    for s in sohbetler:
        if sd.ice_aktar(cihaz_id, s):
            sonuc["sohbet"] += 1
        else:
            sonuc["atlanan_sohbet"] += 1
    for b in veri.get("hafiza") or []:
        try:
            if isinstance(b, dict) and hafiza.ekle(cihaz_id, _metin(b.get("metin"), 500), "elle"):
                sonuc["hafiza"] += 1
        except (HafizaHatasi, YedekHatasi):
            continue
    talimat = veri.get("talimat")
    if isinstance(talimat, str) and talimat.strip() and not hafiza.talimat(cihaz_id):
        try:
            hafiza.talimat_yaz(cihaz_id, talimat)
            sonuc["talimat"] = True
        except HafizaHatasi:
            pass
    mevcut = {(h["zaman"], h["metin"]) for h in hatirlaticilar.bekleyenler(cihaz_id)}
    for h in veri.get("hatirlaticilar") or []:
        try:
            zaman = dt.datetime.fromisoformat(str(h.get("zaman")))
            if (zaman.isoformat(timespec="seconds"), h.get("metin")) in mevcut:
                continue
            hatirlaticilar.ekle(cihaz_id, Cozum(zaman=zaman, metin=_metin(h.get("metin"), 200)))
            sonuc["hatirlatici"] += 1
        except (AttributeError, ValueError, HatirlaticiHatasi):
            continue
    if gorevler is not None:
        sonuc["gorev"] = 0
        varolan = {
            (g["istem"], g["gunler"], g["saat"], g["dakika"]) for g in gorevler.liste(cihaz_id)
        }
        for g in veri.get("gorevler") or []:
            if (c := _gorev(g)) is None or (c.istem, c.gunler, c.saat, c.dakika) in varolan:
                continue
            try:
                yeni = gorevler.ekle(cihaz_id, c)
            except GorevHatasi:
                break  # görev sınırı doldu
            if g.get("aktif") is False:
                gorevler.aktif_yap(cihaz_id, yeni["id"], False)
            varolan.add((c.istem, c.gunler, c.saat, c.dakika))
            sonuc["gorev"] += 1
    return sonuc
