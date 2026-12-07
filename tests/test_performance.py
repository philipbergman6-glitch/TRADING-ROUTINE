"""Headline performance from committed broker records (scripts/performance.py)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from scripts import performance as perf

ROOT = Path(__file__).resolve().parents[1]


# ---- the committed records ------------------------------------------------


@pytest.fixture(scope="module")
def committed():
    return perf.load_records()


def test_committed_records_reproduce_research_0006(committed):
    # Research 0006 reconciled 2026-04-27..09-18 by hand: +3.28% vs SPY +7.04%,
    # max drawdown -10.32% from the Jun 1 peak, NVDA the worst of 15 trades.
    p = perf.compute(committed, perf.RESEARCH_0006_END)
    assert (p.equity_start, p.equity_end) == (Decimal("100000"), Decimal("103282.35"))
    assert perf.pct(p.bot_return) == "+3.28%" and perf.pct(p.spy_return) == "+7.04%"
    assert perf.pct(p.drawdown.pct) == "−10.32%" and p.drawdown.peak_on == date(2026, 6, 1)
    assert p.drawdown.peak == Decimal("114645.67")
    assert (p.worst_round_trip.symbol, p.worst_round_trip.pnl, p.closed_round_trips) == (
        "NVDA",
        Decimal("-1823.96"),
        15,
    )
    assert perf.pct(p.avg_exposure, "1") == "+62%"  # research 0006: 62% from the EOD log


def test_the_sep_18_broker_point_equals_the_rebuild_from_activities(committed):
    # tests/test_accounting.py rebuilds 103282.35 from fills and four SIP closes;
    # the committed broker history must carry that same figure for that session.
    assert committed.equity[date(2026, 9, 18)] == Decimal("103282.35")


def test_committed_records_cover_every_session_from_the_phase_start(committed):
    p = perf.compute(committed)
    assert p.start == perf.PHASE_START and p.end == max(committed.spy)
    assert p.sessions > 100 and p.closed_round_trips >= 15


def test_cli_prints_the_headline_offline_with_no_credentials():
    env = {"PATH": "/usr/bin:/bin"}
    done = subprocess.run(
        [sys.executable, "scripts/performance.py", "--through", "2026-09-18", "--json"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    assert (out["bot_return"], out["spy_return"], out["closed_round_trips"]) == (
        "0.0328",
        "0.0704",
        15,
    )


# ---- synthetic records ----------------------------------------------------

D = [date(2026, 4, 27), date(2026, 4, 28), date(2026, 4, 29), date(2026, 4, 30), date(2026, 5, 1)]


def fill(i, day, symbol, side, qty, price):
    return {
        "id": f"f{i}",
        "activity_type": "FILL",
        "transaction_time": f"{day}T14:00:00Z",
        "symbol": symbol,
        "side": side,
        "qty": str(qty),
        "price": str(price),
        "order_id": f"o{i}",
    }


def records(equity=None, spy=None, fills=(), flows=None, fetched_on=date(2026, 5, 4)):
    fills_parsed, flows_parsed = perf.parse_activities(
        list(fills)
        + (
            flows
            if flows is not None
            else [{"id": "j", "activity_type": "JNLC", "date": "2026-04-17", "net_amount": "1000"}]
        )
    )
    equity = equity or dict(
        zip(D, map(Decimal, ["1000", "1100", "990", "1045", "1078"]), strict=True)
    )
    spy = spy or dict(zip(D, map(Decimal, ["100", "101", "102", "99", "103"]), strict=True))
    return perf.Records(equity, spy, dict(spy), fills_parsed, flows_parsed, fetched_on)


def test_return_drawdown_and_sessions_from_a_small_series():
    p = perf.compute(records())
    assert p.bot_return == Decimal("0.078") and p.spy_return == Decimal("0.03")
    assert (p.drawdown.peak_on, p.drawdown.trough_on, p.drawdown.pct) == (
        D[1],
        D[2],
        Decimal("-0.1"),
    )
    assert p.sessions == 4 and p.closed_round_trips == 0 and p.worst_round_trip is None


def test_max_drawdown_is_zero_on_a_rising_series():
    dd = perf.max_drawdown(dict(zip(D, map(Decimal, ["1", "2", "3", "4", "5"]), strict=True)))
    assert dd.pct == 0


def test_exposure_is_equity_minus_rebuilt_cash_over_equity():
    # Buy 5 @ 100 on 04-28 (cash 500 of 1100 equity), sell 5 @ 109 on 04-30 (all cash after).
    fills = [fill(1, D[1], "AAA", "buy", 5, 100), fill(2, D[3], "AAA", "sell", 5, 109)]
    equity = dict(zip(D, map(Decimal, ["1000", "1100", "990", "1045", "1045"]), strict=True))
    p = perf.compute(records(equity=equity, fills=fills))
    expected = ((Decimal(1100) - 500) / 1100 + (Decimal(990) - 500) / 990 + 0 + 0) / 4
    assert p.avg_exposure == expected


def test_worst_round_trip_excludes_test_symbols_and_partial_exits():
    fills = [
        fill(1, D[1], "AAA", "buy", 10, 10),
        fill(2, D[2], "AAA", "sell", 10, 9),  # -10, closed
        fill(3, D[1], "F", "buy", 1, 100),
        fill(4, D[2], "F", "sell", 1, 1),  # test symbol
        fill(5, D[1], "BBB", "buy", 10, 10),
        fill(6, D[3], "BBB", "sell", 5, 5),
    ]  # partial, still open
    p = perf.compute(records(fills=fills))
    assert (
        p.closed_round_trips == 1
        and p.worst_round_trip.symbol == "AAA"
        and p.worst_round_trip.pnl == Decimal("-10")
    )


def test_a_deposit_inside_the_window_is_an_error_not_a_return():
    flows = [
        {"id": "j", "activity_type": "JNLC", "date": "2026-04-17", "net_amount": "1000"},
        {"id": "j2", "activity_type": "JNLC", "date": "2026-04-29", "net_amount": "500"},
    ]
    with pytest.raises(perf.RecordError, match="JNLC 500 on 2026-04-29"):
        perf.compute(records(flows=flows))


def test_a_session_missing_from_either_series_is_an_error():
    equity = dict(zip(D, map(Decimal, ["1000", "1100", "990", "1045", "1078"]), strict=True))
    del equity[D[2]]
    with pytest.raises(
        perf.RecordError, match="broker equity has no point for session.*2026-04-29"
    ):
        perf.compute(records(equity=equity))
    spy = dict(zip(D, map(Decimal, ["100", "101", "102", "99", "103"]), strict=True))
    del spy[D[3]]
    with pytest.raises(perf.RecordError, match="SPY bars has no point"):
        perf.compute(records(spy=spy))


def test_spy_bars_that_stop_before_the_equity_history_are_an_error():
    spy = dict(zip(D[:4], map(Decimal, ["100", "101", "102", "99"]), strict=True))
    with pytest.raises(perf.RecordError, match="SPY bars stop at 2026-04-30"):
        perf.compute(records(spy=spy))
    # Equity stamped on the fetch day itself is an unfinished session, not a gap.
    assert perf.compute(records(spy=spy, fetched_on=D[4])).end == D[3]


def test_an_end_that_is_not_a_session_is_an_error_not_a_crash():
    with pytest.raises(perf.RecordError, match="end 2026-05-02 is not an NYSE session"):
        perf.compute(records(), date(2026, 5, 2))  # a Saturday
    assert perf.main(["--through", "2026-09-19"]) == perf.EXIT_RECORDS


def test_an_end_outside_the_records_is_an_error():
    with pytest.raises(perf.RecordError, match="not after the phase start"):
        perf.compute(records(), D[0])
    with pytest.raises(perf.RecordError, match="past the records"):
        perf.compute(records(), date(2026, 5, 4))


def test_formatting_uses_the_docs_minus_sign():
    assert perf.pct(Decimal("-0.10324")) == "−10.32%" and perf.pct(Decimal("0.0328")) == "+3.28%"
    assert perf.money(Decimal("-1823.96"), signed=True) == "−$1,823.96"
    assert perf.points(Decimal("-0.0376")) == "−3.76 pp"


# ---- loading and fetching -------------------------------------------------


def broker_reads(calls):
    stamps = [
        1777334400 + 86400 * i for i in range(5)
    ]  # 2026-04-28T00:00Z .. : the 04-27 .. 05-01 closes
    bars = [
        {"t": f"{d}T04:00:00Z", "c": c}
        for d, c in zip(D, ["100", "101", "102", "99", "103"], strict=True)
    ]

    def read(*args):
        calls.append(args)
        if args[0] == "portfolio-history":
            return {
                "timestamp": stamps,
                "equity": ["1000", "1100", "990", "1045", "1078"],
                "timeframe": "1D",
            }
        if args[0] == "activities-all":
            return [
                {"id": "j", "activity_type": "JNLC", "date": "2026-04-17", "net_amount": "1000"}
            ]
        if args[0] in ("bars", "bars-adjusted"):
            return {"bars": {"SPY": bars}, "next_page_token": None}
        raise AssertionError(f"unexpected broker call {args}")

    return read


def test_fetch_writes_three_verbatim_records_that_load_back(tmp_path):
    calls = []
    counts = perf.fetch(
        broker_reads(calls), datetime(2026, 5, 4, 15, tzinfo=timezone.utc), tmp_path
    )
    assert counts == {"equity points": 5, "activities": 1, "SPY bars": 5}
    assert {c[0] for c in calls} == {"portfolio-history", "activities-all", "bars", "bars-adjusted"}
    # SIP bars end at the last closed session before the fetch day (Monday -> Friday).
    assert ("bars-adjusted", "SPY", "2026-04-27", "2026-05-01") in calls
    for name in (perf.HISTORY_FILE, perf.ACTIVITIES_FILE, perf.SPY_FILE):
        doc = json.loads((tmp_path / name).read_text())
        assert doc["fetched_at"] == "2026-05-04T15:00:00Z" and "GET " in doc["source"]
    assert perf.compute(perf.load_records(tmp_path)).bot_return == Decimal("0.078")


def test_a_fetch_that_does_not_load_leaves_the_committed_records_untouched(tmp_path):
    perf.fetch(broker_reads([]), datetime(2026, 5, 4, 15, tzinfo=timezone.utc), tmp_path)
    before = {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    good = broker_reads([])

    def bad(*args):
        out = good(*args)
        return [{"id": "x", "activity_type": "JNLS"}] if args[0] == "activities-all" else out

    with pytest.raises(perf.RecordError, match="unsupported activity type .JNLS."):
        perf.fetch(bad, datetime(2026, 5, 5, 15, tzinfo=timezone.utc), tmp_path)
    assert {
        f.name: f.read_bytes() for f in tmp_path.iterdir()
    } == before  # no staging dir left either


def test_records_fetched_on_different_days_are_rejected(tmp_path):
    perf.fetch(broker_reads([]), datetime(2026, 5, 4, 15, tzinfo=timezone.utc), tmp_path)
    doc = json.loads((tmp_path / perf.SPY_FILE).read_text())
    doc["fetched_at"] = "2026-05-05T15:00:00Z"
    (tmp_path / perf.SPY_FILE).write_text(json.dumps(doc))
    with pytest.raises(perf.RecordError, match="fetched on different days"):
        perf.load_records(tmp_path)


def test_a_missing_or_malformed_record_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(perf, "DATA", tmp_path)
    assert perf.main([]) == perf.EXIT_RECORDS
    assert "portfolio-history.json" in capsys.readouterr().err
    perf.fetch(broker_reads([]), datetime(2026, 5, 4, 15, tzinfo=timezone.utc), tmp_path)
    (tmp_path / perf.ACTIVITIES_FILE).write_text(
        '{"source": "x", "fetched_at": "2026-05-04T15:00:00Z", '
        '"response": [{"id": "x", "activity_type": "JNLS"}]}'
    )
    assert perf.main([]) == perf.EXIT_RECORDS
    assert "unsupported activity type 'JNLS'" in capsys.readouterr().err


def test_last_closed_session_skips_weekends_and_holidays():
    assert perf.last_closed_session(date(2026, 12, 7)) == date(2026, 12, 4)  # Monday -> Friday
    assert perf.last_closed_session(date(2026, 11, 27)) == date(
        2026, 11, 25
    )  # Thanksgiving skipped


def test_bars_adjusted_asks_for_dividend_adjusted_sip_closes(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "alpaca.sh", tmp_path / "scripts" / "alpaca.sh")
    (tmp_path / "scripts" / "_env.sh").write_text(":\n")
    curl = tmp_path / "curl"
    curl.write_text(
        f"#!{sys.executable}\nimport json, sys\nprint(json.dumps({{'url': sys.argv[-1]}}))\n"
    )
    curl.chmod(0o700)
    env = {
        "PATH": f"{tmp_path}:/usr/bin:/bin",
        "ALPACA_API_KEY": "offline",
        "ALPACA_SECRET_KEY": "offline",
    }

    def url(cmd):
        done = subprocess.run(
            [
                "/bin/bash",
                str(tmp_path / "scripts" / "alpaca.sh"),
                cmd,
                "SPY",
                "2026-04-27",
                "2026-12-04",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)["url"]

    assert "adjustment=all" in url("bars-adjusted") and "feed=sip" in url("bars-adjusted")
    assert "adjustment=raw" in url("bars")


# ---- the weekly review's window (--week, #300) ----------------------------


def cut_at(full, cut, fetched_on):
    """The committed records as a fetch on `fetched_on` saw them: sessions through `cut`."""
    return perf.Records(
        {d: v for d, v in full.equity.items() if d <= cut},
        {d: v for d, v in full.spy.items() if d <= cut},
        {d: v for d, v in full.spy_raw.items() if d <= cut},
        full.fills,
        full.flows,
        fetched_on,
    )


def test_review_week_reproduces_the_294_correction_for_oct_16(committed):
    # #294: Oct 9 close to Oct 16 close, 5 sessions: bot +1.33% vs SPY −1.97%, +3.30 pp;
    # 17 closed round trips in 120 sessions by Oct 16.
    w = perf.review_week(committed, date(2026, 10, 16))
    p = w.week
    assert (p.start, p.end, p.sessions, w.partial) == (
        date(2026, 10, 9),
        date(2026, 10, 16),
        5,
        False,
    )
    assert perf.pct(p.bot_return) == "+1.33%" and perf.pct(p.spy_return) == "−1.97%"
    assert perf.points(p.bot_return - p.spy_return) == "+3.30 pp"
    assert (w.to_date.start, w.to_date.closed_round_trips, w.to_date.sessions) == (
        perf.PHASE_START,
        17,
        120,
    )


def test_review_week_figures_are_the_ratio_of_two_through_runs(committed):
    # The #267/#294 method: compare two --through runs; --week must agree with it.
    day = date(2026, 11, 27)  # Thanksgiving week, 4 sessions
    w = perf.review_week(committed, day)
    a, z = perf.compute(committed, date(2026, 11, 20)), perf.compute(committed, day)
    assert w.week.sessions == 4
    assert w.week.bot_return == z.equity_end / a.equity_end - 1
    assert w.week.spy_return == z.spy_end / a.spy_end - 1


def test_a_friday_run_ends_at_thursday_and_says_so(committed):
    # The cloud review runs at the Friday close; --fetch records sessions before today.
    records = cut_at(committed, date(2026, 12, 3), date(2026, 12, 4))
    w = perf.review_week(records, date(2026, 12, 4))
    assert w.partial and w.last_session == date(2026, 12, 4)
    assert (w.week.start, w.week.end, w.week.sessions) == (
        date(2026, 11, 27),
        date(2026, 12, 3),
        4,
    )
    rows = perf.week_markdown(w, date(2026, 12, 4))
    assert "(Nov 27 close → Dec 3 close, 4 sessions; Dec 4 close not yet recorded;" in rows
    assert "Partial week: the records end 2026-12-03" in perf.render_week(w)


def test_a_week_with_no_recorded_session_is_an_error_not_an_estimate(committed):
    records = cut_at(committed, date(2026, 12, 4), date(2026, 12, 7))
    with pytest.raises(perf.RecordError, match="no session of the week of 2026-12-07"):
        perf.review_week(records, date(2026, 12, 11))


def test_week_markdown_states_window_source_and_sample(committed):
    rows = perf.week_markdown(perf.review_week(committed, date(2026, 12, 4)), date(2026, 12, 4))
    spy, rel = rows.splitlines()
    assert spy == (
        "| SPY week | −0.03% total return (Nov 27 close → Dec 4 close, 5 sessions; "
        f"data/broker/ fetched {committed.fetched_on}, scripts/performance.py --week 2026-12-04) |"
    )
    assert rel.startswith("| Bot vs SPY | −0.36 pp: bot −0.40% (broker equity $101,479.03 → ")
    assert rel.endswith(
        "one week; 24 closed round trips in 154 sessions since the Apr 27 close "
        "(under 30): no beat, alpha or edge claim |"
    )


def test_cli_week_markdown_offline_and_exclusive_flags():
    env = {"PATH": "/usr/bin:/bin"}

    def run(*args):
        return subprocess.run(
            [sys.executable, "scripts/performance.py", *args],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    done = run("--week", "2026-10-16", "--markdown")
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("| SPY week | −1.97% total return (Oct 9 close → Oct 16 close")
    out = json.loads(run("--week", "2026-10-16", "--json").stdout)
    assert (out["week"]["spy_return"], out["to_date"]["closed_round_trips"]) == ("-0.0197", 17)
    assert run("--week", "2026-10-16", "--through", "2026-10-16").returncode == 2
    assert run("--markdown").returncode == 2
    missing = run("--week", "2030-01-04")
    assert missing.returncode == perf.EXIT_RECORDS and "no session of the week" in missing.stderr
