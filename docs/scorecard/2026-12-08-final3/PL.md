# PL: Prompt and LLM discipline

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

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

**claude: met.** All five LLM routines are version-controlled files under routines/. Every recorded scheduled cloud run names its routines/<name>.md file and that file's hash. The scheduled GitHub workflows run deterministic scripts and use no prompt.

- `routines/market-open.md:105@38209e98c871b68d3ff4ba4ac87500264166fd7e (run_record.py start --command-file for the routine itself)`
- $ python3 -c '<count command_file over run starts in state/events.jsonl>' -> Counter({'.github/workflows/protection-monitor.yml': 62, 'routines/pre-market.md': 41, 'routines/daily-summary.md': 40, 'routines/market-open.md': 37, 'routines/midday.md': 36, 'routines/weekly-review.md': 8, '.claude/commands/daily-summary.md': 2})
- `state/events.jsonl:273@38209e98c871b68d3ff4ba4ac87500264166fd7e ("trigger":"cloud","command_file":"routines/market-open.md","command_sha256":"4c170cc7...")`

**codex: met.** All five scheduled model routines identify a tracked prompt file. Every recorded cloud start has a prompt hash matching that file at the run’s own commit.

- $ jq -rs 'map(select(.kind == "run" and .op == "start" and .trigger == "cloud")) \| group_by(.command_file)[] \| "\(.[0].command_file) \(length)"' state/events.jsonl → routines/daily-summary.md 40 routines/market-open.md 37 routines/midday.md 36 routines/pre-market.md 41 routines/weekly-review.md 8
- $ python3 -c 'import hashlib,json,subprocess as s; rs=[r for r in map(json.loads,open("state/events.jsonl")) if r.get("trigger")=="cloud" and r.get("op")=="start"]; print(len(rs),"cloud starts,",len(set(r["command_file"] for r in rs)),"prompt files,",sum(hashlib.sha256(s.check_output(["git","show",r["code_sha"]+":"+r["command_file"]])).hexdigest()!=r["command_sha256"] for r in rs),"hash mismatches")' → 162 cloud starts, 5 prompt files, 0 hash mismatches

## PL2 (C): met

> The model reaches the broker only through deterministic scripts: prompt files direct every mutation through the gate scripts, and the raw broker wrapper enforces the gate itself.

**claude: met.** The prompts send every buy, close and stop change through the gate scripts. The wrapper itself re-validates each mutation, so setting the env flag alone is not enough to get an order through.

- scripts/alpaca.sh:113@38209e98c871b68d3ff4ba4ac87500264166fd7e (order\|close\|close-all\|cancel\|cancel-all refuse without ALPACA_RISK_OK=1, then run validate_mutation.py on the exact body and verify the pinned account)
- $ env -i ALPACA_API_KEY=x ALPACA_SECRET_KEY=y bash scripts/alpaca.sh order '{"symbol":"AAPL"}' -> REFUSING: mutating command 'order' requires risk-engine approval. exit=5
- `$ env -i ... ALPACA_RISK_OK=1 bash scripts/alpaca.sh cancel-all -> REFUSED mutation: bulk mutations are disabled exit=3`
- routines/midday.md:250@38209e98c871b68d3ff4ba4ac87500264166fd7e and routines/market-open.md:283@38209e98c871b68d3ff4ba4ac87500264166fd7e (mutations go through close_position.py, submit_entry.py and replace_stop.py)
- `$ grep -nE 'curl' routines/*.md .claude/commands/*.md -> only explanatory mentions of alpaca.sh writing curl's status; no direct broker call`

**codex: met.** The cloud and local market-open and midday prompts, plus local /trade, route mutations through deterministic scripts. The wrapper revalidates the exact command and argument before the HTTP write. In the offline broker test, changing an approved quantity prevents the POST.

- `tests/test_t1_validate_gate.py:159@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:116@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:130@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:231@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_broker_boundary.py:120@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ pytest -q tests/test_mutation_validation.py tests/test_broker_boundary.py tests/test_t1_validate_gate.py::test_workflow_requires_validate_order_before_mutations → 63 passed in 12.39s

## PL3 (B): met

> Model output that drives an action is parsed into a structured proposal and validated before the engine sees it, and a malformed proposal is refused (test).

**claude: met.** The model's order arguments are parsed into a typed OrderProposal and checked before the engine runs. The tests show malformed proposals are refused.

- `scripts/validate_order.py:337@38209e98c871b68d3ff4ba4ac87500264166fd7e (CLI args parsed into an OrderProposal before validate_order)`
- `risk_engine/models.py:401@38209e98c871b68d3ff4ba4ac87500264166fd7e (OrderProposal.__post_init__ rejects non-positive or fractional qty and non-positive price)`
- tests/test_risk_engine_inputs.py:68@38209e98c871b68d3ff4ba4ac87500264166fd7e test_a_symbol_that_is_not_a_ticker_is_not_accepted; :82 test_a_non_positive_order_price_is_not_accepted
- `tests/test_mutation_validation.py:238@38209e98c871b68d3ff4ba4ac87500264166fd7e test_a_boolean_quantity_in_the_body_refuses`
- $ uv run --frozen pytest -q tests/test_strategy_version.py tests/test_mutation_validation.py tests/test_submit_entry.py tests/test_replace_stop.py tests/test_broker_boundary.py tests/test_run_record.py tests/test_replay.py tests/test_refusal_inputs.py tests/test_risk_engine_inputs.py -> 434 passed in 74.09s

**codex: met.** The gate parses the order JSON, checks allowed fields and stop-leg shape, then constructs a typed OrderProposal before calling validate_order. Tests reject an extra field, an ambiguous stop leg and a boolean share quantity.

- `scripts/validate_mutation.py:235@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:346@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/models.py:405@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:388@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_mutation_validation.py:73@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_mutation_validation.py:238@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## PL4 (B): met

> Prompts are thin: for a sample of 5 engine-enforced rules, no prompt file states a threshold that differs from the code value. One contradiction makes this unmet.

**claude: met.** Sampled five engine-enforced rules: max position %, trades per week, deployment ceiling, minimum stop distance, and base trail with its entry band. I grepped all routines, commands and prompts for them. Every stated threshold equals the V1 code value.

- risk_engine/versions.py:157@38209e98c871b68d3ff4ba4ac87500264166fd7e (V1: max_positions=6, max_position_pct=20, max_trades_per_week=3, max_deployment_pct=85, min_stop_distance_pct=3, base_trail_pct=10, entry_stop_band 9.5-10.5)
- `routines/market-open.md:231@38209e98c871b68d3ff4ba4ac87500264166fd7e 'max 20% size, max 3 trades/week, sufficient cash, 85% deployment ceiling'`
- `routines/midday.md:198@38209e98c871b68d3ff4ba4ac87500264166fd7e '9.5–10.5% band, 3% minimum'`
- `routines/market-open.md:156@38209e98c871b68d3ff4ba4ac87500264166fd7e 'A new 10% trail'`
- `routines/daily-summary.md:99@38209e98c871b68d3ff4ba4ac87500264166fd7e '(3/week cap)'`
- `.claude/commands/conviction.md:51@38209e98c871b68d3ff4ba4ac87500264166fd7e '5-6 positions / max 20% each / max 3 new trades per week' (consistent with max 6)`

**codex: met.** I chose the first five numbered rules with numeric engine checks in the approved v1.3 rulebook. The prompts agree with the v1 engine on rule 2 (85% deployment ceiling), rule 3 (six positions, 20% each), rule 4 (10% entry stop, 9.5–10.5% band), rule 6 (7% trail at +15%, 5% at +20%) and rule 7 (3% minimum for a placement or change, with same-level renewal handled separately).

- `docs/rulebook-pins.json:3@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/versions.py:149@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.claude/commands/conviction.md:50@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/market-open.md:231@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/market-open.md:235@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/midday.md:198@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/midday.md:274@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:630@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:659@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## PL5 (B): met

> The record answers "what did the model propose, and what happened": for a sampled trading day, the grader traces at least one proposal to its engine verdict and its broker outcome using only committed records.

**claude: met.** Sampled 2026-11-05 and traced MRK using committed records only: the pre-market proposal, the engine refusal for a stale quote, the approval, the intent lifecycle, and the broker fills.

- `memory/RESEARCH-LOG.md:9123@38209e98c871b68d3ff4ba4ac87500264166fd7e 'TRADE — MRK 110 sh at market-open ... stop $135.32' (the proposal, 2026-11-05)`
- `state/events.jsonl:275@38209e98c871b68d3ff4ba4ac87500264166fd7e intent en-20261105-MRK state refused, reasons ['quote must be no more than 60 seconds old']`
- `state/events.jsonl:278-282@38209e98c871b68d3ff4ba4ac87500264166fd7e intent en-20261105-MRK-2 recorded -> acknowledged -> filled filled_qty 110`
- `memory/TRADE-LOG.md:4501@38209e98c871b68d3ff4ba4ac87500264166fd7e validate_order.py MRK 110 → APPROVED exit 0; order a5c66f7e`
- $ python3 (filter data/broker/activities.json for MRK on 2026-11-05) -> 3 FILL buys 23@151.17, 64@151.18, 23@151.51, order_id a5c66f7e-94ad-46cb-8951-f21e70804991 (VWAP 151.2469, matching the run finish at state/events.jsonl:286)

**codex: met.** I selected November 24 from the last fill in the committed broker activity file. The market-open log records the proposed 70-share DUK buy at $129.14 with a $116.23 stop, engine exit 0, intent en-20261124-DUK and parent order dd8bbb0e. The intent reached filled, and the matching broker order reports all 70 shares filled at $129.55.

- `memory/TRADE-LOG.md:5120@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `state/events.jsonl:483@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `state/events.jsonl:487@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `state/events.jsonl:491@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ jq -r '..\|objects\|select(.order_id?=="dd8bbb0e-7020-434d-9f57-51fcc58f2ca3")\|[.transaction_time,.side,.qty,.symbol,.price,.order_status]\|join(" ")' data/broker/activities.json → 2026-11-24T14:32:33.85896Z buy 70 DUK 129.55 filled

## PL6 (A): met

> The golden-set cases (TE6) come from real model output: each case cites the dated run or incident it was recorded from.

**claude: met.** Each of the 27 golden cases cites the dated routine log line or run record it was recorded from, and a test checks that each cited quote is found at its cited location. I spot-checked TRADE-LOG:4501, RESEARCH-LOG:9505 and TRADE-LOG:4925 by hand.

- $ python3 (print date, routine, model_wrote.from for each replay/cases/*.json) -> 27 cases, each with a date, a routine and a cited log line, e.g. 2026-11-05-mrk-stale-quote.json 2026-11-05 market-open memory/TRADE-LOG.md:4495; 2026-11-20-avgo-max-positions.json 2026-11-20 pre-market memory/RESEARCH-LOG.md:9505
- `replay/cases/2026-11-05-mrk-stale-quote.json:13@38209e98c871b68d3ff4ba4ac87500264166fd7e ("from": "run:market-open-20261105T133347Z-2a68d3")`
- `$ git show -s c92afde -> 'c92afde 2026-09-25 ... Claude weekly review 2026-09-25' (source of the rulebook-edit case)`
- `tests/test_replay.py:172@38209e98c871b68d3ff4ba4ac87500264166fd7e test_every_cited_quote_is_found_where_the_case_says (passed in the 434-test run)`

**codex: met.** All 27 cases replayed offline and their cited model text matched its source. For the September 25 case, the edited rulebook matches the historical weekly-review commit byte for byte. The case labels the later gate’s refusal as counterfactual.

- $ python3 -c 'from scripts.replay import load_cases,check_sources; c=load_cases();print(len(c),"cases,",sum(len(check_sources(i)) for i in c),"source discrepancies")' → 27 cases, 0 source discrepancies
- `$ pytest -q tests/test_replay.py → 78 passed in 6.42s`
- `scripts/replay.py:257@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replay.py:97@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `c92afdeb9af51e7e3aac70a84c8efdf0745f87bb weekly review 2026-09-25`
- `$ git show c92afde:memory/TRADING-STRATEGY.md \| shasum -a 256 → 09bdf110b06f4bae62ba1891926934843f12bf6ff0b9304850dcbc1df83b580d  -`
- `$ shasum -a 256 replay/rulebook/c92afde-after.md → 09bdf110b06f4bae62ba1891926934843f12bf6ff0b9304850dcbc1df83b580d  replay/rulebook/c92afde-after.md`

## PL7 (A): met

> The model cannot rewrite its own rules: the rulebook or prompt a run uses is pinned (for example by hash), and a mismatch halts the run (code plus test).

**claude: met.** The rulebook is pinned by sha256. A mismatch halts the routine, and every mutation gate except protective-stop restoration refuses. The tests cover both. The routine prompt files are hashed in run records but not pinned.

- `docs/rulebook-pins.json:3@38209e98c871b68d3ff4ba4ac87500264166fd7e (active v1.3, sha256 025e0702...)`
- `$ shasum -a 256 memory/TRADING-STRATEGY.md -> 025e0702cb412f7066a806ac5175157d38e6129e3b66efa1d5d57a65e680b39c`
- `scripts/strategy_version.py:128@38209e98c871b68d3ff4ba4ac87500264166fd7e ('RULEBOOK CHANGED without version bump' on hash mismatch; CLI exit 5)`
- `routines/market-open.md:119@38209e98c871b68d3ff4ba4ac87500264166fd7e (strategy_version.py failure -> email, run_record finish --incident, exit 1)`
- tests/test_strategy_version.py:59@38209e98c871b68d3ff4ba4ac87500264166fd7e test_edited_rulebook_without_bump_is_an_error; tests/test_mutation_validation.py:146 version binding refusal; tests/test_replace_stop.py:814 version_binding_refused

**codex: unmet.** A hash mismatch stops market-open and midday. Pre-market also reads the rulebook, but its start can succeed with rulebook_pinned=false and it proceeds to research without checking that result. The run-record test explicitly verifies that an edited rulebook can produce a successful start.

- `scripts/strategy_version.py:130@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/strategy_version.py:175@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_run_record.py:240@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/run_record.py:432@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/pre-market.md:46@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ rg -l 'python3 scripts/strategy_version.py' routines/*.md → routines/market-open.md routines/midday.md`
- `$ pytest -q tests/test_strategy_version.py tests/test_run_record.py → 126 passed in 20.96s`

**tiebreak: met.** The rulebook is pinned by sha256 in docs/rulebook-pins.json. Every mutation script calls bind() and refuses on a mismatch, and the routine gate exits non-zero and halts the run. I reproduced the exit-5 halt after editing the rulebook, and tests cover both the hash mismatch and the resulting buy refusal.

- `docs/rulebook-pins.json:3@38209e98c871b68d3ff4ba4ac87500264166fd7e ("active": "v1.3", pinned sha256)`
- `$ shasum -a 256 memory/TRADING-STRATEGY.md -> 025e0702cb412f7066a806ac5175157d38e6129e3b66efa1d5d57a65e680b39c  memory/TRADING-STRATEGY.md`
- scripts/strategy_version.py:129-134@38209e98c871b68d3ff4ba4ac87500264166fd7e (hash != pin -> 'RULEBOOK CHANGED without version bump'); scripts/strategy_version.py:175-177 (main returns 5 on binding error)
- $ echo '15. slipped rule' >> memory/TRADING-STRATEGY.md; STRATEGY_VERSION=v1 python3 scripts/strategy_version.py; echo exit $? -> 'RULEBOOK CHANGED without version bump: approved v1.3 pinned 025e0702cb41, file is 3c62b48ab4c4. ...' / 'exit 5' (unmodified file: 'STRATEGY_VERSION: v1 (env v1, approved v1.3, rulebook pinned)' exit 0; file restored afterward)
- scripts/submit_entry.py:227-228@38209e98c871b68d3ff4ba4ac87500264166fd7e (binding.error -> refuse version_binding_refused); scripts/validate_mutation.py:232-233@38209e98c871b68d3ff4ba4ac87500264166fd7e; scripts/replace_stop.py:214@38209e98c871b68d3ff4ba4ac87500264166fd7e
- `routines/market-open.md:119@38209e98c871b68d3ff4ba4ac87500264166fd7e (gate failure -> email, run_record finish --incident, exit 1)`
- tests/test_strategy_version.py:59@38209e98c871b68d3ff4ba4ac87500264166fd7e test_edited_rulebook_without_bump_is_an_error; tests/test_replay.py:56@38209e98c871b68d3ff4ba4ac87500264166fd7e test_the_unbumped_rulebook_edit_is_refused_by_the_pin_and_blocks_the_next_buy; tests/test_replace_stop.py:814 version_binding_refused
- $ python3 -m pytest -q tests/test_strategy_version.py tests/test_run_record.py tests/test_mutation_validation.py tests/test_replace_stop.py tests/test_replay.py -> 302 passed in 86.55s

## PL8 (A): unmet

> Each run records the model and the prompt or rulebook version it used.

**claude: met.** Every one of the 226 recorded run starts carries the rulebook version and hash and the command file hash. Every model run also names its model, which is self-reported. Runs before 2026-10-12 predate run records and are unprovenanced by design.

- scripts/run_record.py:92-98@38209e98c871b68d3ff4ba4ac87500264166fd7e (rulebook_version, rulebook_sha256, rulebook_pinned, command_sha256, model_id, model_source required; a Claude routine without a model is refused)
- $ python3 (scan run starts in state/events.jsonl) -> starts 226 finishes 225 unfinished 1; missing model/rulebook []; models Counter({('claude-opus-5-5','self-reported'): 153, (None,'not-applicable'): 62, ('claude-opus-5','self-reported'): 11})
- `routines/pre-market.md (and the other four routines): run_record.py start ... --model "<your model id>"`

**codex: unmet.** Stored model-run starts include a model ID, prompt hash and rulebook version. The November 3 daily summary committed its output after the state-store fetch timed out, leaving no start record or equivalent provenance in the snapshot. The current prompt still permits this path.

- `scripts/run_record.py:430@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/daily-summary.md:37@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `87d2c6e62daf15db030bd7c23f666e4ead3e3dac EOD snapshot 2026-11-03`
- `memory/TRADE-LOG.md:4439@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ jq -sr 'map(select(.op=="start" and .routine=="daily-summary" and (.at\|startswith("2026-11-03"))))\|length' state/events.jsonl → 0`

**tiebreak: unmet.** Every run start that was recorded carries the rulebook version and hash, and every Claude-routine start carries a model id. But the 2026-11-03 daily-summary run happened (commit 87d2c6e) with no run record and no recorded model or rulebook version, and the routine explicitly allows running without a record. So not every run records them.

- `scripts/run_record.py:84-100@38209e98c871b68d3ff4ba4ac87500264166fd7e (start fields include rulebook_version, rulebook_sha256, model_id, model_source)`
- $ python3 scan of state/events.jsonl run starts -> 226 starts, 225 finishes; Counter({('claude-opus-5-5','self-reported'): 153, (None,'not-applicable'): 62, ('claude-opus-5','self-reported'): 11}); rulebook_version Counter({'v1.3': 226}); no start lacks rulebook_sha256
- `87d2c6e62daf15db030bd7c23f666e4ead3e3dac 'EOD snapshot 2026-11-03' (daily-summary run committed 2026-11-03 20:12 UTC)`
- $ jq -c 'select(.kind=="run" and (.at\|startswith("2026-11-03")))\|[.op,.run]' state/events.jsonl -> pre-market, market-open, midday, protection-monitor starts/finishes only; no daily-summary start on 2026-11-03
- `memory/TRADE-LOG.md:4439@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Run record unavailable (store fetch timed out; alert emailed).')`
- `routines/daily-summary.md:37-39@38209e98c871b68d3ff4ba4ac87500264166fd7e (on run_record start failure: 'continue without a record')`

## Top gaps (as reported by each grader)

**claude:**
- PL7: only the rulebook is pinned. The routine prompt files are hashed in run records but not pinned, and a run with the same push access could edit both the rulebook and docs/rulebook-pins.json. Pinning the routines/*.md hashes, and requiring owner review of the pins file through CI, would make this stronger.
- PL8: the model id is self-reported by the model, and runs before 2026-10-12 have no record. An id stamped by the harness (env:ANTHROPIC_MODEL) would make it verifiable.
- PL1: the cloud trigger configuration (the thin prompt and the cron) lives outside the repo. Only the run records show which prompt file each scheduled run used; committing the trigger definitions would make this checkable directly.

**codex:**
- PL7: Check the approved pin before every model routine that consumes the rulebook, and test that an edited rulebook stops pre-market before research begins.
- PL8: When a routine continues through a state-store outage, persist its model ID and prompt or rulebook digest with the dated output. Test that the provenance survives the same failure seen on November 3.
