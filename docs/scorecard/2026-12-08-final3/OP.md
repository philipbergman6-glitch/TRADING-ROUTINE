# OP: Operational reliability

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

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

**claude: met.** Routine commits by the Claude author run from 2026-04-30 to 2026-12-07, on 137 distinct dates, with one commit per scheduled routine per day (pre-market, market-open, midday, EOD). That is well over 30 days of scheduled paper runs.

- `$ git log --author=Claude --format='%ad' --date=short \| sort -u \| wc -l -> 137`
- $ git log --format='%ad %h %s' --date=short \| grep -iE 'pre-market\|EOD' \| tail -2 -> '2026-04-30 c9d1e40 Claude EOD snapshot 2026-04-30' ... '2026-04-30 a20f352 Claude pre-market research 2026-04-30'; newest: '2026-12-07 b18cda3 Claude EOD snapshot 2026-12-07'
- `state/events.jsonl:1@38209e98c871b68d3ff4ba4ac87500264166fd7e (daily-summary run start 2026-10-12, trigger cloud, paper endpoint)`

**codex: met.** Completed scheduler-triggered runs appear on 40 distinct UTC dates from October 12 through December 8. The checkout HEAD matches the prepared clone’s replacement for the requested SHA.

- `$ git rev-parse refs/replace/38209e98c871b68d3ff4ba4ac87500264166fd7e -> dda533494a504317523dcd4e685c547b49b1f68f`
- $ python3 -c "from pathlib import Path; from scripts.run_record import fold; from scripts.state_store import replay; r=fold(replay(Path('state/events.jsonl').read_text())); d=sorted({x.started_at[:10] for x in r if x.trigger=='schedule' and x.ended_at}); print(len(d), d[0], d[-1])" -> 40 2026-10-12 2026-12-08
- `7aebe3737738c8da4ccb149a13cc2b1b664d5b57 state: protection-monitor-20261012T213829Z-783273 run-finish [skip ci]`
- `9396123c60a5587d3b31145ad4d2d967c8f7ff25 state: protection-monitor-20261208T025041Z-71653d run-finish [skip ci]`

## OP2 (C): met

> Each scheduled run leaves a machine-checkable record (start and finish, or equivalent) in the repo or its state store.

**claude: met.** Each run writes machine-readable start and finish lines (run id, routine, code sha, rulebook hash, outcome) to the committed state store. The git commits are a second record.

- state/events.jsonl:1-2@38209e98c871b68d3ff4ba4ac87500264166fd7e ({"op":"start","run":"daily-summary-20261012T201439Z-fe1f5e",...} then {"op":"finish",...,"outcome":"incident"})
- `.github/workflows/protection-monitor.yml:86@38209e98c871b68d3ff4ba4ac87500264166fd7e (run_record.py start) and :107 (run_record.py finish, if: always())`
- $ python3 per-day fold of state/events.jsonl -> e.g. '2026-12-04 [daily-summary, market-open, midday, pre-market, protection-monitor, weekly-review]'; Counter kinds {'run': 451, 'lease': 74, 'intent': 70}
- `$ uv run --offline pytest -q tests/test_run_record.py ... -> 201 passed`

**codex: unmet.** The November 12 market-open run started, but the committed record has no terminal outcome. The recovery tool classifies that specific run as unfinished.

- $ python3 -c "from pathlib import Path; from scripts.run_record import fold; from scripts.state_store import replay; r=fold(replay(Path('state/events.jsonl').read_text())); print(len(r), 'runs;', sum(x.ended_at is not None for x in r), 'finished'); print([x.run for x in r if x.ended_at is None])" -> 226 runs; 225 finished ['market-open-20261112T133336Z-668c3c']
- `state/events.jsonl:346@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_rerun_routine.py:126@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**tiebreak: met.** Every scheduled routine (the five cloud routines and the protection-monitor cron) writes a start and a finish to the committed event store, and the finish is written on failure paths too. Folding the store gives 226 runs and 225 finished. The one run with no finish is still a machine-checkable record: a start with no finish is detected by code that a test covers, and RUNBOOK.md names the run. The heartbeat watchdog writes no run record of its own; it was not counted as a scheduled run of the system.

- $ git log -1 --format=%T 38209e98c871b68d3ff4ba4ac87500264166fd7e ; git log -1 --format=%T HEAD -> dc82300dca48c5bd91fe70b3b4b51ac7b8743881 (both). The clone's HEAD dda5334 has the same tree as the graded SHA
- state/events.jsonl:1@38209e98c871b68d3ff4ba4ac87500264166fd7e ({"kind":"run","op":"start","run":"daily-summary-20261012T201439Z-fe1f5e","routine":"daily-summary","trigger":"cloud","code_sha":"968c7f6...",...})
- `state/events.jsonl:2@38209e98c871b68d3ff4ba4ac87500264166fd7e ({"op":"finish","run":"daily-summary-20261012T201439Z-fe1f5e","outcome":"incident",...})`
- routines/market-open.md:105@38209e98c871b68d3ff4ba4ac87500264166fd7e (run_record.py start --routine market-open --trigger cloud) and :393 (run_record.py finish). The other cloud routines have the same start/finish pair: pre-market.md:34/138, midday.md:104/355, daily-summary.md:32/139, weekly-review.md:31/160
- `routines/market-open.md:119@38209e98c871b68d3ff4ba4ac87500264166fd7e (early-exit paths call run_record.py finish --incident)`
- .github/workflows/protection-monitor.yml:86@38209e98c871b68d3ff4ba4ac87500264166fd7e (run_record.py start) and :107 (run_record.py finish, if: always() && steps.run_start.outcome == 'success')
- `$ python3 -c "...fold(replay(Path('state/events.jsonl').read_text()))..." -> 226 runs; 225 finished ['market-open-20261112T133336Z-668c3c']`
- `$ python3 per-day fold of run starts -> first 2026-10-12, last 2026-12-08, 45 days; Counter({'run': 451, 'lease': 74, 'intent': 70})`
- tests/test_rerun_routine.py:126@38209e98c871b68d3ff4ba4ac87500264166fd7e (test_a_run_that_started_and_never_finished_is_refused_and_named: a start without a finish is detected as unfinished_run)
- `docs/RUNBOOK.md:265@38209e98c871b68d3ff4ba4ac87500264166fd7e (names market-open-20261112T133336Z-668c3c as having no finish line)`
- `$ uv run --offline pytest -q tests/test_run_record.py tests/test_rerun_routine.py -> 128 passed in 39.90s`

## OP3 (B): met

> Failures are loud: a failed or missing run triggers an alert, issue or notification through code the grader can cite, not just a log line.

**claude: met.** Missed runs and failed workflows trigger a delivery-checked email. If the email cannot be sent, a GitHub issue is opened instead. This is code that runs, not a log line.

- `scripts/heartbeat.py:369-374@38209e98c871b68d3ff4ba4ac87500264166fd7e (emails 'HEARTBEAT <date>: N missed expectation(s)' via send_alert -> email.sh)`
- .github/workflows/heartbeat.yml:24@38209e98c871b68d3ff4ba4ac87500264166fd7e (cron) and :60 (email 'WORKFLOW FAILED' on workflow_run failure) and :97 (gh issue create when the alert path fails)
- $ uv run --offline pytest -q tests/test_heartbeat.py ... -> 201 passed (includes test_missing_midday_and_eod_are_named, test_alert_failure_fails_the_job_even_when_only_issues_exist)
- `$ gh run list --workflow heartbeat.yml --limit 5 -> 'completed success heartbeat heartbeat main workflow_run 48042500184 17s 2026-12-08T10:42:44Z'`

**codex: met.** The heartbeat emails missing routine and monitor expectations. A failed watched workflow triggers an immediate email, and a failed alert path opens or updates a GitHub issue.

- `scripts/heartbeat.py:231@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/heartbeat.py:370@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alert_delivery.py:27@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/heartbeat.yml:60@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/heartbeat.yml:95@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## OP4 (B): met

> At least 3 production incidents are written up with root cause and the commit that fixed each.

**claude: met.** At least 4 production incidents (rulebook self-edit, engine bypass, ledger crash, mis-dated equity point) are written up with a root cause. Each names a fixing commit that exists and whose message matches the write-up.

- commit 445ff83: 'feat: pin the rulebook hash...' body: 'Rule 14 was added by the weekly review on 2026-09-25 (c92afde) without a bump, and MPC 2026-09-28 traded on it.'
- commit ae380d5: 'fix(ledger): make ledger optional so orders unblock' body: 'Root cause (confirmed): PR #65 made validate_order.py import psycopg at module load ... every order path crashed since 2026-09-10.'
- `commit a9f1f5c: 'fix(safety): implement 2026-09-17 audit findings' (incident B fix)`
- README.md:48-90@38209e98c871b68d3ff4ba4ac87500264166fd7e (incidents A, B, C with cause and fixing commit) and README.md:150-160 (ledger crash ae380d5; mis-dated history point fixed by PR #233/#248)
- memory/WEEKLY-REVIEW.md:2422@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Root cause: the 11/27 early-close portfolio-history point ... fixed by PR #233 + PR #248')

**codex: met.** Three fixing commits document separate production causes: an eager ledger dependency blocked cloud orders, a delayed heartbeat assessed the wrong date, and a run-finish push overtook dashboard publication. The first two have passing regression checks, and the dashboard workflow refetches, rebuilds and retries a rejected push.

- `ae380d526cddc3f2d08567691c76f2c5d4b9403b fix(ledger): make ledger optional so orders unblock; fix CI + dashboard`
- `scripts/validate_order.py:373@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `911d092a78286bb11480ad82219b13650ba05a64 fix(heartbeat): assess the session day when the cron fires past UTC midnight (#92)`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_t4_ledger_live_path.py::test_ledger_package_imports_without_psycopg tests/test_heartbeat.py::test_cron_delayed_past_utc_midnight_still_assesses_the_session_day -> 2 passed in 0.35s
- `46265184aec25bf203499d171e35b2301f22f3ca dashboard: rebuild on main's tip and retry the publish push (#165)`
- `.github/workflows/dashboard.yml:73@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## OP5 (B): met

> Runs are idempotent: re-running a step does not duplicate a broker mutation (the mechanism in code plus a test).

**claude: met.** Mutations are keyed by a client order id derived from the intent, and coordinator intents stop a re-run from repeating an action. Tests show a rerun does not post a second order.

- `scripts/submit_entry.py:2-12@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Submit an OTO entry idempotently ... client_order_id = the intent id')`
- `scripts/rerun_routine.py:6-52@38209e98c871b68d3ff4ba4ac87500264166fd7e (refuses a duplicate routine run: already_ran / unfinished_run)`
- tests/test_replace_stop.py:207-212@38209e98c871b68d3ff4ba4ac87500264166fd7e (test_rerun_after_crash_post_cancel_resumes_without_duplicates: second run -> 'already_replaced', len(posted)==1)
- `tests/test_coordinator.py:671 test_a_failed_lookup_after_the_post_never_frees_the_intent_and_the_rerun_does_not_buy_again`
- `$ uv run --offline pytest -q (those tests + tests/test_rerun_routine.py) -> 201 passed`

**codex: met.** Entry, close and stop-replacement helpers consult prior order identities and broker state before acting again. Offline reruns confirmed that a prior buy, a filled exit and an interrupted stop replacement each avoid a duplicate mutation.

- `scripts/submit_entry.py:193@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/close_position.py:236@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/replace_stop.py:304@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_submit_entry.py::test_rerun_finds_the_earlier_buy_and_does_not_submit tests/test_close_position.py::test_repeated_close_after_a_filled_exit_is_complete_only_because_holdings_are_zero tests/test_replace_stop.py::test_rerun_after_crash_post_cancel_resumes_without_duplicates -> 3 passed in 2.55s

## OP6 (A): met

> A runbook covers the top failure modes (broker unavailable, missed run, unprotected position), and each entry names the script that carries out the recovery.

**claude: met.** All three required failure modes have runbook entries that name existing recovery scripts. The options those entries cite (--after, --date, the monitor dispatch) exist in the code.

- `docs/RUNBOOK.md:49@38209e98c871b68d3ff4ba4ac87500264166fd7e '## Broker unavailable' -> alpaca.sh verify-account, coordinator.py recover, rerun_routine.py`
- `docs/RUNBOOK.md:108@38209e98c871b68d3ff4ba4ac87500264166fd7e '## Missed scheduled run' -> scripts/rerun_routine.py`
- `docs/RUNBOOK.md:300@38209e98c871b68d3ff4ba4ac87500264166fd7e '## Unprotected position' -> coordinator.py recover, replace_stop.py, close_position.py`
- `README.md:289@38209e98c871b68d3ff4ba4ac87500264166fd7e links docs/RUNBOOK.md`
- $ ls scripts/rerun_routine.py scripts/replace_stop.py scripts/doctor.py scripts/protection_monitor.py -> all present; grep rerun_routine.py -> '--after', '--date', 'dry_run=false' (line 93)

**codex: met.** The outage procedure verifies the broker account and runs coordinator recovery. The missed-run procedure names the relaunch script, and the unprotected-position procedure identifies when to restore the stop or close the position.

- `docs/RUNBOOK.md:36@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/RUNBOOK.md:40@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:143@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/coordinator.py:1363@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_rerun_routine.py::test_a_missed_claude_routine_opens_its_local_twin_for_the_owner tests/test_rerun_routine.py::test_a_missed_protection_monitor_is_dispatched_live_on_main tests/test_coordinator.py::test_crash_between_cancel_and_sell_restores_coverage_as_dead_restored -> 3 passed in 2.53s

## OP7 (A): unmet

> Over the last 30 calendar days before the graded SHA, every expected scheduled run has its record, or the gap is explained in an incident record.

**claude: unmet.** The Claude routines have records for almost every day, and the 11-12 market-open gap is explained. The protection monitor, however, is expected 16 times per weekday and recorded about once, with whole trading days missing. Docs/research/0008 describes the cadence problem in general, but no incident record covers each gap.

- $ python3 count of protection-monitor run starts per day in state/events.jsonl, 2026-11-09..2026-12-08 -> 1-2 per day (e.g. ('2026-12-01', 1), ('2026-12-02', 1)), none on 2026-11-23, 2026-11-30, 2026-12-07
- $ gh run list --workflow protection-monitor.yml --limit 8 -> runs at 2026-12-08T02:50Z, 2026-12-04T21:24Z, 2026-12-04T08:53Z ... about one a day, often outside the 13:00-20:30Z window
- `.github/workflows/protection-monitor.yml:36@38209e98c871b68d3ff4ba4ac87500264166fd7e cron "0,30 13-20 * * 1-5" (16 expected runs per weekday)`
- `memory/TRADE-LOG.md:4731@38209e98c871b68d3ff4ba4ac87500264166fd7e (the 2026-11-12 market-open start with no finish is explained)`

**codex: unmet.** Within the November 8–December 7 window, Monday December 7 alone had 16 configured monitor slots from 13:00 through 20:30 UTC and zero monitor starts in that interval. The next recorded start was at 02:50 UTC on December 8, and I found no dated incident record accounting for the missing slots.

- `.github/workflows/protection-monitor.yml:36@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ jq -rs '[.[] \| select(.kind=="run" and .op=="start" and .routine=="protection-monitor" and .at >= "2026-12-07T13:00" and .at < "2026-12-07T21:00")] \| length' state/events.jsonl -> 0
- `state/events.jsonl:594@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ jq -cs '[.[] \| select(.kind=="run" and .op=="finish" and .at >= "2026-12-07" and (.incidents\|length)>0)] \| length' state/events.jsonl -> 0`

## OP8 (A): met

> Safety invariants (every position protected) are checked by a scheduled job that does not depend on the LLM.

**claude: met.** A scheduled GitHub Actions job checks that every position has a protective stop (reconcile_protection), with no LLM involved, and it does run on its schedule. It runs far less often than its cron says, which counts against OP7.

- `.github/workflows/protection-monitor.yml:36@38209e98c871b68d3ff4ba4ac87500264166fd7e (cron schedule) and :96 (python3 scripts/protection_monitor.py --email)`
- scripts/protection_monitor.py:2@38209e98c871b68d3ff4ba4ac87500264166fd7e ('Independent protection monitor: runs without Claude'); imports at :51-77 are stdlib, risk_engine.reconciliation, and scripts only; grep anthropic/claude finds no client
- `$ gh run list --workflow protection-monitor.yml -> 'completed success protection-monitor live ... schedule 47974059170 2026-12-08T02:50:31Z'`
- `$ pytest tests/test_protection_monitor.py -> passed (within 201 passed)`

**codex: met.** The scheduled workflow invokes Python directly. For each position, reconciliation compares the held quantity with the remaining quantity on eligible, unexpired protective stops and reports any mismatch.

- `.github/workflows/protection-monitor.yml:36@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/protection-monitor.yml:96@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/protection_monitor.py:197@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/monitor.py:101@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/reconciliation.py:75@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_protection_monitor.py::test_uncovered_position_is_an_issue_not_an_action tests/test_protection_monitor.py::test_covered_book_with_nothing_due_is_a_no_op -> 2 passed in 0.73s

## Top gaps (as reported by each grader)

**claude:**
- OP7: the protection-monitor (16 expected runs per weekday) has about 1 recorded run a day and none on 2026-11-23, 11-30 and 12-07. To satisfy OP7, provision the Cloudflare dispatcher so every slot runs, or write a dated incident record for each missed slot or day in the 30-day window.
- OP8 (fragile): the LLM-free safety check is scheduled, but GitHub's cron fires it mostly outside market hours. A reliable trigger would make the invariant check meaningful during the session.
- OP2/OP7: the 2026-11-12 market-open run still has no finish line in state/events.jsonl. Closing it with run_record.py finish --incident would put the explanation in the machine-checkable store, not only in the trade-log prose.

**codex:**
- OP2 determines the letter grade. Record a machine-checkable terminal outcome for every started run, including an incident outcome when a worker dies. The November 12 market-open run remains open.
- OP7 requires a record or dated incident explanation for every expected slot in the 30-day window. Reconcile the monitor cron against actual runs and account for missing slots, including December 7.
