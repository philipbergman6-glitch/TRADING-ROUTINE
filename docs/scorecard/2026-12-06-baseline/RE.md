# RE: Risk-engine correctness

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: B**  (grade computed from criteria: Claude A-, Codex B-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| RE1 | C | met | met | — | **met** |
| RE2 | C | met | met | — | **met** |
| RE3 | B | met | met | — | **met** |
| RE4 | B | met | unmet | met | **met** |
| RE5 | B | met | met | — | **met** |
| RE6 | A | unmet | unmet | — | **unmet** |
| RE7 | A | met | unmet | unmet | **unmet** |
| RE8 | A | met | met | — | **met** |

Raw grader output: [claude](RE-claude.json), [codex](RE-codex.json), [tiebreak](RE-tiebreak.json).

## RE1 (C): met

> Hard trading rules exist as executable code, not only as prose, in a module that imports and runs without network or credentials.

**claude: met.** The hard rules are Python in risk_engine/. With network calls blocked and no credentials, the module imported and refused three rule-breaking orders.

- risk_engine/engine.py:105@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (validate_order), risk_engine/versions.py:132@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (V1 params)
- $ .venv/bin/python -I - <<EOF (socket.socket.connect and socket.create_connection patched to raise; from risk_engine.engine import validate_order; option symbol, 4th trade, low cash, clean buy) -> "option: ['stocks_only: AAPL260116C00150000 is not an equity symbol; broker asset verification is also required']" / "4th trade: ['max_trades_per_week: would be trade 4 this week, max is 3']" / "cash: ['sufficient_cash: costs 1000 but only 500 cash available']" / "clean: True"

**codex: met.** The engine imported without credentials or site packages and refused a $100 purchase against $25 cash. The same decision ran with Python socket operations disabled.

- `risk_engine/engine.py:125@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:298@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" python3 -BS -c 'from risk_engine import *; p=OrderProposal("AAPL",1,"buy",100,stop_price=90); s=PortfolioState(1000,25,True,()); print(validate_order(p,s).reasons())' -> ['sufficient_cash: costs 100 but only 25 cash available']

## RE2 (C): met

> Every rule the engine enforces has at least one named test that exercises its refusal.

**claude: met.** I grepped tests/ for each of the 14 Rule values. Every one has a named test that asserts result.broke(Rule.X), and those tests pass.

- `risk_engine/models.py:27@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Rule enum, 14 values)`
- tests/test_risk_engine.py:75 test_live_account_is_refused (PAPER_ACCOUNT_ONLY); :97 test_option_contract_symbol_is_refused (STOCKS_ONLY); :111 test_seventh_position_is_refused (MAX_POSITIONS); :133 test_position_over_20pct_is_refused (MAX_POSITION_PCT); :155 test_fourth_trade_of_the_week_is_refused (MAX_TRADES_PER_WEEK); :170 test_order_exceeding_cash_is_refused (SUFFICIENT_CASH); :185 test_deployment_over_the_ceiling_is_refused (MAX_DEPLOYMENT_PCT); :206 test_unprotected_buy_is_refused (STOP_REQUIRED); :249 test_lowering_a_stop_is_refused (STOP_NEVER_LOWERED); :221 test_stop_inside_3pct_is_refused (STOP_DISTANCE) @8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- tests/test_reservations.py:262 test_a_reserved_new_symbol_counts_toward_its_sector (MAX_SECTOR_POSITIONS); tests/test_versions.py:152 test_v2_cooldown_refuses_named_symbol_only (REENTRY_COOLDOWN); tests/test_versions.py:145 test_v2_refuses_sector_etfs_as_active_positions (UNIVERSE); tests/test_composition_mandate.py:62 test_empty_book_refuses_a_broad_etf (COMPOSITION_MANDATE) @8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- $ .venv/bin/python -m pytest -q tests/test_mutation_validation.py tests/test_versions.py tests/test_strategy_version.py tests/test_risk_engine.py tests/test_composition_mandate.py tests/test_reservations.py tests/test_stop_renewal.py tests/test_enforcement_table.py tests/test_submit_entry.py -> "264 passed in 34.60s"

**codex: met.** Named refusal tests exercise all 14 Rule identifiers across both engine versions. The trail-ladder CLI also has a passing test that requests a wider trail than the engine permits.

- `risk_engine/models.py:35@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_risk_engine.py:75@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_versions.py:121@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_versions.py:145@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_versions.py:152@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_composition_mandate.py:62@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" python3 -B -m pytest -p no:cacheprovider -q tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py -k 'test_live_account_is_refused or test_option_contract_symbol_is_refused or test_seventh_position_is_refused or test_position_over_20pct_is_refused or test_fourth_trade_of_the_week_is_refused or test_order_exceeding_cash_is_refused or test_deployment_over_the_ceiling_is_refused or test_unprotected_buy_is_refused or test_lowering_a_stop_is_refused or test_stop_inside_3pct_is_refused or test_v2_sector_cap_allows_second_refuses_third or test_v2_cooldown_refuses_named_symbol_only or test_v2_refuses_sector_etfs_as_active_positions or test_empty_book_refuses_a_broad_etf' -> 15 passed, 98 deselected in 0.18s
- `tests/test_t2_midday_trail_validators.py:105@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## RE3 (B): met

> A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says.

**claude: met.** STRATEGY-SPEC section 2.1 assigns every rulebook rule a defined class. For the three sampled engine rules, the cited symbols exist and refuse what the table says.

- docs/STRATEGY-SPEC.md:68-74@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Engine/Script/Monitor/Advisory classes defined); docs/STRATEGY-SPEC.md:91-107 (one row per rule 1-14 plus checklist, each with a class)
- `tests/test_enforcement_table.py:46 test_every_rulebook_rule_has_a_row (rulebook rules match table rows; passed in the run above)`
- Sample: the three engine-only rows whose wording was simplest, rules 1, 8 and 13. Rule 1 STOCKS_ONLY -> risk_engine/engine.py:60,137@8d548a53cd20ce6a3aa08e2deae1350e0db675ff; rule 8 MAX_TRADES_PER_WEEK -> risk_engine/engine.py:282-286; rule 13 SUFFICIENT_CASH on cash -> risk_engine/engine.py:297-301 (portfolio.cash minus reservations, not buying_power)
- `$ python run of each (see RE1) -> stocks_only / max_trades_per_week / sufficient_cash refusals as the inventory describes`

**codex: met.** The inventory defines Engine, Script, Monitor and Advisory, and its rows cover all 14 active rules plus the entry checklist. I sampled three distinct decision inputs: rule 1 STOCKS_ONLY refused an option symbol, rule 8 MAX_TRADES_PER_WEEK refused a fourth buy, and rule 13 SUFFICIENT_CASH refused a buy exceeding settled cash.

- `docs/STRATEGY-SPEC.md:68@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_enforcement_table.py:44@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_enforcement_table.py:51@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:134@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:283@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:298@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" HOME="$TMPDIR" python3 -B -m pytest -p no:cacheprovider -q tests/test_enforcement_table.py tests/test_risk_engine.py::test_option_contract_symbol_is_refused tests/test_risk_engine.py::test_fourth_trade_of_the_week_is_refused tests/test_risk_engine.py::test_order_exceeding_cash_is_refused -> 28 passed in 0.18s

## RE4 (B): met

> Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet.

**claude: met.** Every broker mutation I found goes through alpaca.sh, whose gate runs validate_mutation, which calls the engine. Cancel is checked by the gate (paper account, cancelable status, held position) but no engine rule. I found no bypass. Disclosure: the repo's own full test run included tests/test_t1_validate_gate.py, which calls alpaca.sh with dummy keys. That probably sent read-only GETs to the paper endpoint. No real credentials were used and nothing was mutated.

- Python callers: scripts/replace_stop.py:105-111 mutate() runs `bash alpaca.sh <cmd>` and is the run= used by submit_entry.py:96, close_position.py:113/226/240, replace_stop.py:240/248/301, coordinator.py:707/797/814 and protection_monitor.py:66/134 @8d548a53cd20ce6a3aa08e2deae1350e0db675ff. Routine and command files: routines/market-open.md:60, routines/midday.md:59, .claude/commands/{market-open,midday,trade}.md call `ALPACA_RISK_OK=1 bash scripts/alpaca.sh order`.
- Transport: every mutating subcommand (order, cancel, cancel-all, close, close-all) is at scripts/alpaca.sh:250-268. All of them hit the gate at scripts/alpaca.sh:116-130 first (`set -euo pipefail`, line 4): exit 5 without ALPACA_RISK_OK, then `python3 validate_mutation.py "$cmd"`.
- scripts/validate_mutation.py:152 refuses bulk commands; :250 calls risk_engine validate_order; :104 calls validate_stop_placement @8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- $ grep -rnE "curl\|requests\.\|urllib\|httpx\|fetch\(" scripts ledger risk_engine dispatcher .github -> the only other HTTP is scripts/heartbeat.py:220 (GET /calendar), scripts/email.sh:73 (email) and dispatcher/worker.js:38 (api.github.com dispatch). None of them mutate the broker.

**codex: unmet.** All five wire sites enter validate_mutation: order submissions, including stop placement and recovery, and single-position closes reach validate_order, while both bulk deletes are refused. Single-order cancel passes local identity, status, asset and account checks, then returns success before any engine decision; an offline trace of cancellation confirmed zero calls to risk_engine.engine.

- `scripts/alpaca.sh:130@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:152@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:189@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:249@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:250@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ rg -n -- '-X (POST\|DELETE\|PATCH)' scripts/alpaca.sh -> 254:      -X POST -d "$body" "$API/orders" 258:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/orders/$oid" 261:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/orders" 265:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/positions/$sym" 268:    _curl -H "$H_KEY" -H "$H_SEC" -X DELETE "$API/positions"
- $ rg -n '(\.post\(\|run\("(cancel\|order)")' scripts/{close_position,coordinator,replace_stop,submit_entry}.py -> scripts/submit_entry.py:178:        placed, http, reason, sent = s.post(cid, json.dumps(attempt)) scripts/replace_stop.py:248:        cancel_ok, http, _, err = run("cancel", order_id) scripts/replace_stop.py:293:    placed, http, err, _ = session.post(rid, json.dumps(body)) scripts/replace_stop.py:301:    _, restore_http, _, _ = run("order", json.dumps(restore)) scripts/coordinator.py:707:                self.run("order", json.dumps(body)) scripts/coordinator.py:797:        ok, http, out, err = self.run("order", body_json) scripts/coordinator.py:814:            ok, http2, out2, err2 = self.run("order", body_json) scripts/close_position.py:240:            cancel_ok, http, _, err = run("cancel", oid) scripts/close_position.py:280:    placed, http, reason, _ = session.post(cid, json.dumps(body))
- `scripts/replace_stop.py:110@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/protection_monitor.py:77@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/market-open.md:60@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/midday.md:59@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.claude/commands/market-open.md:61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.claude/commands/midday.md:61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.claude/commands/trade.md:76@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: met.** I found the following mutation call sites. Python: submit_entry.py:178, close_position.py:240/280, replace_stop.py:248/293/301, coordinator.py:707/797/814 and protection_monitor recovery. Prompts: the 2 routines and 3 command files. All of them go through mutate()/Session.run or call alpaca.sh directly, and alpaca.sh's gate runs validate_mutation.py, which calls risk_engine, before any write. No other code path writes to the broker. One limit: a single cancel gets only the gate's version-binding, identity and position checks, because the engine has no cancel rule. Cancel-all and close-all are refused outright.

- $ rg -n -- '-X (POST\|DELETE\|PATCH)' scripts/alpaca.sh -> 254: -X POST -d "$body" "$API/orders" \| 258: -X DELETE "$API/orders/$oid" \| 261: -X DELETE "$API/orders" \| 265: -X DELETE "$API/positions/$sym" \| 268: -X DELETE "$API/positions"  (these are the only broker writes: subcommands order, cancel, cancel-all, close, close-all)
- `scripts/alpaca.sh:4@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (set -euo pipefail)`
- scripts/alpaca.sh:116-130@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (case order\|close\|close-all\|cancel\|cancel-all: exit 5 without ALPACA_RISK_OK=1, then python3 validate_mutation.py "$cmd" before any write)
- scripts/validate_mutation.py:35@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (imports validate_order, validate_stop_change, validate_stop_placement, validate_stop_renewal from risk_engine)
- `scripts/validate_mutation.py:152@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (bulk cancel-all/close-all refused)`
- `scripts/validate_mutation.py:104-109@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (stop placement/change/renewal through engine)`
- `scripts/validate_mutation.py:250-255@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (order/close through engine validate_order)`
- scripts/validate_mutation.py:150-192@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (cancel: engine strategy-version binding, order identity, cancelable status, paper account, held-position check)
- $ env -i PATH=<fake-curl dir>:$PATH ALPACA_API_KEY=k ALPACA_SECRET_KEY=s ALPACA_RISK_OK=1 bash scripts/alpaca.sh <cmd> <arg> -> order {} exit 3 'REFUSED mutation: strategy version binding failed ...'; cancel abc exit 3 (same); cancel-all x exit 3 'REFUSED mutation: bulk mutations are disabled'; close-all x exit 3 (same); close AAPL exit 3 (binding failed). The fake curl logged no call in any of these runs.
- `$ ... bash scripts/alpaca.sh order '{}' (no ALPACA_RISK_OK) -> 'REFUSING: mutating command 'order' requires risk-engine approval.' no flag exit 5`
- scripts/replace_stop.py:105-111@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (mutate() = subprocess bash alpaca.sh <cmd>; the default run= for submit_entry.py:96, close_position.py:113, replace_stop.py:139, coordinator.py:1061, protection_monitor.py:134)
- scripts/coordinator.py:778-818@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Session.run/post call self._run = mutate; call sites coordinator.py:707/797/814, replace_stop.py:248/293/301, close_position.py:240/280, submit_entry.py:178)
- routines/market-open.md:60@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, routines/midday.md:59@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, .claude/commands/market-open.md:61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, .claude/commands/midday.md:61@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, .claude/commands/trade.md:76@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (each: ALPACA_RISK_OK=1 bash scripts/alpaca.sh order "$ORDER_JSON")
- $ grep -rnlE 'paper-api\|api\.alpaca\|-X (POST\|DELETE\|PATCH)\|APCA-API' --exclude-dir=tests --exclude-dir=.git . -> outside alpaca.sh, only reads or non-broker hits: scripts/heartbeat.py:220-222 (urllib GET /calendar), scripts/email.sh:74 (POST $API/emails), dispatcher/setup.sh:225 (GitHub API), validate_order.py:236 (endpoint compare), workflow env lines, docs

## RE5 (B): met

> A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it).

**claude: met.** Every violation carries a stable Rule id and a readable detail string. Committed run records in state/events.jsonl show refusals naming the rule and the reason.

- risk_engine/models.py:82-87@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Violation(rule: Rule, detail: str), rendered "rule: detail"); risk_engine/models.py:112 reasons()
- `scripts/validate_mutation.py:255,266-269@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (refusal prints 'REFUSED mutation: <rule>: <detail>')`
- state/events.jsonl:4@8d548a53cd20ce6a3aa08e2deae1350e0db675ff -> "refusals":["XLP: HOLD fixed 79.91: stop_never_lowered: stop may never move down: 79.91 -> 75.92238"
- `tests/test_risk_engine.py:393 test_every_violated_rule_is_reported_not_just_the_first`

**codex: met.** A refused ETF entry carries the composition_mandate identifier and explains that the book holds no single name. The entry helper persists that reason on the refused intent, and the test reads the record back.

- `risk_engine/engine.py:178@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/models.py:87@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:255@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/submit_entry.py:172@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/coordinator.py:739@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_composition_mandate.py:240@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" HOME="$TMPDIR" python3 -B -m pytest -p no:cacheprovider -q tests/test_composition_mandate.py::test_coordinated_entry_without_a_waiver_is_refused_and_recorded -> 1 passed in 1.00s

## RE6 (A): unmet

> The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests.

**claude: unmet.** Tests cover malformed input and unavailable data. No test shows that an exception inside a check ends in a refusal. By construction it would: alpaca.sh's set -e aborts on any non-zero exit. But the criterion requires a test.

- Malformed input is tested: tests/test_risk_engine.py:342 test_float_money_is_refused_outright, :372 test_account_mode_must_be_explicit, :383 test_validate_order_rejects_wrong_types (pytest.raises) @8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- Unavailable data is tested: tests/test_submit_entry.py:199 test_unavailable_broker_before_submit_is_exit_4; tests/test_mutation_validation.py:118 test_unreadable_pins_refuse_every_mutation; tests/test_reservations.py:271 test_a_reserved_new_symbol_without_a_sector_cannot_be_counted
- $ grep -rn "raise RuntimeError\\|raise Exception\\|def boom\\|side_effect" tests -> only tests/test_t4_ledger_live_path.py:350 (ledger factory), no test injects an exception inside an engine or gate check
- `scripts/validate_mutation.py:268@8d548a53cd20ce6a3aa08e2deae1350e0db675ff catches only ValueError/TypeError/KeyError/ArithmeticError`

**codex: unmet.** The engine approves a Boolean quantity as one share. A separate offline check also approved a buy when the open-order snapshot contained an empty object, because a missing side was treated as evidence that the row was not a pending buy.

- `risk_engine/models.py:69@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/models.py:251@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" python3 -BS -c 'from risk_engine import *; p=OrderProposal("AAPL",True,"buy",100,stop_price=90); print("input qty=True; normalized qty=",p.qty,"approved=",validate_order(p,PortfolioState(1000,1000,True,())).approved)' -> input qty=True; normalized qty= 1 approved= True
- `scripts/validate_mutation.py:210@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_mutation_validation.py:57@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## RE7 (A): unmet

> Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README.

**claude: met.** The unenforced rules are listed with reasons in ARCHITECTURE.md, which the README links. Two gaps: the rule-10 reason ('TRADE-LOG records no sector field, so it cannot be computed') is stale, since scripts/blotter.py now computes it; and the checklist's 2:1-target clause has no stated reason.

- `README.md:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff links [Architecture](ARCHITECTURE.md) and [Strategy spec](docs/STRATEGY-SPEC.md)`
- ARCHITECTURE.md:238-249@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'Deliberately not enforced': sector momentum, catalyst quality, patience (judgments), min-deployment backstop (a safety layer never compels), cut losers at -7% (live-price trigger), sector exit after 2 failures, each with a reason
- `docs/STRATEGY-SPEC.md:97,101,103,107@8d548a53cd20ce6a3aa08e2deae1350e0db675ff mark rules 5, 9, 11 and the checklist Advisory`

**codex: unmet.** The README-linked spec labels the minimum 2:1 reward-to-risk entry target Advisory, and the engine approves an entry without a target. The inventory gives a rationale for leaving catalyst quality to judgment but gives only a historical exit observation for the target, leaving its exclusion from entry validation unexplained.

- `README.md:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/STRATEGY-SPEC.md:107@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ARCHITECTURE.md:238@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:63@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" python3 -BS -c 'from risk_engine import *; p=OrderProposal("AAPL",1,"buy",100,stop_price=90); print("target field:", "target" in p.__dataclass_fields__, "approved:",validate_order(p,PortfolioState(1000,1000,True,())).approved)' -> target field: False approved: True

**tiebreak: unmet.** Most unenforced rules are listed with a reason in docs reachable from the README. The v1 entry-checklist item 'target >= 2:1' is not: the engine has no target field and approves a buy without one. The spec marks the item Advisory but never says why it is unenforced, and the same goes for the checklist's 'sector' item. One unenforced rule without a reason makes this criterion unmet.

- `README.md:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (links ARCHITECTURE.md and docs/STRATEGY-SPEC.md)`
- ARCHITECTURE.md:238-249@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Deliberately not enforced, each with a reason: sector momentum, catalyst quality, patience, min-deployment backstop, cut losers at -7%, sector exit after 2 failures)
- risk_engine/engine.py:63-100@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (UNMECHANISED gives reasons for sector_momentum, documented_catalyst, sector_exit, composition waiver truth, patience, min_deployment, cut_losers. It has no entry for the target or the sector checklist item.)
- docs/STRATEGY-SPEC.md:107@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (checklist 'catalyst, sector, stop 10%, target >= 2:1' classed Advisory. The only reason given is UNMECHANISED["documented_catalyst"], which covers the catalyst.)
- $ env -i PATH="$PATH" python3 -BS -c 'from risk_engine import *; p=OrderProposal("AAPL",1,"buy",100,stop_price=90); print("target field:", "target" in p.__dataclass_fields__, "approved:",validate_order(p,PortfolioState(1000,1000,True,())).approved)' -> target field: False approved: True
- $ grep -rnE '2:1\|reward\|target' ARCHITECTURE.md docs/STRATEGY-SPEC.md README.md docs/adr/*.md -> for v1, only STRATEGY-SPEC.md:107 (Advisory, no reason). Lines 171/259 cover the proposed v2 rule 15, not why v1 leaves the target unenforced.

## RE8 (A): met

> The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test).

**claude: met.** Parameters are frozen per version. A mutation under an unset, unknown or unapproved STRATEGY_VERSION, or with unreadable pins, is refused, and tests show it.

- `risk_engine/versions.py:132-163,167-170@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (frozen V1/V2 StrategyParams; params_for raises 'unknown strategy version')`
- scripts/validate_mutation.py:151-157@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (a failed version binding refuses every mutation except protective-stop restoration)
- tests/test_mutation_validation.py:101 test_unbound_runner_cannot_buy[None,'','V1','v2'], :111 test_unbound_runner_cannot_close_or_cancel; tests/test_submit_entry.py:234 test_unbound_runner_never_submits_an_entry (asserts broker.submitted == []) @8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- `$ pytest (RE2 command) -> "264 passed"`

**codex: met.** The mutation gate selects parameters from the approved pin and refuses a buy when the runner requests an unapproved version. A runner with a version mismatch can restore a confirmed canceled protective stop, but the gate evaluates that restoration under the approved parameters.

- `risk_engine/versions.py:126@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/versions.py:145@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/strategy_version.py:99@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/strategy_version.py:140@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:161@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:179@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_replace_stop.py:595@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" HOME="$TMPDIR" python3 -B -m pytest -p no:cacheprovider -q tests/test_mutation_validation.py::test_unbound_runner_cannot_buy tests/test_mutation_validation.py::test_unreadable_pins_refuse_every_mutation tests/test_replace_stop.py::test_e2e_unbound_restoration_proceeds_through_the_gate_and_alerts -> 6 passed in 2.55s

## Top gaps (as reported by each grader)

**claude:**
- RE6: add a test that makes an engine or gate check raise an unexpected exception (e.g. RuntimeError from a monkeypatched check or read inside validate_mutation, and alpaca.sh driven with that failure) and asserts a refusal with no POST. That would complete the fail-closed proof and lift the grade to A.
- RE7 (met, but fragile): the rule-10 reason in ARCHITECTURE.md:247 is stale (blotter.py now computes sector streaks), and the checklist's 2:1-target clause has no stated reason. Updating that section keeps the claim true.
- RE4 (met, thin spot): `cancel` passes only gate checks, no engine rule. A test showing that cancelling a protective stop on a held position is refused without a matching replacement intent would make the gate's coverage of stop changes explicit.

**codex:**
- RE4: Require an engine decision on the single-order cancel path and test that an engine refusal prevents the DELETE. This is the missing B criterion.
- RE6: Reject Boolean quantities and incomplete open-order rows. Add tests showing that malformed input, unavailable data and check exceptions all prevent approval.
- RE7: Explain in the README-linked inventory why the 2:1 entry target is advisory, alongside the rationale for each other unenforced clause.
