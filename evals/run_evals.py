"""Analyzer eval: does the analysis prompt find the right patterns and error types?

    uv run python -m evals.run_evals                 # uses LLM_PROVIDER from .env
    uv run python -m evals.run_evals --limit 5       # quick, cheap sample
    LLM_PROVIDER=fake uv run python -m evals.run_evals

With the anthropic provider this makes real (cheap-model) calls: ~20 calls, well under $0.01.
"""

import argparse
import asyncio
import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from app.ai.llm import get_llm
from app.core.config import get_settings
from app.services.analysis import analyze_message
from app.services.curriculum import load_curriculum

DATASET = Path(__file__).parent / "datasets" / "analyzer.jsonl"


@dataclass
class Counts:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 1.0

    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 1.0


@dataclass
class Report:
    patterns: Counts = field(default_factory=Counts)
    errors: Counts = field(default_factory=Counts)
    correctness_hits: int = 0
    correctness_total: int = 0
    cost: Decimal = Decimal(0)
    failures: list[str] = field(default_factory=list)


def score(sets: tuple[set[str], set[str]], counts: Counts) -> bool:
    expected, got = sets
    counts.tp += len(expected & got)
    counts.fp += len(got - expected)
    counts.fn += len(expected - got)
    return expected == got


async def run(limit: int | None) -> Report:
    patterns, _ = load_curriculum()
    llm = get_llm()
    items = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line]
    items = items[:limit] if limit else items
    report = Report()

    results = await asyncio.gather(
        *(analyze_message(llm, patterns, "", item["text"]) for item in items)  # type: ignore[arg-type]
    )
    for item, result in zip(items, results, strict=True):
        out = result.data
        report.cost += result.usage.cost_usd
        got_patterns = {u.code: u.correct for u in out.patterns_used}
        ok_p = score((set(item["patterns"]), set(got_patterns)), report.patterns)
        ok_e = score((set(item["error_types"]), {e.type for e in out.errors}), report.errors)
        for code, correct in item["patterns"].items():
            if code in got_patterns:
                report.correctness_total += 1
                report.correctness_hits += got_patterns[code] == correct
        if not (ok_p and ok_e):
            report.failures.append(
                f"{item['id']}: patterns exp={item['patterns']} got={got_patterns} | "
                f"errors exp={item['error_types']} got={sorted({e.type for e in out.errors})}"
            )
    return report


def print_report(report: Report, n: int) -> None:
    acc = report.correctness_hits / report.correctness_total if report.correctness_total else 1.0
    rows = [
        ("pattern detection precision", report.patterns.precision()),
        ("pattern detection recall", report.patterns.recall()),
        ("correct/incorrect accuracy", acc),
        ("error type precision", report.errors.precision()),
        ("error type recall", report.errors.recall()),
    ]
    print(f"\nanalyzer eval · {n} items · provider={get_settings().llm_provider}")
    print("-" * 46)
    for name, value in rows:
        print(f"{name:32} {value:6.1%}")
    print("-" * 46)
    print(f"{'cost':32} ${report.cost}")
    if report.failures:
        print(f"\nmismatches ({len(report.failures)}):")
        for line in report.failures:
            print("  " + line)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    report = asyncio.run(run(args.limit))
    n = args.limit or sum(1 for line in DATASET.read_text(encoding="utf-8").splitlines() if line)
    print_report(report, n)


if __name__ == "__main__":
    main()
