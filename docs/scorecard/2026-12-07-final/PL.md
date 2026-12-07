# PL: Prompt and LLM discipline

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

**Merged grade: A**  (grade computed from criteria: Claude A, Codex A)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| PL1 | C | met | met | — | **met** |
| PL2 | C | met | met | — | **met** |
| PL3 | B | met | met | — | **met** |
| PL4 | B | met | met | — | **met** |
| PL5 | B | met | met | — | **met** |
| PL6 | A | met | met | — | **met** |
| PL7 | A | met | met | — | **met** |
| PL8 | A | met | met | — | **met** |

Raw grader output: [claude](PL-claude.json), [codex](PL-codex.json).

## PL1 (C): met

> Prompts are files under version control, and each scheduled job runs a named prompt file.

**claude: met.** All prompts are versioned files, and committed run records show each scheduled routine ran a named routines/<name>.md. Spot-checked hashes match the file at the recorded commit. The cloud cron config itself lives off-repo; only the thin-prompt template is committed (routines/README.md).

- $ git ls-files \| grep -E 'routines/\|prompts/\|.claude/commands' -> routines/{pre-market,market-open,midday,daily-summary,weekly-review}.md, prompts/{grader,perplexity-system,tiebreak}.v1.txt, .claude/commands/*.md
- `scripts/run_record.py:64@0017cfe5410be1bf2b587a163c5a440146e5fae4 (CLAUDE_ROUTINES set; start records command_file + command_sha256, START_FIELDS lines 85-101)`
- $ python3 summary of state/events.jsonl run starts -> command_file Counter: routines/pre-market.md 40, routines/daily-summary.md 39, routines/market-open.md 36, routines/midday.md 35, routines/weekly-review.md 8, .github/workflows/protection-monitor.yml 61
- $ git show 968c7f6b:routines/daily-summary.md \| shasum -a 256 -> afb6768f...b0ec (equals command_sha256 of run daily-summary-20261012T201439Z-fe1f5e); git show da567dfa:routines/market-open.md -> a98c81ae...fa22 (equals run market-open-20261015T133553Z-a47d04)

**codex: met.** All five scheduled model jobs name tracked prompt files. Across 158 cloud starts, every recorded prompt digest matched the file at that run’s recorded commit.

- $ git ls-files 'routines/*.md' '.claude/commands/*.md' 'prompts/*.txt' → excerpt: prompts/grader.v1.txt prompts/perplexity-system.v1.txt prompts/tiebreak.v1.txt routines/README.md routines/daily-summary.md routines/market-open.md routines/midday.md routines/pre-market.md routines/weekly-review.md
- $ jq -rs '[.[]\|select(.kind=="run" and .op=="start" and .trigger=="cloud")]\|map(.command_file)\|unique[]' state/events.jsonl → routines/daily-summary.md routines/market-open.md routines/midday.md routines/pre-market.md routines/weekly-review.md
- `scripts/run_record.py:434@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL2 (C): met

> The model reaches the broker only through deterministic scripts: prompt files direct every mutation through the gate scripts, and the raw broker wrapper enforces the gate itself.

**claude: met.** Prompts send mutations through validate_order/submit_entry/close_position/replace_stop. The raw wrapper re-validates every mutating command in-process, so ALPACA_RISK_OK alone cannot approve a mutation.

- `scripts/alpaca.sh:4@0017cfe5410be1bf2b587a163c5a440146e5fae4 'set -euo pipefail'`
- scripts/alpaca.sh:116-134@0017cfe5410be1bf2b587a163c5a440146e5fae4 (order\|close\|close-all\|cancel\|cancel-all refuse exit 5 without ALPACA_RISK_OK, then run validate_mutation.py on the exact body, then _verify_account, before any HTTP)
- routines/market-open.md:161@0017cfe5410be1bf2b587a163c5a440146e5fae4 (stop changes via scripts/replace_stop.py); routines/midday.md:250 (cuts via scripts/close_position.py)
- tests/test_t1_validate_gate.py:75 test_mutating_cmd_refuses_without_risk_ok; :94 test_flagged_mutation_still_requires_valid_payload_and_state; tests/test_broker_boundary.py:116 test_changed_quantity_never_reaches_post
- $ uv run --offline pytest -q tests/test_replay.py tests/test_strategy_version.py tests/test_broker_boundary.py tests/test_run_record.py tests/test_risk_engine_inputs.py tests/test_mutation_validation.py -> 338 passed in 30.63s

**codex: met.** The trading prompts route entries, exits and stop replacements through scripts. The raw wrapper validates the exact command and argument before submission, rejects bulk mutations, and passed fake-transport tests showing that an oversized order and an unprotected buy produce no POST.

- `routines/market-open.md:273@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/midday.md:250@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/midday.md:301@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.claude/commands/trade.md:151@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:116@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:130@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:224@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_broker_boundary.py:106@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_broker_boundary.py:116@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_broker_boundary.py:125@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL3 (B): met

> Model output that drives an action is parsed into a structured proposal and validated before the engine sees it, and a malformed proposal is refused (test).

**claude: met.** The model's proposal becomes a typed OrderProposal or a validated JSON order body before the engine sees it. Tests show malformed proposals are refused (338 tests passed, above).

- risk_engine/models.py:239-262@0017cfe5410be1bf2b587a163c5a440146e5fae4 (OrderProposal 'Untrusted input by definition': symbol/side/qty/price coerced and validated, non-whole/non-positive qty refused)
- tests/test_risk_engine_inputs.py:68 test_a_symbol_that_is_not_a_ticker_is_not_accepted; :82 test_a_non_positive_order_price_is_not_accepted; :101 test_a_buy_with_both_a_stop_and_a_trail_is_refused
- `tests/test_risk_engine_fail_closed.py:30 test_a_boolean_order_field_is_not_accepted`
- `tests/test_t1_validate_gate.py:94 (order body '{}' with ALPACA_RISK_OK=1 is refused, exit in (2,3,4))`

**codex: met.** The mutation gate parses JSON, checks the allowed fields and protective-leg structure, and constructs a validated OrderProposal before calling the engine. Tests exercised refusals for an unknown field, a malformed stop leg and boolean share quantities.

- `scripts/validate_mutation.py:228@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:310@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:335@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/models.py:251@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:377@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_mutation_validation.py:69@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_mutation_validation.py:225@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL4 (B): met

> Prompts are thin: for a sample of 5 engine-enforced rules, no prompt file states a threshold that differs from the code value. One contradiction makes this unmet.

**claude: met.** Sample (chosen as the five headline v1 engine thresholds): max_positions 6, max_position_pct 20, max_trades_per_week 3, max_deployment_pct 85, min_stop_distance 3 (plus the entry band and trail ladder). Every prompt statement found by grep matches the code value; 7% and +5% mentions are explicitly labelled v2.

- risk_engine/versions.py:140-157@0017cfe5410be1bf2b587a163c5a440146e5fae4 (V1: max_positions=6, max_position_pct=20, max_trades_per_week=3, max_deployment_pct=85, min_stop_distance_pct=3, entry_stop_band 9.5-10.5, trail_ladder 20->5, 15->7); docs/rulebook-pins.json active v1.3 = v1 engine
- routines/market-open.md:220-222@0017cfe5410be1bf2b587a163c5a440146e5fae4 'max 20% size, max 3 trades/week, sufficient cash, 85% deployment ceiling' and 'the engine owns them'
- `memory/TRADING-STRATEGY.md:26 '5-6 positions at a time, max 20% each'; :40 'Tighten trail: 7% at +15%, 5% at +20%'; :41 'within 3% of current price'`
- routines/midday.md:198@0017cfe5410be1bf2b587a163c5a440146e5fae4 '9.5–10.5% band, 3% minimum'; .claude/commands/conviction.md:51 '5-6 positions / max 20% each / max 3 new trades per week'

**codex: met.** I chose five numbered rules governing entry capacity and protective-stop placement under the approved strategy. The prompt files agreed with the engine on rule 2 (85% deployment ceiling), rule 3 (six positions, 20% each), rule 4 (10% initial stop, 9.5–10.5% accepted), rule 7 (3% minimum for a new or raised stop) and rule 8 (three new trades per week).

- `$ STRATEGY_VERSION=v1 python3 scripts/strategy_version.py → STRATEGY_VERSION: v1 (env v1, approved v1.3, rulebook pinned)`
- `risk_engine/versions.py:144@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/versions.py:151@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.claude/commands/conviction.md:50@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/market-open.md:221@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/market-open.md:226@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/midday.md:198@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/midday.md:206@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL5 (B): met

> The record answers "what did the model propose, and what happened": for a sampled trading day, the grader traces at least one proposal to its engine verdict and its broker outcome using only committed records.

**claude: met.** Sampled 2026-11-18 because it had a midday action. Traced the MRK cut from proposal and intent to the engine APPROVED verdict to the broker fill (order b2c27c71, 110 @ 139.68), using only committed records. The approval verdict lives in the model-written trade log, not in a machine record.

- state/events.jsonl:405-408@0017cfe5410be1bf2b587a163c5a440146e5fae4 (run midday-20261118T170438Z-4de08e: intent cl-20261118-MRK recorded/acknowledged; finish actions 'sell MRK 110 @ 139.68 (cut at -7%, cl-20261118-MRK)')
- memory/TRADE-LOG.md:4925@0017cfe5410be1bf2b587a163c5a440146e5fae4 'validate_order.py --symbol MRK --qty 110 --side sell --price 139.8967 → APPROVED, exit 0 ... market sell cl-20261118-MRK (order b2c27c71)'
- $ python3 -I filter of data/broker/activities.json for MRK 2026-11-18 -> {'activity_type': 'FILL', 'side': 'sell', 'qty': '110', 'price': '139.68', 'order_id': 'b2c27c71-742e-40ce-9573-649b3f584a51', 'transaction_time': '2026-11-18T17:05:10.81219Z'}
- `state/events.jsonl:413 (intent cl-20261118-MRK state complete)`

**codex: met.** I chose November 5 because the market-open record contains both a refused attempt and a filled retry, and traced the retry. The model proposed buying 110 MRK at a reference price of $151.16 with a $136.04 stop, the engine returned APPROVED, and intent en-20261105-MRK-2 led to broker order a5c66f7e-94ad-46cb-8951-f21e70804991, whose three fills totaled 110 shares.

- `memory/TRADE-LOG.md:4501@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `memory/TRADE-LOG.md:4502@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `state/events.jsonl:278@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `state/events.jsonl:282@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `data/broker/activities.json:2381@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `data/broker/activities.json:2395@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `data/broker/activities.json:2409@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL6 (A): met

> The golden-set cases (TE6) come from real model output: each case cites the dated run or incident it was recorded from.

**claude: met.** Every golden case is named and dated for a real routine run and cites verbatim log lines or run ids. A provenance test checks that each quote appears where its case says.

- $ python3 -I listing of replay/cases/*.json -> 27 cases, each with date 2026-09-25..2026-11-27, routine, and 15-46 sourced 'from' citations; 26 cite run:<run id> records
- `replay/cases/2026-09-25-rulebook-edit-without-bump.json (model_wrote cites replay/rulebook/c92afde-after.md:55; counterfactual names commit c92afde)`
- tests/test_replay.py:172 test_every_cited_quote_is_found_where_the_case_says; :90 test_the_golden_set_holds_at_least_twenty_cases; :124 test_a_bare_number_in_a_gate_input_is_refused
- `$ pytest tests/test_replay.py (within 338 passed)`

**codex: met.** All 27 cases passed both source-quote verification and verdict replay. I matched 22 model excerpts to dated trade-log entries, four to dated research-log entries, and the remaining rulebook edit to the weekly-review commit’s exact file contents. That case labels the later pin’s verdict as counterfactual.

- $ python3 -m pytest -q tests/test_replay.py -k 'every_cited_quote_is_found_where_the_case_says or every_recorded_case_still_gives_its_recorded_rulings' → 54 passed, 24 deselected in 0.97s
- `scripts/replay.py:257@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:97@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:172@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `c92afdeb9af51e7e3aac70a84c8efdf0745f87bb — weekly review 2026-09-25`
- `replay/cases/2026-09-25-rulebook-edit-without-bump.json:11@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL7 (A): met

> The model cannot rewrite its own rules: the rulebook or prompt a run uses is pinned (for example by hash), and a mismatch halts the run (code plus test).

**claude: met.** The rulebook is pinned by hash. A mismatch makes the routine halt, and the engine refuses every mutation except protective-stop restoration, all covered by tests. Caveat: routines can push to main, so a run that edited both the rulebook and the pins file would not be stopped by code.

- scripts/strategy_version.py:1-25@0017cfe5410be1bf2b587a163c5a440146e5fae4 (rulebook sha256 must equal docs/rulebook-pins.json active pin; bind() called by every mutation path; CLI exit 5 on mismatch)
- `scripts/validate_mutation.py:46@0017cfe5410be1bf2b587a163c5a440146e5fae4 'from scripts.strategy_version import bind'`
- `routines/market-open.md:119@0017cfe5410be1bf2b587a163c5a440146e5fae4 (strategy_version.py failure -> email, run_record finish --incident, exit 1)`
- tests/test_strategy_version.py:59 test_edited_rulebook_without_bump_is_an_error; :115 test_cli_exit_codes; tests/test_mutation_validation.py:142 test_unbound_runner_cannot_buy; tests/test_replay.py:57 test_the_unbumped_rulebook_edit_is_refused_by_the_pin_and_blocks_the_next_buy
- `$ python3 summary of run starts -> (rulebook_version, rulebook_pinned) = ('v1.3', True): 221`

**codex: met.** The gate recomputes the rulebook’s SHA-256 digest and exits 5 on a mismatch. Market-open and midday then record the incident and exit, and the replay test confirms that an unapproved edit also blocks the next buy at the mutation gate.

- `docs/rulebook-pins.json:24@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/strategy_version.py:129@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/strategy_version.py:175@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/market-open.md:119@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/midday.md:118@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_strategy_version.py:59@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:57@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## PL8 (A): met

> Each run records the model and the prompt or rulebook version it used.

**claude: met.** Every recorded run since 2026-10-12 stores its model id and its rulebook and prompt versions and hashes. Runs before run records existed are unprovenanced, as scripts/run_record.py:22-24 admits. Model ids are self-reported.

- scripts/run_record.py:85-101@0017cfe5410be1bf2b587a163c5a440146e5fae4 (START_FIELDS include rulebook_version, rulebook_sha256, command_file, command_sha256, model_id, model_source); :241 model run without model refused
- `tests/test_run_record.py:265 test_a_model_run_that_names_no_model_is_refused_and_never_stored; :288 test_a_placeholder_or_blank_model_id_is_refused`
- $ python3 summary of state/events.jsonl -> model Counter {('claude-opus-5-5','self-reported'):149, (None,'not-applicable'):61 [protection-monitor only], ('claude-opus-5','self-reported'):11}; all 221 starts carry rulebook_version v1.3 and command_sha256

**codex: met.** All 160 recorded model-run starts name a model and rulebook version, and their prompt and rulebook hashes matched the files at their respective commits. The 61 deterministic protection-monitor starts mark the model as inapplicable.

- $ jq -sc '[.[]\|select(.kind=="run" and .op=="start" and .routine!="protection-monitor")] \| {model_runs:length, complete:map(select((.model_id\|type)=="string" and (.command_sha256\|length)==64 and (.rulebook_sha256\|length)==64 and (.rulebook_version\|length)>0))\|length}' state/events.jsonl → {"model_runs":160,"complete":160}
- `scripts/run_record.py:338@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/run_record.py:430@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_run_record.py:265@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -m pytest -q tests/test_replay.py tests/test_strategy_version.py tests/test_mutation_validation.py tests/test_broker_boundary.py tests/test_run_record.py → 259 passed in 24.74s

## Top gaps (as reported by each grader)

**claude:**
- PL7 (met, but weakest): routines can push to main, so a run that edited both memory/TRADING-STRATEGY.md and docs/rulebook-pins.json would not be stopped by code. Fix: protect the pins file with branch protection or CODEOWNERS that the routine actor cannot bypass, plus a test or CI check that refuses pin changes from routine commits.
- PL5 (met, but relies on prose): the engine's APPROVED verdict for actions exists only in the model-written TRADE-LOG.md. Fix: have the gates write a machine record of approvals (refusal_inputs already does this for refusals) onto the run's finish record.
- PL8 (met, with a history gap): model ids are self-reported, and runs before 2026-10-12 have no record. Fix: take the model id from the host environment (env:ANTHROPIC_MODEL) for cloud routines, and record that the earlier period is unprovenanced in the scorecard.

**codex:**
