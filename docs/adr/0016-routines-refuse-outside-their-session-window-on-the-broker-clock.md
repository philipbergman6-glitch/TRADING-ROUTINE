# 0016. Routines refuse outside their session window on the broker's clock

Date: 2026-12-08. Status: accepted.
Wayfinder ticket #303 (map #236).

## Context

The five Claude routines start from cloud triggers, which are UTC cron. New
York moves between UTC-4 (EDT) and UTC-5 (EST) twice a year, so a trigger set
for one offset fires an hour off on the other. The triggers were set for EDT.
After DST ended on 2026-11-01, market-open fired at about 08:33 ET, before
the 09:30 open, and daily-summary at about 15:10 ET, before the 16:00 close,
from 11-02 to 12-07. Nothing in the run noticed. *Corrected 2026-12-08:* every
market-open run in that span started before the open except 11-13 (10:13 ET),
and 11-02's started at 09:14 ET (`memory/TRADE-LOG.md`, the appended
2026-12-08 correction).

The record shows what that cost. The MRK entry on 11-05 and the DUK entry on
11-23 were refused for stale quotes: at 08:33 ET the latest quote was the
previous close. Eighteen no-trade decisions were written before the open. Nineteen
EOD snapshots marked the book about 50 minutes before the close, so their
Portfolio and Day P&L lines are not closing values. The dated correction at
the end of `memory/TRADE-LOG.md` lists each one.

The owner moved the triggers on 2026-12-08, but they will be wrong again at
the next changeover, and the trigger configuration lives outside this
repository, where no test can check it.

## Decision

A routine whose work belongs to part of the exchange day checks the
**session window** itself, from the broker's clock, before it does anything
that trades or marks:

- `scripts/session_clock.py <routine>` reads GET `/v2/clock` through
  `scripts/alpaca.sh clock`. Its exit code is the verdict: 0 inside, 3
  outside, 4 when the clock is unreadable or malformed. Bad input is never
  read as open or closed.
- **market-open** is inside only while the market is open (`is_open`).
- **daily-summary** is inside only once no session remains that New York
  day: after the close (early closes included), or on a day with none.
- Both copies of both routines run it right after the run record starts
  (market-open: STEP 0d, after its STEP 0c strategy-version gate;
  daily-summary: STEP 0c; *corrected 2026-12-08* from "after its
  strategy-version gate, STEP 0c").
  Outside the window, the routine emails `SESSION CLOCK REFUSED`, finishes
  its run record with a `session clock:` incident, and stops. It does not
  wait for the open or write a log entry. The heartbeat then reports the
  run missing, and the owner reruns it inside the window
  (`rerun_routine.py --after`).

The machine's clock and the trigger time never decide the window. The broker
already knows about holidays and early closes; a timetable in this repo would
duplicate that and drift.

pre-market, midday and weekly-review have no guard. They stay inside their
intended windows on either offset: pre-market before the open (06:30 or 07:30
ET), midday inside the session (12:00 or 13:00 ET, where its −7% cuts and stop
changes act), and weekly-review after the Friday close (17:00 or 18:00 ET,
`0 22 * * 5`, an hour after daily-summary in EST and two in EDT, after the
Friday EOD it reads).

The trigger times still have to move at each changeover. The heartbeat
records the offset they are set for (`TRIGGERS_UTC_OFFSET_HOURS`). On every
trading day whose New York offset differs, or whose next weekday's does, it
reports the two cron expressions to set. The warning starts on the Friday
before a Sunday changeover, ahead of the first wrong trigger.
`docs/RUNBOOK.md`, "Outside the session window", holds the owner's steps.

## Consequences

- A wrong trigger costs a missed run, reported the same day, instead of
  orders placed on stale quotes or a snapshot that is not a close. A missed
  run is recoverable and visible; a pre-open order is not undone.
- On a changeover morning the routine is refused until the owner moves the
  trigger. A guard that waited for the open instead would hold a cloud
  session open for an hour and hide the misconfiguration. It was rejected.
- With EST triggers on EDT days, both routines still pass the guard, an hour
  late: market-open at 10:30 ET, daily-summary at 17:00 ET. The heartbeat's
  offset line is the signal for that case.
- `TRIGGERS_UTC_OFFSET_HOURS` mirrors configuration this repository cannot
  read. If the owner moves the triggers without updating it, the heartbeat
  reports a mismatch that isn't there, or misses one that is. The runbook
  pairs the two steps.
- On a weekday holiday, daily-summary passes the guard (no session that
  day), as it should, and still writes its snapshot, as it did on 11-26.
  The guard bounds when a run may act, not whether a holiday needs one.
- The clock read is a second broker dependency at the start of each guarded
  run. If the broker is down, `session_clock.py` exits 4 and the run stops. It would have
  stopped at its first account read anyway.
