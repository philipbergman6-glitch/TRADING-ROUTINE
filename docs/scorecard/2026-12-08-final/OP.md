# OP: Operational reliability

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A-, Codex D)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| OP1 | C | met | met | — | **met** |
| OP2 | C | met | unmet | met | **met** |
| OP3 | B | met | met | — | **met** |
| OP4 | B | met | met | — | **met** |
| OP5 | B | met | met | — | **met** |
| OP6 | A | met | met | — | **met** |
| OP7 | A | unmet | unmet | — | **unmet** |
| OP8 | A | met | met | — | **met** |

Raw grader output: [claude](OP-claude.json), [codex](OP-codex.json), [tiebreak](OP-tiebreak.json).

## OP1 (C): met

> The system has run on a schedule in production (paper trading counts) for at least 30 days, shown by dated run artifacts in git history.

**claude: met.** Dated routine commits span 2026-04-30 to 2026-12-07 on 139 distinct dates, well over 30 days of scheduled paper runs. The checked-out HEAD 13fcbd0 has the same tree (09494c8) as 31a76b79.

- $ git log --format='%ad\|%s' --date=short --reverse \| grep -iE 'pre-market research\|EOD snapshot' \| head -3 -> '2026-04-30\|pre-market research 2026-04-30', '2026-05-01\|pre-market research 2026-05-01 (#2)', '2026-04-30\|EOD snapshot 2026-04-30'
- `$ git log ... \| grep -iE 'pre-market research\|EOD snapshot\|midday scan\|market-open' \| awk '{print date}' \| sort -u \| wc -l -> 139 distinct dates`
- `commit 13fcbd0 parent chain: 'Claude EOD snapshot 2026-12-07', 'Claude pre-market research 2026-12-07' (2026-12-07)`

**codex: met.** The cloud daily-summary routine left dated run artifacts on 40 distinct dates from October 12 through December 7.

- `6e172087819117ff67c4f0f7ecf7c00f308ab2ab state: daily-summary-20261012T201439Z-fe1f5e run-finish [skip ci]`
- `4549266cc1b7b9b74772427969afaa56426a415a state: daily-summary-20261207T200922Z-7bb834 run-finish [skip ci]`
- $ jq -s '[.[]\|select(.routine=="daily-summary" and .trigger=="cloud")\|.at[:10]]\|unique\|[first,last,length]' state/events.jsonl -> [   "2026-10-12",   "2026-12-07",   40 ]

## OP2 (C): met

> Each scheduled run leaves a machine-checkable record (start and finish, or equivalent) in the repo or its state store.

**claude: met.** Since 2026-10-12 every routine and every monitor run writes a parseable start and finish line to state/events.jsonl. Every actual monitor run in GitHub Actions has a matching record. Before that date, dated commit subjects serve as the record, and heartbeat.py checks them.

- `scripts/run_record.py:1-30@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (start/finish records of kind 'run' in the state store)`
- `state/events.jsonl:595@31a76b79c6cc463cde1a710b2a61447d0b28ff03 -> {"op":"finish","run":"protection-monitor-20261208T025041Z-71653d","outcome":"no-trade",...}`
- $ gh run list --workflow protection-monitor.yml (26 runs since 2026-11-06) compared with the protection-monitor starts in state/events.jsonl -> the host_ref run ids match one-to-one (e.g. 47974059170, 47428332034, 42283546787)
- `.github/workflows/protection-monitor.yml 'Run record start' / 'Run record finish' steps@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

**codex: unmet.** The November 12 market-open run has a start and no machine-checkable terminal outcome. The midday log explains the interruption in prose, while the recovery code still classifies the run as unfinished.

- $ python3 -c "import json; from scripts.run_record import fold; r=fold([json.loads(x) for x in open('state/events.jsonl')]); print(len(r), 'starts,', sum(x.ended_at is not None for x in r), 'finishes'); print([x.run for x in r if x.ended_at is None])" -> 226 starts, 225 finishes ['market-open-20261112T133336Z-668c3c']
- `state/events.jsonl:346@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `memory/TRADE-LOG.md:4731@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/rerun_routine.py:198@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

**tiebreak: met.** Met. Every scheduled job writes start and finish lines of kind 'run' to the committed state store: the five Claude routines and the GitHub Actions protection monitor. scripts/run_record.py fold reads and checks these lines, and the run-record tests pass. GitHub lists 26 protection-monitor runs since 2026-11-06, and every one has a matching record. The single start without a finish (market-open, 2026-11-12) is detected as unfinished, both by the fold and by rerun_routine.py, so that run left a checkable record too. Older protection-monitor runs (31 of 93 on GitHub) and the scheduled heartbeat watchdog have no run records. Those gaps fall under OP7 (record completeness over 30 days) and do not undo the per-run mechanism this C-bar criterion asks for.

- $ git diff --stat 31a76b79c6cc463cde1a710b2a61447d0b28ff03 HEAD -> (empty output; the clone HEAD 13fcbd0 has the same parents a12c3cc/36616a9 and the same tree as the graded SHA)
- scripts/run_record.py:9-14@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (a run is two `kind: "run"` lines in the committed state store: `op: "start"` and `op: "finish"`; a start without a finish is an unfinished run)
- scripts/run_record.py:64-78@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (ROUTINES = pre-market, market-open, midday, daily-summary, weekly-review, protection-monitor, drill)
- .github/workflows/protection-monitor.yml:82-112@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ('Run record start' step; 'Run record finish' step with `if: always() && steps.run_start.outcome == 'success'`; the job fails with exit 10 if the start record could not be written)
- routines/market-open.md:105@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and :383 (run_record.py start / finish); the same pair is in routines/pre-market.md:34/138, routines/midday.md:104/355, routines/daily-summary.md:32/117 and routines/weekly-review.md:31/160
- $ python3 -c "import json; from scripts.run_record import fold; r=fold([json.loads(x) for x in open('state/events.jsonl')]); print(len(r), 'starts,', sum(x.ended_at is not None for x in r), 'finishes'); print([x.run for x in r if x.ended_at is None])" -> 226 starts, 225 finishes / ['market-open-20261112T133336Z-668c3c']
- state/events.jsonl:595@31a76b79c6cc463cde1a710b2a61447d0b28ff03 -> {"kind":"run","op":"finish","run":"protection-monitor-20261208T025041Z-71653d","outcome":"no-trade",...}
- state/events.jsonl:346@31a76b79c6cc463cde1a710b2a61447d0b28ff03 -> start line for market-open-20261112T133336Z-668c3c (the one unfinished run). The fold shows it as unfinished, and memory/TRADE-LOG.md:4731@31a76b79c6cc463cde1a710b2a61447d0b28ff03 records the gap: 'recorded a start but no finish'
- `scripts/rerun_routine.py:198-208@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (a rerun reads unfinished runs from the records and returns status 'unfinished_run')`
- $ gh run list --workflow protection-monitor.yml --created '>=2026-11-06' (26 runs) compared with the protection-monitor host_ref ids in state/events.jsonl -> `comm -23` prints 0 GitHub runs without a record. Across all 93 GitHub runs, 31 have no record and none of the 62 recorded host_refs is missing from GitHub
- `$ python3 -m pytest -q tests/test_run_record.py -> 98 passed in 16.56s`

## OP3 (B): met

> Failures are loud: a failed or missing run triggers an alert, issue or notification through code the grader can cite, not just a log line.

**claude: met.** A missing routine commit or a missing or failed monitor run produces an email. If the email cannot be delivered, a GitHub issue is opened. This is code, not a log line.

- .github/workflows/heartbeat.yml@31a76b79c6cc463cde1a710b2a61447d0b28ff03: cron '45 22 * * 1-5' plus a workflow_run trigger on failure that calls scripts/email.sh 'WORKFLOW FAILED: ...', and a 'gh issue create' step titled 'ALERT PATH FAILED' when the alert path fails
- scripts/heartbeat.py:184@31a76b79c6cc463cde1a710b2a61447d0b28ff03 -> f"routine {routine}: no commit '...' on main" (missing-run detection); scripts/heartbeat.py:216 send_alert via scripts/email.sh
- `$ uv run --frozen pytest -q tests/test_heartbeat.py tests/test_run_record.py tests/test_protection_monitor.py -> 156 passed in 20.14s`

**codex: met.** The heartbeat emails missing routine commits and protection-check gaps. Watched workflow failures trigger an immediate email, and a failed alert path opens or updates a GitHub issue.

- `scripts/heartbeat.py:181@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/heartbeat.py:318@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alert_delivery.py:26@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/heartbeat.yml:58@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/heartbeat.yml:95@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## OP4 (B): met

> At least 3 production incidents are written up with root cause and the commit that fixed each.

**claude: met.** At least four production incidents are written up with a root cause, and each fix commit exists in history with a matching subject.

- README.md:48-58@31a76b79c6cc463cde1a710b2a61447d0b28ff03 incident A (routine edited the rulebook without a version bump) -> fix commit 445ff83 'feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)'
- README.md:60-71@31a76b79c6cc463cde1a710b2a61447d0b28ff03 incident B (cloud routines never called the engine) -> fix commit a9f1f5c 'fix(safety): implement 2026-09-17 audit findings'
- README.md:149-151@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ledger crash (PR #65 required Postgres, which the cloud lacks) -> commit ae380d5 'fix(ledger): make ledger optional so orders unblock'
- memory/WEEKLY-REVIEW.md:2366@31a76b79c6cc463cde1a710b2a61447d0b28ff03 root cause of the 11/30-12/04 EOD stoppage (11-27 early-close point mis-dated) -> commits fac240d (PR #233) and d482561 (PR #248)

**codex: met.** Three fixing commits document distinct production causes: bold P&L broke the October 15 dashboard parse, an unrecognized October 16 midday heading broke the brain index, and the November 27 early-close timestamp was assigned to Thanksgiving. The corresponding regression checks passed offline.

- `da3cb052b734982db2186df5d7f2847633a526a9 dashboard parser: tolerate bold around Portfolio-line values; add --parse gate to daily-summary`
- `tests/test_build_dashboard_data.py:55@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `f7b5be41ceffd459c0c84387730b5d805fe3ddcd Log-format gate in every routine; heartbeat stays green on an emailed miss`
- `tests/test_build_brain_index.py:277@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `621c92a76600bd86b2241cfea6254d847b983dbb Reconcile: date each history point by its Eastern session, not stamp minus one day`
- `tests/test_accounting.py:150@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## OP5 (B): met

> Runs are idempotent: re-running a step does not duplicate a broker mutation (the mechanism in code plus a test).

**claude: met.** A deterministic client order id for each intent, plus a lookup before each POST, makes reruns idempotent. Tests prove that no duplicate submission occurs for an entry, a stop replacement or a close.

- scripts/submit_entry.py:2-34@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (client_order_id derived from the intent id; a rerun looks up the existing attempt and reports already_submitted or already_filled)
- `tests/test_submit_entry.py:118@31a76b79c6cc463cde1a710b2a61447d0b28ff03 test_rerun_finds_the_earlier_buy_and_does_not_submit asserts broker.submitted == []`
- `tests/test_replace_stop.py:195 test_rerun_after_crash_post_cancel_resumes_without_duplicates`
- `$ uv run --frozen pytest -q tests/test_submit_entry.py tests/test_replace_stop.py tests/test_close_position.py -k 'rerun or resume' -> 16 passed, 98 deselected`

**codex: met.** The helpers resolve the existing intent or broker client order ID before submitting again. Offline tests verified that retries preserve an earlier buy, leave a completed exit alone, and place exactly one replacement stop after an interrupted cancel.

- `scripts/submit_entry.py:175@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/close_position.py:232@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replace_stop.py:307@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ python3 -m pytest -q tests/test_submit_entry.py::test_rerun_finds_the_earlier_buy_and_does_not_submit tests/test_close_position.py::test_repeated_close_after_a_filled_exit_is_complete_only_because_holdings_are_zero tests/test_replace_stop.py::test_rerun_after_crash_post_cancel_resumes_without_duplicates -> 3 passed in 1.90s

## OP6 (A): met

> A runbook covers the top failure modes (broker unavailable, missed run, unprotected position), and each entry names the script that carries out the recovery.

**claude: met.** All three required failure modes have entries, and each entry names recovery scripts that exist and implement the steps it cites.

- `docs/RUNBOOK.md:32-44@31a76b79c6cc463cde1a710b2a61447d0b28ff03 index table with a recovery script for each failure mode`
- docs/RUNBOOK.md:48 Broker unavailable -> alpaca.sh verify-account, coordinator.py recover, rerun_routine.py; :107 Missed scheduled run -> rerun_routine.py; :224 Unprotected position -> coordinator.py recover, replace_stop.py, close_position.py
- scripts/alpaca.sh:141@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'verify-account)' case; scripts/rerun_routine.py:8,39 handles protection-monitor via 'gh workflow run protection-monitor.yml --ref main -f dry_run=false'

**codex: met.** The runbook names executable recovery paths for all three failures. After a broker outage it verifies the account and settles interrupted intents, for a missed run it invokes the guarded rerun script, and for an uncovered position it specifies when to restore the stop or close the holding.

- `docs/RUNBOOK.md:75@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:141@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/coordinator.py:1363@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/RUNBOOK.md:131@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/rerun_routine.py:177@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/rerun_routine.py:238@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/RUNBOOK.md:260@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replace_stop.py:195@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_close_position.py:219@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## OP7 (A): unmet

> Over the last 30 calendar days before the graded SHA, every expected scheduled run has its record, or the gap is explained in an incident record.

**claude: unmet.** All five Claude routines have records on every weekday from 2026-11-09 to 2026-12-07. However, about 15 of the 16 expected monitor runs each weekday never ran and have no record. Those gaps are covered only by a general research note, not by incident records.

- `.github/workflows/protection-monitor.yml@31a76b79c6cc463cde1a710b2a61447d0b28ff03 cron '0,30 13-20 * * 1-5' (16 expected runs each weekday)`
- $ python3 script over state/events.jsonl, protection-monitor starts 2026-11-06..2026-12-08 -> 26 runs in total (about 1 per weekday); no monitor record dated 2026-11-23, 2026-11-30 or 2026-12-07
- `$ gh run list --workflow protection-monitor.yml -> the same 26 runs; the other cron slots produced no run`
- docs/research/0008-protection-monitor-cadence.md:15-17 (a generic, dated 2026-10-12 explanation of GitHub cron dropping slots; not an incident record for the gaps inside the window)
- `state/events.jsonl: market-open-20261112T133336Z-668c3c has a start and no finish; memory/TRADE-LOG.md:4731 notes it with no cause`

**codex: unmet.** November 8 through December 7 contained 336 configured weekday monitor slots and only 23 recorded scheduled monitor starts. For example, the adjacent monitor starts at December 1 03:39 UTC and December 2 11:39 UTC span every December 1 slot, and I found no incident record accounting for that gap.

- `.github/workflows/protection-monitor.yml:36@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ git blame -L 36,36 .github/workflows/protection-monitor.yml -> 419bd0d3 (philipbergman6-glitch 2026-09-20 13:15:13 +0300 36)     - cron: "0,30 13-20 * * 1-5"`
- $ jq -s '[.[]\|select(.routine=="protection-monitor" and .trigger=="schedule" and .at[:10]>="2026-11-08" and .at[:10]<="2026-12-07")]\|length' state/events.jsonl -> 23
- `state/events.jsonl:538@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `state/events.jsonl:550@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## OP8 (A): met

> Safety invariants (every position protected) are checked by a scheduled job that does not depend on the LLM.

**claude: met.** Position-protection coverage is checked by a scheduled GitHub Actions job that uses deterministic code only. The job really runs, but at about one run a day.

- .github/workflows/protection-monitor.yml@31a76b79c6cc463cde1a710b2a61447d0b28ff03 schedule cron '0,30 13-20 * * 1-5' running python3 scripts/protection_monitor.py --email
- scripts/protection_monitor.py:2,51-77@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'Independent protection monitor: runs without Claude'; imports only the stdlib, risk_engine and scripts modules; no anthropic or LLM import
- `scripts/protection_monitor.py:202 Plan(coverage=reconcile_protection(positions, orders, now))`
- `state/events.jsonl:594 protection-monitor start with "model_id":null,"model_source":"not-applicable","trigger":"schedule"`

**codex: met.** GitHub Actions schedules a Python monitor that reads positions and open orders directly. For each holding it compares held quantity with the remaining quantity of qualifying, unexpired protective stops and reports any mismatch without invoking an LLM.

- `.github/workflows/protection-monitor.yml:36@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/protection-monitor.yml:96@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/protection_monitor.py:197@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/monitor.py:95@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/reconciliation.py:75@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `state/events.jsonl:594@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## Top gaps (as reported by each grader)

**claude:**
- OP7: about 15 of the 16 expected protection-monitor cron runs each weekday, including whole days such as 2026-11-23, 2026-11-30 and 2026-12-07, have no run record and no incident record. To satisfy it, provision the dispatcher (ADR 0009) so the expected slots actually run, or write an incident record for each gap (and give the dead 11-12 market-open run a finish/incident record with its cause).
- OP8 (fragile): the invariant check is scheduled, but in practice it runs about once a day, late; a reliable intraday cadence would make this robust.
- OP2 (fragile): runs before 2026-10-12 have only dated commit subjects as their record; machine-checkable start/finish records begin with ADR 0012.

**codex:**
- OP2 determines the grade: only one of two C criteria is met. Record a terminal incident against the November 12 run ID and have recovery close future abandoned runs once their termination is confirmed.
- OP7 requires an accounting for each expected monitor slot. Link delayed runs to their intended slots and retain dated incident records identifying the slots that were missed.
