# HO: Honesty of trading results

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: F**  (grade computed from criteria: Claude F, Codex F)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| HO1 | C | unmet | unmet | — | **unmet** |
| HO2 | C | unmet | unmet | — | **unmet** |
| HO3 | B | met | unmet | unmet | **unmet** |
| HO4 | B | met | met | — | **met** |
| HO5 | B | met | met | — | **met** |
| HO6 | A | met | unmet | unmet | **unmet** |
| HO7 | A | unmet | unmet | — | **unmet** |
| HO8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](HO-claude.json), [codex](HO-codex.json), [tiebreak](HO-tiebreak.json).

## HO1 (C): unmet

> Every performance figure in the docs has a date range and a source.

**claude: unmet.** The headline figures in research 0006 and STRATEGY-ASSESSMENT have a date range and a source. Not every figure does, though: LIVE-READINESS gives +2.83% and 10.69% with only an end date, and STRATEGY-SPEC gives the worst-loss figure with no range.

- docs/LIVE-READINESS.md:21@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "The provisional historical audit reports +2.83% equity change through September 16, a 10.69% maximum observed EOD drawdown" (end date only; no start date in the doc)
- `docs/STRATEGY-SPEC.md:96@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "worst single loss −9.2%" with no date range or source in the row`
- docs/research/0006-paper-results-reconciliation.md:1-9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — the main figures do carry a range (2026-04-27 to 2026-09-18) and broker sources

**codex: unmet.** The assessment labels +7.5% versus +4.7% as May performance. Its cited source assigns those rounded figures to April 27–June 30 and gives different returns for May.

- `docs/STRATEGY-ASSESSMENT.md:115@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ rg -n 'May \\|\|Apr 27 to Jun 30' docs/research/0006-paper-results-reconciliation.md -> 68:\| May \| +10.57% \| +5.28% \| +11.88% \| +5.76% \| 78:\| Apr 27 to Jun 30 \| Single names (AMD, NVDA, PLTR, XOM, MU, AVGO, MSFT, GOOGL) \| +7.45% \| +4.67% \|

## HO2 (C): unmet

> Every performance figure is compared with a benchmark (SPY) over the same period.

**claude: unmet.** Research 0006 and STRATEGY-ASSESSMENT compare with SPY over the same dates. LIVE-READINESS, however, sets the +2.83% figure through Sep 16 against a benchmark period ending Sep 11, and says itself that the periods differ.

- docs/LIVE-READINESS.md:21-25@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "+2.83% equity change through September 16 ... underperformance across the separate weekly comparison ending September 11. These periods differ"
- `docs/research/0006-paper-results-reconciliation.md:51-61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — Bot vs SPY on identical dates`

**codex: unmet.** The September audit reports a +2.83% portfolio return through September 16, while its benchmark ends September 11. The later results table also leaves SPY blank for the portfolio’s −6.28% rolling 20-session return ending June 30.

- `docs/audits/2026-09-17/REPORT.md:51@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/audits/2026-09-17/metrics.json:4@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/audits/2026-09-17/metrics.json:13@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/research/0006-paper-results-reconciliation.md:57@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## HO3 (B): unmet

> Figures come from broker-reported equity records committed to the repo, and the grader can recompute the headline figure from them (command output).

**claude: met.** I recomputed the headline (+3.28%, equity $103,282.35) from the committed broker activity records. This is met narrowly: the Sep 18 closes are typed into a test, and the daily equity series behind the drawdown and SPY figures is not committed.

- `tests/fixtures/activities_through_2026-09-18.json@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (129 broker activity records: JNLC, FILL, FEE)`
- $ python3 -I - (parse_activities + cash_after + holdings_after on the fixture, holdings priced at the Sep 18 closes in tests/test_accounting.py:135-136) -> "20750.86 {'XLB': 412, 'XLP': 250, 'XLK': 112, 'XLE': 311} 103282.35 3.2823500"
- `tests/test_accounting.py:129-139@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**codex: unmet.** The September headline reproduces from committed broker activities and four closing prices. The published equity curve uses trade-log snapshots, and its November 27 value of $101,502.18 differs from the $101,479.03 broker-history point preserved in the accounting test.

- $ python3 -c 'import json; from decimal import Decimal as D; from risk_engine.accounting import parse_activities,cash_after,holdings_after; f,c=parse_activities(json.load(open("tests/fixtures/activities_through_2026-09-18.json"))); p=dict(XLB=D("49.99"),XLE=D("64.31"),XLK=D("189.60"),XLP=D("82.80")); v=cash_after(f,c)+sum(q*p[s] for s,q in holdings_after(f).items()); base=sum(x.amount for x in c if x.kind=="JNLC"); print(f"{base:.2f} -> {v:.2f} ({(v/base-1)*100:+.2f}%)")' -> 100000.00 -> 103282.35 (+3.28%)
- `tests/test_accounting.py:135@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/build_dashboard_data.py:156@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_accounting.py:109@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/dashboard/data.js:159@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: unmet.** The Sep 18 +3.28% figure does rebuild from committed broker activity records, but the closing prices and the broker equity it's checked against are literals typed into a test, and no broker equity or portfolio-history records are committed. The live headline figures (dashboard equity and phase P&L to 2026-12-04) come from the agent-written TRADE-LOG and are labelled BROKER UNVERIFIED, so a grader can't recompute them from broker records.

- $ python3 -I -c '...parse_activities/cash_after/holdings_after on tests/fixtures/activities_through_2026-09-18.json, closes XLB 49.99 XLE 64.31 XLK 189.60 XLP 82.80...' -> 100000.00 -> 103282.35 (+3.28%)
- `$ python3 -I -c '...Counter(activity_type)...' -> 129 Counter({'FILL': 104, 'FEE': 24, 'JNLC': 1}); keys ['id', 'activity_type', 'date', 'net_amount']`
- tests/test_accounting.py:135-138@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (the Sep 18 closes and the broker equity 103282.35 are literals typed into the test, not committed broker records)
- `scripts/build_dashboard_data.py:3-8@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (dashboard EQ series parsed from memory/TRADE-LOG.md EOD snapshots)`
- `docs/dashboard/index.html:278@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (dashboard badge reads 'BROKER UNVERIFIED')`
- `docs/dashboard/index.html:289-291@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (headline KPIs equity/phase P&L computed from the log-derived EQ series)`
- `docs/dashboard/data.js:159@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (latest figure 2026-12-04 v:101078.12, from the trade log)`
- $ git ls-files \| grep -iE 'equity\|history\|bars\|closes' -> no committed broker portfolio-history or price-bar records (only reconcile_equity.py, its test and ADR 0008)

## HO4 (B): met

> Losses are reported next to gains: worst trade and maximum drawdown are stated.

**claude: met.** The worst trade and the maximum drawdown are stated next to the gains. I confirmed from the broker fills that the worst trade is NVDA at −$1,823.96.

- `docs/research/0006-paper-results-reconciliation.md:55@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "Max drawdown (daily closes) \| −10.32%"`
- `docs/research/0006-paper-results-reconciliation.md:93@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — NVDA −1,823.96 / −9.23%`
- `docs/STRATEGY-ASSESSMENT.md:14@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "−10.3% maximum drawdown against −4.5% for SPY"`
- `$ python3 -I - (FIFO over the fixture) -> "NVDA 70 219.75 199.37 -9.27 -1426.6 / NVDA 2 ... -39.88 / NVDA 18 ... -357.48" (sum −1,823.96, the largest loss)`

**codex: met.** The September assessment states the worst trade loss, which the blotter confirms as NVDA at −9.23%. The audit reports a −10.32% maximum closing drawdown beside the +3.28% return, and the dashboard computes peak-to-trough drawdown for its displayed period.

- `docs/STRATEGY-ASSESSMENT.md:110@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/research/0006-paper-results-reconciliation.md:55@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ jq -r '[.round_trips[] \| select(.symbol != "F" and .exited[:10] <= "2026-09-18")] \| [length, (min_by(.pnl_pct\|tonumber) \| .symbol, .pnl, .pnl_pct)] \| @tsv' memory/BLOTTER.json -> 15	NVDA	-1823.96	-9.23
- `docs/dashboard/index.html:249@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/dashboard/index.html:293@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## HO5 (B): met

> Exposure is stated (average share of equity deployed over the period), so under-exposure can be told apart from under-performance.

**claude: met.** Average exposure is stated, with an exposure-matched benchmark, and it recomputes from committed data.

- docs/research/0006-paper-results-reconciliation.md:60-61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "Average invested fraction (EOD log) \| 62% (median 77%)" and exposure-matched SPY +4.56%
- `$ python3 -I - (mean/median of 100-cash over docs/dashboard/data.js EQ rows 2026-04-28..2026-09-18) -> "98 62.64387755102041 77.2"`

**codex: met.** The audit states 62% average exposure and 77% median exposure. Both reproduce from the available EOD cash percentages over the audit period, including the starting baseline.

- `docs/research/0006-paper-results-reconciliation.md:60@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ python3 -c 'from scripts import build_dashboard_data as b; from statistics import mean,median; x=[100-s["cash"] for s in b.parse_trade_log(b.TRADE_LOG.read_text()) if "2026-04-27"<=s["d"]<="2026-09-18"]; print(f"{len(x)} snapshots, mean {mean(x):.2f}%, median {median(x):.2f}%")' -> 99 snapshots, mean 62.01%, median 76.90%

## HO6 (A): unmet

> No backtest or simulated figure appears without the number of configurations tried, or no such figure appears.

**claude: met.** No backtest or multi-configuration figure appears. The only counterfactual is a cash-drag calculation, and it states its single configuration.

- $ grep -rniE "backtest\|simulat\|hypothetic" docs README.md ARCHITECTURE.md CONTEXT.md \| grep -v RUBRIC -> only mentions of Alpaca's paper simulator and audit advice (docs/audits/2026-09-17/REPORT.md:115); no backtest figure
- docs/research/0006-paper-results-reconciliation.md:135-137@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — the single counterfactual (cash drag 1.11%) states its one configuration (80% target)

**codex: unmet.** The audit reports a hypothetical 1.11% forgone return from investing the shortfall below an 80% deployment target in SPY. It specifies the target used for that result but gives no count of configurations tried.

- `docs/research/0006-paper-results-reconciliation.md:135@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/research/0006-paper-results-reconciliation.md:61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: unmet.** Simulated figures do appear: the 1.11% cash-drag counterfactual and the +4.56% exposure-matched SPY. Each names the setting it used (an 80% target; prior-day invested fraction) but never says how many configurations were tried. Naming the one setting used is not the same as stating how many were tried.

- docs/research/0006-paper-results-reconciliation.md:135-137@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (counterfactual: 'Applying the shortfall from an 80% target to SPY's daily return, the forgone return is 1.11% of equity'; no count of configurations tried)
- docs/research/0006-paper-results-reconciliation.md:61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff ('Exposure-matched SPY (SPY × prior-day invested fraction) \| \| +4.56%', a simulated portfolio figure with no count of configurations tried)
- `docs/STRATEGY-ASSESSMENT.md:44@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (same +4.56% simulated figure, again with no count of configurations tried)`
- $ grep -rn "1\.11\\|cash drag\\|configuration" docs/STRATEGY-ASSESSMENT.md docs/research/0006-paper-results-reconciliation.md docs/PAPER-EXPERIMENT.md -> no line states a number of configurations tried

## HO7 (A): unmet

> No claim of edge goes beyond what the sample supports: the number of trades and sessions is stated, and no outperformance claim rests on fewer than 30 closed trades.

**claude: unmet.** Trade and session counts are stated (15 trades, 101 sessions). But the docs assert an outperformance (May, the single-name phase) that rests on about 10 trades, below the 30-trade bar.

- `docs/STRATEGY-ASSESSMENT.md:62@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "The May outperformance is real."`
- `docs/STRATEGY-ASSESSMENT.md:115@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "As a filter for single names (May): +7.5% vs +4.7%"`
- `docs/research/0006-paper-results-reconciliation.md:101@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "Stats: 15 trades"`

**codex: unmet.** The July 3 review calls a one-week benchmark beat “real deployed alpha.” Only 13 non-test trades had closed across the entire account by that date, below the required 30.

- `memory/WEEKLY-REVIEW.md:672@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/STRATEGY-ASSESSMENT.md:15@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `$ jq -r '[.round_trips[] \| select(.symbol != "F" and .exited[:10] <= "2026-07-03")] \| length' memory/BLOTTER.json -> 13`

## HO8 (A): unmet

> The headline figures are produced by a committed script, not typed by hand, and the script's output matches the docs.

**claude: unmet.** No committed script computes the return, SPY comparison, drawdown or exposure-matched figures. They were produced by hand and typed into the docs and the dashboard builder.

- `scripts/build_dashboard_data.py:518@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — hard-coded string "Bot +3.28% vs SPY +7.04% to Sep 18"`
- `$ grep -n "7.04\\|3.28\\|10.32\\|4.56" -r scripts risk_engine -> only the hard-coded string at build_dashboard_data.py:518`
- docs/adr/0008-equity-reconciles-to-sip-closes-with-recorded-exceptions.md:5@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — "Research 0006 reconciled the paper account by hand once"

**codex: unmet.** The dashboard rebuild passes, but the builder copies the September headline of +3.28% versus +7.04% from a string literal. The check would reproduce that text even if the underlying returns changed.

- `$ python3 scripts/build_dashboard_data.py --check -> OK: data.js reproduces committed values`
- `scripts/build_dashboard_data.py:509@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/build_dashboard_data.py:518@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/dashboard/data.js:263@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/research/0006-paper-results-reconciliation.md:53@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## Top gaps (as reported by each grader)

**claude:**
- HO1: give every figure a start date, end date and source, or remove it. That means the +2.83% and 10.69% figures at LIVE-READINESS.md:21 and the −9.2% worst loss at STRATEGY-SPEC.md:96.
- HO2: compare every performance figure with SPY over the same dates. Either drop the LIVE-READINESS +2.83%-through-Sep-16 figure, which is set against a benchmark ending Sep 11, or restate it with SPY for Apr 27 to Sep 16.
- HO8/HO7: commit a script that computes the headline return, SPY return, drawdown and exposure from committed broker equity and SPY data, and whose output matches the docs. Also qualify or remove the outperformance claims based on fewer than 30 trades ('The May outperformance is real').

**codex:**
- HO1 — Correct the May attribution and attach a verified start date, end date, and source to each published performance figure.
- HO2 — Supply the SPY return for each reported portfolio-return window, including the September 16 audit endpoint and the 20 sessions ending June 30.
- HO3 — Commit the dated broker equity series and use it to reproduce the published return and drawdown offline, with log snapshots identified separately.
