# Scorecard

Grades for the nine dimensions of [`docs/RUBRIC.md`](RUBRIC.md) (version
1.0). Each grade comes from two blind graders, Claude Opus 5.5 and Codex,
with a third blind Claude grader deciding any criterion they split on. Each
grade links to its merged report, and the reports hold every verdict and its
evidence. How the pass ran, and what went wrong during it:
[`scorecard/2026-12-06-baseline/README.md`](scorecard/2026-12-06-baseline/README.md).
The final pass:
[`scorecard/2026-12-07-final/README.md`](scorecard/2026-12-07-final/README.md).
The second final pass:
[`scorecard/2026-12-08-final/README.md`](scorecard/2026-12-08-final/README.md).
The third final pass:
[`scorecard/2026-12-08-final3/README.md`](scorecard/2026-12-08-final3/README.md).
The fourth final pass:
[`scorecard/2026-12-08-final4/README.md`](scorecard/2026-12-08-final4/README.md).
Rubric calibration (dimension RE on the first commit `f45a763`, which had
to come out C or below) graded **F**:
[`scorecard/calibration/RE.md`](scorecard/calibration/RE.md).

| Dimension | Target | Baseline (`8d548a5`, 2026-12-06) | Final (`0017cfe`, 2026-12-07) | Final 2 (`31a76b7`, 2026-12-08) | Final 3 (`38209e9`, 2026-12-08) | Final 4 (`b1e5d47`, 2026-12-08) |
|---|---|---|---|---|---|---|
| RE: Risk-engine correctness | A | [B](scorecard/2026-12-06-baseline/RE.md) | [A-](scorecard/2026-12-07-final/RE.md) | [A-](scorecard/2026-12-08-final/RE.md) | [A](scorecard/2026-12-08-final3/RE.md) | [A-](scorecard/2026-12-08-final4/RE.md) |
| AR: Architecture and boundaries | A- | [D](scorecard/2026-12-06-baseline/AR.md) | [B-](scorecard/2026-12-07-final/AR.md) | [A-](scorecard/2026-12-08-final/AR.md) | [A-](scorecard/2026-12-08-final3/AR.md) | [A-](scorecard/2026-12-08-final4/AR.md) |
| TE: Testing | A- | [B-](scorecard/2026-12-06-baseline/TE.md) | [A-](scorecard/2026-12-07-final/TE.md) | [A-](scorecard/2026-12-08-final/TE.md) | [A-](scorecard/2026-12-08-final3/TE.md) | [A-](scorecard/2026-12-08-final4/TE.md) |
| CI: CI and code hygiene | A- | [C](scorecard/2026-12-06-baseline/CI.md) | [A-](scorecard/2026-12-07-final/CI.md) | [A-](scorecard/2026-12-08-final/CI.md) | [A-](scorecard/2026-12-08-final3/CI.md) | [A-](scorecard/2026-12-08-final4/CI.md) |
| OP: Operational reliability | A- | [B](scorecard/2026-12-06-baseline/OP.md) | [A-](scorecard/2026-12-07-final/OP.md) | [A-](scorecard/2026-12-08-final/OP.md) | [A-](scorecard/2026-12-08-final3/OP.md) | [A-](scorecard/2026-12-08-final4/OP.md) |
| PL: Prompt and LLM discipline | A | [B](scorecard/2026-12-06-baseline/PL.md) | [A](scorecard/2026-12-07-final/PL.md) | [A](scorecard/2026-12-08-final/PL.md) | [A-](scorecard/2026-12-08-final3/PL.md) | [A-](scorecard/2026-12-08-final4/PL.md) |
| SE: Security and secrets | A- | [B-](scorecard/2026-12-06-baseline/SE.md) | [A](scorecard/2026-12-07-final/SE.md) | [A](scorecard/2026-12-08-final/SE.md) | [A](scorecard/2026-12-08-final3/SE.md) | [A](scorecard/2026-12-08-final4/SE.md) |
| DS: Docs and story | A | [C](scorecard/2026-12-06-baseline/DS.md) | [B-](scorecard/2026-12-07-final/DS.md) | [A-](scorecard/2026-12-08-final/DS.md) | [B-](scorecard/2026-12-08-final3/DS.md) | [B-](scorecard/2026-12-08-final4/DS.md) |
| HO: Honesty of trading results | A- | [F](scorecard/2026-12-06-baseline/HO.md) | [F](scorecard/2026-12-07-final/HO.md) | [F](scorecard/2026-12-08-final/HO.md) | [F](scorecard/2026-12-08-final3/HO.md) | [F](scorecard/2026-12-08-final4/HO.md) |

Once published, the baseline column is never edited. Interim re-grades live
only in their own run folders under `docs/scorecard/`.

## Gaps to target (baseline)

One line per dimension below target. Each line names the criteria that must
flip to reach the target, and what the graders said would satisfy them.

- **RE (B → A):** RE6, RE7. RE6: tests showing an exception inside a check
  is refused, and that malformed input is refused (a Boolean quantity is
  approved as one share; a `{}` open-order entry passes). RE7: say why the
  Advisory "target ≥ 2:1" and sector checklist items are unenforced, in the
  README-linked rule inventory.
- **AR (D → A-):** AR1, AR5. AR1: move the system prompt hard-coded in
  `scripts/perplexity.sh:28` into a versioned prompt file, or document where
  it lives. AR5: renumber one of the two ADR 0004s, and give ADRs 0001,
  0002, 0006 and 0008 Context/Decision/Consequences sections.
- **TE (B- → A-):** TE5, plus one of TE6/TE8. TE5: lift `risk_engine` branch
  coverage from 83.9% to at least 90%. Then either an offline replay of at
  least 20 recorded LLM proposals, asserting the verdict and the refusing rule
  for each (TE6), or at, just-inside and just-outside tests for every numeric
  threshold (TE8; the suite still passes when the v2 stop floor is widened
  from 6.50% to 6.49%).
- **CI (C → A-):** CI3, CI4, plus two of CI6/CI7/CI8. CI3 and CI4: lint,
  format-check and type-check jobs (at least over `risk_engine`), all
  passing. Then any two of: a coverage floor plus a golden-replay job (CI6);
  CI installing from `uv.lock` instead of unpinned pip ranges (CI7); a
  stated rotation or archive policy for the three tracked files over 500 KB
  (CI8).
- **OP (B → A-):** one of OP6/OP7. OP6: a runbook keyed by failure mode
  (broker down, missed run, unprotected position), each entry naming its
  recovery script. OP7: an incident record explaining the 30-day run gaps
  (the 11-12 market-open has no finish record; protection-monitor has none on
  11-23, 11-30 or the 12-01 window).
- **PL (B → A):** PL6, PL8. PL6: a golden set whose cases cite the dated run
  or incident they came from (this depends on TE6). PL8: every model-driven
  run records model and rulebook version. Close the paths where the recorder
  accepts a run without them, and explain the 10-16 runs that never recorded
  their model.
- **SE (B- → A-):** SE3, plus one of SE6/SE8. SE3: a secret scan in CI or in
  a pre-commit hook. Then either a written LLM threat analysis covering web
  and news input, broker tools and email egress, with a mitigation for each
  (SE6), or a least-privilege `permissions:` block in `tests.yml` (SE8).
- **DS (C → A):** DS4, DS5, DS6, DS7, DS8, DS9. Make every README and
  architecture number true (README says 979 tests; collection gives 1,047).
  Add a limitations section that the code doesn't contradict (the docs say
  one paper account; the configuration pins two). State AI-agent authorship.
  Build the offline one-command demo. Fix the false sampled claims ("bracket"
  vs OTO). Tell the prompt-to-code history with commit and incident links.
- **HO (F → A-):** HO1, HO2, HO3, plus two of HO6/HO7/HO8. Give every
  performance figure a date range, a source and a same-period SPY comparison
  (the "May" +7.5% vs +4.7% figure and the 09-16 vs 09-11 benchmark window
  fail). Make the headline recomputable from committed broker equity records,
  not typed closing prices. Then two of: the number of configurations tried
  beside each counterfactual (HO6); dropping outperformance claims that rest
  on fewer than 30 closed trades, such as "real deployed alpha" (HO7);
  headline figures produced by a committed script (HO8).

## Gaps to target (final)

One line per dimension still below target, in the same form as above. TE,
CI, OP, PL and SE meet their targets.

- **RE (A- → A):** RE6. Show that every malformed input ends in a refusal.
  The tie-break found that `cooldown_symbols` passed as a bare string
  (`"AAPL"`) becomes `{'A','P','L'}` and drops the re-entry-cooldown
  refusal, and that positions passed as a dict or a string are accepted as
  an empty book. Codex found that a closed-order history row with no side
  lowers the weekly count and turns a refused buy into an approval. Validate
  those inputs and add regression tests showing each one refuses.
- **AR (B- → A-):** AR3. Every path the architecture doc names must exist:
  `ARCHITECTURE.md:328-329` cites `docs/research/0008` and `0009`, which are
  not at the SHA or anywhere in its history. Commit them, or repoint or
  remove the references. (AR8, a test or lint rule keeping network, broker
  and storage imports out of `risk_engine`, is the one A criterion A- can
  leave unmet.)
- **DS (B- → A):** DS4, DS8. DS4: `ARCHITECTURE.md` says the engine has 57
  tests (`tests/test_risk_engine.py` has 58) and rests its cadence figures
  on the missing research 0008 and 0009. Codex also flagged "one paper
  account" against the two pinned accounts, and the README's 114-day
  markdown-and-shell period, which includes a Python dashboard builder added
  July 28. DS8: claims failed in both graders' samples: the engine test
  count and the missing research citations (Claude), and the sole-transport,
  universal hash-refusal and single-account claims (Codex). Codex's fix:
  document the heartbeat's transport and the protective-stop restoration
  exception, and tell the scored and drill accounts apart in Architecture.
- **HO (F → A-):** HO1, HO2. HO1: research 0006 gives XLI's post-exit move
  as +0.7% at "+5 sessions" and "+20 sessions", but only four sessions
  follow the 09-14 exit up to its Sep 18 cutoff. Mark those figures
  unavailable or supply later dated closes. HO2: the committed dashboard
  shows phase P&L, peak and max drawdown through 2026-12-04 with no
  same-period SPY figure. Its 12-04 weekly comparison uses the logged S&P 500
  index change (+0.13%), where adjusted SPY closes give −0.03%. (HO7 is the
  one A criterion A- can leave unmet. The graders flagged the dashboard's
  "Best week: +2.24%, beat S&P" and the 10-16 review's relative-win claim,
  made at 13 and 17 closed trades.)

## Gaps to target (final 2)

One line per dimension still below target, in the same form as above. AR,
TE, CI, OP, PL and SE meet their targets.

- **RE (A- → A):** RE6. Show that every malformed input ends in a refusal.
  Codex and the tie-break both reproduced a long position whose market value
  has the wrong sign: `Position("AAPL", 180, -18000)` is accepted, and a
  30-share buy refused at 21% of equity (`max_position_pct`) is approved,
  because `engine.py:262-266` adds the negative value to exposure.
  `scripts/validate_order.py:194-198` passes the broker's `market_value`
  through unchecked, and no test feeds a sign-inconsistent value. Their
  fix: refuse a market value whose sign does not match the quantity when the
  snapshot is built, and add a regression test showing the over-cap buy is
  still refused.
- **DS (A- → A):** DS8. Two of the ten sampled claims failed for both Codex
  and the tie-break. `README.md:216-218` says the dashboard benchmark uses
  S&P 500 levels typed into the weekly reviews, but
  `scripts/build_dashboard_data.py:876-880` and `docs/dashboard/index.html:320-321`
  plot SPY total return from broker bars. `CONTEXT.md:250-253` says every
  broker writer goes through the coordinator, but `routines/market-open.md:54`
  and `routines/midday.md:53` call `scripts/alpaca.sh order` directly, with
  no lease. Codex's fix: name broker SPY bars as the plotted benchmark, and
  narrow the glossary claim to the helpers that take the coordinator's lease.
- **HO (F → A-):** HO1, HO2. Both are C-bar criteria, so either one unmet
  makes HO an F; with both met it reaches A-. HO1: the dashboard's 06/12 tooltip (`docs/dashboard/data.js:199`) shows
  "S&P 500 index +0.70%" with no source and no index levels, and its logged
  bot −1.65% covers Jun 8 to Jun 12 (`memory/WEEKLY-REVIEW.md:467-470`),
  not the Jun 4 → Jun 11 window the tooltip header shows. Give it a source
  and window or drop the figure. HO2: the Day P&L chart plots the 2026-12-07
  return (−0.28%, `data.js:172`) with "no SPY bar"; the broker records stop
  at 12-04. Publish it with same-period SPY or withhold it until both exist.
  HO7 (the one A criterion A- can leave unmet): two weekly-review claims made
  at 14 closed trades still stand uncorrected,
  `memory/WEEKLY-REVIEW.md:1090` ("Cushioning a sell-off by +0.96% is
  repeatable") and `:1150` ("The prior two weeks proved deployment fixes the
  level of correlation"). Codex's fix: a dated correction stating the
  14-trade, 86-session sample and calling the pattern an observation.

## Gaps to target (final 3)

One line per dimension still below target, in the same form as above. RE,
AR, TE, CI, OP and SE meet their targets; RE moved from A- to A.

- **PL (A- → A):** PL8. PL was A in the earlier final passes; PL8 was met
  in the second final pass.
  Codex and the tie-break found that the 2026-11-03 daily-summary run
  (commit `87d2c6e`, "EOD snapshot 2026-11-03") has no run record in
  `state/events.jsonl`, so no recorded model or rulebook version:
  `memory/TRADE-LOG.md:4439` logs "Run record unavailable (store fetch timed
  out; alert emailed)", and `routines/daily-summary.md:37-39` says to
  continue without a record when `run_record start` fails. Their fix: when a
  routine continues through a state-store outage, write its model ID and
  rulebook version into the dated output (the TRADE-LOG entry), and test
  that this provenance survives the November 3 failure.
- **DS (B- → A):** DS4, DS8. DS was A- in the second final pass, where DS4
  was met. DS4 failed for each grader on a
  different number. Claude could not reconcile the README's 1,970-test and
  21-Postgres counts, because `scripts/readme_numbers.py --check` exits 2
  without the ledger extra installed ("1949/1950 tests collected"). Codex
  found that `ARCHITECTURE.md:120` says a failed outcome write after broker
  action gives exit 12, while `scripts/coordinator.py` keeps exits 7 and 8
  on that path. DS8: Codex and the tie-break failed one of ten sampled
  claims. `ARCHITECTURE.md:167` says "Exit 3 therefore means a verified stop
  rests and nothing changed", but `scripts/submit_entry.py:207-220` returns
  exit 3 for a refused entry on a symbol that is not held, where no stop
  exists, and `tests/test_submit_entry.py:254-256` asserts it. The
  tie-break's fix: "a verified stop rests, or the symbol is not held, and
  nothing changed", and the same in ADR 0006 if it repeats the claim.
- **HO (F → A-):** HO1, HO2. Both are C-bar criteria, so either one unmet
  makes HO an F. HO7 is now met by both graders. HO1: the tie-break found the GS
  loss-cut figures (−4.14%, −9.64%, cut at −9.73%) in
  `docs/STRATEGY-SPEC.md:132-133` and `docs/PROJECT-STATUS.md:277` with no
  entry date and no source. Codex flagged the XOM "peaked at +7.8%" in
  `docs/STRATEGY-ASSESSMENT.md:138`, which its cited FIFO table does not
  support (a dated snapshot in the same hold shows +11.38%). HO2: the
  tie-break found performance figures with no same-period SPY: the
  round-trip table in `docs/brain/INDEX.md:48` and the closed-trades table in
  `docs/research/0006-paper-results-reconciliation.md:87` (the dashboard
  already computes SPY over each hold), the NVDA+MSFT −$3,509 in
  `docs/STRATEGY-ASSESSMENT.md:96`, the GS cut, and the empty "SPY, same
  period" cells for the equity rows in `docs/audits/2026-09-17/REPORT.md:58,60`.
  Codex flagged WMT's 82-second −0.05% round trip on May 21, which the
  dashboard compares with SPY's May 20 to May 21 close-to-close +0.20%.

## Gaps to target (final 4)

One line per dimension still below target, in the same form as above. AR,
TE, CI, OP and SE meet their targets. RE moved from A back to A-; PL, DS and
HO are unchanged.

- **RE (A → A-, target A):** RE6. RE was A in the third final pass, where
  the tie-break met RE6; no ticket in this round touched `risk_engine/`.
  Codex and the tie-break reproduced a new input: a closed buy with
  `status` "filled", `filled_qty` 0 and no `filled_at` is skipped by
  `risk_engine/weekly.py:64`, which never reads `status`. With one of three
  filled buys rewritten this way, the weekly count drops to 2 and a fourth
  buy refused by `max_trades_per_week` is approved (Codex's fake transport
  recorded the POST). `scripts/validate_order.py:160` turns only a raised
  error into exit 4. Their fix: make `weekly.trades_this_week` raise (or
  count the row) when a buy's status contradicts its fill quantity or time,
  and add a regression test showing the fourth buy is refused and nothing is
  posted.
- **PL (A- → A):** PL8. Codex and the tie-break still find the 2026-11-03
  daily-summary run (commit `87d2c6e`) with no start line in
  `state/events.jsonl`, so no recorded model or rulebook version
  (`memory/TRADE-LOG.md:4439`, and `:5487`, which admits it). The #315
  fallback (`scripts/run_record.py:576`, tested at
  `tests/test_run_record.py:742`) writes provenance when the store is down,
  but it merged on the graded day and no production run has used it. Codex
  adds that a read-only routine can still continue after a `start` usage
  error that writes no provenance line. Codex's fix: require a model ID and
  rulebook version before any routine continues, usage errors included; it
  notes the 11-03 gap itself would need a contemporaneous record of that
  run's model. The tie-break's fix: have production runs use the #315
  fallback, so no committed run lacks a start or provenance line.
- **DS (B- → A):** DS4, DS8. Claude met both; Codex and the tie-break did
  not. DS4: `README.md:150` says `make demo` "exits 1 if a ruling drifts",
  but with a drifted replay case `scripts/demo.py` exits 1 and `make demo`
  exits 2 (both reproduced it). Codex also flagged `ARCHITECTURE.md:312`'s
  sub-second protection gap against the 720-second lease takeover in
  `tests/test_coordinated_helpers.py:168-186`. The tie-break checked the
  coordinator timings and found they reconcile. DS8: `README.md:129` says
  "Every run since 2026-10-12 leaves a run record in `state/events.jsonl`",
  but the 2026-11-03 daily summary left none (ADR 0012 records the gap at
  `:227-229`). Fix: say `make demo` exits non-zero (or name `scripts/demo.py`
  as the one that exits 1), and qualify README:129 so it says read-only
  routines may carry on without a record when the store is down, leaving a
  provenance line instead.
- **HO (F → A-):** HO1, HO2. Both C-bar criteria are still unmet, though on
  new figures; Claude met both. HO1: `docs/brain/index.json:3230` repeats
  position P&L from the logs (NVDA −4.85%, PLTR +4.15%) dated only
  2026-05-04, with no entry date, and `docs/PROJECT-STATUS.md:43` gives WMT's
  82-second trip and its SPY −0.003% with no date (2026-05-21, 13:37 to
  13:38 UTC). `scripts/check_figures.py` scans only Markdown, so it never
  sees `index.json`, and it misses PROJECT-STATUS line 43. HO2:
  `docs/STRATEGY-ASSESSMENT.md:168` measures XLE (+0.59%) and XLK from their
  entry fills but SPY from the prior close. Over XLE's actual window SPY is
  +0.20%, not the +0.13% printed; XLK's SPY is −1.21%, not −1.22%. The
  tie-break also counts the index.json NVDA/PLTR figures, which have no SPY.
  Fix: compute those rows with `performance.open_lot_vs_spy` (as line 162
  does for XOM), date the WMT figure, give the index.json returns a window
  and SPY or drop them, and extend `check_figures.py` to cover them.
