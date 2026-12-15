from server.ai.core.sensor_log import get_recent, log_event, log_location, log_wifi, stats

print("1. WiFi kaydı:")
print("  ", log_wifi())

print("\n2. Konum kaydı:")
print("  ", log_location())

print("\n3. Olay kaydı:")
print("  ", log_event("event", {"intent": "selam", "text": "merhaba"}))

print("\n4. İstatistikler:")
print("  ", stats())

print("\n5. Son 24 saat:")
for rec in get_recent(hours=24):
    print(f"   {rec['ts']} | {rec['type']} | {rec['data']}")
