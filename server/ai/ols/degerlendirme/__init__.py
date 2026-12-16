"""OLS-4: otomatik test ve değerlendirme (altın soru seti, rapor, gerileme uyarısı)."""

from server.ai.ols.degerlendirme.history import detect_regression, load_history, save_run
from server.ai.ols.degerlendirme.runner import (
    CaseResult,
    Report,
    cases_from_feedback,
    format_report,
    load_golden,
    run_eval,
)

__all__ = [
    "CaseResult",
    "Report",
    "cases_from_feedback",
    "detect_regression",
    "format_report",
    "load_golden",
    "load_history",
    "run_eval",
    "save_run",
]
