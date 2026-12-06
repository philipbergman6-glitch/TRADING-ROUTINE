#!/usr/bin/env python3
"""Recover a missed scheduled run (docs/RUNBOOK.md, "Missed scheduled run").

    python3 scripts/rerun_routine.py market-open                     # today's session (New York date)
    python3 scripts/rerun_routine.py market-open --date 2026-11-12
    python3 scripts/rerun_routine.py protection-monitor
    python3 scripts/rerun_routine.py midday --dry-run                # check and print; launch nothing

Run it from the main checkout, the one whose scripts/_env.sh finds the broker
and email credentials. It fetches origin/main, then decides:

  1. The routine's dated commit is already on origin/main (the subject the
     heartbeat matches, e.g. "market-open no-trade 2026-11-13"): it ran.
     Nothing is launched (exit 0, "already_ran"). A second market-open or
     midday on one day is the failure this guard exists for.
  2. A run record for the routine started that day and has no finish line
     (state/events.jsonl, ADR 0012): it is still running, or it died. Nothing
     is launched (exit 3, "unfinished_run"). Wait for it, or close the dead
     run with `python3 scripts/run_record.py --local finish --run <id>
     --incident "<why>"` and run this again.
  3. Otherwise it opens the routine's local twin, `claude "/<routine>"`
     (.claude/commands/<routine>.md), as an interactive Claude Code session:
     the owner approves each broker call, and the twin records its own run
     (--trigger local) and commits the same dated subject.

protection-monitor commits no dated subject and acts only from broker state, so
it skips the checks and dispatches the live workflow on main:
`gh workflow run protection-monitor.yml --ref main -f dry_run=false`. The
workflow's concurrency group queues it behind any run in flight.

A rerun is still judged by every gate: the twin starts with the run record and
the strategy-version gate, and each mutation goes through the coordinator.

Exit codes (JSON on stdout):
    0  launched and the command exited 0, already ran, or --dry-run
    1  the launched command exited non-zero ("command_exit" names its code)
    2  usage (unknown routine, malformed --date)
    3  an unfinished run record for that routine and day; nothing launched
    4  could not tell whether it ran (git fetch or read failed, malformed
       store); nothing launched
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.heartbeat import EXCHANGE_TZ, EXPECTED_DAILY, EXPECTED_FRIDAY, assessment_date  # noqa: E402
from scripts.run_record import fold  # noqa: E402
from scripts.state_store import STATE_FILE, StoreUnavailable, replay  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXIT_OK, EXIT_LAUNCH_FAILED, EXIT_UNFINISHED, EXIT_UNKNOWN = 0, 1, 3, 4
MONITOR = "protection-monitor"
MONITOR_DISPATCH = ["gh", "workflow", "run", "protection-monitor.yml", "--ref", "main", "-f", "dry_run=false"]
# Routine -> subject prefix of the commit it pushes, as the heartbeat matches it.
COMMIT_PREFIX = {"pre-market": EXPECTED_DAILY["pre-market"], "market-open": EXPECTED_DAILY["market-open"],
                 "midday": EXPECTED_DAILY["midday"], "daily-summary": EXPECTED_DAILY["eod"],
                 "weekly-review": EXPECTED_FRIDAY["weekly-review"]}


def _git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=120)
    if done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: exit {done.returncode}: {done.stderr.strip()}")
    return done.stdout


def read_origin_main(day: date) -> tuple[list[str], str]:
    """Commit subjects on origin/main since `day`, and origin/main's state file, freshly fetched."""
    _git("fetch", "--quiet", "origin", "main")
    subjects = _git("log", "origin/main", f"--since={day.isoformat()}T00:00:00Z", "--format=%s").splitlines()
    return [s for s in subjects if s.strip()], _git("show", f"origin/main:{STATE_FILE}")


def run_command(argv: list[str]) -> int:
    try:
        return subprocess.run(argv, cwd=ROOT).returncode
    except FileNotFoundError:
        print(f"{argv[0]}: command not found", file=sys.stderr)
        return 127


def main(argv=None, *, read_sources=read_origin_main, launch=run_command) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("routine", choices=sorted(COMMIT_PREFIX) + [MONITOR])
    parser.add_argument("--date", type=date.fromisoformat, help="YYYY-MM-DD session; default today in New York")
    parser.add_argument("--dry-run", action="store_true", help="check and print the command; launch nothing")
    args = parser.parse_args(argv)
    day = args.date or assessment_date(datetime.now(timezone.utc))
    if args.routine == MONITOR:
        return _launch(args.routine, day, MONITOR_DISPATCH, launch, args.dry_run)
    try:
        subjects, events = read_sources(day)
        runs = fold(replay(events))
    except (RuntimeError, OSError, ValueError, StoreUnavailable) as exc:
        print(json.dumps({"routine": args.routine, "date": str(day), "state": "unknown", "error": str(exc)}))
        return EXIT_UNKNOWN
    prefix = COMMIT_PREFIX[args.routine]
    landed = [s for s in subjects if s.startswith(prefix) and str(day) in s]
    if landed:
        print(json.dumps({"routine": args.routine, "date": str(day), "state": "already_ran", "commit": landed[0]}))
        return EXIT_OK
    unfinished = [r.run for r in runs if r.routine == args.routine and r.ended_at is None
                  and datetime.fromisoformat(r.started_at).astimezone(EXCHANGE_TZ).date() == day]
    if unfinished:
        print(json.dumps({"routine": args.routine, "date": str(day), "state": "unfinished_run", "runs": unfinished,
                          "next": (f"still running: wait for it. Dead: python3 scripts/run_record.py --local finish "
                                   f"--run {unfinished[0]} --incident '<why it died>', then rerun this command")}))
        return EXIT_UNFINISHED
    return _launch(args.routine, day, ["claude", f"/{args.routine}"], launch, args.dry_run)


def _launch(routine: str, day: date, command: list[str], launch, dry_run: bool) -> int:
    if dry_run:
        print(json.dumps({"routine": routine, "date": str(day), "state": "would_launch", "command": command}))
        return EXIT_OK
    rc = launch(command)
    print(json.dumps({"routine": routine, "date": str(day), "state": "launched" if rc == 0 else "launch_failed",
                      "command": command, "command_exit": rc}))
    return EXIT_OK if rc == 0 else EXIT_LAUNCH_FAILED


if __name__ == "__main__":
    sys.exit(main())
