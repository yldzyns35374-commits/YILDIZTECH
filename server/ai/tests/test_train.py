from server.ai.training import train


def test_train_main_saves_model(tmp_path, monkeypatch, capsys):
    out = tmp_path / "model.json"
    monkeypatch.setattr(train, "MODEL_PATH", out)
    train.main()
    assert out.exists()
    assert "Eğitim doğruluğu" in capsys.readouterr().out
