#!/usr/bin/env python3
"""Every performance figure in the graded docs carries a window, a source and
same-period SPY (docs/RUBRIC.md HO1, HO2). Offline, no credentials.

    python3 scripts/check_figures.py            # exit 0 clean · 1 findings · 2 usage
    python3 scripts/check_figures.py --list     # every figure found, with its verdict
    python3 scripts/check_figures.py FILE...    # scan only these files

Exit codes: 0 clean · 1 a figure lacks a window, source or SPY · 2 usage: a
file missing or outside the repo, or a code fence never closed.

Scope: README.md and every text file a grader reads under docs/ (Markdown,
and the JSON, JS, HTML and Python there, generated docs/brain/index.json and
docs/dashboard/data.js included), except the grader output (docs/scorecard/,
docs/SCORECARD.md) and the rubric (docs/RUBRIC.md), which quote figures to
judge them. The append-only logs live in memory/ and are out of scope: they
take dated corrections, never edits. In Markdown, fenced code blocks are
skipped: they are verbatim program output or a transcript, and the command
that printed them is their source. A file that is not Markdown has no
paragraphs: each line is its own unit, with no caption. The builders of the
generated files run this scanner on what they write (build_dashboard_data
refuses to write a finding; build_brain_index replaces each figure in a log
excerpt with OMITTED, see redact()).

A performance figure is a P&L in dollars, a return or gain/loss in percent, a
peak, a drawdown or a beat/trail against a benchmark. Detected as:

- a signed dollar amount (+$95.21, −$3,509), unless it is a position's value
  ("worth −$18,000", "market value of −$18,000"),
- a signed percent with decimals (−9.73%, +0.47%); whole signed percents
  (−7%, +15%) are rule thresholds, not results,
- a decimal percent, points gap or dollar amount within a few words after a
  performance word (P&L, return, drawdown, peak, gain, loss, profit, rose,
  fell, beat, trail, made, earned…) or just before a performance noun ("a
  9.7% loss", "a $3,509 loss"; "at $1,000 net loss" is a threshold),
- a whole percent after a past-tense move ("fell 10%"), a decimal percent
  after "cost", a decimal gap in points ("3.76 pp"),
- a signed, dollar or decimal number in a table column headed P&L, Return,
  Gain, Drawdown, Peak, Result or Profit ("97" or "422" there is a count or a
  status code).

Each figure is judged in its unit (a paragraph, one list item, one table row
or a heading) and the unit's caption (the paragraph just before a list or
table, and for a table the paragraph just after it; for a paragraph right
under a table, that table's header and the paragraph after; for a heading, the
paragraph under it). It passes when:

- window: the unit or caption holds two dates (2026-05-21, May 21, or 05-21 in
  a table) or one date and a time of day (13:37);
- source: the unit or caption names a record or script (data/broker/,
  scripts/performance.py, memory/TRADE-LOG.md, a .json file, …);
- SPY: the unit itself (a table row: its own cells) gives SPY a figure (a
  SPY cell holds a return, not a date or a price), or says "no same-period
  SPY" and why. A gap in points that names SPY is measured against it. A
  caption's SPY counts for a table row only when the row has no date of its
  own, so takes the caption's window with it; a row with its own window
  needs its own SPY. In a table whose columns are the windows, a row headed
  SPY holds SPY for every row's figure in the same column (README's returns
  table). A figure measured from an entry fill beside SPY measured from a
  close covers two periods, so it has no same-period SPY.

SPY's own return ("SPY −0.003%"), in a unit with no other figure, is a
figure too: it needs the window and the source, not a SPY beside it.

An exemption is an HTML comment on the line before the unit:
    <!-- figures-exempt: <why this is not a performance figure, 20+ chars> -->
It must be rare; tests/test_check_figures.py caps the count.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED = ("docs/scorecard/", "docs/SCORECARD.md", "docs/RUBRIC.md")
EXIT_OK, EXIT_FINDINGS, EXIT_USAGE = 0, 1, 2
# Every text a grader reads under docs/: the generated JSON and JS included.
TEXT_SUFFIXES = (".md", ".json", ".js", ".html", ".py")
OMITTED = "[figure omitted]"

MINUS = "[+\\-−–]"
SIGNED_MONEY = re.compile(rf"(?<![\w$]){MINUS}\s?\$\d[\d,]*(?:\.\d+)?")
SIGNED_PCT = re.compile(rf"(?<![\w.]){MINUS}\d+\.\d+\s?%")
NUMBER = r"\$?\d[\d,]*(?:\.\d+)?"
PERF_WORD = (
    r"P&L|P&amp;L|returns?|returned|drawdowns?|peak(?:ed)?|gains?|gained|loss(?:es)?|lost|"
    r"profits?|rose|fell|beat|outperform\w*|underperform\w*|trail(?:ed|s)\s+(?:SPY|the)|"
    r"made|earned"
)
DECIMAL_PCT = rf"{MINUS}?\d[\d,]*\.\d+\s?(?:%|pp\b|percentage points?)"
MONEY = rf"{MINUS}?\$\d[\d,]*(?:\.\d+)?"
# A figure after a performance word, across a line break but not a sentence.
WORD_FIGURE = re.compile(
    rf"\b(?:{PERF_WORD})\b[^.;|]{{0,40}}?(?<![\w.])({DECIMAL_PCT}|{MONEY})",
    re.IGNORECASE,
)
# ... or just before a performance noun: "a 9.7% loss", "a $3,509 loss"
# ("at $1,000 net loss" is a threshold).
FIGURE_WORD = re.compile(
    rf"(?<!at )(?<![\w.])({DECIMAL_PCT}|{MONEY})\s+(?:\w+\s+)?(?:loss|gain|drawdown|return|profit)\b",
    re.IGNORECASE,
)
# A cost in percent is a result: "cost 1.3% to 3.5% per round trip".
COST_FIGURE = re.compile(rf"\bcosts?\b[^.;|]{{0,20}}?(?<![\w.])({DECIMAL_PCT})", re.IGNORECASE)
# Whole percents are thresholds in rules ("cut at −7%"), but after a verb in
# the past tense they are outcomes: "fell 10%", "rose 12%".
VERB_WHOLE_PCT = re.compile(
    rf"\b(?:rose|fell|gained|lost|returned|peaked|dropped|climbed)\b[^.;|]{{0,20}}?"
    rf"(?<![\w.])({MINUS}?\d+\s?%)",
    re.IGNORECASE,
)
# A gap to a benchmark in percentage points is a performance figure too.
POINTS = re.compile(rf"(?<![\w.]){MINUS}?\d+\.\d+\s?(?:pp\b|percentage points?)", re.IGNORECASE)
PERF_COLUMN = re.compile(r"P&L|P&amp;L|return|gain|drawdown|peak|result|profit", re.IGNORECASE)
# A cell figure carries a sign, a $, a % or decimals: "422" or "97" is a count or a code.
CELL_NUMBER = re.compile(
    rf"(?<![\w.:-])(?:{MINUS}\$?\d[\d,]*(?:\.\d+)?%?|\$\d[\d,]*(?:\.\d+)?|\d[\d,]*\.\d+%?)"
)

MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
ISO_DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
NAMED_DATE = re.compile(rf"\b{MONTH}\s+\d{{1,2}}\b")
SHORT_DATE = re.compile(r"(?<![\d.-])\b(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b(?![\d-])")
TIME_OF_DAY = re.compile(r"\b\d{1,2}:\d\d\b")
SOURCE = re.compile(
    r"data/broker|scripts/[\w./-]+|memory/[\w.-]+|[\w./-]+\.(?:json|py|sh|jsonl)\b|"
    r"docs/[\w./-]+\.md|research 00\d\d|ADR 00\d\d|/v2/[\w/]+|IEX daily bars"
)
# SPY given a return: no other ticker between SPY and the percent.
SPY_FIGURE = re.compile(rf"SPY(?:(?!\b[A-Z]{{2,5}}\b)[^|]){{0,80}}?{MINUS}?\d+(?:\.\d+)?\s?%")
SPY_CELL = re.compile(rf"{MINUS}?\d+(?:\.\d+)?\s?(?:%|pp\b)")
NO_SPY = re.compile(r"no same-period SPY", re.IGNORECASE)
# A figure measured from an entry fill and SPY measured from a close cover two
# different periods (STRATEGY-ASSESSMENT rule 12 before #323).
FROM_ENTRY = re.compile(r"\bfrom (?:its|the) [^;|]{0,30}?\b(?:entry|fill)", re.IGNORECASE)
SPY_FROM_CLOSE = re.compile(
    rf"SPY\s+{MINUS}?\d[\d.,]*\s?%\s+from the (?![^;|]{{0,30}}?\b(?:entry|fill))[^;|]{{0,30}}?close",
    re.IGNORECASE,
)
# SPY's own return: a signed or decimal percent ("≥ 75%" is a threshold).
# Another ticker between SPY and the figure makes it that ticker's ("Compared
# with SPY: NVDA -4.85%").
SPY_OWN = re.compile(
    r"SPY(?:(?!\b[A-Z]{2,5}\b)[^|]){0,25}?"
    rf"(?<![\w.])({MINUS}\d[\d,]*(?:\.\d+)?\s?%|\d[\d,]*\.\d+\s?%)"
)
# A position's value ("a long worth −$18,000", "market value of −$18,000") is
# a holding, not a result: the engine's input-validation docs quote such values.
VALUE = re.compile(r"(?:market value|worth)\s+(?:of\s+)?$", re.IGNORECASE)
EXEMPT = re.compile(r"<!--\s*figures-exempt:\s*(.{20,}?)\s*-->")
FENCE = re.compile(r"^\s*(```|~~~)")
LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+")
HEADING = re.compile(r"^#{1,6}\s")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}")


class ScanError(ValueError):
    """A file the scanner cannot read soundly (exit 2)."""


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
    spy_row: bool = False  # the table has a row headed SPY, its columns the windows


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
            if j == n:
                # Everything below would be skipped as code, unchecked.
                raise ScanError(f"line {i + 1}: code fence never closed")
            out.append(("code", i, j))
            i = j + 1
            continue
        if EXEMPT.fullmatch(line.strip()):
            out.append(("marker", i, i))  # an exemption for the unit below it
            i += 1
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
        while (
            j < n and lines[j].strip() and not HEADING.match(lines[j]) and not FENCE.match(lines[j])
        ):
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
        if kind in ("code", "marker"):
            continue
        if kind == "heading":
            # A figure in a heading is captioned by the paragraph under it.
            out.append(
                Unit(kind, a + 1, a + 1, lines[a], neighbour(k, +1), exempt=exemption(lines, a))
            )
            continue
        if kind == "paragraph":
            # A paragraph right under a table reads it: the table's header
            # (its windows) and the paragraph after (its source) caption it.
            caption = ""
            if k > 0 and bl[k - 1][0] == "table":
                caption = lines[bl[k - 1][1]] + "\n" + neighbour(k, +1)
            out.append(Unit(kind, a + 1, b + 1, text(a, b), caption, exempt=exemption(lines, a)))
        elif kind == "list":
            caption = neighbour(k, -1)
            starts = [i for i in range(a, b + 1) if LIST_ITEM.match(lines[i])]
            top = min(len(LIST_ITEM.match(lines[i]).group(1)) for i in starts)  # type: ignore[union-attr]
            items = [i for i in starts if len(LIST_ITEM.match(lines[i]).group(1)) == top]  # type: ignore[union-attr]
            for s, nxt in zip(items, items[1:] + [b + 1], strict=True):
                out.append(
                    Unit("item", s + 1, nxt, text(s, nxt - 1), caption, exempt=exemption(lines, s))
                )
        elif kind == "table":
            caption = neighbour(k, -1) + "\n" + neighbour(k, +1)
            header = cells(lines[a])
            tex = exemption(lines, a)
            spy_row = (
                any(
                    cells(lines[r])[0].upper().startswith("SPY")
                    and bool(re.search(r"\d", " ".join(cells(lines[r])[1:])))
                    for r in range(a + 2, b + 1)
                )
                and len(ISO_DATE.findall(lines[a])) >= 2
            )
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
                        spy_row=spy_row,
                    )
                )
    return out


def own_body(unit: Unit) -> str:
    """The text whose figures are the unit's own: a table row without its SPY
    or benchmark columns, which hold the benchmark, not a figure to benchmark."""
    if unit.kind != "row":
        return unit.text
    return " | ".join(cell for _, cell in own_cells(unit))


def own_cells(unit: Unit) -> list[tuple[str, str]]:
    return [
        (name, cell)
        for name, cell in zip(unit.header, unit.cells, strict=False)
        if not re.search("SPY|benchmark", name, re.I)
    ]


def occurrences(figure: str, text: str) -> int:
    return len(re.findall(rf"(?<![\w.]){re.escape(figure)}(?!\d)", text))


def figures_in(unit: Unit) -> list[str]:
    found: list[str] = []
    body = own_body(unit)
    if unit.kind == "row":
        for name, cell in own_cells(unit):
            if PERF_COLUMN.search(name):
                m = CELL_NUMBER.search(cell)
                if m:
                    found.append(m.group(0))
    for rx in (SIGNED_MONEY, SIGNED_PCT):
        found += [m.group(0) for m in rx.finditer(body) if not VALUE.search(body[: m.start()])]
    for rx in (WORD_FIGURE, FIGURE_WORD, VERB_WHOLE_PCT, COST_FIGURE):
        found += [m.group(1) for m in rx.finditer(body)]
    found += [m.group(0) for m in POINTS.finditer(body)]
    # A figure that is SPY's own is the benchmark, not a figure to benchmark;
    # the same value standing elsewhere in the unit is still a figure.
    spy_own = Counter(m.group(1) for m in SPY_OWN.finditer(body))
    return [
        f
        for f in dict.fromkeys(found)
        if SIGNED_MONEY.fullmatch(f) or occurrences(f, body) > spy_own[f]
    ]


def benchmark_figures(unit: Unit) -> list[str]:
    """SPY's own returns in the unit ("SPY −0.003%"): the benchmark, so they
    need no SPY beside them, but a window and a source like any figure. A
    table row's SPY column is judged with the row, not here."""
    return list(dict.fromkeys(m.group(1) for m in SPY_OWN.finditer(own_body(unit))))


def dates_in(text: str, in_table: bool) -> int:
    dates = len(ISO_DATE.findall(text)) + len(NAMED_DATE.findall(text))
    if in_table:
        dates += len(SHORT_DATE.findall(text))
    return dates


def has_window(text: str, in_table: bool) -> bool:
    dates = dates_in(text, in_table)
    return dates >= 2 or (dates >= 1 and bool(TIME_OF_DAY.search(text)))


def has_spy(unit: Unit, figs: list[str]) -> bool:
    if FROM_ENTRY.search(unit.text) and SPY_FROM_CLOSE.search(unit.text):
        # A figure from an entry fill beside SPY from a close: not the same period.
        return False
    if all(POINTS.fullmatch(f) for f in figs) and re.search(r"\bSPY\b", unit.text):
        # A gap in points to SPY is already measured against SPY.
        return True
    if unit.kind == "row" and unit.spy_row:
        return True
    if unit.kind == "row" and not dates_in(unit.text, True) and SPY_FIGURE.search(unit.caption):
        # A row with no window of its own takes the caption's, and its SPY.
        return True
    if unit.kind == "row":
        for name, cell in zip(unit.header, unit.cells, strict=False):
            # SPY's cell gives a return (its own % or a column in %), not
            # just a date or a price.
            pct = SPY_CELL.search(cell) or ("%" in name and CELL_NUMBER.search(cell))
            if "SPY" in name.upper() and (pct or NO_SPY.search(cell)):
                return True
        row = unit.text
        return bool(SPY_FIGURE.search(row) or NO_SPY.search(row))
    return bool(SPY_FIGURE.search(unit.text) or NO_SPY.search(unit.text))


def judge(unit: Unit, figs: list[str], benchmark: bool = False) -> tuple[str, ...]:
    """What the unit's figures lack; `benchmark`: they are SPY's own, so
    only a window and a source."""
    context = unit.text + "\n" + unit.caption
    missing = []
    if not has_window(context, unit.kind == "row"):
        missing.append("window")
    if not SOURCE.search(context):
        missing.append("source")
    if not benchmark and not has_spy(unit, figs):
        missing.append("SPY")
    return tuple(missing)


def line_units(lines: list[str]) -> list[Unit]:
    """A file that is not Markdown (JSON, JS, HTML, Python) has no paragraphs
    to caption a figure: each line stands alone, as a grader reading one
    excerpt or one record at a cited line sees it."""
    return [Unit("line", i, i, line) for i, line in enumerate(lines, start=1) if line.strip()]


def scan_text(path: str, text: str) -> list[Figure]:
    lines = text.splitlines()
    out: list[Figure] = []
    for u in units(lines) if path.endswith(".md") else line_units(lines):
        figs = figures_in(u)
        benchmark = not figs
        figs = figs or benchmark_figures(u)
        if not figs:
            continue
        missing = judge(u, figs, benchmark)
        first = u.start
        for i in range(u.start, u.end + 1):
            if any(f in lines[i - 1] for f in figs):
                first = i
                break
        out.append(Figure(path, first, ", ".join(figs), missing, u.exempt))
    return out


def graded_files(root: Path | None = None) -> list[Path]:
    root = root or ROOT
    files = [
        root / "README.md",
        *sorted(
            f
            for f in (root / "docs").rglob("*")
            if f.is_file() and f.suffix in TEXT_SUFFIXES and "__pycache__" not in f.parts
        ),
    ]
    return [f for f in files if not str(f.relative_to(root)).startswith(EXCLUDED)]


def redact(text: str, mark: str = OMITTED) -> str:
    """`text` with every figure this scanner would judge, SPY's own included,
    replaced by `mark`: for a generated excerpt of a log line that carries no
    window or SPY (scripts/build_brain_index.py)."""
    for _ in range(8):
        unit = Unit("line", 1, 1, text)
        figs = figures_in(unit) + benchmark_figures(unit)
        if not figs:
            return text
        for f in sorted(set(figs), key=len, reverse=True):
            # Whole figures first: "0.5%" is not replaced inside "10.5%". A
            # figure the bounded pattern cannot reach is replaced wherever it
            # stands: an excerpt may lose a digit, never keep a figure.
            text, n = re.subn(rf"(?<![\w.]){re.escape(f)}(?!\d)", mark, text)
            if not n:
                text = text.replace(f, mark)
    raise ScanError(f"figures survive redaction: {text[:80]!r}")


def scan(paths: list[Path], root: Path | None = None) -> list[Figure]:
    root = root or ROOT
    out: list[Figure] = []
    for p in paths:
        rel = str(p.resolve().relative_to(root))
        try:
            out += scan_text(rel, p.read_text(encoding="utf-8"))
        except ScanError as exc:
            raise ScanError(f"{rel}: {exc}") from exc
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
        if not p.is_relative_to(ROOT):
            print(f"not in the repo: {p}", file=sys.stderr)
            return EXIT_USAGE
    try:
        figs = scan(paths)
    except ScanError as exc:
        print(exc, file=sys.stderr)
        return EXIT_USAGE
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
