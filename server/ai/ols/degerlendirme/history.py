"""Çalıştırma geçmişi (JSONL) ve gerileme tespiti."""

import json
import re
from datetime import datetime
from pathlib import Path

from server.ai.core import config
from server.ai.ols.degerlendirme.runner import BASE_DIR, Report

# None: veri klasöründeki eval/history.jsonl (testler bunu değiştirebilir)
HISTORY_PATH: Path | None = None
SLOWER_FACTOR = 2.0  # ortalama gecikme önceki çalıştırmanın 2 katını aşarsa uyar
SLOWER_MIN_MS = 50.0  # ve fark en az bu kadar olursa (gürültüyü ele)


def project_version() -> str:
    try:
        text = (BASE_DIR / "pyproject.toml").read_text("utf-8")
        return re.search(r'^version\s*=\s*"([^"]+)"', text, re.M).group(1)
    except (OSError, AttributeError):
        return "?"


def default_history_path() -> Path:
    return Path(HISTORY_PATH) if HISTORY_PATH else config.data_path("eval", "history.jsonl")


def load_history(path: Path | None = None) -> list[dict]:
    path = Path(path or default_history_path())
    if not path.exists():
        return []
    entries = []
    for line in path.read_text("utf-8").splitlines():
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue  # bozuk satır geçmişi çökertmesin
    return entries


def detect_regression(report: Report, previous: dict | None) -> dict | None:
    """Önceki çalıştırmayla karşılaştırır. Önceki yoksa None."""
    if not previous:
        return None
    prev_results = previous.get("results", {})
    newly = [r.id for r in report.counted if not r.passed and prev_results.get(r.id) == 1]
    prev_ms, cur_ms = previous.get("avg_ms", 0.0), report.avg_ms
    slower = prev_ms > 0 and cur_ms > prev_ms * SLOWER_FACTOR and cur_ms - prev_ms > SLOWER_MIN_MS
    return {"newly_failing": newly, "slower": slower, "prev_ms": prev_ms, "cur_ms": cur_ms}


def save_run(report: Report, path: Path | None = None) -> dict:
    entry = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "version": project_version(),
        "total": report.total,
        "passed": report.passed,
        "accuracy": round(report.accuracy, 4),
        "avg_ms": round(report.avg_ms, 1),
        "p95_ms": round(report.p95_ms, 1),
        "results": {r.id: int(r.passed) for r in report.counted},
    }
    path = Path(path or default_history_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
