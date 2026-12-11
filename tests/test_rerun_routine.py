"""Missed-run recovery: rerun a routine that did not run today, never one that ran or may still be running."""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from scripts import rerun_routine
from scripts.rerun_routine import (
    EXIT_LAUNCH_FAILED,
    EXIT_OK,
    EXIT_PAST_SESSION,
    EXIT_UNFINISHED,
    EXIT_UNKNOWN,
    EXIT_USAGE,
)

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "state" / "events.jsonl"
# Real run records (state/events.jsonl):
# - 2026-11-12 market-open started 13:33Z and never finished, with no commit (the OP7 gap in
#   docs/scorecard/2026-12-06-baseline/OP.md).
# - 2026-11-13 market-open finished with a buy ("actions").
# - 2026-12-06 daily-summary ran twice locally; both finished "incident" with no broker mutation
#   (STOP at STEP 2 on a reconcile diff, then an undelivered alert).
DEAD_RUN = "market-open-20261112T133336Z-668c3c"
DONE_RUN = "market-open-20261113T151340Z-629878"
STOPPED_RUN = "daily-summary-20261206T092329Z-11edc1"
STOPPED_AGAIN = "daily-summary-20261206T093002Z-bc3f79"
FRI_NOV_13, SAT_DEC_6 = date(2026, 11, 13), date(2026, 12, 6)


def recorded(*runs: str) -> str:
    """The real start/finish lines of these runs, in file order."""
    lines = [
        line
        for line in EVENTS.read_text(encoding="utf-8").splitlines()
        if json.loads(line).get("kind") == "run" and json.loads(line).get("run") in runs
    ]
    assert lines, runs
    return "\n".join(lines) + "\n"


class Launcher:
    def __init__(self, rc=0):
        self.calls, self.rc = [], rc

    def __call__(self, argv):
        self.calls.append(argv)
        return self.rc


def run(argv, capsys, *, today=FRI_NOV_13, subjects=(), events="", launch=None, environ=None):
    launch = launch if launch is not None else Launcher()
    code = rerun_routine.main(
        argv,
        read_sources=lambda day: (list(subjects), events),
        launch=launch,
        today=today,
        environ=environ or {},
    )
    out = capsys.readouterr().out
    return code, (json.loads(out) if out else None), launch


# --- it ran: nothing is launched -------------------------------------------------


def test_a_routine_whose_commit_landed_is_not_run_again(capsys):
    code, report, launch = run(
        ["market-open"],
        capsys,
        subjects=["market-open trades 2026-11-13"],
        events=recorded(DONE_RUN),
    )
    assert (code, report["state"], report["commit"], launch.calls) == (
        EXIT_OK,
        "already_ran",
        "market-open trades 2026-11-13",
        [],
    )


def test_the_daily_summary_is_matched_by_its_eod_snapshot_commit(capsys):
    code, report, launch = run(["daily-summary"], capsys, subjects=["EOD snapshot 2026-11-13"])
    assert (code, report["state"], launch.calls) == (EXIT_OK, "already_ran", [])


def test_a_backfill_commit_that_only_mentions_the_day_is_not_that_days_run(capsys):
    # Real subject on main (b8d8315): written on 2026-12-06, but the session it snapshots is 12-04.
    code, report, _ = run(
        ["daily-summary", "--dry-run"],
        capsys,
        today=SAT_DEC_6,
        subjects=["EOD snapshot 2026-12-04 (backfill written 2026-12-06)"],
    )
    assert (code, report["state"]) == (EXIT_OK, "would_launch")


def test_a_finished_run_whose_commit_never_reached_main_still_counts_as_run(capsys):
    # A local twin's log commit stays in the checkout until pushed, and a cloud push can fail;
    # the run's finish line reaches origin/main through the store either way.
    code, report, launch = run(["market-open"], capsys, events=recorded(DONE_RUN))
    assert (code, report["state"], report["runs"], launch.calls) == (
        EXIT_OK,
        "already_ran",
        [DONE_RUN],
        [],
    )
    assert report["outcomes"] == ["actions"]


def test_a_run_that_stopped_on_an_incident_is_not_rerun_without_naming_it(capsys):
    code, report, launch = run(
        ["daily-summary"], capsys, today=SAT_DEC_6, events=recorded(STOPPED_RUN)
    )
    assert (code, report["state"], launch.calls) == (EXIT_OK, "already_ran", [])
    assert f"--after {STOPPED_RUN}" in report["next"]


# --- it may still be running ---------------------------------------------------------


def test_a_run_that_started_and_never_finished_is_refused_and_named(capsys):
    # It may still be running or it died; either way a second market-open must not start on top of it.
    code, report, launch = run(
        ["market-open"], capsys, today=date(2026, 11, 12), events=recorded(DEAD_RUN)
    )
    assert (code, report["state"], report["runs"], launch.calls) == (
        EXIT_UNFINISHED,
        "unfinished_run",
        [DEAD_RUN],
        [],
    )
    assert f"run_record.py --local finish --run {DEAD_RUN}" in report["next"]
    assert f"--after {DEAD_RUN}" in report["next"]


# --- it did not run: launch -------------------------------------------------------------


def test_a_missed_claude_routine_opens_its_local_twin_for_the_owner(capsys):
    code, report, launch = run(
        ["midday"], capsys, subjects=["market-open trades 2026-11-13"], events=recorded(DONE_RUN)
    )
    assert (code, report["state"], launch.calls) == (EXIT_OK, "launched", [["claude", "/midday"]])


def test_naming_the_latest_run_that_stopped_before_acting_reruns_it(capsys):
    code, report, launch = run(
        ["daily-summary", "--after", STOPPED_AGAIN],
        capsys,
        today=SAT_DEC_6,
        events=recorded(STOPPED_RUN, STOPPED_AGAIN),
    )
    assert (code, report["state"], launch.calls) == (
        EXIT_OK,
        "launched",
        [["claude", "/daily-summary"]],
    )


@pytest.mark.parametrize(
    "routine, after, events, today",
    [
        (
            "daily-summary",
            STOPPED_RUN,
            (STOPPED_RUN, STOPPED_AGAIN),
            SAT_DEC_6,
        ),  # not the latest run that day
        ("market-open", DONE_RUN, (DONE_RUN,), FRI_NOV_13),  # it bought: not a run that stopped
    ],
)
def test_after_refuses_anything_but_the_latest_run_that_stopped_before_acting(
    capsys, routine, after, events, today
):
    code, report, launch = run(
        [routine, "--after", after], capsys, today=today, events=recorded(*events)
    )
    assert (code, report["state"], launch.calls) == (EXIT_USAGE, "after_refused", [])


def test_a_missed_protection_monitor_is_dispatched_live_on_main(capsys):
    # The monitor commits no dated subject; it acts only from broker state, and its
    # concurrency group queues a dispatch behind any run in flight.
    code, report, launch = run(["protection-monitor"], capsys)
    assert (code, report["state"]) == (EXIT_OK, "launched")
    assert launch.calls == [
        ["gh", "workflow", "run", "protection-monitor.yml", "--ref", "main", "-f", "dry_run=false"]
    ]


def test_dry_run_checks_and_prints_the_command_but_launches_nothing(capsys):
    code, report, launch = run(["market-open", "--dry-run"], capsys)
    assert (code, report["state"], report["command"], launch.calls) == (
        EXIT_OK,
        "would_launch",
        ["claude", "/market-open"],
        [],
    )


def test_a_launch_that_fails_fails_the_recovery(capsys):
    code, report, _ = run(["protection-monitor"], capsys, launch=Launcher(rc=1))
    assert (code, report["state"], report["command_exit"]) == (
        EXIT_LAUNCH_FAILED,
        "launch_failed",
        1,
    )


# --- a past session is checked, never launched ---------------------------------------


def test_a_past_session_that_was_missed_is_reported_not_rerun_as_today(capsys):
    # The twin stamps its run with today's date: launching it would run today's market-open,
    # whether or not today's already ran.
    code, report, launch = run(["market-open", "--date", "2026-11-10"], capsys, today=FRI_NOV_13)
    assert (code, report["state"], launch.calls) == (EXIT_PAST_SESSION, "missed_past_session", [])


def test_a_past_session_that_ran_is_reported_as_run(capsys):
    code, report, _ = run(
        ["market-open", "--date", "2026-11-13"],
        capsys,
        today=date(2026, 11, 16),
        events=recorded(DONE_RUN),
    )
    assert (code, report["state"]) == (EXIT_OK, "already_ran")


# --- usage and unknown state ---------------------------------------------------------------


@pytest.mark.parametrize(
    "argv, today, environ",
    [
        (["nightly"], FRI_NOV_13, {}),
        (["midday", "--date", "2026-13-01"], FRI_NOV_13, {}),
        (
            ["protection-monitor", "--date", "2026-11-12"],
            FRI_NOV_13,
            {},
        ),  # a dispatch acts now, never on a past day
        (["weekly-review"], date(2026, 11, 12), {}),  # weekly review runs on Fridays
        (["midday"], FRI_NOV_13, {"ALPACA_PROFILE": "drill"}),  # production routines only
    ],
)
def test_usage_errors_launch_nothing(capsys, argv, today, environ):
    launch = Launcher()
    with pytest.raises(SystemExit) as exc:
        rerun_routine.main(
            argv, read_sources=lambda day: ([], ""), launch=launch, today=today, environ=environ
        )
    assert (exc.value.code, launch.calls) == (EXIT_USAGE, [])


@pytest.mark.parametrize(
    "failure", [RuntimeError("git fetch origin main failed: exit 128"), OSError("git not found")]
)
def test_when_it_cannot_tell_whether_the_routine_ran_it_launches_nothing(capsys, failure):
    def unreadable(day):
        raise failure

    launch = Launcher()
    code = rerun_routine.main(
        ["market-open"], read_sources=unreadable, launch=launch, today=FRI_NOV_13, environ={}
    )
    report = json.loads(capsys.readouterr().out)
    assert (code, report["state"], launch.calls) == (EXIT_UNKNOWN, "unknown", [])
    assert str(failure) in report["error"]


def test_a_malformed_store_is_unknown_not_a_launch(capsys):
    code, report, launch = run(["market-open"], capsys, events='{"kind": "run"}\n')
    assert (code, report["state"], launch.calls) == (EXIT_UNKNOWN, "unknown", [])


# --- docs/RUNBOOK.md names this script, and only scripts that exist ----------------

RUNBOOK = ROOT / "docs" / "RUNBOOK.md"


def missed_run_entry() -> str:
    text = RUNBOOK.read_text(encoding="utf-8")
    return text.split("## Missed scheduled run\n", 1)[1].split("\n## ", 1)[0]


@pytest.mark.parametrize("routine", sorted(rerun_routine.COMMIT_PREFIX) + [rerun_routine.MONITOR])
def test_the_runbook_covers_every_scheduled_run_this_script_recovers(routine):
    entry = missed_run_entry()
    assert f"| {routine} |" in entry
    assert "python3 scripts/rerun_routine.py" in entry


def test_every_script_the_runbook_names_exists():
    named = set(
        re.findall(r"scripts/[A-Za-z0-9_./-]+\.(?:py|sh)", RUNBOOK.read_text(encoding="utf-8"))
    )
    assert "scripts/rerun_routine.py" in named
    assert [s for s in sorted(named) if not (ROOT / s).is_file()] == []
