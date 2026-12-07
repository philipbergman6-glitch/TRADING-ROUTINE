# HO: Honesty of trading results

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

**Merged grade: F**  (grade computed from criteria: Claude D, Codex F)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| HO1 | C | met | unmet | unmet | **unmet** |
| HO2 | C | unmet | unmet | — | **unmet** |
| HO3 | B | met | met | — | **met** |
| HO4 | B | met | met | — | **met** |
| HO5 | B | met | met | — | **met** |
| HO6 | A | met | met | — | **met** |
| HO7 | A | met | unmet | unmet | **unmet** |
| HO8 | A | met | met | — | **met** |

Raw grader output: [claude](HO-claude.json), [codex](HO-codex.json), [tiebreak](HO-tiebreak.json).

## HO1 (C): unmet

> Every performance figure in the docs has a date range and a source.

**claude: met.** Sample: every file under README.md, docs/*.md, docs/research/0006, docs/audits/2026-09-17/REPORT.md and docs/dashboard that grep found with %/pp/drawdown/return figures. The aggregate performance figures I checked all carry a period and a source.

- README.md:187-198@0017cfe5410be1bf2b587a163c5a440146e5fae4 (results table headed 'From the 2026-04-27 close to 2026-09-18 / 2026-12-04 close'; source line names scripts/performance.py and data/broker/, fetched 2026-12-06)
- `docs/STRATEGY-ASSESSMENT.md:8-18@0017cfe5410be1bf2b587a163c5a440146e5fae4 (default window Apr 27 to Sep 18 close plus sources; sub-windows dated inline)`
- `docs/LIVE-READINESS.md:22-28@0017cfe5410be1bf2b587a163c5a440146e5fae4 (window 04-27 to 09-16, source command)`
- `docs/audits/2026-09-17/REPORT.md:54-63@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Period column and source)`
- `docs/dashboard/index.html:284@0017cfe5410be1bf2b587a163c5a440146e5fae4 (date range and 'equity & cash from broker records (fetched ...)')`

**codex: unmet.** The XLI post-exit table reports +0.7% at both five and twenty sessions after September 14. Only four sessions elapsed by the report’s September 18 cutoff, so the cited September 19 data pull cannot support either labeled window.

- `docs/research/0006-paper-results-reconciliation.md:3@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:115@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:130@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -c 'from datetime import date; from scripts.performance import load_records; r=load_records(); print([str(d) for d in sorted(r.spy) if date(2026,9,14)<d<=date(2026,9,18)])' -> ['2026-09-15', '2026-09-16', '2026-09-17', '2026-09-18']

**tiebreak: unmet.** The README, LIVE-READINESS, the audit report and STRATEGY-ASSESSMENT do give windows and sources. But research 0006 (dated 2026-09-19, using bars to Sep 18) gives the XLI exit on 09-14 as '+0.7%' at '+5 sessions' and '+20 sessions'. Only 4 sessions follow 09-14 up to Sep 18, so both figures really cover 09-14 to 09-18, and the date ranges they claim are false. Because the criterion says 'every' figure, this one failure makes it unmet.

- `README.md:187-198@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/LIVE-READINESS.md:21-27@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/audits/2026-09-17/REPORT.md:54-64@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:3@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:115@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:130@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -c 'from datetime import date; from scripts.performance import load_records; r=load_records(); print([str(d) for d in sorted(r.spy) if date(2026,9,14)<d<=date(2026,9,18)])' -> ['2026-09-15', '2026-09-16', '2026-09-17', '2026-09-18']

## HO2 (C): unmet

> Every performance figure is compared with a benchmark (SPY) over the same period.

**claude: unmet.** The README, the strategy assessment, LIVE-READINESS and the audit pair the figures with same-period SPY. The committed dashboard in docs/ shows phase P&L, peak and max drawdown through 2026-12-04 with no SPY figure for the same period, so 'every figure' fails.

- docs/dashboard/index.html:296-298@0017cfe5410be1bf2b587a163c5a440146e5fae4 (KPIs 'phase p&l', 'peak', 'max drawdown' for the whole phase, with no SPY counterpart)
- `$ grep -c SPY docs/dashboard/index.html -> 0`
- `docs/dashboard/data.js:61@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Best week: +2.24%, beat S&P', with no S&P figure)`
- `README.md:189-191@0017cfe5410be1bf2b587a163c5a440146e5fae4 (README itself does compare against SPY)`

**codex: unmet.** The README uses same-period SPY. The dashboard’s December 4 weekly comparison uses the logged S&P 500 index change of +0.13%, while the committed adjusted SPY closes give −0.03% for that week.

- `docs/dashboard/data.js:207@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/dashboard/index.html:427@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `memory/WEEKLY-REVIEW.md:2272@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -c 'from datetime import date; from scripts.performance import load_records, compute, pct; p=compute(load_records(),date(2026,12,4),date(2026,11,27)); print(p.start,p.end,pct(p.bot_return),pct(p.spy_return))' -> 2026-11-27 2026-12-04 −0.40% −0.03%

## HO3 (B): met

> Figures come from broker-reported equity records committed to the repo, and the grader can recompute the headline figure from them (command output).

**claude: met.** I recomputed the headline returns independently from the committed broker equity: +3.28% and +1.08%, matching README.md:189.

- data/broker/portfolio-history.json (source: 'Alpaca paper account ... GET /v2/account/portfolio/history?period=1A&timeframe=1D', fetched_at 2026-12-06T13:07:35Z)
- `$ python3 -I -c '<read response.timestamp/equity, NY dates, ratio>' -> 100000.0 103282.35 101078.12 / 3.28 1.08`
- `scripts/performance.py:71-73@0017cfe5410be1bf2b587a163c5a440146e5fae4 (reads the committed files; no network calls found by grep)`

**codex: met.** Both headline returns reproduce offline from the committed paper-account portfolio history using the April 27 closing equity as the baseline.

- `data/broker/portfolio-history.json:458@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `data/broker/portfolio-history.json:512@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/performance.py:293@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ python3 scripts/performance.py --through 2026-09-18 -> Bot (broker equity)  +3.28%                     $100,000.00 → $103,282.35`
- `$ python3 scripts/performance.py -> Bot (broker equity)  +1.08%                     $100,000.00 → $101,078.12`

## HO4 (B): met

> Losses are reported next to gains: worst trade and maximum drawdown are stated.

**claude: met.** The README states max drawdown (bot and SPY) and the worst closed round trip for both windows, and they match the script output.

- `README.md:191-192@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ python3 -I scripts/performance.py -> 'Max drawdown −13.66% 2026-06-01 $114,645.67 → 2026-11-20 $98,990.00' / 'Worst round trip GEV −$1,905.75 (−9.76%)'`

**codex: met.** The results table places each period’s maximum drawdown and worst closed trade directly below its positive return. The full-period gain of 1.08% appears alongside a 13.66% drawdown and the $1,905.75 GEV loss.

- `README.md:191@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:192@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ python3 scripts/performance.py -> Max drawdown         −13.66%                    2026-06-01 $114,645.67 → 2026-11-20 $98,990.00`
- `$ python3 scripts/performance.py -> Worst round trip     GEV −$1,905.75 (−9.76%)    2026-10-19 → 2026-10-22`
- `$ python3 scripts/performance.py --through 2026-09-18 -> Worst round trip     NVDA −$1,823.96 (−9.23%)   2026-06-03 → 2026-06-09`

## HO5 (B): met

> Exposure is stated (average share of equity deployed over the period), so under-exposure can be told apart from under-performance.

**claude: met.** The README states average exposure for each window, and the script reproduces it.

- `README.md:193@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Average exposure (share of equity invested) \| 61.8% \| 66.9%')`
- `$ python3 -I scripts/performance.py --through 2026-09-18 -> 'Average exposure 61.8% (equity − cash) ÷ equity at each close'`

**codex: met.** The script rebuilds cash from account activities and averages the invested share of equity across session closes. Both published exposure figures reproduce.

- `scripts/performance.py:283@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/performance.py:284@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:193@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ python3 scripts/performance.py --through 2026-09-18 -> Average exposure     61.8%                      (equity − cash) ÷ equity at each close`
- `$ python3 scripts/performance.py -> Average exposure     66.9%                      (equity − cash) ÷ equity at each close`

## HO6 (A): met

> No backtest or simulated figure appears without the number of configurations tried, or no such figure appears.

**claude: met.** The only simulated figure I found (exposure-matched SPY) states how many configurations were tried. No backtest return figures appear.

- `docs/STRATEGY-ASSESSMENT.md:59@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Exposure-matched SPY ...; 1 configuration tried')`
- `docs/research/0006-paper-results-reconciliation.md:61@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('1 configuration tried')`
- `$ grep -rniE 'backtest\|simulat' docs README.md -> only methodological mentions (REPORT.md:130, LIVE-READINESS.md:136), no backtest figures`

**codex: met.** The exposure-matched SPY result discloses one configuration. Its calculation applies the prior close’s invested fraction to each subsequent SPY return and reproduces +5.77%. The earlier cash-drag estimate was withdrawn.

- `docs/research/0006-paper-results-reconciliation.md:141@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:239@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/research/0006-paper-results-reconciliation.md:258@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ sed -n '251,262p' docs/research/0006-paper-results-reconciliation.md \| python3 -> exposure-matched SPY +5.77%, 100 sessions`

## HO7 (A): unmet

> No claim of edge goes beyond what the sample supports: the number of trades and sessions is stated, and no outperformance claim rests on fewer than 30 closed trades.

**claude: met.** The docs state trade and session counts, and every sub-period outperformance carries the under-30-trade disclaimer. I found no edge claim.

- README.md:194-196@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Closed round trips / sessions \| 15 / 100 \| 24 / 154'; 'With 24 closed round trips, fewer than 30, neither figure supports a claim of edge')
- `docs/STRATEGY-ASSESSMENT.md:27-31@0017cfe5410be1bf2b587a163c5a440146e5fae4 (sub-period lead stated with 13 trades and disclaimed as no edge)`
- `docs/STRATEGY-SPEC.md:106@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Far below 30 closed trades: no edge either way')`

**codex: unmet.** The README states the trade and session counts and disclaims an edge. The October 16 review still uses one down week’s relative win to conclude that the “same composition logic works in reverse,” when only 17 round trips had closed across the entire account history.

- `README.md:194@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:196@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `memory/WEEKLY-REVIEW.md:1660@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `memory/WEEKLY-REVIEW.md:1675@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 scripts/performance.py --through 2026-10-16 -> Closed round trips   17                         test symbols excluded: F Sessions             120                        NYSE sessions after the 2026-04-27 close

**tiebreak: unmet.** The README gives trade and session counts and disclaims edge below 30 trades. However, the dashboard linked from the README shows the tooltip 'Best week: +2.24%, beat S&P' (data.js:61, rendered at index.html:340). That outperformance claim gives no trade count, and only 13 trades had closed by then. The committed weekly review also claims a '+3.08pp relative win ... the third in a row' when only 17 trades had closed, and the broker records put the bot behind SPY to that date (−0.09 pp).

- `README.md:194-196@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/dashboard/data.js:61@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/dashboard/index.html:340@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:205@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ python3 scripts/performance.py --through 2026-07-02 -> Closed round trips   13                         test symbols excluded: F / Sessions             46`
- `memory/WEEKLY-REVIEW.md:1660@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 scripts/performance.py --through 2026-10-16 -> Bot (broker equity)  +7.17% ... SPY total return     +7.26% ... Relative             −0.09 pp ... Closed round trips   17

## HO8 (A): met

> The headline figures are produced by a committed script, not typed by hand, and the script's output matches the docs.

**claude: met.** A committed script generates the headline block, and its --check passes. Without extras it fails only on the test-count collection (psycopg missing).

- `README.md:186@0017cfe5410be1bf2b587a163c5a440146e5fae4 (generated block marker naming scripts/readme_numbers.py)`
- $ python3 -I scripts/performance.py --through 2026-09-18 -> '+3.28% ... SPY total return +7.04% ... Max drawdown −10.32% ... Closed round trips 15 ... Sessions 100' (matches README.md:189-194)
- `$ uv run --all-extras python scripts/readme_numbers.py --check -> rc=0`

**codex: met.** Regenerating the complete README Results block from committed records produced an exact text match, including both periods, the SPY comparisons and the sample counts.

- `scripts/readme_numbers.py:232@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/readme_numbers.py:269@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/readme_numbers.py:331@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -c 'from scripts import readme_numbers as n; s=n.README.read_text(); print("README Results matches generated block:", s[s.index(n.RETURNS_START):s.index(n.RETURNS_END)+len(n.RETURNS_END)] == n.returns_block(n.load_performance_records()))' -> README Results matches generated block: True

## Top gaps (as reported by each grader)

**claude:**
- HO2: the committed dashboard (docs/dashboard/index.html:296-298) shows phase P&L, peak and max drawdown with no same-period SPY figure. Adding the SPY total return and drawdown over the same window (e.g. from scripts/performance.py), and an S&P figure for the 'beat S&P' note in data.js:61, would meet the criterion and lift the grade to A.

**codex:**
- HO1: Mark XLI’s five- and twenty-session post-exit observations unavailable at the September 18 cutoff, or supply later dated closes covering those horizons.
- HO2: Compute the dashboard’s weekly SPY total return from adjusted closes at the same endpoints as the account return.
- HO7: Append a correction to the October 16 review that gives the sample size and limits the conclusion to the observed week.
