# PL: Prompt and LLM discipline

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: B**  (grade computed from criteria: Claude A-, Codex B)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| PL1 | C | met | met | — | **met** |
| PL2 | C | met | met | — | **met** |
| PL3 | B | met | met | — | **met** |
| PL4 | B | met | met | — | **met** |
| PL5 | B | met | met | — | **met** |
| PL6 | A | unmet | unmet | — | **unmet** |
| PL7 | A | met | unmet | met | **met** |
| PL8 | A | met | unmet | unmet | **unmet** |

Raw grader output: [claude](PL-claude.json), [codex](PL-codex.json), [tiebreak](PL-tiebreak.json).

## PL1 (C): met

> Prompts are files under version control, and each scheduled job runs a named prompt file.

**claude: met.** The prompts are version-controlled markdown files. The cloud schedules sit outside the repo, but the committed run records show every scheduled run recording the named prompt file it ran.

- `$ git ls-files routines .claude -> routines/{pre-market,market-open,midday,daily-summary,weekly-review}.md, .claude/commands/*.md (tracked)`
- `routines/README.md:15@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'STEP B — Read routines/<name>.md IN FULL, then execute it exactly.'`
- `routines/README.md:21@8d548a53cd20ce6a3aa08e2deae1350e0db675ff cron table maps each schedule to a named file`
- $ python3 -I -c '<count run starts in state/events.jsonl by (routine, command_file)>' -> ('pre-market','routines/pre-market.md'): 40, ('daily-summary','routines/daily-summary.md'): 39, ('market-open','routines/market-open.md'): 36, ('midday','routines/midday.md'): 35, ('weekly-review','routines/weekly-review.md'): 8, ('protection-monitor','.github/workflows/protection-monitor.yml'): 61

**codex: met.** All five scheduled LLM routines have tracked prompt files. For all 158 committed cloud starts, the recorded path matched the routine name and the prompt hash matched the file at that run’s recorded Git commit.

- $ git ls-files 'routines/*.md' ':!routines/README.md' -> routines/daily-summary.md routines/market-open.md routines/midday.md routines/pre-market.md routines/weekly-review.md
- $ jq -sr '[.[] \| select(.op=="start" and .trigger=="cloud") \| .command_file] \| group_by(.)[] \| "\(.[0]) \(length)"' state/events.jsonl -> routines/daily-summary.md 39 routines/market-open.md 36 routines/midday.md 35 routines/pre-market.md 40 routines/weekly-review.md 8
- `scripts/run_record.py:330@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## PL2 (C): met

> The model reaches the broker only through deterministic scripts: prompt files direct every mutation through the gate scripts, and the raw broker wrapper enforces the gate itself.

**claude: met.** Every mutation in the prompts goes through the gate scripts. The ledger template's raw `ALPACA_RISK_OK=1 bash scripts/alpaca.sh order` call (routines/market-open.md:60) is still validated against its exact payload by the wrapper's own gate.

- `scripts/alpaca.sh:4@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'set -euo pipefail'`
- scripts/alpaca.sh:115-134@8d548a53cd20ce6a3aa08e2deae1350e0db675ff mutating subcommands (order\|close\|close-all\|cancel\|cancel-all) refuse without ALPACA_RISK_OK=1 and then run validate_mutation.py on the exact body before transport
- routines/market-open.md:267@8d548a53cd20ce6a3aa08e2deae1350e0db675ff buys via scripts/submit_entry.py ('the ONLY sanctioned buy path'); routines/midday.md:235 closes via close_position.py; routines/midday.md:157,203,286 stop changes via replace_stop.py
- $ uv run --frozen pytest -q tests/test_broker_boundary.py tests/test_mutation_validation.py -> 33 passed in 7.22s (incl. test_changed_quantity_never_reaches_post, test_naked_buy_never_reaches_post)
- `$ grep -rn alpaca.markets scripts \| grep -v alpaca.sh -> only a read-only GET /calendar in heartbeat.py and endpoint checks; no other broker mutation path`

**codex: met.** The mutation prompts route entries, exits and stop replacements through deterministic scripts. Direct wrapper calls also pass the exact command and argument to the validator before the HTTP write, even with ALPACA_RISK_OK=1, and the validator refuses bulk mutations.

- `routines/market-open.md:267@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/midday.md:203@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/midday.md:235@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.claude/commands/trade.md:76@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:116@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:130@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:152@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_t1_validate_gate.py tests/test_mutation_validation.py tests/test_strategy_version.py -> 71 passed in 8.12s

## PL3 (B): met

> Model output that drives an action is parsed into a structured proposal and validated before the engine sees it, and a malformed proposal is refused (test).

**claude: met.** The model's proposal reaches the engine only as a validated, typed OrderProposal or an exact broker body checked by validate_mutation. Tests show malformed proposals are refused.

- `scripts/validate_order.py:288-297@8d548a53cd20ce6a3aa08e2deae1350e0db675ff CLI args parsed into OrderProposal before validate_order()`
- risk_engine/models.py:247-258@8d548a53cd20ce6a3aa08e2deae1350e0db675ff OrderProposal.__post_init__ rejects non-positive, fractional and float values and empty symbols
- tests/test_risk_engine.py:342-363@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_float_money_is_refused_outright, test_zero/negative_quantity_is_refused, test_fractional_shares_are_refused, test_empty_symbol_is_refused
- `tests/test_broker_boundary.py:97@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_naked_buy_never_reaches_post (malformed, non-OTO body refused, exit 3)`

**codex: met.** The gate parses order JSON, checks its fields and constructs a validated OrderProposal before calling the engine. The offline test first approves a valid order, then verifies refusal when the protective leg contains conflicting fields or the order contains an unsupported field.

- `scripts/validate_mutation.py:156@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:208@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:224@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/models.py:251@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:250@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:268@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_mutation_validation.py:45@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## PL4 (B): met

> Prompts are thin: for a sample of 5 engine-enforced rules, no prompt file states a threshold that differs from the code value. One contradiction makes this unmet.

**claude: met.** Sample, chosen as the engine-enforced numeric rules in STRATEGY-SPEC 2.1: rule 2 upper bound (85%), rule 3 (6 positions, 20%), rule 6 ladder, rule 7 (3%), rule 8 (3 per week). A grep over every file in routines/, .claude/commands/ and the rulebook found no contradicting threshold.

- risk_engine/versions.py:126-136@8d548a53cd20ce6a3aa08e2deae1350e0db675ff V1: max_positions=6, max_position_pct=20, max_trades_per_week=3, max_deployment_pct=85, min_stop_distance_pct=3, trail_ladder ((20,5),(15,7))
- `docs/rulebook-pins.json active v1.3 -> engine v1 (strategy_version.engine_version)`
- `routines/market-open.md:214-215@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'max 20% size, max 3 trades/week, sufficient cash, 85% deployment ceiling'`
- `routines/midday.md:192@8d548a53cd20ce6a3aa08e2deae1350e0db675ff '9.5–10.5% band, 3% minimum'; routines/midday.md:257-259 ladder deferred to engine`
- memory/TRADING-STRATEGY.md:25-45@8d548a53cd20ce6a3aa08e2deae1350e0db675ff '75-85% deployed', '5-6 positions, max 20% each', '7% at +15%, 5% at +20%', 'within 3%', 'Max 3 new trades per week'; .claude/commands/conviction.md:48-49 same values
- `$ uv run --frozen python -c '<required_trail_percent(g, V1)>' -> 14.99:10, 15:7, 19.99:7, 20:5, 25:5`

**codex: met.** I selected the first five numeric limits in declaration order for the approved engine parameters: six positions, 20% per position, three new trades per week, 85% deployment and 3% minimum stop distance. I checked the cloud routines and local command prompts and found no conflicting threshold for those five limits.

- $ STRATEGY_VERSION=v1 python3 -c 'from scripts.strategy_version import bind; b=bind(); b.require(); p=b.params; print(b.approved,p.name,p.max_positions,p.max_position_pct,p.max_trades_per_week,p.max_deployment_pct,p.min_stop_distance_pct)' -> v1.3 v1 6 20 3 85 3
- `risk_engine/engine.py:226@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:245@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:283@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:312@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:419@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.claude/commands/conviction.md:49@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/market-open.md:215@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/midday.md:192@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## PL5 (B): met

> The record answers "what did the model propose, and what happened": for a sampled trading day, the grader traces at least one proposal to its engine verdict and its broker outcome using only committed records.

**claude: met.** Sampled day 2026-10-22, the first entry day in the state store that had both an approval and a refusal. The proposal, the engine verdicts and the broker outcome all trace through committed records.

- `memory/RESEARCH-LOG.md:8722@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 2026-10-22 pre-market proposal: TMO 15 sh, stop $624.64, validate_order APPROVED`
- memory/TRADE-LOG.md:4022@8d548a53cd20ce6a3aa08e2deae1350e0db675ff market-open validate_order TMO 15 @697.61 stop 627.85 -> exit 0; submit_entry exit 0, filled 15 @ $696.57
- `state/events.jsonl:107,108,111@8d548a53cd20ce6a3aa08e2deae1350e0db675ff intent en-20261022-TMO recorded -> acknowledged -> filled filled_qty 15`
- `state/events.jsonl:112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff trail conversion refused 'stop_never_lowered: 627.85 -> 624.654'`
- state/events.jsonl:114@8d548a53cd20ce6a3aa08e2deae1350e0db675ff run finish actions ['BUY TMO 15 @ 696.57 OTO (fixed stop 627.85)'], refusals ['replace_stop TMO trail conversion: stop_never_lowered']

**codex: met.** I selected the earliest market-open entry in the committed intent stream, the October 19 proposal to buy 21 GEV at a quoted $931.99 with an $838.79 stop. The validator returned exit 0, intent en-20261019-GEV advanced from acknowledged to filled, and the blotter independently matches the parent order ID, 21 shares and $930.12 average fill.

- `memory/TRADE-LOG.md:3874@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:59@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:60@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:63@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:66@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `memory/BLOTTER.json:327@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## PL6 (A): unmet

> The golden-set cases (TE6) come from real model output: each case cites the dated run or incident it was recorded from.

**claude: unmet.** There is no golden set of recorded LLM proposals replayed through the engine (TE6), so no case can cite the run it was recorded from.

- `$ git ls-files \| grep -i -E 'golden\|replay\|proposal' -> (no output)`
- $ grep -rn -i golden tests scripts docs \| grep -v RUBRIC -> only tests/test_build_brain_index.py and tests/test_build_dashboard_data.py (index/data.js reproduction, not LLM proposals)
- `$ ls tests/fixtures -> actions_runs_2026-10-07_and_12.json, activities_through_2026-09-18.json`

**codex: unmet.** The repository contains dated trading intents, while its order-validation tests construct inputs in code and its golden tests check generated documents. I found no offline replay set of at least 20 real model proposals with a dated source for each case.

- `$ git ls-files tests/fixtures -> tests/fixtures/actions_runs_2026-10-07_and_12.json tests/fixtures/activities_through_2026-09-18.json`
- `$ git grep -l 'pytest.mark.golden' -- tests -> tests/test_build_brain_index.py tests/test_build_dashboard_data.py`
- `tests/test_mutation_validation.py:22@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:59@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## PL7 (A): met

> The model cannot rewrite its own rules: the rulebook or prompt a run uses is pinned (for example by hash), and a mismatch halts the run (code plus test).

**claude: met.** The rulebook is pinned by sha256. On a mismatch the routine gate halts the run and every mutation path refuses; only stop restoration is allowed through.

- `$ shasum -a 256 memory/TRADING-STRATEGY.md -> 025e0702cb412f7066a806ac5175157d38e6129e3b66efa1d5d57a65e680b39c (equals docs/rulebook-pins.json v1.3 sha256)`
- `scripts/strategy_version.py:114-125@8d548a53cd20ce6a3aa08e2deae1350e0db675ff hash mismatch -> 'RULEBOOK CHANGED without version bump'; main() exits 5`
- `routines/market-open.md:24@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'python3 scripts/strategy_version.py \|\| { ...email...; exit 1; }'`
- `scripts/submit_entry.py:88, replace_stop.py:76, close_position.py:87, validate_mutation.py:39, protection_monitor.py:68 import bind()`
- tests/test_strategy_version.py:56@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_edited_rulebook_without_bump_is_an_error; tests/test_submit_entry.py:233 test_unbound_runner_never_submits_an_entry (broker.submitted == [])
- `$ uv run --frozen pytest -q tests/test_strategy_version.py -> 28 passed`

**codex: unmet.** The trading gate detects an edited rulebook and exits 5. The pre-market research routine goes from recording its start to reading the rulebook without invoking that gate, and the run-start test confirms that an edited rulebook is accepted with rulebook_pinned=false.

- `scripts/strategy_version.py:121@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/strategy_version.py:159@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/market-open.md:24@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/run_record.py:323@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_run_record.py:175@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/pre-market.md:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/pre-market.md:46@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: met.** The rulebook is pinned by sha256 in docs/rulebook-pins.json. Any edit without a new pin makes the routine gate exit 5, which halts the market-open and midday routines, and bind() makes the mutation scripts refuse. I reproduced the mismatch and the halt by hand, and named tests cover the hash mismatch (test_strategy_version) and show that a binding error means nothing is submitted (test_submit_entry). One caveat: the pins file lives in the same repo as the rulebook, so the hash catches any edit to the rulebook alone, but not one that also rewrites the pin.

- $ shasum -a 256 memory/TRADING-STRATEGY.md -> 025e0702cb412f7066a806ac5175157d38e6129e3b66efa1d5d57a65e680b39c (matches the "v1.3" sha256 in docs/rulebook-pins.json, where "active": "v1.3")
- `scripts/strategy_version.py:121-124@8d548a53cd20ce6a3aa08e2deae1350e0db675ff if rulebook_sha256(text) != pinned sha -> 'RULEBOOK CHANGED without version bump'`
- `scripts/strategy_version.py:159-161@8d548a53cd20ce6a3aa08e2deae1350e0db675ff main() returns 5 when binding.error`
- $ STRATEGY_VERSION=v1 python3 scripts/strategy_version.py; echo exit=$? -> 'STRATEGY_VERSION: v1 (env v1, approved v1.3, rulebook pinned)' exit=0; then after `echo "15. slipped" >> memory/TRADING-STRATEGY.md` -> 'RULEBOOK CHANGED without version bump: approved v1.3 pinned 025e0702cb41, file is a8a67f281a63. ...' exit=5 (file restored afterwards with git checkout)
- routines/market-open.md:24@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'python3 scripts/strategy_version.py \|\| { bash scripts/email.sh ...; exit 1; }' (same at routines/midday.md:24)
- scripts/submit_entry.py:100@8d548a53cd20ce6a3aa08e2deae1350e0db675ff binding = binding or bind(os.environ); scripts/submit_entry.py:158-159 if binding.error: refuse("version_binding_refused", ...)
- tests/test_strategy_version.py:56-58@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_edited_rulebook_without_bump_is_an_error asserts 'RULEBOOK CHANGED' in b.error
- tests/test_submit_entry.py:233-238@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_unbound_runner_never_submits_an_entry asserts version_binding_refused and broker.submitted == []
- `$ uv run --frozen pytest -q tests/test_strategy_version.py tests/test_submit_entry.py -> '57 passed in 28.52s'`

## PL8 (A): unmet

> Each run records the model and the prompt or rulebook version it used.

**claude: met.** Every run start since run records began (2026-10-12) records the model and the rulebook version and hash. Runs before 2026-10-12 are unprovenanced, as run_record.py itself states.

- scripts/run_record.py:60-62@8d548a53cd20ce6a3aa08e2deae1350e0db675ff START_FIELDS include rulebook_version, rulebook_sha256, command_file, command_sha256, model_id, model_source
- routines/market-open.md:111-112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'run_record.py start --routine market-open --trigger cloud --command-file routines/market-open.md --model ...' (likewise pre-market:34, midday:110, daily-summary:32, weekly-review:32)
- $ python3 -I -c '<count run starts by model and rulebook>' -> models {('claude-opus-5-5','self-reported'):149, ('claude-opus-5','self-reported'):11, (None,'not-applicable'):61 [protection-monitor, no LLM]}; rulebook {('v1.3', True): 221}

**codex: unmet.** The October 16 market-open and midday runs each committed an outcome but stopped before recording their model identity. The recorder also accepts a model-driven run with a null model ID when neither the caller nor the environment supplies one.

- `1f4bcbf894032b537005f6ec508263f1ac8cd89e market-open no-trade 2026-10-16`
- `7981ec632e00b65f2fe9671f68ee234abb670762 midday scan 2026-10-16`
- $ jq -sr '[.[] \| select(.op=="start" and .at[:10]=="2026-10-16" and .trigger=="cloud") \| .routine] \| sort \| join(", ")' state/events.jsonl -> daily-summary, pre-market, weekly-review
- `memory/TRADE-LOG.md:3813@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `memory/TRADE-LOG.md:3826@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_run_record.py:182@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: unmet.** Every run_record start in the store does carry the model and the rulebook version. But at the graded SHA, the market-open and midday routines check the strategy version before they write a run record. So a model run that stops at that check leaves no structured record of its model or rulebook version. That happened on 2026-10-16: the market-open and midday runs happened (commits and TRADE-LOG entries exist) and have no start events. The recorder also accepts a run with no model named (model_source 'unexposed'). The criterion says each run, and the record shows runs that are missing, so it is unmet.

- scripts/run_record.py:63-65@8d548a53cd20ce6a3aa08e2deae1350e0db675ff START_FIELDS include rulebook_version, rulebook_sha256, rulebook_pinned, command_file, command_sha256, model_id, model_source
- $ jq -s '[.[]\|select(.op=="start" and .routine!="protection-monitor")\|{m:.model_id,s:.model_source,v:.rulebook_version,c:(.command_file!=null)}]\|group_by(.)\|map({k:.[0],n:length})' state/events.jsonl -> claude-opus-5/self-reported/v1.3: 11; claude-opus-5-5/self-reported/v1.3: 149
- routines/market-open.md:24@8d548a53cd20ce6a3aa08e2deae1350e0db675ff strategy-version gate runs and exits before routines/market-open.md:111 'run_record.py start' (STEP 0b); same order in routines/midday.md:24 vs :110
- `1f4bcbf894032b537005f6ec508263f1ac8cd89e 'market-open no-trade 2026-10-16'; 7981ec632e00b65f2fe9671f68ee234abb670762 'midday scan 2026-10-16'`
- memory/TRADE-LOG.md:3813@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'No run record was started (the gate precedes STEP 0b).' (market-open 2026-10-16); memory/TRADE-LOG.md:3826 same text for midday 2026-10-16
- $ jq -sr '[.[] \| select(.op=="start" and .at[:10]=="2026-10-16") \| "\(.routine) \(.trigger) \(.model_id)"] \| join("\n")' state/events.jsonl -> pre-market cloud claude-opus-5 / protection-monitor schedule null (x3) / daily-summary cloud claude-opus-5 / weekly-review cloud claude-opus-5 (no market-open or midday start)
- tests/test_run_record.py:182-185@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_model_is_unexposed_when_neither_flag_nor_environment_names_it: a start is accepted with model_id None, source 'unexposed'

## Top gaps (as reported by each grader)

**claude:**
- PL6: build a golden set of at least 20 real model proposals, taken from the committed RESEARCH-LOG, TRADE-LOG and run records, and replay it offline through the engine. Each case should cite the dated run id or incident it came from.

**codex:**
- PL6: Replay at least 20 real model proposals through the engine offline, link each case to its dated run or incident, and assert the verdict and applicable refusal rule.
- PL7: Enforce the rulebook pin before every model routine consumes it, including research, and test that a hash mismatch stops the routine.
- PL8: Persist the model ID and prompt or rulebook version before any early-exit gate, and verify that a refused run retains those fields.
