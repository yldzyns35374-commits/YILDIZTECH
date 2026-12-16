"""BÖRÜ V6 - Sensör arka plan döngüsü.

Belirli aralıklarla Wi-Fi ve konum kaydeder.
Kullanım:
    python -m server.ai.core.sensor_daemon
Durdurmak için: Ctrl+C
"""

import time

from server.ai.core.sensor_log import log_location, log_wifi


def run(interval: int = 300) -> None:
    print(f"🐺 Sensör döngüsü başladı (her {interval} saniyede bir)")
    print("Durdurmak için: Ctrl+C\n")
    try:
        while True:
            try:
                wifi = log_wifi()
                print(f"[WiFi] {wifi['ts']} -> kaydedildi")
                loc = log_location()
                print(f"[Konum] {loc['ts']} -> kaydedildi")
            except Exception as e:
                print(f"⚠️ Hata: {e}")
            # Ctrl+C çoğunlukla bu beklemede gelir: dış try onu da yakalar
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n🛑 Durduruldu.")


if __name__ == "__main__":
    run()
