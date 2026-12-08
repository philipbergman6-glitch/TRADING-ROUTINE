# TE: Testing

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** The suite passes from the clone with the one documented test command and credential variables unset.

- README.md:304@b1e5d47f754d3526e47430eaba501c875322c344 documents `.venv/bin/python -m pytest -q -m 'not integration'` after `uv sync --locked --extra dev`
- `$ env -u ALPHAVANTAGE_API_KEY .venv/bin/python -m pytest -q -m 'not integration' -p no:cacheprovider -> 2102 passed, 21 deselected in 130.59s`
- `$ git cat-file -p HEAD vs b1e5d47f... -> both tree a069f4f32c3dea94ac0a8496bb1b4012c6949c6c (checked-out content identical to the pinned SHA)`

**codex: met.** After the documented locked dev install in a clean copy, the README’s offline test command passed with credentials absent. The 21 deselected tests require PostgreSQL.

- `README.md:304@b1e5d47f754d3526e47430eaba501c875322c344`
- $ git rev-parse 'b1e5d47f754d3526e47430eaba501c875322c344^{tree}' 'HEAD^{tree}' -> a069f4f32c3dea94ac0a8496bb1b4012c6949c6c a069f4f32c3dea94ac0a8496bb1b4012c6949c6c
- `$ .venv/bin/python -m pytest -q -m 'not integration' -> 2102 passed, 21 deselected in 248.81s (0:04:08)`

## TE2 (C): met

> Line coverage of the risk-engine package is at least 70% (coverage command output).

**claude: met.** Line coverage of the risk_engine package is 97.98%, above the 70% bar.

- `$ pytest -q -rsx --cov --cov-report=json (credentials unset) -> 2102 passed, 21 skipped; risk_engine/engine.py 243 stmts 0 miss 100%`
- `$ python3 -I -c '<sum risk_engine/* in coverage json>' -> risk_engine line 1309 1336 97.98`

**codex: met.** Risk-engine line coverage was 97.98%, above the 70% threshold.

- `$ .venv/bin/python -m pytest -q -rsx --cov --cov-report=json:/tmp/te4-codex-coverage.json -> Coverage JSON written to file /tmp/te4-codex-coverage.json`
- $ jq -r '[.files \| to_entries[] \| select(.key \| startswith("risk_engine/")) \| .value.summary] \| "\(map(.covered_lines)\|add)/\(map(.num_statements)\|add)"' /tmp/te4-codex-coverage.json -> 1309/1336

## TE3 (B): met

> Mutation sample: the grader inverts or removes 3 engine checks of its choice, one at a time, and the suite fails each time (command output for each).

**claude: met.** I picked three core engine checks (position count, deployment ceiling, stop-never-lowered) and mutated each alone in a separate scratch copy. The suite failed every time, and an unmutated control copy passed.

- M1 risk_engine/engine.py:267 `if opens_slot and open_count > params.max_positions:` -> `if False and ...`; $ pytest -q -m 'not integration' -> 14 failed, 2088 passed (incl. tests/test_replay.py::test_so_is_refused_by_the_engine_on_max_positions_and_deployment)
- M2 risk_engine/engine.py:351 `if deployment_pct > params.max_deployment_pct:` -> `<=`; $ pytest -q -m 'not integration' -> 206 failed, 1896 passed
- M3 risk_engine/engine.py:563 `if proposed < current:` (stop_never_lowered) -> `>`; $ pytest -q -m 'not integration' -> 76 failed, 2026 passed (incl. tests/test_audit_regressions.py::test_tightening_must_not_lower_actual_resting_stop)
- `control: unmutated copy prepared the same way, same command -> 2102 passed, 21 deselected`

**codex: met.** I chose one check each for account eligibility, portfolio capacity and affordability. Each inversion independently failed its corresponding refusal test, and the unmodified test module passed.

- Paper-account check, `not portfolio.is_paper` inverted to `portfolio.is_paper`. $ .venv/bin/python -m pytest -q --ff -x -> FAILED tests/test_risk_engine.py::test_live_account_is_refused - assert not V...
- Position-count check, `open_count > params.max_positions` inverted to `<=`. $ .venv/bin/python -m pytest -q --ff -x -> FAILED tests/test_risk_engine.py::test_seventh_position_is_refused - assert n...
- Cash check, `notional > available` inverted to `<=`. $ .venv/bin/python -m pytest -q --ff -x -> FAILED tests/test_risk_engine.py::test_order_exceeding_cash_is_refused - Asse...
- `$ .venv/bin/python -m pytest -q tests/test_risk_engine.py -> 62 passed in 0.04s`

## TE4 (B): met

> Production failures became tests: at least 3 commits whose message describes a live failure each add or change a test that reproduces it.

**claude: met.** At least three commits describe a live failure and add a test that reproduces that exact scenario.

- commit 911d092: 'The 22:45Z cron fired at 2026-09-30T01:34Z (run 36655781159) ... emailed four false misses' adds tests/test_heartbeat.py::test_cron_delayed_past_utc_midnight_still_assesses_the_session_day asserting assessment_date(2026-09-30T01:34Z) == 2026-09-29
- commit 621c92a: 'The 2026-11-27 early close ... daily-summary stopped 11-30..12-06 ... the live diff (-416.87)' changes tests/test_accounting.py and tests/test_reconcile_equity.py
- `commit 6eb8de1: 'The production RESEND_API_KEY can only send, so every status read answered 401 ... every alert ended in exit 5' adds alert-delivery tests`
- commit 6bffbe3: 'every rerun ended in exit 8 with the position naked' adds tests/test_close_position.py::test_dead_prior_close_is_not_reused_rerun_sells_under_retry_id

**codex: met.** Each incident-fix diff added a test using the triggering timestamp, workflow response or snapshot format.

- 911d092a78286bb11480ad82219b13650ba05a64 — “The 22:45Z cron fired at 2026-09-30T01:34Z (run 36655781159). heartbeat.py” — added the test that supplies that timestamp and asserts the September 29 session. tests/test_heartbeat.py:162@b1e5d47f754d3526e47430eaba501c875322c344
- 4a66583980ea929ea95b74e1c60c2251b9b9815b — “(#103) the heartbeat saw zero protection-monitor runs every day.” — added a replay of the recorded October 12 workflow response that asserts the exact live check found. tests/test_heartbeat.py:400@b1e5d47f754d3526e47430eaba501c875322c344
- da3cb052b734982db2186df5d7f2847633a526a9 — “regex rejected: dashboard-data and tests failed on f7bde99, the heartbeat” — added the bold-formatted October 15 snapshot and assertions on its parsed values. tests/test_build_dashboard_data.py:64@b1e5d47f754d3526e47430eaba501c875322c344
- $ .venv/bin/python -m pytest -q tests/test_heartbeat.py::test_cron_delayed_past_utc_midnight_still_assesses_the_session_day tests/test_heartbeat.py::test_recorded_2026_10_12_counts_the_one_live_run_after_the_close tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values -> 3 passed in 0.04s

## TE5 (B): met

> Branch coverage of the risk-engine package is at least 90%, and line coverage of the whole codebase is at least 70%.

**claude: met.** risk_engine branch coverage is 94.58% (bar 90%) and whole-codebase line coverage is 85.46% (bar 70%).

- `$ python3 -I -c '<sum risk_engine/* branches in coverage json>' -> branch 541 572 94.58`
- `$ same script, totals -> total line 6577 7696 85.46`
- `pyproject.toml [tool.coverage.run] branch = true, source = [risk_engine, ledger, scripts]`

**codex: met.** The Python report covered all 49 modules under risk_engine, ledger and scripts. The line threshold still held when I counted the remaining audit Python, shell, SQL, Makefile, worker and dashboard script code as uncovered.

- $ .venv/bin/python scripts/coverage_floor.py /tmp/te4-codex-coverage.json -> risk_engine branch coverage 541/572 = 94.6% (floor 90%) ok whole-codebase line coverage 6577/7696 = 85.5% (floor 70%) ok
- $ .venv/bin/python /tmp/te4-codex-source-floor.py /tmp/te4-codex-coverage.json -> Including unmeasured implementation code at zero coverage: 6577/9260 = 71.03% lower bound

## TE6 (A): met

> A golden set of at least 20 recorded LLM proposals is replayed offline through the real engine, with binary assertions on the outcome (allowed or refused, and which rule).

**claude: met.** 26 recorded model proposals, more than 20, are replayed offline through the real gates. Assertions are binary on the ruling and the named rule, and the replay catches an engine mutation.

- $ ls replay/cases \| wc -l -> 27; 26 have no 'counterfactual' and cite model output, e.g. 2026-10-19-gev-entry-approved model_wrote.from memory/TRADE-LOG.md:3874, whose line contains `validate_order.py --symbol GEV --qty 21 --side buy --price 931.99 --stop`
- tests/test_replay.py:96@b1e5d47f754d3526e47430eaba501c875322c344 parametrizes every case file; scripts/replay.py:155 holds = ruling == expected and all(rule in reason)
- `tests/test_replay.py:90 asserts len(cases) >= MIN_CASES; tests/test_replay.py:199 asserts replay needs no network, subprocess or credentials`
- scripts/replay.py:60-72 imports the real risk_engine and scripts.validate_mutation gates; M1 mutation failed test_every_recorded_case_still_gives_its_recorded_rulings[2026-11-20-avgo-max-positions]

**codex: met.** Of 27 cases, 23 non-counterfactual proposals directly called the real order or stop-change engine. The replay tests checked source records, verdicts and named refusal rules, including a run with sockets and subprocesses disabled.

- $ .venv/bin/python -c 'from scripts.replay import load_cases; c=load_cases(); print(len(c), sum(not p.counterfactual and any(s["gate"] in ("validate_order","validate_stop_change") for s in p.steps) for p in c))' -> 27 23
- `scripts/replay.py:488@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/replay.py:494@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/replay.py:155@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replay.py:97@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replay.py:172@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replay.py:199@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ .venv/bin/python -m pytest -q tests/test_replay.py -> 78 passed in 3.23s`

## TE7 (A): met

> No flakiness or silent skips: two consecutive full runs give identical results, and every skip or xfail carries a reason.

**claude: met.** Repeated runs of the same command gave identical results. The only skips are Postgres-gated and each states its reason; there are no xfails.

- `$ .venv/bin/python -m pytest -q -m 'not integration' -p no:cacheprovider (run 1) -> 2102 passed, 21 deselected`
- `$ env -u ALPHAVANTAGE_API_KEY .venv/bin/python -m pytest -q -m 'not integration' -p no:cacheprovider (repeat, same clone) -> 2102 passed, 21 deselected`
- `$ pytest -q -rsx (full, no marker filter) -> 21 skipped, each with a reason: 'psycopg not installed (the ledger extra)' x20, 'DATABASE_URL unset' x1`
- `$ grep -rn 'mark.skip\|mark.xfail' tests/ -> only tests/test_ledger.py:37-38 and tests/test_t4_ledger_live_path.py:636, all with reason=`

**codex: met.** Two consecutive unfiltered runs had identical outcomes across all 2,123 tests and zero xfails. Both runs explicitly skipped the same 21 PostgreSQL tests because DATABASE_URL was unset.

- `$ .venv/bin/python -m pytest -q -rsx --cov --cov-report=json:/tmp/te4-codex-coverage.json -> 2102 passed, 21 skipped in 206.02s (0:03:26)`
- `$ .venv/bin/python -m pytest -q -rsx --cov --cov-report=json:/tmp/te4-codex-coverage2.json -> 2102 passed, 21 skipped in 246.54s (0:04:06)`
- $ diff <(rg '^SKIPPED' /tmp/te4-codex-full1.log) <(rg '^SKIPPED' /tmp/te4-codex-full2.log) && echo 'Identical skipped tests and reasons' -> Identical skipped tests and reasons
- `tests/test_ledger.py:37@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_ledger.py:38@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_t4_ledger_live_path.py:636@b1e5d47f754d3526e47430eaba501c875322c344`

## TE8 (A): unmet

> Each numeric engine threshold is tested at the boundary: at, just inside and just outside the limit.

**claude: unmet.** Several thresholds have at/outside tests, and V2's band has full triples (tests/test_versions.py:114). V1's 9.5/10.5% entry-stop band and the 3% minimum distance lack at/inside/outside boundary tests.

- `risk_engine/versions.py@b1e5d47f754d3526e47430eaba501c875322c344: V1 entry_stop_band=(9.5, 10.5), min_stop_distance_pct=3`
- `$ grep -rn '"89.5"\|"90.5"\|"89.4"\|"90.6"' tests/*.py -> only tests/test_risk_engine_inputs.py:233, a payload builder, not a band check`
- `tests/test_risk_engine.py:224-237 tests stops at 2% and 4% only, never exactly 3%`
- `tests/test_risk_engine.py:129-135 tests the 20% cap at 200 (at) and 201 (outside) shares only, with no just-inside case`

**codex: unmet.** The v2 test checks the 7.50% endpoint but misses the adjacent refusal at 7.51%. A one-tick widening changed the decision and survived the entire offline suite.

- `risk_engine/versions.py:177@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:514@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_versions.py:115@b1e5d47f754d3526e47430eaba501c875322c344`
- With only the v2 upper stop-distance limit widened from 7.50% to 7.51%, the engine accepted a $92.49 stop on a $100 entry. $ .venv/bin/python -m pytest -q -m 'not integration' -> 2102 passed, 21 deselected in 250.25s (0:04:10)

## Top gaps (as reported by each grader)

**claude:**
- TE8: add at/just-inside/just-outside tests for V1's entry_stop_band (e.g. stops 89.4/89.5/89.6 and 90.4/90.5/90.6 at price 100); this is the only unmet criterion and would make the grade A
- TE8: add an exactly-3% stop-distance test (stop 97 at price 100) plus 96.99/97.01 for min_stop_distance_pct
- TE8: add a just-inside case (e.g. 199 shares, 19.9%) for the 20% max_position_pct cap, and equivalent triples for max_deployment_pct and the 60-second quote age

**codex:**
- TE8 — Add assertions at 7.49%, 7.50% and 7.51% for the v2 upper stop-distance limit, expecting approval, approval and refusal. Apply the same three-point check to each remaining numeric threshold.
