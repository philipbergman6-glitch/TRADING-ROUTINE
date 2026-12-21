"""Golden test: build_dashboard_data.py must reproduce committed data.js exactly."""

import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "build_dashboard_data", REPO / "scripts" / "build_dashboard_data.py"
)
b = importlib.util.module_from_spec(spec)
sys.modules["build_dashboard_data"] = b
spec.loader.exec_module(b)
performance = b.performance

from risk_engine.market_calendar import sessions_between  # noqa: E402


def build():
    snaps = b.parse_trade_log(b.TRADE_LOG.read_text(encoding="utf-8"))
    weeks = b.parse_weekly_review(b.WEEKLY_REVIEW.read_text(encoding="utf-8"))
    return snaps, weeks, b.emit(snaps, weeks, b.read_state())


@pytest.mark.golden
def test_golden_reproduces_committed_data_js():
    _, _, out = build()
    assert out == b.OUT.read_text(encoding="utf-8"), (
        "regenerated data.js differs from committed docs/dashboard/data.js — "
        "run scripts/build_dashboard_data.py and commit, or fix the parser"
    )


def test_snapshot_counts_sane():
    snaps, weeks, _ = build()
    assert len(snaps) >= 38
    assert len(weeks) >= 7
    assert snaps[0]["d"] == "2026-04-27" and snaps[0]["v"] == 100000.00


def test_hard_fails_on_malformed_portfolio_line():
    text = b.TRADE_LOG.read_text(encoding="utf-8").replace(
        "**Portfolio:** $105,878.53", "**Portfolio:** broken"
    )
    with pytest.raises(b.ParseError):
        b.parse_trade_log(text)


def test_portfolio_line_tolerates_bold_wrapped_values():
    """The 2026-10-15 EOD snapshot bolded its Day P&L for emphasis
    ("**Day P&L:** **-$796.54 (-0.74%)**") and the whole publish chain
    failed. Emphasis is formatting, not a format change: parse it."""
    text = (
        "### Oct 15 — EOD Snapshot (Day 123, Thursday)\n"
        "**Portfolio:** **$106,854.43** | **Cash:** **$20,631.91** (19.31%) | "
        "**Day P&L:** **-$796.54 (-0.74%)** | **Phase P&L:** +$6,854.43 (+6.85%)\n"
    )
    snaps = b.parse_trade_log(text)
    assert len(snaps) == 1
    assert snaps[0]["v"] == 106854.43
    assert snaps[0]["cash"] == 19.31
    assert snaps[0]["dp"] == -0.74


def test_phase_day_parsed_and_monotonic():
    snaps, _, _ = build()
    assert snaps[0]["n"] == 0
    ns = [s["n"] for s in snaps]
    assert ns == sorted(ns), f"phase day numbers out of order: {ns}"
    assert snaps[-1]["n"] >= 66


def test_hard_fails_on_missing_phase_day():
    text = b.TRADE_LOG.read_text(encoding="utf-8").replace(
        "— EOD Snapshot (Day 66,", "— EOD Snapshot ("
    )
    with pytest.raises(b.ParseError):
        b.parse_trade_log(text)


def test_current_safety_observations_come_from_latest_snapshot():
    snaps, weeks, out = build()
    assert "zero rule breaches" not in out
    assert "none ever lowered" not in out
    assert "Risk control is genuinely solved" not in out
    book = b.build_book(snaps[-1])
    trailing = sum(p["protection"] == "trailing" for p in book)
    fixed = sum(p["protection"] == "fixed" for p in book)
    assert f"{trailing} trailing / {fixed} fixed; broker status unverified" in out
    assert "historical rule compliance" in out.lower()
    assert "__RULES_JSON__" not in out
    assert f"{100 - snaps[-1]['cash']:.1f}% as of {snaps[-1]['d']}" in out


# ---- EQ is a daily-close series -----------------------------------------
# Every point must be measured at the same time of day, or the curve, the
# day-P&L bars and max drawdown compare unlike things.


def test_eq_contains_only_eod_closes():
    snaps, _, _ = build()
    kinds = {s["kind"] for s in snaps}
    assert kinds == {"EOD Snapshot"}, f"EQ carries non-close points: {kinds}"


def test_eq_has_one_point_per_date():
    snaps, _, _ = build()
    dates = [s["d"] for s in snaps]
    assert len(dates) == len(set(dates)), "two EQ points share a date"
    assert dates == sorted(dates), "EQ dates out of order"


def test_midday_entries_are_not_parsed():
    """The log carries Midday Scan/Cut headers; none may reach EQ."""
    text = b.TRADE_LOG.read_text(encoding="utf-8")
    assert re.search(r"^#{2,3} .+ — Midday ", text, re.M), (
        "fixture drift: TRADE-LOG.md no longer has midday headers to exclude"
    )
    snaps = b.parse_trade_log(text)
    assert "2026-06-15" not in {s["d"] for s in snaps}, (
        "Jun 15 Midday Cut is intraday and must not appear on the curve"
    )


def test_hard_fails_on_intraday_snapshot_kind():
    """Widening SNAP_HDR without giving midday its own series must fail."""
    patched = re.compile(r"^#{2,3}\s+(.+?)\s+—\s+(EOD Snapshot|Midday Cut)\b(.*)$")
    orig, b.SNAP_HDR = b.SNAP_HDR, patched
    try:
        with pytest.raises(b.ParseError):
            b.parse_trade_log(b.TRADE_LOG.read_text(encoding="utf-8"))
    finally:
        b.SNAP_HDR = orig


def test_hard_fails_on_orphaned_eq_note():
    snaps, weeks, _ = build()
    orig = dict(b.EQ_NOTES)
    b.EQ_NOTES["1999-01-01"] = "note for a date with no snapshot"
    try:
        with pytest.raises(b.ParseError):
            b.emit(snaps, weeks, [])
    finally:
        b.EQ_NOTES.clear()
        b.EQ_NOTES.update(orig)


def test_hard_fails_on_missing_week_return():
    text = b.WEEKLY_REVIEW.read_text(encoding="utf-8").replace("| Week return |", "| Wk return |")
    with pytest.raises(b.ParseError):
        b.parse_weekly_review(text)


# ---- benchmark chain integrity ------------------------------------------
# The S&P series is the scoreboard for "beat the S&P", so it gets the same
# hard-fail treatment as the equity series.


def test_spxc_is_chained_from_logged_closes():
    """Every non-est week's spxc must equal close/prev_close - 1."""
    text = b.WEEKLY_REVIEW.read_text(encoding="utf-8")
    weeks = b.parse_weekly_review(text)
    closes = []
    for row in re.findall(r"^\| S&P 500 week \| (.+?) \|$", text, re.M):
        levels = b.SPX_LEVEL.findall(row)
        if len(levels) >= 2:
            closes.append(float(levels[1].replace(",", "")))
    chained = [(closes[i] / closes[i - 1] - 1) * 100 for i in range(1, len(closes))]
    # SPY weeks (#300 on) carry performance.py's total return, not an index chain.
    got = [w["spxc"] for w in weeks if not w["est"] and w["bm"] == "spx"]
    assert len(got) == len(chained) > 0
    for g, c in zip(got, chained, strict=True):
        assert abs(g - c) < 0.005, f"spxc {g} is not the chained value {c}"


def test_known_chain_breaks_are_exactly_the_ones_present():
    """Guards both directions: no undocumented break, no stale grandfather."""
    weeks = b.parse_weekly_review(b.WEEKLY_REVIEW.read_text(encoding="utf-8"))
    assert len(weeks) >= 9
    assert set(b.KNOWN_SPX_CHAIN_BREAKS) == {
        "2026-07-24",
        "2026-07-31",
        "2026-08-07",
        "2026-08-21",
        "2026-08-28",
    }


def test_hard_fails_on_new_chain_break():
    """Restating a week's starting level must break the build, not pass quietly."""
    text = b.WEEKLY_REVIEW.read_text(encoding="utf-8").replace(
        "| S&P 500 week | +1.71% (7,357.49 Jun 26 → 7,483.24 Jul 2; Jul 3 holiday) |",
        "| S&P 500 week | +1.71% (7,300.00 Jun 26 → 7,424.83 Jul 2; Jul 3 holiday) |",
    )
    with pytest.raises(b.ParseError, match="chain break"):
        b.parse_weekly_review(text)


def test_hard_fails_when_percent_contradicts_levels():
    text = b.WEEKLY_REVIEW.read_text(encoding="utf-8").replace(
        "| S&P 500 week | -1.91% (7,500.58 Jun 18 → 7,357.49 Jun 26; Jun 19 holiday) |",
        "| S&P 500 week | +9.99% (7,500.58 Jun 18 → 7,357.49 Jun 26; Jun 19 holiday) |",
    )
    with pytest.raises(b.ParseError, match="levels imply"):
        b.parse_weekly_review(text)


def test_hard_fails_on_repaired_but_still_grandfathered_break():
    """If a logged break is fixed, the grandfather entry must be removed too."""
    # A real repair fixes the start level AND the percent it implies.
    text = b.WEEKLY_REVIEW.read_text(encoding="utf-8").replace(
        "| S&P 500 week | -0.33% (7,441.68 Jul 17 → 7,417.10 Jul 24",
        "| S&P 500 week | -0.78% (7,475.69 Jul 17 → 7,417.10 Jul 24",
    )
    with pytest.raises(b.ParseError, match="no longer present"):
        b.parse_weekly_review(text)


# ---- paper-only guard ----------------------------------------------------


def test_alpaca_wrapper_refuses_live_endpoint():
    """Runs keyless: the guard must fire before credentials are even checked."""
    env = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", "/tmp"),
        "ALPACA_ENDPOINT": "https://api.alpaca.markets/v2",
    }
    r = subprocess.run(
        ["bash", str(REPO / "scripts" / "alpaca.sh"), "account"],
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO,
    )
    assert r.returncode == 4, f"expected refusal, got {r.returncode}: {r.stdout}{r.stderr}"
    assert "REFUSING" in r.stderr


def test_alpaca_wrapper_refuses_live_even_with_old_override():
    """The override must be reachable — but only when deliberately set."""
    env = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", "/tmp"),
        "ALPACA_ENDPOINT": "https://api.alpaca.markets/v2",
        "ALPACA_ALLOW_LIVE": "1",
        "ALPACA_API_KEY": "x",
        "ALPACA_SECRET_KEY": "y",
    }
    r = subprocess.run(
        ["bash", str(REPO / "scripts" / "alpaca.sh"), "account"],
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO,
    )
    assert r.returncode == 4 and "REFUSING" in r.stderr


def test_env_file_does_not_override_process_env():
    """A stale .env must never clobber a deliberately exported variable."""
    env = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", "/tmp"),
        "ALPACA_ENDPOINT": "https://api.alpaca.markets/v2",
    }
    r = subprocess.run(
        ["bash", str(REPO / "scripts" / "alpaca.sh"), "account"],
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO,
    )
    assert "api.alpaca.markets" in r.stderr and "paper-api" not in r.stderr


# --- Freshness stamps: curated prose must never pass as live data -----------


# --- trade blotter: generated from memory/BLOTTER.json, never curated ---


def _blotter():
    return {
        "round_trips": [
            {
                "symbol": "XLI",
                "entered": "2026-06-29T13:37:00+00:00",
                "exited": "2026-09-14T15:00:00+00:00",
                "qty": "116",
                "avg_in": "182.16",
                "avg_out": "168.5793",
                "pnl": "-1575.36",
                "pnl_pct": "-7.46",
            },
            {
                "symbol": "AMD",
                "entered": "2026-04-28T13:30:00+00:00",
                "exited": "2026-05-06T14:00:00+00:00",
                "qty": "62",
                "avg_in": "314.9676",
                "avg_out": "408.9271",
                "pnl": "5825.49",
                "pnl_pct": "29.83",
            },
            {
                "symbol": "F",
                "entered": "2026-09-10T13:30:00+00:00",
                "exited": "2026-09-10T13:31:00+00:00",
                "qty": "1",
                "avg_in": "10",
                "avg_out": "10",
                "pnl": "0",
                "pnl_pct": "0",
            },
        ],
        "open_lots": [
            {
                "symbol": "XLP",
                "entered": "2026-06-30T13:40:00+00:00",
                "qty": "250",
                "avg_in": "83.76",
            },
            {
                "symbol": "PSX",
                "entered": "2026-10-02T13:40:00+00:00",
                "qty": "57",
                "avg_in": "264.20",
            },
        ],
    }


def _book(*symbols):
    return [{"s": s} for s in symbols]


RECORDS = performance.load_records()  # the committed data/broker/ records
THROUGH = date(2026, 12, 4)  # their last session


def test_trades_open_lots_first_then_newest_exit_first():
    rows = b.build_trades(_blotter(), _book("PSX", "XLP"), "2026-10-14", RECORDS, THROUGH)
    assert [r["s"] for r in rows] == ["PSX", "XLP", "XLI", "AMD"]
    assert rows[0]["open"] == 1 and rows[0]["days"] == 12 and rows[0]["pl"] is None
    assert rows[2] == {
        "d": "2026-06-29",
        "s": "XLI",
        "sec": "etf",
        "lbl": "INDUSTRIALS ETF",
        "q": 116,
        "in": "182.16",
        "out": "2026-09-14 · 168.58",
        "days": 77,
        "pl": {"v": "−1,575.36", "up": 0},
        "plp": "−7.46",
        # SPY over the same fills: its 1-minute VWAP at the entry and exit fills
        # (data/broker/spy-fill-minutes.json), dividend-adjusted
        "spy": "+2.94",
        "hold": "2026-06-29 13:37 UTC → 2026-09-14 13:35 UTC",
        "pending": 0,
        "open": 0,
    }
    assert rows[3]["pl"] == {"v": "+5,825.49", "up": 1} and rows[3]["sec"] == "tech"
    assert (rows[3]["spy"], rows[3]["hold"]) == (
        "+2.52",
        "2026-04-28 13:30 UTC → 2026-05-06 14:06 UTC",
    )


def test_a_same_day_round_trip_is_measured_against_spy_over_the_same_minutes():
    """The 82-second WMT round trip of 2026-05-21 is compared with SPY over the
    same two fill minutes, not the 05-20 → 05-21 close-to-close session."""
    blotter = _blotter()
    blotter["round_trips"] = [
        {
            "symbol": "WMT",
            "entered": "2026-05-21T14:00:00+00:00",
            "exited": "2026-05-21T19:00:00+00:00",
            "qty": "175",
            "avg_in": "122.44",
            "avg_out": "122.3747",
            "pnl": "-11.43",
            "pnl_pct": "-0.05",
        }
    ]
    [*_, wmt] = b.build_trades(blotter, _book("PSX", "XLP"), "2026-10-14", RECORDS, THROUGH)
    assert (wmt["spy"], wmt["hold"], wmt["pending"]) == (
        "+0.00",
        "2026-05-21 13:37 UTC → 2026-05-21 13:38 UTC",
        0,
    )


def test_two_trips_in_one_symbol_exiting_the_same_session_join_by_pnl(monkeypatch):
    """A same-day re-entry gives two trips one (symbol, exit session); the
    P&L tells them apart, and only identical-to-the-cent twins are refused."""
    from datetime import datetime, timezone

    def trip(pnl, minute):
        at = datetime(2026, 5, 21, 14, minute, tzinfo=timezone.utc)
        return performance.SpyTrip(
            "WMT", at, at, Decimal("1"), Decimal("1"), Decimal("1"), Decimal(pnl),
            Decimal("0"), ("a",), ("b",), Decimal("100"), Decimal("101"),
        )  # fmt: skip

    one, two = trip("-11.43", 0), trip("5.00", 30)
    monkeypatch.setattr(performance, "closed_with_spy", lambda records, through: [one, two])
    by_exit = b.trips_vs_spy(RECORDS, THROUGH)
    row = {"symbol": "WMT", "exited": "2026-05-21T14:30:00+00:00", "pnl": "5.00"}
    assert b.trade_vs_spy(by_exit, THROUGH, row)["spy"] == Decimal("1.00")
    monkeypatch.setattr(performance, "closed_with_spy", lambda records, through: [one, one])
    with pytest.raises(b.ParseError, match="cannot tell them apart"):
        b.trips_vs_spy(RECORDS, THROUGH)


def test_a_blotter_trip_the_broker_fills_do_not_hold_is_refused():
    blotter = _blotter()
    blotter["round_trips"][0]["pnl"] = "-1575.00"  # not the broker fills' -1575.36
    with pytest.raises(
        b.ParseError, match="XLI exited 2026-09-14 for -1575.00 is not a round trip"
    ):
        b.build_trades(blotter, _book("PSX", "XLP"), "2026-10-14", RECORDS, THROUGH)


def test_a_trade_exited_past_the_broker_records_publishes_no_pl_until_the_fetch():
    rows = b.build_trades(_blotter(), _book("PSX", "XLP"), "2026-10-14", RECORDS, date(2026, 9, 11))
    xli = next(r for r in rows if r["s"] == "XLI")
    assert (xli["pl"], xli["plp"], xli["spy"], xli["hold"], xli["pending"]) == (
        None,
        None,
        None,
        None,
        1,
    )
    assert next(r for r in rows if r["s"] == "AMD")["pending"] == 0


def _snap(d, *positions):
    return {"kind": "EOD Snapshot", "d": d, "v": 100000.0, "positions": list(positions)}


def _pos(sym, q, entry, close, unreal):
    return [sym, str(q), entry, close, "+0.10%", unreal, "$84.375 (10% trail GTC, hwm $93.75)"]


def test_book_pl_comes_from_the_latest_snapshot_the_records_reach_beside_spy():
    then = _snap("2026-10-14", _pos("XLP", 250, "$83.76", "$90.00", "+$1,560.00 (+7.45%)"))
    now = _snap("2026-10-15", _pos("XLP", 250, "$83.76", "$91.00", "+$1,810.00 (+8.64%)"))
    book = b.build_book(now)
    [xlp] = b.book_vs_spy(book, [then, now], _blotter(), RECORDS, date(2026, 10, 14))
    # size, close and stop from the latest book; P&L from the last close with SPY's
    assert (xlp["c"], xlp["pl"], xlp["plp"]) == (91.0, 1560.0, 7.45)
    # SPY from the XLP entry fill's minute (1-minute VWAP) to the Oct 14 close
    assert (xlp["spy"], xlp["hold"]) == (Decimal("4.09"), "2026-06-30 13:34 UTC → 2026-10-14")


def test_a_position_resized_since_the_records_publishes_no_pl():
    then = _snap("2026-10-14", _pos("XLP", 200, "$83.76", "$90.00", "+$1,248.00 (+7.45%)"))
    now = _snap("2026-10-15", _pos("XLP", 250, "$83.76", "$91.00", "+$1,810.00 (+8.64%)"))
    [xlp] = b.book_vs_spy(b.build_book(now), [then, now], _blotter(), RECORDS, date(2026, 10, 14))
    assert (xlp["pl"], xlp["plp"], xlp["spy"], xlp["hold"]) == (None, None, None, None)
    assert xlp["q"] == 250


def test_trades_exclude_engineering_test_fills_by_symbol():
    rows = b.build_trades(_blotter(), _book("PSX", "XLP"), "2026-10-14", RECORDS, THROUGH)
    assert "F" not in {r["s"] for r in rows}
    _, _, out = build()
    assert '"s": "F"' not in out
    assert "Test symbols excluded: ['F']" in out


def test_hard_fails_when_open_lots_disagree_with_latest_book():
    with pytest.raises(b.ParseError, match="do not match the latest EOD book"):
        b.build_trades(_blotter(), _book("PSX", "XLP", "XLE"), "2026-10-14", RECORDS, THROUGH)


def test_hard_fails_on_symbol_without_sector():
    blotter = _blotter()
    blotter["open_lots"][0]["symbol"] = "ZZZZ"
    with pytest.raises(b.ParseError, match="missing from memory/SECTORS.json"):
        b.build_trades(blotter, _book("PSX", "ZZZZ"), "2026-10-14", RECORDS, THROUGH)


def test_trades_are_emitted_from_the_generated_section_not_the_curated_tail():
    assert "const TRADES" not in b.STATIC_TAIL
    _, _, out = build()
    assert out.index("const TRADES = [") < out.index("// ============ Curated")


def test_emits_both_freshness_dates():
    """The dashboard needs two independent dates to distinguish generated
    figures from curated narrative."""
    snaps, _, out = build()
    assert f'const LOG_ASOF = "{snaps[-1]["d"]}";' in out
    assert f'const ANALYSIS_ASOF = "{b.ANALYSIS_ASOF}";' in out


def test_analysis_asof_is_an_iso_date():
    from datetime import date

    assert date.fromisoformat(b.ANALYSIS_ASOF)


def test_editorial_header_is_substituted_not_hardcoded():
    """A hardcoded date in the template is how the header drifted stale before."""
    assert "__ANALYSIS_ASOF__" in b.STATIC_TAIL, (
        "editorial header must use the placeholder so ANALYSIS_ASOF stays the "
        "single source of truth"
    )
    _, _, out = build()
    assert "__ANALYSIS_ASOF__" not in out
    assert f"Commentary as of {b.ANALYSIS_ASOF}" in out


def test_no_stale_2026_07_28_stamp_survives_anywhere():
    """Regression guard for the specific drift this fixed: the module docstring
    claimed 2026-07-28 while the editorial block said 2026-08-11."""
    source = (REPO / "scripts" / "build_dashboard_data.py").read_text(encoding="utf-8")
    stale = [ln for ln in source.splitlines() if "2026-07-28" in ln and "analysis" in ln.lower()]
    assert not stale, f"stale analysis stamp still present: {stale}"


# --- run records (ADR 0012): reconciled provenance, kept apart from curation ---


def run_lines(run, start_at, finish_at=None, routine="midday", **finish_fields):
    from scripts.state_store import validate

    start = {
        "id": f"{run}-s",
        "kind": "run",
        "at": start_at,
        "writer": run,
        "schema": 1,
        "op": "start",
        "run": run,
        "routine": routine,
        "trigger": "cloud",
        "code_sha": "1234567" + "0" * 33,
        "code_subject": "x",
        "code_dirty": False,
        "rulebook_version": "v1.1",
        "rulebook_sha256": "a" * 64,
        "rulebook_pinned": True,
        "command_file": f"routines/{routine}.md",
        "command_sha256": "b" * 64,
        "model_id": "claude-opus-5",
        "model_source": "self-reported",
        "host_ref": None,
    }
    lines = [validate(start)]
    if finish_at:
        fields = {"actions": [], "refusals": [], "incidents": [], "intents": [], **finish_fields}
        from scripts.run_record import outcome_of

        lines.append(
            validate(
                {
                    "id": f"{run}-f",
                    "kind": "run",
                    "at": finish_at,
                    "writer": run,
                    "schema": 1,
                    "op": "finish",
                    "run": run,
                    "outcome": outcome_of(
                        **{k: fields[k] for k in ("actions", "refusals", "incidents")}
                    ),
                    **fields,
                }
            )
        )
    return lines


RUN_A = "midday-20261007T170000Z-aaaaaa"
RUN_B = "midday-20261008T170000Z-bbbbbb"
RUN_C = "midday-20261009T170000Z-cccccc"


def test_no_run_records_yet_means_every_run_is_unprovenanced():
    runs = b.summarize_runs([], "2026-10-09")
    assert runs["since"] is None and runs["total"] == 0 and runs["recent"] == []


def test_runs_are_shown_only_before_the_latest_eod_log_date():
    """A run recorded after the latest EOD log cannot make data.js stale: the
    monitor's GITHUB_TOKEN pushes never retrigger dashboard.yml."""
    events = (
        run_lines(
            RUN_A,
            "2026-10-07T17:00:00+00:00",
            "2026-10-07T17:05:00+00:00",
            actions=["tighten MU 7%"],
        )
        + run_lines(RUN_B, "2026-10-08T17:00:00+00:00")
        + run_lines(RUN_C, "2026-10-09T17:00:00+00:00", "2026-10-09T17:04:00+00:00")
    )
    runs = b.summarize_runs(events, "2026-10-09")
    assert runs["since"] == "2026-10-07" and runs["through"] == "2026-10-08"
    assert runs["total"] == 2 and runs["unfinished"] == 1
    newest, oldest = runs["recent"]
    assert (newest["run"], newest["o"]) == (RUN_B, "unfinished")
    assert (oldest["run"], oldest["o"], oldest["sha"], oldest["m"]) == (
        RUN_A,
        "actions",
        "1234567",
        "claude-opus-5",
    )


def test_a_finish_after_the_cutoff_leaves_its_run_unfinished_until_the_next_build():
    events = run_lines(RUN_B, "2026-10-08T23:59:00+00:00", "2026-10-09T00:01:00+00:00")
    assert b.summarize_runs(events, "2026-10-09")["recent"][0]["o"] == "unfinished"


def test_dashboard_hard_fails_on_a_malformed_run_record():
    events = run_lines(RUN_A, "2026-10-07T17:00:00+00:00")
    events.append({**events[0], "id": "dup-start"})
    with pytest.raises(b.ParseError, match="started twice"):
        b.summarize_runs(events, "2026-10-09")


def test_dashboard_hard_fails_on_a_corrupt_state_file():
    with pytest.raises(b.ParseError):
        b.parse_state('{"id": "x"}\n')


def test_run_records_are_emitted_apart_from_the_curated_sections():
    _, _, out = build()
    assert "const RUNS = " in out
    assert out.index("const RUNS = ") < out.index("// ============ Curated")


def test_a_bolded_stop_level_parses():
    # EOD 2026-10-12 bolded the XLE stop; the parser must read the level, not the markup.
    row = (
        "XLE",
        "311",
        "$63.9218",
        "$66.02",
        "+1.44%",
        "+$652.55 (+3.28%)",
        "**$59.778** (10% trail GTC, hwm **$66.42**)",
    )
    book = b.build_book(
        {"kind": "EOD Snapshot", "d": "2026-10-12", "v": 106269.74, "positions": [row]}
    )
    assert book[0]["stop"] == "59.778" and book[0]["protection"] == "trailing"


# ---- research 0006 headline: computed from broker records (#270) -----------


def test_research_0006_figures_are_computed_not_typed():
    # The 09/19 feed line once carried "+3.28% vs SPY +7.04%" as a literal.
    assert "__RESEARCH_0006_RESULT__" in b.STATIC_TAIL
    assert not re.search(r"[+−-]\d+\.\d\d% vs SPY", b.STATIC_TAIL)
    _, _, out = build()
    assert "__RESEARCH_0006_RESULT__" not in out
    assert (
        "Bot +3.28% vs SPY +7.04%, Apr 27 close → Sep 18 close, broker records "
        "(data/broker/, scripts/performance.py); the ETF segment is the drag." in out
    )


def test_research_0006_figures_must_cover_its_window():
    from datetime import date

    from scripts import performance

    p = performance.compute(performance.load_records(), date(2026, 9, 17))
    with pytest.raises(b.ParseError, match="must end 2026-09-18"):
        b.research_0006_result(p)


# ---- EQ: broker records first, log only after them (#270) -----------------


def eq_rows(out):
    return re.findall(
        r'^\{d:"([\d-]+)",n:(\d+),v:([\d.]+),cash:[\d.]+,dp:(?:[-\d.]+|null),src:"(\w+)"',
        out,
        re.M,
    )


def test_eq_plots_broker_equity_for_every_recorded_session():
    from scripts import performance

    records = performance.load_records()
    _, _, out = build()
    rows = eq_rows(out)
    broker = [r for r in rows if r[3] == "broker"]
    end = performance.compute(records).end
    assert broker[0][:3] == ("2026-04-27", "0", "100000.00") and broker[-1][0] == end.isoformat()
    assert len(broker) == performance.compute(records).sessions + 1
    for d, _, v, _ in broker:
        assert Decimal(v) == records.equity[date.fromisoformat(d)].quantize(Decimal("0.01"))
    # The ticket's example: the log says 101502.18 for 11-27, the broker 101479.03.
    assert ("2026-11-27", "101479.03") in {(d, v) for d, _, v, _ in rows}
    assert f'const EQ_BROKER = {{through: "{end}", fetched: "{records.fetched_on}"}};' in out


def test_log_snapshots_after_the_broker_records_are_tagged_log():
    from scripts import performance

    full = performance.load_records()
    cut = date(2026, 11, 27)
    records = performance.Records(
        {d: v for d, v in full.equity.items() if d <= cut},
        {d: v for d, v in full.spy.items() if d <= cut},
        {d: v for d, v in full.spy_raw.items() if d <= cut},
        full.fills,
        full.flows,
        date(2026, 11, 28),
        full.spy_minutes,
    )
    snaps = b.parse_trade_log(b.TRADE_LOG.read_text(encoding="utf-8"))
    rows, latest = b.build_equity(snaps, records)
    assert latest.end == cut and rows[-1]["src"] == "log"
    later = [r for r in rows if r["src"] == "log"]
    assert [r["d"] for r in later] == [s["d"] for s in snaps if s["d"] > "2026-11-27"]
    assert all(
        r["n"] == sessions_between(date(2026, 4, 27), date.fromisoformat(r["d"])) for r in later
    )
    # equity only: no return is published for a close SPY's records do not reach (HO2)
    assert all(r["dp"] is None and r["spy"] is None and r["spyc"] is None for r in later)


def test_dashboard_names_each_source_instead_of_one_unverified_badge():
    html = (REPO / "docs" / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "EQUITY & SPY: BROKER RECORDS THROUGH ${EQ_BROKER.through}" in html
    assert "BOOK, STOPS: LOG ${LOG_ASOF}" in html and "BROKER UNVERIFIED" in html
    assert "TRADE-LOG.md verbatim" not in html


# ---- Same-period SPY beside every portfolio figure (#294) ------------------


def _const(out, name):
    m = re.search(rf"^const {name} = (\{{.*\}});$", out, re.M)
    assert m, f"no const {name}"
    return dict(re.findall(r'(\w+):("[^"]*"|[-\d.]+)', m.group(1)))


def test_phase_kpis_come_from_performance_with_same_period_spy():
    from scripts import performance

    p = performance.compute(performance.load_records())
    perf = _const(build()[2], "PERF")

    def pc(fraction):
        return f"{(fraction * 100).quantize(Decimal('0.01'), rounding='ROUND_HALF_UP'):.2f}"

    assert perf["end"] == f'"{p.end}"' and perf["start"] == f'"{p.start}"'
    assert (perf["bot"], perf["spy"]) == (pc(p.bot_return), pc(p.spy_return))
    assert (perf["dd"], perf["spyDd"]) == (pc(p.drawdown.pct), pc(p.spy_drawdown.pct))
    assert perf["trips"] == str(p.closed_round_trips) and perf["edgeN"] == "30"
    assert perf["sessions"] == str(p.sessions)
    # the peak is the highest broker close, with SPY from the phase start to it
    to_peak = performance.compute(
        performance.load_records(), date.fromisoformat(perf["peakOn"][1:-1])
    )
    assert (perf["peakRet"], perf["peakSpy"]) == (pc(to_peak.bot_return), pc(to_peak.spy_return))
    assert (perf["peakTrips"], perf["peakSes"]) == (
        str(to_peak.closed_round_trips),
        str(to_peak.sessions),
    )
    assert perf["peakOn"] == '"2026-06-01"'


def test_each_review_week_bar_is_its_performance_week_row():
    """One definition of a week: every bar is the review window `performance.py
    --week <review date>` logs, labelled by the review date."""
    from scripts import performance

    records = performance.load_records()
    out = build()[2]
    bars = re.findall(
        r'^\{w:"[\d/]+", start:"([\d-]+)", end:"([\d-]+)", bb:([-\d.]+), spy:([-\d.]+), '
        r"trips:(\d+), rel:([-\d.]+), ses:(\d+), tses:(\d+)\}",
        out,
        re.M,
    )
    weeks = build()[1]
    assert len(bars) == len(weeks)
    for w, (start, end, bb, spy, trips, rel, ses, tses) in zip(weeks, bars, strict=True):
        day = date.fromisoformat(w["d"])
        rw = performance.review_week(records, day)
        p = rw.week
        assert (start, end) == (p.start.isoformat(), p.end.isoformat())
        row = performance.week_markdown(rw, day)
        # the bar's figures are the ones the review row prints
        assert f"| SPY week | {performance.pct(p.spy_return)} total return" in row
        assert f"| Bot vs SPY | {performance.points(p.bot_return - p.spy_return)}: " in row
        q = Decimal("0.01")
        assert Decimal(bb) == (p.bot_return * 100).quantize(q, rounding="ROUND_HALF_UP")
        assert Decimal(spy) == (p.spy_return * 100).quantize(q, rounding="ROUND_HALF_UP")
        assert Decimal(rel) == ((p.bot_return - p.spy_return) * 100).quantize(
            q, rounding="ROUND_HALF_UP"
        )
        assert (int(ses), int(trips), int(tses)) == (
            p.sessions,
            rw.to_date.closed_round_trips,
            rw.to_date.sessions,
        )
    # the 12/04 review: Nov 25 close → Dec 3 close, as --week 2026-12-04 prints it
    assert re.search(
        r'^\{w:"12/04", start:"2026-11-25", end:"2026-12-03", bb:-0.78, spy:3.14, trips:24, '
        r"rel:-3.91, ses:5, tses:153\}",
        out,
        re.M,
    )
    # consecutive windows meet: no session falls between two bars
    for before, after in zip(bars, bars[1:], strict=False):
        assert before[1] == after[0]


def records_through(cut, fetched_on):
    """The committed broker records as a fetch on `fetched_on` saw them: every
    session through `cut`, so a test's records do not grow with later fetches."""
    from scripts import performance

    full = performance.load_records()
    return performance.Records(
        {d: v for d, v in full.equity.items() if d <= cut},
        {d: v for d, v in full.spy.items() if d <= cut},
        {d: v for d, v in full.spy_raw.items() if d <= cut},
        full.fills,
        full.flows,
        fetched_on,
        full.spy_minutes,
    )


def test_weeks_past_the_broker_records_carry_no_spy_figure():
    from scripts import performance

    records = records_through(date(2026, 11, 25), date(2026, 11, 26))
    # The reviews logged through Dec 4, so later reviews cannot change the answer.
    weeks = [w for w in build()[1] if w["d"] <= "2026-12-04"]
    out = b.broker_weeks(weeks, records, performance.compute(records))
    # the Nov 27 review's window ends Nov 25, in the records; Dec 4's ends Dec 3
    assert [w["d"] for w in out if w["bb"] is None] == ["2026-12-04"]
    assert all(
        w["spy"] is None and w["end"] is None and w["start"] is None for w in out if w["bb"] is None
    )


def test_eq_rows_carry_spy_over_the_same_closes():
    from scripts import performance

    records = performance.load_records()
    rows = re.findall(
        r'^\{d:"([\d-]+)",.*,src:"broker",spy:([-\d.]+),spyc:([-\d.]+),', build()[2], re.M
    )
    assert len(rows) == performance.compute(records).sessions + 1
    start = records.spy[performance.PHASE_START]
    for d, _, spyc in rows:
        want = (records.spy[date.fromisoformat(d)] / start - 1) * 100
        assert Decimal(spyc) == want.quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")


def test_no_chart_note_claims_outperformance_by_hand():
    # "Best week: +2.24%, beat S&P" was typed by hand, with no S&P figure or sample size.
    typed = [n for n in b.EQ_NOTES.values() if isinstance(n, str)]
    assert not [n for n in typed if re.search(r"beat|S&P|SPY|outperform|phase high|PEAK", n)]
    out = build()[2]
    assert (
        'note:"Review Jul 3, broker records (data/broker/) Jun 25 close → Jul 2 close: '
        "bot +1.93% vs SPY +1.43% "
        'over 5 sessions; 13 closed trades in 46 sessions by then (under 30): no edge claim"' in out
    )


def test_dashboard_derives_no_return_without_spy():
    html = (REPO / "docs" / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "phasePL" not in html and "DD.dd" not in html  # KPIs read PERF, not EQ
    for figure in (
        "PERF.spy)",
        "PERF.peakSpy)",
        "PERF.spyDd)",
        "pct(w.spy)",
        "pct(p.spy)",
        "PERF.sessions}",
        "PERF.peakSes}",
        "w.tses}",
    ):
        assert figure in html


# ---- SPY week rows (#300) --------------------------------------------------
# From #300 the weekly review logs SPY total return from scripts/performance.py
# --week instead of a web-searched S&P 500 index level.


def review_block(day, bench_rows):
    return (
        f"\n## Week ending {day}\n\n### Stats\n| Metric | Value |\n|--------|-------|\n"
        "| Week return | +$100.00 (+0.10%) |\n" + bench_rows + "\n\n### Overall Grade: B\n"
    )


def spy_rows():
    from scripts import performance

    records = performance.load_records()
    return performance.week_markdown(
        performance.review_week(records, date(2026, 12, 4)), date(2026, 12, 4)
    )


LAST_INDEX_WEEK = "2026-12-04"  # the last review benchmarked on the S&P 500 index


def logged_text():
    """The review log through the Dec 4 review, so each test appends the week
    after it (Dec 11) whatever reviews have been logged since."""
    text = b.WEEKLY_REVIEW.read_text(encoding="utf-8")
    at = text.index(f"\n## Week ending {LAST_INDEX_WEEK}\n")
    after = text.find("\n## ", at + 1)
    return text if after == -1 else text[: after + 1]


def test_the_week_markdown_rows_parse_as_a_spy_week():
    weeks = b.parse_weekly_review(logged_text() + review_block("2026-12-11", spy_rows()))
    w = weeks[-1]
    assert (w["d"], w["bm"], w["spx"], w["spxc"], w["est"]) == (
        "2026-12-11",
        "spy",
        3.14,
        3.14,
        False,
    )
    assert all(x["bm"] == "spx" for x in weeks[:-1])


def test_an_unavailable_spy_week_stays_null_through_to_data_js():
    rows = "| SPY week | unavailable (performance.py --week exit 2: no session) |\n| Bot vs SPY | unavailable |"
    weeks = b.parse_weekly_review(logged_text() + review_block("2026-12-11", rows))
    assert weeks[-1]["spx"] is None and weeks[-1]["spxc"] is None
    snaps = b.parse_trade_log(b.TRADE_LOG.read_text(encoding="utf-8"))
    # Records as the Dec 5 fetch saw them: the Dec 11 window (to Dec 10) is
    # past them, so no broker figure stands in for the unavailable row.
    records = records_through(date(2026, 12, 4), date(2026, 12, 5))
    out = b.emit(snaps, weeks, b.read_state(), records=records)
    assert re.search(
        r'^\{w:"12/11", start:null, end:null, bb:null, spy:null, trips:null, rel:null, '
        r"ses:null, tses:null\},?$",
        out,
        re.M,
    )


@pytest.mark.parametrize(
    "rows, match",
    [
        ("| Bot vs SPY | +0.10 pp |", "exactly one of"),  # no benchmark row
        ("| SPY week | +0.5% (web search) |\n| Bot vs SPY | x |", "neither a total return"),
        ("| SPY week | unavailable |", "Bot vs SPY"),  # the relative row is required too
        (  # an unavailable benchmark leaves nothing to compare with
            "| SPY week | unavailable (fetch failed) |\n| Bot vs SPY | +0.40 pp |",
            "is not",
        ),
        (  # a typed relative row, not the script's, and a claim it may not make
            "| SPY week | +0.50% total return (Dec 4 close → Dec 11 close, 5 sessions; x) |"
            "\n| Bot vs SPY | beat SPY by 0.4 pp |",
            "not the performance.py --week row",
        ),
    ],
)
def test_a_malformed_spy_week_hard_fails(rows, match):
    with pytest.raises(b.ParseError, match=match):
        b.parse_weekly_review(logged_text() + review_block("2026-12-11", rows))


def test_both_benchmark_rows_in_one_week_hard_fail():
    rows = spy_rows() + "\n| S&P 500 week | +0.13% (7,297.49 Nov 27 → 7,306.78 Dec 4) |"
    with pytest.raises(b.ParseError, match="exactly one of"):
        b.parse_weekly_review(logged_text() + review_block("2026-12-11", rows))


def test_no_index_row_after_spy_rows_began():
    text = (
        logged_text()
        + review_block("2026-12-11", spy_rows())
        + review_block("2026-12-18", "| S&P 500 week | +0.50% |\n| Bot vs S&P | 0 |")
    )
    with pytest.raises(b.ParseError, match="after SPY rows began"):
        b.parse_weekly_review(text)


# ---- Every published figure: window, source, same-period SPY (#308) --------
# HO1/HO2 in docs/RUBRIC.md say "every" figure. These read the committed
# data.js, the page's only data, so a figure the builder's guard missed fails too.


def committed():
    return b.OUT.read_text(encoding="utf-8")


def test_committed_data_js_passes_the_published_figures_check():
    b.check_published_figures(committed())


def test_committed_data_js_holds_no_return_without_same_period_spy():
    """Read independently of the builder's guard: every day return has SPY's
    over the same two closes, from broker records; a log point carries none."""
    out = committed()
    eq = re.findall(r'dp:([-\d.]+|null),src:"(\w+)",spy:([-\d.]+|null),spyc:([-\d.]+|null)', out)
    assert len(eq) == len(re.findall(r'^\{d:"\d{4}-', out, re.M))  # every EQ row read
    for dp, src, spy, spyc in eq:
        if dp != "null":
            assert src == "broker" and spy != "null" and spyc != "null"
        if src == "log":
            assert (dp, spy, spyc) == ("null", "null", "null")
    for bb, spy in re.findall(r"bb:([-\d.]+|null), spy:([-\d.]+|null)", out):
        assert (bb == "null") == (spy == "null")


def test_committed_weeks_publish_no_logged_figure():
    """The 06/12 tooltip republished a logged bot −1.65% (Jun 8 → Jun 12) and an
    unsourced 'S&P 500 index +0.70%' under a Jun 4 → Jun 11 header (HO1)."""
    out = committed()
    weeks = re.search(r"^const WEEKS = \[\n(.*?)\n\];$", out, re.M | re.S).group(1)
    assert not re.search(r"\b(?:bot|spx|spxc|est|bm):", weeks)
    html = (REPO / "docs" / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "as logged that week" not in html and "S&amp;P 500 index ${" not in html
    assert "w.spxc" not in html and "w.bot" not in html


def test_committed_prose_holds_no_typed_pl_figure():
    out = committed()
    for text in b.PROSE.findall(out):
        if b.SIGNED_FIGURE.search(text):
            assert all(n in text for n in b.PROSE_FIGURE_NEEDS), text


@pytest.mark.parametrize(
    "old, new, match",
    [
        (  # the 12-07 bar the grader found: a log point's day return, no SPY close
            'dp:0.76,src:"broker",spy:-0.13,spyc:4.41',
            'dp:0.76,src:"log",spy:null,spyc:null',
            "log row publishes a return",
        ),
        (  # a broker day return whose SPY figure went missing
            "spy:-0.13,spyc:4.41",
            "spy:null,spyc:4.41",
            "broker row lacks",
        ),
        (  # a logged weekly figure republished beside the broker ones
            "tses:3}",
            'tses:3, bot:1.40, bm:"spx", spx:0.70}',
            "broker figures only",
        ),
        (  # a week figure without its window
            'start:"2026-04-27", end:"2026-04-30", bb:1.18',
            "start:null, end:null, bb:1.18",
            "without SPY's, its window",
        ),
        (  # a week figure without SPY's
            "bb:1.18, spy:0.49",
            "bb:1.18, spy:null",
            "without SPY's, its window",
        ),
        (  # a typed trade P&L in the decision tape
            "after 93 days (realized P&amp;L in the blotter)",
            "after 93 days: −$947.79 (−4.50%)",
            "no SPY, window or source",
        ),
        (  # a generated-looking figure that drops the window and source
            "Bot +3.28% vs SPY +7.04%, Apr 27 close → Sep 18 close, broker records",
            "Bot +3.28% vs SPY +7.04%",
            "no SPY, window or source",
        ),
        (  # a chart note claiming a return by hand
            'note:"AMD leads the book, up on cost"',
            'note:"AMD +11.96% unrealized"',
            "no SPY, window or source",
        ),
        (  # a phase figure with no SPY beside it
            ", spy:",
            ", spyX:",
            "PERF lacks",
        ),
        (  # ... or a null one
            ", spy:",
            ", spy:null, spyWas:",
            "PERF lacks",
        ),
        (  # an HTML-escaped minus is still a sign
            "after 93 days (realized P&amp;L in the blotter)",
            "after 93 days: &minus;$947.79",
            "no SPY, window or source",
        ),
        (  # "closed" is not a window: a typed figure beside the right words still fails
            'note:"AMD leads the book, up on cost"',
            'note:"AMD +11.96%; SPY closed higher, broker records"',
            "no SPY, window or source",
        ),
    ],
)
def test_published_figures_check_refuses(old, new, match):
    out = committed()
    target = out[out.index("const PERF") :] if old == ", spy:" else out
    assert old in target, old
    bad = out.replace(target, target.replace(old, new, 1), 1)
    with pytest.raises(b.ParseError, match=match):
        b.check_published_figures(bad)


@pytest.mark.parametrize(
    "pattern, repl, match",
    [
        (  # a position's unrealized P&L with no SPY beside it
            r"(const BOOK = \[[^\n]*\n\{[^\n]*?)spy:-?[\d.]+",
            r"\1spy:null",
            "unrealized P&L without SPY's over the same hold",
        ),
        (  # ... or without the hold's closes
            r'(const BOOK = \[[^\n]*\n\{[^\n]*?)hold:"[^"]+"',
            r"\1hold:null",
            "unrealized P&L without SPY's over the same hold",
        ),
        (  # a closed trade's P&L with no SPY beside it
            r'"spy": "[+−][\d.]+"',
            '"spy": null',
            "TRADES row has P&L without SPY's over the same hold",
        ),
        (  # ... or with SPY but no fill-to-fill window
            r'"hold": "(\d{4}-\d\d-\d\d) \d\d:\d\d UTC → (\d{4}-\d\d-\d\d) \d\d:\d\d UTC"',
            r'"hold": "\1 → \2"',
            "TRADES row has P&L without SPY's over the same hold",
        ),
        (  # a closed trade published and marked pending at once
            r'("hold": "[^"]+", "pending": )0',
            r"\g<1>1",
            "must be pending, and only then",
        ),
        (  # a closed trade dropping its P&L without saying it is pending
            r'"pl": \{[^}]*\}, "plp": "[^"]*", "spy": "[^"]*", "hold": "[^"]*"',
            '"pl": null, "plp": null, "spy": null, "hold": null',
            "must be pending, and only then",
        ),
        (  # an open lot claiming a realized figure
            r'"pl": null, "plp": null, "spy": null, "hold": null, "pending": 0, "open": 1',
            '"pl": {"v": "+1.00", "up": 1}, "plp": "+0.10", "spy": "+0.20", '
            '"hold": "2026-11-23 14:00 UTC → 2026-12-04 15:00 UTC", "pending": 0, "open": 1',
            "open lot publishes a realized figure",
        ),
    ],
)
def test_published_figures_check_refuses_trade_pl_without_spy_over_the_hold(pattern, repl, match):
    bad, n = re.subn(pattern, repl, committed(), count=1)
    assert n == 1, pattern
    with pytest.raises(b.ParseError, match=match):
        b.check_published_figures(bad)


def test_committed_trades_and_book_carry_spy_over_each_hold():
    """An independent read of the committed data.js: every published trade or
    position P&L sits beside SPY's return over its window, recomputed here from
    the raw records: SPY's 1-minute VWAP at the window's first and last fill
    minute (a trade) or to the window's close (a position), dividend-adjusted.
    The builder share-weights every partial fill (MRK's four fills span
    minutes), which moves its figure by under 0.2 pp from this two-minute read;
    tests/test_performance.py checks the weighting exactly."""
    out = committed()
    raw = json.loads((performance.DATA / performance.MINUTES_FILE).read_text())["response"]

    def level(stamp):  # "2026-06-03 13:38"
        day = date.fromisoformat(stamp[:10])
        bar = raw[f"{stamp[:10]}T{stamp[11:16]}:00Z"]["bars"]["SPY"][0]
        return Decimal(str(bar["vw"])) * RECORDS.spy[day] / RECORDS.spy_raw[day]

    trades = [json.loads(r) for r in b._block(out, "TRADES")]
    book = re.findall(r'^\{s:"([A-Z.]+)",.*?plp:([^,]+), spy:([^,]+), hold:([^,]+),', out, re.M)
    assert trades and book
    checked = 0
    for t in trades:
        if not t["pl"]:
            continue
        start, end = (h.removesuffix(" UTC") for h in t["hold"].split(" → "))
        want = (level(end) / level(start) - 1) * 100
        assert abs(Decimal(t["spy"].replace("−", "-")) - want) < Decimal("0.2"), t["hold"]
        checked += 1
    for _, plp, spy, hold in book:
        if plp == "null":
            continue
        start, end = hold.strip('"').split(" → ")
        want = (RECORDS.spy[date.fromisoformat(end)] / level(start.removesuffix(" UTC")) - 1) * 100
        assert abs(Decimal(spy) - want) < Decimal("0.2"), hold
        checked += 1
    assert checked > 20
    assert all(t["pending"] == 1 for t in trades if not t["open"] and not t["pl"])


def test_the_build_refuses_to_publish_a_return_without_spy(monkeypatch):
    """The guard runs inside emit: a builder change that published a log row's
    day return would fail the build, not reach the page."""
    real = b.build_equity

    def leaky(snaps, records):
        rows, latest = real(snaps, records)
        for r in rows:
            if r["src"] == "log":
                r["dp"] = Decimal("-0.28")
        return rows, latest

    monkeypatch.setattr(b, "build_equity", leaky)
    snaps = b.parse_trade_log(b.TRADE_LOG.read_text(encoding="utf-8"))
    weeks = b.parse_weekly_review(b.WEEKLY_REVIEW.read_text(encoding="utf-8"))
    with pytest.raises(b.ParseError, match="log row publishes a return"):
        b.emit(snaps, weeks, b.read_state())


def test_published_figures_check_runs_the_repo_figure_scanner():
    """A generated week note that names SPY, its closes and "broker records"
    but no record a grader can open (data/broker/) passes the prose check and
    still fails the scanner a grader's reading is held to (#323, HO1)."""
    out = committed()
    assert "broker records (data/broker/) " in out
    bad = out.replace("broker records (data/broker/) ", "broker records ", 1)
    with pytest.raises(b.ParseError, match="lacks source"):
        b.check_published_figures(bad)
