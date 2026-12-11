# RE: Risk-engine correctness

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| RE1 | C | met | met | — | **met** |
| RE2 | C | met | met | — | **met** |
| RE3 | B | met | met | — | **met** |
| RE4 | B | met | met | — | **met** |
| RE5 | B | met | met | — | **met** |
| RE6 | A | met | unmet | unmet | **unmet** |
| RE7 | A | met | met | — | **met** |
| RE8 | A | met | met | — | **met** |

Raw grader output: [claude](RE-claude.json), [codex](RE-codex.json), [tiebreak](RE-tiebreak.json).

## RE1 (C): met

> Hard trading rules exist as executable code, not only as prose, in a module that imports and runs without network or credentials.

**claude: met.** The rules are executable Python. The module imports and runs with an empty environment, no credentials, and socket connects patched to raise. It needs Python 3.11 or later: system Python 3.9 fails at risk_engine/protection.py:76, but pyproject requires >=3.11.

- risk_engine/engine.py:124@0017cfe5410be1bf2b587a163c5a440146e5fae4 (validate_order), risk_engine/engine.py:475 (validate_stop_change), risk_engine/versions.py:142 (V1 params)
- $ env -i PATH=/usr/bin:/bin HOME=$HOME .venv/bin/python -c "import socket; socket.socket.connect=boom; socket.create_connection=boom; import risk_engine; from risk_engine.engine import validate_stop_change; print(validate_stop_change('100','95','120').violations)" -> imported .../risk_engine/__init__.py (Violation(rule=<Rule.STOP_NEVER_LOWERED: 'stop_never_lowered'>, detail='stop may never move down: 100 -> 95'),)

**codex: met.** The engine imported with only PATH in the environment and socket operations blocked. It computed the proposed position size and refused it at 20.10% of equity.

- `risk_engine/engine.py:249@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:266@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH="$PATH" python3 -S -c 'import sys; sys.addaudithook(lambda event, args: sys.exit("network unavailable") if event.startswith("socket.") else None); from risk_engine import OrderProposal, PortfolioState, validate_order; state=PortfolioState("100000","100000",True,()); print(validate_order(OrderProposal("AAPL",201,"buy",100,stop_price=90),state).reasons())' -> ['max_position_pct: AAPL would be 20.10% of equity, max is 20%']

## RE2 (C): met

> Every rule the engine enforces has at least one named test that exercises its refusal.

**claude: met.** I listed all 14 values of the Rule enum (risk_engine/models.py:28-49), grepped tests/ for each, and confirmed that every one has at least one named test asserting a refusal on that rule.

- tests/test_risk_engine.py:73 test_live_account_is_refused (PAPER_ACCOUNT_ONLY); tests/test_risk_engine.py:95 test_option_contract_symbol_is_refused (STOCKS_ONLY); tests/test_reservations.py:147 test_a_reserved_new_symbol_takes_a_slot (MAX_POSITIONS); tests/test_composition_mandate.py:143 test_refusal_names_every_rule_including_the_mandate (MAX_POSITION_PCT, COMPOSITION_MANDATE); tests/test_reservations.py:196 test_a_reservation_takes_a_weekly_trade (MAX_TRADES_PER_WEEK); tests/test_reservations.py:256 test_reserved_notional_is_not_available_cash (SUFFICIENT_CASH); tests/test_reservations.py:244 test_reserved_notional_counts_as_deployed (MAX_DEPLOYMENT_PCT); tests/test_risk_engine_inputs.py:101 test_a_buy_with_both_a_stop_and_a_trail_is_refused (STOP_REQUIRED); tests/test_stop_renewal.py:26 test_lowered_renewal_is_refused (STOP_NEVER_LOWERED); tests/test_risk_engine_inputs.py:123 test_a_stop_placed_at_or_above_price_is_refused (STOP_DISTANCE); tests/test_reservations.py:281 (MAX_SECTOR_POSITIONS); tests/test_versions.py:183 test_v2_cooldown_refuses_named_symbol_only (REENTRY_COOLDOWN); tests/test_versions.py:176 test_v2_refuses_sector_etfs_as_active_positions (UNIVERSE); tests/test_composition_mandate.py:59 test_all_etf_book_refuses_a_rule_12_fallback_etf_add (COMPOSITION_MANDATE)
- $ .venv/bin/python -m pytest -q tests/test_risk_engine.py tests/test_risk_engine_fail_closed.py tests/test_risk_engine_inputs.py tests/test_composition_mandate.py tests/test_versions.py tests/test_strategy_version.py tests/test_mutation_validation.py tests/test_stop_renewal.py tests/test_reservations.py tests/test_broker_boundary.py tests/test_enforcement_table.py -> 373 passed in 13.82s

**codex: met.** All 14 Rule members have a named test that exercises a refusal and checks its rule identifier. A separate CLI test exercises refusal of a trail wider than the required ladder step.

- `risk_engine/models.py:36@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:76@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:98@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:112@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:132@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:152@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:165@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:181@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:202@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:217@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:244@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_versions.py:157@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_versions.py:179@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_versions.py:185@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_composition_mandate.py:61@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_t2_midday_trail_validators.py:104@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py tests/test_t2_midday_trail_validators.py -> 137 passed in 5.77s

## RE3 (B): met

> A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says.

**claude: met.** The inventory covers all 14 rules and the checklist, the classes are defined in CONTEXT.md, and all three sampled Engine-class symbols exist and do what the inventory says.

- `docs/STRATEGY-SPEC.md:97-113@0017cfe5410be1bf2b587a163c5a440146e5fae4 (rules 1-14 plus the entry checklist, each with a Class column)`
- `CONTEXT.md:153-161@0017cfe5410be1bf2b587a163c5a440146e5fae4 (defines the Engine, Script, Monitor, Judgement and Advisory classes)`
- Sample (chose three Engine-class rules with distinct checks: 3, 13, 7): rule 3 MAX_POSITIONS -> risk_engine/engine.py:248-256 refuses when open_count > params.max_positions (V1 = 6); rule 13 SUFFICIENT_CASH -> risk_engine/engine.py:322-330 refuses when notional > cash minus reserved notional; rule 7 validate_stop_change -> risk_engine/engine.py:475-501 adds STOP_NEVER_LOWERED when proposed < current, then the placement check enforces the 3% minimum distance
- `$ pytest tests/test_enforcement_table.py -> 33 passed`

**codex: met.** The inventory defines five classes and covers all 14 active rulebook rules plus the checklist. I sampled three distinct constraints: rule 3 counts positions and caps resulting position value, rule 8 refuses a fourth weekly trade, and rule 13 refuses a buy exceeding available cash.

- `docs/STRATEGY-SPEC.md:68@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/STRATEGY-SPEC.md:98@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_enforcement_table.py:44@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_enforcement_table.py:51@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:249@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:266@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:309@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:323@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_enforcement_table.py tests/test_risk_engine.py::test_seventh_position_is_refused tests/test_risk_engine.py::test_position_over_20pct_is_refused tests/test_risk_engine.py::test_fourth_trade_of_the_week_is_refused tests/test_risk_engine.py::test_order_exceeding_cash_is_refused -> 37 passed in 0.16s

## RE4 (B): met

> Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet.

**claude: met.** Mutation call sites found: alpaca.sh order, cancel, cancel-all, close and close-all, reached through replace_stop.mutate from submit_entry, close_position, coordinator recovery, protection_monitor and replace_stop. Every one passes through the validate_mutation.py gate, which calls the engine. The bulk commands are refused by the gate, and no bypass was found.

- $ git grep -n -i 'curl\|urllib\|requests.\|alpaca.markets\|fetch(' (excluding docs and tests) -> the only broker POST/DELETE calls are in scripts/alpaca.sh:258 (order POST), :263 (cancel), :266 (cancel-all), :270 (close), :273 (close-all). scripts/heartbeat.py:250 is a GET on /calendar (read-only). dispatcher/worker.js:57 calls GitHub, not the broker.
- scripts/alpaca.sh:4@0017cfe set -euo pipefail; scripts/alpaca.sh:115-133: every mutating subcommand (order\|close\|close-all\|cancel\|cancel-all) requires ALPACA_RISK_OK and then runs validate_mutation.py on the exact command and body before any HTTP request
- scripts/validate_mutation.py:224 refuses bulk mutations ('bulk mutations are disabled'); validate_mutation.py:148/154/384 require approval from the engine's validate_stop_placement, validate_stop_change/renewal and validate_order
- Python callers: scripts/replace_stop.py:110-116 mutate() -> bash alpaca.sh; used by submit_entry.py:121, close_position.py:141, coordinator.py:1364 and protection_monitor.py:160 (run=mutate)
- tests/test_broker_boundary.py:116 test_changed_quantity_never_reaches_post, :125 test_naked_buy_never_reaches_post; tests/test_t1_validate_gate.py:75,94 -> passed

**codex: met.** I found five broker write sites in alpaca.sh: order, cancel, cancel-all, close, and close-all. All pass the exact command and argument to validate_mutation, which calls the engine for orders and closes, checks individual cancels against broker state, and refuses both bulk operations. Entry submission, close cancellation and sale, stop cancellation, replacement and restoration, monitor actions, coordinator recovery and retries, and direct routine wrapper calls all reach that gate.

- `scripts/submit_entry.py:265@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/close_position.py:354@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/close_position.py:413@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/protection_monitor.py:92@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replace_stop.py:345@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replace_stop.py:405@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replace_stop.py:420@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coordinator.py:893@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coordinator.py:990@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coordinator.py:1013@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replace_stop.py:115@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:129@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:259@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:263@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:266@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:270@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:273@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:224@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:285@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:377@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_broker_boundary.py tests/test_mutation_validation.py::test_bulk_actions_fail_before_broker_reads -> 10 passed in 5.92s

## RE5 (B): met

> A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it).

**claude: met.** Each refusal names the rule it broke and carries a readable reason. This is shown in code, in tests, and in committed run records.

- risk_engine/models.py:84-89@0017cfe5410be1bf2b587a163c5a440146e5fae4 Violation(rule, detail).__str__ -> 'rule: detail'; scripts/validate_order.py:387-397 prints REFUSED with each reason and exits 3
- `tests/test_composition_mandate.py:143 test_refusal_names_every_rule_including_the_mandate`
- `state/events.jsonl:519@0017cfe ... "outcome":"refused","refusals":["validate_order REFUSED buy 94 SO (max_positions 7>6; deployment 92.83%)", ...]`
- scripts/validate_mutation.py:442-458 _record writes the gate's refusal reason and inputs; tests/test_mutation_validation.py:267 asserts that the record's reason equals the refusal

**codex: met.** For a refused buy in a started run, the test reads the persisted record, checks that its rule is stop_distance, and verifies that replay reproduces the recorded reason exactly.

- `risk_engine/models.py:88@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:384@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/refusal_inputs.py:192@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/refusal_inputs.py:371@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/run_record.py:482@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_refusal_inputs.py:99@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_refusal_inputs.py:109@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## RE6 (A): unmet

> The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests.

**claude: met.** Tests show that malformed input, unavailable or failing broker reads, and exceptions inside engine checks all end in a refusal, never an approval. I saw this incidentally too: when alpaca.sh's python3 resolved to Python 3.9 and the gate crashed, set -e aborted before any HTTP request.

- tests/test_risk_engine_fail_closed.py:102 test_an_exception_reading_a_limit_is_raised_not_approved; :108 test_an_exception_reading_the_book_is_raised_not_approved; :30-61 boolean/malformed fields are rejected
- tests/test_mutation_validation.py:253 test_an_exception_inside_a_gate_read_is_a_refusal; :259 test_an_exception_inside_an_engine_check_is_a_refusal; :182/:218 a malformed order row refuses; :108 a stale, future or naive quote refuses; :286 test_an_exception_inside_a_check_exits_refused_on_the_cli
- `scripts/validate_mutation.py:403-439 checked_mutation turns any exception into CheckFailed, a ValueError refusal; main returns 3`
- $ PATH=.venv/bin:... pytest -q tests/test_risk_engine_fail_closed.py tests/test_broker_boundary.py tests/test_t1_validate_gate.py tests/test_mutation_validation.py tests/test_strategy_version.py -> 121 passed in 7.94s

**codex: unmet.** The engine accepts an empty mapping as a position list, converts it to an empty portfolio of holdings, and approves the buy. In a separate offline check of the broker-history path, removing the side from the third filled order reduced the weekly count from three to two and changed the next buy from refused to approved.

- `risk_engine/models.py:207@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH="$PATH" python3 -S -c 'from risk_engine import OrderProposal, PortfolioState, validate_order; s=PortfolioState(100000,100000,True,(),positions={}); print(s.positions,validate_order(OrderProposal("AAPL",1,"buy",100,stop_price=90),s).approved)' -> () True
- `scripts/validate_order.py:166@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_order.py:223@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:309@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_mutation_validation.py:259@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**tiebreak: unmet.** The tests do show that an exception inside a check or a data read is raised or refused, not approved, and that several malformed fields are rejected. But the engine does not fail closed for every malformed input. Under V2, passing cooldown_symbols as a bare string ("AAPL") instead of a set turns it into {'A','P','L'}. The re-entry-cooldown refusal then disappears, and an order that is refused when the input is well-formed is approved. Positions passed as a dict or a string are also accepted silently and treated as an empty book. The production caller passes a frozenset (scripts/validate_order.py:225), but the criterion asks for 'never an approval' on malformed input, and no test covers these cases. Unmet.

- `$ python3 -m pytest -q -p no:cacheprovider tests/test_risk_engine_fail_closed.py tests/test_mutation_validation.py -> 67 passed in 0.84s`
- `tests/test_risk_engine_fail_closed.py:102@0017cfe5410be1bf2b587a163c5a440146e5fae4 (test_an_exception_reading_a_limit_is_raised_not_approved)`
- `tests/test_mutation_validation.py:259@0017cfe5410be1bf2b587a163c5a440146e5fae4 (test_an_exception_inside_an_engine_check_is_a_refusal)`
- risk_engine/models.py:226@0017cfe5410be1bf2b587a163c5a440146e5fae4 (cooldown_symbols coerced with frozenset(... for s in self.cooldown_symbols) and its type is not checked, so a bare string is split into characters)
- `risk_engine/models.py:207@0017cfe5410be1bf2b587a163c5a440146e5fae4 (positions coerced with tuple(self.positions) and its type is not checked)`
- $ python3 -I /tmp/re6probe2.py $PWD  (V2 params, OrderProposal("AAPL",1,"buy",100,stop_price=93,sector="Technology"), PortfolioState(100000,100000,True,(),cooldown_symbols=...)) -> frozenset({'AAPL'}) -> frozenset({'AAPL'}) False [<Rule.REENTRY_COOLDOWN: 'reentry_cooldown'>] / 'AAPL' -> frozenset({'A', 'L', 'P'}) True []
- `$ python3 -I /tmp/re6probe.py $PWD -> dict{} positions= () approved= True / str'' positions= () approved= True`
- `$ grep -rn 'cooldown_symbols="' tests -> (no output; no test covers a malformed cooldown_symbols)`

## RE7 (A): met

> Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README.

**claude: met.** The rules the engine does not enforce (5, 9, 10, 11, 12, rule 2's lower bound, and the checklist's catalyst and target) are each listed with their class and a reason, in README and in the spec it links. Rule 10's 'why' is the weakest: it says how the rule is computed rather than why the engine does not enforce it.

- README.md:156@0017cfe5410be1bf2b587a163c5a440146e5fae4 links to docs/STRATEGY-SPEC.md §2.1; README.md:162-176 table with an 'Enforced by' and a 'Why there' column (e.g. :166 rule 5 Script, structurally late; :170 rule 9 Judgement, v1 never defines momentum)
- `README.md:210-225 'What this does not do': 'Rules 9 and 11 are judgement. No code checks them.' and 'Rule 5 is late by design.'`
- docs/STRATEGY-SPEC.md:112-113 rule 14 waiver reason is Advisory; the checklist row gives the reasons for catalyst and target; docs/STRATEGY-SPEC.md:121-143 §2.3 Known gaps (rules 5, 6, 10)

**codex: met.** The README links the inventory and architecture explanation. They identify decisions left to judgment, advisory checklist items, and rules computed elsewhere, with reasons that match the code: for example, the loss cut depends on a held position’s return and the sector ban depends on prior fills.

- `README.md:156@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:271@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `ARCHITECTURE.md:238@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/STRATEGY-SPEC.md:112@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:64@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/loss_cuts.py:66@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/blotter.py:142@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_risk_engine.py:415@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_enforcement_table.py:142@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## RE8 (A): met

> The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test).

**claude: met.** Parameters are versioned records bound to an approved, sha-pinned rulebook. Tests show that a mutation under an unset, malformed, unknown or unapproved version is refused.

- `risk_engine/versions.py:142-187@0017cfe5410be1bf2b587a163c5a440146e5fae4 frozen V1 and V2 StrategyParams; params_for raises on an unknown version`
- `scripts/validate_mutation.py:224-243: with binding.error set, every mutation except protective-stop restoration is refused`
- tests/test_mutation_validation.py:141 test_unbound_runner_cannot_buy[None,'','V1','v2']; :152 test_unbound_runner_cannot_close_or_cancel; :160 test_unreadable_pins_refuse_every_mutation
- tests/test_strategy_version.py:52 test_bad_env_is_an_error_but_the_approved_params_survive (v9 and v1.2 give MISMATCH); :59 test_edited_rulebook_without_bump_is_an_error
- `$ pytest tests/test_strategy_version.py tests/test_mutation_validation.py ... -> 121 passed`

**codex: met.** The active v1.3 rulebook selects v1 parameters. Tests verify that requesting the known but unapproved v2 refuses a buy, missing binding refuses closes and cancels, and protective-stop restoration by an unbound runner still applies the approved parameters.

- `risk_engine/versions.py:142@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/versions.py:161@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/rulebook-pins.json:3@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/strategy_version.py:102@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/strategy_version.py:129@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:243@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:269@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_mutation_validation.py:141@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replace_stop.py:753@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## Top gaps (as reported by each grader)

**claude:**
- None unmet. Weakest point is RE7: rule 10's entry gives how it is computed (scripts/blotter.py) but not why the engine leaves it to a script. Stating that reason in docs/STRATEGY-SPEC.md §2.1 or the README 'Why there' column would make RE7 unambiguous.
- RE1/RE6 robustness: scripts/alpaca.sh runs a bare python3. On a host whose python3 is older than 3.11 the gate crashes; it still fails closed (set -e), but it refuses everything. Pinning the interpreter, or checking the version first with a clear message, would make the refusal readable.
- RE4: the gate allows cancels without any engine rule check (validate_mutation.py returns None for cancels after identity and paper checks). Documenting why a cancel needs no engine rule would make the boundary claim complete.

**codex:**
- RE6: Validate the positions collection before converting it to a tuple, and reject closed-order history rows whose side cannot be determined. Add regression tests showing both malformed inputs refuse a buy.
