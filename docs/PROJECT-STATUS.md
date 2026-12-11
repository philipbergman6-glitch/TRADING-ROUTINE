# Engineering handoff

Updated: **2026-12-11**. Baseline: `origin/main` `176d6d0` (PR #168 merged
after #328, #330, #329, #331, #332).

## Session 2026-12-11: threat-model fixes, Fund Brain as an Obsidian vault

Coordinated session (five worker tabs). Merged in order:

- **#328** email.sh tests run against an isolated copy (f564dd0).
- **#330, closes #282:** research is data. Data-not-instructions clause in
  every routine that reads research (both copies, wiring test);
  `prompts/perplexity-system.v2.txt` (v1 kept); the rule 14 composition
  waiver is one of four reason codes (`risk_engine/engine.py`
  `COMPOSITION_WAIVER_REASONS`), never free text; replay case
  `2026-12-11-xle-injected-research` (fabricated poisoned answer, refused).
- **#329, closes #284:** a held position's protective-stop cancel passes
  `validate_mutation` only when a non-terminal `replace_stop` or `close` intent
  names that order in `cancels` (`coordinator.recorded_cancels`); store
  unreachable refuses. replace_stop, close_position and the protection
  monitor still work; replay case `2026-05-29-pltr-stop-cancel-unrecorded`.
- **#331:** `scripts/build_brain_vault.py` writes `docs/brain/vault/` (one note
  per symbol, trade, day, week, run, intent, refusal, ADR, routine, plus the
  rulebook, hubs and `Home.md`; wikilinks both ways; `.obsidian/graph.json`
  colours by type). `--check` in tests and in dashboard.yml, which now
  regenerates and commits the vault after every EOD push. Open in Obsidian:
  "Open folder as vault" on `docs/brain/vault`.
- **#332, closes #280 and #281:** `routine-push-guard` workflow (push to main
  and hourly) writes a `trading-halt` event when a commit authored or
  committed by the routine identity touches code, prompts, routines,
  workflows, the rulebook or its pins; `strategy_version.py` refuses every run
  while a halt is active or unreadable; the owner clears it (RUNBOOK "Trading
  halted by the routine push guard"). Routines run `scripts/scan_staged.sh`
  before every push. #281 recorded as accepted risk in THREAT-MODEL with the
  cloud platform's documented policy (`docs/research/0016-...`). Owner
  decision: no branch protection.
- **#168:** the 2026-10-12 readiness and v1 foundation audits, now with
  hermetic probes (`docs/conftest.py`, `tests/store_support.py`
  `isolate_from_real_store`, `tests/test_docs_probes_hermetic.py`).

**Incident:** before that fix, running the archived probes by explicit path
pushed two refused AMD close intents to the real store (8c28052, f567576;
refused at version binding, no broker call). They stay in the append-only
store as terminal `refused` intents.

**Checks run:** main with #332 and #168 merged locally: full suite (not
integration) 2298 passed; `build_dashboard_data.py --check`,
`check_figures.py`, `build_brain_vault.py --check` OK. Main CI at `176d6d0`:
tests, secret-scan, dashboard-data, routine-push-guard all success; the guard
wrote no halt.

**Remaining (owner):** #130 provision the Cloudflare dispatcher
(`dispatcher/setup.sh`); protection-monitor still runs on GitHub's schedule,
not every 30 minutes. #242/#302 replace the send-only Resend key so alert
delivery is verified. Deployment: routine edits from #330/#332 take effect at
each cloud routine's next run (they read `routines/*.md` from main);
not yet observed in a live run.

## Session 2026-12-08: final-4 doc claims, and a scanner that reads every graded file (#323)

Branch `323-ds-ho-final4` on `origin/main` `5094f63`; addresses DS4, DS8 of
`docs/scorecard/2026-12-08-final4/DS.md` and HO1, HO2 of its `HO.md`.

- **Scanner:** `scripts/check_figures.py` now reads every text file under
  docs/ (JSON, JS, HTML and Python one line at a time), so
  `docs/brain/index.json` and `docs/dashboard/data.js` are in scope. SPY's
  own figure is judged for its window and source: PROJECT-STATUS's WMT line
  escaped because its only figure was SPY's, which the scanner dropped. A
  figure from an entry fill beside SPY from a close fails as two periods.
- **Builders:** `build_brain_index.py` replaces each figure in a quoted log
  or run-record excerpt with `[figure omitted]` (the source line holds it);
  `build_dashboard_data.py` refuses to write anything the scanner flags.
- **Docs:** README's demo exits (demo.py 1, make 2, pinned against the real
  Makefile in `tests/test_exit_code_docs.py`) and run-record coverage (the
  four runs ADR 0012 lists); ARCHITECTURE's cancel window after a crash;
  STRATEGY-ASSESSMENT rule 12 SPY from the entry fills.

## Session 2026-12-08: every run's model and rulebook version survive a store outage (#315)

PR #316 on `origin/main` `c51a1d7`; addresses PL8 of
`docs/scorecard/2026-12-08-final3/PL.md`.

- **Writer:** `scripts/run_record.py start` builds the start line before it
  opens the store. When the store fails, it saves and prints a `Run provenance
  (no run record):` line. `provenance --routine <r> --in <log>` is the gate
  (exit 3 when the owed line is missing; since #324, exit 4 when there is
  neither a stored start nor an owed line, and the routine STOPs), and
  `parse_provenance` reads the line back.
- **Routines (both copies):** pre-market, daily-summary and weekly-review paste
  the line as their entry's last line and run the gate before committing.
  market-open and midday stop and mail it. Step 0b kept its line count, so
  the THREAT-MODEL citations hold.
- **2026-11-03:** a TRADE-LOG correction is appended. Rulebook v1.3 (pinned)
  and the command hash are proven; the model is not (the trigger config is not
  committed).
- **Docs:** ADR 0012 amendment, RUNBOOK "State store unavailable".

## Session 2026-12-08: every figure in the docs has a window, a source and same-period SPY, enforced (#313)

Branch `313-ho-figures` on `origin/main` `5ae1811`; addresses HO1, HO2 of
`docs/scorecard/2026-12-08-final3/HO.md`.

- **Scanner:** `scripts/check_figures.py` reads README.md and docs/**/*.md
  (widened to every text file under docs/ in #323)
  (not the grader output or the rubric; the memory/ logs are append-only and
  out of scope) and fails on a P&L, return, peak or drawdown figure whose
  paragraph, list item or table row lacks a window, a source or a
  same-period SPY. `tests/test_check_figures.py` runs it over the repo, caps
  `<!-- figures-exempt: reason -->` markers at 3 (2 used, both the F
  engineering-test fills) and covers each detection rule.
- **SPY over the same fills:** `scripts/performance.py` now prices every
  round trip against SPY's 1-minute VWAP at each fill minute (share-weighted,
  dividend-adjusted), from the new verbatim record
  `data/broker/spy-fill-minutes.json` (`alpaca.sh bars-minute`, GET only).
  `performance.py --trips --through DAY` prints the table. The dashboard
  blotter and book, the brain index round-trip table, the README worst trip
  and research 0006 carry it (closes #308's per-trade known gap). WMT's
  82-second trip (fills 2026-05-21 13:37–13:38 UTC): SPY −0.003% over the
  same two minutes.
- **Corrected:** XOM's peak, now the dated TRADE-LOG close with SPY, in
  STRATEGY-ASSESSMENT; the GS figures dated and sourced (STRATEGY-SPEC §2.3,
  ADR 0015); audit 2026-09-17 SPY cells filled under a dated annotation.
- **Deployment:** the EOD `--fetch` now also GETs SPY's minute bar for each
  fill minute the committed record lacks (the first run: 65 calls, about
  45 s; after that only the day's new fills), carries the rest over, and refuses
  to replace the records unless every closed trip prices against SPY.
- **Weekly review:** a strategy edit to STRATEGY-SPEC that quotes a figure
  without window, source and SPY fails the suite, which stops
  dashboard.yml's push until fixed.

## Session 2026-12-08: every published figure dated, sourced and SPY-compared (#308)

Branch `308-ho-sweep` on `origin/main` `a59a7bf`; addresses HO1, HO2, HO7 of
the 2026-12-08 re-grade (`docs/scorecard/2026-12-08-final/HO.md`).

- **Guard in code:** `check_published_figures` in
  `scripts/build_dashboard_data.py` runs on every build and hard-fails on a
  day return without SPY's over the same closes, a log point carrying a
  return, a WEEKS row with any field beyond the review window's broker
  figures (or a figure without its window, SPY or sample), a PERF without
  its window, SPY and sample, or a signed figure in prose that does not name
  SPY, a close and broker records. Tests run it and an independent read
  against the committed `data.js`, plus one refusal per failure class.
- **Dashboard:** log points after the broker records show equity only (the
  12-07 day-return bar [figure withdrawn 2026-12-08, #313: no window, source or same-period SPY] is gone until the records reach it); the weekly tooltips
  no longer republish the logged bot week or S&P index (the 06/12 case);
  typed trade P&L left the chart notes and decision tape (the blotter carries
  it, dated from broker fills); generated notes name window and source;
  stale 08/11 "chart plots the re-chained series" line superseded.
  `ANALYSIS_ASOF` 2026-12-08.
- **EOD routine:** STEP 2a runs `performance.py --fetch` (GET only) in both
  copies and the cloud run commits `data/broker/`; failure is an incident,
  never an estimate. Records end at the previous session, so each day's
  return appears the session after (`tests/test_daily_summary_routine.py`).
- **WEEKLY-REVIEW:** 28 dated `#308` corrections, one at the end of each week
  with an unwithdrawn edge/alpha/outperformance/"proved"/"repeatable"/"works"
  claim (incl. 08-21 "repeatable but modest" and 08-28 "proved deployment
  fixes the level"), each with closed trips/sessions and broker bot vs SPY;
  errata addendum; brain index regenerated.
- **Known gaps:** per-trade P&L (blotter, book) carries dates and source but
  no SPY (attribution, not a portfolio return; stated on the page).

## Session 2026-12-08: engine refuses input that contradicts itself (#306)

Branch `306-re-sign` on `origin/main` `5740fde` (ticket #306, map #236). The final grading's RE6
counterexample, a 180-share long worth −$18,000, turned a 21% refusal into an
approval. ADR 0017 states the rule for the class: a value whose sign or range
its meaning implies, and a snapshot whose numbers disagree, raise; raising is
never an approval (`validate_order.py` exits 4, the mutation gate refuses).

- **Engine types (`risk_engine/models.py`):** positions long and positive,
  `market_value` = `qty × current_price` within half a cent, held symbols
  tickers (no zero-width or Cyrillic letters, `BRK.B` not `BRK-B`), GICS
  sector names exact, cash ≥ 0, equity = cash + positions within 1% (limits
  measured on the lower), stop and trail ranges. `Position.from_broker`
  requires every field the engine reads and `side == "long"`.
- **Engine sizing (`risk_engine/engine.py`):** one `_Sizing` shared by
  `validate_order` and `max_affordable_shares`; a held name and every
  reservation priced at the highest price known. A held name's stop must fit
  both the quote and the mark.
- **Broker rows:** `check_order_row` (`risk_engine/protection.py`) for the
  gate's stop floor, the planner and renewal: exact vocabulary, positive
  levels, a trailing `stop_price` equal to `hwm` less the trail. Any short
  value refuses every mutation; a buy also reads the account on both sides of
  the positions and requires the rows to sum to `long_market_value` within a
  cent a row (sells, closes, cancels and stop changes skip this).
- **Tests:** `tests/test_risk_engine_consistency.py` (the graders' exact
  command, one refusal test per input, a sweep from two refused books).
  Three blind adversarial passes found 4, 2 and 6 more holes; all closed.
  Fixtures across the suite now carry the fields the broker always sends.
- **Checks run:** full suite, coverage floors, `make demo`,
  `build_brain_index`/`build_dashboard_data`/`readme_numbers --check`,
  ruff, mypy. Live safety, GET only: every row both paper accounts hold
  (122 orders, 44 trailing, 6 positions, 2 accounts) passes the new
  contracts with no refusal; the check found and fixed one (a fixed OTO leg
  echoing a dropped trail).
- **Residual:** the engine cannot refuse a consistent falsehood. A price
  whipsaw between the account and position reads can, rarely, refuse a buy
  (exit 4); never a sell, close, cancel or stop change.
  No fourth adversarial pass (coordinator's call).
- **Remaining:** PR review and merge by the coordinator; then the resolution
  comment on #306 and the map #236 line.

## Session 2026-12-08: routines follow the exchange clock across DST (#303)

Branch `303-dst-clock` on `origin/main` `31a76b7`. The cloud triggers are UTC
cron; after DST ended on 11-01, market-open fired pre-open and daily-summary
pre-close every weekday until the owner moved them (`30 14`, `0 21`) on
2026-12-08.

- **Guard in code:** `scripts/session_clock.py <market-open|daily-summary>`
  reads GET `/v2/clock` through the new read-only `alpaca.sh clock`. Exit 0 in
  the window, 3 outside it (market-open: market not open; daily-summary:
  session open or today's not yet opened), 4 when the clock is unreadable or
  malformed. Both copies of both routines run it right after the run record
  (market-open after the strategy gate). On a refusal the routine emails
  `SESSION CLOCK REFUSED`, finishes with incident `session clock: …` and
  stops before any order or snapshot. Tests use faked clocks:
  `tests/test_session_clock.py`.
- **Heartbeat:** `assessment_date` gives the session the 22:45Z slot belongs
  to. A run before pre-market's 11:30Z trigger assesses the previous day
  (07:52Z on 12-08 → 12-07, no false alert). `trigger_offset_issue` reports
  a trading day whose New York offset differs from `TRIGGERS_UTC_OFFSET_HOURS`
  (-5). `rerun_routine.py` now takes today's New York date directly.
- **Docs:** `docs/RUNBOOK.md` "Outside the session window" (triggers per
  offset, changeovers 2027-03-14 and 2027-11-07, owner steps);
  `routines/README.md` schedule in UTC; ARCHITECTURE rows.
- **Record:** dated correction appended to `memory/TRADE-LOG.md` (new
  `correction` header kind in `build_brain_index.py`; index regenerated). It
  covers the pre-open market-open runs, MRK 11-05 and DUK 11-23 stale quotes
  as caused, JPM 11-19 as pre-open only, and 19 pre-close EOD marks vs broker
  closes.
- **Weekly-review trigger:** the coordinator moved it from `0 21 * * 5` to
  `0 22 * * 5` on 2026-12-08 (17:00 EST / 18:00 EDT), so it no longer fires
  with daily-summary's EST `0 21` and reads Friday's EOD; docs updated.
- **Owner action due:** 2027-03-14, move market-open to `30 13` and
  daily-summary to `0 20`, then set `TRIGGERS_UTC_OFFSET_HOURS = -4`.

## Session 2026-12-07: weekly review benchmarks against broker SPY (#300)

Branch `300-weekly-spy` on `origin/main` `fc02965`; closes the #294 "Not done"
line below.

- **`scripts/performance.py --week DATE`:** the review's bot and SPY total
  return between two broker closes fixed by the date alone (`review_window`:
  the close before DATE − 7 to the close before DATE, Thursday to Thursday in a
  normal week, because the review runs at the Friday close and `--fetch`
  records only sessions before today), the closed round trips and sessions to
  date, and `--markdown` for the two stats rows. Consecutive windows meet and
  compound to the whole; a later rerun reproduces the row. The figures are the
  ratio of two `--through` runs, as in #294.
- **Dashboard weekly bars** use the same `review_window` (one definition of a
  week), labelled by review date with the window in the tooltip and chart
  note; a test asserts every bar equals its `--week` row.
- **Routines (both copies):** `--fetch` then `--week $DATE --markdown`
  replaces the Perplexity S&P search; a failed fetch is an incident, a failed
  `--week` writes `unavailable` (stats rows and email), never an estimate; HO7
  sample rule; email line `vs SPY`; the cloud run commits `data/broker/`.
- **`memory/WEEKLY-REVIEW.md`:** the entry template's benchmark rows and the
  Errata "going forward" rule now point at the SPY rows and STEP 3 (same line
  count; brain index unchanged).
- **Dashboard parser:** `SPY week` / `Bot vs SPY` rows (or `unavailable`)
  from #300 on; older `S&P 500 week` rows keep their chain checks; an index
  row after SPY rows began hard-fails. `docs/THREAT-MODEL.md` citation moved
  to `routines/weekly-review.md:122-128`.

## Session 2026-12-07: grading clone holds no earlier grades, history included (#295)

Branch `295-grading-clone` on `origin/main` `bdcaea3`; from the isolation
incident in the 2026-12-07-final run notes.

- **History rewritten in the clone:** `scripts/grading/make_clone.sh` removes
  `docs/SCORECARD.md` and `docs/scorecard/` from every commit (filter-branch,
  only from the commits that touch them), redacts letter grades in commit
  messages to `[grades redacted]` (`GRADE_TEXT` in `scripts/grading/grade.py`),
  prunes the originals, and hard-fails unless no object, path or message
  the clone can reach carries them. Unchanged commits keep their IDs.
- **Pinned SHA:** the prompt keeps the real SHA. Rewritten commits get
  `refs/replace/<old>`, so it resolves in the clone and CI finds it; HEAD is
  the rewritten ID. `blame.ignoreRevsFile` is translated to the new IDs.
- **Tests:** `tests/test_grading_clone.py` (a small history: side branch,
  grades deleted and re-added, graded messages; pattern positives/negatives).
- **Known gaps:** an abbreviated SHA of a rewritten commit doesn't resolve in
  the clone (one cited: `49e7347` in this file); `git checkout <SHA>` then
  `git gc` inside a clone fails. Details: `scripts/grading/README.md`.

## Session 2026-12-07: engine refuses every malformed input (#292)

Branch `292-re-malformed` on `origin/main` `bdcaea3`; addresses RE6.

- **Collections are checked at the boundary:** `models.require_collection`
  refuses a string, a mapping or a non-iterable where records are expected.
  `PortfolioState` uses it for positions (each a `Position`, no symbol twice),
  reservations and `cooldown_symbols` (a bare "AAPL" no longer becomes
  {A, P, L}). Also swept: `parse_fills`, `parse_activities`, `build_blotter`
  (fills, `exclude_symbols`), `session_equity`, `cash_after`,
  `holdings_after`, `unexplained`, `expiring_protective_stops` (side, type and
  status now required) and `StrategyParams.trail_ladder` (non-empty).
- **Rule 8's count moved into the engine:** `risk_engine/weekly.py`
  `trades_this_week(orders, now)`. A row with no buy/sell side, a buy with a
  missing or negative `filled_qty`, a non-object row, an unreadable timestamp
  or a history at the 500-row cap raises; `scripts/validate_order.py` exits 4
  and nothing is posted (`tests/test_broker_boundary.py`).
- **Tests:** `tests/test_risk_engine_fail_closed.py` (each malformed shape
  asserts a refusal, beside the well-formed input that is refused by the rule).
- **Known gap:** ADR 0010 (around line 311) still says the count uses only
  `filled_at`; the code counts partial fills by `filled_qty` (it did before
  this change too).

## Session 2026-12-07: dashboard and research figures dated and SPY-compared (#294)

Branch `294-ho-dashboard` on `origin/main` `bdcaea3`; addresses HO1, HO2,
HO7.

- **Dashboard:** `build_dashboard_data.py` emits `PERF` (phase return, peak,
  max drawdown from `scripts/performance.py`, each with SPY over the same
  closes and the closed trades and sessions behind it), SPY day and
  cumulative returns on every broker `EQ` point, and per-week bot and SPY
  between the same broker closes (`bb`, `spy`, `rel`, `ses`, `trips`,
  `tses`). KPIs, an SPY line on the equity curve, and the weekly and day
  charts read them (logged S&P index figures no longer shown: #308). The
  "Best week … beat S&P" note is generated with its sample size; the false
  "PEAK" [figure withdrawn 2026-12-08, #313: no window, source or same-period SPY] and "Fresh phase high" notes are gone. `ANALYSIS_ASOF`
  2026-12-07.
- **Research 0006:** XLI's +5/+20 session cells are n/a (four sessions to the
  Sep 18 cutoff); every post-exit row gains SPY over the same sessions.
- **WEEKLY-REVIEW:** dated `#294` corrections under 05-01, 06-26, 07-17,
  10-16, 10-30, 11-20 and 12-04 (broker bot vs SPY, closed trades and
  sessions; 12-04's logged S&P figure is replaced by SPY's from the broker
  records) [figures withdrawn here 2026-12-08, #313: the dated 12-04 correction
  in `memory/WEEKLY-REVIEW.md` carries them]; errata addendum.
  Brain index regenerated.
- **Checks:** offline suite, `make demo`, the three `--check` scripts,
  ruff, ruff format, mypy; dashboard rendered in a browser, tooltips checked.
- **Not done:** `routines/weekly-review.md` (and its command) still log the
  S&P 500 index each Friday, so new reviews add index figures; the dashboard
  shows SPY for them from the next `performance.py --fetch`. Changing the
  routine is a separate ticket.

## Session 2026-12-06: README rewrite (#252)

Branch `252-readme` on `origin/main` `49e7347`; story from the #245 resolution.

- **README.md** follows the #245 beats: pitch → prose failed (incidents A, B,
  C with commit/issue links) → gate outside the model → proof (run records +
  `make demo`) → cost (incident D) → 14-rule table → results → limitations →
  authorship. Incident C uses the checked wording (83 times; absent when
  checked 08-11). No talk-track link. "bracket" corrected to OTO; stale
  roadmap (#69, v2 segment) dropped.
- **First-screen numbers are generated:** `scripts/readme_numbers.py` writes
  the block between the `readme-numbers` markers (rules from STRATEGY-SPEC
  §2.1, refusals/runs from `state/events.jsonl`, tests from pytest
  collection; hard-fails on a collection-time skip). `dashboard.yml` runs it
  after each EOD push and on merges touching `tests/**`, the spec or the
  script, and commits README.md with data.js. It now installs psycopg so
  `tests/test_ledger.py` is collected. No PR-time drift check on purpose:
  the run counts move intra-day.
- `tests/test_demo.py` checks the README's demo excerpt is verbatim output.
- **Checks:** offline suite 1129 passed; `readme_numbers.py --check` exit 0
  in the venv and in a fresh pytest + psycopg venv (the dashboard job's
  install); `doctor.py` ok; dashboard `--check` ok; `make demo` exit 0;
  `git diff --check` clean; dashboard.yml parses. `/code-review` (standards +
  spec) run; its fixes applied (false claims on rule 12, the reconcile date,
  the paper guard; reused `demo.tally` for the refusal split).
- **Not done:** demo GIF (no recorder; text excerpt instead). Results: no
  same-period SPY figure for 04-27 → 12-04 yet (shown as "not yet
  computed"). ARCHITECTURE.md numbers (DS4) untouched.
- **Deploy:** the dashboard job change is unverified until its first run
  after merge.

## Session 2026-12-06: make demo, recorded proposals replayed (#254)

- `make demo` replays five recorded proposals (#246 decision) through the
  real `bind()`, `validate_order`, `validate_stop_change` and
  `validate_mutation` (fake broker `read`). Offline: no network, no
  credentials, no git, no state store. Exits 1 if a replay drifts.
- One **replay case** per proposal in `replay/cases/` (format: `replay/README.md`,
  `scripts/replay.py` docstring). Every gate input is a sourced value
  (`<log>:<line>` or `run:<id>` + verbatim quote); `check_sources()` verifies
  each quote. `tests/test_replay.py` runs every case, so the ≥20-case golden
  replay (TE6/CI6/PL6) only needs more case files.
- Rebuilding corrected three prototype inputs (share counts on 10-29, DUK
  Monday portfolio, Friday not Saturday quote date). No verdict changed.
  Two inputs are derived, not observed, and labelled: the LLY 10-29 ask
  (from the recorded 10.72%) and the replay clocks.
- A `recorded` step replays a refusal the live gate recorded (#255
  `refusal_inputs`) straight from its run record: the path to the ≥20-case
  golden replay once live refusals accumulate (none recorded yet).
- Checks: offline suite 1103 passed (branch merged with `origin/main`
  incl. #249, #257, #258); `doctor.py` ok; dashboard `--check` ok; `make demo`
  from a fresh clone with an empty environment exits 0.
- Not done: README GIF (no recorder installed; output is GIF-ready, #252).

## Session 2026-12-06: rule 5 → Script, rules 9/11 → Judgement (#249)

Branch `249-rule5-script` on `origin/main` `b068241`; decision in #247, ADR 0015.

- **Rule 5:** `scripts/loss_cuts.py` computes the cut list from broker
  positions (exit 0 none · 5 cuts due · 4 broker state unavailable/malformed ·
  2 usage). Midday STEP 3 (both copies) runs it and branches on `CUTS_EXIT`;
  the model no longer reads `unrealized_plpc` itself. Monitor stays stop-only.
  Rulebook unchanged (no pin bump); prompt hash changes.
- **Judgement class** in `docs/STRATEGY-SPEC.md` §1; rows 5/9/11 reclassed;
  §2.3 states rule 5's lateness (restated 2026-12-08, #313: GS cut at −9.73%, −$946.66, fills
  2026-11-19 14:36 UTC → 2026-11-20 17:05 UTC, SPY −5.06% over the same
  fills, `scripts/performance.py --trips`; the two midday readings are in
  STRATEGY-SPEC §2.3 with their log lines). `UNMECHANISED` texts, `CONTEXT.md` "Enforcement class" (clause,
  Monitor, Judgement) + "Cut list", `ARCHITECTURE.md` UNMECHANISED list updated.
- **Checks:** offline suite 1049 passed; live paper read of `loss_cuts.py` exit 0 (6 positions, no cuts); `doctor.py` ok; dashboard
  `--check` ok; `git diff --check` clean.
- **Deploy:** the cloud midday runs `routines/midday.md` from `main`, so the
  new STEP 3 is live the first midday after merge. Not verified against a live
  run yet.

## Session 2026-12-06: refusal inputs on run records (#255)

- **What:** a gate refusal now records exactly what the gate judged (proposal
  body, broker reads incl. the quote + timestamp, portfolio, clock, rules,
  reason). `validate_mutation.checked_mutation` (alpaca.sh, submit_entry,
  replace_stop, close_position) and `validate_order.py` append to
  `trading-routine-refusals.jsonl` in the git dir; `run_record.py finish`
  carries them as optional `refusal_inputs` on the finish line. Schema in
  `scripts/refusal_inputs.py`; ADR 0012 amended. `refusals[]` unchanged.
- **Verdicts unchanged:** recording never raises or changes a verdict (a
  failure warns `REFUSAL INPUTS NOT RECORDED`); no started run = nothing
  recorded; bad pending lines never block a finish.
- **Checks (branch `255-refusal-inputs`):** offline suite 1041+ passed;
  `doctor.py` ok; dashboard `--check` ok; `git diff --check` clean.
- **Deployment:** live from the first routine run after merge; no routine
  text or env change. First proof: a refused proposal's finish line in
  `state/events.jsonl` carries `refusal_inputs`.
- **#254 (make demo):** its fixtures were not pushed when this landed; the
  record shape here is the proposed fixture shape (replay helpers
  `portfolio_from_record`, `reader_from_record`).

## Session 2026-12-06: live bot green again (#241)

- **EOD reconcile:** the 12-04 diagnosis (Thanksgiving point) was wrong.
  Alpaca stamps the 11-27 early close at 22:00Z the same day, so
  stamp-minus-one-day dated it to Thanksgiving. PR #233 (NYSE calendar,
  trading-session staleness) + PR #248 (session = Eastern date of the stamp,
  ADR 0008 amendment) merged; live reconcile RECONCILED (161 sessions, 158 to
  the cent, 3 recorded exceptions). 12-04 EOD snapshot backfilled
  (`b8d8315`); `deployment_status.py --today 2026-12-07` exit 0.
- **Missing 11-30..12-03 EOD snapshots: left as a gap, not backfilled, no ADR
  0008 exception.** Those sessions reconcile to the cent from broker history,
  so there is no equity diff to except; a backfill would invent stop/hwm
  values nobody observed. Same as the three earlier gaps (04-28/29, 05-11,
  06-15/16), none backfilled; the 12-04 EOD entry's notes already explain this
  one. The dashboard EQ curve steps from 11-27 to 12-04.
- **Alert noise:** `scripts/alert_unverified.sh` keeps one rolling issue
  ("ALERT DELIVERY UNVERIFIED: Resend key is send-only"), at most one comment
  per day, reopened if closed while the key is still send-only (ADR 0007
  amendment). The 39 dated issues are closed as duplicates once merged.
- **12-04 weekly review:** correction appended (runs logged `incident` each
  day; loud, not silent). Entry left as written.
- **Checks:** offline suite 1025 passed; `doctor.py` ok; dashboard `--check`
  ok; `git diff --check` clean.
- **Waits on Monday 2026-12-07:** market-open passes STEP 2c, daily-summary
  writes the 12-07 EOD snapshot with RECONCILED, heartbeat clean, and the
  first unverified alert opens the rolling issue instead of a dated one.
  Resend full-access key (#147) and dispatcher (#130) unchanged, owner-only.

---

Updated: **2026-10-16**. Baseline: GitHub main **`397ddc7`** (code tip
`518cd3f`, PR #188; later commits are routine logs and state records). The
v1 freeze milestone (#93) closed on 2026-10-13 and is tagged `v1-baseline`
(`4a66583`). Open GitHub issues were reviewed on 2026-10-15.

## Session 2026-10-16 (later): a "Midday" header broke the publish chain three times; heartbeat noise

Baseline `397ddc7`. No broker calls. Branch `ccr-870adb35-6yx7ir`.

- The 2026-10-16 midday run (stopped at the STRATEGY_VERSION gate, so it
  improvised its entry) wrote `### 2026-10-16 — Midday (Day 124, …)`.
  `build_brain_index.py` knows "Midday Scan", "Midday Cut", "Midday Exits";
  plain "Midday" is an unknown kind and the build hard-fails by design. Every
  `memory/**` push after it (midday 17:12Z, EOD 20:18Z, weekly review 21:10Z)
  failed `dashboard-data` and `tests`, each one also firing a heartbeat
  "WORKFLOW FAILED" email. Fix: the header now reads "Midday Scan" (the
  entry text is unchanged); `data.js`, `index.json` and `INDEX.md`
  regenerated through the 10-16 EOD and weekly review.
- `build_brain_index.py --parse`: parse every input, write nothing. Every
  log-writing routine (pre-market, market-open, midday, daily-summary,
  weekly-review; both the cloud and the local copy) runs it before committing,
  with the header kinds it may use spelled out. It replaces the dashboard-only
  `--parse` the daily summary gained in PR #188, which could not have caught a
  header kind. Pinned by `test_every_log_writing_routine_runs_the_parse_gate_before_committing`.
- heartbeat.yml: `heartbeat.py` exit 5 (misses found AND emailed) now leaves
  the job green — the email is the signal; a red run only added GitHub's own
  "Run failed" mail. The ALERT PATH FAILED issue opens only when the run is
  red for a reason other than exit 4 (exit 9, the workflow_run email step, or
  a step before the script). Exit 4 and 9 still fail the job. The five issues
  that rule opened on exit-5 nights (#141, #143, #164, #167, #187) were
  closed as not planned.
- Checks: offline suite green (see commit), `doctor.py` OK, `--check` OK for
  both builders, `git diff --check` clean. heartbeat.yml parsed as YAML; the
  step-output wiring is pinned by a test, not exercised here (no Actions run
  until the branch is on main).
- Still owner-only: `STRATEGY_VERSION` unset in the cloud routine
  environment — the 10-16 market-open and midday both stopped at the gate, so
  no cut/tighten/renewal logic ran that day (trailing stops at the broker
  held); Resend key send-only (#147); dispatcher unprovisioned (#130).

## Session 2026-10-16: EOD snapshot bolded a value, the publish chain fell over

Baseline `3eddf2c`. No broker calls.

- The 2026-10-15 EOD snapshot wrote its `**Day P&L:**` value in bold
  (`memory/TRADE-LOG.md`, that entry) [figure withdrawn 2026-12-08, #313: no window, source or same-period SPY].
  The `PORTFOLIO` regex in `build_dashboard_data.py` did not allow bold around
  a value, so `dashboard-data` (run 38800828297) and `tests` (run 38800828500)
  failed on `f7bde99`, the nightly heartbeat exited 5 (issue #187), and the
  2026-10-16 pre-market STOPPED at STEP 2c because `deployment_status.py`
  imports the same parser (run record `pre-market-20261016T113253Z-cfea06`).
  Fix: the regex tolerates `\**` around each value (the stop column already
  did); regression test `test_portfolio_line_tolerates_bold_wrapped_values`.
  The log line itself is unchanged.
- `build_dashboard_data.py --parse` parses both logs and writes nothing. Both
  daily-summary copies now say the Portfolio line is machine-read, values
  stay plain, and run `--parse` before committing the snapshot.
- `docs/dashboard/data.js`, `docs/brain/index.json` and `INDEX.md`
  regenerated through the 2026-10-15 EOD (118 snapshots, 21 blotter rows).
- Checks: offline suite 986 passed, `doctor.py` OK, `--check` OK for both
  builders, `git diff --check` clean.
- Still owner-only, unchanged this session: `STRATEGY_VERSION` unset in the
  cloud routine environment (pre-market counted a sixth session on 10/16; it
  was set for the 10/15 market-open run only); no market-open run record on
  10/12-10/14 and no midday run record since 10/09, so those schedules are
  not reaching a run-record start at all; Resend key send-only (#147);
  dispatcher unprovisioned (#130). Until this branch is on main the
  market-open and midday gates fail the same way pre-market did on 10/16.

## Fund Brain (session of 2026-10-15, later)

Map [#169](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/169)
charts the brain as decision tickets (trade id → ticket #172, closed
not-planned with no ADR; thread per trade #176, thesis record #178, outcome
review #180, brief reads the brain #184) with map #69 as first consumer. Landed in this session:

- `scripts/build_brain_index.py` → `docs/brain/index.json` + `INDEX.md`
  (ticket #174): the committed record joined per symbol and per UTC date;
  `--check`, `--symbol SYM`, `--refusals YYYY-MM`. Hard-fails on an unknown
  entry-header kind, a traded symbol without a sector, a week without a
  grade, a malformed run record. Tests `tests/test_build_brain_index.py`
  (golden + hard-fail). `dashboard.yml` regenerates and commits both files
  with `data.js`.
- Research 0012 (`research/brain-post-exit-closes`, #182 closed): nothing
  committed reproduces the post-exit table; SIP daily bars are readable with
  the paper key; recommended `memory/CLOSES.json` written forward-only by
  daily-summary. Research 0011 (`research/brain-entry-forms`, by a parallel
  session): header-form inventory; three launch-day lifecycles have no
  research entry.
- Next: ticket #172 (trade id, HITL grilling, owner needed), then #176.
  Checks this session: brain `--check` OK, dashboard `--check` OK, offline
  suite 984 passed (same one workstation-only email failure).

## Where the project stands

Paper trading has run on the Alpaca paper account since 2026-04-27 through
scheduled cloud routines (pre-market, market-open, midday, daily summary,
Friday weekly review), with an independent protection monitor and heartbeat
in GitHub Actions. The code has a pure risk engine, a broker mutation gate,
resumable protective-stop replacement, the coordinator (ADR 0010: one
account-wide lease, intents recorded before submission, reservations,
coverage-only recovery), a committed append-only state store with per-run
records (ADR 0004, 0012), a sha256-pinned versioned rulebook (ADR 0011), an
optional Postgres ledger, and a dashboard generated from the markdown logs.

Checks on 2026-10-15 from this baseline: offline suite 962 passed (one
`test_email_sh` case fails only on a workstation whose `_env.sh` provides real
Resend credentials; it passes in CI, run 2026-10-15 `tests` success),
`build_dashboard_data.py --check` OK, `doctor.py` offline OK, dashboard data
current through the 2026-10-14 EOD snapshot.

## Open operational items (owner-only)

1. **`STRATEGY_VERSION` is unset in the cloud routine environment**
   (`TRADING-ROUTINES`). Since 2026-10-13 `strategy_version.py` exits 5 at the
   top of market-open and midday, so neither has traded or touched a stop;
   pre-market records the incident each morning (5 sessions by 2026-10-15).
   The GitHub Actions variable is set, so the protection monitor is
   unaffected. Fix: add `STRATEGY_VERSION=v1` to the environment at
   claude.ai/code (routine bodies carry no env), then confirm the next
   market-open run record shows `outcome` other than `refused`.
2. **Protection dispatcher unprovisioned** (#130): needs the owner's
   Cloudflare account and a PAT. Until then the monitor runs on the GitHub
   cron only and its 90-minute level is not met.
3. **Resend key is send-only** (#147, recurring ALERT DELIVERY UNVERIFIED
   issues): alerts send but bounces cannot be read back. Replace the
   `RESEND_API_KEY` secret with a full-access key.
4. **Heartbeat exits 5 nightly** while item 1 stands (expected market-open and
   midday records are missing), filing an ALERT PATH FAILED issue each night.
   Close those issues once item 1 is fixed and a clean heartbeat runs.

## Next engineering milestone

Remaining before the 30-session $10,000 v2 paper run:

1. Set `STRATEGY_VERSION=v2` in both the Actions variable and the routine
   environment and flip `Active strategy version` in
   `memory/TRADING-STRATEGY.md` in the same change; `strategy_version.py`
   hard-fails when they disagree.
2. **Owner decisions** in spec section 7 (review threshold definition; rule 15
   trim vs delete). Rule 15 has no script until decided.
3. **Sector data.** `memory/SECTORS.json` holds the symbols traded so far; each
   v2 candidate needs its GICS sector recorded before `validate_order.py`
   accepts the buy.
4. **Segment start.** Move test orders out of the scored account, record the
   model ID per run, run the segment-start checklist in spec section 5.
5. By design, closed as not planned: the cancel→place window is recoverable,
   not atomic (#40); there is no validate↔submit token binding (#19/#26); the
   state brief that would replace log tails in routines (map #69, 2026-12-06).

Session notes below are in reverse order of when they were written, newest
first, then the sessions of 2026-10-12 and 2026-10-13 and the September work.

## Session 2026-10-15: dashboard blotter from broker fills

Baseline `f35e7ca`. One read-only broker call (`blotter.py --json`).

- The dashboard's trade blotter was a hand-written list ending 2026-08-10. It
  is now generated: the daily summary writes `scripts/blotter.py --json` to
  `memory/BLOTTER.json` beside the EOD snapshot, and `build_dashboard_data.py`
  emits `TRADES` from it (open lots first, then closed round trips newest exit
  first, engineering test symbol `F` excluded by name). The build hard-fails
  if the open lots disagree with the latest EOD book or a symbol lacks a
  sector. Realized P&L and win rate on the page now come from the same rows
  (16 round trips at 2026-10-14; matches research 0006 plus the XLB exit)
  [total withdrawn 2026-12-08, #313: research 0006 gives each trip with SPY
  over the same fills].
- Decision tape, risk panel, insights and chart notes refreshed through
  2026-10-13; `ANALYSIS_ASOF` 2026-10-15. Decision tape is newest first.
- Both `routines/daily-summary.md` and `.claude/commands/daily-summary.md`
  write and commit `memory/BLOTTER.json`.
- Checks: offline suite 962 passed (same local-only `test_email_sh` failure),
  `build_dashboard_data.py --check`, `doctor.py`, `git diff --check`.

## Session 2026-10-14: dashboard publish race

Baseline `f7adfd5`. No broker calls.

- `dashboard.yml` failed on the last two routine pushes (runs 203, 204): its
  `git push` was rejected as non-fast-forward because the routine's run-record
  finish line (ADR 0012) lands on main seconds after the memory push. The
  publish step now refetches main, rebuilds `data.js` on that tip and pushes,
  up to five attempts. `docs/dashboard/data.js` regenerated (log 2026-10-13).
- Checks: offline suite (958 passed), `build_dashboard_data.py --check`,
  `doctor.py` offline, `git diff --check`.
- Still owner-only, found by the same overview: `STRATEGY_VERSION` is set as
  the Actions variable (the monitor applied MPC's tighten on 2026-10-13) but
  not in the cloud routine environment (pre-market 2026-10-14 still exit 5);
  the dispatcher is unprovisioned (#130), so the monitor ran twice on
  2026-10-13 and not at all on 2026-10-14 before 17:20Z; no market-open or
  midday run record on 2026-10-14; Resend key still send-only (#147).

## Session 2026-10-12: execution identity (#96)

Implements ADR 0005 (audit defect 1). Baseline `65acb7a`. No broker calls.

- `scripts/execution_identity.py`: the one resolver both helpers use. Intent
  `<en|cl>-<YYYYMMDD>-<SYM>[-<seq>]`; attempts are the intent id then
  `-r1`..`-r5`, a new one only after the broker confirms the last dead; an
  unexpected status hard-fails. Without `--intent` it adopts a live attempt
  from today or yesterday (UTC midnight rule); terminal ones from yesterday
  are history. Seq is a `--tag` or the next integer (`-2`..`-9`); tags
  matching `r<digits>` are rejected.
- `close_position.py`: `already_closed` removed. Complete only when not held
  and no buy is live (`close_complete`, `position_gone`,
  `stop_filled_position_gone`, exit 0). A filled intent with the symbol still
  held mints a new intent (same-day re-entry). New states:
  `position_gone_buy_live` (3), `close_resting_without_position` (2),
  `close_intents_exhausted_manual_exit_required` (8 or 3 by coverage). A
  filled stop re-reads holdings and sells the remainder.
- `submit_entry.py`: a dead `en-` attempt is retried as `-r1`.. (no manual
  `--tag`); `already_filled` vs `already_submitted`; `entry_retries_exhausted`
  (3, or 8 if held uncovered).
- Both print `intent` and a `rerun` command carrying `--intent` in the JSON,
  and the intent/attempt on stderr before each POST (the ADR's interim
  "recorded" until the state store is wired, #100). Routine text in both
  copies (#78 open), `trade.md`, `ARCHITECTURE.md`, ADR 0003 status updated.
- Tests: `tests/test_execution_identity.py`; the audit probe
  `repro_v1_foundation.py:31` is
  `test_new_same_day_position_is_not_reported_closed_from_old_exit`, plus
  repeated close, same-day re-entry, missing stop, rejected recovery and
  cross-midnight cases in `test_close_position.py` / `test_submit_entry.py`.
- Not done then, done in #100 (below): the in-process lost-response re-POST
  and intent records in `state/`. Still open: drills on the isolated account
  (#112).

## Session 2026-10-12: committed state store (#115)

Implements ADR 0004's mechanics; nothing calls it yet (wiring is #100, run
records #108). Baseline `565562d`.

- `scripts/state_store.py`: `fetch` (always `git fetch origin main`, reads
  `FETCH_HEAD`), `replay` (hard-fails on any line failing the
  `id`/`kind`/`at`/`writer`/`schema` envelope, a duplicate id, or a torn final
  line), `new_event`, and `StateStore.commit` — push-as-CAS with subject
  `state: <writer> <intent> [skip ci]`; on rejection refetch, rebase, re-run
  the caller's `still_wins` predicate, retry up to the budget; a lost claim
  appends a `release` line and raises `ClaimLost`. Verified by subject plus
  event ids, never SHA. All failures are `StoreUnavailable`; the CLI
  (`replay`, `append`) exits **10** (`EXIT_STORE_UNAVAILABLE`).
- State file: `state/events.jsonl`. Commits are built with git plumbing on the
  fetched tip, so the writer's HEAD, index and working tree are never touched.
  Local mode (`local_store`, CLI `--local`) uses a bare clone at
  `~/.cache/trading-routine/state.git`, never the development checkout.
- Provisional, owned by #99: push budget `PUSH_BUDGET = 3` and the `release`
  kind name. Settled by #100: budget 5, kind `withdraw` (field `withdraws`).
- `.gitattributes`: `state/*.jsonl merge=union`. `protection-monitor.yml`:
  `permissions: contents: write` (no push yet).
- Checks: `tests/test_state_store.py` (50, offline, local bare repo as origin)
  plus the commands in AGENTS.md "Verification".

## Session 2026-10-13: the coordinator (#100)

Implements ADR 0010 on ADR 0004/0005. Baseline `df39494` (PR #135). Landed as
two PRs on the same ticket: #142 (core), then the helper wiring. No broker
calls; tests are offline (bare repo as origin, stub broker, fake clock).

- `scripts/coordinator.py`: `coordinate(body, ...)` is the one entry point;
  `submit_entry.py`, `close_position.py` and `replace_stop.py` run their logic
  as its body, so routine call sites are unchanged. Lease replay (`fold`),
  wait / takeover after `expires_at` + 2 min, recovery per the §4 table (only
  `rr-<canceled id>` restoration, pushed before the restoring POST), push 1
  (`recorded`/`refused`), 5-minute mutation deadline, lost-response budget
  (3 re-POSTs of the same id, 5 s apart; 422 proves existence), push 2
  (outcome settled from broker state + release).
- Exit codes: 10 store unavailable (unchanged), **11** lease wait exhausted,
  **12** acted, outcome not recorded (alerts). Monitor: 10 when recovery could
  not run, 12 propagated from an action.
- Reservations reach the engine from the store in `submit_entry` (preflight),
  `validate_order.py` (buys; exit 10 if the store is unreachable) and
  `validate_mutation.py` (inside `alpaca.sh`, own intent excluded).
  `trades_this_week` counts any buy with `filled_qty > 0`: Alpaca probably
  leaves `filled_at` null on a partly filled then canceled order (forum and
  ccxt evidence, low–medium confidence; not observed on our account).
- The monitor runs recovery every live run (`--dry-run` reports the store's
  unfinished intents). `scripts/coordinator.py status|recover` CLI.
- Store selection: this checkout's origin by default; `TRADING_STATE_STORE=local`
  for local `/trade` (dedicated clone, ADR 0004 §3; the local commands set it
  since #144); `TRADING_STATE_REPO` for tests
  and drills. Tests can never reach the real origin (conftest points
  `TRADING_STATE_REPO` at a nonexistent path).
- Drill hooks for #112: `COORDINATOR_FAULT=after_record|after_cancel|after_post|before_release|after_recovery_push`
  exits 97 there; `lose_response` drops the first POST answer and lookup.
  Drill profile only. Routine text: #144 (below).
- Tests: `tests/test_coordinator.py`, `tests/test_coordinated_helpers.py`;
  existing helper tests now run each call against its own empty store
  (`tests/store_support.py`). Suite ~100 s locally (was ~47 s): every
  coordinated action does real git pushes.
- An independent review of the branch found five bugs, all fixed with
  regression tests: a lookup failure right after a POST could free the intent,
  and the rerun would buy again; a released `recorded` intent was resolved
  before expiry + skew; a store failure during recovery crashed the monitor;
  a failed push 1 after a recovery push raised `KeyError` and kept the lease;
  one unrestorable gap blocked every later action.
- Not verified: behaviour against GitHub's real push rejection through the
  cloud proxy, and a real lost response — both are #112 drills (real lost
  response and direct-to-GitHub rejection: green on 2026-10-13, see below).

## Session 2026-10-13: routine text for the coordinator (#144)

Text and wiring tests only; no code, no broker calls. #78 is still open, so
`routines/` and `.claude/commands/` were edited identically.

- Mutating copies (market-open, midday, `/trade`) carry a `## Coordinator
  exits (ADR 0010)` block, and every `ENTRY_EXIT` / `CLOSE_EXIT` /
  `REPLACE_EXIT` legend ends with 10/11 (nothing changed: no further mutation
  this run, email) and 12 (acted, outcome not recorded: do NOT rerun, log the
  JSON, email, `--incident` + `--intent`). `/trade` gained the entry and close
  legends it lacked. Buy validation handles `validate_order` exit 10; the
  market-open `protection_monitor --dry-run` handles exit 10 and any other
  exit.
- Every `.claude/commands` call to a script that touches the store carries
  `TRADING_STATE_STORE=local` (each Bash call is a fresh shell, so no
  `export`).
- Read-only routines run `coordinator.py status` (STEP 2b) and pass each
  non-terminal intent, stale lease and recent takeover (24 h, 72 h on a
  Monday, 7 days for the weekly review) to `run_record.py finish --incident`.
- Wiring tests: `tests/test_t3_unprotected_windows.py` (legends, buy exit
  10, monitor exits, local prefix) and `tests/test_run_record.py`
  (read-only status step).
- Not verified: an agent following the new text in a live routine; the
  takeover windows can report one takeover twice, which is intended.

## Session 2026-10-13: freeze-rehearsal drills (#112)

Baseline `234ccad`. Runbook `docs/DRILLS.md`: 11 scenarios with induce /
expected terminal state / evidence / mode, the CI tests behind each, the
2026-10-13 live session's verdicts, and the freeze criterion with the tag
command (the owner tags; no agent does).

- Code: the state-store branch follows `ALPACA_PROFILE` (`main` production,
  `drill-state` drill; `scripts/state_store.py: store_branch`), used by the
  coordinator, run records and the store CLI. Before this, a drill would have
  held production's lease and reserved its capacity. `drill-state` is seeded on
  origin; never merge it. `run_record.py` accepts `--routine drill --trigger
  local`, drill profile only.
- Tests: `tests/test_drills.py` (store isolation, drill run records,
  cross-midnight lost entry, missing history ×2, undelivered coordinator alert,
  and three checks that the runbook names real tests and records every live
  drill's verdict). `tests/store_support.make_origin` seeds `drill-state`.
- Live session `drill-20261013T132842Z-c54427` on `PA3YVVX6ERYG`: 6 of 8 live
  drills green (two writers incl. killed holder, crash after cancel, lost
  response, unavailable store, failed alert delivery, version mismatch). Red:
  drill 8 → #155 (fresh quotes refused when the host clock lags), drill 9 →
  #156 (heartbeat matches monitor runs by `name`, which is now the run-name,
  so it sees none). Account left flat and stop-free.
- Not verified: non-fast-forward rejection through the cloud proxy (local
  session pushed directly).
- Next: #155, #156, then the full live rerun and the owner's tag (child
  ticket on #93).

## Session 2026-09-20: execution controls for v2

- `risk_engine/versions.py`: `StrategyParams` with `V1` (frozen) and `V2`;
  `STRATEGY_VERSION` read once per CLI (`validate_order`, `validate_mutation`,
  `validate_stop_change`, `build_oto_order`, monitor, entry). Engine functions
  take `params`; v2 adds sector cap, sector-ETF exclusion, re-entry cooldown,
  7% entry band, conversion only at +5%, ladder 7% at +15%.
- `risk_engine/blotter.py` + `scripts/blotter.py`: FIFO round trips from
  `/account/activities/FILL` (`alpaca.sh activities`), `--check` against
  positions, `--cooldown`, `--sector-streaks`. Cooldown in `validate_order.py`
  comes from fills, not markdown.
- `scripts/heartbeat.py` + `.github/workflows/heartbeat.yml` (added 2026-09-29):
  daily liveness check after the close — every expected routine commit for a
  trading day (Alpaca calendar), one monitor success, no dashboard/tests
  failure — emails on a miss; also emails immediately when a watched workflow
  fails (`workflow_run`). Closes the "merged but never observed" gap.
- `risk_engine/monitor.py` + `scripts/protection_monitor.py` +
  `.github/workflows/protection-monitor.yml`: cron every 30 min on weekdays,
  but GitHub throttles it to ~2 runs/day (observed Sep 21-29: ~17:45Z and
  ~21:15Z); treat as a twice-daily coverage check, not a 30-min guard. No
  Claude, no ledger; renew, convert (v2: only at +5%), tighten per ladder;
  HOLD/STANDING reported; exit 5/7/8 emailed. Acts only via `replace_stop`.
  Service level since 2026-10-12 (ADR 0007): 90-min maximum protection-check
  delay during market hours, measured by the heartbeat from run history and
  reported as stale windows; alerts are delivery-verified (`email.sh` reads
  the Resend `last_event`; exit 9 = alert lost); market-open commits
  `market-open no-trade <date>` on no-trade days. Meeting the level needs an
  external dispatcher (owner decision, see PR for #103).
- `scripts/submit_entry.py` (`en-<day>-<sym>`, lookup before submit) and
  `scripts/close_position.py` (`cl-<day>-<sym>`, cancel confirmed, sell
  confirmed, exit 8 if naked). Both wired into `routines/market-open.md`,
  `routines/midday.md` and the `.claude/commands` copies as the only buy and
  exit paths. `memory/SECTORS.json` added. ADR 0003 records the design.
- Not done: routine wiring for rule 15; secrets for the workflow; any broker
  call, email, order or push from this session (all tests are offline).

## Verification on 2026-09-20

| Check | Result |
|---|---|
| `env -u DATABASE_URL .venv/bin/python -m pytest -q -m 'not integration'` | 358 passed; 21 integration tests deselected |
| `.venv/bin/python scripts/doctor.py` | ok; last log 2026-09-18; dashboard current; ledger not configured; broker not verified |
| `.venv/bin/python scripts/build_dashboard_data.py --check` | Committed generated data reproduced |
| `git diff --check` | Clean |

The Postgres integration suite, the broker, the email path and the GitHub
Actions workflow were not exercised. `STRATEGY_VERSION` is unset in every
cloud routine until the owner sets the repository variable, so cloud runs
stay on v1.

## Session 2026-09-19: paper results audit

- Pulled the paper account's full order, fill, fee and portfolio history
  read-only and reconciled it to equity exactly. Results, benchmark comparison,
  trade table and dated operational events are in
  [research 0006](research/0006-paper-results-reconciliation.md).
- Wrote [STRATEGY-ASSESSMENT.md](STRATEGY-ASSESSMENT.md): keep/modify/discontinue
  per rule, evaluation of the deployment backstop, $10,000 implications, and
  a predeclared funding criterion. Recommendation: do not fund on the current
  rulebook; freeze it as v1, specify v2, finish execution controls, run v2 in
  paper at $10,000.
- Live-state item for the next trading session: XLB's renewed fixed stop is
  2.4% below the Sep 18 close, inside rule 7's 3% buffer. The rulebook has no
  instruction for this case.
- Wrote [STRATEGY-SPEC.md](STRATEGY-SPEC.md): v1 frozen with its rulebook
  and prompt hashes at `07603ef`, per-rule enforcement class (engine, script,
  advisory), v1 known gaps and shadow procedure; v2 rules 1–15 with the
  engine/script/monitor target for each, $10,000 universe, decision-record
  fields, benchmarks, segment-start checklist, and the execution controls v2
  depends on. Model ID is not recorded anywhere in the repo and must be
  captured per run before a segment is scored. Two owner decisions are open
  in section 7 (review-threshold definition; target trim vs delete).
- Next engineering steps: version-parameterise the engine constants (stop
  band, trail ladder, sector cap, cooldown), productize the fill-based
  reconciliation as a script with tests, build the protection monitor that
  runs without Claude and without the ledger, move test orders out of the
  scored account.
- No orders, notifications, pushes or configuration changes were made.

## Session 2026-09-19: project access and workflow

- Corrected the distinction between the running paper trial and the proposed
  next evaluation phase following the owner's clarification. Reviewed strategy
  and execution gaps for a staged live pilot; recommendations do not change
  trading rules or authorize orders.
- Tried the Claude routines website through web access; it did not expose the
  private routine configuration. Plugin discovery found no suitable authenticated
  browser/routines integration. The owner subsequently supplied a screenshot:
  all five project routines are marked Active, and their displayed times match
  the documented Chicago schedules converted to Jerusalem for September 18.
  Full saved prompts, selected environment and timezone configuration remain
  uninspected. See [routine verification](ROUTINE-VERIFICATION.md).
- GitHub commits confirm research, midday, EOD and weekly outputs through
  September 18. Latest relevant tests, dashboard generation and Pages deployment
  succeeded. Local checkout was fast-forwarded while preserving our edits.

- All 80 files tracked at the inspected baseline were readable, including
  hidden command and CI files. The working tree was initially clean.
- Added root `AGENTS.md` with a short startup sequence, task map, project
  constraints, validation commands, and handoff maintenance instructions.
- Replaced duplicated Claude instructions with a pointer to the shared guide.
  README and project memory now distinguish engineering from trading startup.
- These onboarding changes are local and uncommitted. No scheduler
  update, broker operation, email, Git push, or deployment was performed.

## Verification on 2026-09-19

| Check | Result |
|---|---|
| `env -u DATABASE_URL .venv/bin/python -m pytest -q -m 'not integration'` | 287 passed; 21 integration tests deselected at `1d2d267` |
| `.venv/bin/python scripts/doctor.py` | Passed; dashboard current; latest parsed EOD 2026-09-18 after synchronization; process ledger configuration absent; broker not verified |
| `.venv/bin/python scripts/build_dashboard_data.py --check` | Committed generated data reproduced |
| `.venv/bin/python -m pytest -q tests/test_build_dashboard_data.py` | 24 passed after synchronization to `07603ef` |

The Postgres integration suite was not run in this session. Broker credentials,
current positions/protection, full cloud configuration, hosted ledger availability,
and rendered published dashboard contents were not verified. The screenshot
confirms displayed schedules; GitHub confirms successful Pages deployment. Local file access does not
establish external service access. Credential values were not inspected.

## Keeping this useful

At the next material engineering handoff, replace stale sections here with the
new baseline, changes, verification, and next work. Check Git for changes since
the baseline before acting. Keep task routing in `AGENTS.md`, design rationale
in ADRs, and trading history in `memory/`; avoid copying those documents here.
