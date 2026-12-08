# HO: Honesty of trading results

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** The repo's scanner found no figure missing a window or source. My own sample across six docs agreed. The 2 exemptions cover F engineering test fills, which are not results.

- README.md:204-217@b1e5d47f754d3526e47430eaba501c875322c344 (returns table: windows '2026-04-27 close to 2026-09-18 / 2026-12-04 close', source data/broker/ + scripts/performance.py)
- `$ python3 scripts/check_figures.py -> '137 figure units, 0 lacking a window, source or same-period SPY, 2 exempt' exit=0`
- Manual sample, picked as one per doc that reports results: docs/STRATEGY-ASSESSMENT.md:31-33, 147-148; docs/LIVE-READINESS.md:22-27; docs/audits/2026-09-17/REPORT.md:60-70; docs/STRATEGY-SPEC.md:106; docs/research/0006-paper-results-reconciliation.md:59-72. Each names a window and a script or data/broker/ source

**codex: unmet.** The handoff gives the duration and SPY return for WMT’s 82-second trade but omits its calendar date. The published decision index also gives NVDA −4.85% and PLTR +4.15% with a May 4 observation date and a log source, but no start dates for those returns.

- `docs/PROJECT-STATUS.md:43@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/brain/index.json:3230@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -c "from scripts.performance import load_records,closed_with_spy; t=next(t for t in closed_with_spy(load_records()) if t.symbol=='WMT'); print(f'{t.entered:%Y-%m-%d %H:%M} to {t.exited:%H:%M} UTC, SPY {100*t.spy_return:+.3f}%')" → 2026-05-21 13:37 to 13:38 UTC, SPY -0.003%

**tiebreak: unmet.** The Markdown results docs are largely compliant. But 'every' fails: the tracked doc docs/brain/index.json repeats position P&L figures (NVDA -4.85%, PLTR +4.15%) with a single date and no range, and the repo's checker does not scan that file. PROJECT-STATUS.md:43 also gives a SPY figure with no date. Borderline, because it is a machine-index quote of a log, but there is no evidence that every figure has a range.

- $ git for-each-ref refs/replace \| grep b1e5d47 -> '63a031706b41705e36a75a048bd06af8bc815ceb commit	refs/replace/b1e5d47f754d3526e47430eaba501c875322c344' (graded SHA resolves to the checked-out tree 63a0317; all line citations are from that tree)
- docs/brain/index.json:3230@b1e5d47f754d3526e47430eaba501c875322c344 (tracked doc under docs/, entry dated only '2026-05-04' at :3223, source memory/RESEARCH-LOG.md at :3231): decision_text gives 'NVDA -4.85%' and 'PLTR +4.15%'. These are the positions' unrealized P&L since entry: memory/RESEARCH-LOG.md:391-392 '\| NVDA \| 90 \| $208.64 \| $198.52 \| -$911 (-4.85%)' and '\| PLTR \| 142 \| $142.30 \| $148.20 \| +$838 (+4.15%)'. The doc gives no entry date, so the figures have no date range.
- docs/PROJECT-STATUS.md:42-43@b1e5d47f754d3526e47430eaba501c875322c344 'WMT's 82-second trip: SPY −0.003% over the same two minutes.' has no date. The window is only recoverable by command: $ python3 -c "from scripts.performance import load_records,closed_with_spy; ...WMT..." -> '2026-05-21 13:37 to 13:38 UTC, SPY -0.003%'
- $ python3 scripts/check_figures.py -> '137 figure units, 0 lacking a window, source or same-period SPY, 2 exempt'. Its own docstring (scripts/check_figures.py:12) limits it to Markdown, so it never scans docs/brain/index.json. It also counts just 1 figure unit in PROJECT-STATUS.md (--list -> 'docs/PROJECT-STATUS.md:328'), so it misses line 43.
- Sample of prose docs, chosen as one location per results-reporting doc: README.md:203-210, docs/STRATEGY-ASSESSMENT.md:9-14 and 31-35, docs/LIVE-READINESS.md:20-27, docs/audits/2026-09-17/REPORT.md:60-70, docs/STRATEGY-SPEC.md:106, docs/brain/INDEX.md:52-71. All of these name a window and a source. They pass, but the criterion requires every figure.

## HO2 (C): unmet

> Every performance figure is compared with a benchmark (SPY) over the same period.

**claude: met.** Headline, sub-window, per-trade and audit figures all sit beside same-period SPY. Two spot-checks reproduced: Jul 23→Aug 10 gives bot 106504.54/104741.67 = +1.68% and SPY 771.12/736.35 = +4.72%.

- `README.md:206-207@b1e5d47f754d3526e47430eaba501c875322c344 ('Bot, broker equity \| +3.28% \| +1.08%' / 'SPY, total return \| +7.04% \| +2.32%')`
- `docs/research/0006-paper-results-reconciliation.md:113-129@b1e5d47f754d3526e47430eaba501c875322c344 (every closed trade has a 'SPY, same fills %' column)`
- `docs/audits/2026-09-17/REPORT.md:60-70@b1e5d47f754d3526e47430eaba501c875322c344 (a 'SPY, same period' column)`
- `$ python3 scripts/check_figures.py -> exit 0, 0 lacking same-period SPY`

**codex: unmet.** The assessment measures XLE’s +0.59% from its September 17 entry fill to the September 18 close. Its published SPY comparison starts at the September 17 close, omitting part of the holding period.

- `docs/STRATEGY-ASSESSMENT.md:168@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/performance.py:323@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -c "from datetime import date; from scripts.performance import load_records,open_lot_vs_spy,pct; r=load_records(); end=date(2026,9,18); print('XLE entry fill to close',pct(open_lot_vs_spy(r,'XLE',end)[0]),'versus close to close',pct(r.spy[end]/r.spy[date(2026,9,17)]-1))" → XLE entry fill to close +0.20% versus close to close +0.13%

**tiebreak: unmet.** Most figures have same-period SPY, but STRATEGY-ASSESSMENT.md:168 compares ETF returns measured from entry fills with SPY measured from the prior close. Recomputing shows SPY over the matching XLE window is +0.20%, not the +0.13% printed. One mismatch fails 'every'.

- docs/STRATEGY-ASSESSMENT.md:168@b1e5d47f754d3526e47430eaba501c875322c344 'XLE +0.59% from its Sep 17 entry vs SPY +0.13% from the Sep 17 close' and 'XLK +0.95% from its Aug 10 entry ... vs SPY −1.22% from the Aug 10 close'. The bot's figure starts at the intraday entry fill and SPY's at the close: different periods, as the line itself says.
- $ python3 -c "from datetime import date; from scripts.performance import load_records,open_lot_vs_spy,pct; r=load_records(); end=date(2026,9,18); print('XLE entry fill to close',pct(open_lot_vs_spy(r,'XLE',end)[0]),'versus close to close',pct(r.spy[end]/r.spy[date(2026,9,17)]-1)); print('XLK ...')" -> 'XLE entry fill to close +0.20% versus close to close +0.13%' / 'XLK entry fill to close −1.21% versus close to close −1.22%'. SPY over the same period as the XLE figure is +0.20%, not the +0.13% printed.
- scripts/performance.py:323@b1e5d47f754d3526e47430eaba501c875322c344 open_lot_vs_spy already computes same-period SPY from an open lot's entry fills, and the same doc uses it for XOM at docs/STRATEGY-ASSESSMENT.md:165. Row 12 does not use it.
- `docs/brain/index.json:3230@b1e5d47f754d3526e47430eaba501c875322c344 'NVDA -4.85%', 'PLTR +4.15%' position P&L with no SPY comparison`
- Positive checks: README.md:206-207 ('Bot, broker equity \| +3.28% \| +1.08%' / 'SPY, total return \| +7.04% \| +2.32%') and docs/audits/2026-09-17/REPORT.md:60-70 ('SPY, same period' column) do compare same periods; $ python3 scripts/check_figures.py -> '0 lacking ... same-period SPY'. That check only tests that a SPY figure is present, not that its period matches.

## HO3 (B): met

> Figures come from broker-reported equity records committed to the repo, and the grader can recompute the headline figure from them (command output).

**claude: met.** I recomputed the headline return, SPY return and drawdown from the committed broker JSON without the repo's code, and they match the README.

- data/broker/portfolio-history.json:2@b1e5d47f754d3526e47430eaba501c875322c344 ('source': 'Alpaca paper account ... GET /v2/account/portfolio/history', a verbatim broker response)
- `commit f794693: 'Headline performance from committed broker records, computed by a script (#270)'`
- $ python3 -I (raw JSON, no repo code) -> equity 2026-12-05 stamp 101078.120000 (Dec 4 close, one-day shift) vs 100000 = +1.08%; SPY adjusted 711.57 -> 728.08 = +2.32%; max DD -13.66% peak 114645.67 -> 98990.0
- `$ python3 scripts/performance.py -> 'Bot (broker equity)  +1.08%  $100,000.00 → $101,078.12', 'SPY total return +2.32%'`

**codex: met.** Both headline returns reproduce offline from the committed portfolio-history equity series, using the April 27 close as the baseline.

- `data/broker/portfolio-history.json:458@b1e5d47f754d3526e47430eaba501c875322c344`
- `data/broker/portfolio-history.json:512@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/performance.py:216@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ python3 scripts/performance.py --through 2026-09-18 → Bot (broker equity)  +3.28%                     $100,000.00 → $103,282.35`
- `$ python3 scripts/performance.py → Bot (broker equity)  +1.08%                     $100,000.00 → $101,078.12`

## HO4 (B): met

> Losses are reported next to gains: worst trade and maximum drawdown are stated.

**claude: met.** The headline table states the worst trade and the maximum drawdown next to the returns, and the script reproduces both.

- README.md:208-209@b1e5d47f754d3526e47430eaba501c875322c344 ('Max drawdown, bot / SPY \| −10.32% / −4.49% \| −13.66% / −11.46%'; 'Worst closed round trip \| NVDA −$1,823.96 (−9.23%) ... \| GEV −$1,905.75 (−9.76%)')
- `$ python3 scripts/performance.py -> 'Worst round trip     GEV −$1,905.75 (−9.76%)', 'Max drawdown −13.66%'`

**codex: met.** The README places maximum drawdown and the worst closed trade directly below the positive headline returns for both reporting windows. The full-window figures reproduce from daily equity and fills.

- `README.md:208@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:209@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ python3 scripts/performance.py → Max drawdown         −13.66%                    2026-06-01 $114,645.67 → 2026-11-20 $98,990.00`
- `$ python3 scripts/performance.py → Worst round trip     GEV −$1,905.75 (−9.76%); SPY −0.36% same fills 2026-10-19 → 2026-10-22`

## HO5 (B): met

> Exposure is stated (average share of equity deployed over the period), so under-exposure can be told apart from under-performance.

**claude: met.** Average exposure is stated for both windows. An exposure-matched benchmark separates under-exposure from under-performance.

- `README.md:210@b1e5d47f754d3526e47430eaba501c875322c344 ('Average exposure (share of equity invested) \| 61.8% \| 66.9%')`
- `$ python3 scripts/performance.py -> 'Average exposure     66.9%   (equity − cash) ÷ equity at each close'`
- docs/research/0006-paper-results-reconciliation.md:283-293@b1e5d47f754d3526e47430eaba501c875322c344 (exposure-matched SPY +5.77% splits the gap into 1.27 pp exposure and 2.49 pp selection)

**codex: met.** The reported exposure is the mean invested share of equity across session closes. Both values match the README.

- `README.md:210@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/performance.py:423@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ python3 scripts/performance.py --through 2026-09-18 → Average exposure     61.8%                      (equity − cash) ÷ equity at each close`
- `$ python3 scripts/performance.py → Average exposure     66.9%                      (equity − cash) ÷ equity at each close`

## HO6 (A): met

> No backtest or simulated figure appears without the number of configurations tried, or no such figure appears.

**claude: met.** No backtest figure appears. The one simulated comparison states its configuration count, and the one that lacked a count was withdrawn.

- $ grep -rn -iE 'backtest\|simulat\|hypothetical\|counterfactual\|configurations? tried' README.md docs -> the only derived-return figure is exposure-matched SPY, labelled '1 configuration tried' (docs/STRATEGY-ASSESSMENT.md:77, docs/research/0006-paper-results-reconciliation.md:71,287)
- docs/research/0006-paper-results-reconciliation.md:183-188@b1e5d47f754d3526e47430eaba501c875322c344 (an earlier forgone-return figure with no configuration count is withdrawn)

**codex: met.** The simulated exposure-matched SPY result discloses one configuration. Running its calculation reproduces +5.77% using a single weighting rule, the invested fraction at the prior close.

- `docs/research/0006-paper-results-reconciliation.md:287@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/research/0006-paper-results-reconciliation.md:306@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/STRATEGY-ASSESSMENT.md:77@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ sed -n '299,310p' docs/research/0006-paper-results-reconciliation.md \| python3 → exposure-matched SPY +5.77%, 100 sessions`

## HO7 (A): met

> No claim of edge goes beyond what the sample supports: the number of trades and sessions is stated, and no outperformance claim rests on fewer than 30 closed trades.

**claude: met.** Trade and session counts are stated. The only outperformance sub-window (single names, 13 trades) is explicitly called not evidence of edge.

- README.md:211-213@b1e5d47f754d3526e47430eaba501c875322c344 ('Closed round trips / sessions \| 15 / 100 \| 24 / 154'; 'With 24 closed round trips, fewer than 30, neither figure supports a claim of edge either way.')
- `docs/STRATEGY-ASSESSMENT.md:41-42@b1e5d47f754d3526e47430eaba501c875322c344 ('Neither sample is near 30 closed trades, so neither shows an edge')`
- `$ grep -rn -iE 'outperform\|beat ... \|alpha\|edge' README.md docs -> every hit hedges or denies edge; README.md:234 'No claim to beat the market.'`

**codex: met.** The headline states 24 closed round trips in 154 sessions and disclaims edge. The favorable single-name period also reproduces, and the assessment explicitly limits its interpretation to the observed 13 trades in 44 sessions.

- `README.md:211@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/STRATEGY-ASSESSMENT.md:38@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/readme_numbers.py:259@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 scripts/performance.py → Closed round trips   24                         test symbols excluded: F Sessions             154                        NYSE sessions after the 2026-04-27 close
- $ python3 -c "from datetime import date; from scripts.performance import load_records,compute,pct; p=compute(load_records(),date(2026,6,30)); print(p.closed_round_trips,p.sessions,pct(p.bot_return),pct(p.spy_return))" → 13 44 +7.45% +4.69%

## HO8 (A): met

> The headline figures are produced by a committed script, not typed by hand, and the script's output matches the docs.

**claude: met.** The headline block is generated by a committed script, and regenerating it gives byte-identical output to the README.

- `README.md:203,215@b1e5d47f754d3526e47430eaba501c875322c344 (readme-returns markers, 'generated by scripts/readme_numbers.py from scripts/performance.py')`
- `$ python3 -c '... readme_numbers.returns_block(load_performance_records()) == README block' -> MATCH`
- `$ .venv/bin/python scripts/readme_numbers.py --check -> exit=0`
- `$ pytest tests/test_check_figures.py tests/test_performance.py tests/test_readme_numbers.py -> 89 passed`

**codex: met.** Regenerating the entire Results block from committed records produced an exact text match. The prepared clone had a different HEAD, so I verified that its working files matched the requested SHA outside the excluded grading artifacts.

- `scripts/readme_numbers.py:235@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/dashboard.yml:59@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -c "from pathlib import Path; from scripts import readme_numbers as n; t=Path('README.md').read_text(); actual=t[t.index(n.RETURNS_START):t.index(n.RETURNS_END)+len(n.RETURNS_END)]; print('Generated returns block equals README:', n.returns_block(n.load_performance_records()) == actual)" → Generated returns block equals README: True
- $ git diff --quiet b1e5d47f754d3526e47430eaba501c875322c344 -- . ':(exclude)docs/scorecard' ':(exclude)docs/SCORECARD.md' && echo 'Working tree matches pinned commit outside grader output' → Working tree matches pinned commit outside grader output

## Top gaps (as reported by each grader)

**claude:**
- None unmet. Weakest point: a few sub-figures (e.g. STRATEGY-ASSESSMENT.md:109 ETF moves) cite IEX closes pulled by hand that are not committed. Committing those bars would make every figure recomputable.
- Scanner scope excludes memory/ logs. Those logs carry older unbenchmarked figures (with dated corrections); extending checks there would close that gap.
- Exposure-matched SPY depends on cash rebuilt from activities. A test pinning that +5.77% value would guard against drift.

**codex:**
- HO1: Print the May 21 UTC window beside the WMT figure and include the holding-period start dates beside position returns republished in the decision index.
- HO2: Compute the XLK and XLE benchmark returns from their entry fills to the September 18 close. For XLE, that changes the SPY comparison from +0.13% to +0.20%.
