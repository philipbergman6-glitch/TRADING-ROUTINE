# RE: Risk-engine correctness

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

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

**claude: met.** The hard rules are code in risk_engine/. The module imports from the stdlib only, and it imports and refuses an order with networking disabled and an empty environment.

- $ git rev-parse 31a76b79c6cc463cde1a710b2a61447d0b28ff03^{tree} HEAD^{tree} -> 09494c85fb104fae2c9fb33bd1715a1ddb0e6d98 (both), so the clone's working tree is the graded tree
- risk_engine/engine.py:124@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (validate_order), risk_engine/versions.py:149@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (V1 params)
- $ env -i PATH=/usr/bin:/bin .venv/bin/python -c '<socket.connect and create_connection patched to raise>; from risk_engine import validate_order,...; validate_order(OrderProposal("AAPL",300,"buy",100,stop_price=90), PortfolioState(equity="100000",cash="100000",is_paper=True,reservations=()))' -> False ['max_position_pct: AAPL would be 30.00% of equity, max is 20%']

**codex: met.** The engine imported with only PATH in the environment and refused a buy that exceeded cash while socket operations were blocked. The prepared checkout and requested SHA resolve to the same tree.

- `risk_engine/engine.py:324@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" python3 -S -c 'import sys; sys.addaudithook(lambda event, args: sys.exit("network attempted") if event.startswith("socket.") else None); from risk_engine import OrderProposal,PortfolioState,validate_order; print(validate_order(OrderProposal("AAPL",1,"buy",100,stop_price=90),PortfolioState(100000,50,True,())).reasons())' -> ['sufficient_cash: costs 100 but only 50 cash available']
- $ git rev-parse '31a76b79c6cc463cde1a710b2a61447d0b28ff03^{tree}' 'HEAD^{tree}' -> 09494c85fb104fae2c9fb33bd1715a1ddb0e6d98 09494c85fb104fae2c9fb33bd1715a1ddb0e6d98

## RE2 (C): met

> Every rule the engine enforces has at least one named test that exercises its refusal.

**claude: met.** I checked all 14 values of the Rule enum (risk_engine/models.py:29-50). Each has at least one named test that asserts a refusal under it, and those tests pass.

- tests/test_risk_engine.py:73@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_live_account_is_refused (PAPER_ACCOUNT_ONLY); :95 test_option_contract_symbol_is_refused (STOCKS_ONLY); :109 test_seventh_position_is_refused (MAX_POSITIONS); :129 test_position_over_20pct_is_refused (MAX_POSITION_PCT); :149 test_fourth_trade_of_the_week_is_refused (MAX_TRADES_PER_WEEK); :162 test_order_exceeding_cash_is_refused (SUFFICIENT_CASH); :177 test_deployment_over_the_ceiling_is_refused (MAX_DEPLOYMENT_PCT); :198 test_unprotected_buy_is_refused (STOP_REQUIRED); :241 test_lowering_a_stop_is_refused (STOP_NEVER_LOWERED); :213 test_stop_inside_3pct_is_refused (STOP_DISTANCE)
- `tests/test_versions.py:157,179,185@31a76b79c6cc463cde1a710b2a61447d0b28ff03 assert result.broke(Rule.MAX_SECTOR_POSITIONS / UNIVERSE / REENTRY_COOLDOWN)`
- `tests/test_composition_mandate.py:61@31a76b79c6cc463cde1a710b2a61447d0b28ff03 assert result.broke(Rule.COMPOSITION_MANDATE)`
- $ uv run --frozen pytest -q tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py tests/test_risk_engine_fail_closed.py tests/test_risk_engine_inputs.py tests/test_mutation_validation.py tests/test_strategy_version.py tests/test_broker_boundary.py tests/test_enforcement_table.py tests/test_coordinated_helpers.py -> 427 passed in 32.73s

**codex: met.** Named refusal tests cover all 14 Rule values, including both position limits, both stop constraints, missing protection, composition, sector concentration, universe and cooldown. A separate test exercises refusal of a trail wider than the gain ladder permits.

- `risk_engine/models.py:37@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_risk_engine.py:73@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_versions.py:151@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_versions.py:176@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_versions.py:183@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_composition_mandate.py:65@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py::test_empty_book_refuses_a_broad_etf tests/test_t2_midday_trail_validators.py::test_cli_refuses_trail_wider_than_ladder -> 86 passed in 0.81s

## RE3 (B): met

> A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says.

**claude: met.** The inventory covers every rulebook rule and defines its classes. All three sampled engine-enforced symbols exist and do what the inventory says.

- `docs/STRATEGY-SPEC.md:68-80@31a76b79c6cc463cde1a710b2a61447d0b28ff03 defines the classes Engine, Script, Monitor, Judgement and Advisory`
- docs/STRATEGY-SPEC.md:98-112@31a76b79c6cc463cde1a710b2a61447d0b28ff03 has one row for each of rules 1-14 (matching memory/TRADING-STRATEGY.md:24-75) plus the checklist
- Sample (rules the inventory classes as Engine only; I picked the three plain numeric limits): rule 3 -> risk_engine/engine.py:245-273@31a76b79c6cc463cde1a710b2a61447d0b28ff03 MAX_POSITIONS (open_count > params.max_positions, V1=6) and MAX_POSITION_PCT (resulting value > 20% of equity); rule 8 -> engine.py:304-316 MAX_TRADES_PER_WEEK (trade_number > 3); rule 13 -> engine.py:318-330 SUFFICIENT_CASH (notional > cash minus reservations, using cash, not buying_power)
- tests/test_enforcement_table.py:44,52@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_every_rulebook_rule_has_a_row, test_each_row_names_a_class_and_an_enforcing_file (inside the 427 passed)

**codex: met.** The inventory defines five classes and covers all 14 active rulebook rules plus the entry checklist. I chose three distinct inputs to verify: rule 1 rejects an option symbol with STOCKS_ONLY, rule 8 rejects a fourth weekly trade with MAX_TRADES_PER_WEEK, and rule 13 rejects a buy exceeding cash with SUFFICIENT_CASH.

- `docs/STRATEGY-SPEC.md:68@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_enforcement_table.py:44@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_enforcement_table.py:51@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:159@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:309@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:324@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_risk_engine.py::test_option_contract_symbol_is_refused tests/test_risk_engine.py::test_fourth_trade_of_the_week_is_refused tests/test_risk_engine.py::test_order_exceeding_cash_is_refused -> 3 passed in 0.12s

## RE4 (B): met

> Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet.

**claude: met.** Every mutation call site goes through alpaca.sh's validate_mutation gate, which calls the engine. I found no bypass. Caveat: a single-order cancel is checked by gate logic (identity, status, paper account, held position) and does not call validate_order.

- $ git grep -n -E '-X ?(POST\|DELETE\|PATCH\|PUT)\|requests\.\|urlopen\|http\.client' (code outside docs and tests) -> the broker mutations are only scripts/alpaca.sh:259 (POST /orders), :263 (DELETE /orders/{id}), :266 (DELETE /orders), :270 (DELETE /positions/{sym}), :273 (DELETE /positions). Other hits: heartbeat.py:254 GET /calendar, email.sh:74 email API, dispatcher/setup.sh:225 and worker.js GitHub API; none of these mutate the broker
- scripts/alpaca.sh:115-134@31a76b79c6cc463cde1a710b2a61447d0b28ff03: order\|close\|close-all\|cancel\|cancel-all exit 5 without ALPACA_RISK_OK=1, then run `python3 validate_mutation.py "$cmd" "$1"` under set -euo pipefail, before any HTTP
- scripts/validate_mutation.py:224@31a76b79c6cc463cde1a710b2a61447d0b28ff03 refuses bulk mutations (cancel-all, close-all); :377 calls risk_engine validate_order for order and close; cancel is checked by the gate at :245-288
- Python callers reach the broker only through alpaca.sh: scripts/replace_stop.py:110-118 mutate() (used by submit_entry.py:121, close_position.py:141, coordinator.py:893/990/1013, protection_monitor.py:160); routines/market-open.md:54, routines/midday.md:53, .claude/commands/trade.md:76 call `alpaca.sh order`
- tests/test_broker_boundary.py:119,137,155@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_changed_quantity_never_reaches_post, test_a_fourth_buy_in_a_week_never_reaches_post, test_naked_buy_never_reaches_post

**codex: met.** All five HTTP write sites pass through validate_mutation: order submission and single-position close call validate_order, protective orders also check the stop floor, single-order cancel checks broker identity, status and holdings, and both bulk commands are refused. Entry, exit, stop replacement, restoration and coordinator retries all use this wrapper.

- $ rg -n -- '-X (POST\|DELETE\|PATCH)' scripts/alpaca.sh -> 259:      -X POST -d "$body" "$API/orders" 263:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/orders/$oid" 266:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/orders" 270:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/positions/$sym" 273:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/positions"
- `scripts/alpaca.sh:130@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replace_stop.py:116@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:224@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:245@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:285@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:376@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:377@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ rg -n -e 'run\("(order\|cancel)"' -e '\.post\((cid\|rid),' scripts/{submit_entry,close_position,replace_stop,coordinator}.py -> scripts/replace_stop.py:345:        cancel_ok, http, _, err = run("cancel", order_id) scripts/replace_stop.py:405:    placed, http, err, _ = session.post(rid, json.dumps(body)) scripts/replace_stop.py:420:    _, restore_http, _, _ = run("order", json.dumps(restore)) scripts/submit_entry.py:265:        placed, http, reason, sent = s.post(cid, json.dumps(attempt)) scripts/close_position.py:354:            cancel_ok, http, _, err = run("cancel", oid) scripts/close_position.py:413:    placed, http, reason, _ = session.post(cid, json.dumps(body)) scripts/coordinator.py:893:                self.run("order", json.dumps(body)) scripts/coordinator.py:990:        ok, http, out, err = self.run("order", body_json) scripts/coordinator.py:1013:            ok, http2, out2, err2 = self.run("order", body_json)
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_broker_boundary.py::test_changed_quantity_never_reaches_post tests/test_replace_stop.py::test_e2e_tighten_replaces_through_real_wrapper tests/test_mutation_validation.py::test_bulk_actions_fail_before_broker_reads -> 4 passed in 6.12s

## RE5 (B): met

> A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it).

**claude: met.** A refusal names its rule and gives a readable reason. Code, tests and a committed run record show this.

- `risk_engine/models.py:97-103,128-129@31a76b79c6cc463cde1a710b2a61447d0b28ff03 Violation(rule: Rule, detail: str); reasons() -> 'rule: detail'`
- scripts/validate_mutation.py:384,452-463@31a76b79c6cc463cde1a710b2a61447d0b28ff03 refusal raised with the reasons and recorded via record_refusal(reason=..., strategy_version=...)
- tests/test_risk_engine.py:385-395@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_every_violated_rule_is_reported_not_just_the_first; tests/test_mutation_validation.py:282 asserts record['reason'] == str(refused.value)
- $ grep -n refus state/events.jsonl -> line 4: "outcome":"refused",..."refusals":["XLP: HOLD fixed 79.91: stop_never_lowered: stop may never move down: 79.91 -> 75.92238"]

**codex: met.** A refusal record stores both the rule identifiers and the readable reason. Tests read back stop_distance and max_positions records and replay the saved inputs to recover the original reason.

- `risk_engine/models.py:103@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:291@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/refusal_inputs.py:192@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_refusal_inputs.py:99@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_refusal_inputs.py:109@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_refusal_inputs.py:267@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## RE6 (A): unmet

> The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests.

**claude: met.** Tests show that malformed input, unavailable state and exceptions inside checks all end in a refusal or a non-zero exit before the POST, never an approval.

- tests/test_risk_engine_fail_closed.py:115,121@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_an_exception_reading_a_limit_is_raised_not_approved, test_an_exception_reading_the_book_is_raised_not_approved
- tests/test_mutation_validation.py:253,259,286@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_an_exception_inside_a_gate_read_is_a_refusal, test_an_exception_inside_an_engine_check_is_a_refusal, test_an_exception_inside_a_check_exits_refused_on_the_cli (main() == 3)
- `scripts/validate_mutation.py:422-444@31a76b79c6cc463cde1a710b2a61447d0b28ff03 checked_mutation turns any exception into CheckFailed (a ValueError refusal)`
- tests/test_coordinated_helpers.py:317 test_validate_order_refuses_buys_when_the_store_is_unreachable; tests/test_risk_engine_inputs.py:51 test_money_that_is_not_a_finite_decimal_is_not_accepted; tests/test_risk_engine_fail_closed.py:179-249 malformed positions, reservations and order history are refused; tests/test_broker_boundary.py:146 test_a_sideless_closed_order_never_turns_a_refusal_into_a_post
- `$ uv run --frozen pytest -q <RE test files above> -> 427 passed`

**codex: unmet.** A 180-share long position worth $18,000 correctly triggers the 20% position cap on a $3,000 top-up in a $100,000 account. Changing only its reported market value to −$18,000 turns the refusal into approval because Position accepts the inconsistent sign and the sizing check subtracts it from exposure.

- `scripts/validate_order.py:194@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/models.py:144@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:262@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" python3 -S -c 'from risk_engine import OrderProposal, PortfolioState, Position, validate_order; p=OrderProposal("AAPL",30,"buy",100,stop_price=90); print([(mv,validate_order(p,PortfolioState(100000,82000,True,(),(Position("AAPL",180,mv),))).approved) for mv in (18000,-18000)])' -> [(18000, False), (-18000, True)]

**tiebreak: unmet.** Checked out the graded SHA first; the clone's HEAD had been 13fcbd0. Much of the fail-closed behaviour is real and tested: exceptions inside checks propagate or become refusals, the wrong types, non-finite money and bools are refused, sideless order history is refused, and an unreachable store refuses buys. But the criterion says malformed input must never yield an approval, and I reproduced a counterexample. A Position with qty=180 and market_value=-18000 has a sign that does not match its quantity. The engine accepts it, and it turns a max_position_pct refusal into an approval. The production gate passes broker values through unchecked, and no test covers this input. One malformed input that leads to an approval is enough to make this criterion unmet.

- $ env -i PATH="$PATH" python3 -S -c 'from risk_engine import OrderProposal, PortfolioState, Position, validate_order; p=OrderProposal("AAPL",30,"buy",100,stop_price=90); print([(mv,validate_order(p,PortfolioState(100000,82000,True,(),(Position("AAPL",180,mv),))).approved) for mv in (18000,-18000)])' -> [(18000, False), (-18000, True)]  (well-formed book refused with 'max_position_pct: AAPL would be 21.00% of equity, max is 20%'; a long position with a negative market value is accepted and the same order is approved)
- risk_engine/models.py:144@31a76b79c6cc463cde1a710b2a61447d0b28ff03 Position.__post_init__ runs market_value through to_money only; risk_engine/models.py:58-81@31a76b79c6cc463cde1a710b2a61447d0b28ff03 to_money rejects float/bool/non-finite values but has no sign check, and nothing ties the sign of market_value to the sign of qty
- risk_engine/engine.py:262-266@31a76b79c6cc463cde1a710b2a61447d0b28ff03 resulting_value adds existing.market_value, so a negative value reduces position_pct to below max_position_pct
- scripts/validate_order.py:194-198@31a76b79c6cc463cde1a710b2a61447d0b28ff03 the broker's market_value goes straight into Position(market_value=str(p["market_value"])) with no sign check, so the production gate can reach this path
- `$ grep -rn "market_value" tests/ \| grep "\-[0-9]" -> (no output): no test feeds a negative or sign-inconsistent market_value`
- $ uv run --frozen pytest -q tests/test_risk_engine_fail_closed.py tests/test_mutation_validation.py tests/test_coordinated_helpers.py tests/test_risk_engine_inputs.py tests/test_broker_boundary.py -> 252 passed in 21.62s (the cited fail-closed tests exist and pass, e.g. tests/test_risk_engine_fail_closed.py:115,121@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and 179-249 for non-collection positions, reservations and order history)

## RE7 (A): met

> Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README.

**claude: met.** The rules the engine does not enforce are listed explicitly with reasons, in a doc the README links to directly.

- README.md:159-170@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'Where the line is drawn': a rule-by-rule table of what is enforced where and why, linking docs/STRATEGY-SPEC.md §2.1
- docs/STRATEGY-SPEC.md:107-112@31a76b79c6cc463cde1a710b2a61447d0b28ff03 rules 9 and 11 (Judgement), 5, 10 and 12 (Script, not engine) and the checklist catalyst/target (Advisory), each with its reason
- risk_engine/engine.py:64-121@31a76b79c6cc463cde1a710b2a61447d0b28ff03 UNMECHANISED gives the reason for each rule the engine does not enforce; tests/test_risk_engine.py:398 test_unmechanised_rules_are_documented_not_dropped

**codex: met.** The README links directly to the active rule inventory, which explains why momentum and patience remain model judgments and identifies the advisory checklist and record-keeping clauses. Loss cuts, sector bans and the deployment backstop have separate executable computations matching their classifications.

- `README.md:166@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/STRATEGY-SPEC.md:106@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/STRATEGY-SPEC.md:112@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:64@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/loss_cuts.py:66@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/blotter.py:303@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/deployment_status.py:88@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_enforcement_table.py tests/test_risk_engine.py::test_unmechanised_rules_are_documented_not_dropped tests/test_risk_engine.py::test_every_checklist_item_is_enforced_or_has_a_reason -> 35 passed in 0.53s

## RE8 (A): met

> The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test).

**claude: met.** Parameters are versioned records bound to a pinned rulebook hash. Tests show mutations refused under unset, unknown or unapproved versions.

- `risk_engine/versions.py:85-202@31a76b79c6cc463cde1a710b2a61447d0b28ff03 frozen StrategyParams V1 and V2; params_for raises on an unknown version`
- docs/rulebook-pins.json@31a76b79c6cc463cde1a710b2a61447d0b28ff03 "active": "v1.3" with a sha256 pin; $ shasum -a 256 memory/TRADING-STRATEGY.md -> 025e0702cb412f7066a806ac5175157d38e6129e3b66efa1d5d57a65e680b39c (matches the v1.3 pin)
- scripts/validate_mutation.py:219-226,243@31a76b79c6cc463cde1a710b2a61447d0b28ff03 the mutation is refused when binding.error is set (except protective-stop restoration)
- tests/test_mutation_validation.py:139-163@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_unbound_runner_cannot_buy[None,'','V1','v2'], test_unbound_runner_cannot_close_or_cancel, test_unreadable_pins_refuse_every_mutation; tests/test_strategy_version.py:52 covers 'v9' MISMATCH and :59 an edited rulebook without a version bump; tests/test_submit_entry.py:330, tests/test_close_position.py:460, tests/test_replace_stop.py:783

**codex: met.** The gate selects parameters from the approved version pin. An unknown pinned engine or an entry requested under an unapproved version is refused; the protective-stop recovery exception still applies the approved version’s rules.

- `risk_engine/versions.py:149@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/versions.py:168@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/strategy_version.py:102@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/strategy_version.py:155@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:243@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" python3 -m pytest -q tests/test_replace_stop.py::test_unbound_gate_still_applies_the_approved_versions_rules tests/test_strategy_version.py::test_pins_that_cannot_name_an_approved_version_raise tests/test_mutation_validation.py::test_unbound_runner_cannot_buy -> 12 passed in 0.17s

## Top gaps (as reported by each grader)

**claude:**
- RE4 (still met): a single-order cancel goes through the validate_mutation gate but not through the engine's validate_order. Having the engine judge cancelling a protective stop on a held position would close that seam.
- RE6 (still met): the engine itself signals bad input by raising, not by returning a refusal. Fail-closed depends on the gate turning exceptions into refusals. An engine-level wrapper that returns a refusal result would make this hold without relying on the gate.
- RE2 (still met): refusal tests cover the 14 engine Rule values. The gate-only checks in validate_mutation.py (quote age, asset class, GTC, pending buy) have refusal tests spread across files instead of one named test per check.

**codex:**
- RE6: Reject a long position with negative market value when constructing the portfolio snapshot, before its value enters position sizing or deployment arithmetic. Add a regression test showing that a sign error cannot turn an over-cap refusal into approval.
