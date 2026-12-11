"""Exit codes in the docs are the codes the scripts return (#314, DS4/DS8).

Three links, each checked here:

1. A script's header lists its exit codes ("Exit codes: ..."). Every code it
   lists is one the script can return: an `EXIT_*` constant it binds (or one
   bound by a module it delegates to), or a literal it returns or exits with.
2. Every `EXIT_*` constant a script binds is listed in its header.
3. Every "exit N" in README.md, ARCHITECTURE.md, CONTEXT.md and docs/adr/
   names a script in the same paragraph, table row or list item, and N is a
   code that script lists (or, with no header list, returns).

The numbers are tied to code; what each code means is pinned by the scripts'
own tests (tests/test_submit_entry.py, test_replace_stop.py,
test_close_position.py, test_coordinator.py, ...).
"""

from __future__ import annotations

import ast
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
DOCS = [ROOT / "README.md", ROOT / "ARCHITECTURE.md", ROOT / "CONTEXT.md"] + sorted(
    (ROOT / "docs" / "adr").glob("*.md")
)

# Codes a script returns through another module's constants rather than its own
# names: the three helpers run inside the coordinator's action, which owns the
# store (10), lease (11) and not-recorded (12) exits.
DELEGATES = {
    "submit_entry": ("coordinator", "state_store"),
    "close_position": ("coordinator", "state_store", "replace_stop"),
    "replace_stop": ("coordinator", "state_store"),
    "coordinator": ("state_store",),
    "validate_order": ("state_store", "ledger.live_path"),
    "record_broker_response": ("ledger.live_path",),
    "protection_monitor": ("coordinator", "state_store", "replace_stop"),
}
# `make demo` is not demo.py: make reports any failed recipe as its own exit 2
# (0 when the recipe succeeds), whatever code the script returned. The docs
# must give make's code for make; test_make_demo_exits_2_where_demo_py_exits_1
# pins both against the real Makefile.
MAKE = "make"
MAKE_CODES = {0, 2}
# The names the docs use for a script instead of its file name. "helper" is
# any of the three coordinated mutation helpers (ARCHITECTURE.md, ADR 0006).
HELPERS = ("submit_entry.py", "replace_stop.py", "close_position.py")
ALIASES = {
    r"make demo": (MAKE,),
    r"helpers?|[Aa]ll three scripts|each script": HELPERS,
    r"(?:protection )?monitor": ("protection_monitor.py",),
    r"heartbeat": ("heartbeat.py",),
    r"coordinator": ("coordinator.py",),
}

# The block's first line; "Exit codes derive from broker coverage" (the helpers'
# prose about how codes are chosen) is not a block.
HEADER = re.compile(r"^(?:#\s*)?Exit codes(?! derive)[^:\n]*:(.*)$", re.MULTILINE)
INDENTED_CODE = re.compile(r"^(?:#)?\s+(\d+)\s{2,}\S")
DOTTED_CODE = re.compile(r"(?:^|·)\s*(\d+)\s+\S")
EXIT_MENTION = re.compile(
    r"\b[Ee]xit(?:s|ed)?(?: code)?(?: (?:is|was))?\s+\**(\d+)\**((?:\s*(?:,|or|/)\s*\**\d+\**)*)"
)
SCRIPT_NAME = re.compile(r"\b([a-z][a-z0-9_]*\.(?:py|sh))\b")
# Files the docs name next to an exit code that are not scripts with exits.
NOT_SCRIPTS = ("tests", "risk_engine")


def header_text(path: Path) -> str:
    """The module docstring of a Python script, or the leading comments of a shell one."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        return ast.get_docstring(ast.parse(text)) or ""
    lines = []
    for line in text.splitlines()[1:]:
        if not line.startswith("#"):
            break
        lines.append(line)
    return "\n".join(lines)


def documented_codes(path: Path) -> set[int] | None:
    """Codes listed in the script's "Exit codes" block; None when it has none.

    Two layouts: `Exit codes: 0 ok · 2 usage · ...` (codes after the colon and
    each `·`, the block running to the first blank line), or `Exit codes:`
    followed by indented `N  meaning` lines (continuation lines indent further).
    """
    header = header_text(path)
    m = HEADER.search(header)
    if not m:
        return None
    rest = header[m.end() :].split("\n")
    codes: set[int] = set()
    inline = m.group(1).strip()
    if inline:
        para = [inline]
        for ln in rest[1:]:
            if not ln.strip() or ln.strip() == "#":
                break
            para.append(ln.strip().lstrip("#").strip())
        block = " ".join(para)
        codes = {int(c) for c in DOTTED_CODE.findall(block)}
    else:
        for ln in rest[1:]:
            if not ln.strip() or ln.strip() == "#":
                break
            if c := INDENTED_CODE.match(ln):
                codes.add(int(c.group(1)))
    assert codes, f"{path.name}: an 'Exit codes' block that lists no code"
    return codes


@cache
def module(name: str):
    return importlib.import_module(name if "." in name else f"scripts.{name}")


def bound_constants(name: str) -> dict[str, int]:
    return {
        k: v
        for k, v in vars(module(name)).items()
        if k.startswith("EXIT_") and isinstance(v, int) and not isinstance(v, bool)
    }


def ints(node: ast.expr | None) -> set[int]:
    """Int literals a returned expression can take: `3`, or `1 if missed else 0`."""
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return {node.value}
    if isinstance(node, ast.IfExp):
        return ints(node.body) | ints(node.orelse)
    return set()


def literal_codes(path: Path) -> set[int]:
    """Ints a script returns from main or exits with (sys.exit, SystemExit, os._exit,
    `exit N`), and argparse's 2 for a usage error."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".sh":
        return {int(c) for c in re.findall(r"\bexit (\d+)\b", text)}
    codes: set[int] = {2} if "argparse.ArgumentParser(" in text else set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return):
                    codes |= ints(sub.value)
        if isinstance(node, ast.Call) and node.args:
            fn = ast.unparse(node.func)
            if fn in ("sys.exit", "SystemExit", "os._exit", "exit"):
                codes |= ints(node.args[0])
    return codes


def implemented_codes(path: Path) -> set[int]:
    codes = literal_codes(path)
    if path.suffix == ".py":
        for name in (path.stem, *DELEGATES.get(path.stem, ())):
            codes |= set(bound_constants(name).values())
    return codes


def own_constants(path: Path) -> set[str]:
    """EXIT_ names a script assigns at module level (not ones it imports)."""
    names: set[str] = set()
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                for n in ast.walk(t):
                    if isinstance(n, ast.Name) and n.id.startswith("EXIT_"):
                        names.add(n.id)
    return names


def scripts_with_a_header_list() -> list[Path]:
    paths = sorted([*SCRIPTS.glob("*.py"), *SCRIPTS.glob("*.sh")])
    return [p for p in paths if documented_codes(p) is not None]


def test_the_scripts_that_document_exit_codes_are_found():
    names = {p.name for p in scripts_with_a_header_list()}
    assert {
        "submit_entry.py",
        "replace_stop.py",
        "close_position.py",
        "coordinator.py",
        "validate_order.py",
        "protection_monitor.py",
        "heartbeat.py",
        "session_clock.py",
        "readme_numbers.py",
    } <= names


def test_every_script_with_its_own_exit_constants_lists_its_codes():
    missing = [
        p.name
        for p in sorted(SCRIPTS.glob("*.py"))
        if own_constants(p) and documented_codes(p) is None
    ]
    assert missing == [], "add an 'Exit codes' block to each script's docstring"


@pytest.mark.parametrize("path", scripts_with_a_header_list(), ids=lambda p: p.name)
def test_every_listed_exit_code_is_one_the_script_can_return(path: Path):
    listed = documented_codes(path)
    assert listed is not None
    missing = listed - implemented_codes(path)
    assert not missing, (
        f"{path.name} lists exit codes {sorted(missing)} that no EXIT_ constant or "
        f"literal exit in it (or in {DELEGATES.get(path.stem, ())}) produces"
    )


@pytest.mark.parametrize(
    "path",
    [p for p in scripts_with_a_header_list() if p.suffix == ".py"],
    ids=lambda p: p.name,
)
def test_every_exit_constant_a_script_binds_is_listed(path: Path):
    listed = documented_codes(path)
    assert listed is not None
    unlisted = {k: v for k, v in bound_constants(path.stem).items() if v not in listed}
    assert not unlisted, f"{path.name} binds {unlisted} but its 'Exit codes' block omits them"


def chunks(text: str) -> list[str]:
    """Paragraphs, with each table row and each list item its own chunk."""
    out: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        item: list[str] = []
        for line in para.splitlines():
            if line.startswith("|") or re.match(r"^(?:- |\d+\. |\* )", line):
                if item:
                    out.append("\n".join(item))
                item = [line]
                if line.startswith("|"):
                    out.append(line)
                    item = []
            else:
                item.append(line)
        if item:
            out.append("\n".join(item))
    return out


def script_codes(name: str) -> set[int]:
    if name == MAKE:
        return MAKE_CODES
    path = SCRIPTS / name
    if not path.exists():
        path = ROOT / "ledger" / name
    if not path.exists():
        # A test or engine module named beside an exit code (`tests/test_replay.py`
        # and `make demo`) has no exits of its own; any other name is a typo or a
        # renamed script, and fails rather than passing as "no codes".
        assert any(next((ROOT / d).rglob(name), None) for d in NOT_SCRIPTS), (
            f"the docs name {name}, which is not in scripts/, ledger/, tests/ or risk_engine/"
        )
        return set()
    listed = documented_codes(path)
    return listed if listed is not None else implemented_codes(path)


def mentions(doc: Path):
    text = doc.read_text(encoding="utf-8")
    for chunk in chunks(text):
        names = set(SCRIPT_NAME.findall(chunk))
        for pattern, scripts in ALIASES.items():
            if re.search(rf"\b(?:{pattern})\b", chunk, re.IGNORECASE):
                names |= set(scripts)
        for m in EXIT_MENTION.finditer(chunk):
            codes = {int(m.group(1)), *map(int, re.findall(r"\d+", m.group(2)))}
            yield m.group(0), codes, names, chunk


def doc_violations(doc: Path, root: Path = ROOT) -> list[str]:
    bad = []
    for said, codes, names, chunk in mentions(doc):
        known = set().union(*(script_codes(n) for n in names)) if names else set()
        if not names or not codes <= known:
            where = " ".join(chunk.split())[:160]
            bad.append(
                f"{doc.relative_to(root)}: '{said}' (scripts named: {sorted(names)}) in: {where}"
            )
    return bad


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_exit_code_in_the_docs_is_one_its_script_lists(doc: Path):
    assert doc_violations(doc) == []


def test_the_docs_check_reads_the_exit_codes_they_state():
    """Guard against a regex that silently matches nothing."""
    counts = {d.name: sum(1 for _ in mentions(d)) for d in DOCS}
    assert counts["ARCHITECTURE.md"] >= 15 and sum(counts.values()) >= 50, counts


def test_the_doc_check_catches_a_wrong_code_and_an_unnamed_script(tmp_path: Path):
    doc = tmp_path / "x.md"
    doc.write_text(
        "`scripts/submit_entry.py` exits 7 on a refusal.\n\n"
        "A refusal is exit 3.\n\n"
        "`scripts/session_clock.py` exits 3 outside the window.\n",
        encoding="utf-8",
    )
    found = [v.split("'")[1] for v in doc_violations(doc, tmp_path)]
    assert found == ["exits 7", "exit 3"]


def test_the_doc_check_holds_make_to_makes_own_codes(tmp_path: Path):
    doc = tmp_path / "x.md"
    doc.write_text(
        "`make demo`, which exits 1 if a ruling drifts.\n\n"
        "If a ruling drifts, `scripts/demo.py` exits 1 and `make demo` exits 2.\n",
        encoding="utf-8",
    )
    found = [v.split("'")[1] for v in doc_violations(doc, tmp_path)]
    assert found == ["exits 1"]


def test_make_demo_exits_2_where_demo_py_exits_1(tmp_path: Path):
    """README.md's drift claim, run as a user runs it: the real Makefile and
    scripts/demo.py over the recorded cases with one ruling drifted."""
    from scripts.demo import DEMO_CASES
    from scripts.replay import CASES_DIR

    make = shutil.which("make")
    if make is None:
        pytest.skip("make is not installed")
    cases = tmp_path / "cases"
    cases.mkdir()
    for name in DEMO_CASES:
        data = json.loads((CASES_DIR / f"{name}.json").read_text(encoding="utf-8"))
        if name == "2026-10-29-lly-stop-distance":
            data["steps"][1]["expect"]["rule"] = "max_positions"
        (cases / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    # The recipe runs `$(PYTHON) scripts/demo.py`; this PYTHON points it at
    # the drifted cases and changes nothing else.
    python = tmp_path / "python"
    python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@" --cases "{cases}"\n')
    python.chmod(0o755)
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("ALPACA", "DATABASE", "STRATEGY"))
    }

    def run(*cmd: str) -> int:
        done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        assert "replay drift: 2026-10-29-lly-stop-distance" in done.stderr, done.stderr
        return done.returncode

    assert run(str(python), "scripts/demo.py") == 1
    assert run(make, "-s", "demo", f"PYTHON={python}") in MAKE_CODES - {0}
    assert script_codes("demo.py") >= {0, 1}
