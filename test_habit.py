from server.ai.core.habit import analyze, get_patterns, predict

print("1. Analiz:")
a = analyze()
print(f"  Toplam: {a['total']} kayıt")
print(f"  Saatler: {a['by_hour']}")
print(f"  Günler: {a['by_day']}")
print(f"  Türler: {a['by_type']}")

print("\n2. Örüntüler:")
for p in get_patterns():
    print(f"  - {p['text']}")

print("\n3. Tahmin:")
print("  ", predict())
