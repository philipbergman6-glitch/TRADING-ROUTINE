# TE: Testing

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude B, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| TE1 | C | met | met | — | **met** |
| TE2 | C | met | met | — | **met** |
| TE3 | B | met | met | — | **met** |
| TE4 | B | met | met | — | **met** |
| TE5 | B | met | met | — | **met** |
| TE6 | A | met | met | — | **met** |
| TE7 | A | unmet | met | met | **met** |
| TE8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](TE-claude.json), [codex](TE-codex.json), [tiebreak](TE-tiebreak.json).

## TE1 (C): met

> The suite runs from a clean clone with one documented command, without credentials, and passes.

**claude: met.** The documented test command passes from a clean clone with no broker or DB credentials. Caveat: an unrelated ALPHAVANTAGE_API_KEY was present in the shell for this full run. The mutation runs unset it.

- README.md:299-300@38209e98c871b68d3ff4ba4ac87500264166fd7e (`uv sync --locked --extra dev` then `.venv/bin/python -m pytest -q -m 'not integration'`)
- $ git rev-parse HEAD^{tree} 38209e98c871b68d3ff4ba4ac87500264166fd7e^{tree} -> dc82300dca48c5bd91fe70b3b4b51ac7b8743881 (both), so the working tree is the graded tree
- `$ env -u DATABASE_URL .venv/bin/python -m pytest -q -m 'not integration' --cov --cov-branch -> 1949 passed, 1 skipped, 1 deselected in 226.84s`

**codex: met.** The documented offline test command passed from the clean checkout with no credentials. The skipped module requires the optional PostgreSQL driver.

- `README.md:300@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ uv sync --locked --extra dev → Installed 14 packages in 20ms`
- `$ env -u DATABASE_URL .venv/bin/python -m pytest -q -m 'not integration' → 1949 passed, 1 skipped, 1 deselected in 225.81s (0:03:45)`

## TE2 (C): met

> Line coverage of the risk-engine package is at least 70% (coverage command output).

**claude: met.** Line coverage of risk_engine is 98%, above the 70% bar.

- `$ pytest ... --cov-report=json:/tmp/te_cov.json; aggregate over risk_engine/* -> risk_engine lines 1309/1336=97.98%`

**codex: met.** The suite covered 1,309 of 1,336 executable risk-engine lines, or 97.98%.

- $ COVERAGE_FILE=/private/tmp/te-grade.8YDlJ3/withdb.coverage .venv/bin/python -m coverage json --include='risk_engine/*' -o /private/tmp/te-grade.8YDlJ3/engine.json → Wrote JSON report to /private/tmp/te-grade.8YDlJ3/engine.json
- $ jq '.totals \| {covered_lines,num_statements,percent_statements_covered}' /private/tmp/te-grade.8YDlJ3/engine.json → "percent_statements_covered": 97.97904191616766

## TE3 (B): met

> Mutation sample: the grader inverts or removes 3 engine checks of its choice, one at a time, and the suite fails each time (command output for each).

**claude: met.** I chose three engine checks: one boundary flip, one inversion and one removal. The suite failed on each, and the file was restored after each run.

- M1 risk_engine/engine.py:267@38209e98c871b68d3ff4ba4ac87500264166fd7e `open_count > params.max_positions` -> `>=`: FAILED tests/test_demo.py::test_demo_prints_a_receipt_per_scene_and_exits_zero; 1 failed, 325 passed
- M2 risk_engine/engine.py:340@38209e98c871b68d3ff4ba4ac87500264166fd7e `if notional > available:` -> `<`: FAILED tests/test_account_profiles.py::test_write_is_refused_when_broker_account_differs_from_pin; 1 failed, 9 passed
- M3 risk_engine/engine.py:563@38209e98c871b68d3ff4ba4ac87500264166fd7e `if proposed < current:` -> `if False:`: FAILED tests/test_audit_regressions.py::test_tightening_must_not_lower_actual_resting_stop; 1 failed, 44 passed

**codex: met.** I chose one check each for account eligibility, position sizing and protective stops. I replaced each condition with `False` in a disposable checkout, ran the suite to its first failure, and restored the original code before the next mutation.

- Paper-account check disabled at risk_engine/engine.py:148@38209e98c871b68d3ff4ba4ac87500264166fd7e. $ python -m pytest -q -x tests/test_risk_engine.py tests → FAILED tests/test_risk_engine.py::test_live_account_is_refused - assert not V...
- Position-count check disabled at risk_engine/engine.py:267@38209e98c871b68d3ff4ba4ac87500264166fd7e. $ python -m pytest -q -x tests/test_risk_engine.py tests → FAILED tests/test_demo.py::test_demo_prints_a_receipt_per_scene_and_exits_zero
- Stop-lowering check disabled at risk_engine/engine.py:563@38209e98c871b68d3ff4ba4ac87500264166fd7e. $ python -m pytest -q -x tests/test_risk_engine.py tests → FAILED tests/test_audit_regressions.py::test_tightening_must_not_lower_actual_resting_stop

## TE4 (B): met

> Production failures became tests: at least 3 commits whose message describes a live failure each add or change a test that reproduces it.

**claude: met.** At least five commits describe a live failure and add or change a test that reproduces it.

- commit 911d092: 'The 22:45Z cron fired at 2026-09-30T01:34Z (run 36655781159)... emailed four false misses' adds tests/test_heartbeat.py::test_cron_delayed_past_utc_midnight_still_assesses_the_session_day
- commit da3cb05: 'The 2026-10-15 EOD snapshot bolded its Day P&L value... the 2026-10-16 pre-market STOPPED' adds tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values
- `commit ae380d5: 'every order path crashed since 2026-09-10' adds tests to tests/test_t4_ledger_live_path.py`
- `commit 621c92a: 'daily-summary stopped 11-30..12-06' changes tests/test_accounting.py and tests/test_reconcile_equity.py`
- `commit 4a66583: 'the heartbeat saw zero protection-monitor runs every day' adds a recorded fixture and tests/test_heartbeat.py cases`

**codex: met.** Each incident commit changed or added its regression test. All three tests passed at their fixing commits and failed when I restored the corresponding faulty behavior.

- 621c92a76600bd86b2241cfea6254d847b983dbb — “day) was shifted to 11-26, which SIP cannot price, so daily-summary stopped”. The changed test checks that the Black Friday close reconciles to November 27. tests/test_reconcile_equity.py:256@38209e98c871b68d3ff4ba4ac87500264166fd7e
- 4a66583980ea929ea95b74e1c60c2251b9b9815b — “(#103) the heartbeat saw zero protection-monitor runs every day.” The added test feeds recorded workflow runs to the heartbeat and asserts the exact live-check timestamp. tests/test_heartbeat.py:390@38209e98c871b68d3ff4ba4ac87500264166fd7e
- 6eb8de1f0c96677ca2035ce39a4005126f4e4a7c — “401 restricted_api_key and every alert ended in exit 5 plus a duplicate”. The added test reproduces the send-only key’s status-read response and checks the exit code and delivery classification. tests/test_email_sh.py:142@38209e98c871b68d3ff4ba4ac87500264166fd7e

## TE5 (B): met

> Branch coverage of the risk-engine package is at least 90%, and line coverage of the whole codebase is at least 70%.

**claude: met.** Engine branch coverage is 94.6% (bar 90%). Whole-codebase line coverage is 84.7% (bar 70%).

- `$ coverage JSON aggregate -> risk_engine branches 541/572=94.58%`
- `$ coverage JSON aggregate -> risk_engine+ledger+scripts lines 6071/7168=84.70%`
- `$ git ls-files '*.py' outside measured dirs -> only docs/audits/2026-09-17/{metrics,probes}.py (156 lines); even counted fully uncovered, total stays above 83%`

**codex: met.** Both floors passed. Line coverage also clears 70% when the omitted audit Python, shell, SQL, Makefile, worker and inline dashboard code are conservatively counted as entirely missed.

- $ .venv/bin/python scripts/coverage_floor.py /private/tmp/te-grade.8YDlJ3/dbcoverage2.json → risk_engine branch coverage 541/572 = 94.6% (floor 90%) ok whole-codebase line coverage 6161/7168 = 86.0% (floor 70%) ok
- $ .venv/bin/python /private/tmp/te-grade.8YDlJ3/coverage_bound.py /private/tmp/te-grade.8YDlJ3/dbcoverage1.json → Additional lines charged as missed: 1490. Conservative coverage: 6161/8658 = 71.16%

## TE6 (A): met

> A golden set of at least 20 recorded LLM proposals is replayed offline through the real engine, with binary assertions on the outcome (allowed or refused, and which rule).

**claude: met.** 27 recorded proposals are replayed offline through the real gates, with binary ruling assertions and a named rule on each refusal.

- `$ ls replay/cases \| wc -l -> 27`
- `tests/test_replay.py:97-113@38209e98c871b68d3ff4ba4ac87500264166fd7e (MIN_CASES = 20; parametrized replay of every case)`
- `scripts/replay.py:154-155@38209e98c871b68d3ff4ba4ac87500264166fd7e (holds = ruling matches and every expected rule is in the reason)`
- `scripts/replay.py:60-72@38209e98c871b68d3ff4ba4ac87500264166fd7e (imports the real risk_engine and gate functions)`

**codex: met.** I verified 23 recorded proposals with direct engine calls, matching source quotations, outcomes and refusal rules. The replay tests also reject a refusal naming the wrong rule and run the set with sockets and subprocesses disabled.

- `scripts/replay.py:476@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/replay.py:493@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replay.py:97@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replay.py:103@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replay.py:199@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ jq -rs '[.[] \| select(.counterfactual\|not) \| select(any(.steps[]; .gate=="validate_order" or .gate=="validate_stop_change"))] \| length' replay/cases/*.json → 23
- `$ .venv/bin/python -m pytest -q tests/test_replay.py → 78 passed in 7.33s`

## TE7 (A): met

> No flakiness or silent skips: two consecutive full runs give identical results, and every skip or xfail carries a reason.

**claude: unmet.** Every skip carries a reason, but I completed only one full run, so the two-consecutive-runs half is unevidenced.

- $ grep -rn 'skipif\|importorskip\|xfail' tests/ -> tests/test_ledger.py:25 (reason="psycopg not installed"), tests/test_ledger.py:31 (reason="DATABASE_URL unset; skipping ledger tests"), tests/test_t4_ledger_live_path.py:636 (reason="DATABASE_URL unset"); no xfail
- `only one full run completed: 1949 passed, 1 skipped, 1 deselected`

**codex: met.** Two consecutive full runs produced identical outcomes for every named test, including the ledger tests against an isolated PGlite PostgreSQL instance. All three conditional skip sites specify a reason, and I found no xfails.

- $ pytest -q -rs --cov --cov-report=json:/private/tmp/te-grade.8YDlJ3/dbcoverage1.json --junitxml=/private/tmp/te-grade.8YDlJ3/db1.xml → 1970 passed in 203.26s (0:03:23)
- $ pytest -q -rs --cov --cov-report=json:/private/tmp/te-grade.8YDlJ3/dbcoverage2.json --junitxml=/private/tmp/te-grade.8YDlJ3/db2.xml → 1970 passed in 197.19s (0:03:17)
- `$ node --test dispatcher/worker.test.js → # pass 19 # fail 0 # cancelled 0 # skipped 0`
- $ .venv/bin/python /private/tmp/te-grade.8YDlJ3/compare_runs.py → Python: 1970 named cases, 1970 passed, identical outcomes: True Dispatcher: 19 named cases, identical outcomes: True
- `tests/test_ledger.py:25@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_ledger.py:31@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_t4_ledger_live_path.py:636@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**tiebreak: met.** Two consecutive runs of both the documented command and the full suite gave identical per-test outcomes (compared case by case from the JUnit XML). The only skips are the three DATABASE_URL/psycopg markers, and each has a reason. There is no xfail and no reasonless pytest.skip call.

- $ env -u DATABASE_URL .venv/bin/python -m pytest -q -p no:cacheprovider -m 'not integration' --junitxml=r1.xml -> 1949 passed, 21 deselected in 214.05s; repeated (r2.xml) -> 1949 passed, 21 deselected in 143.43s
- `$ python3 -I cmp.py r1.xml r2.xml -> 1949 1949 identical: True`
- $ env -u DATABASE_URL .venv/bin/python -m pytest -q -p no:cacheprovider -rsx --junitxml=r3.xml -> SKIPPED [1] tests/test_ledger.py:337: DATABASE_URL unset; skipping ledger tests / SKIPPED [1] tests/test_ledger.py:352: ... / SKIPPED [1] tests/test_t4_ledger_live_path.py:635: DATABASE_URL unset / 1949 passed, 21 skipped in 135.35s; repeated (r4.xml) -> 1949 passed, 21 skipped in 126.31s
- $ python3 -I cmp.py r3.xml r4.xml -> 1970 1970 identical: True; non-pass outcomes: {'skipped:DATABASE_URL unset', 'skipped:DATABASE_URL unset; skipping ledger tests'}
- `tests/test_ledger.py:25@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_ledger.py:31@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_t4_ledger_live_path.py:636@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ grep -rnE 'pytest\.skip\(\|xfail' tests -> no matches`

## TE8 (A): unmet

> Each numeric engine threshold is tested at the boundary: at, just inside and just outside the limit.

**claude: unmet.** Only 3 of the 14 threshold comparisons were checked with boundary mutants, all three killed. The other 11 are unverified, so it is not shown that every threshold is tested at, inside and outside its limit.

- `risk_engine/versions.py:149-183@38209e98c871b68d3ff4ba4ac87500264166fd7e (threshold list)`
- boundary mutant risk_engine/engine.py:282 `>` -> `>=`: FAILED tests/test_coordinated_helpers.py::test_a_pending_entry_reservation_refuses_a_buy_broker_state_alone_would_allow
- boundary mutant risk_engine/engine.py:325 `>` -> `>=`: FAILED tests/test_refusal_inputs.py::test_a_refused_buy_leaves_inputs_that_replay_to_the_same_refusal
- boundary mutant risk_engine/engine.py:267 `>` -> `>=`: killed only by the end-to-end demo test

**codex: unmet.** The engine accepts v2 fixed stops from 6.5% through 7.5% below entry. Tests hit both endpoints, but none exercises a one-cent price change immediately inside or outside either endpoint on a $100 entry.

- `risk_engine/versions.py:177@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:514@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_versions.py:115@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- Instrumented the v2 fixed-stop comparison in a disposable checkout and ran both test partitions. $ sort -n /private/tmp/te-grade.8YDlJ3/v2dist \| uniq -c →    1 6.00 6.00    1 6.500 6.500   41 7.00 7.00    1 7.500 7.500    1 10.0 10.0

## Top gaps (as reported by each grader)

**claude:**
- TE8: named boundary tests (at, just inside, just outside) for every StrategyParams threshold, so that one-step mutants at engine.py:351/456/507/514/526/596/660, blotter.py:255 and monitor.py:144 are each killed
- TE7: evidence of two consecutive full runs with identical results, for example a CI job that runs the suite twice and diffs the outcomes
- TE8: a direct unit boundary test for max_positions; the engine.py:267 mutant is caught only by the demo test

**codex:**
- TE8 — Add explicit verdict and rule assertions at 6.49%, 6.50%, 6.51%, 7.49%, 7.50% and 7.51% stop distances, then verify equivalent three-point coverage for every other numeric engine threshold.
