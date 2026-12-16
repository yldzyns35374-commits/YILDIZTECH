"""BÖRÜ V3 - Niyet sınıflandırıcı: metni özelliklere çevirir, sinir ağıyla etiketler."""

import json
import math
import random
from pathlib import Path

from server.ai.core import config
from server.ai.core.matcher import normalize
from server.ai.core.neural import NeuralNet

BASE_DIR = config.BASE_DIR
# Projeyle gelen hazır model (boru-train bunu üretir)
MODEL_PATH = config.BUNDLED_DATA_DIR / "model" / "intent_model.json"


def user_model_path() -> Path:
    """'yeniden eğit' ile kullanıcının eğittiği model (veri klasöründe)."""
    return config.data_path("model", "intent_model.json")


DATA_PATH = BASE_DIR / "server" / "ai" / "training" / "intents.json"

UNKNOWN = "diger"


def featurize(text: str) -> set[str]:
    """Karakter 3-gramları + 4 harflik kelime önekleri (Türkçe ek dostu)."""
    norm = normalize(text)
    if not norm:
        return set()
    padded = f" {norm} "
    feats = {"c:" + padded[i : i + 3] for i in range(len(padded) - 2)}
    feats |= {"p:" + w[:4] for w in norm.split()}
    return feats


class IntentClassifier:
    def __init__(self, vocab: list[str], labels: list[str], net: NeuralNet):
        self.vocab = vocab
        self.index = {f: i for i, f in enumerate(vocab)}
        self.labels = labels
        self.net = net

    def _active(self, text: str) -> list[int]:
        return sorted(self.index[f] for f in featurize(text) if f in self.index)

    def predict(self, text: str) -> tuple[str, float]:
        active = self._active(text)
        if not active:
            return UNKNOWN, 0.0
        probs = self.net.predict_proba(active)
        best = max(range(len(probs)), key=probs.__getitem__)
        return self.labels[best], probs[best]

    @classmethod
    def train(
        cls,
        data: dict[str, list[str]],
        n_hidden: int = 24,
        epochs: int = 150,
        val_data: dict[str, list[str]] | None = None,
        patience: int = 15,
        dropout: float = 0.0,
        l2: float = 0.0,
        lr: float = 0.4,
        momentum: float = 0.0,
        n_hidden2: int = 0,
    ) -> tuple["IntentClassifier", list[float]]:
        labels = sorted(data)
        vocab = sorted({f for ex in data.values() for t in ex for f in featurize(t)})
        index = {f: i for i, f in enumerate(vocab)}

        samples = [
            (sorted(index[f] for f in featurize(t)), labels.index(label))
            for label, examples in data.items()
            for t in examples
        ]

        net = NeuralNet(
            len(vocab), n_hidden, len(labels), dropout=dropout, l2=l2, n_hidden2=n_hidden2
        )

        val_samples = []
        if val_data:
            val_samples = [
                (sorted(index[f] for f in featurize(t) if f in index), labels.index(label))
                for label, examples in val_data.items()
                if label in labels
                for t in examples
            ]

        if not val_samples:
            history = net.train(samples, epochs=epochs, lr=lr, momentum=momentum)
            return cls(vocab, labels, net), history

        rng = random.Random(7)
        history = []
        best_loss = float("inf")
        best_weights = None
        wait = 0

        for _ in range(epochs):
            rng.shuffle(samples)
            total = sum(net._train_step(a, t, lr, momentum=momentum, rng=rng) for a, t in samples)
            history.append(total / max(len(samples), 1))

            v_loss = 0.0
            for a, t in val_samples:
                p = net.predict_proba(a)
                v_loss += -math.log(max(p[t], 1e-12))
            v_loss /= max(len(val_samples), 1)

            if v_loss < best_loss - 1e-6:
                best_loss = v_loss
                best_weights = net.to_dict()
                wait = 0
            else:
                wait += 1
                if wait >= patience:
                    break

        if best_weights is not None:
            net = NeuralNet.from_dict(best_weights)

        return cls(vocab, labels, net), history

    def save(self, path: Path | None = None) -> None:
        path = Path(path) if path is not None else user_model_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "vocab": self.vocab,
            "labels": self.labels,
            "net": self.net.to_dict(),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)

    @classmethod
    def load(cls, path: Path | None = None) -> "IntentClassifier | None":
        if path is None:
            # Önce kullanıcının eğittiği model, yoksa projeyle gelen
            user = user_model_path()
            path = user if user.exists() else MODEL_PATH
        try:
            with open(path, encoding="utf-8") as f:
                p = json.load(f)
            return cls(p["vocab"], p["labels"], NeuralNet.from_dict(p["net"]))
        except (OSError, KeyError, json.JSONDecodeError):
            return None


def load_training_data(path: Path = DATA_PATH) -> dict[str, list[str]]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)
