from server.ai.core.matcher import normalize, similarity, find_best


def test_normalize():
    assert normalize("Merhaba Dünya!") == "merhaba dünya"


def test_similarity():
    assert similarity("adın ne", "adın ne") == 1.0


def test_find_best():
    mem = {"adın ne": "YILDIZTECH"}
    assert find_best("adın ne", mem) == "YILDIZTECH"
    assert find_best("ismin ne", mem) is None

