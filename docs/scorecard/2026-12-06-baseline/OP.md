# OP: Operational reliability

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: B**  (grade computed from criteria: Claude B-, Codex D)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| OP1 | C | met | met | — | **met** |
| OP2 | C | met | unmet | met | **met** |
| OP3 | B | met | met | — | **met** |
| OP4 | B | unmet | met | met | **met** |
| OP5 | B | met | met | — | **met** |
| OP6 | A | unmet | unmet | — | **unmet** |
| OP7 | A | unmet | unmet | — | **unmet** |
| OP8 | A | met | met | — | **met** |

Raw grader output: [claude](OP-claude.json), [codex](OP-codex.json), [tiebreak](OP-tiebreak.json).

## OP1 (C): met

> The system has run on a schedule in production (paper trading counts) for at least 30 days, shown by dated run artifacts in git history.

**claude: met.** Dated routine commits from scheduled paper-trading runs cover more than seven months of git history (2026-04-30 to 2026-12-06), well past 30 days.

- $ git log --format='%ad %s' --date=short \| grep -Ei 'market-open\|pre-market\|midday\|daily-summary\|eod' \| awk '{print $1}' \| sort -u \| sed -n '1p;$p' -> 2026-04-30 / 2026-12-06 (139 distinct dates with routine commits)
- `commit a20f352 (2026-04-30): 'pre-market research 2026-04-30'`
- `commit 0988692 (2026-12-04): 'market-open no-trade 2026-12-04'`
- `state/events.jsonl: run start/finish records from 2026-10-12 to 2026-12-06 (441 run events), e.g. writer 'daily-summary-20261012T201439Z-fe1f5e'`

**codex: met.** The paper-account protection monitor recorded 61 scheduled starts on 39 distinct UTC dates. Git history contains its finish records at both ends of that period.

- $ jq -sr '[.[] \| select(.kind=="run" and .op=="start" and .trigger=="schedule")] \| [length, (map(.at[0:10])\|unique\|length), first.at, last.at] \| @tsv' state/events.jsonl -> 61	39	2026-10-12T21:38:29+00:00	2026-12-04T21:24:40+00:00
- `7aebe3737738c8da4ccb149a13cc2b1b664d5b57 state: protection-monitor-20261012T213829Z-783273 run-finish [skip ci]`
- `2eeb0c3a42ec30d903b0e7ae4478e9dc049958e0 state: protection-monitor-20261204T212440Z-0d5554 run-finish [skip ci]`

## OP2 (C): met

> Each scheduled run leaves a machine-checkable record (start and finish, or equivalent) in the repo or its state store.

**claude: met.** Each run writes machine-readable start and finish JSON lines (run id, routine, code SHA, outcome) to the committed state store. One run (Nov 12 market-open) has a start but no finish; the mechanism itself exists and is applied to every routine.

- `scripts/run_record.py:312@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (def start) and :338 (def finish)`
- `.github/workflows/protection-monitor.yml:82@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (run_record.py start --routine protection-monitor), :103 (finish)`
- `$ python3 parse of state/events.jsonl -> Counter({'run': 441, 'lease': 74, 'intent': 70}); only start without finish: market-open-20261112T133336Z-668c3c`
- `$ git log: 4003c5e 'state: market-open-20261204T133316Z-6db8ca run-start' / fa0f1a0 '... run-finish'`

**codex: unmet.** The November 12 market-open run has a start but no machine-checkable terminal outcome. The weekly review identifies the same run as unfinished.

- $ python3 -c "from pathlib import Path; from scripts.state_store import replay; from scripts.run_record import fold; runs=fold(replay(Path('state/events.jsonl').read_text())); print(len(runs), sum(r.ended_at is not None for r in runs), [r.run for r in runs if r.ended_at is None])" -> 221 220 ['market-open-20261112T133336Z-668c3c']
- `state/events.jsonl:346@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `6a137d10fc7c86e987e0353aacedd5c1a8d88874 state: market-open-20261112T133336Z-668c3c run-start [skip ci]`
- `memory/WEEKLY-REVIEW.md:2021@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: met.** All six scheduled routines and the protection monitor write start and finish events to the committed state store (state/events.jsonl), and a fold parses these records. 220 of 221 runs have both start and finish. The one start-only run (11-12 market-open) is visible as unfinished through the same parse, which is what makes the record machine-checkable. The records begin on 2026-10-12, when run_record.py was added in df39494. Earlier runs have no records, but the criterion asks whether the mechanism leaves a record for each run, and the current mechanism does.

- scripts/run_record.py:312@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (def start: writes a kind=run op=start event with run id, routine, trigger, code_sha, rulebook and command hashes and model_id to the state store via store.commit, intent="run-start")
- scripts/run_record.py:338@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (def finish: writes op=finish with outcome, actions, refusals, incidents, intents; store.commit intent="run-finish")
- .github/workflows/protection-monitor.yml:82@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (run_record.py start --routine protection-monitor), :103 (finish runs under if: always() && steps.run_start.outcome == 'success'), and a later step fails the job with exit 10 if start failed
- $ python3 -I -c "...fold(replay(Path('state/events.jsonl').read_text()))..." -> 221 220 ['market-open-20261112T133336Z-668c3c']; Counter({'protection-monitor': 61, 'daily-summary': 41, 'pre-market': 40, 'market-open': 36, 'midday': 35, 'weekly-review': 8}); outcomes Counter({'no-trade': 142, 'refused': 34, 'incident': 28, 'actions': 16, None: 1})
- state/events.jsonl:346@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (op=start for market-open-20261112T133336Z-668c3c with no matching finish; a fold of the store flags it, so the gap can be detected by machine)
- `4003c5e state: market-open-20261204T133316Z-6db8ca run-start [skip ci] / fa0f1a0 state: market-open-20261204T133316Z-6db8ca run-finish [skip ci]`
- $ grep -rln run_record routines .claude -> routines/{pre-market,market-open,midday,daily-summary,weekly-review}.md and .claude/commands/* all call run_record.py

## OP3 (B): met

> Failures are loud: a failed or missing run triggers an alert, issue or notification through code the grader can cite, not just a log line.

**claude: met.** A missing routine or a failed workflow triggers an email from the scheduled heartbeat. If the alert path itself fails, a GitHub issue is opened. This is code, not just a log line.

- `scripts/heartbeat.py:164-166@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (for each expected routine, issue 'routine X: no commit ... on main')`
- `scripts/heartbeat.py:264@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (emails 'HEARTBEAT ... missed expectation(s)')`
- .github/workflows/heartbeat.yml: workflow_run trigger on failed protection-monitor/dashboard-data/tests emails 'WORKFLOW FAILED', and on failure() opens a GitHub issue via 'gh issue create'
- $ python3 -m pytest -q tests/test_drills.py tests/test_heartbeat.py tests/test_protection_monitor.py tests/test_coordinator.py tests/test_run_record.py -> 170 passed in 76.96s

**codex: met.** The daily heartbeat detects missing routine commits and calls the email script. A failed watched workflow also triggers email, and a failed alert path can open or update a GitHub issue.

- `scripts/heartbeat.py:164@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/heartbeat.py:264@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alert_delivery.py:25@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/heartbeat.yml:58@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/heartbeat.yml:88@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## OP4 (B): met

> At least 3 production incidents are written up with root cause and the commit that fixed each.

**claude: unmet.** Only one production incident is written up with both a root cause and the fix (cited as PR numbers). The other candidates are audit or drill defects, or have no fixing commit. Fewer than 3 qualify.

- $ grep -rn -i 'root cause' (excluding data.js/index.json) -> one incident write-up with root cause and fix: memory/WEEKLY-REVIEW.md:2336 (11-27 point mis-dated; 'fixed by PR #233 + PR #248')
- `memory/TRADE-LOG.md:5342 'Root cause: no EOD snapshot since 2026-11-27' (no fixing commit named)`
- docs/adr/0006-recovery-exit-codes-derive-from-broker-coverage.md:13 describes an audit-found defect (V1-FOUNDATION defect 2), not a production incident with a fix commit

**codex: met.** Three fixing commits document distinct production incidents and their causes. A delayed heartbeat assessed the wrong UTC day, a run-record push raced dashboard publication, and an early-close timestamp assigned Black Friday equity to Thanksgiving.

- `911d092a78286bb11480ad82219b13650ba05a64 fix(heartbeat): assess the session day when the cron fires past UTC midnight (#92)`
- `tests/test_heartbeat.py:94@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `46265184aec25bf203499d171e35b2301f22f3ca dashboard: rebuild on main's tip and retry the publish push (#165)`
- `.github/workflows/dashboard.yml:50@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `621c92a76600bd86b2241cfea6254d847b983dbb Reconcile: date each history point by its Eastern session, not stamp minus one day`
- `risk_engine/accounting.py:126@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_accounting.py:106@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: met.** This verdict counts a fix commit's message as an incident write-up. Each of the three commits names a live production failure, with a dated run or session, gives its root cause, and is itself the commit that fixed it. I checked that each fix exists at the graded SHA, and two of them (heartbeat, accounting) have regression tests. The third incident also has a separate write-up in memory/WEEKLY-REVIEW.md that states its root cause and names the fixing PRs (#233, #248), which resolve to merge commits fac240d and d482561. The verdict depends on that reading. If OP4 requires write-ups outside commit messages that name each fixing commit, only one qualifies and OP4 would be unmet. No dedicated incident-record directory exists.

- 911d092a78286bb11480ad82219b13650ba05a64 fix(heartbeat): assess the session day when the cron fires past UTC midnight (#92). Body: "The 22:45Z cron fired at 2026-09-30T01:34Z (run 36655781159). heartbeat.py took \"today\" from the UTC date, assessed 09-30 before anything had run, and emailed four false misses." Regression test at tests/test_heartbeat.py:94@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (test_cron_delayed_past_utc_midnight_still_assesses_the_session_day)
- 46265184aec25bf203499d171e35b2301f22f3ca dashboard: rebuild on main's tip and retry the publish push (#165). Body: "...the workflow's push built on the triggering commit was rejected as non-fast-forward on the last two routine pushes and data.js stayed at 2026-10-12." Fix present at .github/workflows/dashboard.yml:50@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (fetch/reset to origin/main, rebuild, up to 5 attempts)
- 621c92a76600bd86b2241cfea6254d847b983dbb Reconcile: date each history point by its Eastern session, not stamp minus one day. Body: "The 2026-11-27 early close (22:00Z same day) was shifted to 11-26, which SIP cannot price, so daily-summary stopped 11-30..12-06." Fix at risk_engine/accounting.py:126@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, test at tests/test_accounting.py:106@8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- memory/WEEKLY-REVIEW.md:2336@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (incident write-up: "Root cause: the 11/27 early-close portfolio-history point (stamped 22:00Z) was dated 11/26; fixed by PR #233 + PR #248"). $ git log --oneline --grep='#233\\|#248' -> d482561 Merge pull request #248 ... fix/session-equity-eastern-date; fac240d Merge pull request #233
- docs/PROJECT-STATUS.md:79@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (further write-up of a production incident with cause and fix: the 10-15 EOD bold value broke the PORTFOLIO regex and failed runs 38800828297/38800828500; this one names the failing commit f7bde99 but not the fixing commit)

## OP5 (B): met

> Runs are idempotent: re-running a step does not duplicate a broker mutation (the mechanism in code plus a test).

**claude: met.** Mutations go through recorded intents with deterministic client order IDs. A re-run adopts the existing order rather than duplicating it, and passing tests cover this.

- `scripts/submit_entry.py:10@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (one intent named en-<YYYYMMDD>-<SYMBOL>, deterministic client order id)`
- `scripts/submit_entry.py:138@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (a rerun returns already_filled/already_submitted instead of posting again)`
- `tests/test_drills.py:76@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_drill_cross_midnight_retry_adopts_the_lost_entry_instead_of_buying_again -> PASSED`
- `tests/test_coordinator.py:158@8d548a53cd20ce6a3aa08e2deae1350e0db675ff test_lost_response_404_then_422_on_repost_adopts_the_order (in the 170 passed run)`

**codex: met.** The helpers look up existing broker attempts by stable client order ID. Offline tests confirmed that retrying a buy, a completed close, or an interrupted stop replacement avoids a duplicate mutation.

- `scripts/execution_identity.py:120@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/submit_entry.py:137@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/close_position.py:180@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/replace_stop.py:219@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ pytest -q tests/test_submit_entry.py::test_rerun_finds_the_earlier_buy_and_does_not_submit tests/test_close_position.py::test_repeated_close_after_a_filled_exit_is_complete_only_because_holdings_are_zero tests/test_replace_stop.py::test_rerun_after_crash_post_cancel_resumes_without_duplicates -> 3 passed in 3.31s

## OP6 (A): unmet

> A runbook covers the top failure modes (broker unavailable, missed run, unprotected position), and each entry names the script that carries out the recovery.

**claude: unmet.** DRILLS.md is a catalogue of fault-injection drills, not a runbook organised by failure mode. It names coordinator.py recover for an unprotected position, but no script that recovers from a missed run or from the broker being unavailable.

- `$ grep -rli 'runbook' . -> only ARCHITECTURE.md, docs/PROJECT-STATUS.md, docs/DRILLS.md, tests/test_drills.py, docs/RUBRIC.md`
- docs/DRILLS.md catalogue rows 6 (missing history: 'Buy refused with exit 4') and 9 (missed monitor: heartbeat exit 5) at 8d548a53cd20ce6a3aa08e2deae1350e0db675ff name detection or refusal only, no recovery script

**codex: unmet.** The crash-after-cancel drill names a working stop-restoration command. The broker-outage entry ends at refusal, and the missed-monitor entry invokes a diagnostic heartbeat without naming a recovery command.

- `docs/DRILLS.md:65@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/coordinator.py:674@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/DRILLS.md:68@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/DRILLS.md:71@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/heartbeat.py:259@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/protection_monitor.py:162@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## OP7 (A): unmet

> Over the last 30 calendar days before the graded SHA, every expected scheduled run has its record, or the gap is explained in an incident record.

**claude: unmet.** In the 30 days before the graded SHA, the Nov 12 market-open run has no finish record, and protection-monitor has no records on Nov 23 or Nov 30. No incident record explains these gaps. Missing EOD snapshots for 11-30..12-03 are explained, but the gaps above are not.

- $ python3 parse of state/events.jsonl per weekday 2026-11-06..2026-12-05 -> 'nofinish market-open-20261112T133336Z-668c3c'; 2026-11-23 and 2026-11-30 have no protection-monitor run
- $ python3 count of protection-monitor starts per day -> 1-2 per day (e.g. ('2026-11-16', 1)) against a schedule of every 30 min, 13-20 UTC (.github/workflows/protection-monitor.yml:34)
- `$ grep -rn '2026-11-12\|11-23\|11-30' docs/PROJECT-STATUS.md memory/... -> no incident record explaining these gaps`

**codex: unmet.** November 6 through December 5 had 336 configured weekday monitor slots and 25 recorded monitor starts. No start fell in the December 1 scheduled window, and I found no dated incident explaining that gap; the daily-summary incident that day concerns equity reconciliation.

- `.github/workflows/protection-monitor.yml:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ jq -sr '[.[] \| select(.kind=="run" and .op=="start" and .routine=="protection-monitor" and .at>="2026-11-06" and .at<"2026-12-06")] \| length' state/events.jsonl -> 25
- $ jq -sr '.[] \| select(.kind=="run" and .op=="start" and .routine=="protection-monitor" and .at>="2026-11-30" and .at<"2026-12-03") \| .at' state/events.jsonl -> 2026-12-01T03:39:18+00:00 2026-12-02T11:39:31+00:00
- `state/events.jsonl:547@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## OP8 (A): met

> Safety invariants (every position protected) are checked by a scheduled job that does not depend on the LLM.

**claude: met.** A scheduled GitHub Actions job runs plain Python to check that positions are covered, without calling the LLM. CI history confirms it ran live on schedule.

- `.github/workflows/protection-monitor.yml:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff cron '0,30 13-20 * * 1-5' runs scripts/protection_monitor.py`
- scripts/protection_monitor.py:2@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'Independent protection monitor: runs without Claude and without the ledger.'; grep for anthropic/llm in the script finds nothing else
- $ gh run list --workflow protection-monitor.yml -L 8 -> {"conclusion":"success","createdAt":"2026-12-04T21:24:35Z","displayTitle":"protection-monitor live","event":"schedule"} ...

**codex: met.** The scheduled GitHub Actions job invokes Python directly. It reads positions and open orders, totals the valid protective quantity for each position, and reports any mismatch without an LLM call.

- `.github/workflows/protection-monitor.yml:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/protection-monitor.yml:92@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/protection_monitor.py:157@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/monitor.py:80@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/reconciliation.py:40@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/reconciliation.py:70@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_protection_monitor.py:46@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## Top gaps (as reported by each grader)

**claude:**
- OP4: write up at least 3 production incidents, each with a root cause and the SHA of the commit that fixed it (only the 11-27 reconcile incident qualifies now).
- OP7: explain every gap in the last 30 days in an incident record (Nov 12 market-open has no finish line; no protection-monitor records on Nov 23 and Nov 30), or make the runs reliable.
- OP6: add a runbook organised by failure mode (broker unavailable, missed run, unprotected position), each entry naming the script that carries out the recovery.

**codex:**
- OP2 — Record a terminal outcome for interrupted runs. An independent check that closes stale starts as interrupted would cover the November 12 failure and satisfy the remaining C criterion.
- OP6 — Add runbook entries naming the scripts and verification steps for resuming after a broker outage and recovering a missed scheduled run.
- OP7 — Reconcile expected schedule slots against committed run records and attach a dated incident to every uncovered interval.
