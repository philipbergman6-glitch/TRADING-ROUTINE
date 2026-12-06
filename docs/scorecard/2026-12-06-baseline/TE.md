# TE: Testing

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: B-**  (grade computed from criteria: Claude B-, Codex B-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| TE1 | C | met | met | — | **met** |
| TE2 | C | met | met | — | **met** |
| TE3 | B | met | met | — | **met** |
| TE4 | B | met | met | — | **met** |
| TE5 | B | unmet | unmet | — | **unmet** |
| TE6 | A | unmet | unmet | — | **unmet** |
| TE7 | A | met | met | — | **met** |
| TE8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](TE-claude.json), [codex](TE-codex.json).

## TE1 (C): met

> The suite runs from a clean clone with one documented command, without credentials, and passes.

**claude: met.** Fresh venv, the one documented command, and no credentials: I removed the only credential-like variable in the environment with env -u. The suite passes.

- `README.md:112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (documented command: .venv/bin/python -m pytest -q -m 'not integration')`
- $ python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && env -u ALPHAVANTAGE_API_KEY .venv/bin/python -m pytest -q -m 'not integration' -rs -> 'SKIPPED [1] tests/test_ledger.py:25: psycopg not installed' / '1026 passed, 1 skipped, 1 deselected in 187.66s'

**codex: met.** After installing the locked dependencies in the clean checkout, the documented offline command passed without credentials.

- `README.md:112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PWD/.venv/bin:$PATH" HOME="$HOME" TMPDIR=/private/tmp LC_ALL=C .venv/bin/python -m pytest -q -m 'not integration' → 1026 passed, 21 deselected in 176.65s (0:02:56)

## TE2 (C): met

> Line coverage of the risk-engine package is at least 70% (coverage command output).

**claude: met.** Line coverage of the risk_engine package is 93.5%, above the 70% bar.

- `$ pytest -q -m 'not integration' --cov=risk_engine --cov-branch --cov-report=json -> risk_engine covered_lines 1054 / num_statements 1127 = 93.5%`

**codex: met.** The tests covered 1,054 of 1,127 executable lines across all ten risk_engine modules, exceeding 70%.

- $ .venv/bin/coverage json --include='*/risk_engine/*' -o /private/tmp/te-8d548a5.p6JamD/risk.json → Wrote JSON report to /private/tmp/te-8d548a5.p6JamD/risk.json
- $ jq -c '[.totals.percent_statements_covered, .totals.percent_branches_covered]' /private/tmp/te-8d548a5.p6JamD/risk.json → [93.5226264418811,83.91304347826087]

## TE3 (B): met

> Mutation sample: the grader inverts or removes 3 engine checks of its choice, one at a time, and the suite fails each time (command output for each).

**claude: met.** How I chose: three checks of different kinds, namely max position size, sufficient cash, and the rule that a stop never moves down. I removed each one separately and the suite failed each time. engine.py was restored after each mutant.

- M1: risk_engine/engine.py:245@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'if not fallback and position_pct > params.max_position_pct:' -> 'if False:'; $ pytest -q -m 'not integration' -x -> 'FAILED tests/test_broker_boundary.py::test_changed_quantity_never_reaches_post' '1 failed, 72 passed'
- M2: risk_engine/engine.py:298@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'if notional > available:' -> 'if False:'; -> 'FAILED tests/test_coordinated_helpers.py::test_a_pending_entry_reservation_refuses_a_buy_broker_state_alone_would_allow' '1 failed, 214 passed'
- M3: risk_engine/engine.py:464@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'if proposed < current:' -> 'if False:'; -> 'FAILED tests/test_audit_regressions.py::test_tightening_must_not_lower_actual_resting_stop' '1 failed, 44 passed'

**codex: met.** I chose one account check, one sell check, and one buy check. Each inversion independently failed the suite in a disposable checkout, and I restored the original check before applying the next.

- risk_engine/engine.py:125@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — inverted the paper-account check. $ python -B -m pytest -q --tb=no tests/test_risk_engine.py::test_live_account_is_refused → FAILED tests/test_risk_engine.py::test_live_account_is_refused - assert not V...
- risk_engine/engine.py:198@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — changed the sell-quantity comparison from > to <=. $ python -B -m pytest -q --tb=no tests/test_risk_engine.py::test_selling_more_than_held_is_refused → FAILED tests/test_risk_engine.py::test_selling_more_than_held_is_refused - As...
- risk_engine/engine.py:298@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — changed the available-cash comparison from > to <=. $ python -B -m pytest -q --tb=no tests/test_risk_engine.py::test_order_exceeding_cash_is_refused → FAILED tests/test_risk_engine.py::test_order_exceeding_cash_is_refused - asse...

## TE4 (B): met

> Production failures became tests: at least 3 commits whose message describes a live failure each add or change a test that reproduces it.

**claude: met.** Three commits whose messages describe live production failures each add or change a test that reproduces the failure.

- commit da3cb05: 'The 2026-10-15 EOD snapshot bolded its Day P&L value, which the PORTFOLIO regex rejected ... the 2026-10-16 pre-market STOPPED' -> adds tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values, which uses the real snapshot text
- commit 621c92a: 'The 2026-11-27 early close ... was shifted to 11-26, which SIP cannot price, so daily-summary stopped 11-30..12-06' -> changes tests/test_accounting.py and tests/test_reconcile_equity.py
- commit 6eb8de1: 'The production RESEND_API_KEY can only send, so every status read answered 401 restricted_api_key and every alert ended in exit 5' -> adds tests/test_email_sh.py::test_send_only_key_is_sent_unverified_not_a_failure

**codex: met.** The first two regression tests reproduced the reported failures against their respective parent commits. On the third incident’s recorded input, the parent heartbeat counted zero checks and the fixed revision counted the 21:38:36 UTC check.

- 621c92a76600bd86b2241cfea6254d847b983dbb — “day) was shifted to 11-26, which SIP cannot price, so daily-summary stopped”. The added test feeds the early-close timestamp to session_equity and asserts November 27. tests/test_accounting.py:108@8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- da3cb052b734982db2186df5d7f2847633a526a9 — “regex rejected: dashboard-data and tests failed on f7bde99, the heartbeat”. The added test parses the bolded portfolio values from the October 15 snapshot and asserts the resulting values. tests/test_build_dashboard_data.py:48@8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- 4a66583980ea929ea95b74e1c60c2251b9b9815b — “(#103) the heartbeat saw zero protection-monitor runs every day. Runs are now”. The added test replays the recorded October 12 workflow response and asserts the exact live check timestamp. tests/test_heartbeat.py:184@8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- $ .venv/bin/python -m pytest -q tests/test_accounting.py::test_session_equity_dates_the_black_friday_early_close_point_to_its_own_session tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values tests/test_heartbeat.py::test_recorded_2026_10_12_counts_the_one_live_run_after_the_close → 3 passed in 0.07s

## TE5 (B): unmet

> Branch coverage of the risk-engine package is at least 90%, and line coverage of the whole codebase is at least 70%.

**claude: unmet.** Whole-codebase line coverage (83.6%) passes. Risk-engine branch coverage is 83.9%, under the 90% bar.

- $ pytest -q -m 'not integration' --cov=risk_engine --cov=ledger --cov=dispatcher --cov=scripts --cov-branch --cov-report=json -> risk_engine covered_branches 386 / num_branches 460 = 83.9%; whole Python codebase covered_lines 4292 / 5134 = 83.6%

**codex: unmet.** Risk-engine branch coverage was 83.91%, below the required 90%. Python line coverage across risk_engine, ledger, and scripts was 88.00%. That measurement excludes other languages.

- $ jq -c '.totals \| {covered_lines,num_statements,covered_branches,num_branches}' /private/tmp/te-8d548a5.p6JamD/risk.json → {"covered_lines":1054,"num_statements":1127,"covered_branches":386,"num_branches":460}
- $ jq -c '.totals \| {covered_lines,num_statements,covered_branches,num_branches}' /private/tmp/te-8d548a5.p6JamD/python.json → {"covered_lines":4518,"num_statements":5134,"covered_branches":1476,"num_branches":1810}

## TE6 (A): unmet

> A golden set of at least 20 recorded LLM proposals is replayed offline through the real engine, with binary assertions on the outcome (allowed or refused, and which rule).

**claude: unmet.** I found no recorded set of LLM proposals replayed offline through the engine.

- `$ ls -R tests/fixtures -> actions_runs_2026-10-07_and_12.json activities_through_2026-09-18.json`
- $ grep -rln -i 'golden\\|recorded proposal\\|replay' tests -> only test_build_brain_index.py, test_build_dashboard_data.py (golden = data.js build), test_state_store.py, test_coordinator.py (state-file replay), store_support.py

**codex: unmet.** The golden tests compare generated dashboard and index files. I found synthetic engine proposals and recorded operational fixtures, but no offline replay of 20 recorded LLM proposals with verdict and rule assertions.

- $ .venv/bin/python -m pytest --collect-only -q -m golden → tests/test_build_brain_index.py::test_golden_reproduces_committed_index_json tests/test_build_brain_index.py::test_golden_reproduces_committed_index_md tests/test_build_dashboard_data.py::test_golden_reproduces_committed_data_js
- `$ git ls-files tests/fixtures → tests/fixtures/actions_runs_2026-10-07_and_12.json tests/fixtures/activities_through_2026-09-18.json`
- `tests/test_risk_engine.py:41@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## TE7 (A): met

> No flakiness or silent skips: two consecutive full runs give identical results, and every skip or xfail carries a reason.

**claude: met.** Two consecutive full runs gave identical per-test outcomes (1027 lines each, no diff). Every skip in tests/ carries a reason, and I found no xfail.

- $ for i in 1 2; do pytest -q -m 'not integration' -rA -p no:cacheprovider \| grep -E '^(PASSED\|FAILED\|SKIPPED\|ERROR\|XFAIL\|XPASS)' \| sort > /tmp/te_run$i.txt; done; diff /tmp/te_run1.txt /tmp/te_run2.txt && echo IDENTICAL -> '1027' '1027' 'IDENTICAL'
- `tests/test_ledger.py:25@8d548a53cd20ce6a3aa08e2deae1350e0db675ff importorskip("psycopg", reason="psycopg not installed")`
- `tests/test_ledger.py:31@8d548a53cd20ce6a3aa08e2deae1350e0db675ff skipif(not DSN, reason="DATABASE_URL unset; skipping ledger tests")`
- `tests/test_t4_ledger_live_path.py:626@8d548a53cd20ce6a3aa08e2deae1350e0db675ff skipif(not DSN, reason="DATABASE_URL unset")`

**codex: met.** Two consecutive full runs against an isolated PGlite PostgreSQL instance had identical outcomes for every Python and Node test ID. All three Python skip declarations give explicit reasons, and I found no xfail declarations.

- $ .venv/bin/python -m pytest -q -rs --basetemp=/private/tmp/te-8d548a5.p6JamD/withdb1 --junitxml=/private/tmp/te-8d548a5.p6JamD/withdb1.xml → 1047 passed in 228.60s (0:03:48)
- $ .venv/bin/python -m pytest -q -rs --basetemp=/private/tmp/te-8d548a5.p6JamD/withdb2 --junitxml=/private/tmp/te-8d548a5.p6JamD/withdb2.xml → 1047 passed in 186.00s (0:03:06)
- `$ node --test dispatcher/worker.test.js → # pass 19 # fail 0 # cancelled 0 # skipped 0 # todo 0`
- `tests/test_ledger.py:25@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_ledger.py:31@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_t4_ledger_live_path.py:626@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## TE8 (A): unmet

> Each numeric engine threshold is tested at the boundary: at, just inside and just outside the limit.

**claude: unmet.** I found an at-the-limit test only for max_position_pct. There is no evidence that every engine threshold is tested at, just inside, and just outside its limit, so this is unmet by default.

- $ grep -rn -i 'boundary\\|at_the_limit\\|exactly\\|just_\\|edge' tests/test_risk_engine.py tests/test_versions.py tests/test_composition_mandate.py -> only tests/test_risk_engine.py:129 'validate_order(buy(qty=Decimal("200")), portfolio())  # exactly 20%'
- risk_engine/versions.py:128-157@8d548a53cd20ce6a3aa08e2deae1350e0db675ff thresholds: max_positions, max_position_pct, max_trades_per_week, max_deployment_pct, min_stop_distance_pct, entry_stop_pct band, trail_convert_gain_pct, max_sector_positions

**codex: unmet.** The v2 entry-stop tests accept the 6.50% endpoint, but the suite still passed when the engine also accepted 6.49%. That one-basis-point change demonstrates a missing just-outside assertion.

- `risk_engine/versions.py:154@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:426@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_versions.py:90@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- After widening only the v2 fixed-stop lower limit from 6.50% to 6.49% in a disposable checkout: $ python -B -m pytest -q -m 'not integration' --basetemp=/private/tmp/te-8d548a5.p6JamD/boundtests → 1026 passed, 21 deselected in 240.50s (0:04:00)

## Top gaps (as reported by each grader)

**claude:**
- TE5: raise risk_engine branch coverage from 83.9% to at least 90%, mainly reconciliation.py, protection.py and versions.py.
- TE8: for each numeric threshold in StrategyParams, add tests at, just inside and just outside the limit, so that flipping > to >= fails the suite.
- TE6: commit at least 20 recorded LLM proposals and a test that replays them through validate_order and asserts allowed or refused, plus the refusing Rule, for each.

**codex:**
- TE5 blocks a B. Cover at least 28 additional risk-engine branch outcomes to reach 414 of 460, and verify the 70% whole-codebase line floor.
- TE6 needs an offline replay of at least 20 recorded LLM proposals through the real engine, asserting approval or refusal and the expected rule for each refusal.
- TE8 needs at-limit, just-inside, and just-outside assertions for every numeric threshold. For the v2 lower fixed-stop limit, assert refusal at 6.49% and acceptance at 6.50% and 6.51%.
