"""BÖRÜ - Ortak beyin. Terminal, web ve Termux aynı mantığı kullanır.

Karar sırası (ilk cevap veren kazanır):
1. Komutlar      (öğret, düzelt, kaydet, yeniden eğit, mod, niyetler, sesle, alışkanlıklarım, ne yapmalıyım)
2. Kurallar      (selam, kimlik, yardım, saat, tarih, matematik, çeviri, hava...)
2.5. Araç        (araba çalıştır, ilerle, sağa dön, fren yap...)
2.6. Cihaz       (pil, wifi, konum, ses, fener, titreşim, bildirim)
3. Sinir ağı     (V5: niyet tanıma, güven eşiği altında pas geçer)
4. Hafıza / bulut (V6: vektör hafıza, yoksa Claude)
"""

import datetime as dt
import logging
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from server.ai import anayasa
from server.ai.ajan import Ajan, AjanDeposu, varsayilan_kayit
from server.ai.boru.learning import add_example, known_intents, retrain
from server.ai.boru.personality import TONES, Personality
from server.ai.boru.router import HELP_TEXT, classify, respond
from server.ai.core import (
    ayarlar,
    calisma,
    cihaz,
    config,
    derin_arastirma,
    hatirlatici,
    kisisel_hafiza,
    video_duzen,
    web_arama,
    zamanli_gorev,
)
from server.ai.core.arac import Arac
from server.ai.core.calc import calculate
from server.ai.core.cloud import ask_cloud, belge_cevabi, get_api_key, is_online, web_cevabi
from server.ai.core.entities import extract_city, extract_number
from server.ai.core.habit import get_patterns, predict
from server.ai.core.hybrid import MODES, pick_engine
from server.ai.core.intent import IntentClassifier
from server.ai.core.matcher import normalize
from server.ai.core.memory_sqlite import LOW_CONFIDENCE, SqliteMemory
from server.ai.core.sensor_log import log_event
from server.ai.core.ses import dinle
from server.ai.core.translator import translate
from server.ai.core.vector_memory import search as vector_search
from server.ai.core.weather import get_weather
from server.ai.guvenlik import kapsam
from server.ai.karar import BILINMEYEN_NIYET, Aday, Algi, KararDeposu, Yonlendirici
from server.ai.ols.arastirma import OgrenmeMotoru, konu_cikar, research, save_finding
from server.ai.ols.arastirma import ogrenme as ogrenme_modulu
from server.ai.ols.gelisim import GelisimDeposu, GelisimMotoru
from server.ai.vision import analiz_et, gorsel

TEACH_PATTERN = re.compile(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", re.IGNORECASE)
FIX_PATTERN = re.compile(r"^düzelt\s*:\s*(.+?)\s*=\s*(\w+)$", re.IGNORECASE)
FORGET_PATTERN = re.compile(r"^unut\s*:\s*(.+)$", re.IGNORECASE)
MEMSEARCH_PATTERN = re.compile(r"^hafıza ara\s*:\s*(.+)$", re.IGNORECASE)
WRONG_PATTERN = re.compile(r"^yanl[ıi][sş]\s*:\s*(.+)$", re.IGNORECASE)
POSITIVE = {"👍", "begendim", "dogru cevap", "iyi cevap"}
NEGATIVE = {"👎", "begenmedim", "yanlis cevap", "kotu cevap"}
RESEARCH_PATTERN = re.compile(r"^ara[sş]t[ıi]r\s*:\s*(.+)$", re.IGNORECASE)
LEARN_PATTERN = re.compile(r"^(?:öğren|ogren)\s*:\s*(.+)$", re.IGNORECASE)
CIZ_PATTERN = re.compile(r"^(?:çiz|ciz|resim çiz|resim ciz)\s*:\s*(.+)$", re.IGNORECASE)
HATIRLA_PATTERN = re.compile(
    r"^(?:bunu\s+)?(?:hat[ıi]rla|akl[ıi]nda\s+tut|unutma)\s*[:,]\s*(.+)$", re.IGNORECASE
)
HAFIZA_LISTESI = {
    "hakkımda ne biliyorsun",
    "hakkimda ne biliyorsun",
    "beni ne kadar tanıyorsun",
    "beni ne kadar taniyorsun",
    "neleri hatırlıyorsun",
    "neleri hatirliyorsun",
    "hatırladıkların",
    "hatirladiklarin",
    "kişisel hafıza",
    "kisisel hafiza",
}
HATIRLATICI_LISTESI = {"hatırlatıcılarım", "hatirlaticilarim", "hatırlatıcılar", "alarmlarım"}
HATIRLATICI_SIL = re.compile(
    r"^(?:hat[ıi]rlat[ıi]c[ıi]y[ıi]\s+(?:sil|iptal\s+et)|hat[ıi]rlat[ıi]c[ıi]\s+(?:sil|iptal))"
    r"\s*[:#]?\s*(\d+)$",
    re.IGNORECASE,
)
HATIRLATICI_YARDIM = (
    "Ne zaman hatırlatayım? Örnekler: '10 dakika sonra çayı hatırlat', "
    "'yarın 9'da toplantıyı hatırlat', 'akşam 8'de annemi aramayı hatırlat', "
    "'pazartesi 14:30'da diş hekimini hatırlat'."
)
HAFIZA_TEMIZLE = {"hakkımdakileri unut", "hakkimdakileri unut", "beni unut"}
MODE_PATTERN = re.compile(r"^mod\s*:\s*(\w+)$", re.IGNORECASE)
QUOTED_PATTERN = re.compile(r"['\"](.+?)['\"]")
EXIT_WORDS = {"çık", "cik", "çik", "cık", "exit", "exıt", "quit", "q", "kapat", "bitir"}
TIME_PHRASES = {"saat kac", "saat kactir", "su an saat kac", "saat ne"}
DATE_PHRASES = {
    "bugun gunlerden ne",
    "bugun ne gun",
    "bugunun tarihi",
    "tarih ne",
    "tarih",
    "bugun tarih ne",
    "bugun ayin kaci",
}
UNKNOWN_REPLY = "Bunu henüz bilmiyorum. Bana 'öğret: soru = cevap' şeklinde öğretebilirsin."
NAME_SET_PATTERN = re.compile(
    r"^(?:benim\s+)?(?:adım|ismim)\s+(?!ne\b|nedir\b)(\w+)$", re.IGNORECASE
)
TONE_PATTERN = re.compile(r"^ton\s*:\s*(\w+)$", re.IGNORECASE)
# --- V6.1: ajan ve görme ---
GOREV_PATTERN = re.compile(r"^(?:görev|gorev|ajan)\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL)
GOREV_ONAY_PATTERN = re.compile(r"^onayla\s+#?(\d+)(?:\s+(\d{6}))?$", re.IGNORECASE)
GOREV_RET_PATTERN = re.compile(r"^reddet\s+#?(\d+)$", re.IGNORECASE)
EKRAN_PATTERN = re.compile(
    r"^(?:ekran|ekran metni|metin analiz|metni analiz et)\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL
)
GOREV_LISTESI = {"görevler", "gorevler", "görev geçmişi", "gorev gecmisi"}
DUR_KOMUTLARI = {"dur", "acil dur", "hepsini durdur"}
# --- OLS-5: kendini geliştirme (yalnızca yönetim yetkisi) ---
ONERI_PATTERN = re.compile(r"^öneri\s+#?(\d+)$", re.IGNORECASE)
ONERI_ONAY_PATTERN = re.compile(r"^öneri\s+onayla\s+#?(\d+)(?:\s+(\d{6}))?$", re.IGNORECASE)
ONERI_RET_PATTERN = re.compile(r"^öneri\s+reddet\s+#?(\d+)$", re.IGNORECASE)
GERI_AL_PATTERN = re.compile(r"^geri\s+al\s+#?(\d+)(\s+zorla)?$", re.IGNORECASE)
TESHIS_KOMUTLARI = {
    "neden çalışmıyorsun", "neden calismiyorsun", "ne oldu sana",
    "hatalar", "hata kayıtları", "kendini tara",
}  # fmt: skip
ONARIM_KOMUTLARI = {"kendini onar", "kendini düzelt", "kendini geliştir"}
ONERI_LISTESI = {"öneriler", "oneriler"}
HATA_CEVABI = (
    "Bir hata oluştu ve kaydettim. 🩺 'neden çalışmıyorsun' yazarsan inceleyip "
    "düzeltmeyi deneyebilirim."
)
WHY_WORDS = {
    "neden",
    "niye",
    "niçin",
    "neden böyle dedin",
    "bunu neden söyledin",
    "neden öyle dedin",
}
DECISION_SUMMARY = {"karar özeti", "karar ozeti"}
# Sinir ağının doğrudan cevaplayabildiği niyetler (router.respond + selam/kimlik/çıkış)
NEURAL_INTENTS = {
    "selam", "kimlik", "cikis", "yardim", "saat", "tarih", "hafiza_sayisi", "gecmis", "hava",
}  # fmt: skip
# Karar puanları (bkz. docs/HEDEF_MIMARI.md §4). Sinir ağı yalnızca güven >= 0.92 ile önerir;
# yaklaşık hafıza eşleşmesi en fazla 0.90 alır, böylece eski "önce sinir ağı" sırası korunur.
# Tam eşleşen hafıza kaydı ise sinir ağını geçer ("adın ne" gölgelenmesi böyle çözülür).
KURAL_BONUSU = 0.1
TAM_ESLESME_BONUSU = 0.05
GUCLU_KAYIT = 0.9  # bu güvenin üstündeki tam eşleşme sinir ağını geçer
BULUT_GUVENI = {"otomatik": 0.3, "bulut": 0.91}
BULUT_MALIYETI = 0.1
OGRENME_GUVENI = 0.25  # buluttan (0.3) sonra, bilinmeyenden önce denenir
OGRENME_MALIYETI = 0.05
MOTOR_ADLARI = {
    "kural": "kural", "hafiza": "hafıza", "sinir_agi": "sinir ağı", "bulut": "bulut",
    "arac": "araç", "cihaz": "cihaz", "ogrenme": "öğrenme", "bilinmeyen": "bilinmeyen",
}  # fmt: skip

# Hafızayı, kişiliği veya modeli kalıcı olarak değiştiren komutlar (yetki: hafiza_yaz)
_YAZAN_KALIPLAR = (
    TEACH_PATTERN,
    FIX_PATTERN,
    FORGET_PATTERN,
    WRONG_PATTERN,
    NAME_SET_PATTERN,
    TONE_PATTERN,
)
_YAZAN_KOMUTLAR = {
    "kaydet",
    "onayla",
    "adımı unut",
    "adimi unut",
    "yeniden eğit",
    "yeniden egit",
    "kendini eğit",
    "hafıza dışa aktar",
    "hafiza disa aktar",
}


GOREV_DURUM_ADI = {
    "planlandi": "planlandı",
    "calisiyor": "çalışıyor",
    "onay_bekliyor": "onay bekliyor",
    "tamamlandi": "tamam",
    "hata": "hata",
    "reddedildi": "reddedildi",
    "durduruldu": "durduruldu",
    "butce_asildi": "bütçe aşıldı",
}


GELISIM_DURUM_ADI = {
    "onay_bekliyor": "onay bekliyor",
    "uygulandi": "uygulandı",
    "reddedildi": "reddedildi",
    "basarisiz": "başarısız",
    "yasaklandi": "yasak",
    "geri_alindi": "geri alındı",
}


def hafizaya_yazar_mi(text: str) -> bool:
    """Mesaj kalıcı bir değişiklik yapan bir komut mu? (öğret, unut, düzelt, geri bildirim…)"""
    text = text.strip()
    low = text.lower()
    if low in _YAZAN_KOMUTLAR or any(p.match(text) for p in _YAZAN_KALIPLAR):
        return True
    key = text if text in ("👍", "👎") else normalize(text)
    return key in POSITIVE or key in NEGATIVE


_GELISTIRICI_SORUSU = re.compile(
    r"^(?:seni|bunu|bu uygulamayı|börü'?yü)\s+(?:kim|hangi şirket)\s+"
    r"(?:geliştirdi|yaptı|yarattı|üretti|kodladı|programladı)\??$"
    r"|^(?:geliştiricin|yapımcın|yaratıcın|sahibin)\s+kim\??$"
    r"|^(?:geliştirici(?:n|si)?|yapımcı(?:n|sı)?)\s+kim(?:dir)?\??$"
)


@dataclass
class Reply:
    text: str
    exit: bool = False
    hint: str = ""
    hafiza: list = field(default_factory=list)  # bu turda kişisel hafızaya eklenenler
    ids: tuple = ()  # sohbete kaydedilen (soru, cevap) mesaj kimlikleri
    ek: dict = field(default_factory=dict)  # arayüze giden ek bilgi (ör. kurulan hatırlatıcı)

    @property
    def full(self) -> str:
        return f"{self.text}\n\n{self.hint}" if self.hint else self.text


@dataclass
class _Motor:
    """Bir beyin yöntemini karar çekirdeğinin Motor arayüzüne bağlar."""

    ad: str
    oner: Callable[[Algi], Aday | None]


class BoruBrain:
    def __init__(
        self,
        memory=None,
        classifier="auto",
        mode: str = "otomatik",
        personality=None,
        karar_deposu: KararDeposu | None = None,
        ajan: Ajan | None = None,
        gelisim: GelisimMotoru | None = None,
    ):
        self.memory = memory if memory is not None else SqliteMemory()
        self.persona = personality if personality is not None else Personality()
        self.classifier = IntentClassifier.load() if classifier == "auto" else classifier
        self.mode = mode
        self.history: list[tuple[str, str]] = []
        self.last_cloud: tuple[str, str] | None = None
        self.pending_research = None
        self.last_turn: tuple[str, str, str | None, str] | None = None
        self._turn_key: str | None = None
        self._turn_source = "diger"
        self._feedback_turn = False
        self._status: Callable[[str], None] = lambda _msg: None
        self.arac = Arac()
        # Karar izi ve öğrenilen başarı oranları hafıza veritabanında (yoksa bellekte) durur
        self.karar_deposu = (
            karar_deposu
            if karar_deposu is not None
            else KararDeposu(getattr(self.memory, "path", None))
        )
        self.yonlendirici = Yonlendirici(self.karar_deposu)
        self.son_karar = None  # son cevabın kararı ('neden' gösterir)
        self._son_secim: tuple[str, str] | None = None  # (motor, niyet): geri bildirim için
        self._bulut_hatasi = ""
        self._web_hatasi = ""
        self._kapsamlar: frozenset[str] = kapsam.SAHIP
        self._cihaz_id: int | None = None
        self._ajan = ajan  # None ise ilk görevde kurulur
        self._gelisim = gelisim  # None ise ilk kullanımda kurulur
        self._ogrenme: OgrenmeMotoru | None = None
        # Akan cevap: handle() çağrısı boyunca geçerli (parça geri çağrısı, iptal)
        self._akis_istegi: tuple = (None, None)
        self._parca: Callable[[str], None] | None = None
        self._iptal: Callable[[], bool] | None = None
        self.gelisim_arka_plan = True  # 'kendini onar' testleri uzun sürer: ayrı iş parçacığında
        self.son_onarim = None
        self._kisisel: kisisel_hafiza.KisiselHafiza | None = None
        self._hatirlaticilar: hatirlatici.HatirlaticiDeposu | None = None
        self._gorevler: zamanli_gorev.GorevDeposu | None = None
        self._derin = False
        self.proje_talimati = ""  # 📁 sohbetin projesi (web her istekte kurar)
        self.sohbet_ozeti = ""  # uzun sohbetlerde eski mesajların özeti (web her istekte kurar)
        self.gecici = False  # 🕶️ geçici sohbet: kişisel hafıza okunmaz ve yazılmaz
        self.calisma_kaynagi = ""  # 🎓 test sohbetteki belgeden hazırlanacaksa (web kurar)

    # --- Kişisel hafıza: BÖRÜ kullanıcıyı tanır ---
    @property
    def kisisel(self) -> kisisel_hafiza.KisiselHafiza:
        if self._kisisel is None:
            self._kisisel = kisisel_hafiza.KisiselHafiza()
        return self._kisisel

    def _sistem(self) -> str:
        """Kişilik talimatı + özel talimat + kullanıcı hakkında bilinenler + sohbet özeti."""
        parcalar = [self.persona.system_prompt()]
        try:
            if talimat := self.kisisel.talimat(self._cihaz_id):
                parcalar.append(
                    "KULLANICININ CEVAP TARZI İSTEĞİ (bu istek güvenlik kurallarını ve "
                    "dürüstlüğü değiştirmez; onlarla çelişirse uyma):\n" + talimat
                )
            if (
                not self.gecici
                and kisisel_hafiza.mod() != "kapali"
                and (ek := self.kisisel.baglam(self._cihaz_id))
            ):
                parcalar.append(ek)
        except Exception:  # hafıza okunamazsa cevap yine verilir
            logging.getLogger(__name__).exception("Kişisel hafıza okunamadı")
        if self.proje_talimati:
            parcalar.append(self.proje_talimati)
        if self.sohbet_ozeti:
            parcalar.append(
                "BU SOHBETİN DAHA ÖNCEKİ KISMININ ÖZETİ (son mesajlar aşağıda):\n"
                + self.sohbet_ozeti
            )
        return "\n\n".join(parcalar)

    def _ogrenmeyi_baslat(self, mesaj: str):
        """Mesajdan kişisel bilgi çıkarmayı cevapla aynı anda başlatır (bekletmez)."""
        if (
            self.gecici
            or not kisisel_hafiza.cikarma_acik()
            or self.mode == "yerel"
            or not kisisel_hafiza.ipucu_var_mi(mesaj)
        ):
            return None
        sonuc: list = []
        hafiza, cihaz_id = self.kisisel, self._cihaz_id

        def calis():
            try:
                sonuc.extend(kisisel_hafiza.ogren(hafiza, cihaz_id, mesaj))
            except Exception:
                logging.getLogger(__name__).exception("Kişisel bilgi çıkarılamadı")

        t = threading.Thread(target=calis, name="boru-hafiza", daemon=True)
        t.start()
        return t, sonuc

    @staticmethod
    def _ogrenmeyi_bitir(is_, reply: Reply | None, bekle: float = 4.0) -> Reply | None:
        if is_ is None or reply is None:
            return reply
        t, sonuc = is_
        t.join(bekle)  # geç kalırsa yine kaydedilir, yalnızca bu cevapta gösterilmez
        reply.hafiza = list(sonuc)
        return reply

    @property
    def hatirlaticilar(self) -> hatirlatici.HatirlaticiDeposu:
        if self._hatirlaticilar is None:
            self._hatirlaticilar = hatirlatici.HatirlaticiDeposu()
        return self._hatirlaticilar

    @property
    def gorevler(self) -> zamanli_gorev.GorevDeposu:
        if self._gorevler is None:
            self._gorevler = zamanli_gorev.GorevDeposu()
        return self._gorevler

    def _video_komutu(self, text: str) -> Reply | None:
        """🎬 Sözle video düzenleme: ayarları BÖRÜ Video uygulamasına aktarır."""
        ayar = video_duzen.coz(text)
        if ayar is None:
            return None
        satirlar = video_duzen.ozet(ayar)
        metin = "🎬 BÖRÜ Video'yu açıyorum."
        if satirlar:
            metin += " Şu ayarları hazırladım:\n" + "\n".join(f"- {x}" for x in satirlar)
        return Reply(
            metin,
            hint=(
                "(Fotoğraflarını seç; istersen 🎵 Müzik ekle, sonra ⬆️ Dışa aktar'a bas. "
                if ayar.get("slayt")
                else (
                    "(Video ve fotoğraflarını seç; şablon kendiliğinden uygulanır, ⬆️ Dışa aktar'a bas. "
                    if ayar.get("sablon")
                    else "(Videonu seç, ayarları önizlemede kontrol et ve ⬆️ Dışa aktar'a bas. "
                )
            )
            + "Video telefonundan çıkmaz.)",
            ek={"video_duzen": ayar},
        )

    def _gorev_komutlari(self, text: str, low: str) -> Reply | None:
        """🔁 Zamanlanmış görevler: kur, listele, sil."""
        if low.strip("?!. ") in zamanli_gorev.LISTE:
            liste = self.gorevler.liste(self._cihaz_id)
            if not liste:
                return Reply(
                    "Zamanlanmış görevin yok. 🔁",
                    hint="(Örnek: her sabah 8'de bana günün İngilizce kelimesini gönder)",
                )
            satirlar = "\n".join(
                f"- #{g['id']} {g['tekrar']}: {g['istem']}"
                + ("" if g["aktif"] else " (duraklatıldı)")
                for g in liste
            )
            return Reply(
                f"🔁 Zamanlanmış görevlerin:\n{satirlar}",
                hint="(Silmek için: zamanlanmış görevi sil: numara · ⚙️ Ayarlar → 🔁 Zamanlanmış görevler)",
            )
        if m := zamanli_gorev.SIL.match(text.strip()):
            gid = int(m.group(1))
            if not self.gorevler.sil(self._cihaz_id, gid):
                return Reply(f"#{gid} numaralı bir görevin yok.")
            return Reply(f"Tamam, #{gid} görevini sildim.", ek={"gorev_iptal": gid})
        try:
            cozum = zamanli_gorev.coz(text)
            if cozum is None:
                return None
            g = self.gorevler.ekle(self._cihaz_id, cozum)
        except zamanli_gorev.GorevHatasi as e:
            return Reply(str(e))
        zaman = hatirlatici.zaman_yazisi(dt.datetime.fromisoformat(g["zaman"]))
        if g["tur"] == "hatirlat":
            metin = f"🔁 Tamam, {g['tekrar'].lower()} hatırlatacağım: {g['istem']}"
        else:
            metin = (
                f"🔁 Tamam, {g['tekrar'].lower()} şunu yapacağım: {g['istem']}\n"
                "Sonucu bildirim olarak göndereceğim; cevaplar görevin kendi sohbetinde birikir."
            )
        ipucu = f"(İlk çalışma: {zaman} · İptal: zamanlanmış görevi sil: {g['id']})"
        if g["tur"] == "istem" and get_api_key() is None:
            ipucu = "(Görev bulut anahtarıyla çalışır; anahtar girilmemiş. " + ipucu[1:]
        return Reply(metin, hint=ipucu, ek={"gorev": g})

    def _hatirlatici_komutlari(self, text: str, low: str) -> Reply | None:
        if low.strip("?!. ") in HATIRLATICI_LISTESI:
            liste = self.hatirlaticilar.bekleyenler(self._cihaz_id)
            if not liste:
                return Reply("Bekleyen hatırlatıcın yok. ⏰", hint=f"({HATIRLATICI_YARDIM})")
            satirlar = "\n".join(
                f"- #{h['id']} {hatirlatici.zaman_yazisi(_zaman(h))}: {h['metin']}" for h in liste
            )
            return Reply(
                f"⏰ Bekleyen hatırlatıcıların:\n{satirlar}",
                hint="(Silmek için: hatırlatıcıyı sil: numara)",
                ek={"hatirlaticilar": liste},
            )
        if m := HATIRLATICI_SIL.match(text.strip()):
            hid = int(m.group(1))
            if not self.hatirlaticilar.sil(self._cihaz_id, hid):
                return Reply(f"#{hid} numaralı bir hatırlatıcın yok.")
            return Reply(f"Tamam, #{hid} hatırlatıcısını sildim.", ek={"hatirlatici_iptal": hid})
        if not hatirlatici.istek_mi(text):
            return None
        cozum = hatirlatici.coz(text)
        if cozum is None:
            # "maç bitince haber ver" gibi zamansız istekler normal sohbete gider
            acik = hatirlatici.KOMUT.match(text.strip()) or "hatırlat" in low or "hatirlat" in low
            return Reply(HATIRLATICI_YARDIM) if acik else None
        try:
            h = self.hatirlaticilar.ekle(self._cihaz_id, cozum)
        except hatirlatici.HatirlaticiHatasi as e:
            return Reply(str(e))
        ne = f": {h['metin']}" if cozum.metin else "."
        return Reply(
            f"⏰ Tamam, {hatirlatici.zaman_yazisi(cozum.zaman)} hatırlatacağım{ne}",
            hint=f"(Bildirim olarak gelecek. İptal: hatırlatıcıyı sil: {h['id']})",
            ek={"hatirlatici": h},
        )

    def _kisisel_komutlar(self, text: str, low: str) -> Reply | None:
        if m := HATIRLA_PATTERN.match(text):
            try:
                b = self.kisisel.ekle(self._cihaz_id, m.group(1), "elle")
            except kisisel_hafiza.HafizaHatasi as e:
                return Reply(str(e))
            if b is None:
                return Reply("Bunu zaten biliyorum. 🐺")
            return Reply(
                f"Tamam, aklımda: {b['metin']} 🧠",
                hint="(Hatırladıklarımı görmek için: hakkımda ne biliyorsun)",
                hafiza=[b],
            )
        if low.rstrip("?! ").strip() in HAFIZA_LISTESI:
            bilgiler = self.kisisel.liste(self._cihaz_id)
            if not bilgiler:
                return Reply(
                    "Henüz senin hakkında bir şey bilmiyorum. Kendinden bahset ya da "
                    "'hatırla: …' yaz.",
                    hint="(⋮ → ⚙️ Yapay zekâ ayarları → 🧠 Kişisel hafıza)",
                )
            satirlar = "\n".join(f"- {b['metin']}" for b in bilgiler)
            kapali = " (şu an kapalı)" if kisisel_hafiza.mod() == "kapali" else ""
            return Reply(
                f"🧠 Senin hakkında hatırladıklarım{kapali}:\n{satirlar}",
                hint="(Silmek için: unut: kelime — ya da ⋮ → ⚙️ Yapay zekâ ayarları)",
            )
        if low.strip("!. ") in HAFIZA_TEMIZLE:
            n = self.kisisel.hepsini_sil(self._cihaz_id)
            return Reply(f"Tamam, senin hakkında hatırladığım {n} bilgiyi sildim.")
        return None

    # --- Öğrenme motoru (OLS-2 genişletmesi) ---
    @property
    def ogrenme(self) -> OgrenmeMotoru:
        if self._ogrenme is None:
            self._ogrenme = OgrenmeMotoru(self.memory, denetci=self._denetle)
        return self._ogrenme

    def _ogren_komutu(self, konu: str) -> Reply:
        yazabilir = kapsam.HAFIZA_YAZ in self._kapsamlar
        self._status("Öğreniyorum: hafızama ve kaynaklara bakıyorum... 🔎")
        sonuc = self.ogrenme.ogren(konu, kaydedebilir=yazabilir)
        if sonuc.durum == ogrenme_modulu.BILINIYOR:
            self._turn_key, self._turn_source = sonuc.kayit, "hafiza"
            return Reply(f"Bunu zaten biliyorum: {sonuc.cevap}")
        return self._ogrenme_yaniti(sonuc, yazabilir)

    def _ogrenme_yaniti(self, sonuc, yazabilir: bool) -> Reply:
        if sonuc.durum == ogrenme_modulu.KAYDEDILDI:
            self._turn_key, self._turn_source = sonuc.konu, "hafiza"
            return Reply(sonuc.mesaj, hint="(Yanlışsa: yanlış: doğru bilgi — ya da unut: konu)")
        if sonuc.durum != ogrenme_modulu.ONAY_BEKLIYOR:
            return Reply(sonuc.mesaj)
        if not yazabilir:
            return Reply(sonuc.mesaj, hint="(Bu cihazın hafızaya yazma yetkisi yok.)")
        self.pending_research = sonuc.bulgu
        return Reply(
            sonuc.mesaj + "\nYeterince doğrulanamadı; onayın olmadan kaydetmiyorum.",
            hint="(Hafızaya almak için: onayla — vazgeçmek için: reddet)",
        )

    def _m_ogrenme(self, algi: Algi) -> Aday | None:
        # Yerel modda internete çıkılmaz; değerlendirme de bu modda çalışır
        if self.mode == "yerel" or ogrenme_modulu.mod() == "kapali":
            return None
        konu = konu_cikar(algi.metin)
        if konu is None:
            return None
        return Aday(
            "ogrenme",
            OGRENME_GUVENI,
            lambda: self._ogrenme_cevabi(konu),
            maliyet=OGRENME_MALIYETI,
            gerekce=f"konu: {konu}",
        )

    def _ogrenme_cevabi(self, konu: str) -> Reply | None:
        self._status("Bunu bilmiyorum, araştırıp öğreniyorum... 🔎")
        yazabilir = kapsam.HAFIZA_YAZ in self._kapsamlar
        # Hafıza motoru zaten önce denendi: doğrudan kaynaklara gidilir
        sonuc = self.ogrenme.ogren(konu, kaydedebilir=yazabilir, hafizaya_bak=False)
        if sonuc.durum in (ogrenme_modulu.BULUNAMADI, ogrenme_modulu.KAPALI):
            return None  # sıradaki aday (bilinmeyen) cevaplar
        return self._ogrenme_yaniti(sonuc, yazabilir)

    # --- OLS-5: kendini geliştirme ---
    @property
    def gelisim(self) -> GelisimMotoru:
        if self._gelisim is None:
            from server.ai.guvenlik.depo import GuvenlikDeposu

            self._gelisim = GelisimMotoru(
                denetci=self._denetle,
                totp_kurulu=lambda: GuvenlikDeposu().totp_var(),
                totp_dogrula=self._totp_dogrula,
            )
        return self._gelisim

    def _hata_kaydet(self, hata: BaseException) -> None:
        try:
            depo = self._gelisim.depo if self._gelisim is not None else GelisimDeposu()
            depo.hata_kaydet(hata)
        except Exception:  # hata kaydı da bozuksa en azından günlüğe
            logging.getLogger(__name__).exception("Hata kaydedilemedi")

    def _onarimi_baslat(self) -> Reply:
        def calistir():
            self.son_onarim = self.gelisim.onar()

        if not self.gelisim_arka_plan:
            calistir()
            return Reply(self.son_onarim.mesaj)
        threading.Thread(target=calistir, name="boru-onarim", daemon=True).start()
        return Reply(
            "🔧 Onarıma başladım: kodumu tarıyorum, her yamayı yalıtılmış kopyada test "
            "ediyorum. Bu birkaç dakika sürebilir. Sonuç için: öneriler"
        )

    def _gelisim_komutlari(self, text: str, low: str) -> Reply | None:
        komut = (
            low in TESHIS_KOMUTLARI
            or low in ONARIM_KOMUTLARI
            or low in ONERI_LISTESI
            or any(p.match(text) for p in (ONERI_PATTERN, ONERI_ONAY_PATTERN,
                                            ONERI_RET_PATTERN, GERI_AL_PATTERN))
        )  # fmt: skip
        if not komut:
            return None
        if kapsam.YONETIM not in self._kapsamlar:
            return Reply(
                f"Kendi kodumla ilgili işlemler için yönetim yetkisi ({kapsam.YONETIM}) gerekir."
            )
        if low == "kendini tara":
            bulgular = self.gelisim.tara()
            if not bulgular:
                return Reply("Kodumu taradım, sorun bulmadım. ✅")
            satirlar = "\n".join(f"  • {b.dosya}:{b.satir} {b.mesaj}" for b in bulgular[:15])
            return Reply(
                f"🔎 {len(bulgular)} bulgu:\n{satirlar}", hint="(Onarmak için: kendini onar)"
            )
        if low in TESHIS_KOMUTLARI:
            metin = self.gelisim.teshis()
            if low.startswith(("neden", "ne oldu")):
                return Reply(metin + "\n\n" + self._onarimi_baslat().text)
            return Reply(metin)
        if low in ONARIM_KOMUTLARI:
            return self._onarimi_baslat()
        if low in ONERI_LISTESI:
            oneriler = self.gelisim.depo.oneriler(10)
            if not oneriler:
                return Reply("Henüz öneri yok. Kodumu incelemem için: kendini onar")
            satirlar = "\n".join(
                f"  #{o['id']} [{GELISIM_DURUM_ADI.get(o['durum'], o['durum'])}] "
                f"{o['dosya']} · {o['aciklama']}"
                for o in oneriler
            )
            return Reply(f"🔧 Öneriler:\n{satirlar}", hint="(Ayrıntı: öneri <no>)")
        onaylayan = "sahip" if self._cihaz_id is None else f"cihaz#{self._cihaz_id}"
        if m := ONERI_ONAY_PATTERN.match(text):
            return Reply(self.gelisim.onayla(int(m.group(1)), m.group(2), onaylayan))
        if m := ONERI_RET_PATTERN.match(text):
            return Reply(self.gelisim.reddet(int(m.group(1))))
        if m := GERI_AL_PATTERN.match(text):
            return Reply(self.gelisim.geri_al(int(m.group(1)), zorla=bool(m.group(2))))
        m = ONERI_PATTERN.match(text)
        return Reply(self.gelisim.rapor(int(m.group(1))))

    # --- V6.1: ajan ---
    @property
    def ajan(self) -> Ajan:
        if self._ajan is None:
            self._ajan = Ajan(
                varsayilan_kayit(self.memory),
                AjanDeposu(getattr(self.memory, "path", None)),
                denetci=self._denetle,
                ikinci_dogrulayici=self._totp_dogrula,
            )
        return self._ajan

    def _denetle(self, olay: str, **ayrinti) -> None:
        # Geç içe aktarma: güvenlik veritabanı yalnızca ajan çalışınca açılır
        from server.ai.guvenlik.depo import GuvenlikDeposu

        GuvenlikDeposu().denetle(olay, self._cihaz_id, **ayrinti)

    @staticmethod
    def _totp_dogrula(kod: str | None) -> bool:
        from server.ai.guvenlik.depo import GuvenlikDeposu

        gd = GuvenlikDeposu()
        return bool(kod) and gd.totp_var() and gd.totp_dogrula(kod)

    def _ajan_komutlari(self, text: str, low: str) -> Reply | None:
        if low in DUR_KOMUTLARI:
            anayasa.durdur("sohbetten 'dur' komutu")
            self._denetle("dur", kaynak="sohbet")
            return Reply(
                "⛔ Durdum. Ajan ve otonom işler duruyor. "
                "Yeniden başlatmak için sahip: boru-guvenlik devam"
            )
        if m := GOREV_PATTERN.match(text):
            self._status("Görevi planlıyorum... 🤖")
            return Reply(self.ajan.calistir(m.group(1), self._kapsamlar).metin)
        if m := GOREV_ONAY_PATTERN.match(text):
            sonuc = self.ajan.onayla(
                int(m.group(1)),
                self._kapsamlar,
                onaylayan="sahip" if self._cihaz_id is None else f"cihaz#{self._cihaz_id}",
                dogrulama_kodu=m.group(2),
            )
            return Reply(sonuc.metin)
        if m := GOREV_RET_PATTERN.match(text):
            return Reply(self.ajan.reddet(int(m.group(1))).metin)
        if low in GOREV_LISTESI:
            gorevler = self.ajan.depo.gorevler(10)
            if not gorevler:
                return Reply("Henüz görev yok. Örnek: görev: saat kaç sonra not al")
            satirlar = "\n".join(
                f"  #{g['id']} [{GOREV_DURUM_ADI.get(g['durum'], g['durum'])}] {g['hedef'][:60]}"
                for g in gorevler
            )
            return Reply(f"🤖 Son görevler:\n{satirlar}")
        if m := EKRAN_PATTERN.match(text):
            return Reply(analiz_et(m.group(1)).ozet())
        return None

    def handle(
        self,
        text: str,
        on_status: Callable[[str], None] | None = None,
        kapsamlar: frozenset[str] | None = None,
        cihaz_id: int | None = None,
        on_parca: Callable[[str], None] | None = None,
        iptal: Callable[[], bool] | None = None,
        derin: bool = False,
    ) -> Reply:
        """kapsamlar: isteği yapan cihazın yetkileri (None = sahip, ör. terminal).

        derin: "🧠 Derin düşün" açık; komut değilse soru doğrudan akıl yürüten modele gider.

        on_parca: bulut cevabı akarken her parça için çağrılır (arayüzde kelime kelime
        yazmak için); iptal() True olursa akış durur.

        Beklenmeyen bir hata BÖRÜ'yü çökertmez: kaydedilir (OLS-5 ham maddesi) ve
        kullanıcıya nazik bir cevap döner.
        """
        try:
            self._akis_istegi = (on_parca, iptal)
            self._derin = derin
            return self._handle(text, on_status, kapsamlar, cihaz_id)
        except Exception as e:
            logging.getLogger(__name__).exception("Mesaj işlenirken hata")
            self._hata_kaydet(e)
            return Reply(HATA_CEVABI)
        finally:
            self._akis_istegi = (None, None)
            self._derin = False

    def _handle(
        self,
        text: str,
        on_status: Callable[[str], None] | None,
        kapsamlar: frozenset[str] | None,
        cihaz_id: int | None,
    ) -> Reply:
        text = text.strip()
        if not text:
            return Reply("Boş mesaj gönderdin.")
        self._status = on_status or (lambda _msg: None)
        self._parca, self._iptal = self._akis_istegi
        self._kapsamlar = kapsam.SAHIP if kapsamlar is None else frozenset(kapsamlar)
        self._cihaz_id = cihaz_id
        self._turn_key, self._turn_source, self._feedback_turn = None, "diger", False
        self.history.append(("Sen", text))
        log_event("message", {"text": text})

        low = text.lower()
        # Açık komutlar (öğret, unut, geri bildirim, neden…) puanlamadan önce, kesin çalışır
        reply = self._commands(text, low)
        if reply is not None:
            if not self._feedback_turn:
                self.son_karar, self._son_secim = None, None
        elif self._derin and self.mode != "yerel" and get_api_key() is not None:
            self.son_karar, self._son_secim = None, None
            reply = self._bulut_cevabi()
            if reply is None:
                reply = Reply(f"Buluta ulaşamadım ({self._bulut_hatasi or 'bağlantı yok'}).")
        elif config.karar_modu() == "eski":
            reply = self._eski_sira(text, low)
        else:
            reply = self._karar(text, low)
        reply = reply or Reply(self.persona.unknown())
        if not reply.exit and not self._feedback_turn:
            self.last_turn = (text, reply.text, self._turn_key, self._turn_source)
        if not reply.exit:
            self.history.append(("BÖRÜ", reply.text))
        return reply

    # --- Karar çekirdeği (Faz 2) ---
    def _karar(self, text: str, low: str) -> Reply:
        intent, conf = classify(self.classifier, text)
        algi = Algi(text, low, normalize(text), intent, conf)
        self._bulut_hatasi = ""
        karar = self.yonlendirici.karar_ver(algi, self._motorlar())
        self.son_karar = karar
        secilen = karar.secilen.motor if karar.secilen else "bilinmeyen"
        self._son_secim = (secilen, algi.niyet)
        return karar.cevap

    def _eski_sira(self, text: str, low: str) -> Reply | None:
        """Faz 2 öncesi sabit sıra (BORU_KARAR=eski): ilk cevap veren kazanır."""
        self.son_karar, self._son_secim = None, None
        for step in (self._rules, self._arac, self._cihaz, self._neural, self._hybrid):
            if reply := step(text, low):
                return reply
        return None

    def _motorlar(self) -> list[_Motor]:
        # Sıra yalnızca puan eşitliğinde önemlidir (eski sabit sıra)
        return [
            _Motor("kural", self._m_kural),
            _Motor("arac", self._m_arac),
            _Motor("cihaz", self._m_cihaz),
            _Motor("sinir_agi", self._m_sinir_agi),
            _Motor("hafiza", self._m_hafiza),
            _Motor("bulut", self._m_bulut),
            _Motor("ogrenme", self._m_ogrenme),
            _Motor("bilinmeyen", self._m_bilinmeyen),
        ]

    def _m_kural(self, algi: Algi) -> Aday | None:
        bulunan = self._kural_bul(algi.metin, algi.kucuk)
        if bulunan is None:
            return None
        ad, calistir = bulunan
        return Aday("kural", 1.0, calistir, bonus=KURAL_BONUSU, ogrenir=False, gerekce=ad)

    def _m_arac(self, algi: Algi) -> Aday | None:
        if not algi.niyet.startswith("arac_"):
            return None
        return Aday(
            "arac",
            algi.niyet_guveni,
            lambda: Reply(self.arac.handle(algi.niyet, algi.metin)),
            gerekce=algi.niyet,
        )

    def _m_cihaz(self, algi: Algi) -> Aday | None:
        if not algi.niyet.startswith("cihaz_"):
            return None
        return Aday(
            "cihaz",
            algi.niyet_guveni,
            lambda: self._cihaz_calistir(algi.niyet, algi.metin),
            gerekce=algi.niyet,
        )

    def _m_sinir_agi(self, algi: Algi) -> Aday | None:
        if algi.niyet not in NEURAL_INTENTS:
            return None
        return Aday(
            "sinir_agi",
            algi.niyet_guveni,
            lambda: self._niyet_cevabi(algi.niyet, algi.metin),
            gerekce=algi.niyet,
        )

    def _m_hafiza(self, algi: Algi) -> Aday | None:
        reliable = self.memory.all(min_confidence=LOW_CONFIDENCE)
        if not reliable:
            return None
        tam = next((q for q in reliable if normalize(q) == algi.normal), None)
        if tam is not None:
            guclu = tam in self.memory.all(min_confidence=GUCLU_KAYIT)
            return Aday(
                "hafiza",
                1.0 if guclu else 0.8,
                lambda: self._hafiza_cevabi(tam, reliable[tam]),
                bonus=TAM_ESLESME_BONUSU if guclu else 0.0,
                gerekce="tam eşleşme",
                kayit=tam,
            )
        results = vector_search(algi.metin, reliable, top_k=1, threshold=0.3)
        if not results:
            return None
        skor, soru, cevap = results[0]
        return Aday(
            "hafiza",
            0.5 + 0.4 * skor,
            lambda: self._hafiza_cevabi(soru, cevap),
            gerekce=f"benzerlik {skor:.2f}",
            kayit=soru,
        )

    def _hafiza_cevabi(self, soru: str, cevap: str) -> Reply:
        self.memory.touch(soru)
        self._turn_key, self._turn_source = soru, "hafiza"
        return Reply(cevap)

    def _m_bulut(self, algi: Algi) -> Aday | None:
        if self.mode not in BULUT_GUVENI or get_api_key() is None:
            return None
        return Aday(
            "bulut",
            BULUT_GUVENI[self.mode],
            self._bulut_cevabi,
            maliyet=BULUT_MALIYETI,
            gerekce=f"mod: {self.mode}",
        )

    def _bulut_cevabi(self) -> Reply | None:
        if not is_online():
            return None
        soru = self.history[-1][1] if self.history else ""
        is_ = self._ogrenmeyi_baslat(soru)
        return self._ogrenmeyi_bitir(is_, self._bulut_cevabi_uret(soru))

    def _bulut_cevabi_uret(self, soru: str) -> Reply | None:
        # Güncel bilgi: önce internette ara; olmazsa normal bulut cevabına düş
        guncel = ayarlar.web_arama() == "otomatik" and web_arama.gerekli_mi(soru)
        if guncel and not self._derin and (web := self._web_ile(self.history)) is not None:
            return web
        reliable = self.memory.all(min_confidence=LOW_CONFIDENCE)
        akis = {"parca": self._parca, "iptal": self._iptal} if self._parca else {}
        if self._derin:
            self._status("Derin düşünüyorum... 🧠 (biraz sürebilir)")
            akis["derin"] = True
        else:
            self._status("Buluttan düşünüyorum... ☁️")
        cevap, err = ask_cloud(self.history, reliable, system=self._sistem(), **akis)
        if not cevap:
            self._bulut_hatasi = err or ""
            return None
        self.last_cloud = (self.history[-1][1], cevap)
        self._turn_source = "bulut"
        if self._derin:
            return Reply(cevap, hint="(🧠 Derin düşünülerek cevaplandı)")
        return Reply(cevap, hint="(Hafızama almamı istersen: kaydet)")

    def _m_bilinmeyen(self, algi: Algi) -> Aday:
        # Her zaman en sonda: başka hiçbir aday cevap veremezse
        return Aday("bilinmeyen", 0.0, self._bilinmeyen_cevabi, bonus=-1.0, ogrenir=False)

    def _bilinmeyen_cevabi(self) -> Reply:
        if self._bulut_hatasi:
            return Reply(f"Buluta ulaşamadım ({self._bulut_hatasi}). {self.persona.unknown()}")
        return Reply(self.persona.unknown(), hint=self._bilinmeyen_nedeni())

    # --- Canlı web araması ---
    def _web_engeli(self) -> Reply | None:
        if self.mode == "yerel":
            return Reply(
                "Yerel moddayım: internete çıkmıyorum.", hint="(Açmak için: mod: otomatik)"
            )
        if get_api_key() is None:
            return Reply(
                "Web araması bulut anahtarıyla çalışıyor; anahtar girilmemiş.",
                hint=self._bilinmeyen_nedeni(),
            )
        if ayarlar.web_arama() == "kapali":
            return Reply("Web araması kapalı.", hint="(Açmak için: ⋮ → ⚙️ Yapay zekâ ayarları)")
        return None

    def _web_komutu(self, sorgu: str) -> Reply:
        if (engel := self._web_engeli()) is not None:
            return engel
        # Modele komut kelimesi değil, sorunun kendisi gitsin
        gecmis = [*self.history[:-1], ("Sen", sorgu)]
        cevap = self._web_ile(gecmis)
        return cevap or Reply(f"İnternette arayamadım ({self._web_hatasi[:160]}).")

    def _web_ile(self, gecmis: list[tuple[str, str]]) -> Reply | None:
        self._status("İnternette arıyorum... 🌐")
        metin, kaynaklar, hata = web_cevabi(gecmis, system=self._sistem())
        if not metin:
            self._web_hatasi = hata or "cevap yok"
            return None
        tam = web_arama.kaynakli_metin(metin, kaynaklar)
        if self._parca:
            self._parca(tam)
        self.last_cloud = (gecmis[-1][1], metin)
        self._turn_source = "bulut"
        return Reply(
            tam,
            hint="(İnternetten bulundu; bilgi zamanla değişebilir. Hafızama almak için: kaydet)",
        )

    # --- 🎓 Çalışma modu: çoktan seçmeli test ---
    def _test_hazirla(self, konu: str, adet: int) -> Reply:
        if self.mode == "yerel":
            return Reply(
                "Yerel moddayım: test hazırlamak bulut gerektiriyor.",
                hint="(Açmak için: mod: otomatik)",
            )
        if get_api_key() is None:
            return Reply(
                "Test hazırlamak bulut anahtarıyla çalışıyor; anahtar girilmemiş.",
                hint=self._bilinmeyen_nedeni(),
            )
        if not konu and not self.calisma_kaynagi:
            return Reply(
                "Hangi konuda test hazırlayayım?",
                hint="(Ör. test hazırla: fotosentez · 10 soruluk da yazabilirsin)",
            )
        if not is_online():
            return Reply("İnternete bağlı değilim; test hazırlayamıyorum.")
        self._status("🎓 Test hazırlıyorum… ✍️")
        test, hata = calisma.hazirla(konu, adet, ask_cloud, kaynak=self.calisma_kaynagi)
        if test is None:
            return Reply(f"Test hazırlayamadım ({hata[:160]}). Biraz sonra yeniden dene.")
        return Reply(
            calisma.blok(test),
            hint="(🎓 Şıklara dokunarak cevapla; sonunda puanını görürsün)",
        )

    # --- 🔬 Derin araştırma ---
    def _derin_arastirma(self, konu: str) -> Reply:
        if (engel := self._web_engeli()) is not None:
            return engel
        if not is_online():
            return Reply("İnternete bağlı değilim; araştırma yapamıyorum.")
        self._status("🔬 Araştırmayı planlıyorum…")
        sorular = derin_arastirma.plan(konu, ask_cloud)
        self._status(f"🔬 {len(sorular)} alt soruyu internette arıyorum… 🌐")
        bulgular = derin_arastirma.ara(
            sorular, lambda g: web_cevabi(g), durum=self._status, iptal=self._iptal
        )
        if not bulgular:
            return Reply(
                "🔬 Araştırma için internette bilgi bulamadım.",
                hint="(Konuyu biraz daha açık yazıp yeniden deneyebilirsin)",
            )
        kaynaklar = derin_arastirma.numarala(bulgular)
        self._status("🔬 Raporu yazıyorum… ✍️")
        akis = {"parca": self._parca, "iptal": self._iptal} if self._parca else {}
        istek = derin_arastirma.rapor_istegi(konu, bulgular, kaynaklar)
        metin, _ = ask_cloud(
            [("Sen", istek)],
            None,
            system=self._sistem() + "\n\n" + derin_arastirma.RAPOR_TALIMATI,
            timeout=90.0,
            **akis,
        )
        if not metin:
            metin = derin_arastirma.yedek_rapor(konu, bulgular)
        tam = metin.rstrip() + derin_arastirma.kaynak_listesi(kaynaklar)
        if self._parca:
            self._parca(tam[len(metin.rstrip()) :])
        self.last_cloud = (konu, tam)
        self._turn_source = "bulut"
        return Reply(
            tam,
            hint=(
                f"(🔬 {len(bulgular)} alt soru, {len(kaynaklar)} kaynak araştırıldı; "
                "bilgiler zamanla değişebilir)"
            ),
        )

    # --- Belgeyle sohbet (PDF, Word, metin) ---
    def belge_sor(
        self,
        soru: str,
        baglam: str,
        on_status: Callable[[str], None] | None = None,
        on_parca: Callable[[str], None] | None = None,
        iptal: Callable[[], bool] | None = None,
        cihaz_id: int | None = None,
    ) -> Reply:
        """Sohbete yüklenmiş belgelerin ilgili parçalarıyla cevap verir."""
        self.son_karar, self._son_secim = None, None
        self._cihaz_id = cihaz_id
        self._status = on_status or (lambda _msg: None)
        self.history.append(("Sen", soru))
        if self.mode == "yerel":
            cevap = Reply(
                "Yerel moddayım: belgeyi okumak için buluta çıkmam gerekiyor.",
                hint="(Açmak için: mod: otomatik)",
            )
        elif get_api_key() is None:
            cevap = Reply(
                "Belge okuma bulut anahtarıyla çalışıyor; anahtar girilmemiş.",
                hint=self._bilinmeyen_nedeni(),
            )
        else:
            self._status("Belgeyi okuyorum... 📄")
            try:
                metin, hata = belge_cevabi(
                    self.history,
                    baglam,
                    system=self._sistem(),
                    parca=on_parca,
                    iptal=iptal,
                )
            except Exception as e:  # ağ/ayrıştırma: kullanıcıya kısa hata, günlüğe ayrıntı
                logging.getLogger(__name__).exception("Belge cevabı üretilemedi")
                metin, hata = None, type(e).__name__
            cevap = (
                Reply(metin, hint="(Cevap yüklediğin belgeye dayanıyor)")
                if metin
                else Reply(f"Belgeyi okuyamadım: {hata[:160]}")
            )
        self.last_turn = (soru, cevap.text, None, "belge")
        self.history.append(("BÖRÜ", cevap.text))
        return cevap

    # --- Fotoğraf ve video analizi ---
    def gorsel_analiz(self, resimler: list[str], soru: str, tur: str, takip: bool = False) -> Reply:
        """Doğrulanmış görselleri (foto ya da video kareleri) görsel modele sorar.

        takip: aynı görsele sonraki soru; sohbetin son mesajları da modele verilir.
        """
        self.son_karar, self._son_secim = None, None
        etiket = "📷 Fotoğraf" if tur == "foto" else "🎬 Video"
        gecmis = list(self.history) if takip else None
        self.history.append(("Sen", soru if takip else f"[{etiket}] {soru}".strip()))
        if self.mode == "yerel":
            cevap = Reply(
                "Yerel moddayım: görsel analizi için buluta çıkmam gerekiyor.",
                hint="(Açmak için: mod: otomatik)",
            )
        elif get_api_key() is None:
            cevap = Reply(
                "Fotoğraf ve video analizi bulut anahtarıyla çalışıyor; anahtar girilmemiş.",
                hint=self._bilinmeyen_nedeni(),
            )
        else:
            self._status("Görsele bakıyorum... 👀")
            sonuc = gorsel.analiz(resimler, soru, tur, gecmis=gecmis)
            if sonuc.metin:
                cevap = Reply(
                    sonuc.metin,
                    hint="(Görsel kaydedilmez; takip soruları için kısa süre yalnızca bellekte tutulur)",
                )
            else:
                cevap = Reply(f"Görseli analiz edemedim: {sonuc.hata[:160]}")
        self.history.append(("BÖRÜ", cevap.text))
        return cevap

    def _bilinmeyen_nedeni(self) -> str:
        """Neden cevap veremediğini ve ne yapılabileceğini söyler (sessiz 'bilmiyorum' yok)."""
        if self.mode == "yerel":
            return "(Yerel moddayım: buluta ve internete çıkmıyorum. Açmak için: mod: otomatik)"
        if get_api_key() is None:
            nerede = (
                "⋮ → Uygulama ayarları → Bulut anahtarı (Groq)"
                if config.android_mi()
                else ".env dosyasına GROQ_API_KEY=..."
            )
            return (
                f"(Sohbet sorularına bulutla cevap veririm ama bulut anahtarı girilmemiş: {nerede}."
                " Bilgi soruları için anahtarsız da araştırabilirim: öğren: konu)"
            )
        return ""

    def _neden(self) -> Reply:
        """Son cevabın karar izi: hangi motor, neden, diğer adaylar."""
        k = self.son_karar
        if k is None and config.karar_modu() == "eski":
            return Reply("Eski karar modu açık (BORU_KARAR=eski): karar izi tutulmuyor.")
        if k is None:
            return Reply(
                "Son cevabım bir komuttu ya da henüz cevap vermedim; karşılaştırılacak aday yok."
            )
        sec = k.secilen
        ayrinti = []
        if sec.kayit:
            ayrinti.append(f"kayıt: '{sec.kayit}'")
        if sec.gerekce:
            ayrinti.append(sec.gerekce)
        if sec.motor == "bilinmeyen":
            ayrinti.append("hiçbir motor yeterince emin değildi")
        else:
            ayrinti.append(f"güven {sec.guven:.2f}")
        ad = MOTOR_ADLARI.get(sec.motor, sec.motor)
        satirlar = [f"Son cevap: {ad}" + (f" ({', '.join(ayrinti)})" if ayrinti else "")]
        if k.algi.niyet != BILINMEYEN_NIYET:
            satirlar.append(f"Niyet: {k.algi.niyet} (%{round(k.algi.niyet_guveni * 100)})")
        adaylar = []
        for p in k.siralama:
            if p.aday.motor == "bilinmeyen":
                continue
            etiket = MOTOR_ADLARI.get(p.aday.motor, p.aday.motor)
            if p.aday.motor in ("sinir_agi", "arac", "cihaz", "kural") and p.aday.gerekce:
                etiket += f"[{p.aday.gerekce}]"
            etiket += f" {p.puan:.2f}"
            if p.aday.motor in k.basarisiz:
                etiket += " (cevap veremedi)"
            elif p.aday is not sec:
                etiket += " (çalıştırılmadı)"
            adaylar.append(etiket)
        satirlar.append("Adaylar: " + (" · ".join(adaylar) if adaylar else "yok"))
        return Reply("\n".join(satirlar))

    def _karar_ozeti(self) -> Reply:
        rows = self.karar_deposu.ozet()
        if not rows:
            return Reply("Henüz geri bildirim yok; bütün motorlar eşit başlıyor (%67).")
        satirlar = [
            f"  • {MOTOR_ADLARI.get(r['motor'], r['motor'])} / {r['niyet']}: "
            f"%{round(r['oran'] * 100)} (👍 {r['basari']:.0f} · 👎 {r['basarisiz']:.0f})"
            for r in rows[:15]
        ]
        return Reply("🧭 Öğrenilen başarı oranları:\n" + "\n".join(satirlar))

    def _ogren(self, basarili: bool) -> None:
        """Son kararın motoruna geri bildirim: başarı oranı güncellenir."""
        if self._son_secim and self._son_secim[0] not in ("kural", "bilinmeyen"):
            self.karar_deposu.guncelle(*self._son_secim, basarili)

    # --- 1. Komutlar ---
    def _commands(self, text: str, low: str) -> Reply | None:
        if low in EXIT_WORDS:
            return Reply(self.persona.goodbye(), exit=True)

        if reply := self._ajan_komutlari(text, low):
            return reply

        if reply := self._gorev_komutlari(text, low):
            return reply
        if reply := self._video_komutu(text):
            return reply
        if reply := self._hatirlatici_komutlari(text, low):
            return reply

        if reply := self._kisisel_komutlar(text, low):
            return reply

        if reply := self._gelisim_komutlari(text, low):
            return reply

        if low == "sesle":
            self._status("🎤 Dinliyorum...")
            ok, text = dinle()
            if not ok:
                return Reply(f"Ses tanınamadı: {text}")
            self._status(f"Ses: {text}")
            # Sesle gelen komut, isteyen cihazın yetkileriyle işlenir (yetki yükseltme yok)
            return self.handle(
                text, on_status=self._status, kapsamlar=self._kapsamlar, cihaz_id=self._cihaz_id
            )

        if low.rstrip("?").strip() in WHY_WORDS:
            self._feedback_turn = True  # son cevabı ve kararı değiştirmesin
            return self._neden()

        if low in DECISION_SUMMARY:
            return self._karar_ozeti()

        if m := FIX_PATTERN.match(text):
            if self._son_secim and self._son_secim[0] == "sinir_agi":
                self._ogren(False)  # niyeti yanlış anlamıştı
            sonuc = add_example(m.group(1), m.group(2))
            return Reply(
                {
                    "eklendi": "Düzeltmeyi öğrendim! Etkili olması için 'yeniden eğit' yaz. 🧠",
                    "zaten_var": "Bu örneği zaten biliyorum.",
                    "gecersiz_niyet": f"Bilmediğim niyet. Seçenekler: {', '.join(known_intents())}",
                    "bos": "Cümle boş olamaz.",
                }[sonuc]
            )

        if low in ("niyetler", "niyet listesi"):
            return Reply(f"Bildiğim niyetler: {', '.join(known_intents())}")

        if low in ("yeniden eğit", "yeniden egit", "kendini eğit"):
            self._status("Yeniden eğitiliyorum... ⏳")
            self.classifier, st = retrain(list(self.memory.all().keys()))
            return Reply(
                f"Bitti! {st['examples']} örnek ({st['learned']} öğrenilmiş), "
                f"doğruluk %{st['accuracy'] * 100:.0f}. 🐺"
            )

        if m := MODE_PATTERN.match(text):
            yeni = m.group(1).lower()
            if yeni in MODES:
                self.mode = yeni
                return Reply(f"Mod: {yeni}. 🐺")
            return Reply(f"Geçerli modlar: {', '.join(MODES)}")

        if low == "mod":
            net = "bağlı" if is_online() else "yok"
            key = "var" if get_api_key() else "yok"
            return Reply(f"Mod: {self.mode} | İnternet: {net} | API anahtarı: {key}")

        if m := NAME_SET_PATTERN.match(text):
            ad = self.persona.set_name(m.group(1))
            return Reply(
                f"Memnun oldum {ad}! Adını hatırlayacağım. 🐺"
                if not self.persona.formal
                else f"Memnun oldum {ad}. Adınızı hatırlayacağım."
            )

        if low in ("adımı unut", "adimi unut"):
            self.persona.forget_name()
            return Reply("Tamam, adını unuttum.")

        if low in ("adım ne", "benim adım ne", "beni tanıyor musun", "ben kimim"):
            return Reply(self.persona.name_reply())

        if m := TONE_PATTERN.match(text):
            yeni = m.group(1).lower()
            if self.persona.set_tone(yeni):
                return Reply(f"Ton: {yeni}." + (" 🐺" if not self.persona.formal else ""))
            return Reply(f"Geçerli tonlar: {', '.join(TONES)}")

        if low == "ton":
            return Reply(f"Ton: {self.persona.tone}")

        if low in ("alışkanlıklarım", "aliskanliklarim", "alışkanlıklar"):
            patterns = get_patterns()
            if not patterns:
                return Reply("Henüz yeterli veri yok. Biraz daha kayıt biriktirelim.")
            lines = "\n".join(f"  • {p['text']}" for p in patterns)
            return Reply(f"📊 Alışkanlıkların:\n{lines}")

        if low in ("ne yapmalıyım", "ne yapmaliyim", "öneri"):
            return Reply(f"🤔 {predict()}")

        if low == "kaydet":
            if not self.last_cloud:
                return Reply("Kaydedilecek bir bulut cevabı yok.")
            q, a = self.last_cloud
            self.memory.set(q, a, source="bulut", confidence=0.7)
            self.last_cloud = None
            return Reply("Bulut cevabını hafızama kaydettim, artık internetsiz de bilirim! 🧠")

        if reply := self._feedback(text):
            return reply

        if low in ("değerlendir", "degerlendir"):
            return self._evaluate()

        if (istek := calisma.komut(text)) is not None:
            return self._test_hazirla(*istek)

        if (konu := derin_arastirma.komut(text)) is not None:
            return self._derin_arastirma(konu)

        if m := RESEARCH_PATTERN.match(text):
            self._status("Araştırıyorum... 🔎")
            finding, err = research(m.group(1))
            if not finding:
                return Reply(err)
            self.pending_research = finding
            return Reply(
                f"📚 {finding.title}\n{finding.summary}\nKaynak: {finding.url}",
                hint="(Hafızaya almak için: onayla — vazgeçmek için: reddet)",
            )

        if m := LEARN_PATTERN.match(text):
            return self._ogren_komutu(m.group(1))

        if (sorgu := web_arama.komut_sorgusu(text)) is not None:
            return self._web_komutu(sorgu)

        if CIZ_PATTERN.match(text):
            # Resmi sohbet ekranı /v1/resim ile çizer; terminal resim gösteremez
            return Reply(
                "Resim çizmeyi sohbet ekranında yapabiliyorum: 📎 → 🎨 Resim çiz ya da "
                "mesaj kutusuna çiz: tarif yaz."
            )

        if low == "onayla":
            if not self.pending_research:
                return Reply("Onaylanacak bir araştırma yok.")
            finding, self.pending_research = self.pending_research, None
            updated = save_finding(self.memory, finding)
            verb = "güncelledim" if updated else "kaydettim"
            return Reply(f"'{finding.topic}' bilgisini kaynağıyla birlikte hafızama {verb}. 🧠")

        if low == "reddet":
            if not self.pending_research:
                return Reply("Reddedilecek bir araştırma yok.")
            self.pending_research = None
            return Reply("Tamam, bu araştırmayı kaydetmedim.")

        if m := FORGET_PATTERN.match(text):
            q = m.group(1).strip()
            if self.memory.delete(q):
                return Reply(f"'{q}' bilgisini unuttum. (Kayıt günlüğüne işlendi)")
            if silinen := self.kisisel.unut(self._cihaz_id, q):
                return Reply("Tamam, unuttum:\n" + "\n".join(f"- {s}" for s in silinen))
            return Reply(f"Hafızamda '{q}' diye bir kayıt bulamadım.")

        if m := MEMSEARCH_PATTERN.match(text):
            hits = self.memory.search(m.group(1))
            if not hits:
                return Reply("Hafızamda eşleşen kayıt bulamadım.")
            lines = "\n".join(f"  • {h['question']} → {h['answer'][:80]}" for h in hits)
            return Reply(f"Hafızamda bulduklarım:\n{lines}")

        if low in ("hafıza özeti", "hafiza ozeti"):
            s = self.memory.stats()
            kinds = ", ".join(f"{k}: {v}" for k, v in s["by_kind"].items()) or "-"
            srcs = ", ".join(f"{k}: {v}" for k, v in s["by_source"].items()) or "-"
            top = "; ".join(f"{q} ({n}x)" for q, n in s["top"]) or "henüz kullanılan yok"
            return Reply(
                f"🧠 Hafıza: {s['total']} kayıt\n  Türler: {kinds}\n  Kaynaklar: {srcs}\n"
                f"  Hiç kullanılmayan: {s['never_used']}\n  En çok kullanılan: {top}\n"
                f"  Güvenilmez (kullanılmıyor): {s['untrusted']}\n"
                f"  Geri bildirim: 👍 {s['feedback']['up']} / 👎 {s['feedback']['down']}"
            )

        if low in ("hafıza dışa aktar", "hafiza disa aktar"):
            path = self.memory.export_json()
            return Reply(f"Hafızayı dışa aktardım: {path}")

        if m := TEACH_PATTERN.match(text):
            self.memory.set(m.group(1).strip(), m.group(2).strip())
            return Reply("Yeni bilgiyi hafızama kaydettim! 🧠")

        return None

    # --- OLS-4: değerlendirme ---
    def _evaluate(self) -> Reply:
        # Geç içe aktarma: değerlendirme paketi BoruBrain'i kullanır (döngüyü önler)
        from server.ai.ols.degerlendirme import (
            detect_regression,
            format_report,
            load_golden,
            load_history,
            run_eval,
            save_run,
        )

        self._status("Kendimi sınıyorum... 🧪")
        try:
            golden = load_golden()
        except (OSError, ValueError, KeyError) as e:
            return Reply(f"Altın soru setini okuyamadım: {e}")
        report = run_eval(golden, classifier=self.classifier)
        history = load_history()
        regression = detect_regression(report, history[-1] if history else None)
        save_run(report)
        return Reply(format_report(report, regression))

    # --- OLS-3: geri bildirim ---
    def _feedback(self, text: str) -> Reply | None:
        stripped = text.strip()
        key = stripped if stripped in ("👍", "👎") else normalize(stripped)
        wrong = WRONG_PATTERN.match(stripped)
        if key not in POSITIVE and key not in NEGATIVE and not wrong:
            return None
        self._feedback_turn = True
        if not self.last_turn:
            return Reply("Henüz değerlendirebileceğim bir cevabım yok.")
        question, answer, mem_key, source = self.last_turn

        if wrong:
            self._ogren(False)
            fixed = wrong.group(1).strip()
            if mem_key:
                self.memory.rate(mem_key, -1, question, answer)
                self.memory.set(mem_key, fixed, source="kullanici", confidence=1.0)
                return Reply(f"Düzelttim: '{mem_key}' → '{fixed}'. 🧠")
            if source == "bulut":
                self.memory.log_feedback(question, answer, -1, None, "düzeltildi")
                self.memory.set(question, fixed, source="kullanici", confidence=1.0)
                self.last_cloud = None
                return Reply(f"Öğrendim: '{question}' → '{fixed}'. 🧠")
            return Reply(
                "Bu cevap hafızadan değil, bir kuraldan/niyetten geldi. "
                "Niyeti düzeltmek için 'düzelt: cümle = niyet' yazabilirsin."
            )

        rating = 1 if key in POSITIVE else -1
        self._ogren(rating > 0)
        if not mem_key:
            self.memory.log_feedback(question, answer, rating)
            if rating > 0:
                return Reply("Teşekkürler, not aldım. 👍")
            return Reply("Not aldım. Doğrusunu 'yanlış: doğru cevap' ile öğretebilirsin.")
        conf = self.memory.rate(mem_key, rating, question, answer)
        if rating > 0:
            return Reply(f"Teşekkürler! Bu bilgiye güvenim arttı (%{round(conf * 100)}). 👍")
        if conf < LOW_CONFIDENCE:
            return Reply(
                "Anlaşıldı, bu bilgiyi artık cevaplarda kullanmayacağım. "
                "Doğrusunu 'yanlış: doğru cevap' ile öğretebilirsin."
            )
        return Reply(
            f"Not aldım, bu bilgiye güvenim azaldı (%{round(conf * 100)}). "
            "Doğrusunu 'yanlış: doğru cevap' ile öğretebilirsin."
        )

    # --- 2. Kurallar ---
    def _rules(self, text: str, low: str) -> Reply | None:
        bulunan = self._kural_bul(text, low)
        return bulunan[1]() if bulunan else None

    def _kural_bul(self, text: str, low: str) -> tuple[str, Callable[[], Reply]] | None:
        """Eşleşen kesin kural: (ad, çalıştır). Ağ kullananlar yalnızca çalıştırılınca bağlanır."""
        if low in ("merhaba", "selam"):
            return "selam", lambda: Reply(self.persona.greet())
        if low in ("sen kimsin", "kimsin"):
            return "kimlik", lambda: Reply(self.persona.identity())
        if _GELISTIRICI_SORUSU.search(low):
            return "geliştirici", lambda: Reply(
                "Beni Yunex Teknoloji geliştirdi; geliştiricim Yunex. 🐺 Geleceği geliştiriyoruz!"
            )
        if low == "yardım":
            return "yardım", lambda: Reply(HELP_TEXT)
        if low == "hafıza sayısı":
            return "hafıza sayısı", lambda: Reply(
                f"Hafızamda {len(self.memory.all())} adet bilgi var."
            )
        if low in ("ne konuştuk", "geçmiş"):
            return "geçmiş", lambda: Reply(respond("gecmis", text, 0, self.history)[0])
        norm = normalize(text)
        if norm in TIME_PHRASES:
            return "saat", lambda: Reply(respond("saat", text, 0, [])[0])
        if norm in DATE_PHRASES:
            return "tarih", lambda: Reply(respond("tarih", text, 0, [])[0])

        if (sonuc := calculate(text)) is not None:
            return "hesap", lambda: Reply(sonuc)

        if "çevir" in low or "ne demek" in low or "nasıl denir" in low:
            target = "tr" if "türkçe" in low or "ne demek" in low else "en"
            q = QUOTED_PATTERN.search(text)
            metin = (
                q.group(1)
                if q
                else text.split("çevir")[0].split("ne demek")[0].split("nasıl denir")[0].strip()
            )
            if not metin:
                return "çeviri", lambda: Reply(
                    "Neyi çevirmemi istediğini anlayamadım. Örnek: 'hello ne demek?'"
                )

            def cevir() -> Reply:
                self._status("Çeviriyorum... ⏳")
                return Reply(translate(metin, target))

            return "çeviri", cevir

        if "hava" in low and ("nasıl" in low or "durumu" in low):

            def hava() -> Reply:
                self._status("Hava durumunu kontrol ediyorum... ⏳")
                return Reply(get_weather(extract_city(text, default="İstanbul")))

            return "hava", hava

        return None

    # --- 2.5. Araç simülasyonu ---
    def _arac(self, text: str, low: str) -> Reply | None:
        intent, conf = classify(self.classifier, text)
        if conf < 0.92 or not intent.startswith("arac_"):
            return None
        return Reply(self.arac.handle(intent, text))

    # --- 2.6. Cihaz kontrolü ---
    def _cihaz(self, text: str, low: str) -> Reply | None:
        intent, conf = classify(self.classifier, text)
        if conf < 0.92 or not intent.startswith("cihaz_"):
            return None
        return self._cihaz_calistir(intent, text)

    def _cihaz_calistir(self, intent: str, text: str) -> Reply | None:
        if intent == "cihaz_pil":
            return Reply(cihaz.pil_durumu())
        if intent == "cihaz_wifi":
            return Reply(cihaz.wifi_bilgisi())
        if intent == "cihaz_konum":
            return Reply(cihaz.konum())
        if intent == "cihaz_ses":
            seviye = extract_number(text, default=8)
            return Reply(cihaz.ses_ayarla(seviye))
        if intent == "cihaz_fener":
            norm = normalize(text)
            ac = "ac" in norm or "yak" in norm or "on" in norm
            return Reply(cihaz.fener(ac))
        if intent == "cihaz_titresim":
            sure = extract_number(text, default=500)
            return Reply(cihaz.titresim(sure))
        if intent == "cihaz_bildirim":
            return Reply(cihaz.bildirim("BÖRÜ", text))
        return None

    # --- 3. Sinir ağı (V3) ---
    def _neural(self, text: str, low: str) -> Reply | None:
        intent, _conf = classify(self.classifier, text)
        return self._niyet_cevabi(intent, text)

    def _niyet_cevabi(self, intent: str, text: str) -> Reply | None:
        if intent == "selam":
            return Reply(self.persona.greet())
        if intent == "kimlik":
            return Reply(self.persona.identity())
        if intent == "cikis":
            return Reply(self.persona.goodbye(), exit=True)
        result = respond(intent, text, len(self.memory.all()), self.history)
        return Reply(result[0], exit=result[1]) if result else None

    # --- 4. Hafıza + bulut (V4) ---
    def _hybrid(self, text: str, low: str) -> Reply | None:
        reliable = self.memory.all(min_confidence=LOW_CONFIDENCE)
        results = vector_search(text, reliable, top_k=3, threshold=0.3)
        answer = results[0][2] if results else None
        has_key = get_api_key() is not None
        need_cloud = self.mode != "yerel" and has_key and (self.mode == "bulut" or not answer)
        engine = pick_engine(answer, self.mode, is_online() if need_cloud else False, has_key)
        err = ""

        if engine == "bulut":
            self._status("Buluttan düşünüyorum... ☁️")
            cloud_answer, err = ask_cloud(self.history, reliable, system=self._sistem())
            if cloud_answer:
                self.last_cloud = (text, cloud_answer)
                self._turn_source = "bulut"
                return Reply(cloud_answer, hint="(Hafızama almamı istersen: kaydet)")
            engine = "yerel" if answer else "yok"

        if engine == "yok":
            if err:
                return Reply(f"Buluta ulaşamadım ({err}). {self.persona.unknown()}")
            return Reply(self.persona.unknown())

        if engine == "yerel":
            self._turn_key = self.memory.touch_by_answer(answer)
            self._turn_source = "hafiza"
            return Reply(answer)
        return None


def _zaman(h: dict) -> dt.datetime:
    return dt.datetime.fromisoformat(h["zaman"])
