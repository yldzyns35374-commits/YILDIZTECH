import json

from server.ai.boru.learning import add_example, build_training_data, load_learned, retrain

BASE = {
    "saat": ["saat kaç", "saati söyle"],
    "tarih": ["tarih ne"],
    "diger": ["python nedir"],
}


def test_add_example_and_persist(tmp_path):
    path = tmp_path / "learned.json"
    assert add_example("kaçta şimdi", "saat", path, BASE) == "eklendi"
    assert load_learned(path) == {"saat": ["kaçta şimdi"]}


def test_add_example_duplicates_and_invalid(tmp_path):
    path = tmp_path / "learned.json"
    assert add_example("Saat Kaç", "saat", path, BASE) == "zaten_var"
    assert add_example("x y", "uzay", path, BASE) == "gecersiz_niyet"
    assert add_example("  ", "saat", path, BASE) == "bos"
    assert not path.exists()


def test_correction_moves_example_to_new_intent(tmp_path):
    path = tmp_path / "learned.json"
    add_example("kaçıncı gün", "saat", path, BASE)
    add_example("kaçıncı gün", "tarih", path, BASE)
    learned = load_learned(path)
    assert learned["saat"] == []
    assert learned["tarih"] == ["kaçıncı gün"]


def test_build_training_data_adds_memory_questions_as_diger():
    data = build_training_data(
        ["kurucun kim", "saat kaç", "kurucun kim"], base=BASE, learned={"saat": ["şimdi kaçta"]}
    )
    assert "şimdi kaçta" in data["saat"]
    assert data["diger"].count("kurucun kim") == 1
    assert "saat kaç" not in data["diger"]  # başka niyette zaten var


def test_retrain_saves_model(tmp_path):
    model_path = tmp_path / "m.json"
    clf, stats = retrain(["kurucun kim"], model_path, base=BASE, learned={})
    assert model_path.exists()
    assert json.loads(model_path.read_text())["labels"] == ["diger", "saat", "tarih"]
    assert stats["accuracy"] == 1.0
    assert clf.predict("saat kaç")[0] == "saat"
