"""BÖRÜ - Pendik ve 'ne anladın' düzeltmesi.

diger sınıfına şehir/ilçe ve 'ne anladın' örnekleri ekler,
modeli yeniden eğitir, test eder.
"""

import json

from server.ai.core.intent import IntentClassifier, load_training_data

INTENTS_PATH = "server/ai/training/intents.json"

# diger'e eklenecek örnekler
DIGER_ADD = [
    # İstanbul ilçeleri
    "pendik", "kadıköy", "beşiktaş", "üsküdar", "maltepe",
    "kartal", "tuzla", "sultanbeyli", "sancaktepe", "çekmeköy",
    "ümraniye", "ataşehir", "beykoz", "şile", "adalar",
    "bakırköy", "bahçelievler", "bağcılar", "esenyurt", "beylikdüzü",
    "avcılar", "küçükçekmece", "büyükçekmece", "silivri", "çatalca",
    "arnavutköy", "başakşehir", "eyüpsultan", "gaziosmanpaşa", "sultangazi",
    "zeytinburnu", "fatih", "eminönü", "sarıyer", "şişli",
    "kağıthane", "beyoğlu", "güngören", "esenler", "bayrampaşa",
    # "ne anladın" soruları
    "ne anladın", "ne anladın beni", "ne anladın demek istedim",
    "ne anladın acaba", "ne anladın söyler misin",
    "ilk dediğimde ne anladın", "ilk söylediğimde ne anladın",
    "ne demek istedim", "ne kastettim", "ne söylemek istedim",
    "ne anladın bu sözden", "ne anladın bu cümleden",
    "ne anlam çıkardın", "ne anlamalıyım", "ne anladın bakalım",
]


def add_data():
    d = json.load(open(INTENTS_PATH, encoding="utf-8"))
    existing = set(d.get("diger", []))
    added = [ex for ex in DIGER_ADD if ex not in existing]
    d["diger"] = d.get("diger", []) + added
    json.dump(d, open(INTENTS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"✅ diger: +{len(added)} → {len(d['diger'])} örnek")


def train():
    data = load_training_data()
    print(f"🧠 Eğitim: {len(data)} sınıf, {sum(len(v) for v in data.values())} örnek")
    clf, hist = IntentClassifier.train(
        data,
        n_hidden=128,
        n_hidden2=64,
        epochs=100,
        lr=0.03,
        momentum=0.5,
        dropout=0.15,
        l2=1e-4,
    )
    clf.save()
    print(f"✅ Bitti: loss {hist[0]:.3f} → {hist[-1]:.3f}")


def test():
    m = IntentClassifier.load()
    tests = [
        ("pendik", "diger"),
        ("istanbul pendik", "diger"),
        ("ne anladın", "diger"),
        ("ilk pendik dediğimde ne anladın", "diger"),
        ("kadıköy", "diger"),
        ("beşiktaş", "diger"),
        ("ne demek istedim", "diger"),
    ]
    passed = 0
    print("\n📊 Test:")
    for t, expected in tests:
        intent, conf = m.predict(t)
        ok = intent == expected
        if ok:
            passed += 1
        mark = "✅" if ok else "❌"
        print(f"  {mark} {t!r:40} -> {intent:15} conf={conf:.4f}")
    print(f"\n🎯 {passed}/{len(tests)} test geçti")


if __name__ == "__main__":
    add_data()
    train()
    test()
