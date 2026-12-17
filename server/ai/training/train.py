"""BÖRÜ V3 eğitim betiği.

Çalıştırma (proje kökünden):
    python -m server.ai.training.train
"""

import random
import time

from server.ai.core.intent import (
    MODEL_PATH,
    IntentClassifier,
    load_training_data,
)


def split_data(data, ratio=0.8, seed=42):
    """Sınıf başına %ratio eğitim, geri kalan validation."""
    rng = random.Random(seed)
    train, val = {}, {}
    for label, examples in data.items():
        ex = list(examples)
        rng.shuffle(ex)
        n = max(1, int(len(ex) * ratio))
        train[label] = ex[:n]
        val[label] = ex[n:] if len(ex) > n else ex[:1]
    return train, val


def evaluate(clf, data):
    correct = sum(clf.predict(t)[0] == label for label, ex in data.items() for t in ex)
    total = sum(len(v) for v in data.values())
    return correct, total


def main() -> None:
    data = load_training_data()
    total = sum(len(v) for v in data.values())
    print(f"Eğitim verisi: {len(data)} niyet, {total} örnek")

    train_data, val_data = split_data(data, ratio=0.8)
    tr_total = sum(len(v) for v in train_data.values())
    va_total = sum(len(v) for v in val_data.values())
    print(f"  train: {tr_total}  val: {va_total}")

    start = time.time()
    clf, history = IntentClassifier.train(
        train_data,
        epochs=300,
        lr=0.05,
        momentum=0.5,
        dropout=0.1,
        l2=1e-4,
        val_data=val_data,
        patience=30,
    )
    elapsed = time.time() - start
    print(f"Kayıp: {history[0]:.3f} -> {history[-1]:.3f}  ({elapsed:.1f} sn)")

    tr_c, tr_t = evaluate(clf, train_data)
    va_c, va_t = evaluate(clf, val_data)
    print(f"Eğitim doğruluğu: {tr_c}/{tr_t} (%{tr_c / tr_t * 100:.1f})")
    print(f"Doğrulama doğruluğu: {va_c}/{va_t} (%{va_c / va_t * 100:.1f})")

    clf.save(MODEL_PATH)
    print(f"Model kaydedildi: {MODEL_PATH}")


if __name__ == "__main__":
    main()
