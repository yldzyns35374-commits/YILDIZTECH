import json

import pytest

from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.ols.degerlendirme import (
    cases_from_feedback,
    detect_regression,
    format_report,
    load_golden,
    load_history,
    run_eval,
    save_run,
)
from server.ai.ols.degerlendirme import cli as eval_cli
from server.ai.ols.degerlendirme.history import project_version
from server.ai.ols.degerlendirme.runner import GOLDEN_PATH, CaseResult, Report

SMALL = {
    "memory": {"başkent neresi": "Ankara"},
    "cases": [
        {"id": "a", "category": "kural", "input": "5 + 3", "equals": "5 + 3 = 8"},
        {"id": "b", "category": "hafiza", "input": "başkent neresi", "equals": "Ankara"},
        {"id": "c", "category": "kural", "input": "5 + 3", "equals": "YANLIŞ BEKLENTİ"},
        {"id": "d", "category": "kural", "input": "5 + 3", "contains": "8", "known_issue": "x"},
    ],
}


def test_real_golden_set_has_no_failures():
    """Gerçek altın set her zaman geçmeli: gerilemeye karşı koruma."""
    report = run_eval(load_golden(GOLDEN_PATH))
    assert report.failures == [], [f"{r.id}: {r.got}" for r in report.failures]
    assert report.total >= 25


def test_run_eval_scores_and_known_issues():
    r = run_eval(SMALL)
    assert (r.total, r.passed) == (3, 2)  # bilinen sorun sayılmaz
    assert [f.id for f in r.failures] == ["c"]
    assert [k.id for k in r.known] == ["d"] and r.known[0].passed
    assert r.by_category() == {"kural": (1, 2), "hafiza": (1, 1)}
    assert r.avg_ms >= 0 and r.p95_ms >= r.avg_ms * 0


def test_run_eval_is_isolated_from_cloud_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gizli")
    run_eval(SMALL)
    import os

    assert os.environ["GROQ_API_KEY"] == "gizli"  # geri yüklendi


def test_check_types():
    g = {
        "cases": [
            {"id": "1", "input": "5 + 3", "regex": r"= \d"},
            {"id": "2", "input": "5 + 3", "not_contains": "yanlış"},
            {"id": "3", "input": "5 + 3", "contains": "5 + 3 = 8"},
        ]
    }
    assert run_eval(g).accuracy == 1.0


def test_load_golden_validation(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"cases": [{"id": "x", "input": "a"}]}), "utf-8")
    with pytest.raises(ValueError, match="beklenen"):
        load_golden(p)
    p.write_text(json.dumps({"cases": [{"id": "x", "input": "a", "equals": "b"}] * 2}), "utf-8")
    with pytest.raises(ValueError, match="tekrar"):
        load_golden(p)


def make_report(**passed):
    return Report([CaseResult(k, "k", "i", v, "g", "e", 10.0) for k, v in passed.items()])


def test_regression_detection(tmp_path):
    hist = tmp_path / "h.jsonl"
    assert detect_regression(make_report(a=True), None) is None
    save_run(make_report(a=True, b=True), hist)
    prev = load_history(hist)[-1]
    reg = detect_regression(make_report(a=True, b=False, c=False), prev)
    assert reg["newly_failing"] == ["b"]  # c önceden yoktu -> gerileme değil
    assert not reg["slower"]
    ok = detect_regression(make_report(a=True, b=True), prev)
    assert ok["newly_failing"] == []


def test_slowdown_warning():
    slow = Report([CaseResult("a", "k", "i", True, "g", "e", 500.0)])
    reg = detect_regression(slow, {"results": {"a": 1}, "avg_ms": 10.0})
    assert reg["slower"]
    tiny = Report([CaseResult("a", "k", "i", True, "g", "e", 3.0)])
    assert not detect_regression(tiny, {"results": {"a": 1}, "avg_ms": 1.0})["slower"]


def test_history_survives_corrupt_lines(tmp_path):
    hist = tmp_path / "h.jsonl"
    save_run(make_report(a=True), hist)
    with hist.open("a", encoding="utf-8") as f:
        f.write("{bozuk\n")
    assert len(load_history(hist)) == 1
    assert load_history(tmp_path / "yok.jsonl") == []


def test_format_report_mentions_failures_and_regression():
    text = format_report(
        run_eval(SMALL),
        {"newly_failing": ["c"], "slower": False, "prev_ms": 1, "cur_ms": 1},
    )
    assert "2/3" in text and "✗ c" in text and "GERİLEME" in text and "ÇÖZÜLMÜŞ" in text


def test_cases_from_feedback(tmp_path):
    mem = SqliteMemory(tmp_path / "m.db")
    mem.set("başkent neresi", "Ankara")
    mem.set("renk ne", "mavi")
    mem.rate("başkent neresi", 1, "başkent neresi", "Ankara")
    mem.rate("renk ne", -1, "renk ne", "mavi")  # 👎: test üretilmez
    golden = {"memory": {}, "cases": []}
    new = cases_from_feedback(mem, golden)
    assert [c["input"] for c in new] == ["başkent neresi"]
    assert golden["memory"] == {"başkent neresi": "Ankara"}
    assert cases_from_feedback(mem, golden) == []  # tekrar eklemez
    assert run_eval(golden).accuracy == 1.0


def test_cli_exit_codes(tmp_path, capsys):
    g = tmp_path / "g.json"
    h = tmp_path / "h.jsonl"
    good = {"cases": [{"id": "a", "input": "5 + 3", "equals": "5 + 3 = 8"}]}
    g.write_text(json.dumps(good), "utf-8")
    assert eval_cli.main(["--golden", str(g), "--history", str(h)]) == 0
    assert len(load_history(h)) == 1
    bad = {"cases": [{"id": "a", "input": "5 + 3", "equals": "yanlış"}]}
    g.write_text(json.dumps(bad), "utf-8")
    assert eval_cli.main(["--golden", str(g), "--history", str(h)]) == 1  # gerileme
    assert "GERİLEME" in capsys.readouterr().out
    assert eval_cli.main(["--golden", str(g), "--no-history", "--min-dogruluk", "0.5"]) == 1
    assert eval_cli.main(["--golden", str(tmp_path / "yok.json")]) == 2


def test_project_version_reads_pyproject():
    assert project_version().count(".") == 2


def test_brain_degerlendir_command(tmp_path, monkeypatch):
    from server.ai.boru.personality import Personality
    from server.ai.core.boru_brain import BoruBrain
    from server.ai.core.intent import IntentClassifier
    from server.ai.ols.degerlendirme import history as hist_mod

    monkeypatch.setattr(hist_mod, "HISTORY_PATH", tmp_path / "h.jsonl")
    brain = BoruBrain(
        SqliteMemory(tmp_path / "b.db"),
        classifier=IntentClassifier.load(),
        personality=Personality(tmp_path / "p.json"),
    )
    out = brain.handle("değerlendir").text
    assert "Doğruluk:" in out and "değerlendirme" in out
    assert (tmp_path / "h.jsonl").exists()
