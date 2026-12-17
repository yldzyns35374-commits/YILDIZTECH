"""BÖRÜ Video — Android uygulaması (Aşama 3, ilk sürüm).

Video motoru: server/ai/video (derlemede boru_video olarak kopyalanır).
FFmpeg: APK içinde libffmpeg.so / libffprobe.so olarak gelir.
"""

import os
import re
import threading
import traceback
from pathlib import Path

from kivy.app import App
from kivy.clock import mainthread
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex, platform

PAYLASIM = "/storage/emulated/0"
ARKA_PLAN = get_color_from_hex("#101418")
VURGU = get_color_from_hex("#1f6feb")
DUGME = get_color_from_hex("#2a3440")
YAZI = get_color_from_hex("#e6edf3")
SOLUK = get_color_from_hex("#9aa7b4")

HIZLI_KOMUTLAR = [
    ("Bilgi", "bilgi"),
    ("İlk 5 sn kes", "ilk 5 saniyeyi kes"),
    ("Son 5 sn kes", "son 5 saniyeyi kes"),
    ("Dikey (Reels)", "dikey yap"),
    ("Boşlukları sil", "sessiz kısımları sil"),
    ("2x hızlandır", "2 kat hızlandır"),
    ("Yavaşlat", "yarı hıza yavaşlat"),
    ("Sesi kapat", "videonun sesini kapat"),
    ("Geri al", "geri al"),
]

_EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\u2190-\u21ff\u2b00-\u2bff\ufe0f]")
_DEGISTIR = {"✅": "Tamam:", "⚠️": "Uyarı:", "📁": "Dosya:", "↩️": "Geri:"}


def sade(metin: str) -> str:
    """Yazı tipinde olmayan emojileri temizler."""
    for eski, yeni in _DEGISTIR.items():
        metin = metin.replace(eski, yeni)
    return _EMOJI.sub("", metin).strip()


def android_hazirla() -> str:
    """FFmpeg yolu, klasörler ve izinler. Motor import edilmeden ÖNCE çağrılmalı."""
    if platform != "android":
        return "masaüstü"
    from android.permissions import Permission, request_permissions  # type: ignore
    from jnius import autoclass  # type: ignore

    etkinlik = autoclass("org.kivy.android.PythonActivity").mActivity
    surum = autoclass("android.os.Build$VERSION").SDK_INT
    kutuphane = etkinlik.getApplicationInfo().nativeLibraryDir
    os.environ["BORU_FFMPEG"] = os.path.join(kutuphane, "libffmpeg.so")
    os.environ["BORU_FFPROBE"] = os.path.join(kutuphane, "libffprobe.so")
    os.environ["HOME"] = etkinlik.getFilesDir().getAbsolutePath()
    os.environ["BORU_VIDEO_ARAMA"] = os.pathsep.join(
        f"{PAYLASIM}/{k}" for k in ("DCIM/Camera", "Movies", "Download", "DCIM", "Pictures")
    )
    cikti = Path(PAYLASIM) / "Movies" / "BORU_Video"
    try:
        cikti.mkdir(parents=True, exist_ok=True)
        deneme = cikti / ".yazma_testi"
        deneme.write_text("ok")
        deneme.unlink()
    except OSError:
        cikti = Path(etkinlik.getExternalFilesDir(None).getAbsolutePath()) / "BORU_Video"
    os.environ["BORU_VIDEO_KLASOR"] = str(cikti)

    if surum >= 33:
        izinler = [Permission.READ_MEDIA_VIDEO, Permission.READ_MEDIA_AUDIO]
    else:
        izinler = [Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE]
    request_permissions(izinler)
    return str(cikti)


def galeriye_ekle(yol: str) -> None:
    if platform != "android":
        return
    try:
        from jnius import autoclass  # type: ignore

        etkinlik = autoclass("org.kivy.android.PythonActivity").mActivity
        tarayici = autoclass("android.media.MediaScannerConnection")
        tarayici.scanFile(etkinlik, [yol], None, None)
    except Exception:  # galeri taraması isteğe bağlı
        pass


class Dugme(Button):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.background_normal = ""
        self.background_color = kw.get("background_color", DUGME)
        self.color = YAZI
        self.font_size = sp(15)
        self.size_hint_y = None
        self.height = dp(48)


class BoruVideoApp(App):
    title = "BÖRÜ Video"

    def build(self):
        Window.clearcolor = ARKA_PLAN
        self.cikti_klasoru = android_hazirla()
        # Ortam hazırlandıktan sonra motoru yükle
        from boru_video import __version__, handle
        from boru_video.assistant import _durum_oku

        self._handle, self._durum_oku = handle, _durum_oku
        self.mesgul = False

        kok = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        kok.add_widget(
            Label(
                text=f"[b]BÖRÜ Video[/b]  [size=13sp]v{__version__}[/size]",
                markup=True,
                font_size=sp(22),
                color=YAZI,
                size_hint_y=None,
                height=dp(40),
            )
        )
        self.aktif = Label(
            text="Önce 'Videolarım' ile bir video seç.",
            color=SOLUK,
            font_size=sp(14),
            size_hint_y=None,
            height=dp(36),
            halign="left",
            valign="middle",
        )
        self.aktif.bind(size=lambda w, _: setattr(w, "text_size", w.size))
        kok.add_widget(self.aktif)

        ust = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        ust.add_widget(
            Dugme(text="Videolarım", background_color=VURGU, on_release=lambda *_: self.listele())
        )
        kok.add_widget(ust)

        izgara = GridLayout(cols=3, spacing=dp(6), size_hint_y=None)
        izgara.bind(minimum_height=izgara.setter("height"))
        self.dugmeler = []
        for etiket, komut in HIZLI_KOMUTLAR:
            d = Dugme(text=etiket, on_release=lambda _d, k=komut: self.calistir(k))
            d.font_size = sp(13)
            izgara.add_widget(d)
            self.dugmeler.append(d)
        kok.add_widget(izgara)

        satir = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        self.giris = TextInput(
            hint_text="BÖRÜ'ye söyle: 10 ile 20 saniye arasını sil",
            multiline=False,
            font_size=sp(15),
            background_color=get_color_from_hex("#1b222a"),
            foreground_color=YAZI,
            hint_text_color=SOLUK,
            cursor_color=YAZI,
            padding=[dp(10), dp(12)],
        )
        self.giris.bind(on_text_validate=lambda *_: self.gonder())
        satir.add_widget(self.giris)
        gonder = Dugme(text="Uygula", background_color=VURGU, size_hint_x=None, width=dp(96))
        gonder.bind(on_release=lambda *_: self.gonder())
        satir.add_widget(gonder)
        kok.add_widget(satir)

        self.liste = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.liste.bind(minimum_height=self.liste.setter("height"))
        self.kayit = Label(
            text=f"Sonuçlar galeride: {self.cikti_klasoru}",
            color=YAZI,
            font_size=sp(14),
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        self.kayit.bind(
            width=lambda w, gen: setattr(w, "text_size", (gen, None)),
            texture_size=lambda w, ts: setattr(w, "height", ts[1] + dp(8)),
        )
        icerik = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        icerik.bind(minimum_height=icerik.setter("height"))
        icerik.add_widget(self.liste)
        icerik.add_widget(self.kayit)
        kaydirma = ScrollView()
        kaydirma.add_widget(icerik)
        kok.add_widget(kaydirma)
        return kok

    # ------------------------------------------------------------ işlemler
    def gonder(self):
        metin = self.giris.text.strip()
        if metin:
            self.giris.text = ""
            self.calistir(metin)

    def listele(self):
        self.calistir("son videolar", liste_goster=True)

    def calistir(self, komut: str, liste_goster: bool = False):
        if self.mesgul:
            return
        self._mesgul_yap(True, f"İşleniyor: {komut} ...")

        def is_parcasi():
            try:
                cevap = self._handle(komut)
            except Exception:
                cevap = "Beklenmeyen hata:\n" + traceback.format_exc(limit=3)
            self._bitti(komut, cevap, liste_goster)

        threading.Thread(target=is_parcasi, daemon=True).start()

    @mainthread
    def _bitti(self, komut, cevap, liste_goster):
        self._mesgul_yap(False)
        m = re.search(r"📁 (.+)$", cevap, re.MULTILINE)
        if m:
            galeriye_ekle(m.group(1).strip())
        self.liste.clear_widgets()
        if liste_goster:
            for i, yol in enumerate(self._durum_oku().get("liste") or [], 1):
                ad = Path(yol).name
                d = Dugme(text=f"{i}. {ad}", on_release=lambda _d, n=i: self.sec(n))
                d.halign = "left"
                d.bind(size=lambda w, _: setattr(w, "text_size", (w.width - dp(16), None)))
                self.liste.add_widget(d)
            if not self.liste.children:
                cevap += "\n\nVideo görünmüyorsa: Ayarlar > Uygulamalar > BÖRÜ Video > İzinler."
        self.kayit.text = f"> {komut}\n{sade(cevap)}"
        self._aktif_guncelle()

    def sec(self, numara: int):
        self.liste.clear_widgets()
        self.calistir(f"seç {numara}")

    def _aktif_guncelle(self):
        aktif = self._durum_oku().get("aktif")
        if aktif:
            self.aktif.text = f"Seçili video: {Path(aktif).name}"

    def _mesgul_yap(self, durum: bool, mesaj: str = ""):
        self.mesgul = durum
        for d in self.dugmeler:
            d.disabled = durum
        if mesaj:
            self.kayit.text = mesaj


if __name__ == "__main__":
    BoruVideoApp().run()
