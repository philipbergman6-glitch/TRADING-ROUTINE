# OP: Operational reliability

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** Routine commits authored by Claude land at consistent scheduled times (about 11:3xZ) every weekday from June to December 2026, which is more than 5 months of dated scheduled runs in git history. Note: HEAD was 63a0317, which has the same tree and parents as b1e5d47, so the content is identical.

- $ git log --format='%ad\|%s' --date=format:%Y-%m \| grep -iE 'pre-market research\|EOD snapshot' \| cut -d'\|' -f1 \| sort \| uniq -c -> 29 2026-06, 45 2026-07, 41 2026-08, 45 2026-09, 44 2026-10, 41 2026-11, 6 2026-12
- `93b1392 (2026-08-17 11:39:31 +0000, author Claude): 'pre-market research 2026-08-17'`
- `e3d8370 (2026-11-05 11:35:36 +0000, author Claude): 'pre-market research 2026-11-05'`
- `5aefc80 (2026-12-08 11:33:32 +0000, author Claude): 'pre-market research 2026-12-08'`
- `.github/workflows/protection-monitor.yml:36@b1e5d47f754d3526e47430eaba501c875322c344 cron "0,30 13-20 * * 1-5"`

**codex: met.** Dated paper-trading artifacts and 43 distinct dates with completed cloud runs establish more than 30 days of scheduled operation.

- `9ab07b90b65eb566738011d302c14815ce794736 EOD snapshot 2026-10-12`
- `b18cda3b451be7d3509764e6101c5e92613a848b EOD snapshot 2026-12-07`
- $ python3 -c 'import json; from scripts.run_record import fold; runs=[r for r in fold(list(map(json.loads,open("state/events.jsonl")))) if r.trigger=="cloud" and r.ended_at]; days=sorted({r.started_at[:10] for r in runs}); print(len(runs),"finished cloud runs on",len(days),"dates from",days[0],"to",days[-1])' -> 162 finished cloud runs on 43 dates from 2026-10-12 to 2026-12-08

## OP2 (C): met

> Each scheduled run leaves a machine-checkable record (start and finish, or equivalent) in the repo or its state store.

**claude: met.** Every run since 2026-10-12 writes a JSON start line and a finish line to the committed state store. The one unfinished run is detectable by machine.

- `state/events.jsonl:1@b1e5d47f754d3526e47430eaba501c875322c344 {"kind":"run",..."op":"start","run":"daily-summary-20261012T201439Z-fe1f5e",...}`
- `state/events.jsonl:2@b1e5d47f754d3526e47430eaba501c875322c344 {"kind":"run",..."op":"finish",..."outcome":"incident"...}`
- $ python3 -I -c '<count run ops in state/events.jsonl>' -> Counter({('run','start'): 227, ('run','finish'): 226, ...}); unfinished ['market-open-20261112T133336Z-668c3c']
- `scripts/run_record.py:1@b1e5d47f754d3526e47430eaba501c875322c344 (start/finish run records, ADR 0012)`

**codex: unmet.** The November 12 market-open run has a start and no machine-checkable terminal outcome. The midday entry documents the interruption, but the committed record still folds to an unfinished run.

- `state/events.jsonl:346@b1e5d47f754d3526e47430eaba501c875322c344`
- `memory/TRADE-LOG.md:4731@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -c 'import json; from scripts.run_record import fold; runs=fold(list(map(json.loads,open("state/events.jsonl")))); print([(r.run,r.outcome,r.ended_at) for r in runs if r.ended_at is None]); print(sum(r.ended_at is not None for r in runs),"finished of",len(runs))' -> [('market-open-20261112T133336Z-668c3c', None, None)] 226 finished of 227

**tiebreak: met.** The repo checkout was at 63a0317 (same tree, no diff), so I checked out b1e5d47 before grading. Each scheduled run writes start and finish lines to the committed state store: 227 starts and 226 finishes. All 61 protection-monitor runs that GitHub Actions launched since 2026-10-12 match a record. The one unfinished run shows up when the records are read back. The only run with no store record is the 2026-11-03 daily summary, lost to a store timeout. That run still left a dated commit (87d2c6e) and a log entry saying the record was unavailable. It is one equivalent-record exception out of about 227 runs, so this C-bar criterion is met. Runs before 2026-10-12 have no store records, so coverage counts from that date.

- state/events.jsonl:1@b1e5d47f754d3526e47430eaba501c875322c344 {"kind":"run","at":"2026-10-12T20:14:39+00:00",..."op":"start","run":"daily-summary-20261012T201439Z-fe1f5e","routine":"daily-summary","trigger":"cloud","code_sha":"968c7f6b...",...}
- state/events.jsonl:2@b1e5d47f754d3526e47430eaba501c875322c344 {"kind":"run","at":"2026-10-12T20:19:15+00:00",..."op":"finish","run":"daily-summary-20261012T201439Z-fe1f5e","outcome":"incident",...}
- $ python3 -I -c '<Counter of (kind,op) over run events in state/events.jsonl>' -> Counter({('run', 'start'): 227, ('run', 'finish'): 226}); runs without a finish: ['market-open-20261112T133336Z-668c3c'] (state/events.jsonl:346, a start record with no finish, so the death is itself machine-detectable)
- $ python3 -I - <per-day count of run starts by routine> -> each weekday from 2026-10-19 to 2026-12-07 has pre-market, market-open, midday and daily-summary records (e.g. '2026-11-20 {pre-market: 1, market-open: 1, midday: 1, daily-summary: 1, protection-monitor: 1, weekly-review: 1}'); only one gap: 2026-11-03 has no daily-summary record
- routines/market-open.md:105@b1e5d47f754d3526e47430eaba501c875322c344 python3 scripts/run_record.py start --routine market-open --trigger cloud (same start call at routines/pre-market.md:34, midday.md:104, daily-summary.md:32, weekly-review.md:31; finish at market-open.md:393, midday.md:355, daily-summary.md:140, pre-market.md:139, weekly-review.md:161)
- .github/workflows/protection-monitor.yml:86@b1e5d47f754d3526e47430eaba501c875322c344 python3 scripts/run_record.py start --routine protection-monitor; :107 finish with if: always() && steps.run_start.outcome == 'success'; :108-112 fails the job with exit 10 when the start could not be recorded
- $ gh run list --workflow protection-monitor.yml -L 200 --json ... \| python3 -I - <match every GitHub run since the first record to a protection-monitor start record within 20 min> -> 61 gh runs since first record; 62 records; unmatched: 0
- memory/TRADE-LOG.md:4439@b1e5d47f754d3526e47430eaba501c875322c344 '... Run record unavailable (store fetch timed out; alert emailed).' (the one missing 2026-11-03 daily-summary record); $ git show -s 87d2c6e -> 2026-11-03T20:12:09Z EOD snapshot 2026-11-03; memory/TRADE-LOG.md:5487@b1e5d47f754d3526e47430eaba501c875322c344 confirms no start line exists for that run
- `memory/TRADE-LOG.md:4731@b1e5d47f754d3526e47430eaba501c875322c344 'run market-open-20261112T133336Z-668c3c recorded a start but no finish'`

## OP3 (B): met

> Failures are loud: a failed or missing run triggers an alert, issue or notification through code the grader can cite, not just a log line.

**claude: met.** A missing or failed run triggers a delivery-verified email. A failed alert path opens a GitHub issue. Both paths are in code, not just a log line.

- scripts/heartbeat.py:370@b1e5d47f754d3526e47430eaba501c875322c344 if report["issues"] and not args.no_email: body = f"HEARTBEAT {today}: ... missed expectation(s)" ... send_alert(body)
- .github/workflows/heartbeat.yml:24@b1e5d47f754d3526e47430eaba501c875322c344 cron "45 22 * * 1-5" plus workflow_run on protection-monitor/dashboard-data/tests failure
- `.github/workflows/heartbeat.yml:97@b1e5d47f754d3526e47430eaba501c875322c344 gh issue create ... when the alert path itself failed`
- $ uv run --offline --frozen pytest -q tests/test_heartbeat.py ... -> 181 passed (includes test_missing_midday_and_eod_are_named, test_alert_failure_fails_the_job_even_when_only_issues_exist)

**codex: met.** The heartbeat emails missing routine expectations, and a failed watched workflow triggers a separate email. If alert delivery fails, the workflow opens or updates a GitHub issue.

- `scripts/heartbeat.py:230@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/heartbeat.py:374@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alert_delivery.py:27@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/heartbeat.yml:60@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/heartbeat.yml:97@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ python3 -m pytest -q tests/test_heartbeat.py tests/test_protection_monitor.py tests/test_rerun_routine.py -> 101 passed in 5.38s`

## OP4 (B): met

> At least 3 production incidents are written up with root cause and the commit that fixed each.

**claude: met.** At least four production incidents are written up with a root cause, each in the commit that fixed it and in the handoff doc.

- da3cb05 'dashboard parser: tolerate bold around Portfolio-line values...' body: 'The 2026-10-15 EOD snapshot bolded its Day P&L value, which the PORTFOLIO regex rejected: dashboard-data and tests failed on f7bde99 ... the 2026-10-16 pre-market STOPPED'
- f7b5be4 'Log-format gate in every routine...' body: 'plain "Midday" is an unknown kind and the build hard-fails by design, so every memory/** push after it ... failed dashboard-data and tests'
- 4626518 'dashboard: rebuild on main's tip and retry the publish push (#165)' body: 'the workflow's push built on the triggering commit was rejected as non-fast-forward on the last two routine pushes'
- `docs/PROJECT-STATUS.md:430@b1e5d47f754d3526e47430eaba501c875322c344 incident write-up added in fix commit da3cb05`
- docs/PROJECT-STATUS.md:362@b1e5d47f754d3526e47430eaba501c875322c344 EOD reconcile root cause (Alpaca stamps 11-27 early close) fixed by PR #233/#248 (fac240d, d482561)

**codex: met.** Three writeups match their fixing diffs. A weekly review edited the rulebook and prompted hash pinning, unattended order paths omitted validation and prompted an adapter-level gate, and a mandatory ledger dependency blocked orders until the unconfigured path became optional.

- `README.md:48@b1e5d47f754d3526e47430eaba501c875322c344`
- `c92afdeb9af51e7e3aac70a84c8efdf0745f87bb weekly review 2026-09-25`
- `445ff83845f72b72c08288ae7952dc7a106a3e36 feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)`
- `README.md:63@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ git grep -l validate_order a9d41b0 -- routines .claude -> a9d41b0:.claude/commands/trade.md`
- `a9f1f5c1d2e8da655e5395167819570eff7bf34e fix(safety): implement 2026-09-17 audit findings`
- `README.md:156@b1e5d47f754d3526e47430eaba501c875322c344`
- `memory/TRADE-LOG.md:2789@b1e5d47f754d3526e47430eaba501c875322c344`
- `ae380d526cddc3f2d08567691c76f2c5d4b9403b fix(ledger): make ledger optional so orders unblock; fix CI + dashboard`

## OP5 (B): met

> Runs are idempotent: re-running a step does not duplicate a broker mutation (the mechanism in code plus a test).

**claude: met.** Deterministic client order ids plus a broker lookup make reruns resume instead of duplicating, and the tests that cover this pass.

- scripts/submit_entry.py:190@b1e5d47f754d3526e47430eaba501c875322c344 if res.live or res.filled: raise Outcome(EXIT_OK, 'already_filled'/'already_submitted') (client_order_id = intent id)
- `scripts/replace_stop.py:16@b1e5d47f754d3526e47430eaba501c875322c344 'Submit the replacement with client_order_id rs-<old id>'`
- `tests/test_submit_entry.py:118@b1e5d47f754d3526e47430eaba501c875322c344 test_rerun_finds_the_earlier_buy_and_does_not_submit asserts broker.submitted == []`
- tests/test_replace_stop.py:207@b1e5d47f754d3526e47430eaba501c875322c344 test_rerun_after_crash_post_cancel_resumes_without_duplicates asserts len(b.posted()) == 1
- $ uv run --offline --frozen pytest -q tests/test_submit_entry.py tests/test_replace_stop.py tests/test_heartbeat.py tests/test_protection_monitor.py tests/test_rerun_routine.py -> 181 passed in 60.83s

**codex: met.** Retries resolve the original intent using stable broker client order IDs and current holdings. Offline tests confirmed that an ambiguous buy, an interrupted stop replacement, and a repeated close each avoid a duplicate mutation.

- `scripts/submit_entry.py:191@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/close_position.py:270@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/replace_stop.py:305@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_coordinator.py:717@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -m pytest -q tests/test_submit_entry.py::test_unknown_outcome_after_submit_is_exit_8_and_rerun_resolves_it tests/test_replace_stop.py::test_rerun_after_crash_post_cancel_resumes_without_duplicates tests/test_close_position.py::test_repeated_close_after_a_filled_exit_is_complete_only_because_holdings_are_zero -> 3 passed in 5.91s

## OP6 (A): met

> A runbook covers the top failure modes (broker unavailable, missed run, unprotected position), and each entry names the script that carries out the recovery.

**claude: met.** All three named failure modes have entries that name recovery scripts, and I confirmed those scripts and subcommands exist.

- docs/RUNBOOK.md:49@b1e5d47f754d3526e47430eaba501c875322c344 '## Broker unavailable' -> scripts/alpaca.sh verify-account, scripts/coordinator.py recover (line 84), scripts/rerun_routine.py (line 94)
- `docs/RUNBOOK.md:108@b1e5d47f754d3526e47430eaba501c875322c344 '## Missed scheduled run' -> scripts/rerun_routine.py (line 137)`
- docs/RUNBOOK.md:300@b1e5d47f754d3526e47430eaba501c875322c344 '## Unprotected position' -> coordinator.py recover, replace_stop.py, close_position.py (lines 326-327)
- `scripts/coordinator.py:1352@b1e5d47f754d3526e47430eaba501c875322c344 choices=("status", "recover")`
- `scripts/rerun_routine.py:8@b1e5d47f754d3526e47430eaba501c875322c344 'python3 scripts/rerun_routine.py protection-monitor'`

**codex: met.** The broker-outage entry verifies the account and reconciles interrupted work. The missed-run entry invokes the guarded rerun script, and the unprotected-position entry identifies when to restore the stop or close the position.

- `docs/RUNBOOK.md:76@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/RUNBOOK.md:135@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/RUNBOOK.md:336@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/RUNBOOK.md:343@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:141@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/coordinator.py:1368@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_rerun_routine.py:186@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_coordinator.py:411@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_close_position.py:239@b1e5d47f754d3526e47430eaba501c875322c344`

## OP7 (A): unmet

> Over the last 30 calendar days before the graded SHA, every expected scheduled run has its record, or the gap is explained in an incident record.

**claude: unmet.** Every Claude routine has a record in the window, and the 11-12 unfinished market-open is explained in memory/TRADE-LOG.md:4731. But the protection-monitor cron expects 16 runs per weekday, only about 1 per day ran, and whole days (11-23, 11-30, 12-07) have no monitor record. The only explanation is a general research doc, not a per-gap incident record.

- $ python3 -I -c '<per-weekday run starts 2026-11-08..2026-12-08 from state/events.jsonl>' -> 2026-11-23 Mon {'pre-market':1,'market-open':1,'midday':1,'daily-summary':1} (no protection-monitor); same for 2026-11-30 and 2026-12-07
- `$ gh run list --workflow protection-monitor.yml -L 200 (filtered to window) -> 24 runs; state/events.jsonl protection-monitor starts in window -> 24`
- `.github/workflows/protection-monitor.yml:36@b1e5d47f754d3526e47430eaba501c875322c344 cron "0,30 13-20 * * 1-5" (16 expected runs per weekday)`
- `$ grep incidents in run finishes on 2026-11-23/11-30/12-07 for 'monitor\|protection' -> no output`

**codex: unmet.** November 8 through December 7 contained 336 configured weekday monitor slots and only 23 recorded scheduled starts. The cadence investigation explains an earlier period, and no incident record accounts for the outstanding slots in this window.

- `.github/workflows/protection-monitor.yml:36@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 -c 'import json; from datetime import date,timedelta; a=date(2026,11,8); b=date(2026,12,8); rows=list(map(json.loads,open("state/events.jsonl"))); w=sum((a+timedelta(days=i)).weekday()<5 for i in range((b-a).days)); print(w*16, "cron slots;", sum(r.get("routine")=="protection-monitor" and r.get("trigger")=="schedule" and str(a)<=r["at"][:10]<str(b) for r in rows), "scheduled starts")' -> 336 cron slots; 23 scheduled starts
- `state/events.jsonl:562@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/research/0008-protection-monitor-cadence.md:20@b1e5d47f754d3526e47430eaba501c875322c344`

## OP8 (A): met

> Safety invariants (every position protected) are checked by a scheduled job that does not depend on the LLM.

**claude: met.** A scheduled GitHub Actions job runs a deterministic coverage check on every position, with no LLM dependency. Its cadence is unreliable (see OP7).

- .github/workflows/protection-monitor.yml:36@b1e5d47f754d3526e47430eaba501c875322c344 cron "0,30 13-20 * * 1-5" running python3 scripts/protection_monitor.py --email (line 96)
- `scripts/protection_monitor.py:202@b1e5d47f754d3526e47430eaba501c875322c344 Plan(coverage=reconcile_protection(positions, orders, now))`
- $ grep -n '^import\\|^from' scripts/protection_monitor.py -> only stdlib, risk_engine.*, scripts.* imports; grep anthropic\|claude\|perplexity\|openai -> only docstring 'runs without Claude'
- `$ gh run list --workflow protection-monitor.yml -L 5 -> 'completed success protection-monitor live ... schedule ... 2026-12-08T02:50:31Z'`

**codex: met.** The scheduled workflow invokes Python directly. It reads positions and open orders, checks each holding against the remaining quantity of valid protective stops, and reports coverage mismatches without an LLM call.

- `.github/workflows/protection-monitor.yml:36@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/protection-monitor.yml:96@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/protection_monitor.py:197@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/monitor.py:101@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/reconciliation.py:43@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/reconciliation.py:76@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_protection_monitor.py:70@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:563@b1e5d47f754d3526e47430eaba501c875322c344`

## Top gaps (as reported by each grader)

**claude:**
- OP7: protection-monitor cron slots (16 per weekday) mostly never ran, and whole days (2026-11-23, 11-30, 12-07) have no monitor record. To meet it, provision the Cloudflare dispatcher (or another reliable scheduler) so every slot leaves a run record, or commit a dated incident record for each missed slot or day in the 30-day window.

**codex:**
- OP2 determines the letter grade because it is a C criterion. Persist a terminal incident linked to the abandoned November 12 run and ensure interrupted runs receive a machine-checkable outcome.
- OP7 requires an accounting for every expected monitor slot. Reconcile the schedule against actual runs and retain dated incident records identifying any missed slots.
