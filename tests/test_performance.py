"""Headline performance from committed broker records (scripts/performance.py)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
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


def test_the_window_is_the_close_before_each_review_date():
    # The cloud review runs at the Friday close; the fetch records sessions before today.
    assert perf.review_window(date(2026, 10, 16)) == (date(2026, 10, 8), date(2026, 10, 15))
    # Thanksgiving (Thu Nov 26): the Nov 27 review ends Wednesday, the next starts there.
    assert perf.review_window(date(2026, 11, 27)) == (date(2026, 11, 19), date(2026, 11, 25))
    assert perf.review_window(date(2026, 12, 4)) == (date(2026, 11, 25), date(2026, 12, 3))
    assert perf.review_window(date(2026, 5, 1))[0] == perf.PHASE_START


def test_review_week_figures_are_the_ratio_of_two_through_runs(committed):
    # The #267/#294 method: compare two --through runs; --week must agree with it.
    w = perf.review_week(committed, date(2026, 11, 27))
    a, z = perf.compute(committed, date(2026, 11, 19)), perf.compute(committed, date(2026, 11, 25))
    assert (w.week.start, w.week.end, w.week.sessions) == (a.end, z.end, 4)
    assert w.week.bot_return == z.equity_end / a.equity_end - 1
    assert w.week.spy_return == z.spy_end / a.spy_end - 1
    assert (w.to_date.closed_round_trips, w.to_date.sessions) == (
        z.closed_round_trips,
        z.sessions,
    )


def test_consecutive_reviews_meet_and_compound_to_the_whole(committed):
    fridays = [date(2026, 10, 2) + timedelta(weeks=i) for i in range(10)]  # to Dec 4
    weeks = [perf.review_week(committed, friday).week for friday in fridays]
    for before, after in zip(weeks, weeks[1:], strict=False):
        assert before.end == after.start, (before.end, after.start)
    whole = perf.compute(committed, weeks[-1].end, weeks[0].start)
    compounded = Decimal(1)
    for w in weeks:
        compounded *= 1 + w.bot_return
    assert abs(compounded - (1 + whole.bot_return)) < Decimal("1e-12")
    assert sum(w.sessions for w in weeks) == whole.sessions


def test_the_friday_run_and_a_later_rerun_log_the_same_row(committed):
    day = date(2026, 12, 4)
    at_the_close = cut_at(committed, perf.last_closed_session(day), day)
    assert perf.week_markdown(perf.review_week(at_the_close, day), day).replace(
        f"fetched {day}", "fetched X"
    ) == perf.week_markdown(perf.review_week(committed, day), day).replace(
        f"fetched {committed.fetched_on}", "fetched X"
    )


def test_records_short_of_the_window_are_an_error_not_an_estimate(committed):
    stale = cut_at(committed, date(2026, 12, 2), date(2026, 12, 3))
    with pytest.raises(
        perf.RecordError, match="needs the 2026-12-03 close; the records end 2026-12-02"
    ):
        perf.review_week(stale, date(2026, 12, 4))


def test_week_markdown_states_window_source_and_sample(committed):
    rows = perf.week_markdown(perf.review_week(committed, date(2026, 12, 4)), date(2026, 12, 4))
    spy, rel = rows.splitlines()
    assert spy == (
        "| SPY week | +3.14% total return (Nov 25 close → Dec 3 close, 5 sessions; "
        f"data/broker/ fetched {committed.fetched_on}, scripts/performance.py --week 2026-12-04) |"
    )
    assert rel.startswith(
        "| Bot vs SPY | −3.91 pp: bot −0.78% (broker equity $101,062.16 → $100,277.21) vs SPY "
    )
    assert rel.endswith(
        "one week; 24 closed round trips in 153 sessions since the Apr 27 close: "
        "under 30, no beat, alpha or edge claim |"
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
    assert done.stdout.startswith("| SPY week | ")
    assert "(Oct 8 close → Oct 15 close, 5 sessions;" in done.stdout
    out = json.loads(run("--week", "2026-10-16", "--json").stdout)
    assert (out["week"]["start"], out["week"]["end"]) == ("2026-10-08", "2026-10-15")
    assert out["to_date"]["end"] == "2026-10-15" and out["edge_sample"] == 30
    assert run("--week", "2026-10-16", "--through", "2026-10-16").returncode == 2
    assert run("--markdown").returncode == 2
    assert run("--fetch", "--week", "2026-10-16").returncode == 2  # never a silent ignore
    missing = run("--week", "2030-01-04")
    assert missing.returncode == perf.EXIT_RECORDS and "run --fetch" in missing.stderr
