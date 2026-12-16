"""Araç simülasyonu, Termux cihaz komutları, ses tanıma ve sensör döngüsü.

Termux komutları gerçek cihazda çalışır; burada subprocess sahte cevaplarla denenir.
"""

import json
import subprocess

import pytest

from server.ai.core import cihaz, sensor_daemon, ses
from server.ai.core.arac import Arac


# --- araç simülasyonu ---
def test_arac_motor_kapaliyken():
    a = Arac()
    assert "Motor kapalı" in a.durum()
    assert "Önce motoru çalıştır" in a.hizlan()
    assert "fren yapacak bir şey yok" in a.fren()
    assert "dönemem" in a.don("sağa dön")
    assert a.durdur() == "Motor zaten kapalı."
    assert a.handle("bilinmeyen", "") == "Bunu anlayamadım."


def test_arac_tam_surus():
    a = Arac()
    assert "Motor çalıştı" in a.handle("arac_calistir", "")
    assert "zaten çalışıyor" in a.calistir()
    assert "Zaten duruyorum" in a.fren()
    assert "Durduğum yerde dönemem" in a.don("sağa dön")

    assert "El frenini indirdim" in a.handle("arac_hizlan", "")
    assert a.handle("arac_hizlan", "") == "Hız 20 km/s. Vites 2. İlerliyorum. 🚗"
    assert "Önce durmam lazım" in a.handle("arac_durdur", "")

    assert "Sağa" in a.handle("arac_don", "sağa dön") and a.yon == "sag"
    assert "Sola" in a.don("sola dön") and a.yon == "sol"
    assert "anlayamadım" in a.don("yukarı")
    assert "Hız: 20 km/s" in a.handle("arac_durum", "")
    assert "indirilmiş" in a.durum()

    assert a.handle("arac_fren", "") == "Durdum. El freni çekili. 🛑"
    assert a.el_freni and a.hiz == 0
    assert "Motor durduruldu" in a.durdur()
    assert not a.motor


def test_arac_azami_hiz_kismi_fren_ve_geri():
    a = Arac()
    a.calistir()
    a.hizlan()  # el freni
    for _ in range(6):
        a.hizlan()
    assert a.hiz == 120
    assert "Maksimum hız" in a.hizlan()
    assert a.hiz == 120
    assert a.fren() == "Yavaşlıyorum. Hız 90 km/s."
    assert "Geri vitese" in a.don("geri git")
    assert (a.hiz, a.vites, a.yon) == (0, "R", "geri")


# --- Termux cihaz komutları ---
class _Sonuc:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def _subprocess(monkeypatch, sonuc=None, hata=None):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if hata:
            raise hata
        return sonuc

    monkeypatch.setattr(subprocess, "run", fake_run)
    return calls


def test_cihaz_run_basari_ve_hatalar(monkeypatch):
    calls = _subprocess(monkeypatch, _Sonuc(stdout=" tamam \n"))
    assert cihaz._run(["termux-x"]) == (True, "tamam")
    assert calls == [["termux-x"]]

    _subprocess(monkeypatch, _Sonuc(returncode=1, stderr="izin yok"))
    assert cihaz._run(["x"]) == (False, "izin yok")
    _subprocess(monkeypatch, _Sonuc(returncode=1))
    assert cihaz._run(["x"]) == (False, "Komut başarısız.")

    _subprocess(monkeypatch, hata=FileNotFoundError())
    assert "Termux API kurulu değil" in cihaz._run(["x"])[1]
    _subprocess(monkeypatch, hata=subprocess.TimeoutExpired("x", 1))
    assert cihaz._run(["x"]) == (False, "Komut zaman aşımına uğradı.")
    _subprocess(monkeypatch, hata=OSError("disk"))
    assert cihaz._run(["x"]) == (False, "Hata: disk")


def _cihaz_cevabi(monkeypatch, ok, out):
    calls = []

    def fake(cmd, timeout=10):
        calls.append(cmd)
        return ok, out

    monkeypatch.setattr(cihaz, "_run", fake)
    return calls


@pytest.mark.parametrize(
    ("status", "beklenen"),
    [
        ("CHARGING", "şarj oluyor ⚡"),
        ("DISCHARGING", "deşarj oluyor"),
        ("FULL", "tam dolu"),
        ("NOT_CHARGING", "şarj olmuyor"),
        ("UNKNOWN", "UNKNOWN"),
    ],
)
def test_cihaz_pil(monkeypatch, status, beklenen):
    data = {"percentage": 68, "status": status, "temperature": 31, "health": "GOOD"}
    _cihaz_cevabi(monkeypatch, True, json.dumps(data))
    assert cihaz.pil_durumu() == f"🔋 Pil: %68 | {beklenen} | Sıcaklık: 31°C | Sağlık: GOOD"


def test_cihaz_okuma_komutlari(monkeypatch):
    _cihaz_cevabi(monkeypatch, True, json.dumps({"ssid": "Ev", "ip": "1.2.3.4", "link_speed": 72}))
    assert cihaz.wifi_bilgisi() == "📶 WiFi: Ev | IP: 1.2.3.4 | Hız: 72 Mbps"
    _cihaz_cevabi(monkeypatch, True, "{}")
    assert cihaz.wifi_bilgisi() == "WiFi bağlantısı yok."

    calls = _cihaz_cevabi(
        monkeypatch, True, json.dumps({"latitude": 41.0, "longitude": 29.0, "accuracy": 20})
    )
    assert cihaz.konum() == "📍 Konum: 41.0, 29.0 (hassasiyet: 20m)"
    assert calls == [["termux-location", "-p", "network"]]


@pytest.mark.parametrize(
    ("fonksiyon", "onek"),
    [
        (cihaz.pil_durumu, "Pil bilgisi"),
        (cihaz.wifi_bilgisi, "WiFi bilgisi"),
        (cihaz.konum, "Konum"),
    ],
)
def test_cihaz_okuma_hata_ve_bozuk_cevap(monkeypatch, fonksiyon, onek):
    _cihaz_cevabi(monkeypatch, False, "Termux API kurulu değil.")
    assert fonksiyon().startswith(f"{onek} alınamadı")
    _cihaz_cevabi(monkeypatch, True, "json değil")
    assert fonksiyon().startswith(f"{onek} ayrıştırılamadı")


def test_cihaz_eylem_komutlari_ve_sinirlar(monkeypatch):
    calls = _cihaz_cevabi(monkeypatch, True, "")
    assert cihaz.ses_ayarla(99) == "🔊 Ses 15/15 seviyesine ayarlandı."
    assert cihaz.ses_ayarla(-3) == "🔊 Ses 0/15 seviyesine ayarlandı."
    assert cihaz.fener(True) == "🔦 Fener açıldı."
    assert cihaz.fener(False) == "🔦 Fener kapatıldı."
    assert cihaz.titresim(10) == "📳 100ms titreşim verildi."
    assert cihaz.titresim(9999) == "📳 3000ms titreşim verildi."
    assert cihaz.bildirim("BÖRÜ", "merhaba") == "🔔 Bildirim gönderildi."
    assert calls[0] == ["termux-volume", "music", "15"]
    assert calls[-1] == ["termux-notification", "--title", "BÖRÜ", "--content", "merhaba"]


def test_cihaz_eylem_komutlari_hata(monkeypatch):
    _cihaz_cevabi(monkeypatch, False, "yok")
    assert cihaz.ses_ayarla(5) == "Ses ayarlanamadı: yok"
    assert cihaz.fener(True) == "Fener açılamadı: yok"
    assert cihaz.fener(False) == "Fener kapatılamadı: yok"
    assert cihaz.titresim() == "Titreşim verilemedi: yok"
    assert cihaz.bildirim("a", "b") == "Bildirim gönderilemedi: yok"


# --- ses tanıma ---
@pytest.mark.parametrize(
    ("sonuc", "beklenen"),
    [
        (_Sonuc(stdout='{"text": " saat kaç "}'), (True, "saat kaç")),
        (_Sonuc(stdout="düz metin"), (True, "düz metin")),
        (_Sonuc(stdout='{"text": ""}'), (False, "Ses algılanamadı.")),
        (_Sonuc(stdout="  "), (False, "Ses algılanamadı.")),
        (_Sonuc(returncode=1, stderr="iptal"), (False, "iptal")),
        (_Sonuc(returncode=1), (False, "Ses tanınamadı.")),
    ],
)
def test_ses_dinle(monkeypatch, sonuc, beklenen):
    _subprocess(monkeypatch, sonuc)
    assert ses.dinle() == beklenen


@pytest.mark.parametrize(
    ("hata", "beklenen"),
    [
        (FileNotFoundError(), "termux-api kurulu değil."),
        (subprocess.TimeoutExpired("x", 1), "Ses zaman aşımına uğradı."),
        (OSError("mikrofon"), "Hata: mikrofon"),
    ],
)
def test_ses_dinle_hatalar(monkeypatch, hata, beklenen):
    _subprocess(monkeypatch, hata=hata)
    assert ses.dinle() == (False, beklenen)


# --- sensör döngüsü ---
def _dongu(monkeypatch, wifi, uyku_sayisi=1):
    """Döngüyü uyku_sayisi beklemeden sonra Ctrl+C ile durdurur."""
    uykular = []

    def fake_sleep(sn):
        uykular.append(sn)
        if len(uykular) >= uyku_sayisi:
            raise KeyboardInterrupt

    monkeypatch.setattr(sensor_daemon, "log_wifi", wifi)
    monkeypatch.setattr(sensor_daemon, "log_location", lambda: {"ts": "T2"})
    monkeypatch.setattr(sensor_daemon.time, "sleep", fake_sleep)
    return uykular


def test_sensor_dongusu_ctrl_c_beklemede_temiz_durur(monkeypatch, capsys):
    """Regresyon: Ctrl+C bekleme sırasında gelince traceback ile çöküyordu."""
    uykular = _dongu(monkeypatch, lambda: {"ts": "T1"}, uyku_sayisi=2)
    sensor_daemon.run(interval=7)
    out = capsys.readouterr().out
    assert uykular == [7, 7]
    assert out.count("[WiFi] T1 -> kaydedildi") == 2
    assert "[Konum] T2 -> kaydedildi" in out
    assert "🛑 Durduruldu." in out


def test_sensor_dongusu_ctrl_c_kayit_sirasinda(monkeypatch, capsys):
    def kesinti():
        raise KeyboardInterrupt

    uykular = _dongu(monkeypatch, kesinti)
    sensor_daemon.run()
    assert uykular == []
    assert "🛑 Durduruldu." in capsys.readouterr().out


def test_sensor_dongusu_hatada_devam_eder(monkeypatch, capsys):
    def bozuk():
        raise RuntimeError("wifi yok")

    _dongu(monkeypatch, bozuk)
    sensor_daemon.run()
    out = capsys.readouterr().out
    assert "⚠️ Hata: wifi yok" in out
    assert "🛑 Durduruldu." in out
