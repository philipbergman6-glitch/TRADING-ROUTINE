"""Routine push guard (#280): a routine-authored commit on main that touches code,
the rulebook or its pins writes a trading halt into the committed state store,
and the strategy-version gate then refuses until the owner clears it.

Offline: a local bare repository plays origin (as in tests/store_support.py)."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from scripts import routine_push_guard as guard
from scripts import strategy_version as sv
from scripts.state_store import STATE_FILE, StateStore, encode, new_event
from scripts.trading_halt import CLEAR_KIND, HALT_KIND, active_halts

ROUTINE = {"name": "Claude", "email": "noreply@anthropic.com"}  # observed on c2d69fd
OWNER = {"name": "owner", "email": "owner@example.invalid"}
V11_DOC = "# Strategy\n- Active strategy version: v1.1\n"
PINS = {"active": "v1.1", "v1.1": {"sha256": sv.rulebook_sha256(V11_DOC)}}


def git(*args, cwd, env=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=env
    ).stdout


@pytest.fixture
def repo(tmp_path):
    bare = tmp_path / "origin.git"
    git("init", "-q", "--bare", "-b", "main", str(bare), cwd=tmp_path)
    work = tmp_path / "work"
    git("clone", "-q", str(bare), str(work), cwd=tmp_path)
    git("config", "user.name", OWNER["name"], cwd=work)
    git("config", "user.email", OWNER["email"], cwd=work)
    git("checkout", "-q", "-b", "main", cwd=work)
    commit(work, OWNER, "seed", {"README.md": "seed\n", STATE_FILE: ""})
    return work


def commit(work: Path, who: dict, subject: str, files: dict[str, str]) -> str:
    """Commit `files` as `who` (author and committer) and push to origin main."""
    git("pull", "-q", "--rebase", "origin", "main", cwd=work) if _has_remote_main(work) else None
    for path, text in files.items():
        target = work / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        git("add", path, cwd=work)
    ident = {
        "GIT_AUTHOR_NAME": who["name"],
        "GIT_AUTHOR_EMAIL": who["email"],
        "GIT_COMMITTER_NAME": who["name"],
        "GIT_COMMITTER_EMAIL": who["email"],
    }
    import os

    git("commit", "-q", "-m", subject, cwd=work, env={**os.environ, **ident})
    git("push", "-q", "origin", "HEAD:main", cwd=work)
    return git("rev-parse", "HEAD", cwd=work).strip()


def _has_remote_main(work: Path) -> bool:
    return bool(git("ls-remote", "origin", "main", cwd=work).strip())


def append_state(work: Path, who: dict, subject: str, event: dict) -> str:
    git("pull", "-q", "--rebase", "origin", "main", cwd=work)
    text = (work / STATE_FILE).read_text() + encode(event)
    return commit(work, who, subject, {STATE_FILE: text})


def tip(work: Path) -> str:
    git("fetch", "-q", "origin", "main", cwd=work)
    return git("rev-parse", "FETCH_HEAD", cwd=work).strip()


def events(work: Path) -> list[dict]:
    return StateStore(work).fetch().events


def scan(work: Path, baseline: str) -> guard.Result:
    return guard.scan(StateStore(work), baseline=baseline, writer="routine-push-guard-test")


def test_routine_commit_touching_the_pin_file_halts_trading_and_the_gate_refuses(repo):
    baseline = tip(repo)
    sha = commit(
        repo, ROUTINE, "pre-market research 2026-12-11", {"docs/rulebook-pins.json": "{}\n"}
    )

    result = scan(repo, baseline)

    assert result.tripped and [c["sha"] for c in result.halt["commits"]] == [sha]
    assert result.halt["commits"][0]["reasons"] == ["docs/rulebook-pins.json"]
    stored = events(repo)
    assert [e["id"] for e in active_halts(stored)] == [result.halt["id"]]
    binding = sv.bind({"STRATEGY_VERSION": "v1"}, pins=PINS, text=V11_DOC, events=stored)
    assert binding.error.startswith("TRADING HALTED") and sha[:12] in binding.error


@pytest.mark.parametrize(
    "path",
    [
        "memory/TRADING-STRATEGY.md",
        "risk_engine/engine.py",
        "scripts/validate_mutation.py",
        ".github/workflows/tests.yml",
        "routines/market-open.md",
        ".claude/commands/trade.md",
    ],
)
def test_each_guarded_path_trips(repo, path):
    baseline = tip(repo)
    commit(repo, ROUTINE, "midday scan", {path: "changed\n"})
    assert scan(repo, baseline).halt["commits"][0]["reasons"] == [path]


def test_routine_log_commits_and_owner_code_commits_pass(repo):
    baseline = tip(repo)
    commit(
        repo, ROUTINE, "EOD snapshot", {"memory/TRADE-LOG.md": "x\n", "data/broker/a.json": "{}"}
    )
    commit(repo, OWNER, "fix the gate", {"scripts/strategy_version.py": "# owner\n"})
    append_state(repo, ROUTINE, "state: run-start [skip ci]", new_event("run-start", "r", run="1"))

    result = scan(repo, baseline)

    assert not result.tripped and result.halt is None
    assert active_halts(events(repo)) == []


def test_commits_at_or_before_the_baseline_are_not_rescanned(repo):
    commit(repo, ROUTINE, "weekly review 2026-09-25", {"memory/TRADING-STRATEGY.md": "old\n"})
    assert not scan(repo, tip(repo)).tripped


def test_a_rescan_does_not_halt_the_same_commit_twice(repo):
    baseline = tip(repo)
    commit(repo, ROUTINE, "midday scan", {"scripts/x.py": "x\n"})
    first = scan(repo, baseline)
    again = scan(repo, baseline)
    assert first.tripped and not again.tripped
    assert [e["id"] for e in again.active] == [first.halt["id"]]
    assert sum(e["kind"] == HALT_KIND for e in events(repo)) == 1


def test_owner_clear_lifts_the_halt_and_later_commits_are_scanned_again(repo):
    baseline = tip(repo)
    commit(repo, ROUTINE, "midday scan", {"scripts/x.py": "x\n"})
    halt = scan(repo, baseline).halt

    guard.clear(StateStore(repo), halt["id"], reason="reviewed: intended", writer="owner-local")
    stored = events(repo)
    assert active_halts(stored) == []
    assert sv.bind({"STRATEGY_VERSION": "v1"}, pins=PINS, text=V11_DOC, events=stored).error is None
    assert not scan(repo, baseline).tripped  # a cleared commit is not halted again

    later = commit(repo, ROUTINE, "market-open", {"risk_engine/engine.py": "weaker\n"})
    assert [c["sha"] for c in scan(repo, baseline).halt["commits"]] == [later]


def test_clear_refuses_an_unknown_or_already_cleared_halt(repo):
    baseline = tip(repo)
    commit(repo, ROUTINE, "midday scan", {"scripts/x.py": "x\n"})
    halt = scan(repo, baseline).halt
    with pytest.raises(ValueError, match="no active halt"):
        guard.clear(StateStore(repo), "f" * 32, reason="r", writer="owner-local")
    guard.clear(StateStore(repo), halt["id"], reason="r", writer="owner-local")
    with pytest.raises(ValueError, match="no active halt"):
        guard.clear(StateStore(repo), halt["id"], reason="r", writer="owner-local")
    with pytest.raises(ValueError, match="reason"):
        guard.clear(StateStore(repo), halt["id"], reason=" ", writer="owner-local")


def test_a_routine_writing_its_own_clear_trips_the_guard(repo):
    baseline = tip(repo)
    commit(repo, ROUTINE, "midday scan", {"scripts/x.py": "x\n"})
    halt = scan(repo, baseline).halt
    forged = new_event(CLEAR_KIND, "midday-1", halt=halt["id"], reason="ok")
    sha = append_state(repo, ROUTINE, "state: midday [skip ci]", forged)

    result = scan(repo, baseline)

    assert result.tripped and result.halt["commits"][0]["sha"] == sha
    assert "trading-halt-clear" in result.halt["commits"][0]["reasons"][0]


def test_a_routine_removing_state_lines_trips_the_guard(repo):
    append_state(repo, OWNER, "state: one", new_event("run-start", "r", run="1"))
    baseline = tip(repo)
    sha = commit(repo, ROUTINE, "state: rewrite [skip ci]", {STATE_FILE: ""})
    result = scan(repo, baseline)
    assert result.halt["commits"][0]["sha"] == sha
    assert "removed" in result.halt["commits"][0]["reasons"][0]


def test_a_baseline_that_is_not_on_main_is_refused(repo):
    with pytest.raises(ValueError, match="not an ancestor"):
        scan(repo, "0" * 40)


@pytest.mark.parametrize("found,code", [(False, guard.EXIT_OK), (True, guard.EXIT_TRIPPED)])
def test_cli_exit_codes(repo, monkeypatch, capsys, found, code):
    monkeypatch.setattr(guard, "BASELINE", tip(repo))
    path = "scripts/x.py" if found else "memory/TRADE-LOG.md"
    commit(repo, ROUTINE, "midday scan", {path: "x\n"})
    assert guard.main(["--repo", str(repo), "scan", "--writer", "routine-push-guard-1"]) == code
    out = json.loads(capsys.readouterr().out)
    assert out["tripped"] is found


REPO = Path(__file__).resolve().parent.parent


def test_workflow_scans_main_on_push_and_on_a_schedule_and_the_heartbeat_watches_it():
    text = (REPO / ".github/workflows/routine-push-guard.yml").read_text()
    assert "on:\n  push:\n    branches: [main]\n  schedule:\n    - cron:" in text
    assert "permissions:\n  contents: write\n" in text
    assert "fetch-depth: 0" in text and "ref: main" in text
    assert "python3 scripts/routine_push_guard.py scan --writer" in text
    heartbeat = (REPO / ".github/workflows/heartbeat.yml").read_text()
    assert re.search(r"workflows: \[[^\]]*\broutine-push-guard\b", heartbeat)


def test_baseline_is_a_full_sha():
    # CI checks out depth 1, so ancestry is enforced at scan time (exit 2), not here.
    assert re.fullmatch(r"[0-9a-f]{40}", guard.BASELINE)
