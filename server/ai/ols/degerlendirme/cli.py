"""`boru-eval`: altın soru setiyle BÖRÜ'yü ölçer.

Çıkış kodu: 0 = tamam, 1 = gerileme veya doğruluk eşiğin altında, 2 = altın set okunamadı.
"""

import argparse
import json
import sys
from pathlib import Path

from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.ols.degerlendirme.history import (
    HISTORY_PATH,
    detect_regression,
    load_history,
    save_run,
)
from server.ai.ols.degerlendirme.runner import (
    GOLDEN_PATH,
    cases_from_feedback,
    format_report,
    load_golden,
    run_eval,
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="boru-eval", description="BÖRÜ otomatik değerlendirme")
    ap.add_argument("--golden", type=Path, default=GOLDEN_PATH, help="altın soru seti (JSON)")
    ap.add_argument("--history", type=Path, default=HISTORY_PATH, help="geçmiş dosyası (JSONL)")
    ap.add_argument("--no-history", action="store_true", help="sonucu geçmişe yazma")
    ap.add_argument("--min-dogruluk", type=float, default=0.0, help="0-1; altında hata kodu 1")
    ap.add_argument(
        "--geri-bildirimden-ekle",
        action="store_true",
        help="👍 almış hafıza cevaplarından yeni test üretip altın sete ekler",
    )
    args = ap.parse_args(argv)

    try:
        golden = load_golden(args.golden)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"Altın set okunamadı: {e}", file=sys.stderr)
        return 2

    if args.geri_bildirimden_ekle:
        new = cases_from_feedback(SqliteMemory(), golden)
        args.golden.write_text(json.dumps(golden, ensure_ascii=False, indent=2), "utf-8")
        print(f"{len(new)} yeni test eklendi.")

    report = run_eval(golden)
    history = load_history(args.history)
    regression = detect_regression(report, history[-1] if history else None)
    print(format_report(report, regression))
    if not args.no_history:
        save_run(report, args.history)

    bad = bool(regression and (regression["newly_failing"] or regression["slower"]))
    if report.accuracy < args.min_dogruluk:
        print(f"✗ Doğruluk eşiğin altında (%{args.min_dogruluk * 100:.0f}).")
        bad = True
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
