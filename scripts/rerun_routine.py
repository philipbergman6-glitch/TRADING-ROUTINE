#!/usr/bin/env python3
"""Recover a missed scheduled run (docs/RUNBOOK.md, "Missed scheduled run").

    python3 scripts/rerun_routine.py market-open                     # today's session (New York date)
    python3 scripts/rerun_routine.py midday --dry-run                # check and print; launch nothing
    python3 scripts/rerun_routine.py daily-summary --after <run id>  # rerun after a run that stopped on an incident
    python3 scripts/rerun_routine.py market-open --date 2026-11-12   # check a past session; never launches
    python3 scripts/rerun_routine.py protection-monitor

Run it from the main checkout, the one whose scripts/_env.sh finds the broker
and email credentials. For a Claude routine it fetches origin/main, then
decides in this order:

  1. The routine's dated commit is on origin/main (the subject the heartbeat
     matches, e.g. "market-open no-trade 2026-11-13"): it ran. Exit 0,
     "already_ran", nothing launched.
  2. A run record for the routine started that day without a finish line
     (state/events.jsonl, ADR 0012): it is still running, or it died. Exit 3,
     "unfinished_run", nothing launched. Wait for it, or close the dead run
     with `python3 scripts/run_record.py --local finish --run <id>
     --incident "<why>"` and run this again.
  3. A run record for the routine finished that day: it ran, even if its
     commit never reached main (a local twin's log commit stays in the
     checkout until pushed; a cloud push can fail). Exit 0, "already_ran".
     One exception, which the owner names: when the day's latest run
     finished on an incident having made no broker mutation (it stopped
     before acting), `--after <that run id>` reruns it once the cause is
     fixed. Any other --after is exit 2, "after_refused".
  4. The session is a past day: exit 5, "missed_past_session", nothing
     launched. The local twin stamps its run with today's date, so it cannot
     stand in for a past session; record the gap as an incident instead.
  5. Otherwise it opens the routine's local twin, `claude "/<routine>"`
     (.claude/commands/<routine>.md), as an interactive Claude Code session:
     the owner approves each broker call, and the twin records its own run
     (--trigger local) through the dedicated store clone.

protection-monitor commits no dated subject and acts only from broker state, so
it skips the checks and dispatches the live workflow on main:
`gh workflow run protection-monitor.yml --ref main -f dry_run=false`. The
workflow's concurrency group queues it behind any run in flight. A dispatch
acts now, so --date is refused for it.

A rerun is still judged by every gate: the twin starts with the run record and
the strategy-version gate, and each mutation goes through the coordinator.
Production routines only: ALPACA_PROFILE=drill is refused.

Exit codes (JSON on stdout, except usage errors):
    0  launched and the command exited 0, already ran, or --dry-run
    1  the launched command exited non-zero ("command_exit" names its code)
    2  usage: unknown routine, malformed --date, --date for the monitor,
       weekly-review on a day that is not a Friday, the drill profile, or an
       --after that does not name the day's latest run that stopped before acting
    3  an unfinished run record for that routine and day; nothing launched
    4  could not tell whether it ran (git fetch or read failed, malformed
       store); nothing launched
    5  a past session was missed; nothing launched
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.heartbeat import EXCHANGE_TZ, EXPECTED_DAILY, EXPECTED_FRIDAY, assessment_date  # noqa: E402
from scripts.run_record import CLAUDE_ROUTINES, MONITOR, fold  # noqa: E402
from scripts.state_store import STATE_FILE, StoreUnavailable, replay  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXIT_OK, EXIT_LAUNCH_FAILED, EXIT_USAGE, EXIT_UNFINISHED, EXIT_UNKNOWN, EXIT_PAST_SESSION = (
    0,
    1,
    2,
    3,
    4,
    5,
)
MONITOR_DISPATCH = [
    "gh",
    "workflow",
    "run",
    "protection-monitor.yml",
    "--ref",
    "main",
    "-f",
    "dry_run=false",
]
# Routine -> subject prefix of the commit it pushes, as the heartbeat matches it (daily-summary is its "eod").
COMMIT_PREFIX = {
    "pre-market": EXPECTED_DAILY["pre-market"],
    "market-open": EXPECTED_DAILY["market-open"],
    "midday": EXPECTED_DAILY["midday"],
    "daily-summary": EXPECTED_DAILY["eod"],
    "weekly-review": EXPECTED_FRIDAY["weekly-review"],
}
assert set(COMMIT_PREFIX) == CLAUDE_ROUTINES, "every Claude routine needs its commit prefix"
FRIDAY = 4
SESSION_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def session_of(subject: str, prefix: str) -> str | None:
    """The session a routine commit is for: the first date in its subject. A backfill written
    later names its session first ("EOD snapshot 2026-12-04 (backfill written 2026-12-06)")."""
    if not subject.startswith(prefix):
        return None
    found = SESSION_DATE.search(subject)
    return found.group(0) if found else None


def _git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=120)
    if done.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed: exit {done.returncode}: {done.stderr.strip()}"
        )
    return done.stdout


def read_origin_main(day: date) -> tuple[list[str], str]:
    """Commit subjects on origin/main since `day`, and origin/main's state file, freshly fetched."""
    _git("fetch", "--quiet", "origin", "main")
    subjects = _git(
        "log", "origin/main", f"--since={day.isoformat()}T00:00:00Z", "--format=%s"
    ).splitlines()
    return [s for s in subjects if s.strip()], _git("show", f"origin/main:{STATE_FILE}")


def run_command(argv: list[str]) -> int:
    try:
        return subprocess.run(argv, cwd=ROOT).returncode
    except FileNotFoundError:
        print(f"{argv[0]}: command not found", file=sys.stderr)
        return 127


def main(
    argv=None,
    *,
    read_sources=read_origin_main,
    launch=run_command,
    today: date | None = None,
    environ=None,
) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("routine", choices=sorted(COMMIT_PREFIX) + [MONITOR])
    parser.add_argument(
        "--date", type=date.fromisoformat, help="YYYY-MM-DD session; default today in New York"
    )
    parser.add_argument(
        "--after",
        metavar="RUN_ID",
        help="the day's latest run, which stopped on an incident before acting",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="check and print the command; launch nothing"
    )
    args = parser.parse_args(argv)
    environ = os.environ if environ is None else environ
    today = today or assessment_date(datetime.now(timezone.utc))
    day = args.date or today
    if (environ.get("ALPACA_PROFILE") or "production") != "production":
        parser.error("production routines only; unset ALPACA_PROFILE")
    if args.routine == MONITOR:
        if day != today:
            parser.error(
                "protection-monitor: a dispatch acts now; --date names no past monitor run"
            )
        return _launch(args.routine, day, MONITOR_DISPATCH, launch, args.dry_run)
    if args.routine == "weekly-review" and day.weekday() != FRIDAY:
        parser.error(f"weekly-review runs on Fridays; {day} is not one")

    def report(state: str, code: int, **fields) -> int:
        print(json.dumps({"routine": args.routine, "date": str(day), "state": state, **fields}))
        return code

    try:
        subjects, events = read_sources(day)
        runs = [
            r
            for r in fold(replay(events))
            if r.routine == args.routine
            and datetime.fromisoformat(r.started_at).astimezone(EXCHANGE_TZ).date() == day
        ]
    except (RuntimeError, OSError, ValueError, StoreUnavailable) as exc:
        return report("unknown", EXIT_UNKNOWN, error=str(exc))
    landed = [s for s in subjects if session_of(s, COMMIT_PREFIX[args.routine]) == str(day)]
    if landed:
        return report("already_ran", EXIT_OK, commit=landed[0])
    unfinished = [r.run for r in runs if r.ended_at is None]
    if unfinished:
        return report(
            "unfinished_run",
            EXIT_UNFINISHED,
            runs=unfinished,
            next=(
                f"still running: wait for it. Dead: python3 scripts/run_record.py --local finish "
                f"--run {unfinished[0]} --incident '<why it died>', then rerun with --after {unfinished[0]}"
            ),
        )
    latest = runs[-1] if runs else None
    stopped = latest is not None and latest.outcome == "incident" and not latest.actions
    if args.after is not None and not (stopped and latest.run == args.after):
        return report(
            "after_refused",
            EXIT_USAGE,
            after=args.after,
            latest=latest and latest.run,
            reason="--after must name the day's latest run, finished on an incident with no broker mutation",
        )
    if runs and args.after is None:
        return report(
            "already_ran",
            EXIT_OK,
            runs=[r.run for r in runs],
            outcomes=[r.outcome for r in runs],
            next=(
                f"it stopped before acting: once the cause is fixed, rerun with --after {latest.run}"
                if stopped
                else "nothing to recover"
            ),
        )
    if day != today:
        return report(
            "missed_past_session",
            EXIT_PAST_SESSION,
            next="the local twin runs as today and cannot stand in for a past session; record the gap "
            "as an incident",
        )
    return _launch(args.routine, day, ["claude", f"/{args.routine}"], launch, args.dry_run)


def _launch(routine: str, day: date, command: list[str], launch, dry_run: bool) -> int:
    fields = {"routine": routine, "date": str(day), "command": command}
    if dry_run:
        print(json.dumps({**fields, "state": "would_launch"}))
        return EXIT_OK
    rc = launch(command)
    print(
        json.dumps(
            {**fields, "state": "launched" if rc == 0 else "launch_failed", "command_exit": rc}
        )
    )
    return EXIT_OK if rc == 0 else EXIT_LAUNCH_FAILED


if __name__ == "__main__":
    sys.exit(main())
