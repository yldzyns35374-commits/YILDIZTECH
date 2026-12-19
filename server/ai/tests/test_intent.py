import pytest

from server.ai.boru.router import classify, extract_city, respond
from server.ai.core.intent import (
    UNKNOWN,
    IntentClassifier,
    featurize,
    load_training_data,
)


@pytest.fixture(scope="module")
def clf():
    model, _ = IntentClassifier.train(load_training_data())
    return model


def test_featurize_empty():
    assert featurize("   !!! ") == set()


def test_featurize_turkish_prefix():
    assert "p:saat" in featurize("Saatı söyle")


def test_unknown_text_gives_unknown(clf):
    assert clf.predict("???") == (UNKNOWN, 0.0)


# Eğitimde OLMAYAN cümleler
@pytest.mark.parametrize(
    "text,expected",
    [
        ("saat kaç olmuş", "saat"),
        ("şimdi saati söylesene", "saat"),
        ("bugün ayın kaçında", "tarih"),
        ("konyada hava nasıl", "hava"),
        ("dışarı çok sıcak mı", "hava"),
        ("selamlar börü", "selam"),
        ("kimsin sen börü", "kimlik"),
        ("neler yapabiliyorsun", "yardim"),
        ("hafızanda kaç kayıt var", "hafiza_sayisi"),
        ("biraz önce ne konuştuk", "gecmis"),
        ("hadi çıkıyorum", "cikis"),
        ("python kodu yaz", UNKNOWN),
    ],
)
def test_generalizes_to_unseen_phrases(clf, text, expected):
    intent, _ = classify(clf, text)
    assert intent == expected


def test_adin_ne_is_identity(clf):
    # V5'ten beri "adın ne" BÖRÜ'nün kendini tanıtması (kimlik) olarak eğitiliyor
    assert classify(clf, "adın ne")[0] == "kimlik"


def test_classify_without_model():
    assert classify(None, "saat kaç") == (UNKNOWN, 0.0)


def test_extract_city():
    assert extract_city("ankara hava nasıl") == "ankara"
    assert extract_city("bugün hava nasıl") == "İstanbul"
    assert extract_city("izmir'de hava durumu") == "izmir'de"
    assert extract_city("dışarısı soğuk mu") == "İstanbul"


def test_respond_basic():
    assert respond("selam", "selam", 0, [])[1] is False
    assert respond("cikis", "çık", 0, []) == ("Görüşürüz! 🐺", True)
    assert "3 adet" in respond("hafiza_sayisi", "", 3, [])[0]
    assert respond("gecmis", "", 0, []) == ("Henüz konuşmadık.", False)
    assert respond(UNKNOWN, "", 0, []) is None


def test_saved_model_loads_and_predicts():
    model = IntentClassifier.load()
    assert model is not None
    assert model.predict("saat kaç")[0] == "saat"
