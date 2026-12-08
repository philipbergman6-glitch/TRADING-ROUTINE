#!/usr/bin/env python3
"""Regenerate docs/dashboard/data.js from memory/ logs. Deterministic, no LLM.

Parses:
  - data/broker/          -> EQ  (broker 1D equity for every session from the
                                  phase start through the last fetched one;
                                  cash % rebuilt from broker activities;
                                  scripts/performance.py loads and checks them)
                          -> the figures in FEED's research 0006 line
  - memory/TRADE-LOG.md   -> EQ tail (EOD snapshots dated after the broker
                                  records, src "log": equity only, broker
                                  unverified, and no return until the next
                                  `performance.py --fetch` brings SPY's close;
                                  daily closes ONLY, midday entries are prose)
                          -> BOOK (positions table of the latest EOD snapshot;
                                  unrealized P&L from the latest EOD snapshot
                                  the broker records reach, beside SPY's over
                                  the same hold)
  - memory/WEEKLY-REVIEW.md -> WEEKS (the review dates; each week's figures
                              come from data/broker/, never from the log)
  - state/events.jsonl     -> RUNS (run records, ADR 0012: machine-written by
                              every routine and monitor run; runs started
                              before LOG_ASOF only, so a later record cannot
                              make the committed data.js stale)
  - memory/BLOTTER.json    -> TRADES (scripts/blotter.py --json, written by the
                              daily summary from broker fills: FIFO round
                              trips and open lots; open lots must equal the
                              latest EOD book or the build fails; each closed
                              trip beside SPY's over the same fills,
                              from data/broker/spy-fill-minutes.json)

FEED / RISK and per-date chart notes are curated, not derivable
from the logs — they are written below and dated by ANALYSIS_ASOF, which the
dashboard displays alongside the (separate) latest-log date.

HARD-FAILS on any parse mismatch. Never publishes partial or stale data, and
never a return without SPY's over the same closes, its window and its source
(check_published_figures, HO1/HO2 in docs/RUBRIC.md).
"""

import json
import re
import sys
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from risk_engine.market_calendar import sessions_between  # noqa: E402
from scripts import check_figures, performance  # noqa: E402
from scripts.run_record import MalformedRunRecord, fold  # noqa: E402
from scripts.state_store import STATE_FILE, CorruptState, replay  # noqa: E402

STATE = REPO / STATE_FILE
TRADE_LOG = REPO / "memory" / "TRADE-LOG.md"
WEEKLY_REVIEW = REPO / "memory" / "WEEKLY-REVIEW.md"
BLOTTER = REPO / "memory" / "BLOTTER.json"
SECTORS = REPO / "memory" / "SECTORS.json"
OUT = REPO / "docs" / "dashboard" / "data.js"

# Engineering test fills (research 0006 excludes them from every figure).
# Excluded here by symbol, and the exclusion is printed in the blotter label.
TEST_SYMBOLS = performance.TEST_SYMBOLS

YEAR = 2026
DAY0_DATE = "2026-04-27"  # "Day 0" baseline header carries no calendar date

MONTHS = {
    m: i + 1
    for i, m in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    )
}


class ParseError(RuntimeError):
    pass


def fail(msg):
    raise ParseError(msg)


def parse_header_date(label):
    """'Apr 30' / 'Jul 1' / '2026-06-25' / 'Day 0' -> ISO date string."""
    label = label.strip()
    if label == "Day 0":
        return DAY0_DATE
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", label)
    if m:
        return label
    m = re.fullmatch(r"([A-Z][a-z]{2})\s+(\d{1,2})", label)
    if m:
        mon = MONTHS.get(m.group(1)) or fail(f"unknown month in header: {label!r}")
        return date(YEAR, mon, int(m.group(2))).isoformat()
    fail(f"unparseable snapshot header date: {label!r}")


def parse_money(s):
    m = re.fullmatch(r"[+\-−]?\$([\d,]+(?:\.\d+)?)", s.strip())
    if not m:
        fail(f"unparseable dollar amount: {s!r}")
    v = float(m.group(1).replace(",", ""))
    return -v if s.strip()[0] in "-−" else v


def parse_pct(s):
    m = re.fullmatch(r"[+\-−]?([\d.]+)%", s.strip())
    if not m:
        fail(f"unparseable percent: {s!r}")
    v = float(m.group(1))
    return -v if s.strip()[0] in "-−" else v


def fmt(v, nd):
    return f"{v:.{nd}f}"


def short_date(d):
    """date(2026, 7, 2) -> 'Jul 2'."""
    return d.strftime("%b %d").replace(" 0", " ")


def js_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


# --------------------------------------------------------------------------
# TRADE-LOG.md -> EQ + BOOK
# --------------------------------------------------------------------------

# EQ is a daily-close series: ONLY "EOD Snapshot" headers feed it. Midday
# headers ("Midday Scan", and the one-off "Midday Cut" of Jun 15) are measured
# at a different time of day, so plotting them alongside closes would corrupt
# the curve, the day-P&L bars and max drawdown. Do not widen this alternation
# without giving midday its own series — see the assert in parse_trade_log.
SNAP_HDR = re.compile(r"^#{2,3}\s+(.+?)\s+—\s+(EOD Snapshot)\b(.*)$")
DAY_NO = re.compile(r"\(Day\s+(\d+)\b")
# The routine may bold a value for emphasis ("**Day P&L:** **-$796.54 (-0.74%)**",
# 2026-10-15); the \** runs tolerate that, as the stop column's parser does.
PORTFOLIO = re.compile(
    r"^\*\*Portfolio:\*\*\s+\**(\$[\d,]+(?:\.\d+)?)\**\s+\|\s+"
    r"\*\*Cash:\*\*\s+\**\$[\d,]+(?:\.\d+)?\**\s+\**\(([\d.]+)%\)\**\s+\|\s+"
    r"\*\*Day P&L:\*\*\s+\**([+\-−]?\$[\d,]+(?:\.\d+)?)\**(?:\s+\**\(([+\-−]?[\d.]+)%\)\**)?"
)
POS_HDR = re.compile(
    r"^\|\s*Ticker\s*\|\s*Shares\s*\|\s*Entry\s*\|\s*Close\s*\|\s*Day Chg\s*\|"
    r"\s*Unrealized P&L\s*\|\s*Stop\s*\|"
)


def parse_trade_log(text):
    lines = text.split("\n")
    snaps = []  # {date, kind, v, cash, dp, positions: [...] | None}
    i = 0
    while i < len(lines):
        m = SNAP_HDR.match(lines[i])
        if not m:
            i += 1
            continue
        d = parse_header_date(m.group(1).split("(")[0])
        kind = m.group(2)
        if kind != "EOD Snapshot":
            fail(
                f"EQ is a daily-close series but '{lines[i].strip()}' is a "
                f"{kind}; intraday observations need their own series"
            )
        # phase day number — "Day 0" baseline carries none, every other header must
        if m.group(1).strip() == "Day 0":
            n = 0
        else:
            nm = DAY_NO.search(m.group(3))
            if not nm:
                fail(f"snapshot '{lines[i].strip()}' has no '(Day N' phase counter")
            n = int(nm.group(1))
        # the **Portfolio:** line must follow within a few lines
        pm = None
        for j in range(i + 1, min(i + 4, len(lines))):
            pm = PORTFOLIO.match(lines[j])
            if pm:
                break
        if not pm:
            fail(f"snapshot '{lines[i].strip()}' has no **Portfolio:** line")
        dp = parse_pct(pm.group(4) + "%") if pm.group(4) else 0.0
        snap = {
            "d": d,
            "n": n,
            "kind": kind,
            "v": parse_money(pm.group(1)),
            "cash": float(pm.group(2)),
            "dp": dp,
            "positions": None,
        }
        # positions table (EOD snapshots)
        for j in range(i + 1, min(i + 8, len(lines))):
            if POS_HDR.match(lines[j]):
                rows = []
                k = j + 2  # skip separator row
                while k < len(lines) and lines[k].startswith("|"):
                    cells = [c.strip() for c in lines[k].strip().strip("|").split("|")]
                    if len(cells) != 7:
                        fail(f"positions row has {len(cells)} cells, expected 7: {lines[k]!r}")
                    if cells[0] != "—":
                        rows.append(cells)
                    k += 1
                snap["positions"] = rows
                break
        snaps.append(snap)
        i += 1
    if not snaps:
        fail("no EOD Snapshot headers found in TRADE-LOG.md")
    dates = [s["d"] for s in snaps]
    if dates != sorted(dates):
        fail(f"snapshot dates out of order: {dates}")
    if len(dates) != len(set(dates)):
        fail(f"duplicate snapshot dates: {dates}")
    return snaps


def build_book(snap):
    """Latest EOD snapshot positions table -> BOOK entries."""
    if snap["kind"] != "EOD Snapshot":
        fail(f"latest snapshot ({snap['d']}) is a {snap['kind']}, not an EOD Snapshot")
    if snap["positions"] is None:
        fail(f"latest EOD snapshot ({snap['d']}) has no positions table")
    book = []
    for sym, shares, entry, close, _daychg, unreal, stop in snap["positions"]:
        um = re.fullmatch(r"([+\-−]\$[\d,]+(?:\.\d+)?)\s+\(([+\-−][\d.]+%)\)", unreal.strip())
        if not um:
            fail(f"unparseable Unrealized P&L for {sym}: {unreal!r}")
        sm = re.match(r"\**\$?([\d.]+)", stop.strip())  # the log may bold the level
        if not sm:
            fail(f"unparseable stop for {sym}: {stop!r}")
        stop_s = sm.group(1)
        frac = stop_s.split(".")[1] if "." in stop_s else ""
        if len(frac) > 3:  # display at most 3 decimals; round longer to cents
            stop_s = fmt(float(stop_s), 2)
        q = int(shares)
        close_v = parse_money(close)
        w = round(q * close_v / snap["v"] * 100, 1)
        book.append(
            {
                "s": sym,
                "q": q,
                "in": parse_money(entry),
                "c": close_v,
                "pl": parse_money(um.group(1)),
                "plp": parse_pct(um.group(2)),
                "stop": stop_s,
                "w": w,
                "protection": "trailing"
                if "trail" in stop.lower()
                else "fixed"
                if "fixed" in stop.lower()
                else "unspecified",
            }
        )
    return book


# --------------------------------------------------------------------------
# WEEKLY-REVIEW.md -> WEEKS
# --------------------------------------------------------------------------

WEEK_HDR = re.compile(r"^## Week ending (\d{4})-(\d{2})-(\d{2})\s*$", re.MULTILINE)

# Index levels inside the 'S&P 500 week' row, e.g. "7,483.24 Jul 03 → 7,543.64".
# 5+ leading digit/comma chars keeps this from matching the percent itself.
SPX_LEVEL = re.compile(r"\b([\d,]{5,}\.\d+)\b")

# Known discontinuities in the logged S&P series: each week re-fetched a
# starting level instead of chaining from the prior week's logged close, so the
# series is not continuous. These five are grandfathered and documented in the
# 'Benchmark Data Errata' section of WEEKLY-REVIEW.md. Any NEW break, or a
# grandfathered one that has since been repaired, hard-fails the build.
#   week ending -> (prior week's logged close, this week's logged start)
KNOWN_SPX_CHAIN_BREAKS = {
    "2026-07-24": (7475.69, 7441.68),
    "2026-07-31": (7417.10, 7411.98),
    "2026-08-07": (7437.63, 7489.72),
    "2026-08-21": (7798.99, 7785.76),
    "2026-08-28": (7637.80, 7674.37),
}


def stats_row(block, metric, required=True):
    m = re.search(r"^\|\s*" + re.escape(metric) + r"\s*\|\s*(.+?)\s*\|\s*$", block, re.MULTILINE)
    if not m:
        if not required:
            return None
        fail(f"weekly review block missing stats row {metric!r}")
    return m.group(1)


# From #300 on, a review logs SPY's total return between two broker closes
# (`scripts/performance.py --week`) in a 'SPY week' row, or 'unavailable'; never
# an estimate. Older reviews keep their 'S&P 500 week' index rows, chain-checked.
SPY_WEEK_ROW = "SPY week"
SPX_WEEK_ROW = "S&P 500 week"


def spy_week(block, wk_end):
    """The logged SPY week %, or None where the review marked it unavailable."""
    raw = stats_row(block, SPY_WEEK_ROW)
    rel = stats_row(block, "Bot vs SPY")
    if re.fullmatch(r"unavailable( \(.+\))?", raw):
        if rel != "unavailable":
            fail(f"{wk_end}: SPY week is unavailable but 'Bot vs SPY' is not: {rel!r}")
        return None
    sm = re.match(r"([+\-−]?[\d.]+)% total return \(.+ close → .+ close, \d+ sessions", raw)
    if not sm:
        fail(
            f"{wk_end}: '{SPY_WEEK_ROW}' row is neither a total return with its window "
            f"nor 'unavailable (<reason>)': {raw!r}"
        )
    # the relative row as scripts/performance.py --week --markdown prints it
    if not re.match(r"[+\-−]?[\d.]+ pp: bot [+\-−]?[\d.]+% \(broker equity .+\) vs SPY ", rel):
        fail(f"{wk_end}: 'Bot vs SPY' row is not the performance.py --week row: {rel!r}")
    if "closed round trips in" not in rel:
        fail(f"{wk_end}: 'Bot vs SPY' row does not state the closed trades and sessions: {rel!r}")
    return parse_pct(sm.group(1) + "%")


def parse_weekly_review(text):
    """Parse weekly stats and build a CONTINUOUS benchmark series.

    Each week records the S&P return it observed at the time ('spx', kept
    verbatim as the contemporaneous record). Because those weeks were fetched
    independently, the quoted start level sometimes disagrees with the prior
    week's quoted close. 'spxc' re-derives each week from the chained closes so
    the plotted benchmark is a valid continuous series; weeks whose levels are
    unavailable fall back to the logged figure and are flagged est=True.
    """
    weeks = []
    spy_since = None  # the first week logged against SPY; no index row may follow it
    matches = list(WEEK_HDR.finditer(text))
    if not matches:
        fail("no '## Week ending YYYY-MM-DD' sections in WEEKLY-REVIEW.md")
    prev_close = None
    seen_breaks = {}
    for n, m in enumerate(matches):
        wk_end = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        block = text[m.end() : matches[n + 1].start() if n + 1 < len(matches) else len(text)]
        ret = stats_row(block, "Week return")
        rm = re.search(r"\(([+\-−][\d.]+)%\)", ret)
        if not rm:
            fail(f"no (%) in 'Week return' row: {ret!r}")
        bot = parse_pct(rm.group(1) + "%")
        has_spy = stats_row(block, SPY_WEEK_ROW, required=False) is not None
        has_spx = stats_row(block, SPX_WEEK_ROW, required=False) is not None
        if has_spy == has_spx:
            fail(f"{wk_end}: log exactly one of '{SPY_WEEK_ROW}' and '{SPX_WEEK_ROW}'")
        if has_spy:
            logged = spy_week(block, wk_end)
            spy_since = spy_since or wk_end
            weeks.append(
                {
                    "d": wk_end,
                    "w": f"{m.group(2)}/{m.group(3)}",
                    "bot": bot,
                    "spx": logged,
                    "spxc": logged,
                    "est": False,
                    "bm": "spy",
                }
            )
            continue
        if spy_since:
            fail(
                f"{wk_end}: an '{SPX_WEEK_ROW}' index row after SPY rows began "
                f"({spy_since}); log SPY via scripts/performance.py --week"
            )
        spx_raw = stats_row(block, SPX_WEEK_ROW)
        sm = re.match(r"([+\-−]?[\d.]+)%", spx_raw)
        if not sm:
            fail(f"'S&P 500 week' row does not start with a percent: {spx_raw!r}")
        spx_logged = parse_pct(sm.group(1) + "%")

        levels = [float(v.replace(",", "")) for v in SPX_LEVEL.findall(spx_raw)]
        if levels and len(levels) < 2:
            fail(
                f"'S&P 500 week' row for {wk_end} quotes one index level, "
                f"expected a start AND a close: {spx_raw!r}"
            )
        start, close = (levels[0], levels[1]) if levels else (None, None)

        # the quoted percent must agree with the quoted levels
        if start is not None:
            implied = (close / start - 1) * 100
            if abs(implied - spx_logged) > 0.06:
                fail(
                    f"{wk_end}: levels imply {implied:+.2f}% but row says "
                    f"{spx_logged:+.2f}%: {spx_raw!r}"
                )
            # continuity against the prior week's close
            if prev_close is not None and abs(prev_close - start) > 0.01:
                seen_breaks[wk_end] = (round(prev_close, 2), round(start, 2))

        if prev_close is not None and close is not None:
            spx_chained = (close / prev_close - 1) * 100
            est = False
        else:
            spx_chained = spx_logged  # no levels to chain from — first weeks
            est = True

        weeks.append(
            {
                "d": wk_end,
                "w": f"{m.group(2)}/{m.group(3)}",
                "bot": bot,
                "spx": spx_logged,
                "spxc": spx_chained,
                "est": est,
                "bm": "spx",
            }
        )
        if close is not None:
            prev_close = close

    unknown = {k: v for k, v in seen_breaks.items() if KNOWN_SPX_CHAIN_BREAKS.get(k) != v}
    if unknown:
        fail(
            "NEW S&P chain break(s) — each week must start at the prior week's "
            "logged close. Fix the log, or document and grandfather in "
            f"KNOWN_SPX_CHAIN_BREAKS: {unknown}"
        )
    repaired = set(KNOWN_SPX_CHAIN_BREAKS) - set(seen_breaks)
    if repaired:
        fail(
            f"grandfathered S&P chain break(s) no longer present: {sorted(repaired)} "
            "— remove them from KNOWN_SPX_CHAIN_BREAKS and from the errata section"
        )
    return weeks


# --------------------------------------------------------------------------
# memory/BLOTTER.json -> TRADES
# --------------------------------------------------------------------------
# The daily summary writes `scripts/blotter.py --json` (broker fills, FIFO)
# to memory/BLOTTER.json next to the EOD snapshot. Fills are the record; the
# dashboard orders them for a reader: open lots first (newest entry first),
# then closed round trips, newest exit first.

CHIP_BY_SECTOR = {
    "Information Technology": "tech",
    "Communication Services": "tech",
    "Energy": "enrg",
}
SHORT_SECTOR = {
    "Information Technology": "TECH",
    "Communication Services": "COMMS",
    "Energy": "ENERGY",
    "Consumer Staples": "STAPLES",
    "Consumer Discretionary": "DISCRETIONARY",
    "Materials": "MATERIALS",
    "Industrials": "INDUSTRIALS",
    "Financials": "FINANCIALS",
}


def read_blotter():
    if not BLOTTER.exists():
        fail(
            f"{BLOTTER.relative_to(REPO)} missing: run scripts/blotter.py --json > memory/BLOTTER.json"
        )
    try:
        data = json.loads(BLOTTER.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"BLOTTER.json is not valid JSON: {exc}")
    for key in ("round_trips", "open_lots"):
        if not isinstance(data.get(key), list):
            fail(f"BLOTTER.json lacks a '{key}' list")
    return data


def sector_chip(symbol, sectors):
    sector = sectors.get(symbol)
    if not sector:
        fail(f"{symbol} traded but missing from memory/SECTORS.json")
    short = SHORT_SECTOR.get(sector, sector.upper())
    if symbol.startswith("XL"):
        return "etf", f"{short} ETF"
    return CHIP_BY_SECTOR.get(sector, "oth"), short


def signed_money(v):
    v = float(v)
    return f"{'+' if v >= 0 else '−'}{abs(v):,.2f}"


def session_on(ts):
    """The NYSE session of a fill: its New York date."""
    return datetime.fromisoformat(ts).astimezone(performance.EASTERN).date()


def trips_vs_spy(records, through):
    """{(symbol, exit session, P&L): performance.SpyTrip} for every round trip
    the broker fills close through `through`, each beside SPY over the same
    fills. The P&L is in the key so two trips in one symbol that exit the same
    session (a same-day re-entry) still join; two identical to the cent cannot."""
    try:
        trips = performance.closed_with_spy(records, through)
    except performance.RecordError as exc:
        fail(f"broker records (data/broker/): {exc}")
    out = {}
    for t in trips:
        key = (t.symbol, performance.session_of(t.exited), t.pnl)
        if key in out:
            fail(
                f"two {t.symbol} round trips exit on {key[1]} for {t.pnl}; "
                "the blotter join cannot tell them apart"
            )
        out[key] = t
    return out


def trade_vs_spy(by_exit, through, r):
    """A BLOTTER.json round trip's SPY over the same fills (performance.with_spy):
    SPY's 1-minute VWAP at its entry fills to that at its exit fills, so the
    82-second WMT trip gets SPY over its two fill minutes. None when it exited past the
    broker records (`through`): its P&L then waits for the next fetch (HO2)."""
    exited_on = session_on(r["exited"])
    if exited_on > through:
        return None
    t = by_exit.get((r["symbol"], exited_on, Decimal(r["pnl"])))
    if t is None:
        fail(
            f"BLOTTER.json round trip {r['symbol']} exited {exited_on} for {r['pnl']} is not a "
            "round trip of the broker fills in data/broker/: refresh the blotter or the records"
        )
    spy = _q(t.spy_return * 100, "0.01")
    # WMT's −0.003% rounds to −0.00; print it as 0.00 everywhere, not −0.00 here
    # and +0.00 there.
    return {"spy": abs(spy) if spy == 0 else spy, "hold": performance.fill_window(t)}


def build_trades(blotter, book, log_asof, records, through):
    """BLOTTER.json -> TRADES rows, open lots first, then newest exit first.
    A closed trade's P&L carries SPY over the same fills (trade_vs_spy); one
    that exited past the broker records is published without P&L, pending."""
    sectors = json.loads(SECTORS.read_text(encoding="utf-8"))
    asof = date.fromisoformat(log_asof)
    opens = [o for o in blotter["open_lots"] if o["symbol"] not in TEST_SYMBOLS]
    closed = [r for r in blotter["round_trips"] if r["symbol"] not in TEST_SYMBOLS]

    lots = sorted(o["symbol"] for o in opens)
    held = sorted(b["s"] for b in book)
    if lots != held:
        fail(
            f"BLOTTER.json open lots {lots} do not match the latest EOD book {held}: "
            "refresh the blotter with the EOD snapshot"
        )

    by_exit = trips_vs_spy(records, through)
    rows = []
    for o in sorted(opens, key=lambda o: o["entered"], reverse=True):
        entered = date.fromisoformat(o["entered"][:10])
        chip, label = sector_chip(o["symbol"], sectors)
        rows.append(
            {
                "d": entered.isoformat(),
                "s": o["symbol"],
                "sec": chip,
                "lbl": label,
                "q": int(o["qty"]),
                "in": f"{float(o['avg_in']):.2f}",
                "out": None,
                "days": (asof - entered).days,
                "pl": None,
                "plp": None,
                "spy": None,
                "hold": None,
                "pending": 0,
                "open": 1,
            }
        )
    for r in sorted(closed, key=lambda r: (r["exited"], r["entered"]), reverse=True):
        entered = date.fromisoformat(r["entered"][:10])
        exited = date.fromisoformat(r["exited"][:10])
        chip, label = sector_chip(r["symbol"], sectors)
        pnl = float(r["pnl"])
        vs = trade_vs_spy(by_exit, through, r)
        rows.append(
            {
                "d": entered.isoformat(),
                "s": r["symbol"],
                "sec": chip,
                "lbl": label,
                "q": int(r["qty"]),
                "in": f"{float(r['avg_in']):.2f}",
                "out": f"{exited.isoformat()} · {float(r['avg_out']):.2f}",
                "days": (exited - entered).days,
                "pl": None if vs is None else {"v": signed_money(pnl), "up": 1 if pnl >= 0 else 0},
                "plp": None if vs is None else signed_money(r["pnl_pct"]),
                "spy": None if vs is None else signed_money(vs["spy"]),
                "hold": None if vs is None else vs["hold"],
                "pending": 1 if vs is None else 0,
                "open": 0,
            }
        )
    return rows


# --------------------------------------------------------------------------
# state/events.jsonl -> RUNS
# --------------------------------------------------------------------------

RECENT_RUNS = 12


def parse_state(text):
    try:
        return replay(text)
    except CorruptState as exc:
        fail(str(exc))


def read_state():
    """Events on the checked-out main. The file is created by the first run
    record; until then there are none."""
    return parse_state(STATE.read_text(encoding="utf-8") if STATE.exists() else "")


def summarize_runs(events, log_asof):
    """Run records started before `log_asof` (UTC dates), newest first.

    The cutoff is what keeps the golden check honest: data.js is regenerated
    only when memory/** changes, while the monitor appends run records every
    30 minutes with a token that triggers no workflow. Every line dated before
    the latest EOD log was already on main when that log's rebuild ran.
    Every record is validated, not only the shown ones: one malformed line
    anywhere hard-fails the build."""
    try:
        fold(events)
        shown = fold([e for e in events if e.get("kind") == "run" and e["at"][:10] < log_asof])
    except MalformedRunRecord as exc:
        fail(str(exc))
    recent = []
    for run in sorted(shown, key=lambda r: r.started_at, reverse=True)[:RECENT_RUNS]:
        s = run.start
        recent.append(
            {
                "run": run.run,
                "r": run.routine,
                "t": run.trigger,
                "s": run.started_at,
                "e": run.ended_at,
                "o": run.outcome or "unfinished",
                "sha": s["code_sha"][:7],
                "dirty": s["code_dirty"],
                "rb": s["rulebook_version"] + ("" if s["rulebook_pinned"] else " UNPINNED"),
                "m": s["model_id"] or s["model_source"],
                "n": {
                    "a": len(run.actions),
                    "r": len(run.refusals),
                    "i": len(run.incidents),
                    "in": len(run.intents),
                },
            }
        )
    outcomes = {}
    for run in shown:
        key = run.outcome or "unfinished"
        outcomes[key] = outcomes.get(key, 0) + 1
    return {
        "since": min((r.started_at[:10] for r in shown), default=None),
        "through": (date.fromisoformat(log_asof) - timedelta(days=1)).isoformat(),
        "total": len(shown),
        "unfinished": sum(r.ended_at is None for r in shown),
        "outcomes": dict(sorted(outcomes.items())),
        "recent": recent,
    }


# --------------------------------------------------------------------------
# Curated content — dated by ANALYSIS_ASOF below, NOT by the latest log.
#
# These two dates drift apart on purpose: the logs regenerate nightly, the
# editorial does not. The dashboard surfaces both so a stale narrative can
# never sit behind a "LIVE" badge. When you revise the prose below, bump
# ANALYSIS_ASOF in the same commit.
ANALYSIS_ASOF = "2026-12-08"

#
# FEED / RISK and the per-date chart notes are editorial: they
# cannot be derived from the logs, so they are written by hand and dated
# (except a WEEK_VS_SPY note, which the builder writes from broker records).
# Figures that DO move with the logs (deployment %, phase day, the blotter)
# are generated above — never bake a live number in here.
# --------------------------------------------------------------------------

# Chart-point annotations by date; dates without an entry get note:"".
# WEEK_VS_SPY: the review week closing that session, bot vs SPY from broker
# records with its window and sample size (generated, never typed). Typed
# notes carry no P&L figure: a trade's realized P&L is in the blotter, dated
# entry to exit from broker fills (check_published_figures enforces this).
WEEK_VS_SPY = object()
EQ_NOTES = {
    "2026-04-27": "Day 0 baseline",
    "2026-04-30": "AMD leads the book, up on cost",
    "2026-05-27": "MU up on cost · XOM round trip closed (blotter)",
    "2026-06-04": "MU and AVGO sold — 36% deployed",
    "2026-06-09": "MSFT & NVDA stops fired — full reset",
    "2026-06-10": "Redeployed into XOM",
    "2026-06-12": "First weekly review written",
    "2026-06-17": "100% cash — FOMC hold",
    "2026-06-18": "100% cash",
    "2026-06-22": "/conviction run: DELL ✓ GNRC ✓ MU refused",
    "2026-06-23": "100% cash",
    "2026-06-24": "100% cash — 6th straight idle session",
    "2026-06-25": "Idle streak broken: GOOGL + XLF bought",
    "2026-06-29": "XLF→XLI/XLB sector rotation",
    "2026-06-30": "XLP added — INSIDE 75–85% band for the first time",
    "2026-07-02": WEEK_VS_SPY,  # week ending Jul 3, a market holiday
    "2026-07-06": "Post-reset high",
    "2026-07-15": "GOOGL at its intraweek high",
    "2026-07-22": "GOOGL 0.7% above its stop into Q2 print",
    "2026-07-23": "GOOGL gapped through its stop (round trip in the blotter)",
    "2026-07-24": "Weekly review: source a single-name engine",
    "2026-07-27": "All 3 positions green on cost",
    "2026-08-04": "Still all 3 green on cost",
    "2026-08-07": "Rule 12 written: deployment backstop after 3 idle sessions",
    "2026-08-10": "Rule 12 fires: XLK bought — 60.4% → 80.2%, back in band",
    "2026-09-14": "XLI stop fires after 77 days (blotter)",
    "2026-09-17": "XLE bought — energy sleeve opened",
    "2026-09-28": "MPC bought — first single name since GOOGL (rule 14)",
    "2026-09-30": "XLB stop fires after 93 days (blotter)",
    "2026-10-02": "PSX bought — second refiner",
    "2026-10-13": "STRATEGY_VERSION unset: market-open halts at the version gate",
}

STATIC_TAIL = """\
// Commentary as of __ANALYSIS_ASOF__; not a live safety certification.
// Decision tape: curated highlights, newest first.
const FEED = [
{d:"12/08", b:"sys",  x:"<b>No return without SPY's beside it</b>: the EOD routine refreshes the broker records, a session after them shows its equity only, and the figures each weekly review logged are no longer republished here (they stay in memory/WEEKLY-REVIEW.md with dated corrections)."},
{d:"12/07", b:"sys",  x:"Benchmark now <b>SPY total return between the same broker closes</b> (data/broker/, scripts/performance.py) for every phase, week and day figure, replacing the logged S&amp;P index; each comparison prints the closed trades and sessions behind it."},
{d:"10/13", b:"sys",  x:"<b>STRATEGY_VERSION unset in the cloud routine environment</b>: market-open and midday stop at the version gate (exit 5) before any broker call — owner configuration, not code. The protection monitor (Actions variable set) keeps covering the book."},
{d:"10/13", b:"sys",  x:"v1 frozen at tag <b>v1-baseline</b>: coordinator lease + intent recovery (ADR 0010) and per-run records (ADR 0012) now wrap every mutation."},
{d:"10/02", b:"trade",x:"PSX 57 @ $264.20 — second refiner. <b>validate_order exit 0</b>, bracket entry, protective leg converted to a 10% trail."},
{d:"09/30", b:"cut",  x:"XLB fixed stop fires at $48.77 after 93 days (realized P&amp;L in the blotter). Book is now energy-led."},
{d:"09/28", b:"trade",x:"MPC 13 @ $396.33 — <b>first single name since GOOGL</b>, under rule 14's composition mandate."},
{d:"09/19", b:"sys",  x:"Research 0006: full fill history pulled read-only and <b>reconciled to equity to the cent</b>. __RESEARCH_0006_RESULT__; the ETF segment is the drag."},
{d:"09/17", b:"trade",x:"XLE 311 @ $63.92 — energy sleeve opened."},
{d:"09/14", b:"cut",  x:"XLI trailing stop fires at $168.58 after 77 days (realized P&amp;L in the blotter)."},
{d:"08/11", b:"sys",  x:"Benchmark audit: the logged S&amp;P series <b>broke chain 3×</b> (weeks 07/24, 07/31, 08/07). Superseded 12/07: the charts now use SPY between broker closes, and the logged index figures are no longer published here."},
{d:"08/10", b:"trade",x:"<b>Rule 12 fires on its own deadline</b> — XLK 112 @ $187.85. Deployment 60.4% → 80.2%, back in band after 12 sessions out; first tech exposure since the GOOGL stop."},
{d:"08/07", b:"sys",  x:"Weekly review writes <b>Rule 12 into the strategy itself</b>: below-band for 3 sessions ⇒ next market-open MUST add. Verbatim: <i>'patience was masking non-compliance.'</i>"},
{d:"07/28", b:"hold", x:"FOMC Jul 28–31: <b>no new risk into the decision</b>. Redeploy deferred again."},
{d:"07/24", b:"sys",  x:"Weekly review: <b>all-ETF book has no independent engine</b> — sourcing a single-name is 'the book's missing half'."},
{d:"07/23", b:"cut",  x:"GOOGL gaps through its stop post-Q2 (capex fear; realized P&amp;L in the blotter). Pre-market call: no re-entry into the fear. Held."},
{d:"06/30", b:"trade",x:"XLP added — <b>deployment inside the 75–85% band for the first time</b> (79.4%)."},
{d:"06/29", b:"trade",x:"Rotation: XLF out (worst sector YTD), XLI + XLB in."},
{d:"06/25", b:"trade",x:"Idle streak broken after 6 cash sessions: GOOGL + XLF."},
{d:"06/22", b:"sys",  x:"/conviction from 100% cash: 24 sources. DELL ✓ GNRC ✓ — <b>MU refused</b> (parabolic run into a binary print, consensus target below spot)."},
{d:"06/15", b:"cut",  x:"<b>XOM thesis-break cut</b> before the 7% loss rule — US-Iran deal killed the oil premium."},
{d:"06/09", b:"cut",  x:"MSFT & NVDA trailing stops fire. Full reset to cash."},
{d:"04/30", b:"hold", x:"XOM idea 6/10 — <b>below the 8/10 bar. DO NOT BUY.</b>"}
];

const RULES = __RULES_JSON__;

const RISK = [
{t:"Evidence", v:"Fills reconciled to equity to the cent at 2026-09-18 (research 0006); blotter rebuilt from broker fills each EOD", c:"up"},
{t:"Execution", v:"Every mutation under the coordinator lease with intent recovery (ADR 0010) since 2026-10-13", c:"up"},
{t:"Benchmark", v:"SPY total return (adjusted SIP closes, data/broker/) between the same closes as every bot figure; the figures the reviews logged stay in memory/WEEKLY-REVIEW.md, not republished", c:"up"}
];
"""


# --------------------------------------------------------------------------
# Emit data.js
# --------------------------------------------------------------------------


def js_opt(v, nd=2):
    """A Decimal to `nd` places, an int or ISO date string as is, or JS null
    where the records have no figure."""
    if v is None:
        return "null"
    if isinstance(v, str):
        return js_str(v)
    return str(v) if isinstance(v, int) else fmt(v, nd)


def js_obj(d):
    """A flat JS object literal; values are already JS source."""
    return "{" + ", ".join(f"{k}:{v}" for k, v in d.items()) + "}"


# Closed trades below which no outperformance figure is evidence of edge
# (docs/RUBRIC.md HO7). Printed beside every figure the dashboard compares.
EDGE_SAMPLE = 30


def phase_summary(records, latest):
    """PERF: the KPI figures for the broker-recorded window, each beside SPY's
    over the same closes. scripts/performance.py computes them; the dashboard
    only formats them, so the KPIs cannot drift from the README's table."""
    start = performance.PHASE_START
    sessions = [d for d in sorted(records.equity) if start <= d <= latest.end]
    peak_on = max(sessions, key=lambda d: (records.equity[d], -d.toordinal()))
    to_peak = None if peak_on == start else performance.compute(records, peak_on)

    def pc(fraction):
        return _q(fraction * 100, "0.01")

    dd, sdd = latest.drawdown, latest.spy_drawdown
    return {
        "start": js_str(start.isoformat()),
        "end": js_str(latest.end.isoformat()),
        "bot": fmt(pc(latest.bot_return), 2),
        "spy": fmt(pc(latest.spy_return), 2),
        "dd": fmt(pc(dd.pct), 2),
        "ddPk": js_str(dd.peak_on.isoformat()),
        "ddTr": js_str(dd.trough_on.isoformat()),
        "spyDd": fmt(pc(sdd.pct), 2),
        "spyDdPk": js_str(sdd.peak_on.isoformat()),
        "spyDdTr": js_str(sdd.trough_on.isoformat()),
        "peakOn": js_str(peak_on.isoformat()),
        "peak": fmt(_q(records.equity[peak_on], "0.01"), 2),
        "peakRet": "0" if to_peak is None else fmt(pc(to_peak.bot_return), 2),
        "peakSpy": "0" if to_peak is None else fmt(pc(to_peak.spy_return), 2),
        "peakTrips": "0" if to_peak is None else str(to_peak.closed_round_trips),
        "peakSes": "0" if to_peak is None else str(to_peak.sessions),
        "trips": str(latest.closed_round_trips),
        "sessions": str(latest.sessions),
        "edgeN": str(EDGE_SAMPLE),
    }


# Per-week fields from broker records: the review window's start and end
# sessions, bot and SPY return %, relative pp, sessions in the window, closed
# round trips and sessions to date, and the Performance they came from (not emitted).
BROKER_WEEK_KEYS = ("start", "end", "bb", "spy", "rel", "ses", "trips", "tses", "perf")


def broker_weeks(weeks, records, latest):
    """Each review's bot and SPY return over its review window
    (performance.review_window: the close before the previous review date to
    the close before this one), the same figures `performance.py --week` logs.
    `bb`/`spy` are null for a window past the broker records; the logged
    figures stay beside them as the contemporaneous record."""
    out = []
    for w in weeks:
        day = date.fromisoformat(w["d"])
        start, end = performance.review_window(day)
        if end > latest.end:
            out.append({**w, **dict.fromkeys(BROKER_WEEK_KEYS)})
            continue
        try:
            rw = performance.review_week(records, day)
        except performance.RecordError as exc:
            fail(f"week ending {w['d']}: {exc}")
        week, to_date = rw.week, rw.to_date
        out.append(
            {
                **w,
                "start": start.isoformat(),
                "end": end.isoformat(),
                "bb": _q(week.bot_return * 100, "0.01"),
                "spy": _q(week.spy_return * 100, "0.01"),
                # relative from the unrounded returns, as scripts/performance.py prints it
                "rel": _q((week.bot_return - week.spy_return) * 100, "0.01"),
                "ses": week.sessions,
                "trips": to_date.closed_round_trips,
                "tses": to_date.sessions,
                "perf": week,
            }
        )
    return out


def week_note(week):
    """The equity-chart note for a review week, generated from broker records."""
    p = week["perf"]
    if p is None:
        fail(f"week ending {week['d']} has no broker figures for its chart note")

    review = date.fromisoformat(week["d"])
    return (
        f"Review {short_date(review)}, broker records (data/broker/) {short_date(p.start)} close → "
        f"{short_date(p.end)} "
        f"close: bot {performance.pct(p.bot_return)} vs SPY {performance.pct(p.spy_return)} "
        f"over {p.sessions} sessions; "
        f"{week['trips']} closed trades in {week['tses']} sessions by then "
        f"(under {EDGE_SAMPLE}): no edge claim"
    )


def js_num(v, nd):
    if nd == 2 and v == int(v) and abs(v) < 1 and v == 0:
        return "0"
    return fmt(v, nd)


def load_broker_records():
    try:
        return performance.load_records()
    except performance.RecordError as exc:
        fail(f"broker records (data/broker/): {exc}")


def research_0006_result(perf):
    """The 09/19 feed line's figures, computed from the committed broker records
    (scripts/performance.py) for research 0006's window, never typed."""
    if perf.end != performance.RESEARCH_0006_END:
        fail(f"research 0006 figures must end {performance.RESEARCH_0006_END}, got {perf.end}")
    return (
        f"Bot {performance.pct(perf.bot_return)} vs SPY {performance.pct(perf.spy_return)}, "
        f"{short_date(perf.start)} close → {short_date(perf.end)} close, broker records "
        "(data/broker/, scripts/performance.py)"
    )


def _q(v, places):
    return v.quantize(Decimal(places), rounding=ROUND_HALF_UP)


def build_equity(snaps, records):
    """EQ rows. Broker sessions first: equity as the broker recorded it, cash %
    rebuilt from the activities, day P&L and SPY's between the same broker
    closes. Then the log's EOD snapshots dated after the records, tagged src
    "log": equity and cash only, no return. `n` counts NYSE sessions since the
    phase-start close for both, so the two never disagree."""
    try:
        latest = performance.compute(records)  # proves every session through `end` is recorded
    except performance.RecordError as exc:
        fail(f"broker records (data/broker/): {exc}")
    start = performance.PHASE_START
    sessions = [d for d in sorted(records.equity) if start <= d <= latest.end]
    cash = performance.cash_by_session(records.fills, records.flows, sessions)
    spy = records.spy
    rows, prev, prev_d = [], None, None
    for d in sessions:
        v = records.equity[d]
        rows.append(
            {
                "d": d.isoformat(),
                "n": sessions_between(start, d),
                "v": _q(v, "0.01"),
                "cash": _q(cash[d] / v * 100, "0.1"),
                "dp": Decimal(0) if prev is None else _q((v / prev - 1) * 100, "0.01"),
                "src": "broker",
                # SPY total return (adjusted SIP closes) over the same closes
                "spy": Decimal(0)
                if prev_d is None
                else _q((spy[d] / spy[prev_d] - 1) * 100, "0.01"),
                "spyc": _q((spy[d] / spy[start] - 1) * 100, "0.01"),
            }
        )
        prev, prev_d = v, d
    for s in snaps:
        if s["d"] > latest.end.isoformat():
            rows.append(
                {
                    "d": s["d"],
                    "n": sessions_between(start, date.fromisoformat(s["d"])),
                    "v": s["v"],
                    "cash": s["cash"],
                    # No return: SPY has no close here until the next fetch,
                    # and a return is never published without SPY's (HO2).
                    "dp": None,
                    "src": "log",
                    "spy": None,
                    "spyc": None,
                }
            )
    return rows, latest


def lot_vs_spy(records, symbol, close_on):
    """SPY over an open position's hold: its entry fills (1-minute VWAP) to the
    `close_on` close, the same window as the snapshot's unrealized P&L."""
    try:
        ret, lot = performance.open_lot_vs_spy(records, symbol, close_on)
    except performance.RecordError as exc:
        fail(f"broker records (data/broker/): {exc}")
    return {
        "spy": _q(ret * 100, "0.01"),
        "hold": f"{performance.utc_minute(lot.entered)} UTC → {close_on.isoformat()}",
    }


def book_vs_spy(book, snaps, blotter, records, through):
    """Each open position's unrealized P&L beside SPY over the same hold: its
    entry fills (broker fills, SPY at their 1-minute VWAP) to the close of the
    latest EOD snapshot the broker records reach. The EOD fetch ends one session back,
    so that is usually the session before the book's; a position the latest
    book holds that snapshot didn't (or held at another size or cost) publishes
    no P&L until the next fetch. Position, close, stop and weight stay current."""
    entered = {o["symbol"]: o["entered"] for o in blotter["open_lots"]}
    asof = next(
        (
            s
            for s in reversed(snaps)
            if s["kind"] == "EOD Snapshot"
            and s["positions"] is not None
            and date.fromisoformat(s["d"]) in records.spy
            and date.fromisoformat(s["d"]) <= through
        ),
        None,
    )
    then = {p["s"]: p for p in build_book(asof)} if asof else {}
    out = []
    for pos in book:
        if pos["s"] not in entered:
            fail(f"{pos['s']} is in the EOD book but has no open lot in BLOTTER.json")
        held = then.get(pos["s"])
        same_lot = held is not None and (held["q"], held["in"]) == (pos["q"], pos["in"])
        vs = lot_vs_spy(records, pos["s"], date.fromisoformat(asof["d"])) if same_lot else None
        out.append(
            {
                **pos,
                "pl": None if vs is None else held["pl"],
                "plp": None if vs is None else held["plp"],
                "spy": None if vs is None else vs["spy"],
                "hold": None if vs is None else vs["hold"],
            }
        )
    return out


# --------------------------------------------------------------------------
# Every published return has SPY's over the same closes, a window and a source
# (docs/RUBRIC.md HO1, HO2). Checked on the emitted text, so the committed
# data.js can be checked the same way (tests/test_build_dashboard_data.py).
# --------------------------------------------------------------------------

_NUM = r"-?\d+(?:\.\d+)?"
_OPT = rf"(?:{_NUM}|null)"
EQ_ROW = re.compile(
    rf'\{{d:"\d{{4}}-\d\d-\d\d",n:\d+,v:{_NUM},cash:{_NUM},dp:(?P<dp>{_OPT}),'
    rf'src:"(?P<src>broker|log)",spy:(?P<spy>{_OPT}),spyc:(?P<spyc>{_OPT}),note:"(?:[^"\\]|\\.)*"\}}'
)
WEEK_ROW = re.compile(
    rf'\{{w:"\d\d/\d\d", start:(?P<start>"[\d-]+"|null), end:(?P<end>"[\d-]+"|null), '
    rf"bb:(?P<bb>{_OPT}), spy:(?P<spy>{_OPT}), trips:(?P<trips>{_OPT}), rel:(?P<rel>{_OPT}), "
    rf"ses:(?P<ses>{_OPT}), tses:(?P<tses>{_OPT})\}}"
)
PERF_KEYS = ("start", "end", "bot", "spy", "dd", "spyDd", "peakRet", "peakSpy", "trips", "sessions")
# A signed percent or dollar figure in prose: "+1.93%", "−$947.79", "-5.6%".
SIGNED_FIGURE = re.compile(r"(?<![\w.])(?:[+\-−]|&minus;|&#8722;)\$?\d")
# Free text in data.js: chart notes, the decision tape, the risk panel.
PROSE = re.compile(r'\b(?:note|x|v):"((?:[^"\\]|\\.)*)"')
# What a prose figure must carry: SPY, a window from one close to another, the source.
PROSE_FIGURE_NEEDS = ("SPY", " close → ", "broker records")
BOOK_ROW = re.compile(
    rf'\{{s:"[A-Z.]+", q:\d+, in:{_NUM}, c:{_NUM}, pl:(?P<pl>{_OPT}), plp:(?P<plp>{_OPT}), '
    rf'spy:(?P<spy>{_OPT}), hold:(?P<hold>null|"\d{{4}}-\d\d-\d\d \d\d:\d\d UTC → \d{{4}}-\d\d-\d\d"), '
    rf'stop:{_NUM}, protection:"[^"]*", w:{_NUM}\}}'
)
TRADE_FIGURES = ("pl", "plp", "spy", "hold")
# A closed trade's window: first entry fill to last exit fill (SPY over the same fills).
HOLD = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d UTC → \d{4}-\d\d-\d\d \d\d:\d\d UTC")


def _block(out, name):
    m = re.search(rf"^const {name} = \[(?: //[^\n]*)?\n(.*?)\n\];$", out, re.M | re.S)
    if not m:
        fail(f"data.js has no {name} array")
    return m.group(1).split(",\n")


def check_published_figures(out):
    """Hard-fail unless every return in `out` (data.js source) sits beside SPY's
    over the same closes, with its window and source.

    EQ: a day return (dp) only with SPY's over the same day (spy) and since the
    phase start (spyc), and only for broker sessions; a log point carries none.
    WEEKS: only the review window's broker figures, all or none, each with the
    window's closes and the sample behind it; no other field. PERF: the window,
    SPY's return and drawdown, the sample. Prose: hand-written text holds no
    signed figure; a generated one names SPY, the window's close and the source.
    BOOK and TRADES: a position's or trade's P&L only with SPY's over the same
    hold and the hold's closes; a closed trade without them is marked pending.
    """
    for row in _block(out, "EQ"):
        m = EQ_ROW.fullmatch(row)
        if not m:
            fail(f"EQ row is not the published shape: {row[:120]}")
        returns = [m[k] != "null" for k in ("dp", "spy", "spyc")]
        if m["src"] == "broker" and not all(returns):
            fail(f"EQ broker row lacks a return or SPY's over the same closes: {row[:120]}")
        if m["src"] == "log" and any(returns):
            fail(f"EQ log row publishes a return with no SPY close behind it: {row[:120]}")
    for row in _block(out, "WEEKS"):
        m = WEEK_ROW.fullmatch(row)
        if not m:
            fail(f"WEEKS row is not the published shape (broker figures only): {row[:120]}")
        figures = [m[k] != "null" for k in ("bb", "spy", "rel")]
        context = [m[k] != "null" for k in ("start", "end", "ses", "trips", "tses")]
        if any(figures) and not (all(figures) and all(context)):
            fail(f"WEEKS row has a figure without SPY's, its window or its sample: {row}")
        if not any(figures) and any(context):
            fail(f"WEEKS row has a window but no figures: {row}")
    for row in _block(out, "BOOK"):
        m = BOOK_ROW.fullmatch(row.strip())
        if not m:
            fail(f"BOOK row is not the published shape: {row[:120]}")
        if len({m[k] == "null" for k in TRADE_FIGURES}) != 1:
            fail(f"BOOK row has unrealized P&L without SPY's over the same hold: {row[:160]}")
    for row in _block(out, "TRADES"):
        trade = json.loads(row)
        shown = [trade.get(k) is not None for k in TRADE_FIGURES]
        if any(shown) and not (all(shown) and HOLD.fullmatch(trade["hold"])):
            fail(f"TRADES row has P&L without SPY's over the same hold: {row[:160]}")
        if trade["open"] and any(shown):
            fail(f"TRADES open lot publishes a realized figure: {row[:160]}")
        if not trade["open"] and trade.get("pending") != (0 if all(shown) else 1):
            fail(f"TRADES closed row without P&L must be pending, and only then: {row[:160]}")
    perf = re.search(r"^const PERF = \{(.*)\};$", out, re.M)
    if not perf:
        fail("data.js has no PERF object")
    missing = [
        k for k in PERF_KEYS if not re.search(rf'(?:^|, ){k}:(?!null)"?[\w.-]', perf.group(1))
    ]
    if missing:
        fail(f"PERF lacks {missing}: no phase figure without its window, SPY and sample")
    for text in PROSE.findall(out):
        if SIGNED_FIGURE.search(text) and not all(n in text for n in PROSE_FIGURE_NEEDS):
            fail(
                "a figure in the dashboard prose has no SPY, window or source; generate it "
                f"from data/broker/ or drop it (the blotter carries trade P&L): {text[:160]}"
            )
    # The repo's figure scanner reads data.js as a grader does, one line at a
    # time: what it would flag is never written (docs/RUBRIC.md HO1, HO2).
    flagged = check_figures.findings(check_figures.scan_text("docs/dashboard/data.js", out))
    if flagged:
        fail(
            "data.js would carry a figure without its window, source or same-period SPY "
            f"(scripts/check_figures.py): line {flagged[0].line}: {flagged[0].text} "
            f"lacks {', '.join(flagged[0].missing)}"
        )


def emit(snaps, weeks, events, blotter=None, records=None):
    book = build_book(snaps[-1])
    runs = summarize_runs(events, snaps[-1]["d"])
    records = records if records is not None else load_broker_records()
    equity, latest = build_equity(snaps, records)
    blotter = blotter if blotter is not None else read_blotter()
    trades = build_trades(blotter, book, snaps[-1]["d"], records, latest.end)
    book = book_vs_spy(book, snaps, blotter, records, latest.end)
    try:
        perf_0006 = performance.compute(records, performance.RESEARCH_0006_END)
    except performance.RecordError as exc:
        fail(f"broker records (data/broker/): {exc}")

    # a note keyed to a date with no EQ point is a silent typo —
    # it would never render, so refuse to publish rather than drop it quietly
    orphans = sorted(set(EQ_NOTES) - {r["d"] for r in equity})
    if orphans:
        fail(f"EQ_NOTES entries match no EQ point date: {orphans}")

    weeks = broker_weeks(weeks, records, latest)
    by_end = {w["end"]: w for w in weeks if w["end"]}
    eq_rows = []
    for r in equity:
        dp = "null" if r["dp"] is None else "0" if r["dp"] == 0 else fmt(r["dp"], 2)
        note = EQ_NOTES.get(r["d"], "")
        if note == WEEK_VS_SPY:
            if r["d"] not in by_end:
                fail(f"EQ_NOTES {r['d']}: no review week closes on that session")
            note = week_note(by_end[r["d"]])
        eq_rows.append(
            f"{{d:{js_str(r['d'])},n:{r['n']},v:{fmt(r['v'], 2)},"
            f"cash:{fmt(r['cash'], 1)},dp:{dp},src:{js_str(r['src'])},"
            f"spy:{js_opt(r['spy'])},spyc:{js_opt(r['spyc'])},note:{js_str(note)}}}"
        )

    # Broker figures only. The figures each review logged (its own week return,
    # the S&P index or SPY row) stay in memory/WEEKLY-REVIEW.md: their windows
    # differ from the review window and the index rows name no source (HO1).
    week_rows = [
        f"{{w:{js_str(w['w'])}, start:{js_opt(w['start'])}, end:{js_opt(w['end'])}, "
        f"bb:{js_opt(w['bb'])}, spy:{js_opt(w['spy'])}, trips:{js_opt(w['trips'])}, "
        f"rel:{js_opt(w['rel'])}, ses:{js_opt(w['ses'])}, tses:{js_opt(w['tses'])}}}"
        for w in weeks
    ]

    book_label = short_date(date.fromisoformat(snaps[-1]["d"]))
    book_rows = [
        f"{{s:{js_str(b['s'])}, q:{b['q']}, in:{fmt(b['in'], 2)}, c:{fmt(b['c'], 2)}, "
        f"pl:{js_opt(b['pl'])}, plp:{js_opt(b['plp'])}, spy:{js_opt(b['spy'])}, "
        f"hold:{js_opt(b['hold'])}, stop:{b['stop']}, protection:{js_str(b['protection'])}, "
        f"w:{fmt(b['w'], 1)}}}"
        for b in book
    ]

    # Current rule observations are generated from the latest log, never
    # extrapolated from an old editorial audit. No claim of broker verification.
    trailing = sum(b["protection"] == "trailing" for b in book)
    fixed = sum(b["protection"] == "fixed" for b in book)
    deployed = 100 - snaps[-1]["cash"]
    rules = [
        {
            "ok": "?",
            "c": "warn",
            "t": "Logged protection",
            "v": f"{trailing} trailing / {fixed} fixed; broker status unverified",
        },
        {
            "ok": "?",
            "c": "warn",
            "t": "Historical rule compliance",
            "v": "not independently verified",
        },
        {
            "ok": "✓" if 75 <= deployed <= 85 else "!",
            "c": "up" if 75 <= deployed <= 85 else "warn",
            "t": "Logged deployment",
            "v": f"{deployed:.1f}% as of {snaps[-1]['d']}",
        },
    ]
    static_tail = STATIC_TAIL.replace("__RULES_JSON__", json.dumps(rules, ensure_ascii=False))
    static_tail = static_tail.replace("__ANALYSIS_ASOF__", ANALYSIS_ASOF)
    static_tail = static_tail.replace("__RESEARCH_0006_RESULT__", research_0006_result(perf_0006))

    out = (
        f"// ============ DATA — origin/main, latest log {snaps[-1]['d']} ============\n"
        "\n"
        "// Two independent dates. LOG_ASOF moves nightly with the trade log;\n"
        "// ANALYSIS_ASOF only moves when a human rewrites the editorial prose.\n"
        "// The dashboard shows both, so curated text can never pass as live.\n"
        f"const LOG_ASOF = {js_str(snaps[-1]['d'])};\n"
        f"const ANALYSIS_ASOF = {js_str(ANALYSIS_ASOF)};\n"
        "\n"
        '// Equity at each session close. src "broker": data/broker/ (broker 1D equity, cash %\n'
        '// rebuilt from broker activities; scripts/performance.py). src "log": a TRADE-LOG\n'
        "// EOD snapshot after the last broker fetch, broker unverified: equity and cash only.\n"
        "// {d, n: sessions since the phase-start close, v: equity $, cash: cash %, dp: day P&L %\n"
        "//  from the previous close, src, spy: SPY total return % over the same two closes,\n"
        "//  spyc: SPY total return % since the phase-start close; adjusted SIP closes in\n"
        "//  data/broker/. dp, spy, spyc are null for log points: no return without SPY's}\n"
        f"const EQ_BROKER = {{through: {js_str(latest.end.isoformat())}, "
        f"fetched: {js_str(latest.fetched_on.isoformat())}}};\n"
        "const EQ = [\n" + ",\n".join(eq_rows) + "\n];\n"
        "\n"
        "// Phase figures for the broker-recorded window (scripts/performance.py), each\n"
        "// with SPY's total return over the same closes. Percent. trips/sessions and\n"
        "// peakTrips/peakSes: closed round trips and sessions behind each figure; edgeN:\n"
        "// closed trades below which no outperformance is evidence of edge.\n"
        f"const PERF = {js_obj(phase_summary(records, latest))};\n"
        "\n"
        "// Weekly reviews, labelled by review date. start, end, bb, spy: the review window\n"
        "// (scripts/performance.py review_window: the close before the previous review date\n"
        "// to the close before this one) and the bot's and SPY's total return % over it,\n"
        "// from data/broker/, the figures `performance.py --week` logs; null past the\n"
        "// records. rel: bb − spy in pp from the unrounded returns; ses: sessions in the\n"
        "// window; trips, tses: closed round trips and sessions by `end`. Nothing is taken\n"
        "// from the review's own stats table (memory/WEEKLY-REVIEW.md keeps those).\n"
        "const WEEKS = [\n" + ",\n".join(week_rows) + "\n];\n"
        "\n"
        f"const BOOK = [ // {book_label} EOD\n" + ",\n".join(book_rows) + "\n];\n"
        "\n"
        "// Run records (ADR 0012), from state/events.jsonl: machine-written by every\n"
        "// routine and protection-monitor run, reconciled, never curated. Runs started\n"
        "// before LOG_ASOF only. Runs before `since` (or all runs, while it is null)\n"
        "// are unprovenanced: no record of code, rulebook, prompt or model exists and\n"
        "// none is backfilled.\n"
        f"const RUNS = {json.dumps(runs, ensure_ascii=False, sort_keys=True)};\n"
        "\n"
        "// Trade blotter from memory/BLOTTER.json (scripts/blotter.py --json: broker\n"
        "// fills, FIFO). Open lots first, newest entry first; then closed round trips,\n"
        f"// newest exit first. Test symbols excluded: {sorted(TEST_SYMBOLS)}.\n"
        "const TRADES = [\n"
        + ",\n".join(json.dumps(t, ensure_ascii=False) for t in trades)
        + "\n];\n"
        "\n"
        "// ============ Curated: hand-written, dated by ANALYSIS_ASOF ============\n"
        "\n" + static_tail
    )
    check_published_figures(out)
    return out


def main():
    snaps = parse_trade_log(TRADE_LOG.read_text(encoding="utf-8"))
    weeks = parse_weekly_review(WEEKLY_REVIEW.read_text(encoding="utf-8"))
    if "--parse" in sys.argv:
        # Log-format gate for the routines that append to the logs: a snapshot
        # the parser rejects would otherwise fail dashboard-data, tests and the
        # next morning's rule-12 deployment gate (2026-10-15). Writes nothing.
        print(
            f"OK: parsed {len(snaps)} EOD snapshots (latest {snaps[-1]['d']}) "
            f"and {len(weeks)} weekly reviews"
        )
        return
    out = emit(snaps, weeks, read_state(), read_blotter())
    check = "--check" in sys.argv
    current = OUT.read_text(encoding="utf-8") if OUT.exists() else None
    if check:
        if current != out:
            print(
                "MISMATCH: regenerated data.js differs from committed docs/dashboard/data.js",
                file=sys.stderr,
            )
            sys.exit(1)
        print("OK: data.js reproduces committed values")
        return
    OUT.write_text(out, encoding="utf-8")
    trade_rows = out.count('\n{"d"')
    eq_broker, eq_log = out.count('src:"broker"'), out.count('src:"log"')
    print(
        f"wrote {OUT} — EQ {eq_broker} broker + {eq_log} log · WEEKS {len(weeks)} · "
        f"BOOK {len(build_book(snaps[-1]))} (latest EOD {snaps[-1]['d']}) · "
        f"TRADES {trade_rows} from BLOTTER.json"
    )


if __name__ == "__main__":
    main()
