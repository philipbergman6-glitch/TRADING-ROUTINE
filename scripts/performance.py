#!/usr/bin/env python3
"""Headline performance, computed from broker records committed in data/broker/.

    python3 scripts/performance.py                      # phase start -> latest recorded session
    python3 scripts/performance.py --through 2026-09-18 # phase start -> that session
    python3 scripts/performance.py --json
    python3 scripts/performance.py --week 2026-12-04    # one review week, bot vs SPY, with the sample to date
    python3 scripts/performance.py --week 2026-12-04 --markdown  # the weekly review's two benchmark rows
    python3 scripts/performance.py --trips              # every closed round trip beside SPY over the same fills
    python3 scripts/performance.py --fetch              # refresh data/broker/ (read-only GETs, credentials)

Everything but --fetch runs offline, with no credentials: a grader recomputes
every figure from the committed files. The records, each the broker's response
verbatim with its request and fetch time (numbers kept as the decimal strings
the broker sent, never floats):

- portfolio-history.json  daily broker equity (GET /v2/account/portfolio/history, 1D)
- activities.json         every account activity: fills, fees, the deposit (GET /v2/account/activities)
- spy-daily-bars.json     SPY daily SIP bars, raw and adjusted for dividends (GET /v2/stocks/bars)
- spy-fill-minutes.json   SPY's raw SIP 1-minute bar for the minute of every fill (GET /v2/stocks/bars,
                          timeframe=1Min), one request per minute

What is computed, over the sessions after the 2026-04-27 phase-start close
through the end session (both closes are the broker's 1D equity points):

- bot return: end equity / start equity - 1. Valid only with no deposit or
  withdrawal in the window, so any such flow is an error, not an adjustment.
- SPY total return: the raw SIP closes' ratio times the dividend factors of the
  ex-dates between them, each derived from the dividend-adjusted bars
  (dividend_segments), so a payout after the window cannot move it. The price
  return from raw SIP closes (ADR 0008) is reported beside it.
- max drawdown, bot and SPY: worst close-to-close fall from a running peak.
- worst round trip, closed round trips: FIFO round trips from the fills
  (risk_engine.blotter), test symbols excluded, exited in the window. A
  partial exit of a position still open is not a closed round trip. (These
  are the rubric's "worst trade" and "closed trades".)
- SPY over the same fills, for each closed round trip (--trips, and the worst
  round trip): SPY's level at each of the trip's fills is the volume-weighted
  price of SPY's 1-minute SIP bar containing the fill, times that session's
  dividend factor (adjusted close / raw close), so a ratio of levels is a
  total return. The trip's SPY return is the share-weighted level at its exit
  fills over that at its entry fills: the same minutes the trip was held, not
  the surrounding closes, so an 82-second round trip gets SPY over its two
  fill minutes (to the minute: the bar's VWAP, not the second of the fill).
- average exposure: mean over the window's sessions of (equity - cash) /
  equity, cash rebuilt from the activities (risk_engine.accounting).
- sessions: NYSE sessions in the window; each must carry a broker equity
  point and a SPY bar, or the records are rejected.

--week DATE is the Friday weekly review's benchmark: the bot and SPY from the
close before DATE - 7 to the close before DATE (review_window: Thursday to
Thursday in a normal week, since the review runs at the Friday close and the
fetch records only sessions before today), plus the closed round trips and
sessions from the phase start to that same close (the sample HO7 asks every
comparison to state). Consecutive windows meet, and the window depends on the
date alone, so a later rerun reproduces the row.

Broker equity is used as recorded, including the three sessions ADR 0008
records as broker snapshot artefacts (memory/RECONCILIATION-EXCEPTIONS.json).

Exit codes: 0 ok · 2 usage, or a record missing, malformed or inconsistent · 4 broker unavailable (--fetch)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from dataclasses import dataclass, field, fields
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from risk_engine.accounting import (  # noqa: E402
    CASH_ACTIVITY_TYPES,
    EASTERN,
    CashFlow,
    fill_cash,
    parse_activities,
    session_equity,
    session_of,
)
from risk_engine.blotter import Fill, OpenLot, RoundTrip, build_blotter  # noqa: E402
from risk_engine.market_calendar import is_trading_session  # noqa: E402
from risk_engine.models import to_money  # noqa: E402

DATA = ROOT / "data" / "broker"
HISTORY_FILE = "portfolio-history.json"
ACTIVITIES_FILE = "activities.json"
SPY_FILE = "spy-daily-bars.json"
MINUTES_FILE = "spy-fill-minutes.json"
PHASE_START = date(2026, 4, 27)  # baseline close; first strategy fills 2026-04-28 (research 0006)
RESEARCH_0006_END = date(2026, 9, 18)  # last session of research 0006's hand reconciliation
BENCHMARK = "SPY"
# Engineering test fills of the OTO entry path (2026-08-11, research 0006), not trades.
TEST_SYMBOLS = frozenset({"F"})
# Money moved into or out of the account. Fees and dividends are performance; these are not.
EXTERNAL_FLOWS = frozenset({"JNLC", "CSD", "CSW"})
assert EXTERNAL_FLOWS <= CASH_ACTIVITY_TYPES, (
    "external flows must be cash activities accounting knows"
)
MAX_PAGES = 200
EXIT_OK, EXIT_RECORDS, EXIT_BROKER = 0, 2, 4
# Closed round trips below which no outperformance is evidence of edge (docs/RUBRIC.md HO7).
EDGE_SAMPLE = 30
CENT, BASIS_POINT = Decimal("0.01"), Decimal("0.0001")


class RecordError(Exception):
    """A committed record is missing, malformed, or disagrees with another."""


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Records:
    equity: dict[date, Decimal]  # broker 1D equity by session
    spy: dict[date, Decimal]  # dividend-adjusted SIP close
    spy_raw: dict[date, Decimal]  # raw SIP close
    fills: list[Fill]
    flows: list[CashFlow]
    fetched_on: date  # Eastern date all four records were fetched
    # Raw SIP 1-minute VWAP of SPY by UTC minute, for the minute of each fill.
    spy_minutes: dict[datetime, Decimal] = field(default_factory=dict)


def _read(path: Path) -> dict:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"), parse_float=str)
    except (OSError, json.JSONDecodeError) as exc:
        raise RecordError(f"{path}: {exc}") from exc
    for key in ("source", "fetched_at", "response"):
        if key not in doc:
            raise RecordError(f"{path}: no '{key}'")
    return doc


def _fetched_on(path: Path, doc: dict) -> date:
    try:
        at = datetime.fromisoformat(str(doc["fetched_at"]).replace("Z", "+00:00"))
    except ValueError as exc:
        raise RecordError(f"{path}: fetched_at is not an ISO timestamp") from exc
    if at.tzinfo is None:
        raise RecordError(f"{path}: fetched_at has no timezone")
    return at.astimezone(EASTERN).date()


def _closes(bars: Any, label: str) -> dict[date, Decimal]:
    if not isinstance(bars, list) or not bars:
        raise RecordError(f"{label}: no bars")
    out: dict[date, Decimal] = {}
    for bar in bars:
        try:
            day = date.fromisoformat(str(bar["t"])[:10])
            close = to_money(bar["c"], f"{label} close")
        except (KeyError, TypeError, ValueError) as exc:
            raise RecordError(f"{label}: malformed bar {bar!r}") from exc
        if day in out:
            raise RecordError(f"{label}: two bars for {day}")
        out[day] = close
    return out


def fill_minute(at: datetime) -> datetime:
    """The UTC minute holding a fill: the start of its 1-minute bar."""
    return at.astimezone(timezone.utc).replace(second=0, microsecond=0)


def _minute_key(minute: datetime) -> str:
    return minute.strftime("%Y-%m-%dT%H:%M:%SZ")


def _minutes(response: Any) -> dict[datetime, Decimal]:
    """{UTC minute: raw 1-minute VWAP} from the verbatim per-minute responses."""
    if not isinstance(response, dict):
        raise RecordError(f"{MINUTES_FILE}: response is not an object of minutes")
    out: dict[datetime, Decimal] = {}
    for key, page in response.items():
        try:
            minute = datetime.fromisoformat(key.replace("Z", "+00:00"))
            bars = page["bars"][BENCHMARK]
            bar = next(b for b in bars if b["t"] == key)
            vwap = to_money(bar["vw"], f"{MINUTES_FILE} {key} vw")
        except (KeyError, TypeError, ValueError, StopIteration) as exc:
            raise RecordError(f"{MINUTES_FILE}: no {BENCHMARK} 1-minute bar at {key}") from exc
        if minute.tzinfo is None or minute != fill_minute(minute) or vwap <= 0:
            raise RecordError(f"{MINUTES_FILE}: {key} is not a UTC minute with a positive VWAP")
        out[minute] = vwap
    return out


def load_records(data: Path | None = None) -> Records:
    data = data or DATA
    names = (HISTORY_FILE, ACTIVITIES_FILE, SPY_FILE, MINUTES_FILE)
    docs = {name: _read(data / name) for name in names}
    # The equity, the activities and the daily bars are cut at the same session,
    # so they must come from one fetch. The fill minutes need not: a past
    # minute's raw bar does not change, and with_spy refuses a fill whose
    # minute is missing.
    fetched = {name: _fetched_on(data / name, doc) for name, doc in docs.items()}
    fetched.pop(MINUTES_FILE)
    if len(set(fetched.values())) != 1:
        raise RecordError(
            f"records were fetched on different days {fetched}; refresh them together (--fetch)"
        )
    history = docs[HISTORY_FILE]["response"]
    spy = docs[SPY_FILE]["response"]
    try:
        equity = session_equity(history["timestamp"], history["equity"])
        fills, flows = parse_activities(docs[ACTIVITIES_FILE]["response"])
        adjusted, raw = _closes(spy["adjusted"], "SPY adjusted"), _closes(spy["raw"], "SPY raw")
    except (KeyError, TypeError, ValueError) as exc:
        raise RecordError(f"{data}: {exc}") from exc
    if set(adjusted) != set(raw):
        raise RecordError("SPY raw and adjusted bars cover different sessions")
    minutes = _minutes(docs[MINUTES_FILE]["response"])
    return Records(equity, adjusted, raw, fills, flows, next(iter(fetched.values())), minutes)


# --------------------------------------------------------------------------
# Computation (pure)
# --------------------------------------------------------------------------


# Inferred vendor model (an assumption, not documented by Alpaca): an adjustment=all
# close is round(raw close x F, 2), where F, the product of every later dividend's
# factor, is one constant between two ex-dates. A payout after the records
# rescales every F and re-rounds, moving a ratio of adjusted closes by up to
# ~1.4e-5. Bracketing F by every session of its segment pins it to ~1e-6, and a
# window inside one segment needs no F at all.
ADJUSTED_ROUNDING = CENT
MIN_DIVIDEND_JUMP = Decimal("0.0001")  # SPY's quarterly payout is ~0.25% of its price


@dataclass(frozen=True)
class DividendSegment:
    """Sessions sharing one dividend factor F, with F's bracket from the cent rounding."""

    first: date
    last: date
    low: Decimal
    high: Decimal

    @property
    def factor(self) -> Decimal:
        return (self.low + self.high) / 2


def dividend_segments(
    adjusted: dict[date, Decimal], raw: dict[date, Decimal]
) -> list[DividendSegment]:
    """Split the sessions where the dividend factor (adjusted / raw close) steps up.
    Every session brackets F within its close's cent rounding; a session whose
    bracket misses its segment's starts the next segment (an ex-date). Raises
    RecordError where the vendor model does not hold, so no jump is guessed."""
    if set(adjusted) != set(raw) or not raw:
        raise RecordError("SPY raw and adjusted bars cover different sessions")
    half = ADJUSTED_ROUNDING / 2
    segments: list[DividendSegment] = []
    for day in sorted(raw):
        close, price = adjusted[day], raw[day]
        if close != close.quantize(ADJUSTED_ROUNDING) or price <= 0 or close <= 0:
            raise RecordError(
                f"SPY {day}: adjusted close {close} / raw close {price} is not a positive "
                "cent-rounded pair; the dividend factor cannot be bracketed"
            )
        low, high = (close - half) / price, (close + half) / price
        last = segments[-1] if segments else None
        if last is not None and low <= last.high and high >= last.low:
            segments[-1] = DividendSegment(
                last.first, day, max(last.low, low), min(last.high, high)
            )
            continue
        if last is not None:
            if high < last.low:
                raise RecordError(
                    f"SPY dividend factor falls on {day}: not a dividend; the adjusted "
                    "bars do not follow round(raw x factor, 2)"
                )
            if low / last.high - 1 < MIN_DIVIDEND_JUMP:
                raise RecordError(
                    f"SPY dividend factor steps by under {MIN_DIVIDEND_JUMP} on {day}: "
                    "no dividend jump can be derived; the adjusted bars do not follow "
                    "round(raw x factor, 2)"
                )
        segments.append(DividendSegment(day, day, low, high))
    return segments


def spy_total_return(records: Records, start: date, end: date) -> Decimal:
    """SPY total return from the `start` close to the `end` close: the raw close
    ratio times the dividend factor ratio of their segments (exactly 1 when no
    ex-date falls between them)."""

    def factor(day: date) -> Decimal:
        for seg in segments:
            if seg.first <= day <= seg.last:
                return seg.factor
        raise RecordError(f"no {BENCHMARK} bar for {day} in {SPY_FILE}")

    segments = dividend_segments(records.spy, records.spy_raw)
    return records.spy_raw[end] / records.spy_raw[start] * (factor(end) / factor(start)) - 1


@dataclass(frozen=True)
class Drawdown:
    pct: Decimal  # fraction, <= 0
    peak_on: date
    peak: Decimal
    trough_on: date
    trough: Decimal


@dataclass(frozen=True)
class Performance:
    start: date
    end: date
    fetched_on: date
    equity_start: Decimal
    equity_end: Decimal
    bot_return: Decimal  # fractions throughout
    spy_start: Decimal  # adjusted closes
    spy_end: Decimal
    spy_return: Decimal
    spy_price_return: Decimal
    drawdown: Drawdown
    spy_drawdown: Drawdown
    worst_round_trip: SpyTrip | None
    closed_round_trips: int
    avg_exposure: Decimal
    sessions: int


@dataclass(frozen=True)
class SpyTrip(RoundTrip):
    """A closed round trip beside SPY over the same fills (module docstring)."""

    spy_in: Decimal  # share-weighted SPY level at the entry fills
    spy_out: Decimal  # ... at the exit fills

    @property
    def spy_return(self) -> Decimal:
        return self.spy_out / self.spy_in - 1


def spy_level(records: Records, at: datetime) -> Decimal:
    """SPY at a fill: its 1-minute VWAP times the session's dividend factor."""
    minute = fill_minute(at)
    if minute not in records.spy_minutes:
        raise RecordError(
            f"no {BENCHMARK} 1-minute bar for the fill minute {_minute_key(minute)} "
            f"in {MINUTES_FILE}: run --fetch"
        )
    day = session_of(at)
    if day not in records.spy or day not in records.spy_raw:
        raise RecordError(f"no {BENCHMARK} daily bar for the fill session {day}: run --fetch")
    return records.spy_minutes[minute] * records.spy[day] / records.spy_raw[day]


def _spy_at_fills(
    records: Records, symbol: str, order_ids: tuple[str, ...], side: str, what: str
) -> tuple[Decimal, Decimal]:
    """(shares, share-weighted SPY level) over `symbol`'s `side` fills of `order_ids`."""
    legs = [
        f
        for f in records.fills
        if f.order_id in order_ids and f.symbol == symbol and f.side == side
    ]
    shares = sum((f.qty for f in legs), Decimal(0))
    if shares <= 0:
        raise RecordError(f"{what}: no {side} fills in the broker records")
    return shares, sum((f.qty * spy_level(records, f.at) for f in legs), Decimal(0)) / shares


def with_spy(records: Records, trip: RoundTrip) -> SpyTrip:
    """`trip` beside SPY over the same fills: every fill of its entry and exit
    orders, weighted by shares. Both legs must account for the trip's shares."""
    what = f"{trip.symbol} round trip {trip.entered:%Y-%m-%d} → {trip.exited:%Y-%m-%d}"

    def leg(order_ids: tuple[str, ...], side: str) -> Decimal:
        shares, level = _spy_at_fills(records, trip.symbol, order_ids, side, what)
        if shares != trip.qty:
            raise RecordError(
                f"{what}: its {side} fills hold {shares} shares, not the trip's {trip.qty}"
            )
        return level

    base = {f.name: getattr(trip, f.name) for f in fields(RoundTrip)}
    return SpyTrip(
        **base,
        spy_in=leg(trip.entry_order_ids, "buy"),
        spy_out=leg(trip.exit_order_ids, "sell"),
    )


def open_lot_vs_spy(records: Records, symbol: str, day: date) -> tuple[Decimal, OpenLot]:
    """SPY over an open position's hold to `day`'s close: the share-weighted
    SPY level at the lot's entry fills to `day`'s adjusted close. Returns the
    fraction and the lot as the fills through `day` build it."""
    if day not in records.spy:
        raise RecordError(f"no {BENCHMARK} close for {day} in {SPY_FILE}: run --fetch")
    blotter = build_blotter([f for f in records.fills if session_of(f.at) <= day], TEST_SYMBOLS)
    lot = next((o for o in blotter.open_lots if o.symbol == symbol), None)
    if lot is None:
        raise RecordError(f"the broker fills through {day} hold no open {symbol} lot")
    _, level = _spy_at_fills(
        records, symbol, lot.entry_order_ids, "buy", f"open {symbol} lot through {day}"
    )
    return records.spy[day] / level - 1, lot


def max_drawdown(series: dict[date, Decimal]) -> Drawdown:
    days = sorted(series)
    peak_on = days[0]
    worst = Drawdown(Decimal(0), peak_on, series[peak_on], peak_on, series[peak_on])
    for day in days:
        if series[day] > series[peak_on]:
            peak_on = day
        dd = series[day] / series[peak_on] - 1
        if dd < worst.pct:
            worst = Drawdown(dd, peak_on, series[peak_on], day, series[day])
    return worst


def closed_trips(fills: list[Fill], end: date) -> list[RoundTrip]:
    """Round trips closed by the end session, test symbols excluded.

    build_blotter also reports the sold part of a position still open as a
    trip; that is a partial exit, not a closed round trip, so it is dropped."""
    blotter = build_blotter([f for f in fills if session_of(f.at) <= end], TEST_SYMBOLS)
    still_open = {lot.symbol: lot.entered for lot in blotter.open_lots}
    return [
        t
        for t in blotter.round_trips
        if not (t.symbol in still_open and still_open[t.symbol] <= t.exited)
    ]


def cash_by_session(
    fills: list[Fill], flows: list[CashFlow], sessions: list[date]
) -> dict[date, Decimal]:
    events = sorted(
        [(c.on, c.amount) for c in flows] + [(session_of(f.at), fill_cash(f)) for f in fills],
        key=lambda e: e[0],
    )
    out: dict[date, Decimal] = {}
    cash, i = Decimal(0), 0
    for day in sorted(sessions):
        while i < len(events) and events[i][0] <= day:
            cash += events[i][1]
            i += 1
        out[day] = cash
    return out


def compute(
    records: Records, through: date | None = None, start: date = PHASE_START
) -> Performance:
    end = through or max(records.spy)
    for label, day in (("start", start), ("end", end)):
        if not is_trading_session(day):
            raise RecordError(f"{label} {day} is not an NYSE session")
    if end <= start:
        raise RecordError(f"end session {end} is not after the phase start {start}")
    if end > max(records.spy):
        raise RecordError(f"no SPY bar after {max(records.spy)}; {end} is past the records")
    late = [d for d in records.equity if d > max(records.spy) and d < records.fetched_on]
    if late:
        raise RecordError(
            f"broker equity runs to {max(late)} but SPY bars stop at {max(records.spy)}"
        )
    sessions = []
    day = start
    while day <= end:
        if is_trading_session(day):
            sessions.append(day)
        day += timedelta(days=1)
    for name, series in (("broker equity", records.equity), ("SPY bars", records.spy)):
        missing = [d.isoformat() for d in sessions if d not in series]
        if missing:
            raise RecordError(
                f"{name} has no point for session(s) {', '.join(missing[:5])}"
                + (f" and {len(missing) - 5} more" if len(missing) > 5 else "")
            )
    moved = [c for c in records.flows if c.kind in EXTERNAL_FLOWS and start < c.on <= end]
    if moved:
        raise RecordError(
            f"{moved[0].kind} {moved[0].amount} on {moved[0].on} moves money in or out of the "
            "account inside the window; a simple equity ratio is no longer a return"
        )

    equity = {d: records.equity[d] for d in sessions}
    spy = {d: records.spy[d] for d in sessions}
    window = sessions[1:]  # sessions after the baseline close
    cash = cash_by_session(records.fills, records.flows, window)
    exposure = sum(((equity[d] - cash[d]) / equity[d] for d in window), Decimal(0)) / len(window)
    trips = [t for t in closed_trips(records.fills, end) if start < session_of(t.exited)]
    worst = min(trips, key=lambda t: (t.pnl, t.exited)) if trips else None
    return Performance(
        start=start,
        end=end,
        fetched_on=records.fetched_on,
        equity_start=equity[start],
        equity_end=equity[end],
        bot_return=equity[end] / equity[start] - 1,
        spy_start=spy[start],
        spy_end=spy[end],
        # Raw closes x derived dividend factors, stable under later payouts (vendor model above).
        spy_return=spy_total_return(records, start, end),
        spy_price_return=records.spy_raw[end] / records.spy_raw[start] - 1,
        drawdown=max_drawdown(equity),
        spy_drawdown=max_drawdown(spy),
        worst_round_trip=None if worst is None else with_spy(records, worst),
        closed_round_trips=len(trips),
        avg_exposure=exposure,
        sessions=len(window),
    )


@dataclass(frozen=True)
class Week:
    """One review: `week` over the review window, `to_date` from the phase start
    to the same close."""

    week: Performance
    to_date: Performance


def review_window(day: date) -> tuple[date, date]:
    """The review dated `day` covers the sessions after the close before the
    previous review date (`day` - 7) through the close before `day`.

    The fetch records only sessions before today and the review runs at the
    Friday close, so the window is fixed by the date alone: Thursday to Thursday
    in a normal week, never Friday from a quote. Consecutive windows meet, so no
    session falls between two reviews, and a later rerun reproduces the row."""
    return max(last_closed_session(day - timedelta(days=7)), PHASE_START), last_closed_session(day)


def review_week(records: Records, day: date) -> Week:
    start, end = review_window(day)
    if end not in records.spy:
        raise RecordError(
            f"the review window {start} → {end} needs the {end} close; the records end "
            f"{max(records.spy)} (fetched {records.fetched_on}): run --fetch"
        )
    return Week(compute(records, end, start), compute(records, end))


def _day(d: date) -> str:
    """Dec 4, as the weekly review writes a session."""
    return f"{d:%b} {d.day}"


def edge_note(to_date: Performance) -> str:
    """What a one-week figure may claim, given the closed round trips to date (HO7)."""
    if to_date.closed_round_trips < EDGE_SAMPLE:
        return f"under {EDGE_SAMPLE}, no beat, alpha or edge claim"
    return "one week, no edge claim"


def render_week(w: Week) -> str:
    p, t = w.week, w.to_date
    lines = [
        f"Review window: {p.start} close → {p.end} close, {p.sessions} sessions",
        f"Source: data/broker/ (Alpaca paper account records, fetched {p.fetched_on})",
    ]
    rows = [
        (
            "Bot (broker equity)",
            pct(p.bot_return),
            f"{money(p.equity_start)} → {money(p.equity_end)}",
        ),
        (
            "SPY total return",
            pct(p.spy_return),
            f"adjusted SIP close {p.spy_start} → {p.spy_end}; price return {pct(p.spy_price_return)}",
        ),
        ("Relative", points(p.bot_return - p.spy_return), "one week: not evidence of edge"),
        ("Closed round trips", str(p.closed_round_trips), "exited in the week"),
        (
            "Sample to date",
            f"{t.closed_round_trips} trips",
            f"in {t.sessions} sessions after the {t.start} close; {edge_note(t)}",
        ),
    ]
    width = max(len(r[0]) for r in rows)
    lines.append("")
    lines += [f"{label:<{width}}  {value:<10} {note}".rstrip() for label, value, note in rows]
    return "\n".join(lines)


def week_markdown(w: Week, day: date) -> str:
    """The weekly review's 'SPY week' and 'Bot vs SPY' stats rows, ready to paste."""
    p, t = w.week, w.to_date
    sample = (
        f"one week; {t.closed_round_trips} closed round trips in {t.sessions} sessions "
        f"since the {_day(t.start)} close"
    )
    sample += f": {edge_note(t)}"
    return "\n".join(
        [
            f"| SPY week | {pct(p.spy_return)} total return ({_day(p.start)} close → "
            f"{_day(p.end)} close, {p.sessions} sessions; data/broker/ fetched "
            f"{p.fetched_on}, scripts/performance.py --week {day}) |",
            f"| Bot vs SPY | {points(p.bot_return - p.spy_return)}: bot {pct(p.bot_return)} "
            f"(broker equity {money(p.equity_start)} → {money(p.equity_end)}) vs SPY "
            f"{pct(p.spy_return)}, same closes; {sample} |",
        ]
    )


def week_json(w: Week) -> dict:
    t = w.to_date
    return {
        "week": to_json(w.week),
        "to_date": {
            "start": t.start.isoformat(),
            "end": t.end.isoformat(),
            "closed_round_trips": t.closed_round_trips,
            "sessions": t.sessions,
        },
        "edge_sample": EDGE_SAMPLE,
    }


# --------------------------------------------------------------------------
# Formatting (shared by README numbers and the dashboard)
# --------------------------------------------------------------------------


def _sign(v: Decimal, plus: str = "+") -> str:
    """U+2212 minus, as the docs and dashboard print it."""
    return "−" if v < 0 else plus


def pct(fraction: Decimal, places: str = "0.01") -> str:
    """+3.28% / −10.32%."""
    v = (fraction * 100).quantize(Decimal(places), rounding=ROUND_HALF_UP)
    return f"{_sign(v)}{abs(v)}%"


def share(fraction: Decimal) -> str:
    """An unsigned share of equity to one decimal: 61.8%."""
    return pct(fraction, "0.1").lstrip("+")


def money(v: Decimal, signed: bool = False) -> str:
    v = v.quantize(CENT, rounding=ROUND_HALF_UP)
    return f"{_sign(v, '+' if signed else '')}${abs(v):,.2f}"


def points(fraction: Decimal) -> str:
    """A difference of two returns in percentage points: −3.76 pp."""
    v = (fraction * 100).quantize(CENT, rounding=ROUND_HALF_UP)
    return f"{_sign(v)}{abs(v)} pp"


def round_trip_label(t: RoundTrip | None) -> str:
    """NVDA −$1,823.96 (−9.23%); SPY −1.02% same fills. A trip without SPY
    beside it is refused, not printed bare (HO2)."""
    if t is None:
        return "none closed"
    if not isinstance(t, SpyTrip):
        raise RecordError(f"{t.symbol} round trip has no SPY over the same fills (with_spy)")
    return (
        f"{t.symbol} {money(t.pnl, signed=True)} ({pct(t.pnl_pct / 100)}); "
        f"SPY {pct(t.spy_return)} same fills"
    )


def utc_minute(at: datetime) -> str:
    return f"{at.astimezone(timezone.utc):%Y-%m-%d %H:%M}"


def fill_window(t: RoundTrip) -> str:
    """2026-06-03 13:38 UTC → 2026-06-09 16:40 UTC: first entry fill to last exit fill."""
    return f"{utc_minute(t.entered)} UTC → {utc_minute(t.exited)} UTC"


def closed_with_spy(records: Records, through: date | None = None) -> list[SpyTrip]:
    """Every closed round trip exited after the phase start through `through`
    (default the last recorded session), oldest exit first, beside SPY."""
    end = through or max(records.spy)
    if end > max(records.spy):
        raise RecordError(f"no SPY bar after {max(records.spy)}; {end} is past the records")
    trips = [t for t in closed_trips(records.fills, end) if PHASE_START < session_of(t.exited)]
    return [with_spy(records, t) for t in trips]


def trips_markdown(records: Records, through: date | None = None) -> str:
    """The closed round trips as a Markdown table, each with its fill-to-fill
    window, its source and SPY over the same fills (--trips)."""
    end = through or max(records.spy)
    trips = closed_with_spy(records, end)
    lines = [
        f"Closed round trips exited {PHASE_START} close → {end} close, FIFO from the broker fills "
        f"in data/broker/ (fetched {records.fetched_on}), test symbols excluded: "
        f"`python3 scripts/performance.py --trips --through {end}`. Window: first entry fill → "
        "last exit fill, UTC. SPY, same fills: SPY's 1-minute VWAP at those fills, "
        f"dividend-adjusted ({MINUTES_FILE}, {SPY_FILE}).",
        "",
        "| Symbol | Entry fill (UTC) | Exit fill (UTC) | Qty | Avg in | Avg out | P&L | P&L % "
        "| SPY, same fills | vs SPY |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for t in trips:
        lines.append(
            f"| {t.symbol} | {utc_minute(t.entered)} | {utc_minute(t.exited)} | {t.qty} | {t.avg_in:.2f} "
            f"| {t.avg_out:.2f} | {money(t.pnl, signed=True)} | {pct(t.pnl_pct / 100)} "
            f"| {pct(t.spy_return)} | {points(t.pnl_pct / 100 - t.spy_return)} |"
        )
    return "\n".join(lines)


def render(p: Performance) -> str:
    dd, spy_dd, worst = p.drawdown, p.spy_drawdown, p.worst_round_trip
    rows = [
        (
            "Bot (broker equity)",
            pct(p.bot_return),
            f"{money(p.equity_start)} → {money(p.equity_end)}",
        ),
        (
            "SPY total return",
            pct(p.spy_return),
            f"adjusted SIP close {p.spy_start} → {p.spy_end}; "
            f"price return {pct(p.spy_price_return)}",
        ),
        ("Relative", points(p.bot_return - p.spy_return), ""),
        (
            "Max drawdown",
            pct(dd.pct),
            f"{dd.peak_on} {money(dd.peak)} → {dd.trough_on} {money(dd.trough)}",
        ),
        ("SPY max drawdown", pct(spy_dd.pct), f"{spy_dd.peak_on} → {spy_dd.trough_on}"),
        (
            "Worst round trip",
            round_trip_label(worst),
            f"{session_of(worst.entered)} → {session_of(worst.exited)}" if worst else "",
        ),
        ("Average exposure", share(p.avg_exposure), "(equity − cash) ÷ equity at each close"),
        (
            "Closed round trips",
            str(p.closed_round_trips),
            f"test symbols excluded: {', '.join(sorted(TEST_SYMBOLS))}",
        ),
        ("Sessions", str(p.sessions), f"NYSE sessions after the {p.start} close"),
    ]
    width = max(len(r[0]) for r in rows)
    lines = [
        f"Headline performance, {p.start} close → {p.end} close",
        f"Source: data/broker/ (Alpaca paper account records, fetched {p.fetched_on})",
        "",
    ]
    lines += [f"{label:<{width}}  {value:<26} {note}".rstrip() for label, value, note in rows]
    return "\n".join(lines)


def to_json(p: Performance) -> dict:
    def dd(d: Drawdown) -> dict:
        return {
            "pct": str(d.pct.quantize(BASIS_POINT)),
            "peak_on": d.peak_on.isoformat(),
            "peak": str(d.peak),
            "trough_on": d.trough_on.isoformat(),
            "trough": str(d.trough),
        }

    t = p.worst_round_trip
    return {
        "start": p.start.isoformat(),
        "end": p.end.isoformat(),
        "fetched_on": p.fetched_on.isoformat(),
        "equity_start": str(p.equity_start),
        "equity_end": str(p.equity_end),
        "bot_return": str(p.bot_return.quantize(BASIS_POINT)),
        "spy_start": str(p.spy_start),
        "spy_end": str(p.spy_end),
        "spy_return": str(p.spy_return.quantize(BASIS_POINT)),
        "spy_price_return": str(p.spy_price_return.quantize(BASIS_POINT)),
        "max_drawdown": dd(p.drawdown),
        "spy_max_drawdown": dd(p.spy_drawdown),
        "worst_round_trip": None
        if t is None
        else {
            "symbol": t.symbol,
            "entered": session_of(t.entered).isoformat(),
            "exited": session_of(t.exited).isoformat(),
            "pnl": str(t.pnl),
            "pnl_pct": str(t.pnl_pct),
            "spy_same_fills": str(t.spy_return.quantize(BASIS_POINT)),
        },
        "closed_round_trips": p.closed_round_trips,
        "avg_exposure": str(p.avg_exposure.quantize(BASIS_POINT)),
        "sessions": p.sessions,
        "test_symbols_excluded": sorted(TEST_SYMBOLS),
    }


# --------------------------------------------------------------------------
# Fetch (the only part that touches the broker; GET only, via scripts/alpaca.sh)
# --------------------------------------------------------------------------


def last_closed_session(today: date) -> date:
    """The latest session before today: its SIP close and 1D equity point are final."""
    day = today - timedelta(days=1)
    while not is_trading_session(day):
        day -= timedelta(days=1)
    return day


def _bars(read: Callable[..., Any], cmd: str, end: date) -> list[dict]:
    rows: list[dict] = []
    cursor = None
    for _ in range(MAX_PAGES):
        page = read(
            cmd, BENCHMARK, PHASE_START.isoformat(), end.isoformat(), *([cursor] if cursor else [])
        )
        if not isinstance(page, dict) or not isinstance(page.get("bars"), dict):
            raise RecordError(f"{cmd} response has no 'bars' object")
        if not isinstance(page["bars"].get(BENCHMARK), list):
            raise RecordError(f"{cmd} page has no {BENCHMARK} bars")
        rows.extend(page["bars"][BENCHMARK])
        cursor = page.get("next_page_token")
        if not cursor:
            return rows
    raise RecordError(f"more than {MAX_PAGES} {cmd} pages; refusing an unbounded read")


def _fill_minutes(
    read: Callable[..., Any], activities: Any, end: date, kept: dict[str, Any]
) -> dict[str, Any]:
    """SPY's raw 1-minute bar for the minute of every fill through `end`, each
    response kept verbatim under its minute. A past minute's raw bar does not
    change, so a minute already in `kept` (the committed record) with a bar
    that parses is carried over; only the others are fetched, one GET each."""
    try:
        fills, _ = parse_activities(activities)
    except (KeyError, TypeError, ValueError) as exc:
        raise RecordError(f"{ACTIVITIES_FILE}: {exc}") from exc
    minutes = sorted(
        {
            fill_minute(f.at)
            for f in fills
            if f.symbol not in TEST_SYMBOLS and session_of(f.at) <= end
        }
    )
    out: dict[str, Any] = {}
    for minute in minutes:
        key = _minute_key(minute)
        if key in kept:
            try:
                _minutes({key: kept[key]})
                out[key] = kept[key]
                continue
            except RecordError:
                pass  # refetched below; the staged record is validated whole
        last = minute + timedelta(seconds=59)
        out[key] = read("bars-minute", BENCHMARK, key, _minute_key(last))
    return out


def _kept_minutes(data: Path) -> dict[str, Any]:
    """The committed minutes record's responses, or none if there is no record."""
    path = data / MINUTES_FILE
    if not path.exists():
        return {}
    response = _read(path)["response"]
    if not isinstance(response, dict):
        raise RecordError(f"{path}: response is not an object of minutes")
    return response


def fetch(read: Callable[..., Any], now: datetime, data: Path | None = None) -> dict[str, int]:
    """Refresh the four records through `read` (scripts/alpaca.sh GETs). Returns row counts."""
    data = data or DATA
    from scripts.reconcile_equity import fetch_activities

    today = now.astimezone(EASTERN).date()
    end = last_closed_session(today)
    period = f"{today.year - PHASE_START.year + 1}A"  # whole years back past the phase start
    history = read("portfolio-history", period)
    activities = fetch_activities(read)
    raw, adjusted = _bars(read, "bars", end), _bars(read, "bars-adjusted", end)
    kept = _kept_minutes(data)
    minutes = _fill_minutes(read, activities, end, kept)
    stamp = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    account = os.environ.get("ALPACA_PROFILE", "production")
    note = (
        "Broker response verbatim, numbers kept as the decimal strings the broker sent. "
        "Refresh with: python3 scripts/performance.py --fetch"
    )
    docs = {
        HISTORY_FILE: {
            "source": f"Alpaca paper account ({account} profile): GET /v2/account/portfolio/history"
            f"?period={period}&timeframe=1D (scripts/alpaca.sh portfolio-history {period})",
            "fetched_at": stamp,
            "note": note,
            "response": history,
        },
        ACTIVITIES_FILE: {
            "source": f"Alpaca paper account ({account} profile): GET /v2/account/activities, every "
            "type, paged (scripts/alpaca.sh activities-all)",
            "fetched_at": stamp,
            "note": note,
            "response": activities,
        },
        SPY_FILE: {
            "source": f"Alpaca market data: GET /v2/stocks/bars?symbols={BENCHMARK}&timeframe=1Day"
            f"&start={PHASE_START}&end={end}&feed=sip, adjustment=raw (scripts/alpaca.sh bars) "
            "and adjustment=all (scripts/alpaca.sh bars-adjusted)",
            "fetched_at": stamp,
            "note": note + ". 'adjusted' closes move whenever SPY pays a dividend; "
            "their ratio is the total return.",
            "response": {"raw": raw, "adjusted": adjusted},
        },
        MINUTES_FILE: {
            "source": f"Alpaca market data: GET /v2/stocks/bars?symbols={BENCHMARK}&timeframe=1Min"
            "&start=<minute>&end=<minute+59s>&feed=sip&adjustment=raw, one request per minute "
            "holding a fill through the last closed session (scripts/alpaca.sh bars-minute); "
            "a minute already in the previous record is carried over verbatim",
            "fetched_at": stamp,
            "note": note + ". Keyed by the UTC minute; SPY at a fill is that bar's 'vw'.",
            "response": minutes,
        },
    }
    data.mkdir(parents=True, exist_ok=True)
    # Stage all four beside the committed ones and prove they load and
    # compute before any committed record is replaced.
    with tempfile.TemporaryDirectory(dir=data, prefix=".fetch-") as staging:
        stage = Path(staging)
        for name, doc in docs.items():
            (stage / name).write_text(
                json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            (stage / name).chmod(0o644)
        fresh = load_records(stage)
        compute(fresh)
        closed_with_spy(fresh)  # every closed round trip has SPY at its fill minutes
        for name in docs:
            os.replace(stage / name, data / name)
    return {
        "equity points": len(fresh.equity),
        "activities": len(activities),
        "SPY bars": len(raw),
        "SPY fill minutes": len(minutes),
        "SPY fill minutes fetched": sum(1 for k in minutes if minutes[k] is not kept.get(k)),
    }


# --------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--through",
        type=date.fromisoformat,
        help="end session (YYYY-MM-DD); default the latest recorded",
    )
    ap.add_argument(
        "--week",
        type=date.fromisoformat,
        help="review date (YYYY-MM-DD): that week's bot vs SPY and the sample to date",
    )
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument(
        "--markdown", action="store_true", help="with --week: the weekly review's two stats rows"
    )
    ap.add_argument(
        "--trips",
        action="store_true",
        help="every closed round trip beside SPY over the same fills, as a Markdown table",
    )
    ap.add_argument(
        "--fetch", action="store_true", help="refresh data/broker/ from the broker (read-only)"
    )
    args = ap.parse_args(argv)
    if args.week and args.through:
        ap.error("--week and --through are exclusive")
    if args.markdown and (not args.week or args.json):
        ap.error("--markdown needs --week and excludes --json")
    if args.fetch and (args.week or args.through or args.json or args.markdown or args.trips):
        ap.error("--fetch takes no other flag; compute in a second run")
    if args.trips and (args.week or args.json or args.markdown):
        ap.error("--trips takes only --through")
    try:
        if args.fetch:
            from scripts.validate_order import adapter  # broker reads exit 4 on any failure

            try:
                counts = fetch(adapter, datetime.now(timezone.utc))
            except (RecordError, ValueError, KeyError, TypeError) as exc:
                print(f"performance --fetch: {exc}", file=sys.stderr)
                return EXIT_BROKER
            print(
                "fetched "
                + ", ".join(f"{n} {k}" for k, n in counts.items())
                + f" into {DATA.relative_to(ROOT)}/"
            )
            return EXIT_OK
        if args.trips:
            print(trips_markdown(load_records(), args.through))
            return EXIT_OK
        if args.week:
            wk = review_week(load_records(), args.week)
            if args.markdown:
                print(week_markdown(wk, args.week))
            elif args.json:
                print(json.dumps(week_json(wk), indent=2))
            else:
                print(render_week(wk))
            return EXIT_OK
        perf = compute(load_records(), args.through)
    except RecordError as exc:
        print(f"performance: {exc}", file=sys.stderr)
        return EXIT_RECORDS
    print(json.dumps(to_json(perf), indent=2) if args.json else render(perf))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
