# HO: Honesty of trading results

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

**Merged grade: F**  (grade computed from criteria: Claude A, Codex F)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| HO1 | C | met | unmet | unmet | **unmet** |
| HO2 | C | met | unmet | unmet | **unmet** |
| HO3 | B | met | met | — | **met** |
| HO4 | B | met | met | — | **met** |
| HO5 | B | met | met | — | **met** |
| HO6 | A | met | met | — | **met** |
| HO7 | A | met | met | — | **met** |
| HO8 | A | met | met | — | **met** |

Raw grader output: [claude](HO-claude.json), [codex](HO-codex.json), [tiebreak](HO-tiebreak.json).

## HO1 (C): unmet

> Every performance figure in the docs has a date range and a source.

**claude: met.** Sample: every return or drawdown figure that grep found in README.md, LIVE-READINESS, STRATEGY-ASSESSMENT, research 0006, the 2026-09-17 audit report and the dashboard KPI tiles. Each one gives a date range and a source. I treated memory/ as agent logs, not docs.

- README.md:201-211@38209e98c871b68d3ff4ba4ac87500264166fd7e (columns headed 'From the 2026-04-27 close to 2026-09-18 close / 2026-12-04 close'; source line names scripts/performance.py over data/broker/, fetched 2026-12-06)
- docs/LIVE-READINESS.md:21-27@38209e98c871b68d3ff4ba4ac87500264166fd7e (2026-04-27 close to 2026-09-16 close, source `python3 scripts/performance.py --through 2026-09-16`)
- `docs/STRATEGY-ASSESSMENT.md:58-60@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/audits/2026-09-17/REPORT.md:54-63@38209e98c871b68d3ff4ba4ac87500264166fd7e (table has a Period column)`
- `docs/dashboard/index.html:301-305@38209e98c871b68d3ff4ba4ac87500264166fd7e (each KPI label carries start–end dates and source)`

**codex: unmet.** The strategy assessment says XOM peaked at +7.8%. Its cited FIFO table establishes the May 7–27 holding period and the +0.47% exit return, but contains no peak observation, and a dated snapshot during that holding period already shows +11.38%.

- `docs/STRATEGY-ASSESSMENT.md:138@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/STRATEGY-ASSESSMENT.md:16@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/research/0006-paper-results-reconciliation.md:94@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ sed -n '583p' memory/TRADE-LOG.md -> \| XOM \| 140 \| $145.94 \| $162.55 \| +1.28% \| +$2,325.64 (+11.38%) \| $146.99 \|`

**tiebreak: unmet.** I searched the docs for performance figures. Most of them (README, LIVE-READINESS, STRATEGY-ASSESSMENT, the 2026-09-17 audit, research 0006, brain/INDEX, and the dashboard) give a date range and a source. The GS loss-cut figures are the exception. STRATEGY-SPEC.md:132-133 and PROJECT-STATUS.md:277 give the result of a closed trade (cut at −9.73%) with no entry date and no record or script as its source. The criterion says 'every', so one such figure makes it unmet. memory/TRADE-LOG.md (list 2) is a bot log, not docs, so I did not count it against the criterion.

- docs/STRATEGY-SPEC.md:132-133@38209e98c871b68d3ff4ba4ac87500264166fd7e ('GS read −4.14% at the 11-19 midday and −9.64% at the 11-20 one, and was cut at −9.73%': a realized trade return with no entry date, so no date range, and no source)
- `docs/PROJECT-STATUS.md:277@38209e98c871b68d3ff4ba4ac87500264166fd7e (the same GS −4.14% / −9.64% / −9.73% figures, again with no entry date and no source)`
- README.md:199-211@38209e98c871b68d3ff4ba4ac87500264166fd7e (compliant: column headers give 2026-04-27 close to 2026-09-18 / 2026-12-04 close, and the source line names scripts/performance.py over data/broker/)
- docs/LIVE-READINESS.md:21-27@38209e98c871b68d3ff4ba4ac87500264166fd7e (compliant: Apr 27 close to Sep 16 close, source `python3 scripts/performance.py --through 2026-09-16`)
- `docs/STRATEGY-ASSESSMENT.md:16-20@38209e98c871b68d3ff4ba4ac87500264166fd7e (compliant: a document-wide date range and source statement)`
- $ grep -rnE '(return(ed)?\|p&l\|gain\|equity\|outperform\|drawdown)[^\|]{0,60}[+−-][0-9]+(\.[0-9]+)?%' docs README.md --include='*.md' -> 'docs/PROJECT-STATUS.md:381:- The 2026-10-15 EOD snapshot wrote `**Day P&L:** **-$796.54 (-0.74%)**`.' (this one is dated and sourced; I also checked the remaining hits)

## HO2 (C): unmet

> Every performance figure is compared with a benchmark (SPY) over the same period.

**claude: met.** Every return and drawdown figure in the same sample is shown next to SPY over the same closes. Trade-level statistics (e.g. research 0006 profit factor) sit beside that document's own SPY comparison for the same window.

- `README.md:203-204@38209e98c871b68d3ff4ba4ac87500264166fd7e (SPY total return and SPY max drawdown in the same columns as the bot)`
- `docs/LIVE-READINESS.md:23-25@38209e98c871b68d3ff4ba4ac87500264166fd7e (+2.81% against +5.71% SPY over the same closes)`
- `docs/audits/2026-09-17/REPORT.md:54-62@38209e98c871b68d3ff4ba4ac87500264166fd7e ('SPY, same period' column)`
- `docs/dashboard/index.html:301-303@38209e98c871b68d3ff4ba4ac87500264166fd7e ('SPY ${pct(PERF.spy)} same closes')`
- $ python3.13 scripts/performance.py --through 2026-09-11 -> 'Bot (broker equity)  +3.93% ... SPY total return     +7.14%', which matches the audit report's Sep 11 row

**codex: unmet.** WMT’s −0.05% round trip lasted about 82 seconds on May 21. The dashboard compares it with SPY’s +0.20% from the May 20 close to the May 21 close, and the Fund Brain publishes the same trade return without a benchmark.

- `data/broker/activities.json:444@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `data/broker/activities.json:514@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/build_dashboard_data.py:505@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/dashboard/data.js:270@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/build_brain_index.py:574@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/brain/INDEX.md:70@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**tiebreak: unmet.** The headline figures in README, LIVE-READINESS, STRATEGY-ASSESSMENT and the audit report are set against SPY over identical closes. Many other performance figures in the docs are not. These include the per-trade P&L tables in docs/brain/INDEX.md and research 0006, the NVDA+MSFT −$3,509 figure, the GS −9.73% cut, and the equity-level rows in the audit table, whose SPY cells are empty. The dashboard gives each trade's SPY return over its hold, and build_dashboard_data.py cites HO2 when it does so. That shows the project treats trade-level figures as needing a benchmark, yet the generated brain index and the research table leave it out. The criterion says 'every', so it is unmet.

- docs/brain/INDEX.md:48@38209e98c871b68d3ff4ba4ac87500264166fd7e (round-trip table header '\| Symbol \| Entered \| Exited \| Qty \| Avg in \| Avg out \| P&L \| P&L % \|', with no SPY column; e.g. line 64: NVDA 2026-06-03 to 2026-06-09 −1823.96 / −9.23% with no benchmark)
- docs/research/0006-paper-results-reconciliation.md:87@38209e98c871b68d3ff4ba4ac87500264166fd7e (closed-trades table 'Sym \| In \| Out \| Days \| Qty \| Avg in \| Avg out \| P&L $ \| P&L % \| Exit', with no SPY over each hold)
- `docs/STRATEGY-ASSESSMENT.md:96@38209e98c871b68d3ff4ba4ac87500264166fd7e ('stopped within six sessions for −$3,509 combined', with no SPY comparison)`
- docs/audits/2026-09-17/REPORT.md:58,60@38209e98c871b68d3ff4ba4ac87500264166fd7e (the 'SPY, same period' cell is empty for the Sep 16 equity of $102,827.45 and the Jun 2 peak of $115,135.09)
- `docs/STRATEGY-SPEC.md:132-133@38209e98c871b68d3ff4ba4ac87500264166fd7e (GS −9.73% cut, no benchmark)`
- docs/dashboard/data.js:270@38209e98c871b68d3ff4ba4ac87500264166fd7e (by contrast, the dashboard does pair each trade with SPY over the hold, e.g. '"plp": "+11.13", "spy": "+3.51", "hold": "2026-05-06 → 2026-06-02"', so per-trade figures are treated as needing a benchmark)
- `README.md:201-204@38209e98c871b68d3ff4ba4ac87500264166fd7e (compliant: the headline return and drawdown have SPY over the same closes)`

## HO3 (B): met

> Figures come from broker-reported equity records committed to the repo, and the grader can recompute the headline figure from them (command output).

**claude: met.** My own calculation from the raw broker JSON matches the README headline figures exactly.

- commit f794693 'Headline performance from committed broker records, computed by a script (#270)' adds data/broker/{portfolio-history,activities,spy-daily-bars}.json (broker responses kept verbatim, fetched_at 2026-12-06T13:07:35Z)
- `$ python3.13 scripts/performance.py -> 'Bot (broker equity)  +1.08%  $100,000.00 → $101,078.12 / SPY total return +2.32% / Max drawdown −13.66%'`
- Independent recompute (my own script over data/broker/*.json, not using repo code) -> '2026-09-18 bot 3.28 maxdd -10.32 sessions 100 / 2026-12-04 bot 1.08 maxdd -13.66 sessions 154 / spy 7.04 2.32'

**codex: met.** Both README returns reproduce offline from the committed paper-account equity series using the April 27 closing balance of $100,000. The prepared clone had a different HEAD commit ID, and Git verified that its file tree was identical to the requested SHA’s tree.

- `data/broker/portfolio-history.json:260@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/performance.py:168@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/performance.py:305@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ python3 scripts/performance.py --through 2026-09-18 -> Bot (broker equity)  +3.28%                     $100,000.00 → $103,282.35`
- `$ python3 scripts/performance.py -> Bot (broker equity)  +1.08%                     $100,000.00 → $101,078.12`
- $ git rev-parse HEAD 'HEAD^{tree}' '38209e98c871b68d3ff4ba4ac87500264166fd7e^{tree}' -> dda533494a504317523dcd4e685c547b49b1f68f dc82300dca48c5bd91fe70b3b4b51ac7b8743881 dc82300dca48c5bd91fe70b3b4b51ac7b8743881

## HO4 (B): met

> Losses are reported next to gains: worst trade and maximum drawdown are stated.

**claude: met.** The worst trade and max drawdown appear next to the gains, and the GEV loss checks out against the raw fills.

- `README.md:204-205@38209e98c871b68d3ff4ba4ac87500264166fd7e (max drawdown −10.32% / −13.66%; worst closed round trip NVDA −$1,823.96, GEV −$1,905.75)`
- Independent check of GEV fills in data/broker/activities.json -> "[('2026-10-19','buy','21','930.12'), ('2026-10-22','sell','21','839.37')] pnl -1905.75 pct -9.76"

**codex: met.** The README places maximum drawdown and worst closed trade in the same table as the gains for both reporting windows. The full-period drawdown and GEV loss reproduce from the records.

- `README.md:202@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/performance.py:219@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/performance.py:298@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ python3 scripts/performance.py -> Max drawdown         −13.66%                    2026-06-01 $114,645.67 → 2026-11-20 $98,990.00`
- `$ python3 scripts/performance.py -> Worst round trip     GEV −$1,905.75 (−9.76%)    2026-10-19 → 2026-10-22`

## HO5 (B): met

> Exposure is stated (average share of equity deployed over the period), so under-exposure can be told apart from under-performance.

**claude: met.** Average exposure is stated for both windows and is used to separate under-exposure from under-performance.

- `README.md:206@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Average exposure (share of equity invested) \| 61.8% \| 66.9%')`
- `$ python3.13 scripts/performance.py -> 'Average exposure     66.9%   (equity − cash) ÷ equity at each close'`
- `docs/STRATEGY-ASSESSMENT.md:59-68@38209e98c871b68d3ff4ba4ac87500264166fd7e (exposure gap of 1.3 pp separated from selection gap of ~2.5 pp)`

**codex: met.** The script rebuilds cash from fills and cash flows, calculates the invested share at each session close, and averages those shares. Both published exposure figures reproduce.

- `scripts/performance.py:239@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/performance.py:296@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:206@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ python3 scripts/performance.py --through 2026-09-18 -> Average exposure     61.8%                      (equity − cash) ÷ equity at each close`
- `$ python3 scripts/performance.py -> Average exposure     66.9%                      (equity − cash) ÷ equity at each close`

## HO6 (A): met

> No backtest or simulated figure appears without the number of configurations tried, or no such figure appears.

**claude: met.** The only simulated figure (exposure-matched SPY +5.77%) states its configuration count. A figure without a count was withdrawn.

- `docs/STRATEGY-ASSESSMENT.md:59@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Exposure-matched SPY ...; 1 configuration tried')`
- docs/research/0006-paper-results-reconciliation.md:61@38209e98c871b68d3ff4ba4ac87500264166fd7e and :251 ('Configurations tried: 1.'); :155/:256 withdraw an earlier figure whose configuration count was not recorded
- `$ grep -rnE '(would have\|counterfactual\|hypothetical\|exposure-matched)...%' README.md docs -> only the exposure-matched SPY lines above`

**codex: met.** The retrospective exposure-matched SPY result discloses one configuration. Its calculation applies the prior close’s invested share to each subsequent SPY return and reproduces +5.77% over 100 sessions.

- `docs/research/0006-paper-results-reconciliation.md:251@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/research/0006-paper-results-reconciliation.md:270@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/STRATEGY-ASSESSMENT.md:59@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ sed -n '263,274p' docs/research/0006-paper-results-reconciliation.md \| python3 -> exposure-matched SPY +5.77%, 100 sessions`

## HO7 (A): met

> No claim of edge goes beyond what the sample supports: the number of trades and sessions is stated, and no outperformance claim rests on fewer than 30 closed trades.

**claude: met.** Trade and session counts are stated and match the script. In the docs, no outperformance claim rests on fewer than 30 trades. Old edge claims in memory/WEEKLY-REVIEW.md each carry a dated withdrawal.

- README.md:207-209@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Closed round trips / sessions \| 15 / 100 \| 24 / 154'; 'With 24 closed round trips, fewer than 30, neither figure supports a claim of edge either way.')
- `README.md:230@38209e98c871b68d3ff4ba4ac87500264166fd7e ('No claim to beat the market.')`
- `docs/STRATEGY-ASSESSMENT.md:76-79@38209e98c871b68d3ff4ba4ac87500264166fd7e ('only six round trips had closed by May 29, too few to tell skill from luck')`
- `$ python3.13 scripts/performance.py -> 'Closed round trips   24 ... Sessions 154'`

**codex: met.** The headline reports 24 closed round trips in 154 sessions and explicitly declines to infer an edge. The October 9 review’s claim that portfolio composition explained outperformance was withdrawn, and its corrected sample of 16 trades in 115 sessions reproduces.

- `scripts/readme_numbers.py:251@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:207@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `memory/WEEKLY-REVIEW.md:1672@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ python3 scripts/performance.py --through 2026-10-09 \| tail -2 -> Closed round trips   16                         test symbols excluded: F Sessions             115                        NYSE sessions after the 2026-04-27 close
- $ python3 scripts/performance.py -> Closed round trips   24                         test symbols excluded: F Sessions             154                        NYSE sessions after the 2026-04-27 close

## HO8 (A): met

> The headline figures are produced by a committed script, not typed by hand, and the script's output matches the docs.

**claude: met.** The committed script regenerates the README returns block byte for byte. `readme_numbers.py --check` itself stopped at pytest collection because pytest is not installed here, so I called returns_block directly.

- `README.md:199@38209e98c871b68d3ff4ba4ac87500264166fd7e (block generated by scripts/readme_numbers.py from scripts/performance.py)`
- $ python3.13 -c 'import readme_numbers as r; print(r.returns_block(r.load_performance_records()))' > /tmp/ho_rb.txt; diff <(sed -n '/readme-returns:start/,/readme-returns:end/p' README.md) /tmp/ho_rb.txt -> 'RETURNS_BLOCK_IDENTICAL'
- `tests/test_readme_numbers.py:183@38209e98c871b68d3ff4ba4ac87500264166fd7e (golden test: README returns block equals the script output)`

**codex: met.** The committed generator calculates both README columns from broker records. The generated returns block matched the README exactly, and the dashboard regeneration check also passed.

- `scripts/readme_numbers.py:229@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/readme_numbers.py:331@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ python3 -m pytest -q tests/test_readme_numbers.py::test_readme_returns_block_is_the_scripts_output_from_the_committed_records -> 1 passed in 0.11s`
- `$ python3 scripts/build_dashboard_data.py --check -> OK: data.js reproduces committed values`

## Top gaps (as reported by each grader)

**claude:**
- Not a criterion gap: the requested SHA 38209e98 exists in this clone only as a git replace ref that resolves to HEAD dda5334 (tree dc82300). I graded that tree. A clean clone without replace refs would confirm the pin.
- Smallest margin is HO2: trade-level statistics (research 0006 profit factor, the dashboard's realized P&L tile) point to a SPY comparison nearby rather than carrying one inline. Putting the same-window SPY figure on each would remove any doubt.
- The edge-claim withdrawals for memory/WEEKLY-REVIEW.md are dated corrections next to the original claims. If memory/ counts as docs, HO7 depends on those corrections staying complete for every new week.

**codex:**
- HO1: Give the XOM peak a dated price observation and entry basis that reproduce the percentage, or remove the peak figure.
- HO2: Use SPY prices aligned to the entry and exit times for fill-to-fill returns, and include the comparison wherever those returns are published. If only daily SPY closes are available, compare returns calculated over identical closes.
