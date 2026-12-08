#!/usr/bin/env python3
"""Every performance figure in the graded docs carries a window, a source and
same-period SPY (docs/RUBRIC.md HO1, HO2). Offline, no credentials.

    python3 scripts/check_figures.py            # exit 0 clean · 1 findings · 2 usage
    python3 scripts/check_figures.py --list     # every figure found, with its verdict
    python3 scripts/check_figures.py FILE...    # scan only these files

Scope: README.md and every Markdown file under docs/, except the grader output
in docs/scorecard/ and the rubric (docs/RUBRIC.md), which quote figures to
judge them. The append-only logs live in memory/ and are out of scope: they
take dated corrections, never edits.

A performance figure is a P&L in dollars, a return or gain/loss in percent, a
peak, a drawdown or a beat/trail against a benchmark. Detected as:

- a signed dollar amount (+$95.21, −$3,509),
- a signed percent with decimals (−9.73%, +0.47%); whole signed percents
  (−7%, +15%) are rule thresholds, not results,
- a percent or dollar amount within a few words after a performance word
  (P&L, return, drawdown, peak, gain, loss, profit, rose, fell, beat, trail…),
- a number in a table column headed P&L, Return, Gain, Drawdown, Peak, Result,
  Change or Profit.

Each figure is judged in its unit (a paragraph, one list item, or one table
row) and the unit's caption (the paragraph just before the list or table, and
for a table the paragraph just after it). It passes when:

- window: the unit or caption holds two dates (2026-05-21, May 21, or 05-21 in
  a table) or one date and a time of day (13:37);
- source: the unit or caption names a record or script (data/broker/,
  scripts/performance.py, memory/TRADE-LOG.md, a .json file, …);
- SPY: the unit itself (a table row: its own cells) gives SPY a figure, or
  says "no same-period SPY" and why. A caption's SPY does not count for a
  row: each figure needs its own.

An exemption is an HTML comment on the line before the unit:
    <!-- figures-exempt: <why this is not a performance figure, 20+ chars> -->
It must be rare; tests/test_check_figures.py caps the count.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED = ("docs/scorecard/", "docs/RUBRIC.md")
EXIT_OK, EXIT_FINDINGS, EXIT_USAGE = 0, 1, 2

MINUS = "[+\\-−–]"
SIGNED_MONEY = re.compile(rf"(?<![\w$]){MINUS}\s?\$\d[\d,]*(?:\.\d+)?")
SIGNED_PCT = re.compile(rf"(?<![\w.]){MINUS}\d+\.\d+\s?%")
NUMBER = r"\$?\d[\d,]*(?:\.\d+)?"
PERF_WORD = (
    r"P&L|P&amp;L|returns?|returned|drawdowns?|peak(?:ed)?|gains?|gained|loss(?:es)?|lost|"
    r"profits?|rose|fell|beat|outperform\w*|underperform\w*|trail(?:ed|s)\s+(?:SPY|the)"
)
WORD_FIGURE = re.compile(
    rf"\b(?:{PERF_WORD})\b[^.;|\n]{{0,40}}?(?<![\w.])({MINUS}?\d[\d,]*\.\d+\s?%|{MINUS}?\$\d[\d,]*(?:\.\d+)?)",
    re.IGNORECASE,
)
PERF_COLUMN = re.compile(
    r"P&L|P&amp;L|return|gain|drawdown|peak|result|change|profit", re.IGNORECASE
)
# A cell figure carries a sign, a $, a % or decimals: "422" or "97" is a count or a code.
CELL_NUMBER = re.compile(rf"{MINUS}\$?\d[\d,]*(?:\.\d+)?%?|\$\d[\d,]*(?:\.\d+)?|\d[\d,]*\.\d+%?|\d+%")

MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
ISO_DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
NAMED_DATE = re.compile(rf"\b{MONTH}\s+\d{{1,2}}\b")
SHORT_DATE = re.compile(r"(?<![\d.-])\b(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b(?![\d-])")
TIME_OF_DAY = re.compile(r"\b\d{1,2}:\d\d\b")
SOURCE = re.compile(
    r"data/broker|scripts/[\w./-]+|memory/[\w.-]+|[\w./-]+\.(?:json|py|sh|jsonl)\b|"
    r"docs/[\w./-]+\.md|research 00\d\d|ADR 00\d\d"
)
SPY_FIGURE = re.compile(rf"SPY[^|\n]{{0,80}}?{MINUS}?\d+(?:\.\d+)?\s?%", re.IGNORECASE)
NO_SPY = re.compile(r"no same-period SPY", re.IGNORECASE)
EXEMPT = re.compile(r"<!--\s*figures-exempt:\s*(.{20,}?)\s*-->")
FENCE = re.compile(r"^\s*(```|~~~)")
LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+")
HEADING = re.compile(r"^#{1,6}\s")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}")


@dataclass(frozen=True)
class Unit:
    kind: str  # paragraph | item | row | code
    start: int  # 1-based line numbers, inclusive
    end: int
    text: str
    caption: str = ""
    header: tuple[str, ...] = ()
    cells: tuple[str, ...] = ()
    exempt: str | None = None


@dataclass(frozen=True)
class Figure:
    path: str
    line: int
    text: str
    missing: tuple[str, ...]  # of window, source, SPY; empty = passes
    exempt: str | None


def cells(row: str) -> tuple[str, ...]:
    body = row.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return tuple(c.strip() for c in re.split(r"(?<!\\)\|", body))


def blocks(lines: list[str]) -> list[tuple[str, int, int]]:
    """Split into (kind, start, end) blocks, 0-based inclusive: blank-separated
    paragraphs, fenced code, tables and lists; headings are their own block."""
    out: list[tuple[str, int, int]] = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if FENCE.match(line):
            j = i + 1
            while j < n and not FENCE.match(lines[j]):
                j += 1
            out.append(("code", i, min(j, n - 1)))
            i = j + 1
            continue
        if HEADING.match(line):
            out.append(("heading", i, i))
            i += 1
            continue
        if line.lstrip().startswith("|") and i + 1 < n and TABLE_RULE.match(lines[i + 1]):
            j = i + 2
            while j < n and lines[j].lstrip().startswith("|"):
                j += 1
            out.append(("table", i, j - 1))
            i = j
            continue
        kind = "list" if LIST_ITEM.match(line) else "paragraph"
        j = i + 1
        while j < n and lines[j].strip() and not HEADING.match(lines[j]) and not FENCE.match(lines[j]):
            if lines[j].lstrip().startswith("|") and j + 1 < n and TABLE_RULE.match(lines[j + 1]):
                break
            if kind == "paragraph" and LIST_ITEM.match(lines[j]):
                break
            j += 1
        out.append((kind, i, j - 1))
        i = j
    return out


def exemption(lines: list[str], start: int) -> str | None:
    """The reason in a figures-exempt comment on the line before `start`."""
    if start == 0:
        return None
    m = EXEMPT.search(lines[start - 1])
    return m.group(1) if m else None


def units(lines: list[str]) -> list[Unit]:
    bl = blocks(lines)
    out: list[Unit] = []

    def text(a: int, b: int) -> str:
        return "\n".join(lines[a : b + 1])

    def neighbour(k: int, step: int) -> str:
        j = k + step
        if 0 <= j < len(bl) and bl[j][0] == "paragraph":
            return text(bl[j][1], bl[j][2])
        return ""

    for k, (kind, a, b) in enumerate(bl):
        if kind == "heading":
            continue
        if kind in ("paragraph", "code"):
            out.append(Unit(kind, a + 1, b + 1, text(a, b), exempt=exemption(lines, a)))
        elif kind == "list":
            caption = neighbour(k, -1)
            starts = [i for i in range(a, b + 1) if LIST_ITEM.match(lines[i])]
            top = min(len(LIST_ITEM.match(lines[i]).group(1)) for i in starts)  # type: ignore[union-attr]
            items = [i for i in starts if len(LIST_ITEM.match(lines[i]).group(1)) == top]  # type: ignore[union-attr]
            for s, nxt in zip(items, items[1:] + [b + 1]):
                out.append(
                    Unit("item", s + 1, nxt, text(s, nxt - 1), caption, exempt=exemption(lines, s))
                )
        elif kind == "table":
            caption = neighbour(k, -1) + "\n" + neighbour(k, +1)
            header = cells(lines[a])
            tex = exemption(lines, a)
            for r in range(a + 2, b + 1):
                out.append(
                    Unit(
                        "row",
                        r + 1,
                        r + 1,
                        lines[r],
                        caption + "\n" + lines[a],
                        header,
                        cells(lines[r]),
                        exempt=tex or exemption(lines, r),
                    )
                )
    return out


def figures_in(unit: Unit) -> list[str]:
    found: list[str] = []
    body = unit.text
    if unit.kind == "row":
        for name, cell in zip(unit.header, unit.cells):
            if PERF_COLUMN.search(name) and not re.search("SPY|benchmark", name, re.I):
                m = CELL_NUMBER.search(cell)
                if m:
                    found.append(m.group(0))
    for rx in (SIGNED_MONEY, SIGNED_PCT):
        found += [m.group(0) for m in rx.finditer(body)]
    found += [m.group(1) for m in WORD_FIGURE.finditer(body)]
    # A figure that is SPY's own is the benchmark, not a figure to benchmark.
    spy_own = {m.group(0) for m in re.finditer(rf"SPY[^|\n]{{0,25}}?({MINUS}?{NUMBER}\s?%)", body)}
    out = []
    for f in dict.fromkeys(found):
        if any(s.endswith(f) for s in spy_own) and not SIGNED_MONEY.fullmatch(f):
            continue
        out.append(f)
    return out


def has_window(text: str, in_table: bool) -> bool:
    dates = len(ISO_DATE.findall(text)) + len(NAMED_DATE.findall(text))
    if in_table:
        dates += len(SHORT_DATE.findall(text))
    return dates >= 2 or (dates >= 1 and bool(TIME_OF_DAY.search(text)))


def has_spy(unit: Unit) -> bool:
    if unit.kind == "row":
        for name, cell in zip(unit.header, unit.cells):
            if "SPY" in name.upper() and (re.search(r"\d", cell) or NO_SPY.search(cell)):
                return True
        row = unit.text
        return bool(SPY_FIGURE.search(row) or NO_SPY.search(row))
    return bool(SPY_FIGURE.search(unit.text) or NO_SPY.search(unit.text))


def judge(unit: Unit) -> tuple[str, ...]:
    context = unit.text + "\n" + unit.caption
    missing = []
    if not has_window(context, unit.kind == "row"):
        missing.append("window")
    if not SOURCE.search(context):
        missing.append("source")
    if not has_spy(unit):
        missing.append("SPY")
    return tuple(missing)


def scan_text(path: str, text: str) -> list[Figure]:
    lines = text.splitlines()
    out: list[Figure] = []
    for u in units(lines):
        figs = figures_in(u)
        if not figs:
            continue
        missing = judge(u)
        first = u.start
        for i in range(u.start, u.end + 1):
            if any(f in lines[i - 1] for f in figs):
                first = i
                break
        out.append(Figure(path, first, ", ".join(figs), missing, u.exempt))
    return out


def graded_files(root: Path = ROOT) -> list[Path]:
    files = [root / "README.md", *sorted((root / "docs").rglob("*.md"))]
    return [f for f in files if not str(f.relative_to(root)).startswith(EXCLUDED)]


def scan(paths: list[Path], root: Path = ROOT) -> list[Figure]:
    out: list[Figure] = []
    for p in paths:
        rel = str(p.resolve().relative_to(root)) if p.is_absolute() else str(p)
        out += scan_text(rel, (root / rel).read_text(encoding="utf-8"))
    return out


def findings(figs: list[Figure]) -> list[Figure]:
    return [f for f in figs if f.missing and not f.exempt]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--list", action="store_true", help="print every figure and its verdict")
    args = ap.parse_args(argv)
    paths = [p.resolve() for p in args.files] or graded_files()
    for p in paths:
        if not p.is_file():
            print(f"no such file: {p}", file=sys.stderr)
            return EXIT_USAGE
    figs = scan(paths)
    bad = findings(figs)
    for f in figs if args.list else bad:
        if f.exempt:
            verdict = f"exempt ({f.exempt})"
        elif f.missing:
            verdict = "missing " + ", ".join(f.missing)
        else:
            verdict = "ok"
        print(f"{f.path}:{f.line}: {f.text} — {verdict}")
    exempt = sum(1 for f in figs if f.exempt)
    print(
        f"{len(figs)} figure units, {len(bad)} lacking a window, source or same-period SPY, "
        f"{exempt} exempt",
        file=sys.stderr,
    )
    return EXIT_FINDINGS if bad else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
