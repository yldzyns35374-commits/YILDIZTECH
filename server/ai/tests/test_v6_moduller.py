"""V6 modülleri: cihaz, ses, araç, sensör kaydı, alışkanlık, sensör döngüsü, varlık çıkarma.

Termux API (alt süreç) ve dosya yolları taklit edilir; testler çevrimdışı ve deterministiktir.
"""

import json
import subprocess
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from server.ai.core import arac, cihaz, entities, habit, sensor_daemon, sensor_log, ses


# --- yardımcılar ---
def fake_run(stdout="", returncode=0, stderr="", exc=None):
    calls = []

    def _run(cmd, **kw):
        calls.append(cmd)
        if exc:
            raise exc
        return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)

    _run.calls = calls
    return _run


@pytest.fixture
def run(monkeypatch):
    def _set(**kw):
        f = fake_run(**kw)
        monkeypatch.setattr(subprocess, "run", f)
        return f

    return _set


# --- cihaz ---
def test_run_hatalari(run):
    run(exc=FileNotFoundError())
    assert cihaz._run(["x"]) == (False, "Termux API kurulu değil. 'pkg install termux-api' dene.")
    run(exc=subprocess.TimeoutExpired("x", 1))
    assert cihaz._run(["x"])[1] == "Komut zaman aşımına uğradı."
    run(exc=RuntimeError("boom"))
    assert cihaz._run(["x"]) == (False, "Hata: boom")
    run(returncode=1, stderr="")
    assert cihaz._run(["x"]) == (False, "Komut başarısız.")


@pytest.mark.parametrize(
    "durum,beklenen",
    [
        ("CHARGING", "şarj oluyor"),
        ("DISCHARGING", "deşarj oluyor"),
        ("FULL", "tam dolu"),
        ("NOT_CHARGING", "şarj olmuyor"),
        ("TUHAF", "TUHAF"),
    ],
)
def test_pil_durumu(run, durum, beklenen):
    run(stdout=json.dumps({"percentage": 80, "status": durum, "temperature": 30, "health": "GOOD"}))
    out = cihaz.pil_durumu()
    assert "%80" in out and beklenen in out


def test_pil_hatalari(run):
    run(stdout="json değil")
    assert "ayrıştırılamadı" in cihaz.pil_durumu()
    run(returncode=1, stderr="yok")
    assert cihaz.pil_durumu() == "Pil bilgisi alınamadı: yok"


def test_wifi(run):
    run(stdout=json.dumps({"ssid": "EV", "ip": "10.0.0.2", "link_speed": 72}))
    assert cihaz.wifi_bilgisi() == "📶 WiFi: EV | IP: 10.0.0.2 | Hız: 72 Mbps"
    run(stdout="{}")
    assert cihaz.wifi_bilgisi() == "WiFi bağlantısı yok."
    run(stdout="<")
    assert "ayrıştırılamadı" in cihaz.wifi_bilgisi()
    run(returncode=1, stderr="e")
    assert "alınamadı" in cihaz.wifi_bilgisi()


def test_konum(run):
    run(stdout=json.dumps({"latitude": 41.0, "longitude": 29.0, "accuracy": 20}))
    assert cihaz.konum() == "📍 Konum: 41.0, 29.0 (hassasiyet: 20m)"
    run(stdout="<")
    assert "ayrıştırılamadı" in cihaz.konum()
    run(returncode=1, stderr="e")
    assert "alınamadı" in cihaz.konum()


def test_ses_fener_titresim_bildirim_sinirlari(run):
    f = run()
    assert cihaz.ses_ayarla(99) == "🔊 Ses 15/15 seviyesine ayarlandı."
    assert f.calls[-1] == ["termux-volume", "music", "15"]
    assert "0/15" in cihaz.ses_ayarla(-3)
    assert cihaz.fener(True) == "🔦 Fener açıldı."
    assert cihaz.fener(False) == "🔦 Fener kapatıldı."
    assert cihaz.titresim(10) == "📳 100ms titreşim verildi."
    assert cihaz.titresim(99999) == "📳 3000ms titreşim verildi."
    assert cihaz.bildirim("BÖRÜ", "selam") == "🔔 Bildirim gönderildi."
    assert f.calls[-1] == ["termux-notification", "--title", "BÖRÜ", "--content", "selam"]

    run(returncode=1, stderr="hata")
    assert cihaz.ses_ayarla(5).startswith("Ses ayarlanamadı")
    assert cihaz.fener(True).startswith("Fener açılamadı")
    assert cihaz.fener(False).startswith("Fener kapatılamadı")
    assert cihaz.titresim().startswith("Titreşim verilemedi")
    assert cihaz.bildirim("a", "b").startswith("Bildirim gönderilemedi")


# --- ses ---
def test_dinle(run):
    run(stdout=json.dumps({"text": " merhaba "}))
    assert ses.dinle() == (True, "merhaba")
    run(stdout=json.dumps({"text": ""}))
    assert ses.dinle() == (False, "Ses algılanamadı.")
    run(stdout="")
    assert ses.dinle() == (False, "Ses algılanamadı.")
    run(stdout="düz metin")
    assert ses.dinle() == (True, "düz metin")
    run(returncode=1, stderr="")
    assert ses.dinle() == (False, "Ses tanınamadı.")
    run(exc=FileNotFoundError())
    assert ses.dinle() == (False, "termux-api kurulu değil.")
    run(exc=subprocess.TimeoutExpired("x", 1))
    assert ses.dinle() == (False, "Ses zaman aşımına uğradı.")
    run(exc=RuntimeError("x"))
    assert ses.dinle() == (False, "Hata: x")


# --- araç ---
def test_arac_tam_yolculuk():
    a = arac.Arac()
    assert "kapalı" in a.handle("arac_durum", "")
    assert "Önce motoru" in a.handle("arac_hizlan", "")
    assert "fren yapacak" in a.handle("arac_fren", "")
    assert "dönemem" in a.handle("arac_don", "sağa dön")
    assert "zaten kapalı" in a.handle("arac_durdur", "")

    assert "Motor çalıştı" in a.handle("arac_calistir", "")
    assert "zaten çalışıyor" in a.handle("arac_calistir", "")
    assert "Zaten duruyorum" in a.handle("arac_fren", "")
    assert "Durduğum yerde" in a.handle("arac_don", "sola dön")
    assert "El frenini indirdim" in a.handle("arac_hizlan", "")
    assert "Hız 20 km/s" in a.handle("arac_hizlan", "")
    assert "Önce durmam lazım" in a.handle("arac_durdur", "")
    assert "Sağa" in a.handle("arac_don", "sağa dön")
    assert "Sola" in a.handle("arac_don", "sola dön")
    assert "anlayamadım" in a.handle("arac_don", "yukarı")
    assert "Motor: açık" in a.handle("arac_durum", "")
    for _ in range(6):
        a.handle("arac_hizlan", "")
    assert a.hiz == 120 and "Maksimum" in a.hizlan()
    assert "Yavaşlıyorum" in a.handle("arac_fren", "")
    while a.hiz:
        son = a.fren()
    assert "Durdum" in son and a.el_freni
    assert "Motor durduruldu" in a.handle("arac_durdur", "")
    assert a.handle("bilinmeyen", "") == "Bunu anlayamadım."


def test_arac_geri_vites():
    a = arac.Arac()
    a.calistir()
    a.hizlan()
    a.hizlan()
    assert "Geri vitese" in a.don("geri git")
    assert a.vites == "R" and a.hiz == 0


# --- sensör kaydı ---
@pytest.fixture
def sensor_dosyasi(tmp_path, monkeypatch):
    p = tmp_path / "db" / "sensors.jsonl"
    monkeypatch.setattr(sensor_log, "SENSOR_PATH", p)
    return p


def test_sensor_kaydi_ve_istatistik(sensor_dosyasi, monkeypatch):
    assert sensor_log.get_recent() == []
    assert sensor_log.stats() == {"total": 0, "by_type": {}}
    monkeypatch.setattr(cihaz, "wifi_bilgisi", lambda: "📶 WiFi: EV")
    monkeypatch.setattr(cihaz, "konum", lambda: "📍 Konum: 1, 2")
    assert sensor_log.log_wifi()["data"]["info"] == "📶 WiFi: EV"
    assert sensor_log.log_location()["type"] == "location"
    sensor_log.log_event("uygulama", {"ad": "kamera"})
    with open(sensor_dosyasi, "a", encoding="utf-8") as f:
        f.write("\nbozuk satır\n" + json.dumps({"type": "eski"}) + "\n")
    assert len(sensor_log.get_recent()) == 3
    st = sensor_log.stats()
    assert st["total"] == 4 and st["by_type"]["wifi"] == 1


def test_sensor_eski_kayitlar_suzulur(sensor_dosyasi):
    eski = (datetime.now() - timedelta(hours=48)).isoformat(timespec="seconds")
    sensor_dosyasi.parent.mkdir(parents=True)
    sensor_dosyasi.write_text(json.dumps({"ts": eski, "type": "wifi"}) + "\n", encoding="utf-8")
    assert sensor_log.get_recent(hours=24) == []
    assert len(sensor_log.get_recent(hours=72)) == 1


def test_sensor_cihaz_hatasi_kayda_gecer(sensor_dosyasi, monkeypatch):
    def boom():
        raise RuntimeError("yok")

    monkeypatch.setattr(cihaz, "wifi_bilgisi", boom)
    monkeypatch.setattr(cihaz, "konum", boom)
    assert sensor_log.log_wifi()["data"]["info"] == "Hata: yok"
    assert sensor_log.log_location()["data"]["info"] == "Hata: yok"


# --- alışkanlık ---
def test_aliskanlik_bos(monkeypatch):
    monkeypatch.setattr(habit, "get_recent", lambda hours: [])
    assert habit.analyze()["total"] == 0
    assert habit.get_patterns() == []
    assert "yeterli veri yok" in habit.predict()


def test_aliskanlik_oruntu_ve_tahmin(monkeypatch):
    sabah = datetime(2026, 12, 14, 8, 15)  # Pazartesi
    kayitlar = [
        {"ts": sabah.isoformat(), "type": "wifi", "data": {"info": "📶 WiFi: SUPERBOX_1 | IP"}},
        {"ts": sabah.isoformat(), "type": "wifi", "data": {"info": "Hücresel"}},
        {"ts": sabah.isoformat(), "type": "location", "data": {}},
        {"ts": "bozuk", "type": "wifi"},
        {"type": "zamansiz"},
    ]
    monkeypatch.setattr(habit, "get_recent", lambda hours: kayitlar)
    a = habit.analyze()
    assert a["by_hour"] == {8: 3}
    assert a["by_type"] == {"wifi": 2, "location": 1}
    assert a["by_wifi"] == {"SUPERBOX_1": 1}
    metinler = [p["text"] for p in habit.get_patterns()]
    assert "Saat 08:00 civarı aktifsin (3 kayıt)" in metinler
    assert "genelde aktifsin" in habit.predict(sabah)
    assert "genelde aktif değilsin" in habit.predict(sabah.replace(hour=3))


def test_wifi_adi():
    assert habit.wifi_adi("📶 WiFi: Ev Ağı 5G | IP: 1 | Hız: 2 Mbps") == "Ev Ağı 5G"
    assert habit.wifi_adi("📶 WiFi: Kafe") == "Kafe"
    assert habit.wifi_adi("WiFi bağlantısı yok.") is None
    assert habit.wifi_adi("") is None


# --- sensör döngüsü ---
def test_sensor_dongusu(monkeypatch, capsys):
    kayit = {"ts": "t"}
    sira = iter([kayit, RuntimeError("geçici"), KeyboardInterrupt()])

    def sonraki():
        x = next(sira)
        if isinstance(x, BaseException):
            raise x
        return x

    monkeypatch.setattr(sensor_daemon, "log_wifi", sonraki)
    monkeypatch.setattr(sensor_daemon, "log_location", lambda: kayit)
    monkeypatch.setattr(sensor_daemon.time, "sleep", lambda s: None)
    sensor_daemon.run(interval=1)
    out = capsys.readouterr().out
    assert "[WiFi] t" in out and "⚠️ Hata: geçici" in out and "Durduruldu" in out


# --- varlık çıkarma ---
def test_varlik_cikarma():
    assert entities.extract_number("sesi 7 yap") == 7
    assert entities.extract_number("sayı yok", default=3) == 3
    hepsi = entities.extract_all("ankara 5")
    assert set(hepsi) == {"city", "number", "direction", "time", "device"}
    assert hepsi["number"] == 5
    assert entities.extract_direction("zzz", default="yok") == "yok"
    assert entities.extract_time("zzz") is None
    assert entities.extract_device("zzz") is None
