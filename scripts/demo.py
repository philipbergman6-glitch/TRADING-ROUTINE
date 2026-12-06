#!/usr/bin/env python3
"""make demo: five recorded LLM proposals, replayed offline through the real gates.

The LLM proposes; deterministic Python disposes. Each scene is a replay case
(replay/cases/, scripts/replay.py): a proposal the model really made, the gates
it went through, and the ruling each gave on the day. The receipts show
today's code giving the same rulings. The footer counts every refusal of the
model's own proposals from the run records in state/events.jsonl.

Offline: no network, no credentials, no git. Exits 1 when any replay no
longer gives its recorded ruling or no longer names its recorded rule.

    python3 scripts/demo.py [--cases DIR] [--events FILE] [--color auto|always|never]
"""

from __future__ import annotations

import sys

if sys.version_info < (3, 11):  # before the imports below fail on newer syntax
    sys.exit(f"make demo needs Python 3.11+, this is {sys.version.split()[0]}")

import argparse  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.replay import (  # noqa: E402
    CASES_DIR,
    EVENTS_FILE,
    REFUSED,
    CaseResult,
    load_case,
    read_runs,
    replay_case,
)
from scripts.run_record import MONITOR  # noqa: E402

# Replay case ids of the five scenes decided in #246, in story order.
DEMO_CASES = (
    "2026-09-25-rulebook-edit-without-bump",
    "2026-10-29-lly-stop-distance",
    "2026-11-27-so-max-positions",
    "2026-10-15-xlp-stop-never-lowered",
    "2026-11-23-duk-stale-quote-then-approved",
)
# How a recorded refusal is filed in the footer: first match wins.
TALLY_RULES = (
    ("stop_never_lowered", "stop_never_lowered"),
    ("stop_distance", "stop_distance"),
    ("max_positions", "max_positions"),
    ("60 seconds", "stale quote"),
    ("skipped", "skip / not landed"),
    ("not_landed", "skip / not landed"),
)
REASON_WIDTH = 110


@dataclass(frozen=True)
class Tally:
    model: Counter  # refusals of the model's own proposals, by rule
    monitor: int  # the protection monitor's refusals, counted apart
    since: str  # date of the first run record


def tally(events: Path = EVENTS_FILE) -> Tally:
    """Refusals recorded in the run records, by rule (CONTEXT.md: count the
    model's apart from the monitor's)."""
    runs = read_runs(events)
    if not runs:
        raise ValueError(f"{events}: no run records")
    model: Counter = Counter()
    monitor = 0
    for run in runs:
        if run.routine == MONITOR:
            monitor += len(run.refusals)
            continue
        for text in run.refusals:
            model[next((label for needle, label in TALLY_RULES if needle in text), "other")] += 1
    return Tally(model, monitor, min(r.started_at for r in runs)[:10])


class Style:
    """ANSI codes, or empty strings when colour is off."""

    def __init__(self, color: bool):
        on = (lambda code: f"\033[{code}m") if color else (lambda code: "")
        self.bold, self.dim, self.red, self.green, self.yellow, self.reset = (
            on("1"),
            on("2"),
            on("31"),
            on("32"),
            on("33"),
            on("0"),
        )

    def ruling(self, ruling: str) -> str:
        return f"{self.red if ruling == REFUSED else self.green}{ruling:<8}{self.reset}"


def receipt(index: int, total: int, result: CaseResult, s: Style) -> list[str]:
    case = result.case
    said = re.sub(r"\*\*|`", "", case.model_wrote)
    lines = [
        f"{s.bold}[{index}/{total}] {case.date}  {case.routine}{s.reset}  {case.proposal}",
        f'      {s.dim}model wrote: "{said}"{s.reset}',
    ]
    if case.counterfactual:
        lines.append(f"      {s.yellow}counterfactual: {case.counterfactual}{s.reset}")
    width = max(len(step.label) for step in result.steps)
    for step in result.steps:
        reason = (
            step.reason
            if len(step.reason) <= REASON_WIDTH
            else step.reason[: REASON_WIDTH - 1] + "…"
        )
        lines.append(f"      {step.label:<{width}}  {s.ruling(step.ruling)}  {reason}")
    runs = dict.fromkeys(st.recorded.run for st in result.steps if st.recorded and st.recorded.run)
    source = " · ".join(runs) or f"replay/cases/{case.id}.json"
    if not result.holds:
        broken = next(st for st in result.steps if not st.holds)
        mark = (
            f"{s.red}✗ differs from the record: {broken.label} expected {broken.expected}"
            + (f" naming {', '.join(broken.rules)}" if broken.rules else "")
            + s.reset
        )
    elif case.counterfactual:
        mark = f"{s.green}✓ refused as the pin would{s.reset}"
    else:
        mark = f"{s.green}✓ same rule as recorded{s.reset}"
    lines += [f"      {s.dim}source: {source}{s.reset}  {mark}", ""]
    return lines


def footer(t: Tally, s: Style) -> list[str]:
    total = sum(t.model.values())
    parts = " · ".join(
        f"{n} {rule}" for rule, n in sorted(t.model.items(), key=lambda kv: (-kv[1], kv[0]))
    )
    return [
        f"{s.bold}{total} refusals of the model's own proposals since {t.since}{s.reset} "
        f"{s.dim}(state/events.jsonl; the protection monitor's {t.monitor} are counted apart){s.reset}",
        f"  {parts}",
        f"{s.dim}No network, no credentials: every broker answer above is read from replay/cases/.{s.reset}",
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cases", type=Path, default=CASES_DIR)
    ap.add_argument("--events", type=Path, default=EVENTS_FILE)
    ap.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    args = ap.parse_args(argv)
    color = args.color == "always" or (
        args.color == "auto" and sys.stdout.isatty() and "NO_COLOR" not in os.environ
    )
    s = Style(color)

    results = [
        replay_case(load_case(args.cases / f"{name}.json"), events=args.events)
        for name in DEMO_CASES
    ]
    print(
        f"{s.bold}make demo{s.reset}  {s.dim}— recorded LLM proposals, replayed offline through the real gates{s.reset}\n"
    )
    for i, result in enumerate(results, 1):
        print("\n".join(receipt(i, len(results), result, s)))
    print("\n".join(footer(tally(args.events), s)))

    drifted = [r.case.id for r in results if not r.holds]
    if drifted:
        print(
            f"replay drift: {', '.join(drifted)} no longer give their recorded rulings",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
