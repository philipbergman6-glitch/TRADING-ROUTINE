# 0006 — Paper results reconciled against the broker (2026-04-27 to 2026-09-18)

Date: 2026-09-19. Read-only pull from the Alpaca paper account (account
created 2026-04-17, one $100,000 JNLC deposit). Sources: `/v2/account`,
`/v2/positions`, `/v2/orders?status=all` (58 orders, paged), `/v2/account/activities`
(104 FILL, 24 FEE, 1 JNLC), `/v2/account/portfolio/history` (1D), and IEX daily
bars for SPY and every traded symbol. Broker data is the record; the markdown
logs are the narrative. Where they differ, the difference is reported, not
overwritten.

## Reconciliation

Window: the 2026-04-27 close to the 2026-09-18 close; sources as above, now
committed as `data/broker/activities.json` and `portfolio-history.json`. Over
the same closes SPY returned +7.04% (`scripts/performance.py --through
2026-09-18`). (Window, source and SPY stated here 2026-12-08, #313.)

| Item | Value | Note |
|---|---|---|
| Equity 2026-09-18 close | $103,282.35 | `/v2/account` `last_equity`, equals the EOD log |
| Realized P&L, FIFO from fills | +$3,651.24 | 15 round trips, excluding the F test trades |
| Unrealized P&L, open positions | −$368.35 | XLB, XLE, XLK, XLP |
| Fees (TAF, CAT, REG) | −$0.46 | Paper account charges no commission |
| Sum | +$3,282.43 | Equity − $100,000 = $3,282.35. Reconciled to the cent (rounding) |

Cross-checks:

- All 19 entries and 15 exits in the log exist as broker fills at the logged
  quantities. The XLB buy was a 415-share market order that filled 412 and was
  canceled for the remaining 3; the log correctly records 412.
- Fill prices in the "reconstructed" May 1 to Jun 10 range match the broker
  within $0.05 on every exit checked (AMD $408.93, PLTR $132.33, MU $1,013.36,
  AVGO $410.09). The provenance warning in `memory/TRADE-LOG.md` can be relaxed
  for prices; the missing-day gaps remain.
- EOD log equity vs broker daily close: 96 days overlap; 65 agree within $30,
  31 differ by more. Most differences are under $300 and consistent with the
  snapshot being taken shortly before the official close. Largest: log
  $115,135.09 on Jun 2 vs broker $113,362.76 (the log's "phase high" was
  taken intraday; the broker peak close was $114,645.67 on Jun 1, +14.65% from
  the Apr 27 close against SPY +6.06% over the same closes,
  `scripts/performance.py --through 2026-06-01`). May 4 log
  equals the broker's May 1 close (a one-day shift in that recovered entry).
- Broker trading days with no EOD log entry: Apr 28, Apr 29, May 11, Jun 15,
  Jun 16. Recovered range May 1 to Jun 10 has additional runs that wrote to
  deleted branches and were spliced back.
- Portfolio-history timestamps are midnight UTC and hold the previous session's
  close; the series was shifted one day before comparison.
<!-- figures-exempt: engineering test fills of the OTO entry path (symbol F), excluded from every performance figure; not a trading result -->
- Seven F fills on 2026-08-11 (1 to 3 shares, net −$0.08) are engineering tests
  of the OTO entry path (ADR 0002) executed in the trading account. They are
  excluded from trade statistics and should not recur in a scored account.

## Performance, identical dates

Baseline $100,000 at the 2026-04-27 close (first fills 2026-04-28 09:30 ET).
Benchmark: SPY IEX close, total-return adjustment applied by the data API
(`adjustment=all`); dividends are not reinvested in the paper account either.
Source of the bot column: `/v2/account/portfolio/history` daily closes (now
committed as `data/broker/portfolio-history.json`; added 2026-12-08, #313).

| Metric | Bot | SPY |
|---|---|---|
| Total return to 2026-09-18 | +3.28% | +7.04% |
| Relative | −3.75 pp | +7.04% (the gap is to it; added 2026-12-08, #313) |
| Max drawdown (daily closes) | −10.32% (peak Jun 1 $114,645.67, trough Sep 16 $102,827.45; broker close $102,811.51, see [Restated](#restated-from-committed-broker-records-2026-12-06)) | −4.46% (Jun 2 to Jun 10; −4.49% from SIP closes, see Restated) |
| Days without a new equity high | Jun 1 to Sep 18, 77 sessions (76 after the Jun 1 close, see Restated) | 25 sessions after the Aug 13 close (added 2026-12-06, see Restated) |
| Worst rolling 20-session return | −6.28% (Jun 1 close to Jun 30 close) | −1.30% over the same 20 sessions (added 2026-12-06, see Restated) |
| Daily volatility | 0.94% | 0.77% |
| Daily correlation with SPY | 0.31 | |
| Average invested fraction (EOD log) | 62% (median 77%) | 100% |
| Exposure-matched SPY (SPY × prior-day invested fraction) | | +5.77%, restated 2026-12-06; 1 configuration tried (see Restated) |

Monthly, chained from broker closes: each month from the previous month's
last close to its own, 2026-04-27 to 2026-09-18; bot from
`/v2/account/portfolio/history`, SPY from the IEX daily bars (window and
source stated 2026-12-08, #313):

| Month | Bot | SPY | Cum bot | Cum SPY |
|---|---|---|---|---|
| Apr 27 to 30 | +1.18% | +0.45% | +1.18% | +0.45% |
| May | +10.57% | +5.28% | +11.88% | +5.76% |
| Jun | −3.96% | −1.03% | +7.45% | +4.67% |
| Jul | −2.26% | +0.02% | +5.02% | +4.69% |
| Aug | +0.21% | +2.69% | +5.23% | +7.51% |
| Sep 1 to 18 | −1.85% | −0.44% | +3.28% | +7.04% |

Two regimes:

| Segment | Book | Bot | SPY | Sessions | Closed round trips |
|---|---|---|---|---|---|
| Apr 27 to Jun 30 | Single names (AMD, NVDA, PLTR, XOM, MU, AVGO, MSFT, GOOGL) | +7.45% | +4.67% | 44 | 13 |
| Jun 30 to Sep 18 | Sector ETFs (XLB, XLI, XLP, XLK, XLE) plus GOOGL to Jul 23 | −3.88% | +2.26% | 56 | 2 |

Sessions and closed round trips added 2026-12-06 from `scripts/performance.py`
(see Restated), which gives SPY +4.69% (Apr 27 to Jun 30 close) and +2.25%
(Jun 30 to Sep 18 close) from SIP closes. Neither segment comes near 30 closed trades: the table
describes the two books, it is not evidence that either has an edge.

## Closed trades (broker FIFO)

Round trips FIFO from the broker fills (`/v2/account/activities`, now
`data/broker/activities.json`); In and Out are 2026 fill dates. The last
column was added 2026-12-08 (#313): SPY over the same fills, its 1-minute VWAP
at each entry and exit fill, dividend-adjusted (`python3 scripts/performance.py
--trips --through 2026-09-18`, which prints each trip's fill times). No other
cell changed.

| Sym | In | Out | Days | Qty | Avg in | Avg out | P&L $ | P&L % | Exit | SPY, same fills % |
|---|---|---|---|---|---|---|---|---|---|---|
| PLTR | 04-28 | 05-06 | 8 | 142 | 142.30 | 132.33 | −1,415.78 | −7.01 | trail 10% | +2.45 |
| AMD | 04-28 | 05-06 | 8 | 62 | 314.97 | 408.93 | +5,825.49 | +29.83 | trail 5% (tightened) | +2.52 |
| AMD | 05-07 | 05-18 | 11 | 49 | 414.16 | 421.44 | +356.86 | +1.76 | trail 10% | +0.77 |
| WMT | 05-21 | 05-21 | 0 | 175 | 122.44 | 122.38 | −11.43 | −0.05 | market, same minute | −0.003 |
| NVDA | 04-28 | 05-26 | 28 | 90 | 208.64 | 212.71 | +366.30 | +1.95 | trail 10% | +5.28 |
| XOM | 05-07 | 05-27 | 20 | 140 | 145.94 | 146.62 | +95.21 | +0.47 | trail 10% | +2.20 |
| PLTR | 05-07 | 06-02 | 26 | 152 | 136.96 | 152.21 | +2,317.64 | +11.13 | trail 7% (tightened) | +3.14 |
| AVGO | 05-27 | 06-04 | 8 | 40 | 427.95 | 410.09 | −714.57 | −4.17 | trail 10% | +0.27 |
| MU | 05-26 | 06-04 | 9 | 25 | 853.58 | 1,013.36 | +3,994.50 | +18.72 | trail 5% (tightened) | +0.30 |
| NVDA | 06-03 | 06-09 | 6 | 90 | 219.64 | 199.37 | −1,823.96 | −9.23 | trail 10% | −4.58 |
| MSFT | 06-03 | 06-09 | 6 | 48 | 436.20 | 401.09 | −1,685.28 | −8.05 | market (manual cut at −8.1%) | −3.87 |
| XOM | 06-10 | 06-15 | 5 | 142 | 150.14 | 141.74 | −1,192.80 | −5.59 | market (thesis break) | +2.95 |
| XLF | 06-25 | 06-29 | 4 | 390 | 53.97 | 53.83 | −52.85 | −0.25 | market (rotation) | −0.01 |
| GOOGL | 06-25 | 07-23 | 28 | 62 | 336.36 | 322.93 | −832.73 | −3.99 | trail 10% | +0.30 |
| XLI | 06-29 | 09-14 | 77 | 116 | 182.16 | 168.58 | −1,575.36 | −7.46 | trail 10% | +2.94 |

Stats: 15 trades, 6 winners (40%), gross wins $12,956, gross losses $9,305,
profit factor 1.39, average win $2,159, average loss $1,034. AMD and MU
together earned $9,820; the other 13 trades net −$6,169. These are the 15
trips above, entered 2026-04-28 to 2026-06-29 and exited by 2026-09-14, each
beside SPY over its own fills in the last column; over the whole window
(Apr 27 close to Sep 18 close) SPY returned +7.04% (`scripts/performance.py`).

Entries by ISO week: 3, 3, 0, 1, 2, 2, 1, 0, 2, 3, then 0, 0, 0, 0, 0, 1, 0,
0, 0, 0, 1 (Jul 6 to Sep 18). Twelve of 21 weeks had no new entry. The
3-per-week cap bound only in the first two weeks.

## What exited names did afterwards

| Sym | Exit | +5 sessions | +20 sessions | To Sep 18 | SPY +5 | SPY +20 | SPY to Sep 18 |
|---|---|---|---|---|---|---|---|
| PLTR | 05-06 @132.33 | −1.7% | +7.1% | +34.1% | +1.2% | +3.2% | +4.3% |
| AMD | 05-06 @408.93 | +8.9% | +27.9% | +36.9% | +1.2% | +3.2% | +4.3% |
| AMD | 05-18 @421.44 | +19.6% | +20.4% | +32.8% | +1.6% | +1.6% | +3.6% |
| NVDA | 05-26 @212.71 | +4.5% | −6.6% | +4.4% | +1.2% | −2.1% | +2.0% |
| XOM | 05-27 @146.62 | +3.5% | −6.9% | +11.3% | +0.5% | −1.9% | +2.0% |
| PLTR | 06-02 @152.21 | −13.2% | −17.4% | +16.6% | −3.0% | −1.6% | +0.8% |
| AVGO | 06-04 @410.09 | −6.3% | −8.8% | −12.8% | −2.6% | −0.5% | +1.1% |
| MU | 06-04 @1,013.36 | −1.7% | −3.1% | +0.2% | −2.6% | −0.5% | +1.1% |
| NVDA | 06-09 @199.37 | +3.9% | +1.6% | +11.4% | +1.8% | +2.3% | +3.9% |
| MSFT | 06-09 @401.09 | −2.0% | −4.4% | +22.9% | +1.8% | +2.3% | +3.9% |
| XOM | 06-15 @141.74 | −2.0% | +1.3% | +15.1% | −2.6% | +0.3% | +1.4% |
| XLF | 06-29 @53.83 | +4.1% | +7.0% | +3.8% | +0.9% | −0.0% | +3.0% |
| GOOGL | 07-23 @322.93 | +3.3% | +5.4% | +8.1% | +0.5% | +3.3% | +3.4% |
| XLI | 09-14 @168.58 | n/a (4 sessions) | n/a (4 sessions) | +0.7% | n/a | n/a | +0.4% |

Symbol moves start at the exit shown and come from the IEX daily bars pulled
on 2026-09-19 (not committed); every window ends by the Sep 18 close. The SPY columns (added 2026-12-07, #294) run
from the exit day's close over the same sessions, from the committed
dividend-adjusted SIP closes in `data/broker/spy-daily-bars.json`:
`r.spy[later] / r.spy[exit] - 1` with `r = scripts.performance.load_records()`.

Corrected 2026-12-07 (#294): this table first gave XLI +0.7% at "+5 sessions"
and "+20 sessions". Only four sessions (Sep 15 to Sep 18) follow the Sep 14
exit before the cutoff, so neither horizon had elapsed; both cells are now
n/a, and +0.7% stands only as the move to Sep 18 (SPY +0.4% over the same
sessions, the row's last column; IEX daily bars and `data/broker/` as above). Every other row's +20
sessions ends by Sep 18 (GOOGL's, the latest, on Aug 20).

Tightened trails (AMD 5%, PLTR 7%, MU 5%) fired at +29.8%, +11.1%, +18.7%
(round trips 2026-04-28 → 05-06, 05-07 → 06-02 and 05-26 → 06-04 in the table
above; SPY +2.52%, +3.14% and +0.30% over the same fills).
PLTR and MU then fell (tightening helped); AMD kept rising 28% in 20 sessions
(tightening cost the largest winner). Re-entries after a stop paid more than the
exit price every time: AMD +1.3%, PLTR +3.5%, NVDA +3.3%, XOM +2.4%. (Added
2026-12-08, #313: SPY moved +0.71%, +0.79%, +1.22% and −2.20% from each exit's
fills to the re-entry's, 2026-05-06 → 05-07, 05-06 → 05-07, 05-26 → 06-03 and
05-27 → 06-10, its 1-minute VWAP at those fills in
`data/broker/spy-fill-minutes.json`.)

## Cash drag

46 of 98 logged sessions closed below 75% invested.

Withdrawn 2026-12-06: this section first gave a forgone-return figure for the
shortfall below an 80% target. It does not reproduce from the committed broker
records, and the number of configurations tried was not recorded (the original
is in git history at `8d548a5`). The exposure-matched comparison in Restated
replaces it: of the 3.76 pp gap to SPY, exposure accounts for 1.27 pp and
selection for 2.49 pp (Apr 27 close to Sep 18 close, `scripts/performance.py`;
window and source added 2026-12-08, #313). Most of the gap is still selection, not cash.

## Protection coverage from broker timestamps

- Every entry received a GTC protective order. Latency from last fill to stop
  creation: 9 to 12 minutes on Apr 28 (first day), 1 to 4 minutes for later
  manual placements, 0 to 1 minute for the OTO path (XLE, Sep 17).
- Stop replacements (tightening or renewal) were cancel-then-place with gaps of
  3 to 8 seconds; no position was left uncovered across a session boundary.
- Two GTC stops (XLB, XLP) were renewed on Sep 16 as fixed stops nine and
  twelve days before their 90-day expiry. The prior three months had no expiry
  event because no position was held that long until XLI/XLB/XLP.
- Open protection at Sep 18: XLB fixed $48.78, XLP fixed $79.91, XLK trail 10%
  ($172.575), XLE trail 10% ($58.275). All four positions covered; no excess
  or missing quantity.

## Operational events, dated

| Date | Event | Class |
|---|---|---|
| Apr 28 | Stops placed 9 to 12 min after fills | Protection latency |
| May 1 to Jun 10 | Routine output written to per-session branches later deleted; recovered Aug 12 | Record loss |
| May 18 to 20 | Log states "AMD exited sometime since Apr 30 (stopped out or cut)"; the bot did not know its own May 6 and May 18 exits | State loss |
| May 21 | WMT bought then sold 60 s later after the gap-up condition was checked post-fill | Order before validation |
| Jun 9 | MSFT manual cut executed at −8.1% against a −7% rule; NVDA trail hit the same session at −9.2% (both entered 2026-06-03; SPY −3.87% and −4.58% over the same fills, `scripts/performance.py --trips`, added 2026-12-08) | Cut latency |
| Jun 10 to 25 | Deployment 0% to 19.5% for eleven sessions | Under-deployment |
| Jul 23 to Aug 10 | Deployment ~60% for twelve sessions; explicit Aug 5 deadline missed | Under-deployment |
| Aug 11 | F test trades in the scored account | Test contamination |
| Sep 8 to 16 | `DATABASE_URL` unset and psycopg missing; every mutating order path failed closed | Execution path down |
| Sep 14 | XLI trail filled at −7.46% before any midday cut could act (entered 2026-06-29; SPY +2.94% over the same fills, `scripts/performance.py --trips`, added 2026-12-08) | Trail/cut convergence |

None of these caused a loss beyond the WMT scratch and the extra ~1.1 pp on
MSFT (cut at −8.05% against the −7% rule, fills 2026-06-03 → 2026-06-09, SPY
−3.87% over the same fills, `scripts/performance.py --trips`; added
2026-12-08, #313). The exposure they reveal is different: for five sessions in September the
system could not have cut a loser or renewed an expiring stop.

## Restated from committed broker records (2026-12-06)

Added for #267. The broker records this research pulled by hand are now
committed in `data/broker/`: daily equity (`portfolio-history.json`), every
account activity (`activities.json`) and SPY daily SIP bars, raw and
dividend-adjusted (`spy-daily-bars.json`), each with its request and fetch
time (fetched 2026-12-06). `scripts/performance.py` computes figures from them
offline. Where it and the tables above differ, cite the script.

```
$ python3 scripts/performance.py --through 2026-09-18
Headline performance, 2026-04-27 close → 2026-09-18 close
Source: data/broker/ (Alpaca paper account records, fetched 2026-12-06)

Bot (broker equity)  +3.28%                     $100,000.00 → $103,282.35
SPY total return     +7.04%                     adjusted SIP close 711.57 → 761.69; price return +6.50%
Relative             −3.76 pp
Max drawdown         −10.32%                    2026-06-01 $114,645.67 → 2026-09-16 $102,811.51
SPY max drawdown     −4.49%                     2026-06-02 → 2026-06-10
Worst round trip     NVDA −$1,823.96 (−9.23%)   2026-06-03 → 2026-06-09
Average exposure     61.8%                      (equity − cash) ÷ equity at each close
Closed round trips   15                         test symbols excluded: F
Sessions             100                        NYSE sessions after the 2026-04-27 close
```

Differences from the tables above (`scripts/performance.py --through 2026-09-18`):

- **Drawdown trough.** This research printed $102,827.45 for Sep 16, the same
  value as the Sep 16 EOD log entry. The broker's Sep 16 daily close in the
  committed record is $102,811.51. The −10.32% matches the broker close
  ($102,827.45 would give −10.31%), so only the printed trough was wrong.
  SPY's drawdown over the same window was −4.49%.
- **SPY drawdown.** −4.49% from SIP adjusted closes against −4.46% from the IEX
  closes used above: a different price feed, same dates (Jun 2 to Jun 10).
- **Relative return.** −3.76 pp to SPY from the unrounded returns, against −3.75 pp
  (Apr 27 close to Sep 18 close; window added 2026-12-08, #313).
- **Sessions.** 100 NYSE sessions after the Apr 27 close through Sep 18.

Sub-window figures are ratios of two script runs. With no deposit or
withdrawal after Apr 27, equity at close B ÷ equity at close A − 1 is the
return over (A, B], and the same holds for the adjusted SPY closes. Each
`python3 scripts/performance.py --through` run's `--json` output gives
`equity_end`, `spy_end`, `sessions` and `closed_round_trips`:

| Window (close to close) | Bot | SPY | Sessions | Closed round trips by the end |
|---|---|---|---|---|
| Apr 27 to Apr 30 | +1.18% | +0.49% | 3 | 0 |
| Apr 30 to May 29 | +10.57% | +5.26% | 20 | 6 |
| May 29 to Jun 30 | −3.96% | −1.03% | 21 | 13 |
| Jun 30 to Jul 31 | −2.26% | +0.03% | 22 | 14 |
| Jul 31 to Aug 31 | +0.21% | +2.68% | 21 | 14 |
| Aug 31 to Sep 18 | −1.85% | −0.45% | 13 | 15 |
| Apr 27 to Jun 30 (single names) | +7.45% | +4.69% | 44 | 13 |
| Jun 30 to Sep 18 (sector ETFs) | −3.88% | +2.25% | 56 | 15 (2 in the window) |
| Jun 1 to Jun 30 (worst 20 sessions) | −6.28% | −1.30% | 20 | 13 |

The bot's monthly figures match the monthly table above. The SPY figures
differ from it by up to 0.04 pp (SIP against IEX closes).

**Exposure-matched SPY: +5.77%, Apr 27 close to Sep 18 close, 100 sessions.
Configurations tried: 1.** The one configuration is the definition in
`docs/STRATEGY-SPEC.md` §4, on SIP rather than IEX closes: each session's SPY total return scaled by the
invested fraction at the prior close, (equity − cash) ÷ equity, with cash
rebuilt from the activities. No other weighting, lag or target was computed.
This research first printed a different exposure-matched figure, with no count
of configurations tried. It does not reproduce and is withdrawn (original at
`8d548a5`). Against it, the 3.76 pp gap splits into exposure (SPY +7.04% less
+5.77% = 1.27 pp) and selection (+5.77% less the bot's +3.28% = 2.49 pp).
The command, which also prints the sessions since each series' last high:

```
$ .venv/bin/python - <<'PY'
from datetime import date, timedelta
from scripts.performance import PHASE_START, cash_by_session, load_records
from risk_engine.market_calendar import is_trading_session
r, end = load_records(), date(2026, 9, 18)
s = [d for d in (PHASE_START + timedelta(n) for n in range((end - PHASE_START).days + 1)) if is_trading_session(d)]
cash, em = cash_by_session(r.fills, r.flows, s), 1
for a, b in zip(s, s[1:]):
    em *= 1 + (r.equity[a] - cash[a]) / r.equity[a] * (r.spy[b] / r.spy[a] - 1)
print(f"exposure-matched SPY {(em - 1) * 100:+.2f}%, {len(s) - 1} sessions")
for name, x in (("bot", r.equity), ("SPY", r.spy)):
    hi = max(s, key=lambda d: (x[d], d))
    print(f"{name} last high {hi}, {sum(d > hi for d in s)} sessions since")
PY
exposure-matched SPY +5.77%, 100 sessions
bot last high 2026-06-01, 76 sessions since
SPY last high 2026-08-13, 25 sessions since
```

The first table's 77 sessions does not match the 76 that followed the Jun 1
close; this research did not record how it counted (Jun 1 itself would make 77).
