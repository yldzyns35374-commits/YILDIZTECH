"""BÖRÜ'nün video asistanı: Türkçe komutu anlar, motoru çalıştırır, Türkçe cevap verir."""

from __future__ import annotations

import json
import os
from pathlib import Path

from . import altyazi, engine
from .engine import MotorHatasi
from .parser import SES_UZANTI, VIDEO_UZANTI, coz, video_komutu_mu

DURUM_DOSYASI = engine.ANA_KLASOR / "durum.json"

_EK_KLASORLER = [Path(k) for k in os.environ.get("BORU_VIDEO_ARAMA", "").split(os.pathsep) if k]

ARAMA_KLASORLERI = [
    *_EK_KLASORLER,
    Path.cwd(),
    Path.home() / "storage" / "dcim" / "Camera",
    Path.home() / "storage" / "shared" / "DCIM" / "Camera",
    Path.home() / "storage" / "downloads",
    Path.home() / "storage" / "movies",
    Path.home() / "storage" / "shared" / "Movies",
    Path.home() / "storage" / "shared" / "WhatsApp" / "Media" / "WhatsApp Video",
    Path.home()
    / "storage"
    / "shared"
    / "Android"
    / "media"
    / "com.whatsapp"
    / "WhatsApp"
    / "Media"
    / "WhatsApp Video",
    engine.CIKTI_KLASORU,
    Path.home(),
]
MUZIK_KLASORLERI = [
    Path.cwd(),
    Path.home() / "storage" / "music",
    Path.home() / "storage" / "shared" / "Music",
    Path.home() / "storage" / "downloads",
    Path.home(),
]

YARDIM = """🎬 BÖRÜ Video komutları (örnekler):
• video seç kamera.mp4      → üzerinde çalışılacak videoyu seç
• son videolar              → telefondaki son videoları listele, "seç 2" ile seç
• ilk 10 saniyeyi kes       → baştan 10 sn sil
• son 5 saniyeyi kes        → sondan 5 sn sil
• sadece ilk 30 saniyeyi al → ilk 30 sn kalsın
• 0:10 ile 0:25 arasını sil / arasını al
• 2 kat hızlandır / yarı hıza yavaşlat
• 10 ile 20 saniye arasını 2 kat hızlandır
• sessiz kısımları sil      → boşlukları otomatik atar
• altyazı ekle              → konuşmayı yazıya çevirip videoya basar (internetsiz)
• a.mp4 b.mp4 birleştir
• dikey yap (Reels/TikTok için)
• başa "YILDIZTECH" yaz / yazı ekle: Merhaba
• müzik ekle sarki.mp3 / hafif müzik ekle
• sesi kapat
• bilgi       → süre ve çözünürlük
• geri al     → bir önceki sürüme dön
Orijinal videoların hiçbir zaman değişmez; her sonuç yeni dosya olur."""


# ------------------------------------------------------------------ durum


def _durum_oku() -> dict:
    try:
        return json.loads(DURUM_DOSYASI.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"aktif": None, "gecmis": [], "liste": []}


def _durum_yaz(durum: dict) -> None:
    DURUM_DOSYASI.parent.mkdir(parents=True, exist_ok=True)
    durum["gecmis"] = durum.get("gecmis", [])[-30:]
    DURUM_DOSYASI.write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8")


def _aktif_yap(yol: Path, durum: dict) -> None:
    if durum.get("aktif") and durum["aktif"] != str(yol):
        durum.setdefault("gecmis", []).append(durum["aktif"])
    durum["aktif"] = str(yol)


# ------------------------------------------------------------------ dosya bulma


def _dosya_bul(ad: str, klasorler: list[Path]) -> Path | None:
    yol = Path(ad).expanduser()
    if yol.is_absolute() or yol.exists():
        return yol if yol.exists() else None
    for k in klasorler:
        aday = k / ad
        if aday.exists():
            return aday
    # Büyük/küçük harf farkını yok say
    alt = ad.lower()
    for k in klasorler:
        if k.is_dir():
            for d in k.iterdir():
                if d.name.lower() == alt:
                    return d
    return None


def _son_dosyalar(klasorler: list[Path], uzantilar: tuple, adet: int = 10) -> list[Path]:
    gorulen, dosyalar = set(), []
    for k in klasorler:
        if not k.is_dir():
            continue
        try:
            for d in k.iterdir():
                if d.is_file() and d.suffix.lower() in uzantilar:
                    gercek = d.resolve()
                    if gercek not in gorulen:
                        gorulen.add(gercek)
                        dosyalar.append(d)
        except OSError:
            continue
    dosyalar.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return dosyalar[:adet]


def _video_coz(adlar: list[str], durum: dict) -> tuple[Path, str]:
    """Kullanılacak videoyu bulur. (yol, açıklama notu) döner."""
    if adlar:
        yol = _dosya_bul(adlar[0], ARAMA_KLASORLERI)
        if yol is None:
            raise MotorHatasi(
                f'"{adlar[0]}" bulunamadı. "son videolar" yazarak listeden seçebilirsin.'
            )
        return yol, ""
    if durum.get("aktif") and Path(durum["aktif"]).exists():
        return Path(durum["aktif"]), ""
    son = _son_dosyalar(ARAMA_KLASORLERI, VIDEO_UZANTI, 1)
    if not son:
        raise MotorHatasi(
            'Hiç video bulamadım. "video seç dosya.mp4" ile göster. '
            "(Termux'ta depolama izni için: termux-setup-storage)"
        )
    return son[0], f"(Video belirtmedin; en son video olan {son[0].name} ile çalıştım.)\n"


def _sure_yaz(sn: float) -> str:
    sn = round(sn, 1)
    if sn < 60:
        return f"{sn:g} sn"
    dk, s = divmod(sn, 60)
    return f"{int(dk)} dk {s:g} sn"


def _sonuc_mesaji(cikti: Path, ne: str, not_: str = "") -> str:
    try:
        b = engine.bilgi(cikti)
        ek = f" ({_sure_yaz(b['sure'])}, {b['genislik']}x{b['yukseklik']})"
    except MotorHatasi:
        ek = ""
    return f"{not_}✅ {ne}{ek}\n📁 {cikti}"


# ------------------------------------------------------------------ ana giriş


def is_video_command(metin: str) -> bool:
    """BÖRÜ'nün komut motoru bu cümleyi video modülüne yönlendirmeli mi?"""
    return video_komutu_mu(metin) and coz(metin) is not None


def handle(metin: str) -> str:
    """Türkçe komutu çalıştırır, kullanıcıya gösterilecek cevabı döndürür."""
    eylem = coz(metin)
    if eylem is None:
        return 'Bu video komutunu anlayamadım. "video yardım" yazarak örnekleri görebilirsin.'
    eylem["_ham"] = metin
    if eylem["eylem"] == "yardim":
        return YARDIM
    if eylem["eylem"] == "altyazi" and not altyazi.hazir_mi():
        return altyazi.KURULUM_MESAJI
    if not engine.ffmpeg_var_mi():
        return "FFmpeg kurulu değil. Kurmak için: pkg install ffmpeg"
    durum = _durum_oku()
    try:
        return _calistir(eylem, durum)
    except MotorHatasi as e:
        return f"⚠️ {e}"
    finally:
        _durum_yaz(durum)


def _calistir(e: dict, durum: dict) -> str:
    tur = e["eylem"]

    if tur == "listele":
        son = _son_dosyalar(ARAMA_KLASORLERI, VIDEO_UZANTI, 10)
        if not son:
            return "Telefonda video bulamadım. Termux'ta depolama izni için: termux-setup-storage"
        durum["liste"] = [str(p) for p in son]
        satirlar = [f"{i}. {p.name}" for i, p in enumerate(son, 1)]
        return (
            "Son videolar:\n"
            + "\n".join(satirlar)
            + "\n\nSeçmek için: boruvideo seç 1   (sohbet modunda sadece: 1)"
        )

    if tur == "sec":
        if e["videolar"]:
            yol, _ = _video_coz(e["videolar"], durum)
        else:
            import re

            m = re.search(r"(\d+)", e.get("_ham", "") or "")
            liste = durum.get("liste") or []
            if not m or not liste:
                return 'Hangi video? Örn: "video seç kamera.mp4" ya da önce "son videolar", sonra "seç 2".'
            i = int(m.group(1)) - 1
            if not 0 <= i < len(liste):
                return (
                    f"Listede {len(liste)} video var; 1 ile {len(liste)} arasında bir numara seç."
                )
            yol = Path(liste[i])
        b = engine.bilgi(yol)
        _aktif_yap(yol, durum)
        return f"🎬 Seçildi: {yol.name} ({_sure_yaz(b['sure'])}, {b['genislik']}x{b['yukseklik']})"

    if tur == "geri_al":
        gecmis = durum.get("gecmis") or []
        while gecmis and not Path(gecmis[-1]).exists():
            gecmis.pop()
        if not gecmis:
            return "Geri alınacak bir adım yok."
        onceki = gecmis.pop()
        durum["aktif"] = onceki
        return f"↩️ Bir önceki sürüme döndüm: {Path(onceki).name}\n(Yeni dosya silinmedi, ciktilar klasöründe duruyor.)"

    if tur == "birlestir":
        adlar = e["videolar"]
        yollar = []
        for ad in adlar:
            yol = _dosya_bul(ad, ARAMA_KLASORLERI)
            if yol is None:
                raise MotorHatasi(f'"{ad}" bulunamadı.')
            yollar.append(yol)
        if len(yollar) == 1 and durum.get("aktif"):
            yollar.insert(0, Path(durum["aktif"]))
        if len(yollar) < 2:
            return 'Birleştirmek için dosya adlarını yaz, örn: "a.mp4 b.mp4 birleştir".'
        cikti = engine.birlestir(yollar)
        _aktif_yap(cikti, durum)
        return _sonuc_mesaji(cikti, f"{len(yollar)} video birleştirildi")

    video, not_ = _video_coz(e["videolar"], durum)

    if tur == "bilgi":
        b = engine.bilgi(video)
        ses = "var" if b["ses_var"] else "yok"
        return (
            f"🎬 {video.name}: {_sure_yaz(b['sure'])}, {b['genislik']}x{b['yukseklik']}, ses {ses}"
        )

    if tur == "bastan_sil":
        cikti, ne = engine.bastan_sil(video, e["sure"]), f"İlk {_sure_yaz(e['sure'])} silindi"
    elif tur == "bastan_tut":
        cikti, ne = engine.bastan_tut(video, e["sure"]), f"İlk {_sure_yaz(e['sure'])} alındı"
    elif tur == "sondan_sil":
        cikti, ne = engine.sondan_sil(video, e["sure"]), f"Son {_sure_yaz(e['sure'])} silindi"
    elif tur == "sondan_tut":
        cikti, ne = engine.sondan_tut(video, e["sure"]), f"Son {_sure_yaz(e['sure'])} alındı"
    elif tur == "aralik_tut":
        cikti = engine.aralik_tut(video, e["bas"], e["son"])
        ne = f"{_sure_yaz(e['bas'])} – {_sure_yaz(e['son'])} arası alındı"
    elif tur == "aralik_sil":
        cikti = engine.aralik_sil(video, e["bas"], e["son"])
        ne = f"{_sure_yaz(e['bas'])} – {_sure_yaz(e['son'])} arası silindi"
    elif tur == "hiz":
        if "bas" in e:
            cikti = engine.bolum_hiz(video, e["bas"], e["son"], e["kat"])
            yer = f"{_sure_yaz(e['bas'])} – {_sure_yaz(e['son'])} arası "
        else:
            cikti, yer = engine.hiz(video, e["kat"]), ""
        ne = yer + (
            f"{e['kat']:g}x hıza getirildi"
            if e["kat"] >= 1
            else f"{1 / e['kat']:g} kat yavaşlatıldı"
        )
    elif tur == "sessizleri_sil":
        cikti, silinen = engine.sessizleri_sil(video)
        ne = f"Sessiz kısımlar silindi, {_sure_yaz(silinen)} kısaldı"
    elif tur == "altyazi":
        cikti = altyazi.altyazi_ekle(video, e.get("dil", "tr"))
        ne = "Altyazı eklendi (.srt dosyası da yanında)"
    elif tur == "dikey":
        cikti, ne = engine.dikey(video), "Dikey (9:16) yapıldı"
    elif tur == "sessiz":
        cikti, ne = engine.sessiz(video), "Ses kaldırıldı"
    elif tur == "yazi":
        if not e.get("yazi"):
            return 'Hangi yazı? Tırnak içinde yaz, örn: başa "YILDIZTECH" yaz'
        cikti = engine.yazi_ekle(video, e["yazi"], e["konum"], e["sure"])
        ne = f"\"{e['yazi']}\" yazısı eklendi"
    elif tur == "muzik":
        if e["sesler"]:
            muzik = _dosya_bul(e["sesler"][0], MUZIK_KLASORLERI)
            if muzik is None:
                raise MotorHatasi(f"\"{e['sesler'][0]}\" bulunamadı.")
        else:
            son = _son_dosyalar(MUZIK_KLASORLERI, SES_UZANTI, 1)
            if not son:
                return 'Müzik dosyası bulamadım. Örn: "müzik ekle sarki.mp3"'
            muzik = son[0]
            not_ += f"(Müzik belirtmedin; en son müzik dosyası {muzik.name} kullanıldı.)\n"
        cikti = engine.muzik_ekle(video, muzik, e["seviye"])
        ne = f"Arkaya {muzik.name} eklendi"
    else:
        return 'Bu komutu henüz yapamıyorum. "video yardım" yazabilirsin.'

    _aktif_yap(cikti, durum)
    return _sonuc_mesaji(cikti, ne, not_)
