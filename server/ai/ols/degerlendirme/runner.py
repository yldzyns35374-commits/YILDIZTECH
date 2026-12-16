"""Altın soru setini yalıtılmış bir BÖRÜ ile çalıştırır.

Yalıtım: her test geçici bir hafıza + geçici karakter dosyasıyla yeni bir beyin kullanır;
gerçek hafızana dokunmaz, bulut/ağ kapalıdır (yerel mod, API anahtarı yok sayılır).
Böylece sonuçlar yalnızca kodun kalitesini ölçer ve her çalıştırmada karşılaştırılabilir.

Altın set biçimi (JSON):
{
  "memory": {"soru": "cevap", ...},            # her teste tohumlanan hafıza
  "cases": [
    {"id": "...", "category": "kural", "input": "5 + 3",
     "turns": ["önce gönderilecek mesajlar"],   # isteğe bağlı
     "equals": "..." | "contains": "..." | "regex": "..." | "not_contains": "...",
     "known_issue": "açıklama"}                 # isteğe bağlı: bilinen sorun, doğruluğu etkilemez
  ]
}
"""

import json
import os
import re
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from server.ai.boru.personality import Personality
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory

BASE_DIR = Path(__file__).resolve().parents[4]
GOLDEN_PATH = BASE_DIR / "database" / "eval" / "golden.json"
CHECKS = ("equals", "contains", "regex", "not_contains")


@dataclass
class CaseResult:
    id: str
    category: str
    input: str
    passed: bool
    got: str
    expected: str
    ms: float
    known_issue: str = ""


@dataclass
class Report:
    results: list[CaseResult] = field(default_factory=list)

    @property
    def counted(self) -> list[CaseResult]:
        return [r for r in self.results if not r.known_issue]

    @property
    def total(self) -> int:
        return len(self.counted)

    @property
    def passed(self) -> int:
        return sum(r.passed for r in self.counted)

    @property
    def accuracy(self) -> float:
        return self.passed / self.total if self.total else 1.0

    @property
    def failures(self) -> list[CaseResult]:
        return [r for r in self.counted if not r.passed]

    @property
    def known(self) -> list[CaseResult]:
        return [r for r in self.results if r.known_issue]

    @property
    def avg_ms(self) -> float:
        return sum(r.ms for r in self.results) / len(self.results) if self.results else 0.0

    @property
    def p95_ms(self) -> float:
        times = sorted(r.ms for r in self.results)
        return times[min(len(times) - 1, int(len(times) * 0.95))] if times else 0.0

    def by_category(self) -> dict[str, tuple[int, int]]:
        cats: dict[str, list[int]] = {}
        for r in self.counted:
            c = cats.setdefault(r.category, [0, 0])
            c[0] += r.passed
            c[1] += 1
        return {k: (v[0], v[1]) for k, v in cats.items()}


def load_golden(path: Path = GOLDEN_PATH) -> dict:
    data = json.loads(Path(path).read_text("utf-8"))
    ids = [c["id"] for c in data["cases"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Altın sette tekrarlanan test kimliği var.")
    for c in data["cases"]:
        if not any(k in c for k in CHECKS):
            raise ValueError(f"'{c['id']}' için beklenen sonuç tanımlı değil.")
    return data


def _check(case: dict, got: str) -> tuple[bool, str]:
    if "equals" in case:
        return got == case["equals"], f"= {case['equals']}"
    if "contains" in case:
        return case["contains"].lower() in got.lower(), f"içerir: {case['contains']}"
    if "regex" in case:
        return re.search(case["regex"], got) is not None, f"regex: {case['regex']}"
    return case["not_contains"].lower() not in got.lower(), f"içermez: {case['not_contains']}"


def run_eval(golden: dict, classifier="auto") -> Report:
    """Altın setteki tüm testleri çalıştırıp rapor döndürür."""
    clf = IntentClassifier.load() if classifier == "auto" else classifier
    seed = golden.get("memory", {})
    report = Report()
    saved_key = os.environ.pop("GROQ_API_KEY", None)  # bulut kesinlikle kapalı
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for i, case in enumerate(golden["cases"]):
                mem = SqliteMemory(Path(tmp) / f"m{i}.db")
                for q, a in seed.items():
                    mem.set(q, a)
                brain = BoruBrain(
                    mem,
                    classifier=clf,
                    mode="yerel",
                    personality=Personality(Path(tmp) / f"p{i}.json"),
                )
                for turn in case.get("turns", []):
                    brain.handle(turn)
                start = time.perf_counter()
                got = brain.handle(case["input"]).text
                ms = (time.perf_counter() - start) * 1000
                ok, expected = _check(case, got)
                report.results.append(
                    CaseResult(
                        case["id"],
                        case.get("category", "genel"),
                        case["input"],
                        ok,
                        got,
                        expected,
                        ms,
                        case.get("known_issue", ""),
                    )
                )
    finally:
        if saved_key is not None:
            os.environ["GROQ_API_KEY"] = saved_key
    return report


def cases_from_feedback(memory: SqliteMemory, golden: dict) -> list[dict]:
    """👍 almış hafıza cevaplarından yeni regresyon testleri üretir (mevcutları tekrarlamaz).

    Üretilen testin gerektirdiği hafıza kaydı altın setin `memory` bölümüne de eklenir.
    """
    import sqlite3
    from contextlib import closing

    existing_inputs = {c["input"] for c in golden["cases"]}
    existing_ids = {c["id"] for c in golden["cases"]}
    new_cases: list[dict] = []
    with closing(sqlite3.connect(memory.path)) as conn:
        rows = conn.execute(
            "SELECT DISTINCT f.user_input, f.memory_key, m.answer FROM feedback f "
            "JOIN memory m ON m.question = f.memory_key "
            "WHERE f.rating > 0 AND m.confidence >= 0.3 ORDER BY f.id"
        ).fetchall()
    for user_input, key, answer in rows:
        if user_input in existing_inputs:
            continue
        cid = f"geri-bildirim-{len(existing_ids) + len(new_cases) + 1}"
        golden.setdefault("memory", {})[key] = answer
        new_cases.append(
            {"id": cid, "category": "geri-bildirim", "input": user_input, "equals": answer}
        )
        existing_inputs.add(user_input)
    golden["cases"].extend(new_cases)
    return new_cases


def format_report(report: Report, regression: dict | None = None) -> str:
    lines = [
        f"BÖRÜ değerlendirme — {report.total} test",
        f"Doğruluk: {report.passed}/{report.total} (%{report.accuracy * 100:.1f})",
        f"Gecikme: ort. {report.avg_ms:.0f} ms, p95 {report.p95_ms:.0f} ms",
    ]
    cats = " · ".join(f"{k} {p}/{t}" for k, (p, t) in sorted(report.by_category().items()))
    if cats:
        lines.append(f"Kategoriler: {cats}")
    for r in report.failures:
        lines.append(f"✗ {r.id}: '{r.input}' → beklenen {r.expected}, alınan '{r.got[:80]}'")
    for r in report.known:
        durum = "ÇÖZÜLMÜŞ olabilir" if r.passed else "bilinen sorun"
        lines.append(f"~ {r.id} ({durum}): {r.known_issue}")
    if regression:
        if regression["newly_failing"]:
            lines.append(
                "⚠ GERİLEME: önceki çalıştırmada geçen testler başarısız: "
                + ", ".join(regression["newly_failing"])
            )
        if regression["slower"]:
            lines.append(
                f"⚠ Yavaşlama: ort. gecikme {regression['prev_ms']:.0f} → {regression['cur_ms']:.0f} ms"
            )
        if not regression["newly_failing"] and not regression["slower"]:
            lines.append("✓ Önceki çalıştırmaya göre gerileme yok.")
    return "\n".join(lines)
