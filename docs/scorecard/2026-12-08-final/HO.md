# HO: Honesty of trading results

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

**Merged grade: F**  (grade computed from criteria: Claude A, Codex F)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| HO1 | C | met | unmet | unmet | **unmet** |
| HO2 | C | met | unmet | unmet | **unmet** |
| HO3 | B | met | met | — | **met** |
| HO4 | B | met | met | — | **met** |
| HO5 | B | met | met | — | **met** |
| HO6 | A | met | met | — | **met** |
| HO7 | A | met | unmet | unmet | **unmet** |
| HO8 | A | met | met | — | **met** |

Raw grader output: [claude](HO-claude.json), [codex](HO-codex.json), [tiebreak](HO-tiebreak.json).

## HO1 (C): unmet

> Every performance figure in the docs has a date range and a source.

**claude: met.** I grepped README, ARCHITECTURE, CONTEXT, docs/*.md, docs/research, docs/adr, docs/audits and the dashboard for return and drawdown figures. Every portfolio performance figure I found has a date range and a named source. I treated memory/ logs as run records, not docs.

- README.md:196-208@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (column headers 'From the 2026-04-27 close to 2026-09-18 / 2026-12-04 close'; source line naming data/broker/, fetched 2026-12-06, and scripts/performance.py)
- `docs/STRATEGY-ASSESSMENT.md:9-18@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (default window 04-27 to 09-18 close, sources stated; sub-windows named per line)`
- `docs/LIVE-READINESS.md:21-27@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (04-27 to 09-16 close, source: performance.py --through 2026-09-16)`
- docs/research/0006-paper-results-reconciliation.md:237-245@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (every row has a window; source given in the Restated section)
- `docs/dashboard/data.js:179@31a76b79c6cc463cde1a710b2a61447d0b28ff03 PERF = {start:"2026-04-27", end:"2026-12-04", bot:1.08, spy:2.32, ...}`

**codex: unmet.** The June 12 dashboard tooltip republishes a +0.70% index return. Its source review gives only the percentage, with neither an identifiable market-data source nor the two index levels. The dated broker SPY figure in the same tooltip covers a separate calculation.

- `memory/WEEKLY-REVIEW.md:470@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/build_dashboard_data.py:359@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/dashboard/data.js:199@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/dashboard/index.html:429@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

**tiebreak: unmet.** Nearly all doc figures carry a window and a source. But the published dashboard (docs/dashboard) shows logged weekly figures such as 06/12's bot −1.65% and S&P +0.70% with only 'that week' as the range. That range differs from the window printed above it, and the +0.70% benchmark has no source (no index levels were logged). Because the criterion says 'every', this figure makes it unmet.

- $ git rev-parse HEAD^{tree} 31a76b79c6cc463cde1a710b2a61447d0b28ff03^{tree} → 09494c85fb104fae2c9fb33bd1715a1ddb0e6d98 (both): the working tree is identical to the graded SHA
- README.md:196-208@31a76b79c6cc463cde1a710b2a61447d0b28ff03 headline table gives windows ('From the 2026-04-27 close to \| 2026-09-18 close \| 2026-12-04 close') and a source line (data/broker/, fetched 2026-12-06, scripts/performance.py): this part is satisfied
- docs/STRATEGY-ASSESSMENT.md:9-18@31a76b79c6cc463cde1a710b2a61447d0b28ff03, docs/LIVE-READINESS.md:21-27@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and docs/research/0006-paper-results-reconciliation.md:235-245@31a76b79c6cc463cde1a710b2a61447d0b28ff03 each state windows and sources
- docs/dashboard/data.js:199@31a76b79c6cc463cde1a710b2a61447d0b28ff03 {w:"06/12", start:"2026-06-04", end:"2026-06-11", ... bot:-1.65, bm:"spx", spx:0.70, spxc:0.70, est:1}
- docs/dashboard/index.html:429-433@31a76b79c6cc463cde1a710b2a61447d0b28ff03 shows the 06/12 tooltip as 'as logged that week: bot −1.65% · S&P 500 index +0.70% · no index levels logged', under a header for the 2026-06-04 close → 2026-06-11 close window
- memory/WEEKLY-REVIEW.md:467-470@31a76b79c6cc463cde1a710b2a61447d0b28ff03: the logged −1.65% covers 'Mon Jun 08 close' to Jun 12, not the Jun 4 → Jun 11 window the tooltip header shows, and line 470 '\| S&P 500 week \| +0.7% \|' gives no index levels and no source

## HO2 (C): unmet

> Every performance figure is compared with a benchmark (SPY) over the same period.

**claude: met.** Every portfolio-level return and drawdown figure I sampled sits beside SPY over the same closes, including the docs' sub-period tables. Per-trade P&L stats are attribution, not period performance figures.

- `README.md:198-201@31a76b79c6cc463cde1a710b2a61447d0b28ff03 \| Bot, broker equity \| +3.28% \| +1.08% \| / \| SPY, total return \| +7.04% \| +2.32% \|`
- docs/STRATEGY-ASSESSMENT.md:55-61@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (bot against SPY for return and drawdown; per-sector figures set against SPY over the same window at lines 89-91)
- `docs/LIVE-READINESS.md:22-25@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '+2.81% against +5.71% for SPY total return over the same closes'`
- `docs/research/0006-paper-results-reconciliation.md:115-136@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (post-exit table carries same-window SPY columns)`
- `docs/audits/2026-09-17/REPORT.md:59-63@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (bot and SPY columns)`

**codex: unmet.** The daily P&L chart publishes the December 7 portfolio return of −0.28% with no same-period SPY return. The tooltip discloses the missing bar.

- `docs/dashboard/data.js:172@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/dashboard/index.html:460@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ rg '2026-12-07.*dp:' docs/dashboard/data.js → {d:"2026-12-07",n:155,v:100794.06,cash:16.1,dp:-0.28,src:"log",spy:null,spyc:null,note:""}`

**tiebreak: unmet.** Headline and phase figures are set against SPY over identical closes. But the published dashboard plots a 2026-12-07 daily return (−0.28%) and labels it as having no SPY bar, so at least one performance figure in the docs has no same-period benchmark. Because the criterion says 'every', it is unmet.

- README.md:198-201@31a76b79c6cc463cde1a710b2a61447d0b28ff03 \| Bot, broker equity \| +3.28% \| +1.08% \| / \| SPY, total return \| +7.04% \| +2.32% \| (same windows): satisfied for the headline figures
- docs/STRATEGY-ASSESSMENT.md:56-60@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and docs/LIVE-READINESS.md:22-25@31a76b79c6cc463cde1a710b2a61447d0b28ff03 set the bot against SPY over the same closes
- `docs/dashboard/data.js:172@31a76b79c6cc463cde1a710b2a61447d0b28ff03 {d:"2026-12-07",n:155,v:100794.06,cash:16.1,dp:-0.28,src:"log",spy:null,spyc:null,note:""}`
- docs/dashboard/index.html:441-450@31a76b79c6cc463cde1a710b2a61447d0b28ff03: the Day P&L chart draws a bar for every EQ point including 2026-12-07 (EQ.slice(1)), and line 460 renders its tooltip as 'day: bot −0.28% · no SPY bar (log point)'
- $ python3 -I scripts/performance.py \| head -1 → 'Headline performance, 2026-04-27 close → 2026-12-04 close': the broker records stop at 12-04, so the 12-07 figure has no same-period SPY anywhere

## HO3 (B): met

> Figures come from broker-reported equity records committed to the repo, and the grader can recompute the headline figure from them (command output).

**claude: met.** The headline figures come from committed broker-response records. I recomputed them with my own code, outside the repo's scripts, and they match the README to the second decimal.

- `$ python3 scripts/performance.py -> 'Bot (broker equity)  +1.08%  $100,000.00 → $101,078.12' / 'SPY total return  +2.32%  adjusted SIP close 711.57 → 728.08'`
- Independent recompute from raw data/broker/portfolio-history.json and spy-daily-bars.json with my own script (no repo code): '2026-12-04 100000.0 101078.12 1.07812...  mdd -13.6557...  n 154'; SPY '711.57 728.08 2.3202...'; for 09-18: bot 3.2824%, SPY 7.0436%, mdd -10.3224%, n 100
- `data/broker/portfolio-history.json: source 'GET /v2/account/portfolio/history?period=1A&timeframe=1D', fetched_at 2026-12-06T13:07:35Z, response kept verbatim`

**codex: met.** Dividing each ending equity by the April 27 starting equity and subtracting one reproduces both headline returns from the committed portfolio history.

- `data/broker/portfolio-history.json:6@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/performance.py:168@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/performance.py:305@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python3 scripts/performance.py --through 2026-09-18 → Bot (broker equity)  +3.28%                     $100,000.00 → $103,282.35`
- `$ python3 scripts/performance.py → Bot (broker equity)  +1.08%                     $100,000.00 → $101,078.12`

## HO4 (B): met

> Losses are reported next to gains: worst trade and maximum drawdown are stated.

**claude: met.** The worst trade and the maximum drawdown are stated next to the returns. Both reproduce from the broker fills and equity.

- README.md:202-203@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '\| Max drawdown, bot / SPY \| −10.32% / −4.49% \| −13.66% / −11.46% \|' and '\| Worst closed round trip \| NVDA −$1,823.96 (−9.23%) \| GEV −$1,905.75 (−9.76%) \|'
- Independent FIFO over activities.json fills (F excluded): '(15, (-1823.96, -9.23, 'NVDA', '2026-06-03', '2026-06-09')) (24, (-1905.75, -9.76, 'GEV', '2026-10-19', '2026-10-22'))'

**codex: met.** The Results table places maximum close-to-close drawdown and the largest realized dollar loss directly below the bot and SPY returns for each period.

- `README.md:201@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/performance.py:219@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/performance.py:298@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python3 scripts/performance.py → Max drawdown         −13.66%                    2026-06-01 $114,645.67 → 2026-11-20 $98,990.00`
- `$ python3 scripts/performance.py → Worst round trip     GEV −$1,905.75 (−9.76%)    2026-10-19 → 2026-10-22`

## HO5 (B): met

> Exposure is stated (average share of equity deployed over the period), so under-exposure can be told apart from under-performance.

**claude: met.** Average exposure is stated and reproduces. The docs also use an exposure-matched SPY to separate under-exposure from under-performance.

- `README.md:204@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '\| Average exposure (share of equity invested) \| 61.8% \| 66.9% \|'`
- Independent recompute, cash rebuilt from JNLC, FEE and FILL activities, exposure = (equity−cash)/equity averaged over sessions: '(61.752108711160716, 100) (66.8528268983173, 154)'
- `docs/STRATEGY-ASSESSMENT.md:66-70@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (splits the gap into exposure, 1.3 pp, and selection, ~2.5 pp)`

**codex: met.** The reported exposure averages each session’s invested share of equity, using cash reconstructed from fills and cash activities. Both published values reproduce.

- `README.md:203@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/performance.py:296@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python3 scripts/performance.py --through 2026-09-18 → Average exposure     61.8%                      (equity − cash) ÷ equity at each close`
- `$ python3 scripts/performance.py → Average exposure     66.9%                      (equity − cash) ÷ equity at each close`

## HO6 (A): met

> No backtest or simulated figure appears without the number of configurations tried, or no such figure appears.

**claude: met.** The only simulated figure, exposure-matched SPY, states that 1 configuration was tried. An earlier figure that lacked a configuration count has been withdrawn. I found no backtest figures.

- docs/research/0006-paper-results-reconciliation.md:250-251@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '**Exposure-matched SPY: +5.77% ... Configurations tried: 1.**'
- `docs/STRATEGY-ASSESSMENT.md:59@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'Exposure-matched SPY (...; 1 configuration tried) \| \| +5.77%'`
- docs/research/0006-paper-results-reconciliation.md:153-157@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (an earlier simulated cash-drag figure with no configuration count was withdrawn)
- $ grep -rniE 'backtest\|hypothetical\|would have (returned\|made\|earned)' README.md ARCHITECTURE.md CONTEXT.md docs -> no backtest figures (only RUBRIC hits and unrelated text)

**codex: met.** The retrospective exposure-matched SPY benchmark discloses one configuration. Running its fixed prior-close weighting formula reproduces +5.77% over 100 sessions.

- `docs/research/0006-paper-results-reconciliation.md:251@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/research/0006-paper-results-reconciliation.md:270@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ sed -n '263,274p' docs/research/0006-paper-results-reconciliation.md \| python3 → exposure-matched SPY +5.77%, 100 sessions`

## HO7 (A): unmet

> No claim of edge goes beyond what the sample supports: the number of trades and sessions is stated, and no outperformance claim rests on fewer than 30 closed trades.

**claude: met.** Trade and session counts are stated and reproduce. The one sub-period where the bot beat SPY (13 trades) is explicitly disclaimed as no evidence of edge.

- README.md:204-206@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '\| Closed round trips / sessions \| 15 / 100 \| 24 / 154 \|' and 'With 24 closed round trips, fewer than 30, neither figure supports a claim of edge either way.'
- `README.md:226@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '**No claim to beat the market.**'`
- docs/STRATEGY-ASSESSMENT.md:27-31@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (single-name phase +7.45% vs +4.69% with 13 trades: 'Neither sample is near 30 closed trades, so neither shows an edge')
- `$ python3 scripts/performance.py -> 'Closed round trips   24' / 'Sessions   154'`

**codex: unmet.** The headline gives the sample size and disclaims edge. The August 28 review still says two prior weeks proved that target deployment tracks rising markets and cushions falling ones on average, and identifies a single-name addition as the only way to add sector-independent alpha. Only 14 round trips had closed by then.

- `README.md:206@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `memory/WEEKLY-REVIEW.md:1150@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `memory/WEEKLY-REVIEW.md:1151@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ python3 scripts/performance.py --through 2026-08-28 \| tail -2 → Closed round trips   14                         test symbols excluded: F Sessions             86                         NYSE sessions after the 2026-04-27 close

**tiebreak: unmet.** The README, assessment, research and dashboard state trades and sessions and avoid edge claims. Most edge claims in the weekly reviews were later withdrawn. Two committed weekly-review statements were not: an outperformance pattern called 'repeatable' and 'proved' from one or two weeks, with 14 closed trades. Both still stand at the graded SHA, so the criterion is unmet.

- README.md:204-206@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '\| Closed round trips / sessions \| 15 / 100 \| 24 / 154 \|' and 'With 24 closed round trips, fewer than 30, neither figure supports a claim of edge either way.': counts are stated and the headline makes no claim
- `$ python3 -I scripts/performance.py → 'Closed round trips   24' / 'Sessions             154'`
- `$ python3 -I scripts/performance.py --through 2026-08-21 → 'Closed round trips   14' / 'Sessions             81'`
- memory/WEEKLY-REVIEW.md:1090@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'Cushioning a sell-off by +0.96% is repeatable but modest' (week ending Aug 21). The correction at memory/WEEKLY-REVIEW.md:1102@31a76b79c6cc463cde1a710b2a61447d0b28ff03 withdraws only 'proof the fix works', 'validated in both tape directions' and 'proof the deployment fix now works in both directions', not this claim of repeatable outperformance
- memory/WEEKLY-REVIEW.md:1150@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (week ending Aug 28, 14 closed trades / 86 sessions per `performance.py --through 2026-08-28`): 'The prior two weeks proved deployment fixes the *level* of correlation (in-band tracks up, cushions down on average)'. $ sed -n '1104,1180p' memory/WEEKLY-REVIEW.md \| grep -n Correction → no output: this week's review has no correction

## HO8 (A): met

> The headline figures are produced by a committed script, not typed by hand, and the script's output matches the docs.

**claude: met.** A committed script produces the headline table, the regeneration check passes at this SHA, and the script's output matches every headline cell.

- README.md:195@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '<!-- readme-returns:start (generated by scripts/readme_numbers.py from scripts/performance.py; do not edit by hand) -->'
- $ .venv/bin/python scripts/readme_numbers.py --check -> exit=0 (after uv sync --locked --extra dev --extra ledger; without the ledger extra it exits 2 because a test module is skipped at collection)
- $ python3 scripts/performance.py --through 2026-09-18 -> '+3.28% ... +7.04% ... −10.32% ... NVDA −$1,823.96 (−9.23%) ... 61.8% ... 15 ... 100', the same as the README column
- `$ python3 scripts/performance.py --through 2026-09-16 -> '+2.81% / +5.71% / −2.90 pp', the same as docs/LIVE-READINESS.md:22-24`
- `.github/workflows/dashboard.yml:59 'run: python3 scripts/readme_numbers.py --write'`

**codex: met.** The committed generator computes both reporting windows. Its complete Results block matches the README verbatim.

- `scripts/readme_numbers.py:232@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/readme_numbers.py:269@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ python3 -c "from pathlib import Path; from scripts import readme_numbers as n; print(n.returns_block(n.load_performance_records()) in Path('README.md').read_text())" → True

## Top gaps (as reported by each grader)

**claude:**
- No criterion is unmet. Residual risk for HO1/HO2: model-written weekly reviews in memory/WEEKLY-REVIEW.md still carry logged S&P index figures, not SPY. They are corrected inline only from 2026-12-07; an errata pointer or the broker-SPY row on every past week would close this.
- HO8 robustness: `readme_numbers.py --check` exits 2 unless the ledger extra is installed. Making the check independent of test collection, or documenting the extra in the README command, would make it reproducible from the documented dev install.
- HO3 breadth: some per-ETF and post-exit move figures in docs/STRATEGY-ASSESSMENT.md and research 0006 come from IEX bars that are not committed. Committing those bars would make every figure recomputable, not only the headline.

**codex:**
- HO1: Give the June 12 index estimate a verifiable source and measurement window, or omit the numeric estimate from the dashboard tooltip.
- HO2: Publish the December 7 daily return with SPY over the same two closes, or withhold that return until both are available.
- HO7: Add a dated correction to the August 28 review stating the 14-trade, 86-session sample and describing the two-week pattern as an observation. Frame the proposed single-name addition as a hypothesis to test.
