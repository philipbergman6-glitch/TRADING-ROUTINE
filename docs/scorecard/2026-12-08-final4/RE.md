# RE: Risk-engine correctness

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** The rules are executable Python in risk_engine/. Run with an empty environment (no credentials, no network), the module imported and refused orders that break the rules.

- risk_engine/engine.py:122@b1e5d47f754d3526e47430eaba501c875322c344 (validate_order; the module docstring says it is pure, and the only imports are .models and .versions, engine.py:13-32)
- `risk_engine/models.py:33@b1e5d47f754d3526e47430eaba501c875322c344 (Rule enum)`
- $ env -i PATH=$PATH python3 -I -c "...validate_order(b(symbol='AAPL260116C00150000'),pf()).reasons()..." -> "ok True" / "opt ['stocks_only: AAPL260116C00150000 is not an equity symbol; ...']" / "wk ['max_trades_per_week: would be trade 4 this week, max is 3']" / "stop ['stop_never_lowered: stop may never move down: 90 -> 85']"

**codex: met.** The engine imported and refused a fourth weekly buy with an empty environment and a guard that exits on socket use. The prepared clone resolves the requested SHA and HEAD to the same Git tree.

- $ git rev-parse 'b1e5d47f754d3526e47430eaba501c875322c344^{tree}' 'HEAD^{tree}' -> a069f4f32c3dea94ac0a8496bb1b4012c6949c6c a069f4f32c3dea94ac0a8496bb1b4012c6949c6c
- `risk_engine/engine.py:122@b1e5d47f754d3526e47430eaba501c875322c344`
- $ env -i .venv/bin/python -c 'import sys; sys.addaudithook(lambda event,args: sys.exit(10) if event.startswith("socket.") else None); from risk_engine import OrderProposal,PortfolioState,validate_order; print(validate_order(OrderProposal("AAPL",1,"buy",100,stop_price=90),PortfolioState(equity=10000,cash=10000,is_paper=True,reservations=(),positions=(),trades_this_week=3)).reasons())' -> ['max_trades_per_week: would be trade 4 this week, max is 3']

## RE2 (C): met

> Every rule the engine enforces has at least one named test that exercises its refusal.

**claude: met.** I listed all 14 values of the Rule enum (models.py:41-54). Each has at least one named test that asserts result.broke(Rule.X) on a refused order.

- `tests/test_risk_engine.py:78 test_live_account_is_refused (PAPER_ACCOUNT_ONLY)`
- `tests/test_risk_engine.py:100 test_option_contract_symbol_is_refused (STOCKS_ONLY)`
- tests/test_reservations.py:152 test_a_reserved_new_symbol_takes_a_slot (MAX_POSITIONS); tests/test_risk_engine_fail_closed.py:176 test_a_full_book_refuses_a_seventh_position
- `tests/test_reservations.py:236 (MAX_POSITION_PCT), :201 (MAX_TRADES_PER_WEEK), :261 (SUFFICIENT_CASH), :249 (MAX_DEPLOYMENT_PCT), :291 (MAX_SECTOR_POSITIONS)`
- tests/test_risk_engine.py:209 test_unprotected_buy_is_refused (STOP_REQUIRED), :252 test_lowering_a_stop_is_refused (STOP_NEVER_LOWERED), :224 test_stop_inside_3pct_is_refused (STOP_DISTANCE)
- `tests/test_versions.py:188 test_v2_cooldown_refuses_named_symbol_only (REENTRY_COOLDOWN), :181 test_v2_refuses_sector_etfs_as_active_positions (UNIVERSE)`
- `tests/test_composition_mandate.py:59 (COMPOSITION_MANDATE)`
- $ uv run --frozen pytest -q tests/test_risk_engine.py tests/test_risk_engine_fail_closed.py tests/test_risk_engine_inputs.py tests/test_risk_engine_consistency.py tests/test_versions.py tests/test_mutation_validation.py tests/test_strategy_version.py tests/test_refusal_inputs.py tests/test_enforcement_table.py tests/test_composition_mandate.py tests/test_broker_boundary.py -> 662 passed in 17.01s

**codex: met.** I observed a named test check a refused result for each of the 14 Rule values, including the v2 sector cap, universe and cooldown rules. A separate CLI test exercises refusal of a trail wider than the gain ladder permits.

- `risk_engine/models.py:41@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_risk_engine.py:78@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_risk_engine.py:398@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_versions.py:156@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_versions.py:181@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_versions.py:188@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_composition_mandate.py:59@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_t2_midday_trail_validators.py:104@b1e5d47f754d3526e47430eaba501c875322c344`
- $ .venv/bin/python -m pytest -q tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py tests/test_enforcement_table.py tests/test_risk_engine_fail_closed.py tests/test_risk_engine_consistency.py tests/test_mutation_validation.py tests/test_strategy_version.py tests/test_broker_boundary.py tests/test_refusal_inputs.py -> 583 passed in 16.76s

## RE3 (B): met

> A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says.

**claude: met.** The inventory and the class definitions exist. All three sampled Engine symbols exist and refused as the inventory describes when I ran them.

- `docs/STRATEGY-SPEC.md:68-78@b1e5d47f754d3526e47430eaba501c875322c344 (classes defined: Engine, Script, Monitor, Judgement, Advisory)`
- docs/STRATEGY-SPEC.md:87-113@b1e5d47f754d3526e47430eaba501c875322c344 (one row for each of v1 rules 1-14 plus the entry checklist, each with a class and an enforcing symbol); v2 table at docs/STRATEGY-SPEC.md:171-190 maps each proposed rule to a class
- `tests/test_enforcement_table.py:44 test_every_rulebook_rule_has_a_row`
- Sample (the first, middle and last whole-Engine rows in the table): rule 1 STOCKS_ONLY at risk_engine/engine.py:157-163; rule 8 MAX_TRADES_PER_WEEK at risk_engine/engine.py:320-332; rule 13 SUFFICIENT_CASH on cash at risk_engine/engine.py:334-346, with scripts/validate_order.py:236-238 feeding account['cash'], not buying_power
- $ python3 -I snippet -> "opt ['stocks_only: ...']", "wk ['max_trades_per_week: would be trade 4 this week, max is 3']", "cash ['sufficient_cash: costs 1500 but only 1000 cash available', ...]"

**codex: met.** The inventory defines five enforcement classes, and its row keys match all 14 active rules plus the entry checklist. I selected three distinct decisions: rule 8 checks the proposed weekly trade count, rule 13 checks available cash after reservations, and rule 14 refuses a new broad ETF in a book with no single name unless a waiver is supplied.

- `docs/STRATEGY-SPEC.md:68@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_enforcement_table.py:44@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_enforcement_table.py:52@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:325@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:340@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:172@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:195@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_risk_engine.py:154@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_risk_engine.py:173@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_composition_mandate.py:69@b1e5d47f754d3526e47430eaba501c875322c344`

## RE4 (B): met

> Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet.

**claude: met.** Every mutation, Python or prompt-driven, goes through alpaca.sh, and alpaca.sh always runs validate_mutation, which calls the engine. I found no bypass. Cancels are checked by the gate (order identity, held position, version binding) but are not themselves scored by validate_order.

- scripts/alpaca.sh:115-135@b1e5d47f754d3526e47430eaba501c875322c344 (for order\|close\|close-all\|cancel\|cancel-all it requires ALPACA_RISK_OK=1 and then always runs validate_mutation.py under set -e)
- `scripts/alpaca.sh:268-286 (the only POST and DELETE calls to the broker; there is no PATCH or replace subcommand)`
- `scripts/validate_mutation.py:231 (bulk refused), :388 validate_order(...) and :154-161 validate_stop_placement/change/renewal (the gate calls the engine)`
- Mutation call sites found with git grep, each with its gate: scripts/replace_stop.py:112 mutate() -> bash alpaca.sh -> validate_mutation; scripts/coordinator.py:973 Session.run -> injected run=mutate (coordinator.py:1368); scripts/submit_entry.py:122, scripts/close_position.py:142, scripts/protection_monitor.py:160 all default run=mutate; routines/.claude commands at .claude/commands/market-open.md:73, midday.md:63, trade.md:76 call ALPACA_RISK_OK=1 bash scripts/alpaca.sh order -> validate_mutation
- git grep for curl/urllib/fetch outside alpaca.sh: heartbeat.py:299 is a GET to /calendar, dispatcher/worker.js:57 is a GitHub dispatch, email.sh and perplexity.sh are not broker calls
- tests/test_broker_boundary.py:138 test_a_fourth_buy_in_a_week_never_reaches_post; $ pytest tests/test_broker_boundary.py tests/test_t1_validate_gate.py -k 'sideless or flagged or fourth' -> 5 passed

**codex: met.** All five broker HTTP write sites pass through validate_mutation.py. Order submission and single-position close call validate_order, protective orders also check the stop floor, single cancellation uses the gate’s identity, status and account checks, and the gate refuses both bulk commands before HTTP.

- $ rg -n -- '-X (POST\|DELETE)' scripts/alpaca.sh -> 271:      -X POST -d "$body" "$API/orders" 275:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/orders/$oid" 278:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/orders" 282:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/positions/$sym" 285:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/positions"
- `scripts/alpaca.sh:130@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:231@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:252@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:296@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:387@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/replace_stop.py:117@b1e5d47f754d3526e47430eaba501c875322c344 — common mutation adapter invokes alpaca.sh`
- `scripts/submit_entry.py:266@b1e5d47f754d3526e47430eaba501c875322c344 — entry POST through the coordinator`
- `scripts/close_position.py:355@b1e5d47f754d3526e47430eaba501c875322c344 — cancel through the adapter`
- `scripts/close_position.py:414@b1e5d47f754d3526e47430eaba501c875322c344 — exit POST through the coordinator`
- `scripts/protection_monitor.py:92@b1e5d47f754d3526e47430eaba501c875322c344 — monitor delegates stop changes to replace_stop`
- `scripts/replace_stop.py:346@b1e5d47f754d3526e47430eaba501c875322c344 — cancel`
- `scripts/replace_stop.py:406@b1e5d47f754d3526e47430eaba501c875322c344 — replacement POST`
- `scripts/replace_stop.py:421@b1e5d47f754d3526e47430eaba501c875322c344 — restoration POST`
- `scripts/coordinator.py:895@b1e5d47f754d3526e47430eaba501c875322c344 — recovery POST through the adapter`
- `scripts/coordinator.py:992@b1e5d47f754d3526e47430eaba501c875322c344 — first POST through the adapter`
- `scripts/coordinator.py:1015@b1e5d47f754d3526e47430eaba501c875322c344 — retry POST through the adapter`
- `routines/market-open.md:54@b1e5d47f754d3526e47430eaba501c875322c344 — direct wrapper invocation`
- `routines/midday.md:53@b1e5d47f754d3526e47430eaba501c875322c344 — direct wrapper invocation`
- `.claude/commands/market-open.md:73@b1e5d47f754d3526e47430eaba501c875322c344 — direct wrapper invocation`
- `.claude/commands/midday.md:63@b1e5d47f754d3526e47430eaba501c875322c344 — direct wrapper invocation`
- `.claude/commands/trade.md:76@b1e5d47f754d3526e47430eaba501c875322c344 — direct wrapper invocation`
- `tests/test_broker_boundary.py:120@b1e5d47f754d3526e47430eaba501c875322c344`

## RE5 (B): met

> A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it).

**claude: met.** A refusal names its Rule and gives a readable detail. Tests confirm it is recorded, and committed trade-log entries quote real refusals.

- `risk_engine/models.py:101-133@b1e5d47f754d3526e47430eaba501c875322c344 (Violation(rule, detail); reasons() gives 'rule: detail')`
- `scripts/validate_mutation.py:433-474 (checked_mutation records the refusal with reason and inputs via record_refusal)`
- `tests/test_refusal_inputs.py:80 test_a_refused_buy_leaves_inputs_that_replay_to_the_same_refusal (asserts record['rules']==['stop_distance'] and the reason)`
- `tests/test_refusal_inputs.py:248 test_an_engine_refusal_records_the_proposal_portfolio_and_rules`
- `memory/TRADE-LOG.md:3876@b1e5d47f754d3526e47430eaba501c875322c344 committed record: exit 3 refused: "stop_never_lowered: 838.79 -> 835.2945"`

**codex: met.** The position-limit refusal records max_positions and explains how many positions the order would open against the cap. The test reads the saved rule identifier and verifies that replay reproduces the recorded reason.

- `risk_engine/engine.py:270@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:349@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/refusal_inputs.py:110@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_refusal_inputs.py:279@b1e5d47f754d3526e47430eaba501c875322c344`

## RE6 (A): unmet

> The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests.

**claude: met.** Tests show that malformed input, unavailable broker or store data, and exceptions inside checks each end in a refusal or a non-zero exit before any POST. None of them reaches an approval.

- `scripts/validate_mutation.py:414-455@b1e5d47f754d3526e47430eaba501c875322c344 (any exception -> CheckFailed(ValueError) -> main returns 3)`
- `scripts/validate_order.py:118-138 (adapter failure -> sys.exit(4), which alpaca.sh's set -e turns into no POST)`
- tests/test_risk_engine_fail_closed.py:121 test_an_exception_reading_a_limit_is_raised_not_approved; :127 test_an_exception_reading_the_book_is_raised_not_approved; :162 test_a_cooldown_that_is_not_a_collection_is_refused; :255 test_a_history_at_the_page_cap_is_refused
- tests/test_mutation_validation.py:265 test_an_exception_inside_a_gate_read_is_a_refusal; :272 test_an_exception_inside_an_engine_check_is_a_refusal; :299 test_an_exception_inside_a_check_exits_refused_on_the_cli (asserts main()==3)
- tests/test_broker_boundary.py:147 test_a_sideless_closed_order_never_turns_a_refusal_into_a_post (returncode 4, no posts); tests/test_coordinator.py:554 test_store_unreachable_refuses_the_mutation
- `$ pytest (above set) -> 662 passed`

**codex: unmet.** A closed buy marked filled with zero filled shares and no fill timestamp is silently skipped. Changing one of three filled rows this way turned the fourth buy from a refusal into an approval, and the wrapper’s fake transport recorded the POST.

- `risk_engine/weekly.py:64@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:160@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_mutation_validation.py:272@b1e5d47f754d3526e47430eaba501c875322c344`
- $ env -i .venv/bin/python -c 'from tests.test_risk_engine_fail_closed import three_buys, WEDNESDAY, weekly_count, buy, book, validate_order; rows=[dict(row,status="filled") for row in three_buys()]; judge=lambda: validate_order(buy(),book(trades_this_week=weekly_count(rows,WEDNESDAY))); print("complete:",judge().approved,judge().reasons()); rows[2].update(filled_at=None,filled_qty="0"); print("inconsistent filled row:",weekly_count(rows,WEDNESDAY),judge().approved,judge().reasons())' -> complete: False ['max_trades_per_week: would be trade 4 this week, max is 3'] inconsistent filled row: 2 True []
- `tests/test_broker_boundary.py:32@b1e5d47f754d3526e47430eaba501c875322c344`

**tiebreak: unmet.** Exceptions, unavailable data and most malformed rows do lead to refusals, and tests show it. But a closed buy marked status 'filled' with filled_qty 0 and no filled_at is silently left out of the weekly count, so a fourth buy that should be refused is approved (reproduced above). No test covers this contradictory-row case, so the 'never an approval' requirement is not shown.

- risk_engine/weekly.py:64@b1e5d47f754d3526e47430eaba501c875322c344 (`if not row.get("filled_at") and filled == 0: continue`: the closed-order `status` field is never read, so a buy row that contradicts itself is skipped without an error)
- risk_engine/weekly.py:3-5@b1e5d47f754d3526e47430eaba501c875322c344 (the module's own contract, 'A row this cannot read is an error, never skipped ... a lower count turns a refused fourth buy into an approval'; this is a claim, and the command below shows it does not hold)
- scripts/validate_order.py:160@b1e5d47f754d3526e47430eaba501c875322c344 (only ValueError/TypeError from weekly.trades_this_week lead to exit 4; a row that is skipped without an error passes through as a lower count)
- $ env -i .venv/bin/python -c '...three_buys with status="filled"; rows[2].update(filled_at=None,filled_qty="0") ...' -> complete: False ['max_trades_per_week: would be trade 4 this week, max is 3'] / inconsistent filled row: 2 True []
- `$ grep -n status risk_engine/weekly.py -> (no matches)`
- scripts/validate_mutation.py:414-455@b1e5d47f754d3526e47430eaba501c875322c344 and scripts/validate_order.py:118-138@b1e5d47f754d3526e47430eaba501c875322c344 (exceptions and adapter failures are turned into refusal exit codes)
- tests/test_mutation_validation.py:272@b1e5d47f754d3526e47430eaba501c875322c344 (an exception inside an engine check is a refusal); tests/test_risk_engine_fail_closed.py:228@b1e5d47f754d3526e47430eaba501c875322c344 (a sideless row is refused)
- $ .venv/bin/python -m pytest -q tests/test_risk_engine_fail_closed.py tests/test_mutation_validation.py tests/test_broker_boundary.py tests/test_coordinator.py -> 197 passed in 29.70s

## RE7 (A): met

> Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README.

**claude: met.** The rules the engine does not enforce are named, with reasons, in the README itself and in the spec it links to.

- README.md:166-191@b1e5d47f754d3526e47430eaba501c875322c344 ('Where the line is drawn': the table marks rules 5, 10 and 12 as Script, 9 and 11 as Judgement, and rule 2's lower bound as Script, each with a 'Why there' reason)
- `README.md:173 links to docs/STRATEGY-SPEC.md §2.1; docs/STRATEGY-SPEC.md:121-152 '2.3 Known gaps in v1'`
- `risk_engine/engine.py:62-119 UNMECHANISED dict with reasons for each unenforced rule and checklist item`

**codex: met.** The README links directly to the inventory, which identifies script and monitor responsibilities as well as unchecked decisions. It explains why momentum and patience remain model judgments, why the engine cannot verify a catalyst or waiver rationale, and why the v1 proposal has no enforced reward-to-risk target.

- `README.md:173@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/STRATEGY-SPEC.md:106@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/STRATEGY-SPEC.md:112@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:62@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/models.py:389@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_risk_engine.py:428@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_enforcement_table.py:44@b1e5d47f754d3526e47430eaba501c875322c344`

## RE8 (A): met

> The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test).

**claude: met.** The parameters are versioned records. Tests show that a mutation under an unset, malformed or unapproved version (v2 while v1 is pinned) is refused.

- `risk_engine/versions.py:85-202@b1e5d47f754d3526e47430eaba501c875322c344 (StrategyParams V1 and V2; params_for refuses an unknown name)`
- `scripts/strategy_version.py:109-166 (binding against docs/rulebook-pins.json and the rulebook sha256)`
- `scripts/validate_mutation.py:232-233,250 (an unbound runner is refused for every mutation except stop restoration)`
- tests/test_mutation_validation.py:149 test_unbound_runner_cannot_buy[None,'','V1','v2']; :159 test_unbound_runner_cannot_close_or_cancel; :167 test_unreadable_pins_refuse_every_mutation; tests/test_strategy_version.py:59 test_edited_rulebook_without_bump_is_an_error
- `$ uv run --frozen pytest -q tests/test_mutation_validation.py -k unbound -> 6 passed, 41 deselected`

**codex: met.** The gate selects versioned parameters from the approved pin. Tests show that an unknown version fails binding and an unapproved v2 buy is refused. An unbound runner can restore protection after a confirmed cancellation, using the approved version’s parameters.

- `risk_engine/versions.py:149@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/versions.py:168@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/strategy_version.py:102@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/strategy_version.py:155@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:250@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_strategy_version.py:49@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_mutation_validation.py:149@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replace_stop.py:780@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replace_stop.py:830@b1e5d47f754d3526e47430eaba501c875322c344`

## Top gaps (as reported by each grader)

**claude:**
- No criterion is unmet. Closest to the line is RE4: a cancel goes through validate_mutation (identity, held-position and version checks) but is not scored by validate_order itself. Routing cancels of protective stops through an engine function would remove that ambiguity.
- RE3: the v2 table gives enforcement targets for rules that are not yet implemented, such as v2 rule 10 engine rejection and rule 15. Labelling these clearly as not yet enforced would keep the inventory accurate when v2 starts.
- RE6: a broker read that exits is refused only because alpaca.sh runs under set -e (test_a_broker_read_that_exits_is_not_turned_into_a_refusal). An end-to-end test that an adapter exit 4 never POSTs, for every mutation type, would close that gap.

**codex:**
- RE6 — Reject a closed order whose filled status contradicts its fill quantity and timestamp before computing the weekly count. Add a fake-transport regression test that supplies this row and asserts the fourth buy produces no POST.
