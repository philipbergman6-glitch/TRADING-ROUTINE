# PL: Prompt and LLM discipline

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A, Codex B)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| PL1 | C | met | met | — | **met** |
| PL2 | C | met | met | — | **met** |
| PL3 | B | met | met | — | **met** |
| PL4 | B | met | met | — | **met** |
| PL5 | B | met | met | — | **met** |
| PL6 | A | met | met | — | **met** |
| PL7 | A | met | unmet | met | **met** |
| PL8 | A | met | unmet | unmet | **unmet** |

Raw grader output: [claude](PL-claude.json), [codex](PL-codex.json), [tiebreak](PL-tiebreak.json).

## PL1 (C): met

> Prompts are files under version control, and each scheduled job runs a named prompt file.

**claude: met.** Every scheduled model job names a version-controlled prompt file. The committed run records show each cloud trigger ran its routines/<name>.md, with a command_sha256. The scheduler config itself is outside the repo, so I verified this from the run records rather than the cron definitions.

- `routines/README.md:13-15@b1e5d47f754d3526e47430eaba501c875322c344 (the thin cloud prompt only says 'Read routines/<name>.md IN FULL, then execute it exactly')`
- $ git ls-files routines prompts .claude/commands -> routines/{pre-market,market-open,midday,daily-summary,weekly-review}.md, prompts/*.v1.txt, .claude/commands/*.md (all under version control)
- $ python3 (count of run start records in state/events.jsonl by routine/trigger/command_file) -> ('daily-summary','cloud','routines/daily-summary.md') 40; ('market-open','cloud','routines/market-open.md') 37; ('midday','cloud','routines/midday.md') 36; ('pre-market','cloud','routines/pre-market.md') 42; ('weekly-review','cloud','routines/weekly-review.md') 8; ('protection-monitor','schedule','.github/workflows/protection-monitor.yml') 62

**codex: met.** All 163 recorded cloud starts across the five scheduled model jobs name the corresponding tracked routine file. I recomputed each file’s SHA-256 at the run’s recorded code commit and all 163 matched.

- $ git ls-tree --name-only b1e5d47f754d3526e47430eaba501c875322c344:routines → README.md daily-summary.md market-open.md midday.md pre-market.md weekly-review.md
- `state/events.jsonl:1@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:5@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:33@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:49@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:67@b1e5d47f754d3526e47430eaba501c875322c344`
- $ git diff --exit-code b1e5d47f754d3526e47430eaba501c875322c344 -- . ':(exclude)docs/scorecard' ':(exclude)docs/SCORECARD.md' && echo 'All non-scorecard files match the requested commit' → All non-scorecard files match the requested commit

## PL2 (C): met

> The model reaches the broker only through deterministic scripts: prompt files direct every mutation through the gate scripts, and the raw broker wrapper enforces the gate itself.

**claude: met.** The wrapper enforces the gate itself: even with the flag set, every mutating body is re-validated by validate_mutation.py. The prompts send every mutation through the validate/coordinator scripts.

- scripts/alpaca.sh:115-133@b1e5d47f754d3526e47430eaba501c875322c344 (order\|close\|close-all\|cancel\|cancel-all exit 5 without ALPACA_RISK_OK=1, then run validate_mutation.py on the exact body under set -euo pipefail)
- `scripts/validate_mutation.py:226-250@b1e5d47f754d3526e47430eaba501c875322c344 (binds to the strategy version and validates against the engine)`
- $ grep -nE 'alpaca.sh (order\|close\|cancel...)' routines/*.md .claude/commands/*.md -> only 5 raw 'ALPACA_RISK_OK=1 bash scripts/alpaca.sh order' lines (ledger templates); all other mutations go through submit_entry.py/replace_stop.py/close_position.py
- $ uv run --frozen pytest -q tests/test_broker_boundary.py tests/test_mutation_validation.py tests/test_t1_validate_gate.py ... -> 452 passed (includes test_mutating_cmd_refuses_without_risk_ok, test_flagged_mutation_still_requires_valid_payload_and_state, test_workflow_requires_validate_order_before_mutations)

**codex: met.** The trading prompts route entries, exits and stop changes through deterministic scripts. The raw wrapper validates the exact mutation before sending it, and the fake-transport test confirms that a changed quantity produces a refusal and zero POSTs even with the caller’s approval flag set.

- `routines/market-open.md:283@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/midday.md:209@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/midday.md:250@b1e5d47f754d3526e47430eaba501c875322c344`
- `.claude/commands/trade.md:151@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:116@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:130@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:231@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_broker_boundary.py:120@b1e5d47f754d3526e47430eaba501c875322c344`

## PL3 (B): met

> Model output that drives an action is parsed into a structured proposal and validated before the engine sees it, and a malformed proposal is refused (test).

**claude: met.** Model-issued commands and order bodies are parsed into OrderProposal and validated before the engine rules run. Tests show malformed proposals and bodies are refused.

- risk_engine/models.py:389-412@b1e5d47f754d3526e47430eaba501c875322c344 (OrderProposal, 'Untrusted input by definition', validates symbol/side/qty/price/stop on construction)
- `tests/test_t1_validate_gate.py:94@b1e5d47f754d3526e47430eaba501c875322c344 (alpaca.sh order '{}' with ALPACA_RISK_OK=1 refused with exit 2/3/4)`
- `tests/test_risk_engine_inputs.py:68,82,101@b1e5d47f754d3526e47430eaba501c875322c344 (bad ticker, non-positive price, stop+trail together refused)`
- `$ uv run --frozen pytest -q tests/test_t1_validate_gate.py -k flagged_mutation -> 2 passed`

**codex: met.** Both the model-facing CLI and the JSON mutation gate construct an OrderProposal before calling the engine. Construction validates the symbol, side, price and whole-share quantity; the malformed-quantity test verifies refusal for both JSON boolean values.

- `scripts/validate_order.py:337@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:235@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:346@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/models.py:401@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:388@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_mutation_validation.py:238@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -m pytest -q tests/test_replay.py tests/test_strategy_version.py tests/test_mutation_validation.py tests/test_broker_boundary.py tests/test_run_record.py → 292 passed in 41.97s

## PL4 (B): met

> Prompts are thin: for a sample of 5 engine-enforced rules, no prompt file states a threshold that differs from the code value. One contradiction makes this unmet.

**claude: met.** I sampled the 5 rules the prompts state most often: position size 20%, trades/week 3, deployment 85%, minimum stop distance 3%, and loss cut -7% (I also checked the 10% entry band and the trail ladder). Every prompt value matches the code. The '5-6 positions' range matches v1's maximum of 6.

- risk_engine/versions.py:149-157@b1e5d47f754d3526e47430eaba501c875322c344 (V1: max_position_pct 20, max_trades_per_week 3, max_deployment_pct 85, min_stop_distance_pct 3, entry_stop_band 9.5-10.5, trail_ladder 20->5, 15->7)
- `scripts/loss_cuts.py:39@b1e5d47f754d3526e47430eaba501c875322c344 (CUT_AT_PLPC = -0.07)`
- `routines/market-open.md:231@b1e5d47f754d3526e47430eaba501c875322c344 ('max 20% size, max 3 trades/week ... 85% deployment ceiling')`
- `routines/midday.md:184,198,224@b1e5d47f754d3526e47430eaba501c875322c344 ('< 3%', '9.5–10.5% band, 3% minimum', '-7%')`
- memory/TRADING-STRATEGY.md:39-45@b1e5d47f754d3526e47430eaba501c875322c344 ('Cut losers at -7%', '7% at +15%, 5% at +20%', 'within 3%', 'Max 3 new trades per week')

**codex: met.** I chose five numbered rules covering sizing, stop management and trade frequency under active rulebook v1.3. Across routines, local commands and standalone prompts, I found no conflicting threshold for rule 2 (85% deployment ceiling), 3 (six positions, 20% each), 6 (7% trail at +15%, 5% at +20%), 7 (3% minimum on a new or raised stop), or 8 (three new trades per week).

- `docs/rulebook-pins.json:3@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/versions.py:149@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:267@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:282@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:325@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:351@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:596@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:659@b1e5d47f754d3526e47430eaba501c875322c344`
- `.claude/commands/conviction.md:51@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/market-open.md:231@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/midday.md:206@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/midday.md:283@b1e5d47f754d3526e47430eaba501c875322c344`

## PL5 (B): met

> The record answers "what did the model propose, and what happened": for a sampled trading day, the grader traces at least one proposal to its engine verdict and its broker outcome using only committed records.

**claude: met.** Sampled day: 2026-11-02. I traced the LLY proposal from the research log to the engine's approval, then to the run record, the intent fill and the broker fill activity, using only committed records.

- memory/TRADE-LOG.md:4359-4360@b1e5d47f754d3526e47430eaba501c875322c344 (proposal 'validate_order.py --symbol LLY --qty 10 --side buy --price 1397.50 --stop-price 1257.75' -> APPROVED exit 0; submit_entry -> order fe10d5bc-f694-42be-9684-c71aebfb2b35)
- state/events.jsonl:242@b1e5d47f754d3526e47430eaba501c875322c344 (run market-open-20261102T141442Z-7bb22a finish: actions 'buy LLY 10 sh OTO @ 1400.98 (en-20261102-LLY)')
- `state/events.jsonl:238@b1e5d47f754d3526e47430eaba501c875322c344 (intent en-20261102-LLY state filled, filled_qty 10)`
- `data/broker/activities.json:2282-2294@b1e5d47f754d3526e47430eaba501c875322c344 (FILL LLY buy @1400.98, order_id fe10d5bc-...)`
- `$ uv run --frozen pytest -q tests/test_replay.py -k lly-entry -> 2 passed (the engine verdict re-derived offline as APPROVED)`

**codex: met.** I chose 2026-11-05 to trace a market-open entry with multiple fills. The model proposed buying 110 MRK at a reference price of $151.16 with a $136.04 stop, the engine returned APPROVED (exit 0), and intent en-20261105-MRK-2 links to broker order a5c66f7e-94ad-46cb-8951-f21e70804991, filled in lots of 23, 64 and 23.

- `memory/TRADE-LOG.md:4501@b1e5d47f754d3526e47430eaba501c875322c344`
- `memory/TRADE-LOG.md:4502@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:278@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:282@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:286@b1e5d47f754d3526e47430eaba501c875322c344`
- `data/broker/activities.json:2381@b1e5d47f754d3526e47430eaba501c875322c344`
- `data/broker/activities.json:2395@b1e5d47f754d3526e47430eaba501c875322c344`
- `data/broker/activities.json:2409@b1e5d47f754d3526e47430eaba501c875322c344`

## PL6 (A): met

> The golden-set cases (TE6) come from real model output: each case cites the dated run or incident it was recorded from.

**claude: met.** Every golden case cites the dated routine run and the exact log line the model wrote. I checked all 27 citations against their source lines and none mismatched.

- `$ ls replay/cases \| wc -l -> 27 cases, each named <date>-<symbol>-<rule> with date and routine fields`
- `$ python3 (check that each case's model_wrote.text appears verbatim at its model_wrote.from file:line) -> cases 27 mismatch 0`
- replay/cases/2026-11-02-lly-entry-approved.json@b1e5d47f754d3526e47430eaba501c875322c344 (model_wrote.from memory/TRADE-LOG.md:4360, date 2026-11-02, routine market-open)

**codex: met.** All 27 cases passed both the source-quotation check and the offline verdict replay. Twenty-six cite model output in dated trading or research logs; the September 25 case cites an actual rulebook edit whose fixture matches the historical Git blob, and labels the later gate verdict as counterfactual.

- `scripts/replay.py:257@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replay.py:97@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replay.py:172@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ python3 -m pytest -q tests/test_replay.py -k 'every_cited_quote_is_found or every_recorded_case_still_gives' → 54 passed, 24 deselected in 1.19s`
- $ git rev-parse c92afde:memory/TRADING-STRATEGY.md b1e5d47f754d3526e47430eaba501c875322c344:replay/rulebook/c92afde-after.md → 3b9e64167dac63853650ed61802e25b815b594bb 3b9e64167dac63853650ed61802e25b815b594bb

## PL7 (A): met

> The model cannot rewrite its own rules: the rulebook or prompt a run uses is pinned (for example by hash), and a mismatch halts the run (code plus test).

**claude: met.** The rulebook is pinned by hash. A mismatch stops the routine and makes the broker gate refuse mutations, and both the code and the tests cover this.

- `docs/rulebook-pins.json@b1e5d47f754d3526e47430eaba501c875322c344 (active v1.3 pinned to sha256 025e0702...)`
- `scripts/strategy_version.py:129-135@b1e5d47f754d3526e47430eaba501c875322c344 (hash mismatch -> 'RULEBOOK CHANGED without version bump')`
- `scripts/validate_mutation.py:232-233@b1e5d47f754d3526e47430eaba501c875322c344 (binding error refuses every mutation except protective-stop restoration)`
- `routines/market-open.md STEP 0c@b1e5d47f754d3526e47430eaba501c875322c344 (gate exit 5 -> email, finish run record, exit 1)`
- tests/test_strategy_version.py:59@b1e5d47f754d3526e47430eaba501c875322c344; tests/test_replay.py:62-63@b1e5d47f754d3526e47430eaba501c875322c344 (an edited rulebook makes the gate refuse) -> included in 452 passed

**codex: unmet.** Market-open and midday halt on a rulebook hash mismatch. In an isolated pre-market run, the same mismatch produced start exit 0 with rulebook_pinned=false, and the prompt proceeds to read that rulebook without invoking the binding gate.

- `scripts/strategy_version.py:129@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/market-open.md:119@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/run_record.py:406@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/run_record.py:575@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_run_record.py:241@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/pre-market.md:34@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/pre-market.md:45@b1e5d47f754d3526e47430eaba501c875322c344`

**tiebreak: met.** The rulebook is pinned by sha256 in the pins file. On a mismatch, the routine gate halts the run and every mutation path refuses; the only exception is protective-stop restoration. I checked this live, and tests cover it.

- `docs/rulebook-pins.json:3@b1e5d47f754d3526e47430eaba501c875322c344 ("active": "v1.3"; v1.3 sha256 025e0702cb41...)`
- scripts/strategy_version.py:129-135@b1e5d47f754d3526e47430eaba501c875322c344 (sha256 of the rulebook != pin -> 'RULEBOOK CHANGED without version bump'; main() returns 5)
- scripts/validate_mutation.py:232-233,250@b1e5d47f754d3526e47430eaba501c875322c344 (binding error refuses close/cancel, and refuses any order except protective-stop restoration)
- routines/market-open.md:119@b1e5d47f754d3526e47430eaba501c875322c344 (STEP 0c: if the gate exits non-zero -> email, finish the run record with an incident, exit 1)
- `$ shasum -a 256 memory/TRADING-STRATEGY.md -> 025e0702cb412f7066a806ac5175157d38e6129e3b66efa1d5d57a65e680b39c (equals the active pin)`
- $ echo x >> memory/TRADING-STRATEGY.md; STRATEGY_VERSION=v1 python3 scripts/strategy_version.py -> 'RULEBOOK CHANGED without version bump: approved v1.3 pinned 025e0702cb41, file is a7abb5a9b5dd...' exit 5 (unedited file: exit 0)
- `tests/test_strategy_version.py:59@b1e5d47f754d3526e47430eaba501c875322c344 (test_edited_rulebook_without_bump_is_an_error)`
- `tests/test_replay.py:57-63@b1e5d47f754d3526e47430eaba501c875322c344 (the pin refuses the unbumped edit, and the gate then refuses the buy)`
- `tests/test_mutation_validation.py:150,160@b1e5d47f754d3526e47430eaba501c875322c344 (an unbound runner cannot buy, close or cancel)`
- `$ python3 -m pytest -q tests/test_strategy_version.py tests/test_replay.py tests/test_mutation_validation.py tests/test_run_record.py -> 281 passed in 14.36s`

## PL8 (A): unmet

> Each run records the model and the prompt or rulebook version it used.

**claude: met.** All 225 committed routine run records carry a model id, the rulebook version and hash, and the command file hash. Only the protection monitor records a null model, and it runs no model (labelled not-applicable).

- `scripts/run_record.py:544-560@b1e5d47f754d3526e47430eaba501c875322c344 (start writes rulebook_version, rulebook_sha256, command_file, command_sha256, model_id)`
- `tests/test_run_record.py:266,289@b1e5d47f754d3526e47430eaba501c875322c344 (a model run with no model, or a placeholder model, is refused)`
- `$ python3 (scan of run start records in state/events.jsonl for null model_id outside protection-monitor) -> null model: []; no start lacks rulebook_sha256`
- `state/events.jsonl:232@b1e5d47f754d3526e47430eaba501c875322c344 (market-open run start with model_id and rulebook_sha256)`

**codex: unmet.** All 163 stored cloud starts carry a model and rulebook version, but the November 3 daily summary committed an EOD snapshot without recording its model. The current store-outage fallback preserves known provenance; a read-only routine can still continue after a usage error that produces no provenance line.

- `87d2c6e62daf15db030bd7c23f666e4ead3e3dac EOD snapshot 2026-11-03`
- `$ jq -sr '[.[] \| select(.op == "start" and .trigger == "cloud" and (.run \| startswith("daily-summary-20261103T")))] \| length' state/events.jsonl → 0`
- `memory/TRADE-LOG.md:4439@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/run_record.py:576@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_run_record.py:742@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/daily-summary.md:37@b1e5d47f754d3526e47430eaba501c875322c344`

**tiebreak: unmet.** The criterion fails as written: not every run recorded its model and rulebook. The 2026-11-03 daily-summary run made a commit but recorded neither, and the repo admits it. The fallback that would prevent this merged on the graded day, and no production run has used it yet.

- scripts/run_record.py:544-560@b1e5d47f754d3526e47430eaba501c875322c344 (start writes rulebook_version, rulebook_sha256, command_file, command_sha256 and model_id)
- `$ python3 (scan of the start lines in state/events.jsonl) -> 227 starts; no model run has a null model_id; every start has rulebook_sha256`
- `$ python3 (EOD-snapshot commit days since 2026-10-12 with no daily-summary start line) -> ['20261103']`
- `87d2c6e62daf15db030bd7c23f666e4ead3e3dac 'EOD snapshot 2026-11-03'`
- `memory/TRADE-LOG.md:4439@b1e5d47f754d3526e47430eaba501c875322c344 ('Run record unavailable (store fetch timed out; alert emailed).')`
- memory/TRADE-LOG.md:5487@b1e5d47f754d3526e47430eaba501c875322c344 (that run 'has no start line in state/events.jsonl, so its model and rulebook version were never recorded')
- scripts/run_record.py:576@b1e5d47f754d3526e47430eaba501c875322c344 and tests/test_run_record.py:742@b1e5d47f754d3526e47430eaba501c875322c344 (the provenance fallback for a failed store merged in #315 on 2026-12-08, the graded day)

## Top gaps (as reported by each grader)

**claude:**
- PL1 is verified only from the run records, because the cloud trigger and cron definitions are not in the repo. Committing an export of the trigger configs, or checking the thin prompt in CI, would make this directly verifiable.
- PL5 approvals are visible only as model-written TRADE-LOG prose, since the ledger is disabled. Only refusals carry structured refusal_inputs. Storing approved verdicts in the state store would make the trace fully machine-recorded.
- PL7: the routine could in principle edit both the rulebook and docs/rulebook-pins.json in the same push. A CI or CODEOWNERS guard on the pins file would close that path.

**codex:**
- PL7 — Run the hash check before every model routine consumes the rulebook. Test that a changed rulebook stops pre-market before it produces a recommendation.
- PL8 — Require a valid model ID and prompt or rulebook version before a routine can continue, including when start returns a usage error. The November 3 historical gap would require a contemporaneous record identifying that run’s model.
