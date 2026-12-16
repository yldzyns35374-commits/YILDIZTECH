"""BÖRÜ V3 - Öğrenme: kullanıcı düzeltmelerinden ve hafızadan modeli yeniden eğitir."""

import json
from pathlib import Path

from server.ai.core import config
from server.ai.core.intent import (
    UNKNOWN,
    IntentClassifier,
    load_training_data,
)
from server.ai.core.matcher import normalize


def learned_path() -> Path:
    return config.data_path("model", "learned.json")


def load_learned(path: Path | None = None) -> dict[str, list[str]]:
    path = path if path is not None else learned_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def known_intents(base: dict[str, list[str]] | None = None) -> list[str]:
    return sorted((base or load_training_data()).keys())


def add_example(
    text: str,
    intent: str,
    path: Path | None = None,
    base: dict[str, list[str]] | None = None,
) -> str:
    """Düzeltmeyi kaydeder. Dönüş: 'eklendi' | 'zaten_var' | 'gecersiz_niyet' | 'bos'."""
    base = base if base is not None else load_training_data()
    intent = normalize(intent).replace(" ", "_")
    if intent not in base:
        return "gecersiz_niyet"
    if not normalize(text):
        return "bos"

    learned = load_learned(path)
    existing = {normalize(t) for ex in (*base.values(), *learned.values()) for t in ex}
    if normalize(text) in existing:
        # Başka bir niyette kayıtlıysa taşı, aynı niyetteyse dokunma
        if normalize(text) in {normalize(t) for t in learned.get(intent, [])}:
            return "zaten_var"
        if normalize(text) in {normalize(t) for t in base[intent]}:
            return "zaten_var"

    # Yanlış niyetteki öğrenilmiş kopyayı kaldır
    for label in list(learned):
        learned[label] = [t for t in learned[label] if normalize(t) != normalize(text)]
    learned.setdefault(intent, []).append(text.strip())

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(learned, f, ensure_ascii=False, indent=2)
    return "eklendi"


def build_training_data(
    memory_questions: list[str],
    base: dict[str, list[str]] | None = None,
    learned: dict[str, list[str]] | None = None,
) -> dict[str, list[str]]:
    """Temel veri + öğrenilenler + hafıza soruları ('diger' olarak)."""
    base = base if base is not None else load_training_data()
    learned = learned if learned is not None else load_learned()

    data = {label: list(ex) for label, ex in base.items()}
    for label, ex in learned.items():
        if label in data:
            data[label].extend(ex)

    taken = {normalize(t) for ex in data.values() for t in ex}
    for q in memory_questions:
        if normalize(q) and normalize(q) not in taken:
            data[UNKNOWN].append(q)
            taken.add(normalize(q))
    return data


def retrain(
    memory_questions: list[str],
    model_path: Path | None = None,
    **kwargs,
) -> tuple[IntentClassifier, dict]:
    data = build_training_data(memory_questions, **kwargs)
    clf, history = IntentClassifier.train(data)
    if model_path is None:
        clf.save()
    else:
        clf.save(model_path)
    total = sum(len(v) for v in data.values())
    correct = sum(clf.predict(t)[0] == label for label, ex in data.items() for t in ex)
    stats = {
        "examples": total,
        "learned": sum(len(v) for v in (kwargs.get("learned") or load_learned()).values()),
        "accuracy": correct / total,
        "loss": history[-1],
    }
    return clf, stats
