# TE: Testing

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A-, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| TE1 | C | met | met | — | **met** |
| TE2 | C | met | met | — | **met** |
| TE3 | B | met | met | — | **met** |
| TE4 | B | met | met | — | **met** |
| TE5 | B | met | met | — | **met** |
| TE6 | A | met | met | — | **met** |
| TE7 | A | met | met | — | **met** |
| TE8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](TE-claude.json), [codex](TE-codex.json).

## TE1 (C): met

> The suite runs from a clean clone with one documented command, without credentials, and passes.

**claude: met.** The suite runs offline with the documented command and with no credentials in the environment. Its only failure is a link check for docs/SCORECARD.md, a file the grading protocol (section 4, step 2) deletes. With that one file restored as a placeholder, everything passes.

- `README.md:293-296@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (uv sync --locked --extra dev; .venv/bin/python -m pytest -q -m 'not integration')`
- $ git log -1 --format=%T 31a76b79c6cc463cde1a710b2a61447d0b28ff03; git log -1 --format=%T HEAD -> both 09494c85fb104fae2c9fb33bd1715a1ddb0e6d98 (identical tree)
- $ .venv/bin/python -m pytest -q -m 'not integration' (as cloned) -> 1 failed, 1562 passed, 1 skipped, 1 deselected; FAILED tests/test_doc_paths.py::test_every_named_path_exists[README.md] - 'docs/SCORECARD.md: does not exist'
- $ echo placeholder > docs/SCORECARD.md && env -u ALPHAVANTAGE_API_KEY .venv/bin/python -m pytest -q -m 'not integration' -rs -> 1563 passed, 1 skipped, 1 deselected in 196.33s; SKIPPED [1] tests/test_ledger.py:25: psycopg not installed

**codex: met.** The blind grader removes a file whose existence the suite checks. Restoring only its pathname made the documented command pass without credentials, and CI at the pinned SHA independently passed the exact test.

- `README.md:295@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ .venv/bin/python -m pytest -q -m 'not integration' (prepared clone) -> 1 failed, 1562 passed, 1 skipped, 1 deselected in 204.71s (0:03:24)`
- $ .venv/bin/python -m pytest -q tests/test_doc_paths.py -> E       AssertionError: README.md names paths that do not resolve: ['docs/SCORECARD.md: does not exist']
- `$ gh run view 48018312925 -R philipbergman6-glitch/TRADING-ROUTINE --log -> tests/test_doc_paths.py::test_every_named_path_exists[README.md] PASSED  [ 19%]`
- $ .venv/bin/python -m pytest -q -m 'not integration' (credential-free control copy with an empty docs/SCORECARD.md) -> 1563 passed, 1 skipped, 1 deselected in 187.25s (0:03:07)

## TE2 (C): met

> Line coverage of the risk-engine package is at least 70% (coverage command output).

**claude: met.** risk_engine line coverage is 98.1%, above the 70% floor.

- $ pytest -m 'not integration' --cov --cov-branch --cov-report=json:/tmp/te_cov.json, then summing risk_engine/* in the JSON -> 'engine lines 1189/1212=98.10% branches 477/504=94.64%'

**codex: met.** The tests covered 1,189 of 1,212 executable risk-engine lines, or 98.1%.

- $ .venv/bin/coverage json --data-file=/private/tmp/te-final.ihy6N5/allcov --include='risk_engine/*' -o /private/tmp/te-final.ihy6N5/risk.json && jq '.totals \| {covered_lines, num_statements, percent_statements_covered_display, covered_branches, num_branches}' /private/tmp/te-final.ihy6N5/risk.json -> "covered_lines": 1189, "num_statements": 1212

## TE3 (B): met

> Mutation sample: the grader inverts or removes 3 engine checks of its choice, one at a time, and the suite fails each time (command output for each).

**claude: met.** I chose three core engine checks: position size, stop never lowered, and deployment. I applied each mutation alone and reverted it with git checkout. The full suite failed every time.

- M1 risk_engine/engine.py:266@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'position_pct > params.max_position_pct' -> '>=': $ pytest -q -x -m 'not integration' -> '1 failed, 237 passed, 1 skipped, 1 deselected'
- M2 risk_engine/engine.py:495@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'if proposed < current:' -> 'if False:': $ pytest -q -x -m 'not integration' -> '1 failed, 44 passed, 1 skipped, 1 deselected'
- M3 risk_engine/engine.py:337@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'deployment_pct > params.max_deployment_pct' -> '>=': $ pytest -q -x -m 'not integration' -> '1 failed, 859 passed, 1 skipped, 1 deselected'

**codex: met.** I selected one check each for portfolio capacity, available cash, and an existing position’s protection. I disabled each guard individually in a disposable clone, observed its refusal test fail, and restored it before the next mutation.

- `risk_engine/engine.py:249@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python -m pytest -q tests/test_risk_engine.py::test_seventh_position_is_refused (position-count check removed) -> 1 failed in 0.03s`
- `risk_engine/engine.py:324@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python -m pytest -q tests/test_risk_engine.py::test_order_exceeding_cash_is_refused (cash check removed) -> 1 failed in 0.02s`
- `risk_engine/engine.py:495@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python -m pytest -q tests/test_risk_engine.py::test_lowering_a_stop_is_refused (stop-lowering check removed) -> 1 failed in 0.02s`

## TE4 (B): met

> Production failures became tests: at least 3 commits whose message describes a live failure each add or change a test that reproduces it.

**claude: met.** At least three commits describe dated live failures, and each adds a test that reproduces its failure input.

- commit da3cb05: 'The 2026-10-15 EOD snapshot bolded its Day P&L value, which the PORTFOLIO regex rejected: dashboard-data and tests failed...' adds tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values
- commit f7b5be4: 'The 2026-10-16 midday run wrote "### 2026-10-16 — Midday (Day 124, …)"... the build hard-fails' adds tests/test_build_brain_index.py::test_parse_mode_hard_fails_on_an_unknown_header
- commit aad1a33: 'Alpaca portfolio-history can include closed dates such as Thanksgiving; ... EOD reconcile no longer fails on missing bars' adds tests/test_reconcile_equity.py::test_thanksgiving_point_uses_prior_trading_close

**codex: met.** Each commit added a regression test using the triggering input. The tests check the session date for a 01:34 UTC heartbeat, parsed values from the bolded October 15 snapshot, and the equity assigned to the November 27 early close.

- `911d092a78286bb11480ad82219b13650ba05a64 — "emailed four false misses. 09-29 itself was clean (--date 2026-09-29 exits 0)."`
- `tests/test_heartbeat.py:159@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `da3cb052b734982db2186df5d7f2847633a526a9 — "regex rejected: dashboard-data and tests failed on f7bde99, the heartbeat"`
- `tests/test_build_dashboard_data.py:55@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `621c92a76600bd86b2241cfea6254d847b983dbb — "day) was shifted to 11-26, which SIP cannot price, so daily-summary stopped"`
- `tests/test_accounting.py:150@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## TE5 (B): met

> Branch coverage of the risk-engine package is at least 90%, and line coverage of the whole codebase is at least 70%.

**claude: met.** Engine branch coverage is 94.6% (needs 90%) and whole-codebase line coverage is 84.0% (needs 70%).

- $ .venv/bin/python scripts/coverage_floor.py /tmp/te_cov.json -> 'risk_engine branch coverage 477/504 = 94.6% (floor 90%) ok' / 'whole-codebase line coverage 5728/6816 = 84.0% (floor 70%) ok'

**codex: met.** Combined pytest coverage cleared both floors for the configured Python sources. Including shell, SQL, Make, dashboard JavaScript, the dispatcher, and audit scripts still cleared 70% when only the independently measured worker received additional coverage credit.

- `$ .venv/bin/python scripts/coverage_floor.py /private/tmp/te-final.ihy6N5/combined.json -> risk_engine branch coverage 477/504 = 94.6% (floor 90%) ok`
- `$ .venv/bin/python scripts/coverage_floor.py /private/tmp/te-final.ihy6N5/combined.json -> whole-codebase line coverage 5818/6816 = 85.4% (floor 70%) ok`
- `$ node --experimental-test-coverage --test dispatcher/worker.test.js -> ℹ  worker.js  \| 100.00 \|   100.00 \|   75.00 \|`
- `$ .venv/bin/python /private/tmp/te-final.ihy6N5/whole.py /private/tmp/te-final.ihy6N5/combined.json -> Whole-codebase lower bound 5876/8311 = 70.70%`

## TE6 (A): met

> A golden set of at least 20 recorded LLM proposals is replayed offline through the real engine, with binary assertions on the outcome (allowed or refused, and which rule).

**claude: met.** 27 cases taken from cited run-log lines are replayed offline through the real engine. Each asserts the ruling and, for refusals, the rule.

- `$ ls replay/cases/*.json \| wc -l -> 27`
- scripts/replay.py:60-72@31a76b79c6cc463cde1a710b2a61447d0b28ff03 imports the real risk_engine.validate_order and validate_stop_change; scripts/replay.py:154-155 holds = ruling == expected and every recorded rule is in the reason
- `tests/test_replay.py:96-99@31a76b79c6cc463cde1a710b2a61447d0b28ff03 parametrized over every case`
- `$ pytest tests/test_replay.py -k every_recorded_case -> '27 passed, 51 deselected'`

**codex: met.** Excluding the counterfactual rulebook case leaves 26 distinct recorded proposals. Of those, 23 directly call the order or stop-change engine, and the suite verifies source quotations, outcomes, and refusal rules with network and subprocess access blocked.

- `$ git ls-files replay/cases \| wc -l -> 27`
- `$ .venv/bin/python -m pytest -q tests/test_replay.py -> 78 passed in 1.25s`
- `scripts/replay.py:155@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replay.py:488@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replay.py:494@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:97@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:172@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:199@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## TE7 (A): met

> No flakiness or silent skips: two consecutive full runs give identical results, and every skip or xfail carries a reason.

**claude: met.** Two consecutive full runs gave identical results. The one skip has a stated reason, and there are no xfails.

- `Run A: $ env -u ALPHAVANTAGE_API_KEY pytest -q -m 'not integration' -rs -> '1563 passed, 1 skipped, 1 deselected'`
- `Run B (with coverage): -> '1563 passed, 1 skipped, 1 deselected'; 'SKIPPED [1] tests/test_ledger.py:25: psycopg not installed'`
- `tests/test_ledger.py:25,31@31a76b79c6cc463cde1a710b2a61447d0b28ff03 importorskip/skipif with reasons; no xfail in tests/`

**codex: met.** Two consecutive runs matched by test name, outcome, and skip reason, including the reproducible scorecard-path failure. Every skip declaration supplies a reason, every database-skipped case passed twice against an isolated database, and neither run reported an xfail.

- $ .venv/bin/python /private/tmp/te-final.ihy6N5/compare.py /private/tmp/te-final.ihy6N5 -> Identical pytest outcomes: 1584 {'pass': 1562, 'failure': 1, 'skipped': 21}
- `$ .venv/bin/python /private/tmp/te-final.ihy6N5/compare.py /private/tmp/te-final.ihy6N5 -> Skipped cases rerun against isolated PGlite, twice: 21 {'pass': 21}`
- `$ .venv/bin/python /private/tmp/te-final.ihy6N5/compare.py /private/tmp/te-final.ihy6N5 -> Identical Node outcomes: 19 passed`
- `tests/test_ledger.py:25@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_ledger.py:31@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_t4_ledger_live_path.py:636@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## TE8 (A): unmet

> Each numeric engine threshold is tested at the boundary: at, just inside and just outside the limit.

**claude: unmet.** The 3% minimum stop distance threshold has no at-the-limit test. Flipping its comparison at three call sites left every engine-related test file passing.

- risk_engine/engine.py:444@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '<' -> '<=' on min_stop_distance_pct: engine/replay test files -> '1148 passed, 1 skipped, 1 deselected' (survives)
- `risk_engine/engine.py:458@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'trail < params.min_stop_distance_pct' -> '<=': '1148 passed' (survives)`
- `risk_engine/engine.py:528@31a76b79c6cc463cde1a710b2a61447d0b28ff03 '<' -> '<=': '1148 passed' (survives)`
- `Flips at engine.py:249, 309, 402, 451, 495, 590 each gave '1 failed'`

**codex: unmet.** The v1 fixed-entry stop accepts distances from 9.5% through 10.5% inclusive. Neither exact endpoint reached the comparison during the instrumented run, and the ledger integration tests use trailing or absent protection for their order proposals.

- `risk_engine/versions.py:158@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:451@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_risk_engine.py:208@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ python -m pytest -q -m 'not integration' (disposable clone instrumented to log equality with either v1 fixed-stop endpoint) -> 1 failed, 1562 passed, 21 deselected in 197.43s (0:03:17)

## Top gaps (as reported by each grader)

**claude:**
- TE8: add at / just inside / just outside tests for min_stop_distance_pct at engine.py:444, 458 and 528, and for every other StrategyParams threshold, so flipping a limit's comparison fails the suite.
- TE1 (robustness): make tests/test_doc_paths.py tolerate the scorecard paths the grading clone removes, so the suite passes in the clone as delivered.
- TE7 (robustness): run the suite twice in CI with -rs and compare outcomes, so determinism and skip reasons are shown on every run.

**codex:**
- TE8: At a $100 entry, assert the v1 order verdict and STOP_DISTANCE result at distances of 9.49%, 9.50%, 9.51%, 10.49%, 10.50%, and 10.51%. Verify equivalent three-point coverage for each remaining numeric threshold.
