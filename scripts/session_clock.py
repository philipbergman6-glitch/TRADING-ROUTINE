#!/usr/bin/env python3
"""Session clock guard: is this routine inside its window on the exchange's own clock?

    python3 scripts/session_clock.py market-open      # exit 0 only while the market is open
    python3 scripts/session_clock.py daily-summary    # exit 0 only once no session remains today

The cloud triggers are UTC cron, and daylight saving moves the exchange under
them (#303): after DST ended on 2026-11-01, market-open fired at 08:3x ET,
before the 09:30 open, and daily-summary at 15:0x ET, before the 16:00 close,
every weekday until the triggers were moved on 2026-12-08. A trigger set for
the wrong offset must not be able to place pre-open orders or write a
pre-close EOD snapshot, so the routines ask the broker's clock (ADR 0016)
(`scripts/alpaca.sh clock`, GET /v2/clock) and refuse outside their window.

Windows, from the clock's `timestamp`, `is_open`, `next_open` and `next_close`:
  market-open    the market is open (`is_open`).
  daily-summary  the market is closed and the next open is on a later New York
                 date: today's session has closed (early closes included), or
                 there is none today (weekend, holiday). Refused while open
                 and before today's open.

One line on stdout, quoted by the routine into its email and run record.

Exit codes:
    0  inside the window: carry on
    2  usage (unknown routine)
    3  outside the window: REFUSED, the routine stops and records an incident
    4  the clock could not be read or is malformed: the routine stops
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, time
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
EXIT_INSIDE, EXIT_USAGE, EXIT_OUTSIDE, EXIT_UNAVAILABLE = 0, 2, 3, 4
EXCHANGE_TZ = ZoneInfo("America/New_York")
# The routines with a session window, and the New York time each is meant to start
# (heartbeat.py builds the cron a DST changeover needs from these).
WINDOW_TARGET_ET = {"market-open": time(9, 30), "daily-summary": time(16, 0)}
ROUTINES = tuple(WINDOW_TARGET_ET)


@dataclass(frozen=True)
class WindowCheck:
    inside: bool
    reason: str


def _stamp(clock: dict, key: str) -> datetime:
    raw = clock.get(key)
    if not isinstance(raw, str):
        raise ValueError(f"clock {key} is not a string: {raw!r}")
    try:
        stamp = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"clock {key} is not an ISO timestamp: {raw!r}") from exc
    if stamp.tzinfo is None:
        raise ValueError(f"clock {key} has no UTC offset: {raw!r}")
    return stamp.astimezone(EXCHANGE_TZ)


def _minutes(later: datetime, now: datetime) -> int:
    return math.ceil((later - now).total_seconds() / 60)


def check(routine: str, clock: Any) -> WindowCheck:
    """Pure: is `routine` inside its window at the broker clock `clock` (/v2/clock)."""
    if routine not in ROUTINES:
        raise ValueError(f"no session window for routine {routine!r} (one of {ROUTINES})")
    if not isinstance(clock, dict):
        raise ValueError(f"clock is not an object: {clock!r}")
    is_open = clock.get("is_open")
    if not isinstance(is_open, bool):
        raise ValueError(f"clock is_open is not a boolean: {is_open!r}")
    now = _stamp(clock, "timestamp")
    next_open = _stamp(clock, "next_open")
    next_close = _stamp(clock, "next_close")
    opens_today = not is_open and next_open.date() == now.date()

    if routine == "market-open":
        if is_open:
            return WindowCheck(True, f"market open until {next_close:%H:%M} ET")
        if opens_today:
            return WindowCheck(
                False,
                f"pre-open: the session opens at {next_open:%H:%M} ET, "
                f"in {_minutes(next_open, now)} min",
            )
        return WindowCheck(False, f"market closed: next open {next_open:%Y-%m-%d %H:%M} ET")

    if is_open:
        return WindowCheck(
            False,
            f"session open: it closes at {next_close:%H:%M} ET, in {_minutes(next_close, now)} min",
        )
    if opens_today:
        return WindowCheck(
            False, f"pre-open: today's session opens at {next_open:%H:%M} ET and has not closed"
        )
    return WindowCheck(True, f"no session left today; next open {next_open:%Y-%m-%d %H:%M} ET")


def read_clock(run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> Any:
    """GET /v2/clock through the wrapper; raises RuntimeError when it cannot be read."""
    out = run(
        ["bash", str(ROOT / "scripts" / "alpaca.sh"), "clock"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if out.returncode != 0:
        raise RuntimeError(f"alpaca.sh clock exit {out.returncode}: {out.stderr.strip()[:200]}")
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"alpaca.sh clock printed no JSON: {out.stdout[:200]!r}") from exc


def main(
    argv: list[str] | None = None,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("routine", choices=ROUTINES)
    args = parser.parse_args(argv)
    head = f"session clock {args.routine}"
    try:
        clock = read_clock(run)
        window = check(args.routine, clock)
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"{head}: UNAVAILABLE, {exc}")
        return EXIT_UNAVAILABLE
    if window.inside:
        print(f"{head}: inside window, {window.reason} (broker clock {clock['timestamp']})")
        return EXIT_INSIDE
    print(f"{head}: REFUSED, {window.reason} (broker clock {clock['timestamp']})")
    return EXIT_OUTSIDE


if __name__ == "__main__":
    sys.exit(main())
