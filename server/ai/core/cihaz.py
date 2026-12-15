"""BÖRÜ - Cihaz kontrolü (Termux API ile).

Pil, wifi, konum, ses, fener, titreşim, bildirim gibi işlevler.
Termux:API uygulaması ve termux-api paketi gerekir.
"""

import json
import subprocess


def _run(cmd: list[str], timeout: int = 10) -> tuple[bool, str]:
    """Komutu çalıştırır. (başarılı, çıktı) döndürür."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.returncode != 0:
            return False, result.stderr.strip() or "Komut başarısız."
        return True, result.stdout.strip()
    except FileNotFoundError:
        return False, "Termux API kurulu değil. 'pkg install termux-api' dene."
    except subprocess.TimeoutExpired:
        return False, "Komut zaman aşımına uğradı."
    except Exception as e:
        return False, f"Hata: {e}"


def pil_durumu() -> str:
    ok, out = _run(["termux-battery-status"])
    if not ok:
        return f"Pil bilgisi alınamadı: {out}"
    try:
        d = json.loads(out)
        yuzde = d.get("percentage", "?")
        durum = d.get("status", "?")
        sicaklik = d.get("temperature", "?")
        saglik = d.get("health", "?")
        if durum == "CHARGING":
            durum_tr = "şarj oluyor ⚡"
        elif durum == "DISCHARGING":
            durum_tr = "deşarj oluyor"
        elif durum == "FULL":
            durum_tr = "tam dolu"
        elif durum == "NOT_CHARGING":
            durum_tr = "şarj olmuyor"
        else:
            durum_tr = durum
        return f"🔋 Pil: %{yuzde} | {durum_tr} | Sıcaklık: {sicaklik}°C | Sağlık: {saglik}"
    except json.JSONDecodeError:
        return f"Pil bilgisi ayrıştırılamadı: {out}"


def wifi_bilgisi() -> str:
    ok, out = _run(["termux-wifi-connectioninfo"])
    if not ok:
        return f"WiFi bilgisi alınamadı: {out}"
    try:
        d = json.loads(out)
        if not d:
            return "WiFi bağlantısı yok."
        ssid = d.get("ssid", "?")
        ip = d.get("ip", "?")
        link_speed = d.get("link_speed", "?")
        return f"📶 WiFi: {ssid} | IP: {ip} | Hız: {link_speed} Mbps"
    except json.JSONDecodeError:
        return f"WiFi bilgisi ayrıştırılamadı: {out}"


def konum() -> str:
    ok, out = _run(["termux-location", "-p", "network"], timeout=15)
    if not ok:
        return f"Konum alınamadı: {out}"
    try:
        d = json.loads(out)
        lat = d.get("latitude", "?")
        lon = d.get("longitude", "?")
        acc = d.get("accuracy", "?")
        return f"📍 Konum: {lat}, {lon} (hassasiyet: {acc}m)"
    except json.JSONDecodeError:
        return f"Konum ayrıştırılamadı: {out}"


def ses_ayarla(seviye: int) -> str:
    seviye = max(0, min(15, seviye))
    ok, out = _run(["termux-volume", "music", str(seviye)])
    if not ok:
        return f"Ses ayarlanamadı: {out}"
    return f"🔊 Ses {seviye}/15 seviyesine ayarlandı."


def fener(ac: bool) -> str:
    ok, out = _run(["termux-torch", "on" if ac else "off"])
    if not ok:
        return f"Fener {'açılamadı' if ac else 'kapatılamadı'}: {out}"
    return "🔦 Fener açıldı." if ac else "🔦 Fener kapatıldı."


def titresim(sure: int = 500) -> str:
    sure = max(100, min(3000, sure))
    ok, out = _run(["termux-vibrate", "-d", str(sure)])
    if not ok:
        return f"Titreşim verilemedi: {out}"
    return f"📳 {sure}ms titreşim verildi."


def bildirim(baslik: str, mesaj: str) -> str:
    ok, out = _run(["termux-notification", "--title", baslik, "--content", mesaj])
    if not ok:
        return f"Bildirim gönderilemedi: {out}"
    return "🔔 Bildirim gönderildi."
