import math

from server.ai.core.neural import NeuralNet, softmax


def test_softmax_sums_to_one():
    p = softmax([1.0, 2.0, 3.0])
    assert math.isclose(sum(p), 1.0)
    assert p[2] > p[1] > p[0]


def test_softmax_stable_for_large_values():
    p = softmax([1000.0, 1001.0])
    assert math.isclose(sum(p), 1.0)


def test_learns_xor_like_mapping():
    # 3 özellik, 2 sınıf: (0,1) -> 0 ; (2) -> 1
    samples = [([0, 1], 0), ([0], 0), ([2], 1), ([1, 2], 1)]
    net = NeuralNet(3, 8, 2)
    history = net.train(samples, epochs=200)
    assert history[-1] < history[0]
    for active, target in samples:
        probs = net.predict_proba(active)
        assert probs.index(max(probs)) == target


def test_save_load_roundtrip(tmp_path):
    net = NeuralNet(4, 5, 3)
    net.train([([0], 0), ([1], 1), ([2], 2)], epochs=20)
    path = tmp_path / "net.json"
    net.save(path)

    import json

    loaded = NeuralNet.from_dict(json.loads(path.read_text()))
    assert loaded.predict_proba([1]) == net.predict_proba([1])
