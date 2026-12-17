"""BÖRÜ V4 - Tek komutla model güçlendirme.

NeuralNet'i 2 gizli katmanlı hale getirir, yeni hiperparametrelerle
yeniden eğitir ve test eder.

Kullanım:
    python -m server.ai.training.upgrade_model
"""

import shutil
from pathlib import Path

NEURAL_PATH = Path("server/ai/core/neural.py")
NEURAL_BACKUP = Path("server/ai/core/neural.py.bak_v4")

NEW_NEURAL_CODE = '''"""BÖRÜ V4 - Sıfırdan yazılmış küçük sinir ağı (saf Python, bağımlılık yok).

Mimari: seyrek giriş -> gizli katman 1 (tanh) -> gizli katman 2 (tanh) -> softmax.
V4 güçlendirmeleri: 2 gizli katman, dropout, momentum, L2.
"""

import json
import math
import random
from pathlib import Path


def softmax(z: list[float]) -> list[float]:
    m = max(z)
    exps = [math.exp(v - m) for v in z]
    total = sum(exps)
    return [e / total for e in exps]


class NeuralNet:
    def __init__(
        self,
        n_inputs: int,
        n_hidden: int,
        n_outputs: int,
        seed: int = 42,
        dropout: float = 0.0,
        l2: float = 0.0,
        n_hidden2: int = 0,
    ):
        self.n_inputs = n_inputs
        self.n_hidden = n_hidden
        self.n_outputs = n_outputs
        self.dropout = dropout
        self.l2 = l2
        self.n_hidden2 = n_hidden2

        rng = random.Random(seed)
        scale1 = 1.0 / math.sqrt(max(n_inputs, 1))
        scale2 = 1.0 / math.sqrt(n_hidden)
        scale3 = 1.0 / math.sqrt(max(n_hidden2, 1)) if n_hidden2 else 1.0

        self.W1 = [
            [rng.uniform(-1, 1) * scale1 * 3 for _ in range(n_hidden)]
            for _ in range(n_inputs)
        ]
        self.b1 = [0.0] * n_hidden

        if n_hidden2:
            self.W2 = [
                [rng.uniform(-1, 1) * scale2 for _ in range(n_hidden2)]
                for _ in range(n_hidden)
            ]
            self.b2 = [0.0] * n_hidden2
            self.W3 = [
                [rng.uniform(-1, 1) * scale3 for _ in range(n_hidden2)]
                for _ in range(n_outputs)
            ]
            self.b3 = [0.0] * n_outputs
        else:
            self.W2 = [
                [rng.uniform(-1, 1) * scale2 for _ in range(n_hidden)]
                for _ in range(n_outputs)
            ]
            self.b2 = [0.0] * n_outputs
            self.W3 = []
            self.b3 = []

        # Momentum tamponları
        self.vW1 = [[0.0] * n_hidden for _ in range(n_inputs)]
        self.vb1 = [0.0] * n_hidden
        if n_hidden2:
            self.vW2 = [[0.0] * n_hidden2 for _ in range(n_hidden)]
            self.vb2 = [0.0] * n_hidden2
            self.vW3 = [[0.0] * n_hidden2 for _ in range(n_outputs)]
            self.vb3 = [0.0] * n_outputs
        else:
            self.vW2 = [[0.0] * n_hidden for _ in range(n_outputs)]
            self.vb2 = [0.0] * n_outputs
            self.vW3 = []
            self.vb3 = []

    def _forward(self, active, training=False, rng=None):
        h1 = list(self.b1)
        if active:
            val = 1.0 / math.sqrt(len(active))
            for i in active:
                row = self.W1[i]
                for j in range(self.n_hidden):
                    h1[j] += row[j] * val
        h1 = [math.tanh(v) for v in h1]
        if training and self.dropout > 0.0 and rng is not None:
            scale = 1.0 / (1.0 - self.dropout)
            h1 = [hv * scale if rng.random() >= self.dropout else 0.0 for hv in h1]

        if self.n_hidden2:
            h2 = list(self.b2)
            for i in range(self.n_hidden):
                row = self.W2[i]
                for j in range(self.n_hidden2):
                    h2[j] += row[j] * h1[i]
            h2 = [math.tanh(v) for v in h2]
            if training and self.dropout > 0.0 and rng is not None:
                scale = 1.0 / (1.0 - self.dropout)
                h2 = [hv * scale if rng.random() >= self.dropout else 0.0 for hv in h2]
            z = [
                self.b3[k] + sum(w * hv for w, hv in zip(self.W3[k], h2, strict=True))
                for k in range(self.n_outputs)
            ]
            return (h1, h2), softmax(z)
        else:
            z = [
                self.b2[k] + sum(w * hv for w, hv in zip(self.W2[k], h1, strict=True))
                for k in range(self.n_outputs)
            ]
            return h1, softmax(z)

    def predict_proba(self, active):
        return self._forward(active, training=False)[1]

    def _train_step(self, active, target, lr, momentum=0.0, rng=None):
        h, p = self._forward(active, training=True, rng=rng)
        loss = -math.log(max(p[target], 1e-12))
        dz = list(p)
        dz[target] -= 1.0

        if self.n_hidden2:
            h1, h2 = h
            dh2 = [0.0] * self.n_hidden2
            for k in range(self.n_outputs):
                row = self.W3[k]
                for j in range(self.n_hidden2):
                    dh2[j] += row[j] * dz[k]
                    grad = dz[k] * h2[j] + self.l2 * row[j]
                    if momentum > 0.0:
                        self.vW3[k][j] = momentum * self.vW3[k][j] - lr * grad
                        row[j] += self.vW3[k][j]
                    else:
                        row[j] -= lr * grad
                grad_b = dz[k]
                if momentum > 0.0:
                    self.vb3[k] = momentum * self.vb3[k] - lr * grad_b
                    self.b3[k] += self.vb3[k]
                else:
                    self.b3[k] -= lr * grad_b
            dpre2 = [dh2[j] * (1.0 - h2[j] * h2[j]) for j in range(self.n_hidden2)]
            dh1 = [0.0] * self.n_hidden
            for i in range(self.n_hidden):
                row = self.W2[i]
                for j in range(self.n_hidden2):
                    dh1[i] += row[j] * dpre2[j]
                    grad = dpre2[j] * h1[i] + self.l2 * row[j]
                    if momentum > 0.0:
                        self.vW2[i][j] = momentum * self.vW2[i][j] - lr * grad
                        row[j] += self.vW2[i][j]
                    else:
                        row[j] -= lr * grad
                grad_b = dpre2[i]
                if momentum > 0.0:
                    self.vb2[i] = momentum * self.vb2[i] - lr * grad_b
                    self.b2[i] += self.vb2[i]
                else:
                    self.b2[i] -= lr * grad_b
            dpre1 = [dh1[j] * (1.0 - h1[j] * h1[j]) for j in range(self.n_hidden)]
        else:
            h1 = h
            dh1 = [0.0] * self.n_hidden
            for k in range(self.n_outputs):
                row = self.W2[k]
                for j in range(self.n_hidden):
                    dh1[j] += row[j] * dz[k]
                    grad = dz[k] * h1[j] + self.l2 * row[j]
                    if momentum > 0.0:
                        self.vW2[k][j] = momentum * self.vW2[k][j] - lr * grad
                        row[j] += self.vW2[k][j]
                    else:
                        row[j] -= lr * grad
                grad_b = dz[k]
                if momentum > 0.0:
                    self.vb2[k] = momentum * self.vb2[k] - lr * grad_b
                    self.b2[k] += self.vb2[k]
                else:
                    self.b2[k] -= lr * grad_b
            dpre1 = [dh1[j] * (1.0 - h1[j] * h1[j]) for j in range(self.n_hidden)]

        if active:
            val = 1.0 / math.sqrt(len(active))
            for i in active:
                row = self.W1[i]
                for j in range(self.n_hidden):
                    grad = dpre1[j] * val + self.l2 * row[j]
                    if momentum > 0.0:
                        self.vW1[i][j] = momentum * self.vW1[i][j] - lr * grad
                        row[j] += self.vW1[i][j]
                    else:
                        row[j] -= lr * grad
        for j in range(self.n_hidden):
            grad_b = dpre1[j]
            if momentum > 0.0:
                self.vb1[j] = momentum * self.vb1[j] - lr * grad_b
                self.b1[j] += self.vb1[j]
            else:
                self.b1[j] -= lr * grad_b

        return loss

    def train(self, samples, epochs=150, lr=0.4, momentum=0.0, seed=7):
        rng = random.Random(seed)
        history = []
        data = list(samples)
        for _ in range(epochs):
            rng.shuffle(data)
            total = sum(self._train_step(a, t, lr, momentum=momentum, rng=rng) for a, t in data)
            history.append(total / max(len(data), 1))
        return history

    def to_dict(self):
        d = {
            "n_inputs": self.n_inputs,
            "n_hidden": self.n_hidden,
            "n_outputs": self.n_outputs,
            "n_hidden2": self.n_hidden2,
            "W1": self.W1,
            "b1": self.b1,
            "W2": self.W2,
            "b2": self.b2,
        }
        if self.n_hidden2:
            d["W3"] = self.W3
            d["b3"] = self.b3
        return d

    @classmethod
    def from_dict(cls, d):
        n_hidden2 = d.get("n_hidden2", 0)
        net = cls(d["n_inputs"], d["n_hidden"], d["n_outputs"], n_hidden2=n_hidden2)
        net.W1, net.b1, net.W2, net.b2 = d["W1"], d["b1"], d["W2"], d["b2"]
        if n_hidden2:
            net.W3, net.b3 = d["W3"], d["b3"]
        return net

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f)
'''


def update_neural():
    """neural.py'yi V4 sürümüyle değiştirir."""
    if not NEURAL_PATH.exists():
        print("❌ neural.py bulunamadı!")
        return False
    shutil.copy(NEURAL_PATH, NEURAL_BACKUP)
    print(f"✅ Yedek alındı: {NEURAL_BACKUP}")
    NEURAL_PATH.write_text(NEW_NEURAL_CODE, encoding="utf-8")
    print("✅ neural.py güncellendi (V4: 2 gizli katman desteği)")
    return True


def train():
    """Modeli yeni hiperparametrelerle eğitir."""
    from server.ai.core.intent import IntentClassifier, load_training_data

    data = load_training_data()
    print(f"\n🧠 Eğitim başlıyor: {len(data)} sınıf, {sum(len(v) for v in data.values())} örnek")
    print("   n_hidden=48, n_hidden2=24, epochs=300, lr=0.03")
    clf, hist = IntentClassifier.train(
        data,
        n_hidden=48,
        epochs=300,
        lr=0.03,
        momentum=0.5,
        dropout=0.1,
        l2=1e-4,
    )
    clf.save()
    print(f"✅ Eğitim tamamlandı: loss {hist[0]:.3f} → {hist[-1]:.3f}")


def test():
    """Kapsamlı test."""
    from server.ai.core.intent import IntentClassifier

    m = IntentClassifier.load()
    tests = [
        ("merhaba", "selam"),
        ("selamlar", "selam"),
        ("günaydın", "selam"),
        ("sen kimsin", "kimlik"),
        ("adın ne", "kimlik"),
        ("çık", "cikis"),
        ("görüşürüz", "cikis"),
        ("saat kaç", "saat"),
        ("bugün hangi gün", "tarih"),
        ("hava nasıl", "hava"),
        ("yardım", "yardim"),
        ("hafıza sayısı", "hafiza_sayisi"),
        ("ne konuştuk", "gecmis"),
        ("araba çalıştır", "arac_calistir"),
        ("motoru kapat", "arac_durdur"),
        ("ilerle", "arac_hizlan"),
        ("yavaşla", "arac_fren"),
        ("sağa dön", "arac_don"),
        ("hız kaç", "arac_durum"),
        ("pil ne kadar", "cihaz_pil"),
        ("wifi bilgisi", "cihaz_wifi"),
        ("neredeyim", "cihaz_konum"),
        ("sesi aç", "cihaz_ses"),
        ("feneri aç", "cihaz_fener"),
        ("titreşim ver", "cihaz_titresim"),
        ("bildirim gönder", "cihaz_bildirim"),
        ("şiir yaz", "diger"),
    ]
    passed = 0
    print("\n📊 Test sonuçları:")
    for t, expected in tests:
        intent, conf = m.predict(t)
        ok = intent == expected and conf >= 0.92
        if ok:
            passed += 1
        mark = "✅" if ok else ("⚠️" if intent == expected else "❌")
        print(f"  {mark} {t!r:25} -> {intent:18} conf={conf:.4f}")
    print(f"\n🎯 {passed}/{len(tests)} test geçti")
    return passed, len(tests)


def main():
    print("🐺 BÖRÜ V4 - Model Güçlendirme")
    print("=" * 50)
    print("\n1️⃣ neural.py güncelleniyor...")
    if not update_neural():
        return
    print("\n2️⃣ Eğitim başlıyor...")
    train()
    print("\n3️⃣ Test ediliyor...")
    test()
    print("\n✅ Tüm işlemler tamamlandı!")


if __name__ == "__main__":
    main()
