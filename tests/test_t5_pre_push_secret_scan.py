"""T5 (#280): every routine that pushes scans its staged diff for secrets
(scripts/scan_staged.sh) after `git add` and before `git commit` / `git push`,
and its local twin in .claude/commands/ carries the same step."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCAN = "bash scripts/scan_staged.sh"
PUSHING = sorted(
    p
    for p in (REPO / "routines").glob("*.md")
    if re.search(r"^git push ", p.read_text(), re.MULTILINE)
)


def test_the_five_cloud_routines_push():
    assert [p.stem for p in PUSHING] == [
        "daily-summary",
        "market-open",
        "midday",
        "pre-market",
        "weekly-review",
    ]


@pytest.mark.parametrize("routine", PUSHING, ids=lambda p: p.stem)
def test_routine_scans_between_add_and_commit(routine):
    lines = routine.read_text().splitlines()

    def last(prefix):
        found = [i for i, line in enumerate(lines) if line.startswith(prefix)]
        assert found, f"{routine.name}: no line starting {prefix!r}"
        return found[-1]

    add, scan, commit, push = (
        last("git add "),
        last(SCAN),
        last("git commit "),
        last("git push "),
    )
    assert add < scan < commit < push, routine.name
    assert "no push" in lines[scan] and "exit 1" in lines[scan] and "exit 3" in lines[scan]


@pytest.mark.parametrize("routine", PUSHING, ids=lambda p: p.stem)
def test_local_twin_carries_the_scan(routine):
    twin = REPO / ".claude" / "commands" / routine.name
    text = twin.read_text()
    assert SCAN in text, twin
    push = re.search(r"^git push ", text, re.MULTILINE)
    if push:
        assert text.index(SCAN) < push.start(), twin
