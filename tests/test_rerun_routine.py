"""Missed-run recovery: rerun a routine that did not land, never one that did or may still be running."""
from datetime import date
import json
from pathlib import Path
import re

import pytest

from scripts import rerun_routine

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "state" / "events.jsonl"
# Real run records (state/events.jsonl): the 2026-11-12 market-open started and never finished
# (the OP7 gap in docs/scorecard/2026-12-06-baseline/OP.md); 2026-11-13's ran to its finish.
DEAD_RUN = "market-open-20261112T133336Z-668c3c"
DONE_RUN = "market-open-20261113T151340Z-629878"


def recorded(*runs: str) -> str:
    """The real start/finish lines of these runs, in file order."""
    lines = [line for line in EVENTS.read_text(encoding="utf-8").splitlines()
             if json.loads(line).get("kind") == "run" and json.loads(line).get("run") in runs]
    assert lines, runs
    return "\n".join(lines) + "\n"


class Launcher:
    def __init__(self, rc=0):
        self.calls, self.rc = [], rc

    def __call__(self, argv):
        self.calls.append(argv)
        return self.rc


def run(argv, *, subjects=(), events="", launch=None, capsys=None):
    launch = launch if launch is not None else Launcher()
    code = rerun_routine.main(argv, read_sources=lambda day: (list(subjects), events), launch=launch)
    report = json.loads(capsys.readouterr().out) if capsys else None
    return code, report, launch


def test_a_routine_whose_commit_landed_is_not_run_again(capsys):
    code, report, launch = run(["market-open", "--date", "2026-11-13"],
                               subjects=["market-open trades 2026-11-13", "midday scan 2026-11-13"],
                               events=recorded(DONE_RUN), capsys=capsys)
    assert code == 0
    assert report["state"] == "already_ran"
    assert report["commit"] == "market-open trades 2026-11-13"
    assert launch.calls == []


def test_a_missed_claude_routine_opens_its_local_twin_for_the_owner(capsys):
    code, report, launch = run(["midday", "--date", "2026-11-13"],
                               subjects=["market-open trades 2026-11-13"], events=recorded(DONE_RUN), capsys=capsys)
    assert code == 0
    assert report["state"] == "launched"
    assert launch.calls == [["claude", "/midday"]]


def test_a_run_that_started_and_never_finished_is_refused_and_named(capsys):
    # 2026-11-12: market-open started 13:33Z, no finish line, no commit. It may still be
    # running or it died; either way a second market-open must not start on top of it.
    code, report, launch = run(["market-open", "--date", "2026-11-12"], events=recorded(DEAD_RUN), capsys=capsys)
    assert code == 3
    assert report["state"] == "unfinished_run"
    assert report["runs"] == [DEAD_RUN]
    assert f"run_record.py --local finish --run {DEAD_RUN}" in report["next"]
    assert launch.calls == []


def test_a_missed_protection_monitor_is_dispatched_live_on_main(capsys):
    # The monitor commits no dated subject; it acts only from broker state, and its
    # concurrency group queues a dispatch behind any run in flight.
    code, report, launch = run(["protection-monitor", "--date", "2026-11-23"], capsys=capsys)
    assert code == 0
    assert report["state"] == "launched"
    assert launch.calls == [["gh", "workflow", "run", "protection-monitor.yml", "--ref", "main", "-f", "dry_run=false"]]


def test_dry_run_checks_and_prints_the_command_but_launches_nothing(capsys):
    code, report, launch = run(["market-open", "--date", "2026-11-13", "--dry-run"], capsys=capsys)
    assert code == 0
    assert report["state"] == "would_launch"
    assert report["command"] == ["claude", "/market-open"]
    assert launch.calls == []


def test_a_launch_that_fails_fails_the_recovery(capsys):
    code, report, _ = run(["protection-monitor", "--date", "2026-11-23"], launch=Launcher(rc=1), capsys=capsys)
    assert code == 1
    assert report["state"] == "launch_failed"
    assert report["command_exit"] == 1


@pytest.mark.parametrize("failure", [RuntimeError("git fetch origin main failed: exit 128"),
                                     OSError("git not found")])
def test_when_it_cannot_tell_whether_the_routine_ran_it_launches_nothing(capsys, failure):
    def unreadable(day):
        raise failure
    launch = Launcher()
    code = rerun_routine.main(["market-open", "--date", "2026-11-13"], read_sources=unreadable, launch=launch)
    report = json.loads(capsys.readouterr().out)
    assert (code, report["state"], launch.calls) == (4, "unknown", [])
    assert str(failure) in report["error"]


def test_a_malformed_store_is_unknown_not_a_launch(capsys):
    code, report, launch = run(["market-open", "--date", "2026-11-13"], events='{"kind": "run"}\n', capsys=capsys)
    assert (code, report["state"], launch.calls) == (4, "unknown", [])


# --- docs/RUNBOOK.md names this script, and only scripts that exist ----------------

RUNBOOK = ROOT / "docs" / "RUNBOOK.md"


def missed_run_entry() -> str:
    text = RUNBOOK.read_text(encoding="utf-8")
    return text.split("## Missed scheduled run\n", 1)[1].split("\n## ", 1)[0]


@pytest.mark.parametrize("routine", sorted(rerun_routine.COMMIT_PREFIX) + [rerun_routine.MONITOR])
def test_the_runbook_covers_every_routine_this_script_recovers(routine):
    entry = missed_run_entry()
    assert f"| {routine} |" in entry
    assert "python3 scripts/rerun_routine.py" in entry


def test_every_script_the_runbook_names_exists():
    named = set(re.findall(r"scripts/[A-Za-z0-9_./-]+\.(?:py|sh)", RUNBOOK.read_text(encoding="utf-8")))
    assert "scripts/rerun_routine.py" in named
    assert [s for s in sorted(named) if not (ROOT / s).is_file()] == []
