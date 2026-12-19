import pytest

from server.ai.core import sensor_log


@pytest.fixture(autouse=True)
def sensor_file(tmp_path, monkeypatch):
    """Testler gerçek database/sensors.jsonl dosyasına yazmasın."""
    path = tmp_path / "sensors.jsonl"
    monkeypatch.setattr(sensor_log, "SENSOR_PATH", path)
    return path
