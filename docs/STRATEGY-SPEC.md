# Versioned strategy specification

Written 2026-09-19. This document defines strategy **v1** (the rulebook as
run, frozen as the baseline) and **v2** (the proposed successor). It is the
contract that `docs/PAPER-EXPERIMENT.md` scores against. It changes nothing
in `memory/TRADING-STRATEGY.md`, the routines, or the risk engine: v2 becomes
operative only when its rules are written into those files and the pins in
section 5 are recorded for the new segment.

Evidence behind every v2 change is in
[STRATEGY-ASSESSMENT.md](STRATEGY-ASSESSMENT.md) and
[research 0006](research/0006-paper-results-reconciliation.md). Where this
spec and that evidence disagree, the evidence wins and this spec is wrong.

## 1. What a version is

A strategy version is the tuple below. Any change to an item creates a new
version and a new evaluation segment; a segment is never re-scored under a
later version.

| Pin | Where it lives | v1 value |
|---|---|---|
| Rulebook hash | `sha256 memory/TRADING-STRATEGY.md`, pinned per version in `docs/rulebook-pins.json`, whose `"active"` key is the one source for the approved version; every mutation path binds to it (see "Version binding" below) | `84e53ed1…516fa` at commit `07603ef` (v1, through 2026-09-24). **v1.1** from 2026-09-25: v1 engine + rule 14 (composition mandate, added by the weekly review in `c92afde` without a bump; MPC 2026-09-28 was the first rule-14 entry). v1 is closed and scored through 2026-09-24. **v1.2** from 2026-10-12: rules 4 and 7 state the standing-stop contract, checklist band 10% (ADR 0013); wording only, v1 engine. **v1.3** from 2026-10-12, same PR: rule 10 defined (20-session sector ban), rule 12/14 precedence, broad ETF defined (#105); wording only, v1 engine. |
| Prompt hash | `sha256` of `routines/*.md` and `.claude/commands/*.md` concatenated in `ls` order | `a9cbb897…bc12` at `07603ef` |
| Code commit | Git SHA the routine synced to; per run, the run record's `code_sha` / `code_subject` | `07603ef` (verified GitHub main, 2026-09-18) |
| Model ID | Cloud routine configuration; per run, the run record's `model_id` / `model_source` (ADR 0012) | Self-reported per run from the first run record on; no environment exposes it. **Runs before run records are unprovenanced** and are never backfilled |
| Universe | Section 2.2 / 3.2 | v1: undefined in writing; observed universe listed in 2.2 |
| Capital | Account starting equity | v1: $100,000 paper |
| Benchmarks | Section 4 | Identical for every version |

### Version binding (ADR 0011)

The approved version is `"active"` in `docs/rulebook-pins.json` (today
`v1.3`, engine `v1`). `scripts/strategy_version.bind()` binds a run to it when
three things agree:

- `STRATEGY_VERSION` is set to the approved engine (`v1`) or the full approved
  version (`v1.3`). Unset, malformed and different values all fail; unset no
  longer means v1.
- The rulebook marker equals the approved version.
- The rulebook's sha256 equals its pin.

| Path | Unbound behaviour |
|---|---|
| Routine prose gate (`python3 scripts/strategy_version.py`) | Exit 5 (env, marker or hash disagree) or 1 (pins unreadable); the routine emails and stops |
| `scripts/submit_entry.py` | Refuses: `version_binding_refused`, exit 3 (exit 8 if the held symbol is uncovered) |
| `scripts/close_position.py` | Refuses: same states and codes; nothing canceled, nothing sold |
| `scripts/replace_stop.py` | Refuses before any cancel (exit 3 or 8), **except restoration**: the old stop is already canceled or pending cancel from an earlier run, and the symbol is held without verified coverage. It places the `rs-` replacement or `rr-` exact restore under the approved version and emails a VERSION BINDING INCIDENT |
| `scripts/validate_mutation.py` (every `alpaca.sh` mutation) | Refuses everything but a sell stop with an `rs-`/`rr-` client id whose named stop is confirmed canceled while nothing protective rests; that one is validated under the approved version |
| `scripts/protection_monitor.py` | Plans under the approved version; `replace_stop` refuses every action except restoration; exit 6 and an alert on every run. With unreadable pins it verifies coverage and acts on nothing |

Read-only answers (already submitted, already replaced, close complete)
still work when the run is unbound.

Full v1 hashes:

```
rulebook  84e53ed169eec0265d59317fc60725759d1de9edf834b2552c60a37df46516fa
prompts   a9cbb8970d51670053f90b904cb9a15125ac0dc314c0be6831ebc4bc77cb4c12
```

Note on v1's prompt pin: the cloud prompts were thin pointers to `routines/*.md`
only from 2026-09-17. Before that, the cloud copies were stale pastes of
June-era prompts (see `routines/README.md`). The v1 segment scored in research
0006 therefore ran under **more than one effective prompt version**. That is
recorded as a known limitation of the v1 baseline, not corrected retroactively.

Enforcement classes used below:

- **Engine**: rejected by `risk_engine` before any broker mutation.
- **Script**: computed by a script and reported; the routine must act on it.
- **Monitor**: the scheduled protection monitor (`scripts/protection_monitor.py`,
  ADR 0009) checks or acts on resting state without Claude.
- **Judgement**: deliberately left to the model, with the reason recorded and
  the mechanical bound named: the rules that bound the harm a bad call can do
  (ADR 0015: the engine guards risk; the model owns selection).
- **Advisory**: text the routine is expected to follow; nothing checks it.
  Kept for record-keeping clauses (rule 7's trade-log record, the checklist's
  2:1 target, rule 14's waiver reason). No whole rule is Advisory.

## 2. Strategy v1 (frozen baseline)

Status: **running**. Segment start for scoring: 2026-04-27 close. The rule
column abbreviates `memory/TRADING-STRATEGY.md` at the active version (v1.3);
the rulebook's wording governs. "Observed" is the v1 segment record.

### 2.1 Rules and who enforces each (v1.3)

One row per rulebook rule plus the entry checklist; `tests/test_enforcement_table.py`
fails when a rule has no row or a row names no enforcing file. A row with
several clauses lists the class of each. Engine checks run in
`risk_engine/engine.py` through `scripts/validate_order.py` (buys and sells),
`scripts/validate_stop_change.py` (stop changes) and, on the exact payload of
every `alpaca.sh` mutation, `scripts/validate_mutation.py`.

| # | Rule (abbreviated) | Class | Enforced by | Observed in the v1 segment |
|---|---|---|---|---|
| 1 | No options, ever | Engine | `risk_engine/engine.py` `STOCKS_ONLY` | Held |
| 2 | 75–85% deployed | Engine (upper bound); Script (lower bound) | `risk_engine/engine.py` `MAX_DEPLOYMENT_PCT` = 85; `scripts/deployment_status.py` (lower bound, acted on through rule 12) | Below band 46 of 98 logged sessions, Apr 27 to Sep 18 (research 0006) |
| 3 | 5–6 positions, max 20% each | Engine | `risk_engine/engine.py` `MAX_POSITIONS`, `MAX_POSITION_PCT` | Held; four 20% sector ETFs was within the rule and was the main loss |
| 4 | Live GTC protective stop always; placed at 10% at entry (ADR 0002), converted to a 10% trail once that would not lower it; a held fixed stop is permitted protection (ADR 0013) | Engine (placement at entry); Monitor (coverage, conversion, held stop reported as a hold); routine executes conversion | `risk_engine/engine.py` `STOP_REQUIRED`, `STOP_DISTANCE` band 9.5–10.5%; `risk_engine/reconciliation.py` coverage and `risk_engine/monitor.py` conversion plan, run by `scripts/protection_monitor.py`; conversion in `routines/midday.md` STEP 2b via `scripts/replace_stop.py` | Every position covered; worst round trip NVDA −$1,823.96 (−9.23%, fills 2026-06-03 → 2026-06-09, against SPY −4.58% over the same fills, `python3 scripts/performance.py --trips`), worst of 15 closed from the Apr 27 close to the Sep 24 close (`python3 scripts/performance.py --through 2026-09-24`, broker records in `data/broker/`) |
| 5 | Cut losers at −7% manually | Script | `scripts/loss_cuts.py` computes the cut list from broker positions (`unrealized_plpc` ≤ −0.07; exit 5 = cuts due), run by `routines/midday.md` STEP 3, which validates and closes each listed symbol via `scripts/validate_order.py` and `scripts/close_position.py` or logs the engine refusal verbatim. "Manually" means the routine executes the exit, not a resting order; structurally late (2.3) | Fired at −8.05% realized (MSFT, fills 2026-06-03 → 2026-06-09, SPY −3.87% over the same fills); preempted by the trail at −7.46% (XLI, 2026-06-29 → 2026-09-14, SPY +2.94%); both `python3 scripts/performance.py --trips` |
| 6 | Tighten trail: 7% at +15%, 5% at +20% | Engine (validates the change); Monitor (triggers it) | `risk_engine/engine.py` `required_trail_percent`; `risk_engine/monitor.py` plans the tighten and `scripts/protection_monitor.py` places it; also `routines/midday.md` STEP 4 | Helped PLTR, MU; cut AMD's run short; XOM never reached +15% |
| 7 | Never place or move a stop within 3% of price; never lower; drift is a recorded hold; renewal at the same or higher level is never a violation | Engine (on every placement, change and renewal); Monitor (reports `standing` fixed stops); Advisory (trade-log record) | `risk_engine/engine.py` `validate_stop_change` (`STOP_NEVER_LOWERED`, `STOP_DISTANCE`) for a change, `validate_stop_placement` (3% minimum) for a stop with no floor, `validate_stop_renewal` for a renewal: a fixed stop at the floor rounded up to the cent passes inside 3% (only "below price" is checked); any higher level is a change and keeps the 3% minimum. Via `scripts/validate_stop_change.py` (`--renewal` on the price path) and `scripts/validate_mutation.py` (a fixed stop at the level of every resting or just-canceled floor is a renewal; #137); `risk_engine/monitor.py` `standing`; drift record and renewal gate in `routines/midday.md` STEP 2b/2c | XLB's renewed fixed stop sits 2.4% below the Sep 18 close |
| 8 | Max 3 new trades per week | Engine | `risk_engine/engine.py` `MAX_TRADES_PER_WEEK` | Bound in weeks 1–2 only |
| 9 | Follow sector momentum | Judgement | Selection, not safety: the engine guards risk; the model owns selection. v1 never defines "momentum", and defining it is a strategy change (ADR 0015). Exercised in `routines/pre-market.md` research; bounded by rules 3, 10, 14 (caps, sector ban, composition mandate); `risk_engine/engine.py` `UNMECHANISED["sector_momentum"]` | As a filter (single names, Apr 27 to Jun 30 close, 44 sessions, 13 closed round trips): +7.45% vs SPY +4.69%. As the holding (ETFs, Jun 30 to Sep 18 close, 56 sessions, 2 closed): −3.88% vs SPY +2.25%. Far below 30 closed trades: no edge either way. Ratios of `scripts/performance.py` runs; see research 0006's restatement |
| 10 | Exit a sector after 2 consecutive failed trades (FIFO round trip at a loss); no new entry in it, its ETF included, for 20 sessions after the second loss; nothing force-sold | Script | `scripts/blotter.py --sector-streaks` with `memory/SECTORS.json`, run before buys by `routines/market-open.md` STEP 3 and `.claude/commands/trade.md`; it prints `streak`, `banned` and `lifts_on` per recorded sector (`risk_engine/blotter.py` `sector_bans`) | Three tech losers in June; rule not invoked |
| 11 | Patience > activity | Judgement | A disposition, not a predicate (ADR 0015). Exercised in `routines/pre-market.md` (HOLD by default); bounded by rule 12 (Script: a forced add after 3 under-band sessions, `scripts/deployment_status.py`) | Used to justify 0–60% deployment for weeks |
| 12 | Deployment backstop: forced add after 3 under-band sessions, one deferral max; rule 14 constrains its instrument, never excuses it | Script | `scripts/deployment_status.py`, acted on in `routines/pre-market.md` and `routines/market-open.md` STEP 2c (fallback: the single name, else a broad ETF with a composition waiver) | Fired twice (XLK Aug 10, XLE Sep 17); both low-conviction ETF adds |
| 13 | Cash only, never margin | Engine | `risk_engine/engine.py` `SUFFICIENT_CASH` on `cash` | Held |
| 14 | Composition mandate: next new position is a single name while the book holds none (empty book included); a broad ETF needs a recorded composition waiver, one reason code (`COMPOSITION_WAIVER_REASONS`, `risk_engine/engine.py`; free text refused since #282); constrains WHAT, never WHETHER | Engine (refusal); Advisory (the waiver's reason is true and in RESEARCH-LOG) | `risk_engine/engine.py` `COMPOSITION_MANDATE` (`StrategyParams.composition_mandate`, broad-ETF list `BROAD_ETFS` in `risk_engine/versions.py`), via `scripts/validate_order.py --composition-waiver` and `scripts/validate_mutation.py`; `scripts/submit_entry.py --composition-waiver` records the waiver on the entry intent, where the `alpaca.sh` gate reads it; waiver written by `routines/pre-market.md` STEP 2c/4, `routines/market-open.md` STEP 2c/3, `.claude/commands/trade.md` | XLE (Sep 17) went to a sixth correlated ETF before the rule existed; MPC (Sep 28) was the first rule-14 entry |
| checklist | Entry checklist: catalyst, sector, stop 10% (9.5–10.5%), target ≥ 2:1 | Engine (stop band, via rule 4); Judgement (sector in momentum, as rule 9); Advisory (catalyst, target) | `routines/pre-market.md`; each unenforced item's reason in `risk_engine/engine.py` `UNMECHANISED`: `documented_catalyst` (a catalyst's presence is checkable, whether it is real is not); `checklist_sector_in_momentum` (rule 9 asked of one entry, bounded by rules 3, 10, 14); `checklist_target_two_to_one` (a record-keeping clause: in v1 nothing acts on the target and the proposal carries none, so a check would test a forecast, not a risk; size and stop, rules 3, 4, 7, bound the loss; proposed v2 rule 15 would make it operative) | No trade ever exited at target |

### 2.2 Universe as actually traded

v1 never defined a universe in writing. Observed: US large-cap single names
(AMD, NVDA, PLTR, XOM, MU, AVGO, MSFT, GOOGL, WMT) through June, then SPDR
sector ETFs (XLF, XLB, XLI, XLP, XLK, XLE). Seven F fills on 2026-08-11 were
engineering tests and are excluded from the v1 record.

### 2.3 Known gaps in v1, left as-is

These are frozen with the version. They are inputs to v2, not v1 patches.

- ~~Standing-state violation of rule 7.~~ Resolved in v1.2 (ADR 0013): drift
  to within 3% of a resting stop is a recorded hold, not a violation, and
  renewal at the same or higher level is never a rule-7 violation. The
  mutation gate allows a same-level renewal inside 3% (#137); a renewal that
  also raises the stop is a change and keeps the 3% minimum.
- Rule 5 is structurally late. `scripts/loss_cuts.py` computes the cut list
  and midday must act on it, but a scheduled check cannot fire at exactly −7%:
  a position can gap through the line between middays. GS read −4.14% at the
  2026-11-19 midday and −9.64% at the 2026-11-20 one (`unrealized_plpc` as the
  runs logged it, `memory/TRADE-LOG.md:4988` and `:5040`). Same-period SPY,
  from the GS entry fill (SPY 1-minute VWAP 738.81 at 2026-11-19 14:36 UTC,
  `data/broker/spy-fill-minutes.json`) to the run's read: −2.5% to −2.8% at
  the first (SPY VWAPs over 17:04-17:10 UTC, the run started 17:04;
  `scripts/alpaca.sh bars-minute SPY 2026-11-19T17:04:00Z 2026-11-19T17:10:59Z`,
  fetched 2026-12-08) and −5.06% at the second (the run started 17:04, the
  exit filled 17:05). It was cut at −9.73%, −$946.66 (fills 2026-11-19 14:36 UTC →
  2026-11-20 17:05 UTC; SPY −5.06% over the same fills; `python3
  scripts/performance.py --trips`). Since the engine arrived, the
  misses were timing, not the model ignoring the rule. The fix is v2 rule 5's
  resting −7% stop, a strategy change outside v1. The protection monitor stays
  stop-only: an unattended process gets no sell authority.
- Rule 6 tightening is triggered by the protection monitor (`risk_engine/monitor.py`
  plans it, `scripts/protection_monitor.py` places it) as well as midday STEP 4;
  its effective delay is the monitor's (ADR 0007, 90 minutes while open).
- Rule 10 is computed from fills by `scripts/blotter.py --sector-streaks`
  (sector per symbol from `memory/SECTORS.json`), not from the trade log.
- The trade log has no sector, catalyst, invalidation, or version field.

### 2.4 v1 as a shadow

From the start of the v2 segment, v1 continues as a **shadow**: each session
the routine records what v1 would have proposed (entries, exits, stop changes)
in the decision record with `strategy_version: v1-shadow`. Shadow proposals
are scored on the same quotes and never executed. This gives a
contemporaneous v1-vs-v2 comparison without a second broker account.

## 3. Strategy v2 (proposed)

Status: **not operative.** Segment start: the first session after (a) the
execution controls in section 6 are merged and tested, (b) the pins in
section 5 are recorded, (c) the paper account is reset to $10,000 or a
separate $10,000 paper account is opened. Whichever account is used, the
scored account carries no test orders.

Capital: **$10,000**. Every dollar figure below scales from that.

### 3.1 Rules

Changed rows are marked. Unchanged rows carry v1's text and enforcement.

| # | v2 rule | Change vs v1 | Enforcement target |
|---|---|---|---|
| 1 | No options, ever | — | Engine |
| 2 | Target deployment 75–85% of equity in the active sleeve **plus fallback** (rule 12). Total invested (active + SPY fallback) must be ≥ 75% at every EOD unless a declared cash condition is in force | **Modified**: the band is now filled by the fallback, not by forced sector bets | Engine lower bound at buy time cannot enforce a floor; Script computes EOD and the market-open routine must act. Cash condition is a dated record |
| 3 | Max 5 active positions, max 20% each; **at most 2 positions in the same GICS sector**; SPY fallback does not count toward the 5 or the sector limit | **Modified**: adds the sector concentration cap | Engine (new `MAX_SECTOR_POSITIONS` check; sector supplied by the proposal and recorded) |
| 4 | Live GTC protective stop on every active position at all times, entered via OTO fixed leg (ADR 0002). **Initial fixed leg at −7%** (6.5–7.5% below entry) | **Modified**: initial distance is 7%, not 10% | Engine (`STOP_DISTANCE` band parameterised per version) |
| 5 | **No manual cut.** The −7% fixed stop is the loss exit. When the position closes ≥ +5% above entry, the fixed stop is replaced by a **10% trailing stop** | **Replaced**: rule 5 becomes a resting order; the conversion is a triggered action | Engine validates; a new scheduled protection monitor (section 6) triggers the conversion without Claude |
| 6 | Tighten trail to **7% at +15%**. No 5% step | **Modified**: drops the +20%/5% step that exited AMD on May 6 before a further +27.9% to the Jun 4 close (SPY +3.17% over the same 20 sessions; research 0006 and `scripts/performance.py`), one trade | Engine (`_TRAIL_LADDER` per version); monitor triggers it |
| 7 | Never place or move a stop to within 3% of current price; never lower a stop. **If price drifts to within 3% of a resting fixed stop, leave it**; record the condition daily | **Clarified**: standing-state case now has an instruction | Engine on change; monitor reports the standing condition |
| 8 | Max 3 new active entries per ISO week; fallback SPY buys and sells are exempt | **Clarified**: fallback exempt | Engine (`MAX_TRADES_PER_WEEK`, symbol SPY excluded) |
| 9 | Sector momentum is an **entry filter** for single names: a candidate's sector ETF must have outperformed SPY over the trailing 20 sessions on the observation date. **Sector ETFs are not eligible as active positions** | **Modified**: momentum filters; it is not the holding | Script computes the filter from daily bars and records it in the decision record; Engine rejects sector ETF symbols in the active sleeve |
| 10 | After 2 consecutive closed losers in the same sector, no new entry in that sector for 20 sessions | **Made computable**: sector recorded per trade; the counter is computed from broker fills | Script (blotter from fills); Engine rejects the entry when the counter is in force |
| 11 | *(deleted)* | **Discontinued**: "patience" replaced by rule 12's explicit cash conditions | — |
| 12 | **Fallback**: capital that would leave total invested below 75% with no qualifying signal is held in **SPY**. Cash below 75% is permitted only under a **declared market-wide risk condition** with a dated expiry (max 10 sessions, renewable with a new record). No forced active entry ever | **Replaced**: SPY fallback instead of forced leadership add | Script (EOD deployment incl. fallback); the market-open routine executes the fallback; the cash declaration is a record the script checks |
| 13 | Cash only, never margin; sizing reads settled `cash` | — | Engine |
| 14 | **Cooldown**: no re-entry in a name within 10 sessions of a stop-out or cut in that name | **New** | Engine (from the fill-based blotter) |
| 15 | **Target**: each entry records a target at ≥ 2:1 reward-to-risk against the 7% stop (so ≥ +14%). At target, **trim one third** and leave the remainder on the trailing stop | **Modified**: the checklist target becomes operative | Engine validates the record exists; monitor triggers the trim |

Whole-share sizing at $10,000: a 20% position is $2,000. Candidates priced
above $500 are excluded (a single share would exceed 25% of the position's
rounding tolerance); price floor $10 per section 3.2.

### 3.2 Universe

- Active sleeve: US-listed common stocks and ADRs, price between $10 and $500
  on the observation date, 20-session average dollar volume above $50M.
- Excluded from the active sleeve: ETFs and ETNs of any kind, options, OTC,
  anything the engine already rejects.
- Fallback instrument: SPY only.
- Sector assignment: GICS sector as reported by the data provider on the
  observation date, recorded in the decision record. The sector ETF used for
  rule 9 is the SPDR sector fund for that sector.

### 3.3 Decision record fields (both versions from the v2 segment start)

Per `docs/PAPER-EXPERIMENT.md`, each candidate, traded or not, records:
symbol, observation timestamp, sources cited, sector, rule-9 filter result,
forecast (direction, horizon in sessions, probability), invalidation
condition, proposed entry, stop, target, reason to trade or pass,
`strategy_version` (`v2` or `v1-shadow`), and the risk-engine result. A
later review never edits a prior record; it appends.

## 4. Benchmarks and scoring (identical for every version)

- **SPY total return** on identical dates, IEX daily closes, `adjustment=all`.
- **Exposure-matched SPY**: SPY's daily return scaled by the prior day's
  invested fraction. Under v2 the fallback should make this converge on SPY;
  divergence measures declared cash conditions.
- **v1 shadow**: the shadow book marked at the same closes.
- Bot equity from **broker daily closes** (`portfolio/history`, shifted one
  day per research 0006), never from the EOD log's intraday snapshot.
- Metrics: net return, max drawdown on closes, average invested fraction,
  turnover, execution shortfall (fill vs decision-record quote), fees,
  operating cost per month (model, research, hosting; currently unrecorded
  and must be logged from the segment start), relative return to each
  benchmark. Forecasts scored at their declared horizon.
- Operational metrics reported separately: missed routines, incomplete
  decision records, unreconciled orders, duplicate submissions, uncovered
  quantity-minutes, incident duration.

## 5. Segment start checklist (v2)

Record in `docs/PROJECT-STATUS.md` and in the first decision record of the
segment:

1. Rulebook hash and prompt hash after the v2 rules are written into
   `memory/TRADING-STRATEGY.md`, `routines/*.md`, `.claude/commands/*.md`.
2. Code commit the routines sync to; confirm the cloud prompts are the thin
   pointer template.
3. Model ID from the cloud routine configuration, per routine.
4. Account ID, starting equity ($10,000), and confirmation that no test order
   has ever been placed in it.
5. Operating-cost log started (monthly model, research, hosting spend).
6. Benchmark data source and adjustment setting.
7. Owner decision on the two open items in section 7.

## 6. Execution controls v2 depends on

v2 cannot start before these exist and are tested; they are the engineering
milestone in `docs/PROJECT-STATUS.md`.

| Control | Why v2 needs it | Status (2026-09-20) |
|---|---|---|
| Idempotent buys (stable client order ID, durable intent before submit) | Rule 8 and rule 14 counts are meaningless if a retry double-submits | `scripts/submit_entry.py`: client ID `en-<YYYYMMDD>-<SYM>`, lookup before submit, confirm by ID. Intent is the ID itself, not a durable store. |
| Recovered cancel-to-close exits | Rule 15 trim and any thesis-break close must complete after process death | `scripts/close_position.py`: cancel confirmed by poll, sell `cl-<YYYYMMDD>-<SYM>`, resumes on rerun, exit 8 if naked. |
| Full broker lifecycle recording, blotter rebuilt from fills | Rules 10 and 14 are computed from fills, not from markdown | `risk_engine/blotter.py` + `scripts/blotter.py`: FIFO round trips from `/account/activities/FILL`; cooldown and sector streaks derived from it. |
| Protection monitor that runs without Claude and without the ledger | Rules 5, 6, 7 (standing) and 15 are triggered actions; the Sep 8–16 outage showed protection must not depend on the ledger | `risk_engine/monitor.py` + `scripts/protection_monitor.py` + `.github/workflows/protection-monitor.yml` (30-min cron, paper endpoints hardcoded). Secrets set and dry run observed 2026-09-29; GitHub throttles the cron to ~2 runs/day, so routines must not defer protection work to it. |
| Version-parameterised engine constants (stop band, trail ladder, sector cap, cooldown) | v1 shadow and v2 are validated by the same engine under different parameters | `risk_engine/versions.py`: `V1`, `V2`; the approved version in `docs/rulebook-pins.json` selects them, and `STRATEGY_VERSION` must agree at every mutation path (ADR 0011). |

Rule 15 (trim at target) has no script yet; it waits on the owner decision in
section 7.

## 7. Open decisions for the owner

Neither blocks writing v2 into code; both must be answered before the segment
starts (section 5, item 7).

1. **Review threshold definition.** `docs/LIVE-READINESS.md` proposes pausing
   new entries at $1,000 net loss from initial. Scaled v1 history never hit
   that but would have hit a $1,000 **peak-to-trough** rule on Sep 16. Choose
   one; the spec recommends peak-to-trough because it catches the failure
   mode v1 actually exhibited (a long decline from a high).
2. **Rule 15 target trim vs delete.** The spec proposes the one-third trim.
   The alternative is to delete the target from the record entirely. Deleting
   is simpler; trimming is the only way the 2:1 checklist item ever becomes
   evidence.

## 8. Funding criterion (restated from the assessment)

Open a supervised live pilot only if the v2 segment passes the 30-session
operational gate in `docs/PAPER-EXPERIMENT.md` with zero unexplained
reconciliation differences, **and** v2 is at or above exposure-matched SPY
after costs over its segment. Thirty sessions cannot prove edge; they can
prove the machinery and rule out obvious harm. No document in this repository
authorizes live trading.
