"""V6 modülleri: cihaz (Termux API), araç simülasyonu, sensör kaydı, alışkanlık, varlıklar."""

import json
import subprocess
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from server.ai.core import cihaz, entities, habit, sensor_log
from server.ai.core.arac import Arac


# --- cihaz ---
def fake_run(monkeypatch, ok=True, out=""):
    calls = []

    def run(cmd, timeout=10):
        calls.append(cmd)
        return ok, out

    monkeypatch.setattr(cihaz, "_run", run)
    return calls


def test_run_success_failure_and_errors(monkeypatch):
    def proc(code, out="", err=""):
        return lambda *a, **k: SimpleNamespace(returncode=code, stdout=out, stderr=err)

    monkeypatch.setattr(cihaz.subprocess, "run", proc(0, " tamam \n"))
    assert cihaz._run(["x"]) == (True, "tamam")
    monkeypatch.setattr(cihaz.subprocess, "run", proc(1, err="bozuk"))
    assert cihaz._run(["x"]) == (False, "bozuk")
    monkeypatch.setattr(cihaz.subprocess, "run", proc(1))
    assert cihaz._run(["x"]) == (False, "Komut başarısız.")

    def raiser(exc):
        def run(*a, **k):
            raise exc

        return run

    monkeypatch.setattr(cihaz.subprocess, "run", raiser(FileNotFoundError()))
    assert "termux-api" in cihaz._run(["x"])[1]
    monkeypatch.setattr(cihaz.subprocess, "run", raiser(subprocess.TimeoutExpired("x", 1)))
    assert "zaman aşımı" in cihaz._run(["x"])[1]
    monkeypatch.setattr(cihaz.subprocess, "run", raiser(PermissionError("izin yok")))
    assert cihaz._run(["x"]) == (False, "Hata: izin yok")


@pytest.mark.parametrize(
    "status,word",
    [
        ("CHARGING", "şarj oluyor"),
        ("DISCHARGING", "deşarj"),
        ("FULL", "tam dolu"),
        ("NOT_CHARGING", "şarj olmuyor"),
        ("UNKNOWN", "UNKNOWN"),
    ],
)
def test_pil_durumu(monkeypatch, status, word):
    out = json.dumps({"percentage": 80, "status": status, "temperature": 30, "health": "GOOD"})
    fake_run(monkeypatch, out=out)
    text = cihaz.pil_durumu()
    assert "%80" in text and word in text


def test_json_commands_handle_failure_and_bad_json(monkeypatch):
    for fn, word in (
        (cihaz.pil_durumu, "Pil"),
        (cihaz.wifi_bilgisi, "WiFi"),
        (cihaz.konum, "Konum"),
    ):
        fake_run(monkeypatch, ok=False, out="yok")
        assert "alınamadı: yok" in fn()
        fake_run(monkeypatch, out="json değil")
        assert word in fn() and "ayrıştırılamadı" in fn()


def test_wifi_and_konum(monkeypatch):
    fake_run(monkeypatch, out=json.dumps({"ssid": "Ev", "ip": "192.168.1.5", "link_speed": 72}))
    assert cihaz.wifi_bilgisi() == "📶 WiFi: Ev | IP: 192.168.1.5 | Hız: 72 Mbps"
    fake_run(monkeypatch, out="{}")
    assert cihaz.wifi_bilgisi() == "WiFi bağlantısı yok."
    fake_run(monkeypatch, out=json.dumps({"latitude": 41.0, "longitude": 29.0, "accuracy": 20}))
    assert "41.0, 29.0" in cihaz.konum()


def test_simple_commands_clamp_and_report(monkeypatch):
    calls = fake_run(monkeypatch)
    assert "15/15" in cihaz.ses_ayarla(99) and calls[-1][-1] == "15"
    assert cihaz.fener(True) == "🔦 Fener açıldı." and calls[-1][-1] == "on"
    assert cihaz.fener(False) == "🔦 Fener kapatıldı."
    assert "100ms" in cihaz.titresim(5) and "3000ms" in cihaz.titresim(99999)
    assert cihaz.bildirim("Başlık", "Mesaj") == "🔔 Bildirim gönderildi."
    fake_run(monkeypatch, ok=False, out="hata")
    assert cihaz.ses_ayarla(5).startswith("Ses ayarlanamadı")
    assert cihaz.fener(True).startswith("Fener açılamadı")
    assert cihaz.fener(False).startswith("Fener kapatılamadı")
    assert cihaz.titresim().startswith("Titreşim verilemedi")
    assert cihaz.bildirim("a", "b").startswith("Bildirim gönderilemedi")


# --- araç ---
def test_arac_full_drive():
    a = Arac()
    assert "kapalı" in a.durum()
    assert "Önce motoru" in a.hizlan()
    assert "fren yapacak" in a.fren()
    assert "dönemem" in a.don("sağa dön")
    assert "zaten kapalı" in a.durdur()
    assert "çalıştı" in a.handle("arac_calistir", "")
    assert "zaten çalışıyor" in a.calistir()
    assert "Zaten duruyorum" in a.fren()
    assert "Durduğum yerde" in a.don("sola")
    assert "El frenini indirdim" in a.handle("arac_hizlan", "")
    assert "Hız 20" in a.hizlan()
    assert "Önce durmam lazım" in a.handle("arac_durdur", "")
    assert "Sağa" in a.handle("arac_don", "sağa dön")
    assert "Sola" in a.don("sola dön")
    assert "anlayamadım" in a.don("yukarı")
    assert "Hız: 20" in a.handle("arac_durum", "") and "indirilmiş" in a.durum()
    for _ in range(6):
        a.hizlan()
    assert "Maksimum" in a.hizlan() and a.hiz == 120
    assert "Yavaşlıyorum" in a.handle("arac_fren", "")
    while a.hiz:
        last = a.fren()
    assert "Durdum" in last and a.el_freni
    a.hizlan(), a.hizlan()
    assert "Geri vitese" in a.don("geri") and a.vites == "R"
    assert "Motor durduruldu" in a.durdur()
    assert a.handle("bilinmeyen", "") == "Bunu anlayamadım."


# --- sensör kaydı ---
def test_sensor_log_roundtrip(sensor_file, monkeypatch):
    assert sensor_log.get_recent() == [] and sensor_log.stats() == {"total": 0, "by_type": {}}
    monkeypatch.setattr(cihaz, "wifi_bilgisi", lambda: "📶 WiFi: Ev")
    monkeypatch.setattr(cihaz, "konum", lambda: "📍 Konum: 1, 2")
    assert sensor_log.log_wifi()["data"]["info"] == "📶 WiFi: Ev"
    assert sensor_log.log_location()["type"] == "location"
    sensor_log.log_event("message", {"text": "selam"})
    old = (datetime.now() - timedelta(days=3)).isoformat(timespec="seconds")
    with open(sensor_file, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": old, "type": "eski", "data": {}}) + "\n\nbozuk satır\n")
    assert [r["type"] for r in sensor_log.get_recent()] == ["wifi", "location", "message"]
    st = sensor_log.stats()
    assert st["total"] == 4 and st["by_type"]["eski"] == 1


def test_sensor_log_survives_device_errors(monkeypatch):
    def boom():
        raise RuntimeError("termux yok")

    monkeypatch.setattr(cihaz, "wifi_bilgisi", boom)
    monkeypatch.setattr(cihaz, "konum", boom)
    assert sensor_log.log_wifi()["data"]["info"] == "Hata: termux yok"
    assert sensor_log.log_location()["data"]["info"] == "Hata: termux yok"


# --- alışkanlık ---
def test_habit_without_data():
    assert habit.analyze()["total"] == 0
    assert habit.get_patterns() == []
    assert "yeterli veri yok" in habit.predict()


def test_habit_patterns_and_predict(monkeypatch):
    now = datetime(2026, 12, 19, 20, 15)
    recs = [{"ts": now.replace(minute=m).isoformat(), "type": "message"} for m in range(4)]
    recs += [
        {"ts": now.isoformat(), "type": "wifi", "data": {"info": "📶 WiFi: SUPERBOX_5G | IP"}},
        {"ts": "bozuk", "type": "x"},
        {"type": "zamansiz"},
    ]
    monkeypatch.setattr(habit, "get_recent", lambda hours: recs)
    a = habit.analyze()
    assert a["by_hour"] == {20: 5} and a["by_type"]["message"] == 4
    assert a["by_wifi"] == {"SUPERBOX_5G": 1}
    assert habit.wifi_name("📶 WiFi: Ev Ağı | IP: 1") == "Ev Ağı"
    assert habit.wifi_name("WiFi bağlantısı yok.") is None
    kinds = [p["type"] for p in habit.get_patterns()]
    assert kinds[0] == "hour" and "day" in kinds and "event_type" in kinds
    text = habit.predict(now)
    assert "5 kez aktiftin" in text and "genelde aktifsin" in text
    assert "aktif değilsin" in habit.predict(now.replace(hour=4))


# --- varlıklar ---
def test_entity_extractors():
    d_key, d_val = next(iter(entities.DIRECTIONS.items()))
    t_key, t_val = next(iter(entities.TIMES.items()))
    v_key, v_val = next(iter(entities.DEVICES.items()))
    assert entities.extract_direction(f"lütfen {d_key}") == d_val
    assert entities.extract_time(f"{t_key} hatırlat") == t_val
    assert entities.extract_device(f"{v_key} aç") == v_val
    assert entities.extract_direction("xyz", "yok") == "yok"
    assert entities.extract_time("xyz") is None and entities.extract_device("xyz") is None
    assert entities.extract_number("sesi 7 yap") == 7 and entities.extract_number("hiç", 3) == 3
    found = entities.extract_all(f"{v_key} {d_key} 5")
    assert found["device"] == v_val and found["number"] == 5


# --- ses (termux-dialog) ---
def test_dinle(monkeypatch):
    from server.ai.core import ses

    def proc(code, out="", err=""):
        return lambda *a, **k: SimpleNamespace(returncode=code, stdout=out, stderr=err)

    cases = [
        (proc(0, json.dumps({"text": " merhaba "})), (True, "merhaba")),
        (proc(0, json.dumps({"text": ""})), (False, "Ses algılanamadı.")),
        (proc(0, "  "), (False, "Ses algılanamadı.")),
        (proc(0, "düz metin"), (True, "düz metin")),
        (proc(1, err="iptal"), (False, "iptal")),
        (proc(1), (False, "Ses tanınamadı.")),
    ]
    for run, expected in cases:
        monkeypatch.setattr(ses.subprocess, "run", run)
        assert ses.dinle() == expected

    for exc, word in (
        (FileNotFoundError(), "termux-api"),
        (subprocess.TimeoutExpired("x", 1), "zaman aşımı"),
        (OSError("bozuk"), "Hata: bozuk"),
    ):

        def boom(*a, e=exc, **k):
            raise e

        monkeypatch.setattr(ses.subprocess, "run", boom)
        ok, msg = ses.dinle()
        assert not ok and word in msg


# --- sensör döngüsü ---
def test_sensor_daemon_logs_and_stops_on_ctrl_c(monkeypatch, capsys):
    from server.ai.core import sensor_daemon

    calls = iter([{"ts": "t1"}, RuntimeError("wifi yok")])

    def wifi():
        v = next(calls)
        if isinstance(v, Exception):
            raise v
        return v

    sleeps = []

    def sleep(sec):
        sleeps.append(sec)
        if len(sleeps) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(sensor_daemon, "log_wifi", wifi)
    monkeypatch.setattr(sensor_daemon, "log_location", lambda: {"ts": "t2"})
    monkeypatch.setattr(sensor_daemon.time, "sleep", sleep)
    sensor_daemon.run(interval=7)
    out = capsys.readouterr().out
    assert "[WiFi] t1" in out and "[Konum] t2" in out and "Hata: wifi yok" in out
    assert "Durduruldu" in out and sleeps == [7, 7]
