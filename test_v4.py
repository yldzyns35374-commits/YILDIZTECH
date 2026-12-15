from server.ai.core.intent import IntentClassifier

m = IntentClassifier.load()
print("Etiket sayısı:", len(m.labels))
print("Gizli katman 1:", m.net.n_hidden)
print("Gizli katman 2:", m.net.n_hidden2)
tests = [
    ("merhaba", "selam"), ("sen kimsin", "kimlik"),
    ("araba çalıştır", "arac_calistir"), ("motoru kapat", "arac_durdur"),
    ("ilerle", "arac_hizlan"), ("yavaşla", "arac_fren"),
    ("sağa dön", "arac_don"), ("hız kaç", "arac_durum"),
    ("pil ne kadar", "cihaz_pil"), ("wifi bilgisi", "cihaz_wifi"),
    ("neredeyim", "cihaz_konum"), ("sesi aç", "cihaz_ses"),
    ("feneri aç", "cihaz_fener"), ("titresim ver", "cihaz_titresim"),
    ("bildirim gönder", "cihaz_bildirim"), ("şiir yaz", "diger"),
]
passed = 0
for t, expected in tests:
    intent, conf = m.predict(t)
    ok = intent == expected and conf >= 0.92
    if ok:
        passed += 1
    mark = "✅" if ok else ("⚠️" if intent == expected else "❌")
    print(f"{mark} {t!r:22} -> {intent:18} conf={conf:.4f}")
print(f"\n🎯 {passed}/{len(tests)} test geçti")
