#!/usr/bin/env python3
"""Coverage floors CI enforces, read from coverage.py's JSON report.

Two floors, which one `pytest --cov-fail-under` cannot express:

- risk_engine/ branch coverage >= 90%: the engine is the gate between the
  model's proposals and the broker, so every branch of a check should run.
- whole-codebase line coverage >= 70% (risk_engine, ledger, scripts; the
  sources in pyproject.toml's [tool.coverage.run]).

    pytest --cov --cov-report=json:coverage.json
    python3 scripts/coverage_floor.py coverage.json

Exit codes: 0 both floors hold · 1 a floor is missed · 2 the report is
missing or unreadable, or measures no risk_engine branches (a report that
measured nothing must not pass for one that measured enough).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ENGINE_PREFIX = "risk_engine/"
ENGINE_BRANCH_FLOOR = 90.0
TOTAL_LINE_FLOOR = 70.0


class ReportError(Exception):
    """The coverage report cannot be read as a coverage.py JSON report."""


@dataclass(frozen=True)
class Ratio:
    covered: int
    total: int

    @property
    def percent(self) -> float:
        return 100.0 * self.covered / self.total


def measure(report: dict) -> tuple[Ratio, Ratio]:
    """(risk_engine branch coverage, whole-codebase line coverage)."""
    try:
        files = report["files"]
        totals = report["totals"]
        lines = Ratio(totals["covered_lines"], totals["num_statements"])
        covered = total = 0
        for path, entry in files.items():
            if Path(path).as_posix().startswith(ENGINE_PREFIX):
                covered += entry["summary"]["covered_branches"]
                total += entry["summary"]["num_branches"]
    except (KeyError, TypeError, AttributeError) as missing:
        raise ReportError(
            f"not a coverage.py JSON report with branch data: {missing!r}"
        ) from missing
    if total == 0:
        raise ReportError(f"the report measures no branches under {ENGINE_PREFIX}")
    if lines.total == 0:
        raise ReportError("the report measures no statements")
    return Ratio(covered, total), lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="coverage.py JSON report")
    args = parser.parse_args(argv)
    try:
        engine, lines = measure(json.loads(args.report.read_text(encoding="utf-8")))
    except (OSError, ValueError, ReportError) as bad:
        print(f"coverage_floor: {bad}", file=sys.stderr)
        return 2
    checks = [
        ("risk_engine branch", engine, ENGINE_BRANCH_FLOOR),
        ("whole-codebase line", lines, TOTAL_LINE_FLOOR),
    ]
    missed = False
    for name, ratio, floor in checks:
        held = ratio.percent >= floor
        missed |= not held
        verdict = "ok" if held else "BELOW FLOOR"
        print(
            f"{name} coverage {ratio.covered}/{ratio.total} = {ratio.percent:.1f}% (floor {floor:.0f}%) {verdict}"
        )
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
