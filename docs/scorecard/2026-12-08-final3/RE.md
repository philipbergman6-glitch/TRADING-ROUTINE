# RE: Risk-engine correctness

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

**Merged grade: A**  (grade computed from criteria: Claude A, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| RE1 | C | met | met | — | **met** |
| RE2 | C | met | met | — | **met** |
| RE3 | B | met | met | — | **met** |
| RE4 | B | met | met | — | **met** |
| RE5 | B | met | met | — | **met** |
| RE6 | A | met | unmet | met | **met** |
| RE7 | A | met | met | — | **met** |
| RE8 | A | met | met | — | **met** |

Raw grader output: [claude](RE-claude.json), [codex](RE-codex.json), [tiebreak](RE-tiebreak.json).

## RE1 (C): met

> Hard trading rules exist as executable code, not only as prose, in a module that imports and runs without network or credentials.

**claude: met.** The hard rules are code in a pure stdlib-only package. It imported and ran a probe with an empty environment.

- risk_engine/engine.py:122@38209e98c871b68d3ff4ba4ac87500264166fd7e (validate_order), risk_engine/models.py:33@38209e98c871b68d3ff4ba4ac87500264166fd7e (Rule enum, 14 rules)
- $ env -i PATH=/usr/bin:/bin HOME=$HOME .venv/bin/python -c "import risk_engine.engine as e; print(sorted(r.value for r in e.Rule))" -> ['composition_mandate', 'max_deployment_pct', ..., 'universe'] (no credentials in env)
- $ grep -hn '^import\\|^from' risk_engine/*.py -> only stdlib (re, dataclasses, decimal, datetime, enum, typing, zoneinfo, functools, types); no network/broker/db modules
- `Note: the clone HEAD dda5334 has the same tree as 38209e98 (both dc82300d...); verified with git rev-parse <sha>^{tree}`

**codex: met.** The engine imported with only PATH in the environment and site packages disabled. It calculated the resulting position size and refused the order offline.

- `risk_engine/engine.py:267@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:282@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -i PATH="$PATH" python3 -S -c 'from risk_engine import OrderProposal,PortfolioState,validate_order; print(validate_order(OrderProposal("AAPL",201,"buy",100,stop_price=90),PortfolioState(100000,100000,True,())).reasons())' → ['max_position_pct: AAPL would be 20.10% of equity, max is 20%']

## RE2 (C): met

> Every rule the engine enforces has at least one named test that exercises its refusal.

**claude: met.** I grepped tests for broke(Rule.X) for each of the 14 Rule enum members. Each one has at least one named test that asserts the refusal.

- tests/test_risk_engine.py:78 test_live_account_is_refused (PAPER_ACCOUNT_ONLY); :100 test_option_contract_symbol_is_refused (STOCKS_ONLY); :173 test_order_exceeding_cash_is_refused (SUFFICIENT_CASH); :188 test_deployment_over_the_ceiling_is_refused (MAX_DEPLOYMENT_PCT); :252 test_lowering_a_stop_is_refused (STOP_NEVER_LOWERED) @38209e98c871b68d3ff4ba4ac87500264166fd7e
- tests/test_risk_engine_fail_closed.py:176 test_a_full_book_refuses_a_seventh_position (MAX_POSITIONS); :222 test_three_filled_buys_refuse_a_fourth (MAX_TRADES_PER_WEEK); tests/test_risk_engine_consistency.py:90 test_the_well_formed_book_still_refuses_at_21_percent (MAX_POSITION_PCT); tests/test_risk_engine_inputs.py:101 test_a_buy_with_both_a_stop_and_a_trail_is_refused (STOP_REQUIRED); :123 test_a_stop_placed_at_or_above_price_is_refused (STOP_DISTANCE); tests/test_versions.py:156 test_v2_sector_cap_allows_second_refuses_third (MAX_SECTOR_POSITIONS); :188 test_v2_cooldown_refuses_named_symbol_only (REENTRY_COOLDOWN); :181 test_v2_refuses_sector_etfs_as_active_positions (UNIVERSE); tests/test_composition_mandate.py:59 test_all_etf_book_refuses_a_rule_12_fallback_etf_add (COMPOSITION_MANDATE)
- $ env -u DATABASE_URL .venv/bin/python -m pytest -q tests/test_broker_boundary.py tests/test_mutation_validation.py tests/test_risk_engine_fail_closed.py tests/test_risk_engine.py tests/test_risk_engine_inputs.py tests/test_versions.py tests/test_strategy_version.py tests/test_refusal_inputs.py tests/test_enforcement_table.py -> 404 passed in 9.91s

**codex: met.** Named refusal tests cover all 14 Rule values, including the v2 sector cap, universe and cooldown rules, and the v1 composition mandate. The trail-ladder test also checks that proposing 7% when 5% is required returns a refusal.

- `risk_engine/models.py:41@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_risk_engine.py:78@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_risk_engine.py:398@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_versions.py:156@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_versions.py:181@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_versions.py:188@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_composition_mandate.py:65@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_t2_midday_trail_validators.py:104@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -i PATH="$PATH" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py tests/test_t2_midday_trail_validators.py::test_cli_refuses_trail_wider_than_ladder → 119 passed in 4.46s

## RE3 (B): met

> A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says.

**claude: met.** The inventory covers every rule in the rulebook (tests/test_enforcement_table.py checks this), and the classes are defined. All 3 sampled Engine symbols exist and refuse as the inventory says.

- docs/STRATEGY-SPEC.md:68-79@38209e98c871b68d3ff4ba4ac87500264166fd7e defines the classes Engine/Script/Monitor/Judgement/Advisory; docs/STRATEGY-SPEC.md:96-112 maps rules 1-14 plus the checklist to classes
- Sampled the first, a middle and the last Engine-only rows (1, 8, 13): risk_engine/engine.py:157-160 (OCC_OPTION -> STOCKS_ONLY), :322-331 (MAX_TRADES_PER_WEEK), :339-346 (SUFFICIENT_CASH on portfolio.cash) @38209e98c871b68d3ff4ba4ac87500264166fd7e
- $ PYTHONPATH=. .venv/bin/python probe.py -> rule1 option ['stocks_only: AAPL260116C00150000 is not an equity symbol...']; rule8 trades=2 True trades=3 ['max_trades_per_week: would be trade 4 this week, max is 3']; rule13 cash [... 'sufficient_cash: costs 10000 but only 5000 cash available' ...]

**codex: met.** The inventory defines five classes and its row keys match all 14 active rulebook rules plus the checklist. I sampled three distinct decisions: rule 7’s validate_stop_change refuses a lower stop, rule 8’s weekly cap refuses a fourth buy, and rule 13’s SUFFICIENT_CASH check refuses spending above available cash.

- `docs/STRATEGY-SPEC.md:68@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_enforcement_table.py:44@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:563@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:325@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:340@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -i PATH="$PATH" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_enforcement_table.py tests/test_risk_engine.py::test_fourth_trade_of_the_week_is_refused tests/test_risk_engine.py::test_lowering_a_stop_is_refused tests/test_risk_engine.py::test_order_exceeding_cash_is_refused → 36 passed in 0.02s

## RE4 (B): met

> Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet.

**claude: met.** I found 5 mutation call sites and all of them are in alpaca.sh. Each passes the validate_mutation.py gate, which calls the engine (cancel is checked there for paper mode and version binding). I found no bypass.

- $ git grep -nE 'curl\|urllib\|fetch\(\|X (POST\|DELETE\|PATCH)' (excl. docs/logs/tests) -> Alpaca mutations appear only at scripts/alpaca.sh:259 (POST orders), :263 (DELETE order), :266 (DELETE orders), :270 (DELETE position), :273 (DELETE positions); heartbeat.py:301 is a read-only GET /calendar; email.sh/dispatcher POST to non-broker services
- scripts/alpaca.sh:115-133@38209e98c871b68d3ff4ba4ac87500264166fd7e: case order\|close\|close-all\|cancel\|cancel-all requires ALPACA_RISK_OK and then runs validate_mutation.py under set -euo pipefail (line 4)
- scripts/validate_mutation.py:231 rejects bulk cancel-all/close-all; :388 calls risk_engine validate_order for order/close; cancel passes the same gate (paper check :294, version binding :233)
- Python callers (coordinator.py:893,990, replace_stop.py:329,345,420, close_position.py:335,354, submit_entry.py:241) all go through ADAPTER=scripts/alpaca.sh (replace_stop.py:81, validate_order.py:74)
- `tests/test_broker_boundary.py:138 test_a_fourth_buy_in_a_week_never_reaches_post, :156 test_naked_buy_never_reaches_post (passed)`

**codex: met.** All five HTTP write sites pass through validate_mutation: order POST and single-position close reach validate_order, single cancel takes the gate’s identity, status and portfolio checks, and cancel-all and close-all are refused before HTTP. Entry submission (submit_entry.py:265), close cancel/sell (close_position.py:354,413), stop cancel/replace/restore (replace_stop.py:345,405,420), and coordinator recovery/submit/retry (coordinator.py:893,990,1013) all use the same gated wrapper.

- `scripts/alpaca.sh:130@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:259@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:263@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:266@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:270@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:273@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:231@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:296@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:387@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:388@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/replace_stop.py:115@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_broker_boundary.py:120@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## RE5 (B): met

> A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it).

**claude: met.** A refusal records the rule id(s) and a readable reason. A test covers this, and a committed production record shows it.

- risk_engine/models.py:102-107@38209e98c871b68d3ff4ba4ac87500264166fd7e Violation(rule, detail); scripts/validate_order.py:404-406 emits {rule, detail} per violation
- tests/test_refusal_inputs.py:248 test_an_engine_refusal_records_the_proposal_portfolio_and_rules asserts 'max_positions' in record['rules'] and replay(record) == record['reason'] (passed)
- state/events.jsonl:587@38209e98c871b68d3ff4ba4ac87500264166fd7e committed record (2026-12-07T11:33:33Z): "rules":["max_positions","max_deployment_pct"], "reason":"max_positions: would open position 7, max is 6; max_deployment_pct: would deploy 93.41% of equity, max is 85%"

**codex: met.** During a run, the refusal record stores the rule identifiers and readable reason. Tests read the record back, assert the specific stop_distance or max_positions rule, and replay the inputs to reproduce the recorded reason.

- `scripts/validate_order.py:347@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/refusal_inputs.py:192@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/refusal_inputs.py:374@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_refusal_inputs.py:99@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_refusal_inputs.py:109@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_refusal_inputs.py:279@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## RE6 (A): met

> The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests.

**claude: met.** Tests show that missing or malformed input, an unavailable read, and an exception inside a check each end in a refusal or a raise, never an approval.

- tests/test_risk_engine_fail_closed.py:121 test_an_exception_reading_a_limit_is_raised_not_approved; :127 test_an_exception_reading_the_book_is_raised_not_approved; :236 test_a_closed_order_missing_its_side_key_is_refused; :271 test_an_unreadable_fill_is_refused_not_skipped @38209e98c871b68d3ff4ba4ac87500264166fd7e
- tests/test_mutation_validation.py:266 test_an_exception_inside_a_gate_read_is_a_refusal; :272 test_an_exception_inside_an_engine_check_is_a_refusal; :299 test_an_exception_inside_a_check_exits_refused_on_the_cli; :167 test_unreadable_pins_refuse_every_mutation
- scripts/validate_mutation.py:443 `except Exception` -> CheckFailed refusal
- `$ pytest tests/test_mutation_validation.py -k 'unbound or exception' -v -> 11 passed`

**codex: unmet.** Three filled buys correctly blocked a fourth. When the third row still reported status filled but reported zero filled shares and no fill timestamp, the weekly counter silently skipped it and the engine approved the same proposal.

- `risk_engine/weekly.py:64@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_order.py:162@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:324@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -i PATH="$PATH" python3 -S -c 'from risk_engine import *; from risk_engine.weekly import trades_this_week; from datetime import datetime,timezone; t=datetime(2026,12,8,15,tzinfo=timezone.utc); r=dict(side="buy",status="filled",qty="1",filled_qty="1",filled_at=t.isoformat()); rows=[dict(r,id=str(i)) for i in range(3)]; p=OrderProposal("AAPL",1,"buy",100,stop_price=90); verdict=lambda:validate_order(p,PortfolioState(10000,10000,True,(),trades_this_week=trades_this_week(rows,t))); print(verdict().approved,verdict().reasons()); rows[2].update(filled_qty="0",filled_at=None); print(verdict().approved,verdict().reasons())' → False ['max_trades_per_week: would be trade 4 this week, max is 3'] True []

**tiebreak: met.** Tests show the engine fails closed on exceptions inside checks, malformed limits/book/proposal, unreadable broker history, and missing data. List 2's counterexample does reproduce, but it works by setting filled_qty to a valid '0' with filled_at null. That is the documented shape of a canceled buy that filled nothing (weekly.py:64), and such a buy is not a trade under rule 8, so this is not a fail-open on missing or malformed input. Remaining gap: the contradictory status field is ignored.

- $ git checkout 38209e98c871b68d3ff4ba4ac87500264166fd7e (clone was at dda5334; merge commit of the same PR #311); git rev-parse HEAD -> 38209e98c871b68d3ff4ba4ac87500264166fd7e
- tests/test_risk_engine_fail_closed.py:121@38209e98c871b68d3ff4ba4ac87500264166fd7e test_an_exception_reading_a_limit_is_raised_not_approved (pytest.raises(Boom), not an approval)
- `tests/test_risk_engine_fail_closed.py:126@38209e98c871b68d3ff4ba4ac87500264166fd7e test_an_exception_reading_the_book_is_raised_not_approved (buy and sell)`
- tests/test_risk_engine_fail_closed.py:236@38209e98c871b68d3ff4ba4ac87500264166fd7e missing side key refused; :271 unreadable fill (bad qty, bad/naive/int timestamp) refused not skipped; :287 buy with None/empty/negative filled_qty refused; :294 buy missing fill keys refused; :256 history at page cap refused as possibly truncated
- `risk_engine/weekly.py:44-63@38209e98c871b68d3ff4ba4ac87500264166fd7e raises on truncated history, non-object rows, missing side, missing/negative filled_qty`
- tests/test_mutation_validation.py:266@38209e98c871b68d3ff4ba4ac87500264166fd7e exception inside a gate read is a refusal; :272 exception inside an engine check is a refusal; :299 CLI exits 3 with 'REFUSED mutation'
- scripts/validate_mutation.py:443@38209e98c871b68d3ff4ba4ac87500264166fd7e `except Exception` -> as_refusal(exc), every exception refuses
- `scripts/validate_order.py:162-165@38209e98c871b68d3ff4ba4ac87500264166fd7e unreadable weekly history exits EXIT_NO_STATE rather than proceeding`
- `$ .venv/bin/python -m pytest tests/test_risk_engine_fail_closed.py tests/test_mutation_validation.py -q -> 152 passed in 0.96s`
- $ python3 -S -c '...PortfolioState(10000,10000,True,(),trades_this_week=X)...' for X in -5, None, "2", 2.5, True -> RAISED ValueError 'PortfolioState.trades_this_week must be a non-negative int' (TypeError for bool); no approval
- `$ (evidence list 2 command, rerun) -> False ['max_trades_per_week: would be trade 4 this week, max is 3'] / True []`

## RE7 (A): met

> Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README.

**claude: met.** The rules the engine does not enforce are listed with reasons, in the README and in the strategy spec it links to.

- README.md:163-189@38209e98c871b68d3ff4ba4ac87500264166fd7e 'Where the line is drawn' table: rules 5, 10, 12 Script and 9, 11 Judgement, each with a 'Why there' reason; links docs/STRATEGY-SPEC.md §2.1 (README.md:169)
- docs/STRATEGY-SPEC.md:96-112 and §2.3 (:121-142) list each non-engine rule or clause with its reason (e.g. rule 5 'structurally late', checklist target 'record-keeping clause'); risk_engine/engine.py:61-119 UNMECHANISED mirrors them

**codex: met.** The README links directly to the inventory and architecture explanation. They identify the model’s selection judgments, advisory checklist and recording clauses, and script-owned actions such as loss cuts, sector bans and the deployment backstop, with reasons for keeping them outside the order engine.

- `README.md:169@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:288@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `ARCHITECTURE.md:251@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/STRATEGY-SPEC.md:112@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:62@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/loss_cuts.py:66@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/blotter.py:142@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_risk_engine.py:428@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## RE8 (A): met

> The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test).

**claude: met.** The parameters are versioned and pinned by hash. Tests show that a mutation under an unset, malformed, unknown or unapproved version is refused.

- risk_engine/versions.py:149 V1 / :168 V2 StrategyParams records; :190-193 params_for raises on unknown version; docs/rulebook-pins.json pins approved version + sha256 (scripts/strategy_version.py:86-104)
- `scripts/validate_mutation.py:232-234,249 refuse every mutation except protective-stop restoration when binding.error`
- tests/test_mutation_validation.py:149 test_unbound_runner_cannot_buy[None,'','V1','v2']; :159 test_unbound_runner_cannot_close_or_cancel; tests/test_strategy_version.py:59 test_edited_rulebook_without_bump_is_an_error, :52 test_bad_env_is_an_error... (v9 -> MISMATCH)
- `$ pytest tests/test_mutation_validation.py -k 'unbound or exception' -v -> 11 passed in 0.03s`

**codex: met.** The binding selects a versioned parameter record from the approved pin. Tests verify that an unapproved v2 buy is refused and that protective-stop restoration by an unbound runner must still satisfy the approved version’s rules.

- `risk_engine/versions.py:187@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/strategy_version.py:102@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/strategy_version.py:155@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:250@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:276@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_strategy_version.py:49@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_mutation_validation.py:150@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replace_stop.py:780@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## Top gaps (as reported by each grader)

**claude:**
- Minor (no criterion unmet): _validate_sell reports 'no such position' and oversell under Rule.STOCKS_ONLY (risk_engine/engine.py:216-227), so the refusal names the wrong rule. A dedicated coherence rule id would make RE5's 'rule that refused' exact.
- Minor: cancel is gated by validate_mutation.py (paper check, version binding, asset and order identity) but not by any rule in risk_engine.validate_order. Routing cancels of protective stops through an engine coverage check would make RE4 stronger.
- Minor: under a stripped PATH, 2 tests in tests/test_t1_validate_gate.py fail because they depend on a tool outside /usr/bin:/bin (they pass with the normal PATH). Documenting that dependency would make offline runs reproducible.

**codex:**
- RE6: Reject a closed buy whose filled status contradicts its fill data before computing the weekly count. Add a regression test showing that this malformed third row blocks a fourth buy before submission.
