import html as html_lib
import ipaddress
import json
import logging
import os
import queue
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import wraps

from flask import Flask, Response, jsonify, render_template_string, request, send_from_directory
from flask_httpauth import HTTPBasicAuth, HTTPTokenAuth, MultiAuth
from werkzeug.security import check_password_hash, generate_password_hash

from server.ai.core import (
    arka_plan,
    ayarlar,
    baglanti,
    belge,
    calisma,
    cloud,
    config,
    derin_arastirma,
    gecmis_hatirla,
    github_derleme,
    kisisel_hafiza,
    proje_gelistir,
    sistem_kontrol,
    tuval,
    yedek,
)
from server.ai.core import asistan as asistan_mod
from server.ai.core import boru_brain as _beyin
from server.ai.core import icerik_bildirimi as ib
from server.ai.core.boru_brain import BoruBrain, Reply, hafizaya_yazar_mi
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.sohbet_deposu import SohbetDeposu
from server.ai.dil import groq
from server.ai.guvenlik import EslestirmeHatasi, GuvenlikDeposu, kapsam
from server.ai.guvenlik.depo import KOD_SURESI_SN
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML
from server.ai.interfaces.yonetim_sayfasi import YONETIM_HTML
from server.ai.vision import gorsel, resim_uret

app = Flask(__name__)
# Fotoğraf/video karesi gönderimi için (en fazla 3 küçültülmüş görsel)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
YEDEK_SINIRI = 64 * 1024 * 1024  # geri yüklenen yedek dosyası
# Sahip (parola, tarayıcı/APK) ve eşleştirilmiş cihazlar (Bearer token) birlikte
basic = HTTPBasicAuth()
token_auth = HTTPTokenAuth(scheme="Bearer")
auth = MultiAuth(basic, token_auth)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

log = logging.getLogger(__name__)

# Kullanıcı adı ve parola .env'den okunur. Varsayılan parola YOK: herkesçe bilinen
# bir parola, parolasız olmaktan farksızdır.
BORU_USER = os.environ.get("BORU_USER", "yunus")
MIN_PASSWORD_LENGTH = 8


def build_users(user: str, password: str) -> dict[str, str]:
    """Parola boşsa hiçbir kullanıcı tanımlanmaz: her giriş reddedilir."""
    if not password:
        return {}
    return {user: generate_password_hash(password)}


users = build_users(BORU_USER, os.environ.get("BORU_PASS", ""))
if not users:
    log.error("BORU_PASS tanımlı değil: web girişi kapalı. .env dosyasına BORU_PASS=... ekle.")

memory = SqliteMemory()
brain = BoruBrain(memory)
brain_lock = threading.Lock()

_hits: dict[str, deque] = defaultdict(deque)
_pair_hits: dict[str, deque] = defaultdict(deque)
# Eşleştirme kodu tahminine karşı: IP başına 10 dakikada en fazla 5 deneme
ESLESTIRME_LIMITI = 5
ESLESTIRME_PENCERESI_SN = 600

_depo: GuvenlikDeposu | None = None
_depo_lock = threading.Lock()


def depo() -> GuvenlikDeposu:
    """Güvenlik deposu ilk kullanımda açılır (veri klasörü çalışma anında belirlenir)."""
    global _depo
    with _depo_lock:
        if _depo is None:
            _depo = GuvenlikDeposu()
        return _depo


@dataclass(frozen=True)
class Kimlik:
    ad: str
    kapsamlar: frozenset[str]
    cihaz_id: int | None = None  # None: sahip (parola ile giriş)

    @property
    def sahip(self) -> bool:
        return self.cihaz_id is None


# Telefon sunucu modunda uzaktan erişilen adres (ör. http://100.x.y.z:8000); yoksa None
uzak_adres: str | None = None


def _ip(adres: str | None):
    try:
        return ipaddress.ip_address(adres or "")
    except ValueError:
        return None


def yerel_mi(adres: str | None) -> bool:
    ip = _ip(adres)
    return ip is not None and ip.is_loopback


@app.before_request
def ag_denetimi():
    """BORU_IZINLI_AGLAR tanımlıysa yalnızca o ağlardan gelen istekler kabul edilir."""
    aglar = config.izinli_aglar()
    if not aglar:
        return None
    ip = _ip(request.remote_addr)
    if ip is not None and any(ip.version == ag.version and ip in ag for ag in aglar):
        return None
    return jsonify({"hata": "Bu ağdan erişim kapalı."}), 403


@basic.verify_password
def verify_password(username, password):
    if config.sahip_yalniz_yerel() and not yerel_mi(request.remote_addr):
        return None  # uzaktan yalnızca eşleştirilmiş cihazlar (token)
    if username in users and check_password_hash(users.get(username), password):
        return Kimlik(ad=username, kapsamlar=kapsam.SAHIP)
    return None


@token_auth.verify_token
def verify_token(token):
    cihaz = depo().dogrula(token) if token else None
    if cihaz is None:
        return None
    return Kimlik(ad=cihaz.ad, kapsamlar=cihaz.kapsamlar, cihaz_id=cihaz.id)


def kimlik() -> Kimlik | None:
    return auth.current_user()


def _yetki_yok(gerekli: str):
    return jsonify({"hata": f"Bu cihazın '{gerekli}' yetkisi yok."}), 403


def kapsam_gerekli(gerekli: str):
    """Giriş + kapsam denetimi. Yetkisiz istek denetim kaydına işlenir."""

    def sarmal(f):
        @wraps(f)
        @auth.login_required
        def ic(*args, **kwargs):
            k = kimlik()
            if gerekli not in k.kapsamlar:
                depo().denetle("yetki_reddedildi", k.cihaz_id, kapsam=gerekli, yol=request.path)
                return _yetki_yok(gerekli)
            return f(*args, **kwargs)

        return ic

    return sarmal


def _limit_asildi(
    kayit: dict[str, deque], ip: str, limit: int, pencere: float, now: float | None
) -> bool:
    if limit <= 0:
        return False
    now = time.monotonic() if now is None else now
    hits = kayit[ip]
    while hits and now - hits[0] > pencere:
        hits.popleft()
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


def rate_limited(ip: str, now: float | None = None) -> bool:
    if yerel_mi(ip):
        return False  # bu cihazın kendisi (sahip) sınırlanmaz
    return _limit_asildi(_hits, ip, config.rate_limit_per_minute(), 60, now)


def eslestirme_limiti(ip: str, now: float | None = None) -> bool:
    return _limit_asildi(_pair_hits, ip, ESLESTIRME_LIMITI, ESLESTIRME_PENCERESI_SN, now)


HTML = SOHBET_HTML


@app.route("/")
@basic.login_required
def index():
    return render_template_string(HTML, token_modu=False, play=config.dagitim() == "play")


@app.route("/c")
def cihaz_sayfasi():
    """Eşleştirilmiş cihazların arayüzü: sayfa veri içermez, her istek token ister."""
    return render_template_string(HTML, token_modu=True, play=config.dagitim() == "play")


@app.route("/cihazlar")
@basic.login_required
def yonetim_sayfasi():
    """Sahip için cihaz yönetimi: kod üret, cihazları listele ve iptal et."""
    d = depo()
    html = render_template_string(
        YONETIM_HTML,
        kapsamlar=[[k, kapsam.ACIKLAMA[k]] for k in kapsam.KAPSAMLAR],
        varsayilan=sorted(kapsam.VARSAYILAN),
        totp_var=d.totp_var(),
        olaylar=d.denetim(son=20),
        uzak_adres=uzak_adres,
    )
    return html, 200, {"Cache-Control": "no-store"}


def _answer(text: str, status: int = 200):
    """'reply' (arayüz) ve 'answer' (eski istemciler) birlikte döner."""
    return jsonify({"reply": text, "answer": text}), status


class _IstekHatasi(Exception):
    def __init__(self, cevap):
        super().__init__("istek reddedildi")
        self.cevap = cevap


@dataclass
class _Soru:
    metin: str
    kimlik: Kimlik
    sohbet_id: int | None  # None: sohbet kaydı tutulmuyor (eski istemci)
    yeni: bool = False  # sohbet bu istekle açıldı (otomatik başlık için)
    derin: bool = False  # 🧠 Derin düşün
    gorsel: bool = False  # son gönderilen fotoğrafa takip sorusu
    yeniden: tuple[int, int] | None = None  # 🔁 (soru_id, cevap_id): cevaba yeni sürüm
    gecici: list[tuple[str, str]] | None = None  # 🕶️ geçici sohbet: geçmişi istemci gönderir


GECICI_AZAMI_MESAJ = 24
GECICI_AZAMI_UZUNLUK = 8000


def _gecici_gecmis(data: dict) -> list[tuple[str, str]] | None:
    """🕶️ {"gecici": [["Sen"|"BÖRÜ", metin], ...]} → son 24 mesaj. Geçici değilse None.

    Geçici sohbet sunucuda hiç kaydedilmez; geçmişi her istekte telefon gönderir."""
    ham = data.get("gecici")
    if ham is None or ham is False:
        return None
    if ham is True:
        ham = []
    if not isinstance(ham, list):
        raise _IstekHatasi((jsonify({"hata": "Geçersiz geçici sohbet geçmişi."}), 400))
    gecmis: list[tuple[str, str]] = []
    for m in ham[-GECICI_AZAMI_MESAJ:]:
        if (
            not isinstance(m, list | tuple)
            or len(m) != 2
            or m[0] not in ("Sen", "BÖRÜ")
            or not isinstance(m[1], str)
        ):
            raise _IstekHatasi((jsonify({"hata": "Geçersiz geçici sohbet geçmişi."}), 400))
        if m[1].strip():
            gecmis.append((m[0], m[1][:GECICI_AZAMI_UZUNLUK]))
    return gecmis


def _soru_al() -> _Soru:
    """/ask ve /ask/akis için ortak denetim. Hata varsa _IstekHatasi (hazır cevapla)."""
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        raise _IstekHatasi(_answer("Çok fazla mesaj gönderdin. Biraz bekle.", 429))
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise _IstekHatasi(_answer("Geçersiz istek: JSON gövde bekleniyor.", 400))
    text = str(data.get("text") or data.get("q") or "").strip()
    if not text:
        raise _IstekHatasi(_answer("Boş mesaj gönderdin.", 400))
    if len(text) > config.max_message_length():
        raise _IstekHatasi(_answer("Mesajın çok uzun, biraz kısalt.", 413))
    k = kimlik()
    if kapsam.HAFIZA_YAZ not in k.kapsamlar and hafizaya_yazar_mi(text):
        depo().denetle("yetki_reddedildi", k.cihaz_id, kapsam=kapsam.HAFIZA_YAZ, yol=request.path)
        raise _IstekHatasi(
            _answer(f"Bu cihazın hafızayı değiştirme yetkisi ({kapsam.HAFIZA_YAZ}) yok.", 403)
        )
    gecici = _gecici_gecmis(data)
    if gecici is not None:  # geçici sohbette kayıt yok: sohbet ve yeniden üretme yok sayılır
        return _Soru(text, k, None, derin=data.get("derin") is True, gecici=gecici)
    yeni = "sohbet" in data and data.get("sohbet") is None
    sohbet_id = _sohbet_coz(data, k, text)
    yeniden = None
    cevap_id = data.get("yeniden")
    if cevap_id is not None:
        if not isinstance(cevap_id, int) or isinstance(cevap_id, bool) or sohbet_id is None or yeni:
            raise _IstekHatasi((jsonify({"hata": "Geçersiz yeniden üretme isteği."}), 400))
        soru_id = SohbetDeposu().yeniden_hazirla(sohbet_id, cevap_id, text)
        if soru_id is None:
            raise _IstekHatasi((jsonify({"hata": "Bu cevap yeniden üretilemedi."}), 409))
        yeniden = (soru_id, cevap_id)
    return _Soru(
        text,
        k,
        sohbet_id,
        yeni,
        derin=data.get("derin") is True,
        gorsel=data.get("gorsel") is True,
        yeniden=yeniden,
    )


def _sohbet_coz(data: dict, k: Kimlik, ilk_metin: str) -> int | None:
    """'sohbet' anahtarı yoksa None (kayıt yok); null ise yeni sohbet; sayıysa o sohbet."""
    if "sohbet" not in data:
        return None
    sd = SohbetDeposu()
    istenen = data.get("sohbet")
    if istenen is None:
        sid = sd.olustur(k.cihaz_id, ilk_metin)
        proje = data.get("proje")
        if isinstance(proje, int) and not isinstance(proje, bool):
            sd.projeye_tasi(sid, k.cihaz_id, proje)  # proje bu cihazın değilse yok sayılır
        if isinstance(data.get("asistan"), str):
            sd.sohbete_asistan(sid, k.cihaz_id, data["asistan"])  # bilinmeyen asistan yok sayılır
        return sid
    if (
        isinstance(istenen, int)
        and not isinstance(istenen, bool)
        and sd.sahibi_mi(istenen, k.cihaz_id)
    ):
        return istenen
    raise _IstekHatasi((jsonify({"hata": "Sohbet bulunamadı."}), 404))


_KOMUT_KELIMELERI = frozenset(
    {"kaydet", "neden", "yardım", "yardim", "onayla", "reddet", "👍", "👎", "çık", "cik"}
)


def _komut_mu(metin: str) -> bool:
    """Belgeli sohbette bile beyne giden komutlar (öğret:, kaydet, neden…)."""
    low = metin.strip().lower()
    if derin_arastirma.komut(metin) is not None or calisma.komut(metin) is not None:
        return True
    if low in _KOMUT_KELIMELERI or low.startswith(("benim adım", "mod:", "ton:")):
        return True
    bas, _, kalan = low.partition(":")
    if kalan.startswith("//"):  # https://… bir bağlantıdır, komut değil
        return False
    return ":" in low and len(bas) <= 20 and " " not in bas.strip()


def _sor(s: _Soru, **akis):
    """Beyne sorar; sohbet varsa geçmişi oradan yükler ve iki mesajı kaydeder.

    Sohbete belge yüklenmişse (komut değilse) soru belgenin ilgili parçalarıyla cevaplanır.
    """
    sd = SohbetDeposu() if s.sohbet_id is not None else None
    depo_cevabi = _depo_istegi(s, sd, akis.get("on_status"))
    if depo_cevabi is not None:
        return depo_cevabi
    okunan, hatalar = ([], []) if s.yeniden else _baglantilari_oku(s, sd, akis.get("on_status"))
    with brain_lock:
        belgeler = sd.belgeler(s.sohbet_id) if sd is not None else []
        _gecmisi_yukle(sd, s.sohbet_id, s.yeniden[0] if s.yeniden else None, s.gecici)
        hatirlanan = _gecmise_bak(s, sd) if s.gecici is None else []
        test_istegi = calisma.komut(s.metin)
        # 🎓 sohbete belge eklenmişse test o belgeden hazırlanır
        brain.calisma_kaynagi = (
            belge.baglam_kur(belgeler, test_istegi[0] or s.metin)
            if test_istegi and belgeler
            else ""
        )
        brain._turn_source = "diger"
        if hatalar and not okunan:
            brain.history.append(("Sen", s.metin))
            reply = Reply(
                "🔗 Bağlantıyı açamadım: " + hatalar[0]["hata"],
                hint="(Sayfanın yazısını kopyalayıp buraya yapıştırırsan onu okurum.)",
            )
            brain.history.append(("BÖRÜ", reply.text))
        elif s.gorsel and sd is not None and not _komut_mu(s.metin):
            reply = _gorsel_takip(s)
        elif sd is not None and (kp := _kod_projesi_komutu(s)) is not None:
            reply = kp
            brain.history.extend([("Sen", s.metin), ("BÖRÜ", reply.text)])
        elif belgeler and not _komut_mu(s.metin):
            reply = brain.belge_sor(
                _baglanti_sorusu(s.metin) if okunan else s.metin,
                belge.baglam_kur(belgeler, s.metin),
                cihaz_id=s.kimlik.cihaz_id,
                **akis,
            )
        else:
            if s.derin:
                akis["derin"] = True
            reply = brain.handle(
                s.metin, kapsamlar=s.kimlik.kapsamlar, cihaz_id=s.kimlik.cihaz_id, **akis
            )
        if sd is not None and s.yeniden:
            reply.ids = s.yeniden
            reply.ek["surumler"], reply.ek["surum"] = sd.surum_ekle(s.yeniden[1], reply.full)
        elif sd is not None:
            reply.ids = (
                sd.ekle(s.sohbet_id, "Sen", s.metin),
                sd.ekle(s.sohbet_id, "BÖRÜ", reply.full),
            )
        if hatirlanan and brain._turn_source == "bulut":
            reply.ek["gecmis"] = [
                {"sohbet": p["sohbet"], "baslik": p["baslik"]} for p in hatirlanan
            ]
        if okunan or hatalar:
            reply.ek["baglanti"] = okunan
            if hatalar:
                reply.ek["baglanti_hata"] = hatalar
            if okunan and reply.hint.startswith("(Cevap yüklediğin belgeye"):
                reply.hint = "(Cevap paylaştığın bağlantıdaki sayfaya dayanıyor)"
        if brain._turn_source == "bulut" and _oneri_acik():
            reply.ek["oneri"] = True  # istemci 💡 devam önerilerini ayrıca ister
        brain.calisma_kaynagi = ""
        if s.gecici is not None:
            reply.ek["gecici"] = True
            if reply.hint.startswith("(Hafızama almamı"):
                reply.hint = ""  # geçici sohbette hafızaya alma önerilmez
        brain.gecici = False
    if sd is not None:
        _arka_plan_isleri(sd, s.sohbet_id, s.metin if s.yeni else None, reply.text)
    return reply


def _gecmise_bak(s: _Soru, sd) -> list[dict]:
    """🧠 Mesaj önceki bir konuşmaya atıf yapıyorsa diğer sohbetlerden ilgili parçaları
    beynin istemine ekler (brain_lock içinde, _gecmisi_yukle'den sonra çağrılır)."""
    if (
        sd is None
        or ayarlar.gecmis_sohbet() != "acik"
        or brain.mode == "yerel"
        or _komut_mu(s.metin)
        or not gecmis_hatirla.tetik_mi(s.metin)
    ):
        return []
    try:
        parcalar = gecmis_hatirla.bul(sd, s.kimlik.cihaz_id, s.sohbet_id, s.metin)
    except Exception:  # arama bozulursa cevap yine verilir
        log.exception("Önceki sohbetlere bakılamadı")
        return []
    if parcalar:
        ek = gecmis_hatirla.baglam(parcalar)
        brain.proje_talimati = f"{brain.proje_talimati}\n\n{ek}" if brain.proje_talimati else ek
    return parcalar


def _baglanti_sorusu(metin: str) -> str:
    """Mesaj yalnızca bağlantıysa sayfanın özetini iste."""
    kalan = metin
    for url in baglanti.bul(metin):
        kalan = kalan.replace(url, " ")
    if len(kalan.strip(" \n\t.,;:!?")) < 3:
        return metin + "\n\nBu sayfayı Türkçe özetle: ana fikir ve önemli noktalar."
    return metin


def _baglantilari_oku(s: _Soru, sd, on_status) -> tuple[list[dict], list[dict]]:
    """🔗 Mesajdaki bağlantıları okuyup sohbete belge olarak ekler.

    Yalnızca sohbetli, komut olmayan, görselsiz mesajlarda ve bulut açıkken çalışır.
    Ağ isteği beyin kilidinin dışında yapılır (diğer istekleri bekletmemek için).
    """
    if (
        sd is None
        or s.gorsel
        or _komut_mu(s.metin)
        or brain.mode == "yerel"
        or cloud.get_api_key() is None
    ):
        return [], []
    okunan: list[dict] = []
    hatalar: list[dict] = []
    for url in baglanti.bul(s.metin):
        if on_status:
            on_status("🔗 Bağlantıyı okuyorum…")
        try:
            sayfa = baglanti.oku(url)
        except baglanti.BaglantiHatasi as e:
            hatalar.append({"url": url[:300], "hata": str(e)})
            continue
        except Exception:  # beklenmeyen ayrıştırma hatası: sohbeti bozmasın
            log.exception("Bağlantı okunamadı")
            hatalar.append({"url": url[:300], "hata": "Sayfa okunamadı."})
            continue
        baslik = (sayfa.baslik or url)[:80]
        sd.belge_ekle(s.sohbet_id, "🔗 " + baslik, f"Kaynak: {sayfa.url}\n\n{sayfa.metin}")
        okunan.append({"url": sayfa.url[:300], "baslik": baslik})
    return okunan, hatalar


def _oneri_acik() -> bool:
    return ayarlar.oneriler() == "acik" and brain.mode != "yerel" and arka_plan.acik()


@app.route("/v1/oneriler", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def devam_onerileri():
    """💡 {"soru", "cevap"} → {"oneriler": [en çok 3 kısa devam sorusu]}.

    Cevabı geciktirmemek için cevap geldikten sonra ayrıca istenir.
    """
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return jsonify({"oneriler": []}), 429
    data = _json()
    soru = str(data.get("soru") or "").strip()[: config.max_message_length()]
    cevap = str(data.get("cevap") or "").strip()
    if not soru or not cevap or not _oneri_acik():
        return jsonify({"oneriler": []})
    return jsonify({"oneriler": arka_plan.oneriler(soru, cevap)})


# Son gönderilen görsel, takip soruları için kısa süre yalnızca bellekte tutulur (diske yazılmaz)
GORSEL_SURESI = 30 * 60  # sn
_gorsel_bellek: dict[tuple, tuple[float, list[str], str]] = {}


def _gorseli_hatirla(cihaz_id, sohbet_id: int, resimler: list[str], tur: str) -> None:
    simdi = time.monotonic()
    for k in [k for k, v in _gorsel_bellek.items() if simdi - v[0] > GORSEL_SURESI]:
        del _gorsel_bellek[k]
    while len(_gorsel_bellek) >= 20:
        del _gorsel_bellek[min(_gorsel_bellek, key=lambda k: _gorsel_bellek[k][0])]
    _gorsel_bellek[(cihaz_id, sohbet_id)] = (simdi, resimler, tur)


def _gorsel_takip(s: _Soru) -> Reply:
    kayit = _gorsel_bellek.get((s.kimlik.cihaz_id, s.sohbet_id))
    if kayit is None or time.monotonic() - kayit[0] > GORSEL_SURESI:
        _gorsel_bellek.pop((s.kimlik.cihaz_id, s.sohbet_id), None)
        return Reply(
            "Fotoğrafı artık göremiyorum (gizlilik için kısa süre tutuyorum). "
            "Sormak için yeniden gönderebilirsin.",
            ek={"gorsel_yok": True},
        )
    _gorsel_bellek[(s.kimlik.cihaz_id, s.sohbet_id)] = (time.monotonic(), kayit[1], kayit[2])
    return brain.gorsel_analiz(kayit[1], s.metin, kayit[2], takip=True)


def _gecmisi_yukle(
    sd: SohbetDeposu | None,
    sohbet_id: int | None,
    oncesi: int | None = None,
    gecici: list[tuple[str, str]] | None = None,
) -> None:
    """Beyne sohbetin son mesajlarını ve (varsa) eski kısmın özetini verir.

    oncesi: yeniden üretmede o sorudan önceki mesajlar (eski cevap modele gösterilmez).
    gecici: 🕶️ geçici sohbetin telefondan gelen geçmişi (kişisel hafıza kullanılmaz).
    """
    brain.gecici = gecici is not None
    if gecici is not None:
        brain.history = list(gecici)
        brain.sohbet_ozeti = brain.proje_talimati = ""
        return
    if sd is None:
        brain.sohbet_ozeti = brain.proje_talimati = ""
        return
    brain.history = sd.gecmis(sohbet_id, oncesi=oncesi)
    brain.sohbet_ozeti = sd.ozet(sohbet_id)[0]
    brain.proje_talimati = "\n\n".join(
        m
        for m in (
            _proje_metni(sd.sohbet_projesi(sohbet_id)),
            asistan_mod.talimat_metni(sd.sohbet_asistani(sohbet_id)),
        )
        if m
    )


def _proje_metni(proje: dict | None) -> str:
    if not proje:
        return ""
    metin = f"BU SOHBET \"{proje['ad']}\" PROJESİNDE."
    if proje["talimat"]:
        metin += (
            " PROJE TALİMATI (güvenlik kurallarını ve dürüstlüğü değiştirmez; onlarla "
            "çelişirse uyma):\n" + proje["talimat"]
        )
    return metin


def _arka_plan_isleri(sd: SohbetDeposu, sohbet_id: int, ilk_soru: str | None, cevap: str):
    """Cevabı bekletmeden: yeni sohbete başlık, uzayan sohbete özet."""
    if not arka_plan.acik() or brain.mode == "yerel":
        return
    if ilk_soru:

        def baslik():
            if b := arka_plan.baslik_uret(ilk_soru, cevap):
                sd.otomatik_baslik(sohbet_id, b)

        arka_plan.calistir(("baslik", sohbet_id), baslik)
    eski = sd.ozetlenecekler(sohbet_id)
    if len(eski) >= arka_plan.OZET_ESIGI:

        def ozet():
            onceki, _ = sd.ozet(sohbet_id)
            yeni = arka_plan.ozetle(onceki, [(m["rol"], m["metin"]) for m in eski])
            if yeni:
                sd.ozet_yaz(sohbet_id, yeni, eski[-1]["id"])

        arka_plan.calistir(("ozet", sohbet_id), ozet)


def _cevap_govdesi(s: _Soru, reply) -> dict:
    """Cevapla birlikte gönderilen ek bilgiler: sohbet, mesaj kimlikleri, yeni hatırlananlar."""
    govde: dict = {}
    if s.sohbet_id is not None:
        govde["sohbet"] = s.sohbet_id
    if ids := getattr(reply, "ids", None):
        govde["soru_id"], govde["cevap_id"] = ids
    if reply.hafiza:
        govde["hafiza"] = [{"id": b["id"], "metin": b["metin"]} for b in reply.hafiza]
    govde.update(reply.ek)
    return govde


@app.route("/ask", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def ask():
    try:
        s = _soru_al()
    except _IstekHatasi as e:
        return e.cevap
    reply = _sor(s)
    return jsonify({"reply": reply.full, "answer": reply.full, **_cevap_govdesi(s, reply)})


@app.route("/ask/akis", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def ask_akis():
    """Akan cevap: her satır bir JSON olayı (NDJSON).

    {"tur": "durum", "metin": ...}  ara durum ("Buluttan düşünüyorum…")
    {"tur": "parca", "metin": ...}  bulut cevabının yeni parçası
    {"tur": "son", "reply": ..., "sohbet": id}  tam cevap (her zaman en sonda)
    İstemci bağlantıyı keserse (⏹ Durdur) üretim durdurulur.
    """
    try:
        s = _soru_al()
    except _IstekHatasi as e:
        return e.cevap
    olaylar: queue.Queue = queue.Queue()
    iptal = threading.Event()

    def uret():
        try:
            reply = _sor(
                s,
                on_status=lambda m: olaylar.put({"tur": "durum", "metin": m}),
                on_parca=lambda p: olaylar.put({"tur": "parca", "metin": p}),
                iptal=iptal.is_set,
            )
            son = {"tur": "son", "reply": reply.full, **_cevap_govdesi(s, reply)}
        except Exception:  # beyin hatayı zaten yakalar; bu son savunma hattı
            log.exception("Akan cevap üretilemedi")
            son = {"tur": "son", "reply": "Bir sorun oldu, tekrar dener misin?"}
            if s.sohbet_id is not None:
                son["sohbet"] = s.sohbet_id
        olaylar.put(son)
        olaylar.put(None)

    threading.Thread(target=uret, name="boru-akis", daemon=True).start()

    def akis():
        try:
            while (olay := olaylar.get()) is not None:
                yield json.dumps(olay, ensure_ascii=False) + "\n"
        finally:
            iptal.set()  # istemci gitti ya da akış bitti

    return Response(
        akis(),
        mimetype="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/v1/sohbetler", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def sohbetler():
    aranan = (request.args.get("ara") or "").strip()[:100]
    sd = SohbetDeposu()
    if aranan:
        return jsonify({"sohbetler": sd.ara(kimlik().cihaz_id, aranan), "ara": aranan})
    proje = request.args.get("proje", type=int)
    arsiv = request.args.get("arsiv") == "1"
    k = kimlik()
    return jsonify(
        {
            "sohbetler": sd.liste(k.cihaz_id, proje_id=proje, arsiv=arsiv),
            "arsiv_adedi": sd.arsiv_adedi(k.cihaz_id),
        }
    )


@app.route("/v1/yedek", methods=["GET", "POST"])
@kapsam_gerekli(kapsam.SOHBET)
def yedek_uc():
    """💾 GET: bu cihazın yedeği (JSON dosyası). POST: yedeği geri yükler (eklenir, silinmez)."""
    k = kimlik()
    if request.method == "GET":
        veri = yedek.disa_aktar(
            k.cihaz_id, SohbetDeposu(), brain.kisisel, brain.hatirlaticilar, brain.gorevler
        )
        cevap = jsonify(veri)
        ad = "boru-yedek-" + veri["tarih"][:10] + ".json"
        cevap.headers["Content-Disposition"] = f'attachment; filename="{ad}"'
        return cevap
    request.max_content_length = YEDEK_SINIRI
    try:
        sonuc = yedek.ice_aktar(
            k.cihaz_id,
            request.get_json(silent=True),
            SohbetDeposu(),
            brain.kisisel,
            brain.hatirlaticilar,
            brain.gorevler,
        )
    except yedek.YedekHatasi as e:
        return jsonify({"hata": str(e)}), 400
    depo().denetle("yedek_yuklendi", k.cihaz_id, sohbet=sonuc["sohbet"])
    return jsonify(sonuc)


@app.route("/v1/asistanlar", methods=["GET", "POST"])
@kapsam_gerekli(kapsam.SOHBET)
def asistanlar_uc():
    """🤖 GET: hazır ve özel asistanlar. POST {"ad", "emoji", "talimat", "oneriler"}: yeni."""
    sd, k = SohbetDeposu(), kimlik()
    if request.method == "GET":
        return jsonify(
            {
                "hazir": [
                    {**asistan_mod.ozet(a), "aciklama": a["aciklama"]} for a in asistan_mod.HAZIR
                ],
                "ozel": sd.asistanlar(k.cihaz_id),
            }
        )
    data = _json()
    try:
        a = sd.asistan_olustur(
            k.cihaz_id, data.get("ad"), data.get("emoji"), data.get("talimat"), data.get("oneriler")
        )
    except ValueError as e:
        return jsonify({"hata": str(e)}), 400
    return jsonify(a), 201


@app.route("/v1/asistanlar/<int:asistan_id>", methods=["PATCH", "DELETE"])
@kapsam_gerekli(kapsam.SOHBET)
def asistan_uc(asistan_id: int):
    sd, k = SohbetDeposu(), kimlik()
    if request.method == "DELETE":
        if not sd.asistan_sil(k.cihaz_id, asistan_id):
            return jsonify({"hata": "Asistan bulunamadı."}), 404
        return jsonify({"tamam": True})
    data = _json()
    try:
        a = sd.asistan_guncelle(
            k.cihaz_id,
            asistan_id,
            data.get("ad"),
            data.get("emoji"),
            data.get("talimat"),
            data.get("oneriler"),
        )
    except ValueError as e:
        return jsonify({"hata": str(e)}), 400
    if a is None:
        return jsonify({"hata": "Asistan bulunamadı."}), 404
    return jsonify(a)


@app.route("/v1/projeler", methods=["GET", "POST"])
@kapsam_gerekli(kapsam.SOHBET)
def projeler_uc():
    """📁 GET: projeler (sohbet sayılarıyla). POST {"ad", "talimat"}: yeni proje."""
    sd, k = SohbetDeposu(), kimlik()
    if request.method == "GET":
        return jsonify({"projeler": sd.projeler(k.cihaz_id)})
    data = _json()
    try:
        return jsonify(sd.proje_olustur(k.cihaz_id, data.get("ad"), data.get("talimat"))), 201
    except ValueError as e:
        return jsonify({"hata": str(e)}), 400


@app.route("/v1/projeler/<int:proje_id>", methods=["PATCH", "DELETE"])
@kapsam_gerekli(kapsam.SOHBET)
def proje_uc(proje_id: int):
    sd, k = SohbetDeposu(), kimlik()
    if request.method == "DELETE":
        if not sd.proje_sil(k.cihaz_id, proje_id):
            return jsonify({"hata": "Proje bulunamadı."}), 404
        return jsonify({"tamam": True})
    data = _json()
    try:
        if not sd.proje_guncelle(k.cihaz_id, proje_id, data.get("ad"), data.get("talimat")):
            return jsonify({"hata": "Proje bulunamadı."}), 404
    except ValueError as e:
        return jsonify({"hata": str(e)}), 400
    return jsonify(sd.proje(k.cihaz_id, proje_id))


@app.route("/v1/kaydedilenler", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def kaydedilenler():
    """⭐ Kaydedilen cevaplar (soru ve sohbet başlığıyla)."""
    return jsonify({"kaydedilenler": SohbetDeposu().yildizlilar(kimlik().cihaz_id)})


@app.route("/v1/mesajlar/<int:mesaj_id>", methods=["PATCH"])
@kapsam_gerekli(kapsam.SOHBET)
def mesaj_guncelle(mesaj_id: int):
    """{"yildiz": true|false}: BÖRÜ cevabını kaydeder ya da kaydı kaldırır.
    {"surum": n}: yeniden üretilmiş cevabın gösterilen sürümünü seçer."""
    data = _json()
    if "surum" in data:
        n = data["surum"]
        if not isinstance(n, int) or isinstance(n, bool):
            return jsonify({"hata": "surum bir sayı olmalı."}), 400
        with brain_lock:
            metin = SohbetDeposu().surum_sec(mesaj_id, kimlik().cihaz_id, n)
        if metin is None:
            return jsonify({"hata": "Sürüm bulunamadı."}), 404
        return jsonify({"surum": n, "metin": metin})
    yildiz = data.get("yildiz")
    if not isinstance(yildiz, bool):
        return jsonify({"hata": "yildiz true ya da false olmalı."}), 400
    if not SohbetDeposu().yildizla(mesaj_id, kimlik().cihaz_id, yildiz):
        return jsonify({"hata": "Cevap bulunamadı."}), 404
    return jsonify({"yildiz": yildiz})


@app.route("/v1/mesajlar/<int:mesaj_id>/surum", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def mesaj_surumu(mesaj_id: int):
    """📝 {"metin"}: düzenleme alanında değiştirilen cevabı yeni sürüm olarak kaydeder."""
    metin = _json().get("metin")
    if not isinstance(metin, str) or not metin.strip() or len(metin) > tuval.AZAMI_METIN:
        return jsonify({"hata": "Metin boş ya da çok uzun."}), 400
    sd = SohbetDeposu()
    with brain_lock:
        if not sd.cevap_sahibi_mi(mesaj_id, kimlik().cihaz_id):
            return jsonify({"hata": "Cevap bulunamadı."}), 404
        surumler, surum = sd.surum_ekle(mesaj_id, metin)
    return jsonify({"surumler": surumler, "surum": surum, "metin": metin})


@app.route("/v1/kontrol", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def sistem_kontrolu():
    """🩺 {"ad": "sohbet"|"web"|"gorsel"|"resim"}: o özelliği gerçek servisle kısa bir istekle dener."""
    if rate_limited(request.remote_addr or "unknown"):
        return jsonify({"hata": "Çok fazla istek gönderdin. Biraz bekle."}), 429
    ad = _json().get("ad")
    if ad not in sistem_kontrol.KONTROLLER:
        return jsonify({"hata": "Bilinmeyen kontrol."}), 400
    return jsonify(sistem_kontrol.calistir(ad, _kontrol_denemeleri()))


def _kontrol_denemeleri() -> dict:
    def bulut_engeli() -> str | None:
        if brain.mode == "yerel":
            return "Yerel moddasın: bulut özellikleri kapalı (mod: otomatik ile aç)."
        if cloud.get_api_key() is None:
            return "Groq anahtarı girilmemiş (⋮ → Uygulama ayarları → Bulut anahtarı)."
        return None

    def sohbet() -> tuple[bool, str]:
        if engel := bulut_engeli():
            return False, engel
        metin, hata = _beyin.ask_cloud(
            [("Sen", "Bu bir bağlantı denemesi. Yalnızca 'tamam' yaz.")], None, timeout=25.0
        )
        if not metin:
            return False, f"Groq cevap vermedi ({hata[:150] or 'bilinmeyen hata'})."
        return True, f"Groq cevap verdi (model: {groq.GroqModeli().model})."

    def web_() -> tuple[bool, str]:
        if engel := bulut_engeli():
            return False, engel
        if ayarlar.web_arama() == "kapali":
            return False, "Web araması ayarlardan kapatılmış."
        metin, kaynaklar, hata = _beyin.web_cevabi(
            [("Sen", "Bugün Türkiye'de öne çıkan bir haberi tek cümleyle söyle.")], timeout=60.0
        )
        if not metin:
            return False, f"Arama yapılamadı ({hata[:150] or 'cevap yok'})."
        return True, f"İnternette arandı ({len(kaynaklar)} kaynak)."

    def gorsel_() -> tuple[bool, str]:
        if engel := bulut_engeli():
            return False, engel
        sonuc = gorsel.analiz(
            [sistem_kontrol.kirmizi_png()], "Bu görsel ne renk? Tek kelimeyle yaz.", "foto", 40.0
        )
        if not sonuc.metin:
            return False, f"Görsel model cevap vermedi ({sonuc.hata[:150] or 'bilinmeyen hata'})."
        return True, f"Görsel model çalışıyor (cevap: {sonuc.metin.strip()[:40]})."

    def resim() -> tuple[bool, str]:
        if brain.mode == "yerel":
            return False, "Yerel moddasın: resim çizmek için internet gerekiyor."
        try:
            r = resim_uret.uret("mavi gökyüzünde kırmızı bir uçurtma", boyut=512)
        except resim_uret.ResimHatasi as e:
            return False, f"Resim çizilemedi: {str(e)[:150]}"
        kb = len(r.veri_url) * 3 // 4 // 1024
        return True, f"Resim çizildi (~{kb} KB)."

    return {"sohbet": sohbet, "web": web_, "gorsel": gorsel_, "resim": resim}


@app.route("/v1/gorevler", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def gorev_listesi():
    """🔁 Zamanlanmış görevler (sonraki çalışma zamanıyla)."""
    return jsonify({"gorevler": brain.gorevler.liste(kimlik().cihaz_id)})


@app.route("/v1/gorevler/<int:gid>", methods=["PATCH", "DELETE"])
@kapsam_gerekli(kapsam.SOHBET)
def gorev_uc(gid: int):
    """DELETE: görevi siler. PATCH {"aktif": bool}: duraklatır / sürdürür."""
    k = kimlik()
    if request.method == "DELETE":
        if not brain.gorevler.sil(k.cihaz_id, gid):
            return jsonify({"hata": "Görev bulunamadı."}), 404
        return jsonify({"silindi": gid})
    aktif = _json().get("aktif")
    if not isinstance(aktif, bool):
        return jsonify({"hata": "aktif true ya da false olmalı."}), 400
    if not brain.gorevler.aktif_yap(k.cihaz_id, gid, aktif):
        return jsonify({"hata": "Görev bulunamadı."}), 404
    return jsonify(brain.gorevler.getir(k.cihaz_id, gid))


@app.route("/v1/gorevler/<int:gid>/calistir", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def gorev_calistir(gid: int):
    """Görevi şimdi çalıştırır (telefonun alarmı ya da ▶️ Şimdi çalıştır).

    Yanıt: {"baslik", "metin" (bildirim), "sohbet", "sonraki_ms", "aktif"}. Duraklatılmış görev
    çalışmaz ({"atla": true}); {"zamanli": true} ile gelen alarm bunu kullanır."""
    k = kimlik()
    g = brain.gorevler.getir(k.cihaz_id, gid)
    if g is None:
        return jsonify({"hata": "Görev bulunamadı."}), 404
    govde = {"id": gid, "sonraki_ms": g["zaman_ms"], "aktif": g["aktif"]}
    if not g["aktif"] and _json().get("zamanli") is True:
        return jsonify({**govde, "atla": True})
    if g["tur"] == "hatirlat":
        metin = g["istem"]
        govde.update(baslik="⏰ BÖRÜ hatırlatıyor", metin=metin)
    else:
        sd = SohbetDeposu()
        sid = g["sohbet"]
        if sid is None or not sd.sahibi_mi(sid, k.cihaz_id):
            sid = sd.olustur(k.cihaz_id, "🔁 " + g["istem"][:60])
            brain.gorevler.sohbet_ayarla(gid, sid)
        reply = _sor(_Soru(g["istem"], k, sid))
        metin = reply.text
        govde.update(baslik="🔁 " + g["istem"][:60], metin=metin[:1500], sohbet=sid)
    brain.gorevler.calisti(gid, metin)
    return jsonify(govde)


@app.route("/v1/tuval", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def tuval_uc():
    """📝 {"metin", "talimat", "bas"?, "son"?}: metni (ya da seçili kısmı) isteğe göre düzenler."""
    if rate_limited(request.remote_addr or "unknown"):
        return jsonify({"hata": "Çok fazla istek gönderdin. Biraz bekle."}), 429
    data = _json()
    try:
        metin, talimat, secim = tuval.dogrula(
            data.get("metin"), data.get("talimat"), data.get("bas"), data.get("son")
        )
    except tuval.TuvalHatasi as e:
        return jsonify({"hata": str(e)}), 400
    if brain.mode == "yerel" or cloud.get_api_key() is None:
        return jsonify({"hata": "Düzenleme alanı bulut anahtarıyla çalışıyor."}), 409
    sonuc, hata = tuval.duzenle(metin, talimat, secim, _beyin.ask_cloud)
    if sonuc is None:
        return jsonify({"hata": f"Düzenleyemedim ({hata[:160]})."}), 502
    return jsonify(sonuc)


@app.route("/v1/sohbetler/<int:sohbet_id>", methods=["GET", "DELETE", "PATCH"])
@kapsam_gerekli(kapsam.SOHBET)
def sohbet(sohbet_id: int):
    sd = SohbetDeposu()
    if not sd.sahibi_mi(sohbet_id, kimlik().cihaz_id):
        return jsonify({"hata": "Sohbet bulunamadı."}), 404
    if request.method == "DELETE":
        sd.sil(sohbet_id)
        return jsonify({"tamam": True})
    if request.method == "PATCH":
        data = _json()
        if "arsiv" in data:  # 🗄️ arşive taşı / arşivden çıkar
            if not isinstance(data["arsiv"], bool):
                return jsonify({"hata": "arsiv true ya da false olmalı."}), 400
            sd.arsivle(sohbet_id, data["arsiv"])
            return jsonify({"arsiv": data["arsiv"]})
        if "asistan" in data:  # 🤖 sohbetin asistanı (yalnızca yeni sohbette istemci gönderir)
            if not sd.sohbete_asistan(sohbet_id, kimlik().cihaz_id, data["asistan"]):
                return jsonify({"hata": "Asistan bulunamadı."}), 404
            return jsonify({"asistan": data["asistan"]})
        if "proje" in data:  # 📁 projeye taşı (null: projeden çıkar)
            p = data["proje"]
            if p is not None and (not isinstance(p, int) or isinstance(p, bool)):
                return jsonify({"hata": "Geçersiz proje."}), 400
            if not sd.projeye_tasi(sohbet_id, kimlik().cihaz_id, p):
                return jsonify({"hata": "Proje bulunamadı."}), 404
            return jsonify({"proje": p})
        if "sabit" in data:  # 📌 sabitle / sabitlemeyi kaldır
            if not isinstance(data["sabit"], bool):
                return jsonify({"hata": "sabit true ya da false olmalı."}), 400
            if not sd.sabitle(sohbet_id, data["sabit"]):
                return jsonify({"hata": f"En çok {sd.AZAMI_SABIT} sohbet sabitlenebilir."}), 409
            return jsonify({"sabit": data["sabit"]})
        baslik = str(data.get("baslik") or "").strip()
        if not baslik:
            return jsonify({"hata": "Başlık boş olamaz."}), 400
        return jsonify({"baslik": sd.yeniden_adlandir(sohbet_id, baslik)})
    return jsonify(
        {
            "id": sohbet_id,
            "mesajlar": sd.mesajlar(sohbet_id),
            "belgeler": sd.belge_listesi(sohbet_id),
            "proje": sd.sohbet_projesi(sohbet_id),
            "asistan": asistan_mod.ozet(sd.sohbet_asistani(sohbet_id)),
        }
    )


@app.route("/v1/sohbetler/<int:sohbet_id>/kes", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def sohbeti_kes(sohbet_id: int):
    """Düzenle / yeniden üret: {"mesaj": id} kullanıcı mesajını ve sonrasını siler."""
    sd = SohbetDeposu()
    if not sd.sahibi_mi(sohbet_id, kimlik().cihaz_id):
        return jsonify({"hata": "Sohbet bulunamadı."}), 404
    mesaj = _json().get("mesaj")
    if not isinstance(mesaj, int) or isinstance(mesaj, bool):
        return jsonify({"hata": "Mesaj kimliği gerekli."}), 400
    metin = sd.kes(sohbet_id, mesaj)
    if metin is None:
        return jsonify({"hata": "Bu mesaj düzenlenemez."}), 404
    return jsonify({"metin": metin})


# --- Kişisel hafıza: her cihaz yalnızca kendi bilgilerini görür ve yönetir ---
@app.route("/v1/hafiza", methods=["GET", "POST", "DELETE"])
@kapsam_gerekli(kapsam.SOHBET)
def kisisel_hafiza_uc():
    k = kimlik()
    hafiza = brain.kisisel
    if request.method == "POST":
        try:
            b = hafiza.ekle(k.cihaz_id, str(_json().get("metin") or ""), "elle")
        except kisisel_hafiza.HafizaHatasi as e:
            return jsonify({"hata": str(e)}), 400
        if b is None:
            return jsonify({"hata": "Bu bilgi zaten var."}), 409
        return jsonify(b), 201
    if request.method == "DELETE":
        return jsonify({"silinen": hafiza.hepsini_sil(k.cihaz_id)})
    return jsonify({"bilgiler": hafiza.liste(k.cihaz_id), "mod": kisisel_hafiza.mod()})


@app.route("/v1/hatirlaticilar", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def hatirlatici_listesi():
    """Bekleyen hatırlatıcılar (telefon açılışta alarmları bununla yeniden kurar)."""
    return jsonify({"hatirlaticilar": brain.hatirlaticilar.bekleyenler(kimlik().cihaz_id)})


@app.route("/v1/hatirlaticilar/<int:hid>", methods=["DELETE"])
@kapsam_gerekli(kapsam.SOHBET)
def hatirlatici_sil(hid: int):
    if not brain.hatirlaticilar.sil(kimlik().cihaz_id, hid):
        return jsonify({"hata": "Hatırlatıcı bulunamadı."}), 404
    return jsonify({"tamam": True})


@app.route("/v1/talimat", methods=["GET", "PUT"])
@kapsam_gerekli(kapsam.SOHBET)
def ozel_talimat():
    """BÖRÜ nasıl cevap versin? Cihaz başına serbest metin: {"metin": "..."}."""
    k = kimlik()
    if request.method == "PUT":
        try:
            metin = brain.kisisel.talimat_yaz(k.cihaz_id, str(_json().get("metin") or ""))
        except kisisel_hafiza.HafizaHatasi as e:
            return jsonify({"hata": str(e)}), 400
        return jsonify({"metin": metin})
    return jsonify(
        {"metin": brain.kisisel.talimat(k.cihaz_id), "azami": kisisel_hafiza.AZAMI_TALIMAT}
    )


@app.route("/v1/hafiza/<int:bilgi_id>", methods=["PATCH", "DELETE"])
@kapsam_gerekli(kapsam.SOHBET)
def kisisel_bilgi(bilgi_id: int):
    k = kimlik()
    if request.method == "DELETE":
        bulundu = brain.kisisel.sil(k.cihaz_id, bilgi_id)
    else:
        try:
            bulundu = brain.kisisel.guncelle(k.cihaz_id, bilgi_id, str(_json().get("metin") or ""))
        except kisisel_hafiza.HafizaHatasi as e:
            return jsonify({"hata": str(e)}), 400
    if not bulundu:
        return jsonify({"hata": "Bilgi bulunamadı."}), 404
    return jsonify({"tamam": True})


# ------------------------------------------------------------ 📦 kod projesi (zip → geliştir → APK)


def _kod_projesi_komutu(s: "_Soru") -> Reply | None:
    """Sohbette zip olarak yüklenmiş bir proje varsa proje komutlarını çalıştırır."""
    if s.gecici is not None or s.yeniden:
        return None
    if not proje_gelistir.ProjeDeposu().var_mi(s.sohbet_id):
        if proje_gelistir.zip_yonlendirmesi_mi(s.metin):
            return Reply(proje_gelistir.ZIP_YONLENDIRME, ek={"zip_sec": True})
        return None
    k = proje_gelistir.komut_coz(s.metin)
    return _kod_projesi_islem(s.sohbet_id, k[0], k[1], kaydet=False) if k else None


def _is_bitince_kaydet(hedef):
    """Arka plan işinin sonucunu sohbete BÖRÜ mesajı olarak da yazar."""

    def sarili(sohbet_id, *args):
        sonuc = hedef(sohbet_id, *args)
        if sonuc:
            SohbetDeposu().ekle(sohbet_id, "BÖRÜ", sonuc)
        return sonuc

    return sarili


def _maddeleri_uygula(sohbet_id: int, numaralar: list[int]) -> str:
    pd = proje_gelistir.ProjeDeposu()
    kayit = pd.al(sohbet_id)
    if kayit is None:
        return "Bu sohbette proje yok."
    projem, durum = kayit
    satirlar, farklar = [], []
    for i, no in enumerate(numaralar, 1):
        madde = next((m for m in durum["maddeler"] if m["no"] == no), None)
        baslik = madde["baslik"] if madde else ""
        proje_gelistir.isler.gunluk(sohbet_id, f"🛠️ {i}/{len(numaralar)}: {no}. {baslik}")
        r = proje_gelistir.madde_uygula(projem, durum, no)
        pd.kaydet(sohbet_id, projem, durum)
        satirlar.append(r["mesaj"])
        if r.get("fark"):
            farklar.append(r["fark"])
    fark = "\n".join(farklar)
    yapilan = sum(1 for m in durum["maddeler"] if m["durum"] == "yapildi")
    metin = "\n".join(satirlar)
    if fark:
        dosyalar = proje_gelistir.fark_ozeti(fark)
        metin += "\n\n📝 Değişen dosyalar:\n" + "\n".join(
            f"- `{y.rsplit('/', 1)[-1]}` +{e} −{s}" for y, e, s in dosyalar[:15]
        )
        metin += "\n\n" + proje_gelistir.fark_blogu(fark)
    metin += (f"\n\n📋 {yapilan}/{len(durum['maddeler'])} madde tamam. "
              "“zip olarak ver” ile geliştirilmiş projeyi al"
              + (", “APK yap” ile derlet" if durum["analiz"]["tur"] == "android" else "")
              + (", “testleri çalıştır” ile dene"
                 if durum["analiz"]["tur"] in ("python", "node", "android") else "")
              + ", beğenmezsen “geri al”.")  # fmt: skip
    return metin


def _kod_projesi_islem(sohbet_id: int, tur: str, arg=None, kaydet: bool = True) -> Reply:
    pd = proje_gelistir.ProjeDeposu()
    kayit = pd.al(sohbet_id)
    if kayit is None:
        return Reply("Bu sohbette yüklü proje yok; 📎 ile bir .zip yükle.")
    projem, durum = kayit
    isler = proje_gelistir.isler
    ek: dict = {}
    if tur in (
        "uygula",
        "hepsi",
        "ozel",
        "apk_onay",
        "test_onay",
        "imzali_onay",
        "geri",
        "atla",
    ) and isler.calisiyor_mu(sohbet_id):
        return Reply("⏳ Proje üzerinde bir iş sürüyor: " + (isler.durum(sohbet_id) or {}).get("adim", ""),
                     ek={"kod_projesi_is": True})  # fmt: skip
    if tur == "liste":
        metin = "**📋 Yapılacaklar listesi**\n\n" + proje_gelistir.liste_metni(durum)
    elif tur in ("uygula", "hepsi", "ozel"):
        if tur == "ozel":
            numaralar = [proje_gelistir.ozel_madde(durum, str(arg or ""))]
            pd.durum_kaydet(sohbet_id, durum)
        elif tur == "hepsi":
            numaralar = [m["no"] for m in durum["maddeler"] if m["durum"] in ("bekliyor", "hata")]
        else:
            var = {m["no"] for m in durum["maddeler"]}
            numaralar = [n for n in (arg or []) if n in var]
        if not numaralar:
            return Reply("Uygulanacak madde yok. “yapılacaklar” yazarak listeye bakabilirsin.")
        isler.baslat(sohbet_id, "uygula", _is_bitince_kaydet(_maddeleri_uygula), numaralar)
        metin = (f"⏳ {len(numaralar)} madde uygulanıyor"
                 + (f": {durum['maddeler'][-1]['baslik']}" if tur == "ozel" else "")
                 + ". Bitince burada sonucu göstereceğim.")  # fmt: skip
        ek["kod_projesi_is"] = True
    elif tur == "atla":
        for m in durum["maddeler"]:
            if m["no"] in (arg or []):
                m["durum"] = "atlandi"
        pd.durum_kaydet(sohbet_id, durum)
        metin = "⏭️ Atlandı.\n\n" + proje_gelistir.liste_metni(durum)
    elif tur == "geri":
        metin = proje_gelistir.geri_al(projem, durum)
        pd.kaydet(sohbet_id, projem, durum)
    elif tur == "zip":
        metin = f"📦 Geliştirilmiş proje hazır: **{proje_gelistir.cikti_zip(projem, durum)[0]}**"
        ek["kod_projesi_indir"] = "zip"
    elif tur == "apk_indir":
        apk = pd.apk_al(sohbet_id)
        if apk:
            metin = f"📲 **{apk[0]}** indiriliyor (İndirilenler klasörü)."
            ek["kod_projesi_indir"] = "apk"
        else:
            metin = "Henüz APK yok. “APK yap” dersen derletirim."
    elif tur == "apk":
        if durum["analiz"]["tur"] != "android":
            metin = "Bu bir Android projesi değil, APK derlenemez. “zip olarak ver” ile projeyi alabilirsin."
        elif not github_derleme.anahtar():
            metin = (
                "📲 APK'yı GitHub'ın ücretsiz derleme sunucularında üretiyorum.\n\n"
                + github_derleme.ANAHTAR_YARDIM
            )
            ek["github_anahtar"] = True
        else:
            depo = durum.get("derleme", {}).get("depo") or github_derleme.depo_adi(projem.ad)
            metin = (f"📲 APK için projeyi GitHub hesabında **özel** bir depoya (**{depo}**) "
                     "gönderip orada derleyeceğim. Gizli dosyalar (keystore, .env…) gönderilmez; "
                     "derleme hata verirse günlüğü okuyup düzeltir, en fazla "
                     f"{github_derleme.AZAMI_DENEME} kez denerim. Onaylıyor musun?")  # fmt: skip
            ek["kod_projesi_onay"] = "apk"
    elif tur == "apk_onay":
        if durum["analiz"]["tur"] != "android":
            return Reply("Bu bir Android projesi değil.")
        if not github_derleme.anahtar():
            return Reply(github_derleme.ANAHTAR_YARDIM, ek={"github_anahtar": True})
        isler.baslat(sohbet_id, "apk", _is_bitince_kaydet(_apk_isi))
        metin = "⏳ APK derleme başladı; birkaç dakika sürer. İlerlemeyi burada göstereceğim."
        ek["kod_projesi_is"] = True
    elif tur == "test":
        if durum["analiz"]["tur"] not in ("python", "node", "android"):
            metin = "Testleri yalnızca Python, Node.js ve Android projelerinde çalıştırabiliyorum."
        elif not proje_gelistir.test_var_mi(projem, durum["analiz"]["tur"]):
            metin = ("🧪 Bu projede çalıştırılacak test bulamadım. “bu projeye testler yaz” dersen "
                     "önce testleri yazarım, sonra “testleri çalıştır” ile denerim.")  # fmt: skip
        elif not github_derleme.anahtar():
            metin = ("🧪 Testleri GitHub'ın ücretsiz sunucularında çalıştırıyorum (kodun "
                     "telefonunda çalıştırılmaz).\n\n" + github_derleme.ANAHTAR_YARDIM)  # fmt: skip
            ek["github_anahtar"] = True
        else:
            depo = durum.get("derleme", {}).get("depo") or github_derleme.depo_adi(projem.ad)
            metin = (f"🧪 Projeyi GitHub hesabında **özel** bir depoya (**{depo}**) gönderip testleri "
                     "orada çalıştıracağım. Kalan test olursa günlüğü okuyup **uygulama kodunu** "
                     f"düzeltir, en fazla {github_derleme.AZAMI_DENEME} kez denerim. Testleri silmem, "
                     "atlamam, gevşetmem. Gizli dosyalar gönderilmez. Onaylıyor musun?")  # fmt: skip
            ek["kod_projesi_onay"] = "test"
    elif tur == "test_onay":
        if durum["analiz"]["tur"] not in ("python", "node", "android"):
            return Reply("Bu projede test çalıştıramıyorum.")
        if not github_derleme.anahtar():
            return Reply(github_derleme.ANAHTAR_YARDIM, ek={"github_anahtar": True})
        isler.baslat(sohbet_id, "test", _is_bitince_kaydet(_test_isi))
        metin = "⏳ Testler başlıyor; birkaç dakika sürer. İlerlemeyi burada göstereceğim."
        ek["kod_projesi_is"] = True
    elif tur == "imzali":
        if durum["analiz"]["tur"] != "android":
            metin = "İmzalı APK yalnızca Android projelerinden derlenebilir."
        elif not github_derleme.anahtar():
            metin = "🔏 İmzalı APK'yı GitHub'da derliyorum.\n\n" + github_derleme.ANAHTAR_YARDIM
            ek["github_anahtar"] = True
        else:
            ilk = not (durum.get("imza") or {}).get("anahtar")
            metin = ("🔏 Projeyi GitHub hesabındaki **özel** depoya gönderip **release** APK derleyeceğim. "
                     + ("Bu projeye ilk kez **kalıcı bir imza anahtarı** üretilecek; anahtar telefonunda "
                        "ve deponun şifreli sırlarında (Actions secrets) saklanır, sonraki sürümler aynı "
                        "anahtarla imzalanır. " if ilk else "Proje kendi imza anahtarıyla imzalanır. ")
                     + f"Hata olursa düzeltip en fazla {github_derleme.AZAMI_DENEME} kez denerim. "
                     "Onaylıyor musun?")  # fmt: skip
            ek["kod_projesi_onay"] = "imzali"
    elif tur == "imzali_onay":
        if durum["analiz"]["tur"] != "android":
            return Reply("Bu bir Android projesi değil.")
        if not github_derleme.anahtar():
            return Reply(github_derleme.ANAHTAR_YARDIM, ek={"github_anahtar": True})
        isler.baslat(sohbet_id, "apk", _is_bitince_kaydet(_imzali_isi))
        metin = (
            "⏳ İmzalı APK derleme başladı; birkaç dakika sürer. İlerlemeyi burada göstereceğim."
        )
        ek["kod_projesi_is"] = True
    elif tur == "imza_indir":
        if (durum.get("imza") or {}).get("anahtar"):
            metin = ("🔑 İmza anahtarının yedeği indiriliyor (anahtar + parola, zip). Güvenli bir yerde "
                     "sakla ve kimseyle paylaşma: uygulamanın güncellemeleri bu anahtarla imzalanır.")  # fmt: skip
            ek["kod_projesi_indir"] = "imza"
        else:
            metin = "Bu projenin henüz imza anahtarı yok. “İmzalı APK yap” dersen üretirim."
    elif tur == "pr":
        kaynak = durum.get("kaynak") or {}
        if not kaynak.get("depo"):
            metin = ("Bu proje bir GitHub deposundan gelmedi. Depo bağlantısıyla başlarsan "
                     "(ör. “github.com/sahip/depo bunu geliştir”) PR açabilirim.")  # fmt: skip
        elif not github_derleme.anahtar():
            metin = (
                "🔀 PR açmak için GitHub anahtarı gerekiyor.\n\n" + github_derleme.ANAHTAR_YARDIM
            )
            ek["github_anahtar"] = True
        else:
            metin = (f"🔀 Değişiklikleri **{kaynak['depo']}** deposunda yeni bir dala yazıp "
                     f"**{kaynak['dal']}** dalına Pull Request açacağım. Mevcut dallara dokunmam; "
                     "birleştirmek senin elinde. Gizli dosyalar gönderilmez. Onaylıyor musun?")  # fmt: skip
            ek["kod_projesi_onay"] = "pr"
    elif tur == "pr_onay":
        if not (durum.get("kaynak") or {}).get("depo"):
            return Reply("Bu proje bir GitHub deposundan gelmedi; PR açılamaz.")
        if not github_derleme.anahtar():
            return Reply(github_derleme.ANAHTAR_YARDIM, ek={"github_anahtar": True})
        isler.baslat(sohbet_id, "pr", _is_bitince_kaydet(_pr_isi))
        metin = "⏳ Pull Request hazırlanıyor…"
        ek["kod_projesi_is"] = True
    elif tur == "durum":
        d = isler.durum(sohbet_id)
        metin = (
            ("⏳ " + d["adim"]) if d and d["durum"] == "calisiyor" else "Şu an süren bir iş yok."
        )
    else:
        return Reply("Bu komutu anlamadım.")
    if kaydet:
        SohbetDeposu().ekle(sohbet_id, "BÖRÜ", metin)
    return Reply(metin, ek=ek)


def _apk_isi(sohbet_id: int) -> str:
    try:
        return github_derleme.apk_derle(sohbet_id)
    except github_derleme.GitHubHatasi as e:
        return "⚠️ " + str(e)


def _imzali_isi(sohbet_id: int) -> str:
    try:
        return github_derleme.apk_derle(sohbet_id, imzali=True)
    except github_derleme.GitHubHatasi as e:
        return "⚠️ " + str(e)


def _test_isi(sohbet_id: int) -> str:
    try:
        return github_derleme.test_et(sohbet_id)
    except github_derleme.GitHubHatasi as e:
        return "⚠️ " + str(e)


def _pr_isi(sohbet_id: int) -> str:
    try:
        return github_derleme.pr_ac(sohbet_id)
    except github_derleme.GitHubHatasi as e:
        return "⚠️ " + str(e)


def _kod_projesi_sahibi(sohbet_id: int):
    if not SohbetDeposu().sahibi_mi(sohbet_id, kimlik().cihaz_id):
        raise _IstekHatasi((jsonify({"hata": "Sohbet bulunamadı."}), 404))


@app.route("/v1/kod-proje", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def kod_projesi_yukle():
    """📦 Zip projeyi sohbete yükler: inceler, yapılacaklar listesini çıkarır.
    {"ad", "veri" (base64), "soru", "sohbet"}"""
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return _answer("Çok fazla istek gönderdin. Biraz bekle.", 429)
    data = _json()
    soru = str(data.get("soru") or "").strip()[: config.max_message_length()]
    try:
        projem = proje_gelistir.ac(str(data.get("ad") or ""), str(data.get("veri") or ""))
    except proje_gelistir.ProjeHatasi as e:
        return _answer(str(e), 400)
    k = kimlik()
    istek = {"sohbet": data.get("sohbet")} if "sohbet" in data else {"sohbet": None}
    try:
        sohbet_id = _sohbet_coz(istek, k, f"📦 {projem.ad}")
    except _IstekHatasi as e:
        return e.cevap
    if proje_gelistir.isler.calisiyor_mu(sohbet_id):
        return _answer("Bu sohbette süren bir proje işi var; bitince yeniden yükle.", 409)
    etiket = f"[📦 {projem.ad}]"
    cevap = _kod_projesi_kur(sohbet_id, projem, soru, f"{etiket} {soru}".strip())
    return jsonify({**cevap, "answer": cevap["reply"], "sohbet": sohbet_id, "etiket": etiket})


def _kod_projesi_kur(sohbet_id: int, projem, soru: str, kullanici_mesaji: str,
                     kaynak: dict | None = None) -> dict:  # fmt: skip
    """Projeyi inceler, yapılacaklar listesini kurar, sohbete kaydeder; cevap gövdesi döner."""
    analiz = proje_gelistir.analiz(projem)
    model = proje_gelistir._model()
    try:
        ek_maddeler = proje_gelistir.plan_iste(projem, analiz, soru)
    except Exception:  # plan alınamazsa yerel inceleme yine işe yarar
        log.exception("Proje planı alınamadı")
        ek_maddeler = []
    durum = proje_gelistir.yeni_durum(projem, analiz, ek_maddeler)
    if kaynak:
        durum["kaynak"] = kaynak
    pd = proje_gelistir.ProjeDeposu()
    pd.kaydet(sohbet_id, projem, durum, yeni=True)
    sd = SohbetDeposu()
    sd.belge_ekle(sohbet_id, f"📦 {projem.ad}", proje_gelistir.proje_belgesi(projem, analiz))
    metin = proje_gelistir.ozet_metni(projem, durum, model.hazir_mi())
    sd.ekle(sohbet_id, "Sen", kullanici_mesaji)
    sd.ekle(sohbet_id, "BÖRÜ", metin)
    cevap = {"reply": metin, "kod_projesi": {"tur": analiz["tur"], "madde": len(durum["maddeler"]),
                                             "depo": bool(kaynak)}}  # fmt: skip
    komut = proje_gelistir.komut_coz(soru) if soru else None
    if komut and komut[0] != "ozel":
        r = _kod_projesi_islem(sohbet_id, komut[0], komut[1])
        cevap["reply"] = metin + "\n\n---\n\n" + r.text
        cevap.update(r.ek)
    return cevap


_DEPO_NIYETI = re.compile(
    r"geli[şs]tir|iyile[şs]tir|incele|analiz|d[üu]zelt|\ba[çc]\b|y[üu]kle|getir|\bal\b|apk|derle",
    re.IGNORECASE,
)


def _depo_istegi(s: "_Soru", sd, on_status=None) -> Reply | None:
    """🔗 "github.com/sahip/depo bunu geliştir": depoyu indirip proje olarak kurar."""
    if sd is None or s.gecici is not None or s.yeniden:
        return None
    bag = github_derleme.depo_baglantisi(s.metin)
    if bag is None:
        return None
    kalan = github_derleme._DEPO_URL.sub(" ", s.metin).strip()
    if kalan and not _DEPO_NIYETI.search(kalan):
        return None  # depo hakkında soru: bağlantı okuma akışı cevaplasın
    if proje_gelistir.isler.calisiyor_mu(s.sohbet_id):
        return Reply("Bu sohbette süren bir proje işi var; bitince tekrar dene.")
    if on_status:
        on_status(f"📥 {bag[0]}/{bag[1]} indiriliyor…")
    try:
        kaynak, veri = github_derleme.depo_indir(*bag)
        projem = proje_gelistir.ac(f"{bag[1]}.zip", veri)
    except (github_derleme.GitHubHatasi, proje_gelistir.ProjeHatasi) as e:
        reply = Reply("⚠️ " + str(e))
        sd.ekle(s.sohbet_id, "Sen", s.metin)
        sd.ekle(s.sohbet_id, "BÖRÜ", reply.text)
        return reply
    cevap = _kod_projesi_kur(s.sohbet_id, projem, kalan, s.metin, kaynak)
    metin = cevap.pop("reply")
    return Reply(metin, ek=cevap)


@app.route("/v1/kod-proje/<int:sohbet_id>/komut", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def kod_projesi_komut(sohbet_id: int):
    """Düğmelerden gelen komut: {"komut": "uygula"|"hepsi"|"zip"|"apk"|"apk_onay"|…, "arg"}."""
    try:
        _kod_projesi_sahibi(sohbet_id)
    except _IstekHatasi as e:
        return e.cevap
    data = _json()
    komut = str(data.get("komut") or "")
    if komut not in ("liste", "uygula", "hepsi", "atla", "geri", "zip", "apk", "apk_onay",
                     "apk_indir", "pr", "pr_onay", "test", "test_onay", "imzali", "imzali_onay",
                     "imza_indir", "durum"):  # fmt: skip
        return jsonify({"hata": "Bilinmeyen komut."}), 400
    arg = data.get("arg")
    if komut in ("uygula", "atla"):
        arg = [int(x) for x in (arg if isinstance(arg, list) else [arg]) if str(x).isdigit()]
    r = _kod_projesi_islem(sohbet_id, komut, arg)
    return jsonify({"reply": r.text, **r.ek})


@app.route("/v1/kod-proje/<int:sohbet_id>/is", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def kod_projesi_is(sohbet_id: int):
    """Arka plan işinin durumu (arayüz birkaç saniyede bir sorar)."""
    try:
        _kod_projesi_sahibi(sohbet_id)
    except _IstekHatasi as e:
        return e.cevap
    d = proje_gelistir.isler.durum(sohbet_id) or {"durum": "yok"}
    pd = proje_gelistir.ProjeDeposu()
    return jsonify({
        "durum": d.get("durum"), "tur": d.get("tur"), "adim": d.get("adim", ""),
        "sonuc": d.get("sonuc", ""), "apk": pd.apk_al(sohbet_id) is not None if d.get("tur") == "apk" else False,
    })  # fmt: skip


@app.route("/v1/kod-proje/<int:sohbet_id>/indir", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def kod_projesi_indir(sohbet_id: int):
    """?tur=zip (geliştirilmiş proje) | apk → {"ad", "mime", "veri" (base64)}."""
    import base64

    try:
        _kod_projesi_sahibi(sohbet_id)
    except _IstekHatasi as e:
        return e.cevap
    pd = proje_gelistir.ProjeDeposu()
    if request.args.get("tur") == "apk":
        apk = pd.apk_al(sohbet_id)
        if apk is None:
            return jsonify({"hata": "Henüz APK yok."}), 404
        ad, bayt, mime = apk[0], apk[1], "application/vnd.android.package-archive"
    elif request.args.get("tur") == "imza":
        kayit = pd.al(sohbet_id)
        imza = (kayit[1].get("imza") or {}) if kayit else {}
        if not imza.get("anahtar"):
            return jsonify({"hata": "Bu projenin imza anahtarı yok."}), 404
        ad, bayt = github_derleme.imza_paketi(kayit[0].ad, imza)
        mime = "application/zip"
    else:
        kayit = pd.al(sohbet_id)
        if kayit is None:
            return jsonify({"hata": "Bu sohbette proje yok."}), 404
        ad, bayt = proje_gelistir.cikti_zip(*kayit)
        mime = "application/zip"
    return jsonify({"ad": ad, "mime": mime, "veri": base64.b64encode(bayt).decode()})


@app.route("/v1/belge", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def belge_yukle():
    """Belgeyi sohbete ekler ve ilk soruyu cevaplar: {"ad", "veri" (base64), "soru", "sohbet"}."""
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return _answer("Çok fazla istek gönderdin. Biraz bekle.", 429)
    data = _json()
    soru = str(data.get("soru") or "").strip()
    if len(soru) > config.max_message_length():
        return _answer("Sorun çok uzun, biraz kısalt.", 413)
    ad = str(data.get("ad") or "")
    try:
        if "sayfalar" in data:  # telefonun resme çevirdiği PDF sayfaları
            b = _ocr_belgesi(belge._ad_temizle(ad), belge.sayfalari_dogrula(data["sayfalar"]))
        else:
            try:
                b = belge.coz(ad, str(data.get("veri") or ""))
            except belge.YazisizBelge as e:
                if not e.resimler:
                    return jsonify({"hata": str(e), "taranmis": True, "reply": str(e)}), 422
                b = _ocr_belgesi(belge._ad_temizle(ad), e.resimler, e.sayfa)
    except belge.BelgeHatasi as e:
        return _answer(str(e), 400)
    k = kimlik()
    if "sohbet" not in data:
        data = {**data, "sohbet": None}  # belge her zaman bir sohbete bağlanır
    try:
        sohbet_id = _sohbet_coz(data, k, f"📄 {b.ad}")
    except _IstekHatasi as e:
        return e.cevap
    sd = SohbetDeposu()
    sd.belge_ekle(sohbet_id, b.ad, b.metin, b.sayfa)
    bilgi = f"{b.sayfa} sayfa, " if b.sayfa else ""
    etiket = f"[📄 {b.ad} — {bilgi}{len(b.metin):,} karakter]".replace(",", ".")
    if data.get("sessiz"):  # birden çok dosya: sonuncusu dışındakiler yalnızca eklenir
        sd.ekle(sohbet_id, "Sen", etiket)
        return jsonify({"reply": "", "sohbet": sohbet_id, "etiket": etiket})
    ilk_soru = soru or (
        "Bu belgeyi kısaca özetle: ne anlatıyor, önemli noktaları neler?"
        if len(sd.belge_listesi(sohbet_id)) < 2
        else "Yüklediğim belgeleri kısaca özetle: her biri ne anlatıyor, önemli noktaları neler?"
    )
    with brain_lock:
        _gecmisi_yukle(sd, sohbet_id)
        reply = brain.belge_sor(
            ilk_soru, belge.baglam_kur(sd.belgeler(sohbet_id), ilk_soru), cihaz_id=k.cihaz_id
        )
        sd.ekle(sohbet_id, "Sen", f"{etiket} {soru}".strip())
        sd.ekle(sohbet_id, "BÖRÜ", reply.full)
    return jsonify(
        {"reply": reply.full, "answer": reply.full, "sohbet": sohbet_id, "etiket": etiket}
    )


def _ocr_belgesi(ad: str, sayfalar: list[str], toplam_sayfa: int = 0) -> belge.Belge:
    """Resim sayfalarını görsel modelle okuyup belgeye çevirir."""
    if brain.mode == "yerel":
        raise belge.BelgeHatasi(
            "Yerel moddayım: resim sayfaları okumak için buluta çıkmam gerekiyor."
        )
    if groq.api_anahtari() is None:
        raise belge.BelgeHatasi("Resim sayfaları okumak için bulut anahtarı (Groq) gerekiyor.")
    sonuc = gorsel.yazi_cikar(sayfalar)
    metin = (sonuc.metin or "").strip()
    if len(metin) < 20:
        raise belge.BelgeHatasi(f"Sayfaların yazısını okuyamadım ({(sonuc.hata or 'boş')[:120]}).")
    return belge.Belge(ad, metin[: belge.AZAMI_METIN], toplam_sayfa or len(sayfalar))


@app.route("/v1/resim", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def resim_ciz():
    """Tariften resim üretir: {"tarif": "...", "sohbet": id?} → {"resim": data URL}.

    {"kaynak": true}: 🖼️ sohbette son gönderilen fotoğrafa benzeyen yeni resim (fotoğraf görsel
    modele anlatılır, isteği uygulayan istemle yeni resim çizilir; fotoğrafın kendisi düzenlenmez).
    """
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return _answer("Çok fazla istek gönderdin. Biraz bekle.", 429)
    data = _json()
    tarif = str(data.get("tarif") or "").strip()
    k = kimlik()
    try:
        sohbet_id = _sohbet_coz(data, k, f"🎨 {tarif}")
    except _IstekHatasi as e:
        return e.cevap
    if brain.mode == "yerel":
        return _answer("Yerel moddayım: resim çizmek için internete çıkmam gerekiyor.", 400)
    kaynak = data.get("kaynak") is True
    try:
        if kaynak:
            istem = _fotograftan_istem(k.cihaz_id, sohbet_id, tarif)
            r = resim_uret.uret(istem)
        else:
            r = resim_uret.uret(tarif)
    except resim_uret.ResimHatasi as e:
        govde = {"hata": str(e), "anahtar_gerekli": resim_uret._anahtar() is None}
        if sohbet_id is not None:
            govde["sohbet"] = sohbet_id
        return jsonify(govde), 400
    if sohbet_id is not None:
        sd = SohbetDeposu()
        sd.ekle(
            sohbet_id, "Sen", f"[{'🖼️ Fotoğraftan çiz' if kaynak else '🎨 Resim çiz'}: {tarif}]"
        )
        sd.ekle(sohbet_id, "BÖRÜ", "(Resmi çizdim; resimler sohbet geçmişinde saklanmaz.)")
    govde = {"resim": r.veri_url, "istem": r.istem}
    if sohbet_id is not None:
        govde["sohbet"] = sohbet_id
    return jsonify(govde)


def _fotograftan_istem(cihaz_id, sohbet_id: int | None, istek: str) -> str:
    """🖼️ Kısa süre bellekte tutulan son fotoğraftan, isteği uygulayan resim istemi."""
    kayit = _gorsel_bellek.get((cihaz_id, sohbet_id)) if sohbet_id is not None else None
    if kayit is None or time.monotonic() - kayit[0] > GORSEL_SURESI or kayit[2] != "foto":
        raise resim_uret.ResimHatasi(
            "Fotoğrafı artık göremiyorum (gizlilik için kısa süre tutuyorum). "
            "Fotoğrafı yeniden gönderip isteğini yaz."
        )
    resim_uret.tarifi_dogrula(istek)  # uygunsuz istekler fotoğrafa bakmadan reddedilir
    if cloud.get_api_key() is None:
        raise resim_uret.ResimHatasi("Fotoğraftan çizmek için bulut anahtarı gerekiyor.")
    sonuc = gorsel.duzenleme_istemi(kayit[1], istek)
    istem = " ".join((sonuc.metin or "").split()).strip('"')
    if not istem:
        raise resim_uret.ResimHatasi(f"Fotoğrafa bakamadım ({sonuc.hata[:120] or 'cevap yok'}).")
    return istem[: resim_uret.AZAMI_TARIF]


def _ayar_ozeti() -> dict:
    secili = ayarlar.model()
    return {
        "model": secili or groq.GroqModeli().model,
        "model_uygulamadan": secili is not None,
        "web_arama": ayarlar.web_arama(),
        "web_arama_modlari": list(ayarlar.WEB_ARAMA_MODLARI),
        "bulut_hazir": groq.api_anahtari() is not None,
        "resim_anahtarli": resim_uret._anahtar() is not None,
        "kisisel_hafiza": kisisel_hafiza.mod(),
        "kisisel_hafiza_modlari": list(kisisel_hafiza.MODLAR),
        "oneriler": ayarlar.oneriler(),
        "gecmis_sohbet": ayarlar.gecmis_sohbet(),
    }


@app.route("/v1/ayarlar", methods=["GET"])
@kapsam_gerekli(kapsam.SOHBET)
def ayarlari_getir():
    """Yapay zekâ ayarları ve seçilebilir modeller (Groq'ta erişilebilenler işaretli)."""
    mevcut = groq.modelleri_getir()
    modeller = [
        {**m, "mevcut": None if mevcut is None else m["id"] in mevcut} for m in ayarlar.MODELLER
    ]
    return jsonify({**_ayar_ozeti(), "modeller": modeller, "yonetici": _yonetici_mi()})


def _yonetici_mi() -> bool:
    return kapsam.YONETIM in kimlik().kapsamlar


@app.route("/v1/ayarlar", methods=["POST"])
@kapsam_gerekli(kapsam.YONETIM)
def ayarlari_degistir():
    """{"model": id | null (varsayılan), "web_arama": "otomatik"|"komutla"|"kapali"}."""
    data = _json()
    degisen = {}
    if "model" in data:
        m = data.get("model")
        if m is not None and m not in ayarlar.KIMLIKLER:
            return jsonify({"hata": "Bilinmeyen model."}), 400
        degisen["model"] = m
    if "web_arama" in data:
        if data.get("web_arama") not in ayarlar.WEB_ARAMA_MODLARI:
            return jsonify({"hata": "Geçersiz web araması ayarı."}), 400
        degisen["web_arama"] = data["web_arama"]
    if "kisisel_hafiza" in data:
        if data.get("kisisel_hafiza") not in kisisel_hafiza.MODLAR:
            return jsonify({"hata": "Geçersiz kişisel hafıza ayarı."}), 400
        degisen["kisisel_hafiza"] = data["kisisel_hafiza"]
    if "oneriler" in data:
        if data.get("oneriler") not in ayarlar.ONERI_MODLARI:
            return jsonify({"hata": "Geçersiz öneri ayarı."}), 400
        degisen["oneriler"] = data["oneriler"]
    if "gecmis_sohbet" in data:
        if data.get("gecmis_sohbet") not in ayarlar.ONERI_MODLARI:
            return jsonify({"hata": "Geçersiz geçmiş sohbet ayarı."}), 400
        degisen["gecmis_sohbet"] = data["gecmis_sohbet"]
    if not degisen:
        return jsonify({"hata": "Değişecek ayar yok."}), 400
    ayarlar.yaz(**degisen)
    depo().denetle("ayar_degisti", kimlik().cihaz_id, **degisen)
    return jsonify(_ayar_ozeti())


@app.route("/v1/gorsel", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def gorsel_analizi():
    """Fotoğraf ya da video kareleri: {"tur": "foto"|"video", "resimler": [...], "soru": ""}."""
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return _answer("Çok fazla istek gönderdin. Biraz bekle.", 429)
    data = _json()
    soru = str(data.get("soru") or "").strip()
    if len(soru) > config.max_message_length():
        return _answer("Sorun çok uzun, biraz kısalt.", 413)
    tur = str(data.get("tur") or "")
    try:
        resimler = gorsel.dogrula(data.get("resimler"), tur)
    except gorsel.GorselHatasi as e:
        return _answer(str(e), 400)
    k = kimlik()
    etiket = ("📷 Fotoğraf" if tur == "foto" else "🎬 Video") + (f": {soru}" if soru else "")
    try:
        gecici = _gecici_gecmis(data)
        sohbet_id = None if gecici is not None else _sohbet_coz(data, k, etiket)
    except _IstekHatasi as e:
        return e.cevap
    sd = SohbetDeposu() if sohbet_id is not None else None
    with brain_lock:
        _gecmisi_yukle(sd, sohbet_id, gecici=gecici)
        try:
            reply = brain.gorsel_analiz(resimler, soru, tur)
        finally:
            brain.gecici = False
        if sd is not None:
            _gorseli_hatirla(k.cihaz_id, sohbet_id, resimler, tur)
            sd.ekle(sohbet_id, "Sen", f"[{etiket}]")
            sd.ekle(sohbet_id, "BÖRÜ", reply.full)
    govde = {"reply": reply.full, "answer": reply.full}
    if sohbet_id is not None:
        govde["sohbet"] = sohbet_id
        govde["takip"] = brain.mode != "yerel"  # aynı görsele sonraki sorular sorulabilir
    return jsonify(govde)


def _json() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@app.route("/v1/eslestir", methods=["POST"])
def eslestir():
    """Tek kullanımlık kodla yeni cihaz eşleştirir. Token yalnızca bir kez gösterilir."""
    ip = request.remote_addr or "unknown"
    if eslestirme_limiti(ip):
        depo().denetle("eslestirme_sinirlandi", ip=ip)
        return jsonify({"hata": "Çok fazla deneme. 10 dakika sonra tekrar dene."}), 429
    data = _json()
    try:
        cihaz, tok = depo().eslestir(str(data.get("kod") or ""), str(data.get("ad") or "") or None)
    except EslestirmeHatasi as e:
        return jsonify({"hata": str(e)}), 400
    return (
        jsonify({"token": tok, "cihaz_id": cihaz.id, "ad": cihaz.ad, "kapsamlar": _sirali(cihaz)}),
        201,
    )


def _sirali(k) -> list[str]:
    return [x for x in kapsam.KAPSAMLAR if x in k.kapsamlar]


@app.route("/v1/ben")
@auth.login_required
def ben():
    k = kimlik()
    return jsonify({"ad": k.ad, "cihaz_id": k.cihaz_id, "sahip": k.sahip, "kapsamlar": _sirali(k)})


def _cihaz_json(c) -> dict:
    return {
        "id": c.id,
        "ad": c.ad,
        "kapsamlar": _sirali(c),
        "olusturma": c.olusturma,
        "son_gorulme": c.son_gorulme,
        "iptal": c.iptal,
    }


@app.route("/v1/cihazlar")
@kapsam_gerekli(kapsam.YONETIM)
def cihaz_listesi():
    tumu = request.args.get("tumu") == "1"
    return jsonify({"cihazlar": [_cihaz_json(c) for c in depo().cihazlar(iptal_dahil=tumu)]})


@app.route("/v1/cihazlar/<int:cihaz_id>", methods=["DELETE"])
@kapsam_gerekli(kapsam.YONETIM)
def cihaz_iptal(cihaz_id: int):
    k = kimlik()
    if depo().iptal(cihaz_id, neden=f"{k.ad} tarafından"):
        return jsonify({"iptal": True})
    return jsonify({"hata": "Böyle etkin bir cihaz yok."}), 404


@app.route("/v1/eslestirme-kodu", methods=["POST"])
@kapsam_gerekli(kapsam.YONETIM)
def eslestirme_kodu():
    """Yeni cihaz için kod üretir. Yönetim yetkisi vermek, kuruluysa TOTP ister."""
    data = _json()
    try:
        secilen = kapsam.ayristir(str(data.get("kapsamlar") or ""))
    except kapsam.KapsamHatasi as e:
        return jsonify({"hata": str(e)}), 400
    totp_kod = str(data.get("totp") or "")
    if kapsam.YONETIM in secilen and depo().totp_var() and not depo().totp_dogrula(totp_kod):
        return jsonify({"hata": "Yönetim yetkisi için geçerli TOTP kodu gerekli."}), 403
    kod = depo().eslestirme_kodu_olustur(str(data.get("ad") or "") or None, secilen)
    return (
        jsonify(
            {
                "kod": kod,
                "sure_sn": KOD_SURESI_SN,
                "kapsamlar": [x for x in kapsam.KAPSAMLAR if x in secilen],
            }
        ),
        201,
    )


# --- OLS-5: kendini geliştirme API'si (yalnızca yönetim yetkisi) ---
def _oneri_ozeti(o: dict) -> dict:
    return {k: o[k] for k in ("id", "ts", "durum", "sinif", "tur", "dosya", "aciklama", "nedenler")}


@app.route("/v1/gelisim", methods=["GET"])
@kapsam_gerekli(kapsam.YONETIM)
def gelisim_listesi():
    g = brain.gelisim
    return jsonify(
        {
            "mod": g.mod,
            "oneriler": [_oneri_ozeti(o) for o in g.depo.oneriler(50)],
            "hatalar": [
                {k: h[k] for k in ("parmak_izi", "tur", "mesaj", "sayi", "son")}
                for h in g.depo.hatalar(20)
            ],
        }
    )


@app.route("/v1/gelisim/<int:oneri_id>", methods=["GET"])
@kapsam_gerekli(kapsam.YONETIM)
def gelisim_oneri(oneri_id):
    o = brain.gelisim.depo.oneri(oneri_id)
    if o is None:
        return jsonify({"hata": "Böyle bir öneri yok."}), 404
    return jsonify({**_oneri_ozeti(o), "fark": o["fark"], "deneme": o["deneme"],
                    "yedek": o["yedek"], "rapor": brain.gelisim.rapor(oneri_id, fark=False)})  # fmt: skip


@app.route("/v1/gelisim/onar", methods=["POST"])
@kapsam_gerekli(kapsam.YONETIM)
def gelisim_onar():
    with brain_lock:
        cevap = brain._onarimi_baslat()
    return jsonify({"mesaj": cevap.text}), 202


@app.route("/v1/gelisim/<int:oneri_id>/<islem>", methods=["POST"])
@kapsam_gerekli(kapsam.YONETIM)
def gelisim_islem(oneri_id, islem):
    k, data, g = kimlik(), _json(), brain.gelisim
    onaylayan = "sahip" if k.sahip else f"cihaz#{k.cihaz_id}"
    with brain_lock:
        if islem == "onayla":
            mesaj = g.onayla(oneri_id, str(data.get("totp") or "") or None, onaylayan)
        elif islem == "reddet":
            mesaj = g.reddet(oneri_id)
        elif islem == "geri-al":
            mesaj = g.geri_al(oneri_id, zorla=bool(data.get("zorla")))
        else:
            return jsonify({"hata": "Geçersiz işlem."}), 404
    o = g.depo.oneri(oneri_id)
    return jsonify({"mesaj": mesaj, "durum": o["durum"] if o else None})


@app.route("/v1/bildir", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def icerik_bildir():
    """Yapay zekâ cevabını bildir: telefonda saklanır, form tanımlıysa geliştiriciye gider."""
    data = _json()
    neden = str(data.get("neden") or "")
    if neden not in ib.NEDENLER:
        return jsonify({"hata": "Geçersiz neden.", "nedenler": ib.NEDENLER}), 400
    try:
        no, iletilecek = ib.bildir(
            ib.BildirimDeposu(),
            neden,
            str(data.get("cevap") or ""),
            str(data.get("soru") or ""),
            str(data.get("aciklama") or ""),
        )
    except ValueError as e:
        return jsonify({"hata": str(e)}), 400
    depo().denetle("icerik_bildirimi", kimlik().cihaz_id, no=no, neden=neden)
    mesaj = (
        "Teşekkürler, bildirimin geliştiriciye gönderiliyor."
        if iletilecek
        else ("Teşekkürler, bildirimin bu telefonda kaydedildi.")
    )
    return jsonify({"tamam": True, "no": no, "iletilecek": iletilecek, "mesaj": mesaj})


GIZLILIK_DOSYASI = config.BASE_DIR / "docs" / "GIZLILIK.md"
GIZLILIK_SABLONU = """<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BÖRÜ · Gizlilik politikası</title>
<style>body{font-family:system-ui,sans-serif;max-width:44rem;margin:0 auto;padding:1.2rem;
line-height:1.55;background:#060C1F;color:#E6ECFF}a{color:#7FB2FF}h1,h2{color:#BFD6FF}
li{margin:.25rem 0}</style></head><body>{{ govde|safe }}</body></html>"""


def basit_markdown(metin: str) -> str:
    """Gizlilik metni için yeterli küçük dönüştürücü: başlık, madde, kalın, paragraf."""
    cikti, liste = [], False
    for satir in metin.splitlines():
        s = html_lib.escape(satir.strip())
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
        madde = s.startswith(("- ", "* "))
        if liste and not madde:
            cikti.append("</ul>")
            liste = False
        if not s:
            continue
        if madde:
            if not liste:
                cikti.append("<ul>")
                liste = True
            cikti.append(f"<li>{s[2:]}</li>")
        elif m := re.match(r"(#{1,3}) (.+)", s):
            n = len(m.group(1))
            cikti.append(f"<h{n}>{m.group(2)}</h{n}>")
        else:
            cikti.append(f"<p>{s}</p>")
    if liste:
        cikti.append("</ul>")
    return "\n".join(cikti)


@app.route("/gizlilik")
def gizlilik():
    """Gizlilik politikası: giriş gerektirmez (Play ve kullanıcı her zaman okuyabilmeli)."""
    try:
        metin = GIZLILIK_DOSYASI.read_text(encoding="utf-8")
    except OSError:
        return "Gizlilik politikası bulunamadı.", 404
    return render_template_string(GIZLILIK_SABLONU, govde=basit_markdown(metin))


@app.route("/health")
@auth.login_required(optional=True)
def health():
    """Sağlık kontrolü (Docker) parolasız çalışır; ayrıntı yalnızca girişle görünür."""
    if auth.current_user() is None:
        return jsonify({"status": "ok"})
    return jsonify({"status": "ok", "memory": len(memory.all())})


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(os.path.join(os.path.dirname(__file__), "static"), filename)


def password_problem(password: str) -> str | None:
    """Başlamayı engelleyen parola sorunu (yoksa None)."""
    if not password:
        return "BORU_PASS tanımlı değil."
    return None


def main() -> None:
    config.setup_logging()
    host, port = config.web_host(), config.web_port()
    password = os.environ.get("BORU_PASS", "")
    problem = password_problem(password)
    if problem:
        print(f"✗ {problem} Web arayüzü parolasız açılmaz.")
        print("  .env dosyasına bir parola ekle, örneğin (rastgele üretildi):")
        print(f"  BORU_PASS={secrets.token_urlsafe(18)}")
        raise SystemExit(2)
    print("🐺 BÖRÜ AI Web Arayüzü")
    print(f"📍 http://{host}:{port}")
    print(f"🔐 Kullanıcı: {BORU_USER}")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"⚠️  Parola kısa: en az {MIN_PASSWORD_LENGTH} karakter önerilir.")
    if host not in ("127.0.0.1", "localhost"):
        print("⚠️  Ağdan erişime açık: aynı ağdaki herkes BÖRÜ'yü kullanabilir.")
    print("Durdurmak için: Ctrl+C\n")
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
