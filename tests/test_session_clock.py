"""Routines that must run inside the session check the exchange clock themselves (#303).

The cloud triggers are UTC cron; after DST ended on 2026-11-01 market-open fired at
08:33 ET, before the open, and daily-summary at 15:09 ET, before the close. The guard
refuses those runs from the broker's own clock, so a wrong trigger cannot trade or mark
early. Every clock below is the /v2/clock shape; no test reaches the network."""

import json
import subprocess
from pathlib import Path

import pytest

from scripts import session_clock
from scripts.session_clock import EXIT_INSIDE, EXIT_OUTSIDE, EXIT_UNAVAILABLE, check

REPO = Path(__file__).resolve().parent.parent


def clock(ts, is_open, next_open, next_close):
    return {"timestamp": ts, "is_open": is_open, "next_open": next_open, "next_close": next_close}


# 2026-12-07 (Mon, EST). The market-open run really started at 13:33Z = 08:33 ET.
PRE_OPEN = clock(
    "2026-12-07T08:33:05.123456789-05:00",
    False,
    "2026-12-07T09:30:00-05:00",
    "2026-12-07T16:00:00-05:00",
)
IN_SESSION = clock(
    "2026-12-07T09:33:00-05:00",
    True,
    "2026-12-08T09:30:00-05:00",
    "2026-12-07T16:00:00-05:00",
)
# The daily-summary run really started at 20:09Z = 15:09 ET, 51 minutes before the close.
BEFORE_CLOSE = clock(
    "2026-12-07T15:09:00-05:00",
    True,
    "2026-12-08T09:30:00-05:00",
    "2026-12-07T16:00:00-05:00",
)
AFTER_CLOSE = clock(
    "2026-12-07T16:09:00-05:00",
    False,
    "2026-12-08T09:30:00-05:00",
    "2026-12-08T16:00:00-05:00",
)
# 2026-11-27, early close at 13:00 ET; the 15:09 ET run was after it.
AFTER_EARLY_CLOSE = clock(
    "2026-11-27T15:09:00-05:00",
    False,
    "2026-11-30T09:30:00-05:00",
    "2026-11-30T16:00:00-05:00",
)
# 2026-11-26, Thanksgiving: no session that day.
HOLIDAY_MORNING = clock(
    "2026-11-26T08:34:00-05:00",
    False,
    "2026-11-27T09:30:00-05:00",
    "2026-11-27T13:00:00-05:00",
)


def test_market_open_refuses_a_pre_open_run():
    verdict = check("market-open", PRE_OPEN)
    assert not verdict.inside
    assert verdict.reason == "pre-open: the session opens at 09:30 ET, in 57 min"


def test_market_open_runs_while_the_market_is_open():
    assert check("market-open", IN_SESSION).inside


def test_market_open_refuses_a_day_with_no_session():
    verdict = check("market-open", HOLIDAY_MORNING)
    assert not verdict.inside
    assert verdict.reason == "market closed: next open 2026-11-27 09:30 ET"


def test_market_open_refuses_after_the_close():
    verdict = check("market-open", AFTER_CLOSE)
    assert not verdict.inside
    assert verdict.reason == "market closed: next open 2026-12-08 09:30 ET"


def test_daily_summary_refuses_to_mark_before_the_close():
    verdict = check("daily-summary", BEFORE_CLOSE)
    assert not verdict.inside
    assert verdict.reason == "session open: it closes at 16:00 ET, in 51 min"


def test_daily_summary_refuses_before_todays_session_opened():
    verdict = check("daily-summary", PRE_OPEN)
    assert not verdict.inside
    assert verdict.reason == "pre-open: today's session opens at 09:30 ET and has not closed"


@pytest.mark.parametrize("c", [AFTER_CLOSE, AFTER_EARLY_CLOSE, HOLIDAY_MORNING])
def test_daily_summary_runs_once_no_session_remains_today(c):
    assert check("daily-summary", c).inside


@pytest.mark.parametrize(
    "bad",
    [
        {k: v for k, v in IN_SESSION.items() if k != "is_open"},
        {**IN_SESSION, "is_open": "true"},
        {**IN_SESSION, "next_open": "tomorrow"},
        {**IN_SESSION, "timestamp": "2026-12-07T09:33:00"},  # no offset
        [IN_SESSION],
    ],
)
def test_a_malformed_clock_is_never_read_as_open_or_closed(bad):
    with pytest.raises(ValueError):
        check("market-open", bad)


def test_an_unknown_routine_is_refused():
    with pytest.raises(ValueError):
        check("midday", IN_SESSION)


def fetch_returning(payload=None, code=0):
    def run(cmd, **kw):
        assert cmd[:2] == ["bash", str(REPO / "scripts" / "alpaca.sh")] and cmd[2:] == ["clock"]
        out = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.CompletedProcess(cmd, code, stdout=out if code == 0 else "", stderr="x")

    return run


@pytest.mark.parametrize(
    "routine, c, code, starts",
    [
        ("market-open", IN_SESSION, EXIT_INSIDE, "session clock market-open: inside window"),
        ("market-open", PRE_OPEN, EXIT_OUTSIDE, "session clock market-open: REFUSED, pre-open"),
        ("daily-summary", AFTER_CLOSE, EXIT_INSIDE, "session clock daily-summary: inside window"),
        ("daily-summary", BEFORE_CLOSE, EXIT_OUTSIDE, "session clock daily-summary: REFUSED"),
    ],
)
def test_the_exit_code_carries_the_verdict(capsys, routine, c, code, starts):
    assert session_clock.main([routine], run=fetch_returning(c)) == code
    out = capsys.readouterr().out.strip()
    assert out.startswith(starts)
    assert f"(broker clock {c['timestamp']})" in out


@pytest.mark.parametrize("payload, code", [(None, 7), ("not json", 0), ({"is_open": True}, 0)])
def test_an_unreadable_clock_stops_the_run(capsys, payload, code):
    assert session_clock.main(["market-open"], run=fetch_returning(payload, code)) == (
        EXIT_UNAVAILABLE
    )
    assert "session clock market-open: UNAVAILABLE" in capsys.readouterr().out


def test_alpaca_wrapper_has_a_read_only_clock_subcommand():
    text = (REPO / "scripts" / "alpaca.sh").read_text()
    case = text[text.index("\n  clock)\n") :]
    case = case[: case.index(";;")]
    assert '_curl -H "$H_KEY" -H "$H_SEC" "$API/clock"' in case and "-X" not in case
    gate = text[text.index('case "$cmd" in') :]
    assert "clock" not in gate[: gate.index("esac")]  # not a mutating subcommand


# --- both copies of each routine run the guard before anything that trades or marks --------

GUARDED = {
    "market-open": ("routines/market-open.md", ".claude/commands/market-open.md"),
    "daily-summary": ("routines/daily-summary.md", ".claude/commands/daily-summary.md"),
}


def flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").replace("\\\n", " ").split())


@pytest.mark.parametrize("routine, path", [(r, p) for r, paths in GUARDED.items() for p in paths])
def test_routine_runs_the_guard_after_the_run_record_and_before_step_1(routine, path):
    text = flat(path)
    guard = f"python3 scripts/session_clock.py {routine}"
    assert guard in text
    start = text.index("scripts/run_record.py")
    assert start < text.index(guard) < text.index("STEP 1 —")
    tail = text[text.index(guard) :]
    finish = tail[: tail.index("exit 1; }")]
    assert '--incident "session clock: ${REASON:0:400}"' in finish
    assert f'"SESSION CLOCK REFUSED {routine} $DATE: $REASON"' in finish
