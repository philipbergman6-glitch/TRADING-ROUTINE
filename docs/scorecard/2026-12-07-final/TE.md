# TE: Testing

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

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

**claude: met.** Fresh clone with no .venv and no credentials. The README's sync and pytest commands install and pass the full non-integration suite.

- `README.md:280-283@0017cfe5410be1bf2b587a163c5a440146e5fae4 (documented: uv sync --locked --extra dev; .venv/bin/python -m pytest -q -m 'not integration')`
- `$ uv sync --locked --extra dev && env -u DATABASE_URL .venv/bin/python -m pytest -q -m 'not integration' -> 1409 passed, 1 skipped, 1 deselected in 219.74s`

**codex: met.** The documented offline test command passed in a fresh checkout environment with only the locked development dependencies and no credentials.

- `README.md:283@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ uv sync --locked --extra dev && .venv/bin/python -m pytest -q -m 'not integration' → 1409 passed, 1 skipped, 1 deselected in 203.37s (0:03:23)`

## TE2 (C): met

> Line coverage of the risk-engine package is at least 70% (coverage command output).

**claude: met.** Line coverage of risk_engine/ is 97.97%, above the 70% bar.

- $ pytest -q -m 'not integration' --cov --cov-branch --cov-report=json:/tmp/te_cov.json, then summing risk_engine/* from the JSON -> engine lines 1109 1132 97.97
- `$ ... --cov-report=term -> risk_engine/engine.py 210 0 104 0 100%`

**codex: met.** The suite covered 1,109 of 1,132 executable lines across all ten risk-engine modules, or 97.97%.

- $ .venv/bin/python -m coverage json --data-file=/tmp/te-0017-covdata --include='risk_engine/*' -o /tmp/te-0017-risk.json → Wrote JSON report to /tmp/te-0017-risk.json
- `$ jq '.totals \| {covered_lines,num_statements,percent_statements_covered}' /tmp/te-0017-risk.json → "percent_statements_covered": 97.96819787985866`

## TE3 (B): met

> Mutation sample: the grader inverts or removes 3 engine checks of its choice, one at a time, and the suite fails each time (command output for each).

**claude: met.** I chose three checks: sell-more-than-held, the deployment ceiling and the never-lower-a-stop check. A removal, a boundary flip and an inversion each made the suite fail. The baseline passed again after each revert.

- M0 baseline (pyc caches cleared, -B): $ pytest tests/test_risk_engine*.py tests/test_versions.py tests/test_stop_renewal.py tests/test_replay.py tests/test_mutation_validation.py -> 316 passed
- M1 risk_engine/engine.py:221@0017cfe5410be1bf2b587a163c5a440146e5fae4 'if proposal.qty > held.qty:' -> 'if False:' -> FAILED tests/test_risk_engine.py::test_selling_more_than_held_is_refused; 1 failed, 315 passed
- M2 risk_engine/engine.py:337@0017cfe5410be1bf2b587a163c5a440146e5fae4 'deployment_pct > params.max_deployment_pct' -> '>=' -> FAILED tests/test_risk_engine.py::test_deployment_at_the_ceiling_is_allowed; 1 failed, 315 passed
- M3 risk_engine/engine.py:495@0017cfe5410be1bf2b587a163c5a440146e5fae4 'if proposed < current:' -> 'if proposed > current:' -> 6 FAILED incl. tests/test_risk_engine.py::test_lowering_a_stop_is_refused

**codex: met.** I chose one check each for account eligibility, available cash and stop protection. Replacing each predicate with `False` in isolation caused a test for that behavior to fail.

- risk_engine/engine.py:150@0017cfe5410be1bf2b587a163c5a440146e5fae4 — disabled `if not portfolio.is_paper:`. $ python -m pytest -q -x tests/test_risk_engine.py tests → FAILED tests/test_risk_engine.py::test_live_account_is_refused
- risk_engine/engine.py:324@0017cfe5410be1bf2b587a163c5a440146e5fae4 — disabled `if notional > available:`. $ python -m pytest -q -x tests/test_risk_engine.py tests → FAILED tests/test_coordinated_helpers.py::test_a_pending_entry_reservation_refuses_a_buy_broker_state_alone_would_allow
- risk_engine/engine.py:495@0017cfe5410be1bf2b587a163c5a440146e5fae4 — disabled `if proposed < current:`. $ python -m pytest -q -x tests/test_risk_engine.py tests → FAILED tests/test_audit_regressions.py::test_tightening_must_not_lower_actual_resting_stop

## TE4 (B): met

> Production failures became tests: at least 3 commits whose message describes a live failure each add or change a test that reproduces it.

**claude: met.** Three commits describe live failures, and each adds a test that reproduces the failing input.

- commit da3cb05: 'The 2026-10-15 EOD snapshot bolded its Day P&L value ... the heartbeat exited 5, and the 2026-10-16 pre-market STOPPED' adds tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values using the live line
- commit 621c92a: 'The 2026-11-27 early close ... was shifted to 11-26 ... so daily-summary stopped 11-30..12-06' adds tests/test_accounting.py::test_session_equity_dates_the_black_friday_early_close_point_to_its_own_session ('Real stamps from the 2026-12-06 incident')
- commit 6eb8de1: 'The production RESEND_API_KEY can only send, so every status read answered 401 restricted_api_key and every alert ended in exit 5' adds tests/test_alert_unverified.py and changes tests/test_email_sh.py

**codex: met.** Each of the three commit diffs adds an assertion that exercises the live failure described in its message.

- ae380d526cddc3f2d08567691c76f2c5d4b9403b — “path crashed since 2026-09-10.” The commit added a subprocess test that blocks psycopg imports and loads the order path. tests/test_t4_ledger_live_path.py:415@0017cfe5410be1bf2b587a163c5a440146e5fae4
- 911d092a78286bb11480ad82219b13650ba05a64 — “emailed four false misses.” The commit added a test using the observed 01:34 UTC timestamp and asserting the previous session date. tests/test_heartbeat.py:161@0017cfe5410be1bf2b587a163c5a440146e5fae4
- 4a66583980ea929ea95b74e1c60c2251b9b9815b — “the heartbeat saw zero protection-monitor runs every day.” The commit added an October 12 API fixture and a test asserting the exact live check recovered from it. tests/test_heartbeat.py:297@0017cfe5410be1bf2b587a163c5a440146e5fae4

## TE5 (B): met

> Branch coverage of the risk-engine package is at least 90%, and line coverage of the whole codebase is at least 70%.

**claude: met.** Engine branch coverage is 94.2% (bar 90%) and whole-codebase line coverage is 84.0% (bar 70%), measured over risk_engine, ledger and scripts.

- $ .venv/bin/python scripts/coverage_floor.py /tmp/te_cov.json -> risk_engine branch coverage 437/464 = 94.2% (floor 90%) ok; whole-codebase line coverage 5536/6587 = 84.0% (floor 70%) ok
- `$ summing risk_engine/* from the JSON independently -> branches 437 464 94.18; total lines 5536 6587 84.04`

**codex: met.** Risk-engine branch coverage reached 94.2%, and line coverage across risk_engine, ledger and scripts reached 84.6%. Counting the measured worker lines and treating the shell, SQL, Makefile, audit Python and inline dashboard JavaScript as uncovered still clears 70%.

- $ .venv/bin/python scripts/coverage_floor.py /tmp/te-0017-cov-2.json → risk_engine branch coverage 437/464 = 94.2% (floor 90%) ok whole-codebase line coverage 5574/6587 = 84.6% (floor 70%) ok
- `$ node --experimental-test-coverage --test dispatcher/worker.test.js → #  worker.js      \| 100.00 \|   100.00 \|   75.00 \|`
- `$ .venv/bin/python /tmp/te-0017-scope.py → Conservative source-line coverage: 5632/8004 = 70.36%`

## TE6 (A): met

> A golden set of at least 20 recorded LLM proposals is replayed offline through the real engine, with binary assertions on the outcome (allowed or refused, and which rule).

**claude: met.** 27 recorded proposals (one marked counterfactual, so 26 non-counterfactual) run offline through the real gates. The assertions are binary on the ruling and on which rule refused.

- `$ ls replay/cases \| wc -l -> 27`
- `tests/test_replay.py:96-100@0017cfe5410be1bf2b587a163c5a440146e5fae4 (parametrized over every case; asserts no drift)`
- `scripts/replay.py:154-155@0017cfe5410be1bf2b587a163c5a440146e5fae4 (holds = ruling == expected and every recorded rule appears in the reason)`
- `scripts/replay.py:488@0017cfe5410be1bf2b587a163c5a440146e5fae4 (calls the real risk_engine validate_order)`
- `$ pytest -q tests/test_replay.py -> 78 passed in 2.84s`

**codex: met.** Of 27 cases, 23 non-counterfactual proposals directly exercised the real order or stop-change engine, and all 23 matched. The replay tests check the verdict, each expected refusal rule and the cited source text, and replay the set with sockets and subprocesses blocked.

- `$ .venv/bin/python -m pytest -q tests/test_replay.py → 78 passed in 1.58s`
- `scripts/replay.py:488@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replay.py:494@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replay.py:155@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:97@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:172@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:199@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## TE7 (A): met

> No flakiness or silent skips: two consecutive full runs give identical results, and every skip or xfail carries a reason.

**claude: met.** Two consecutive clean full runs gave identical results. The only skip states its reason, and grep finds no xfail or reasonless skip.

- `run 1 $ pytest -q -m 'not integration' -> 1409 passed, 1 skipped, 1 deselected`
- `run 2 $ pytest -q -rsx -m 'not integration' --cov ... -> 1409 passed, 1 skipped, 1 deselected; SKIPPED [1] tests/test_ledger.py:25: psycopg not installed`
- tests/test_ledger.py:25,31@0017cfe5410be1bf2b587a163c5a440146e5fae4 and tests/test_t4_ledger_live_path.py:636@0017cfe5410be1bf2b587a163c5a440146e5fae4 (every skip carries reason=)

**codex: met.** Two consecutive unfiltered runs matched test by test, including skip reasons, and all 19 dispatcher tests passed both times. The 21 PostgreSQL tests skipped because DATABASE_URL was unset. Neither run reported an xfail.

- $ .venv/bin/python -m pytest -q -rs --cov --cov-report=json:/tmp/te-0017-cov-1.json --junitxml=/tmp/te-0017-run-1.xml → 1409 passed, 21 skipped in 234.76s (0:03:54)
- $ .venv/bin/python -m pytest -q -rs --cov --cov-report=json:/tmp/te-0017-cov-2.json --junitxml=/tmp/te-0017-run-2.xml → 1409 passed, 21 skipped in 184.70s (0:03:04)
- $ .venv/bin/python /tmp/te-0017-compare.py → 1430 identical pytest outcomes by test ID Skips by reason: {'DATABASE_URL unset; skipping ledger tests': 20, 'DATABASE_URL unset': 1} 19 identical Node outcomes by test name
- `tests/test_ledger.py:25@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_ledger.py:31@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_t4_ledger_live_path.py:636@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## TE8 (A): unmet

> Each numeric engine threshold is tested at the boundary: at, just inside and just outside the limit.

**claude: unmet.** The full suite does not catch boundary flips at the 3% minimum stop distance, so 'at the limit' is untested there. Other thresholds test only at-limit and over-limit; the 'just inside' case is missing.

- `risk_engine/engine.py:444,458,528@0017cfe5410be1bf2b587a163c5a440146e5fae4 (min_stop_distance_pct comparisons)`
- `$ flip all three '<' to '<=' then pytest -q -m 'not integration' -> 1409 passed, 1 skipped, 1 deselected in 169.45s`
- `tests/test_risk_engine.py:124-133,171-180@0017cfe5410be1bf2b587a163c5a440146e5fae4 (only at-limit and over-limit cases, no just-inside case)`

**codex: unmet.** At a $100 entry, a $93.51 stop changed from refused to approved when the lower limit moved by one basis point. The suite stayed green, demonstrating a missing just-outside assertion.

- `risk_engine/versions.py:170@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:451@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_versions.py:110@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- With only the v2 lower stop-distance limit changed from 6.50% to 6.49% in a scratch checkout: $ python -m pytest -q -m 'not integration' → 1409 passed, 21 deselected in 238.80s (0:03:58)

## Top gaps (as reported by each grader)

**claude:**
- TE8: add at/just-inside/just-outside tests for min_stop_distance_pct (engine.py:444, 458, 528), so that flipping < to <= fails the suite
- TE8: add just-inside cases (for example 19.9% position, 84% deployment, 5th position, 2nd trade) next to the existing at-limit and over-limit tests for every numeric threshold in V1/V2
- TE8: cover the entry_stop_band edges, the trail_ladder gain thresholds and the v2 sector cap with three-point boundary tests

**codex:**
- TE8 needs assertions at, just inside and just outside every numeric engine threshold. For the v2 entry-stop band at a $100 entry, test $93.49, $93.50 and $93.51 at the lower distance limit, and $92.49, $92.50 and $92.51 at the upper limit.
