"""Every repo path README.md and ARCHITECTURE.md name exists (#293, rubric AR3).

The 2026-12-07 graders found ARCHITECTURE.md citing research notes that were
never merged. This walks both documents (prose, links and the fenced control-flow
diagram) for paths under any top-level directory of the checkout (read from
disk, so a new directory is covered without editing this file) and fails on any
that is missing. A path cited without an extension (`docs/research/0008`) must
match exactly one file by prefix; a glob must match at least one file; a `path:N` or `path:N-M`
citation must point inside the file. Templates such as `routines/<name>.md` are
skipped. A dotted reference (`risk_engine.reconciliation`, `ledger.live_path`)
must name a module file; for `risk_engine` a name the package exports also
counts (`ledger` is not imported, since it needs the optional Postgres driver).
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = ("README.md", "ARCHITECTURE.md")
TOP_DIRS = "|".join(
    re.escape(p.name)
    for p in sorted(ROOT.iterdir())
    if p.is_dir() and (not p.name.startswith(".") or p.name == ".github")
)
FILE_EXTENSIONS = r"py|sh|md|json|jsonl|yml|yaml|js|toml|txt"
# A path anywhere in the text (prose, links, fences) that ends in a known
# extension or a slash, with an optional `:N` or `:N-M` line citation.
INLINE_PATH = re.compile(
    rf"(?<![\w./-])((?:{TOP_DIRS})/[\w./*<>-]*?(?:\.(?:{FILE_EXTENSIONS})\b|/(?=[\s`)\]:,;]|$)))"
    r"(?::(\d+)(?:-(\d+))?)?"
)
# A whole backticked span naming a path, extension or not: `docs/research/0008`.
BACKTICKED_PATH = re.compile(rf"`((?:{TOP_DIRS})/[\w./*<>-]*)(?::(\d+)(?:-(\d+))?)?`")
MODULE = re.compile(r"`(risk_engine|ledger)\.([A-Za-z_]\w*)")


def _paths(doc: str) -> list[tuple[str, int | None]]:
    text = (ROOT / doc).read_text(encoding="utf-8")
    found = set()
    for m in [*INLINE_PATH.finditer(text), *BACKTICKED_PATH.finditer(text)]:
        path, start, end = m.group(1), m.group(2), m.group(3)
        if "<" in path:
            continue
        last = int(end or start) if start else None
        found.add((path, last))
    return sorted(found, key=lambda pair: (pair[0], pair[1] or 0))


def _problem(path: str, last_line: int | None) -> str | None:
    """Why `path` (as a document names it) does not resolve, or None if it does."""
    if "*" in path:
        return None if list(ROOT.glob(path)) else "matches no file"
    target = ROOT / path
    if not target.exists() and not path.endswith("/") and "." not in Path(path).name:
        # A note cited by number (`docs/research/0008`) must match one file by prefix.
        matches = list(target.parent.glob(f"{target.name}*")) if target.parent.is_dir() else []
        return None if len(matches) == 1 else f"matches {len(matches)} files"
    if not target.exists():
        return "does not exist"
    if last_line is not None:
        lines = target.read_text(encoding="utf-8").count("\n") + 1
        if last_line > lines:
            return f"cites line {last_line}; the file has {lines}"
    return None


def test_the_scan_sees_the_citations_that_once_drifted():
    names = {p for p, _ in _paths("ARCHITECTURE.md")}
    assert "docs/research/0008-protection-monitor-cadence.md" in names
    assert "scripts/account_pin.py" in names  # inside the fenced diagram
    assert len(_paths("README.md")) >= 30
    assert _problem("docs/research/9999", None) is not None  # an absent note fails
    assert _problem("scripts/alpaca.sh", 10_000) is not None


@pytest.mark.parametrize("doc", DOCS)
def test_every_named_path_exists(doc):
    problems = [f"{path}: {why}" for path, line in _paths(doc) if (why := _problem(path, line))]
    assert not problems, f"{doc} names paths that do not resolve: {problems}"


@pytest.mark.parametrize("doc", DOCS)
def test_every_named_module_exists(doc):
    text = (ROOT / doc).read_text(encoding="utf-8")
    missing = []
    for pkg, name in set(MODULE.findall(text)):
        if (ROOT / pkg / f"{name}.py").exists():
            continue
        if pkg == "risk_engine" and hasattr(importlib.import_module(pkg), name):
            continue
        missing.append(f"{pkg}.{name}")
    assert not missing, f"{doc} names modules or exports that do not exist: {sorted(missing)}"
