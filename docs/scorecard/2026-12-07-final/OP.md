# OP: Operational reliability

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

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

**claude: met.** Dated routine commits (pre-market, market-open, midday, daily-summary, weekly-review) run from 2026-04-30 to 2026-12-06 in git history, much more than 30 days of scheduled paper runs.

- `commit a20f352 (2026-04-30, author Claude): 'pre-market research 2026-04-30'`
- `$ git log --format='%ad' --date=short \| sort \| uniq -c -> commits on almost every weekday from 2026-06-09 through 2026-12-07`
- $ git log --since=2026-11-01 --format='%h %ad %an %s' \| grep -iE 'pre-market\|market-open\|midday\|summary' -> e.g. '0ef101d 2026-12-01 Claude state: pre-market-20261201T113304Z-eca45f run-finish [skip ci]', 'a17f159 2026-12-04 Claude state: weekly-review-20261204T210214Z-a5d884 run-finish [skip ci]'

**codex: met.** Cloud routine and scheduled monitor records span October 12 through December 4. Across that interval, the state store contains cloud or schedule starts on 42 distinct UTC dates.

- `6e172087819117ff67c4f0f7ecf7c00f308ab2ab — state: daily-summary-20261012T201439Z-fe1f5e run-finish [skip ci]`
- `4884da60c9f10dbdbef7bf887defe754d4d746c7 — state: daily-summary-20261204T200926Z-0fb30f run-finish [skip ci]`
- `state/events.jsonl:3@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `state/events.jsonl:580@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## OP2 (C): met

> Each scheduled run leaves a machine-checkable record (start and finish, or equivalent) in the repo or its state store.

**claude: met.** Each run writes JSON start and finish records, with run id, routine, outcome and incidents, to the committed state store.

- `state/events.jsonl:1@0017cfe5410be1bf2b587a163c5a440146e5fae4 (JSON record with kind 'run', op 'start', routine 'daily-summary', code_sha, rulebook_sha256)`
- `state/events.jsonl:2@0017cfe5410be1bf2b587a163c5a440146e5fae4 (op 'finish', outcome 'incident', incidents [...])`
- `.github/workflows/protection-monitor.yml:86@0017cfe5410be1bf2b587a163c5a440146e5fae4 (run_record.py start) and :107 (run_record.py finish)`
- `commit a17f159 'state: weekly-review-20261204T210214Z-a5d884 run-finish [skip ci]' (adds one line to state/events.jsonl)`

**codex: unmet.** The November 12 market-open run has a start and no machine-checkable terminal outcome. The midday log identified the interruption, but the state store still reports that run as unfinished.

- $ python3 -c "from scripts.run_record import fold; from scripts.state_store import replay; r=[x for x in fold(replay(open('state/events.jsonl').read())) if x.trigger in ('cloud','schedule')]; print(len(r),sum(x.ended_at is not None for x in r),[(x.run,x.outcome) for x in r if x.ended_at is None])" → 219 218 [('market-open-20261112T133336Z-668c3c', None)]
- `state/events.jsonl:346@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `memory/TRADE-LOG.md:4731@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**tiebreak: met.** Each scheduled run writes a structured start and finish record to the committed state store. All 61 GitHub scheduled monitor runs since run recording began (df39494, 2026-10-12) have records, and 218 of 219 scheduled or cloud runs have a finish. The one run without a finish still left a start record, and the next routine detected it as unfinished, which is the machine-checkable record the criterion asks for. Whether every gap is explained belongs to OP7, not OP2.

- state/events.jsonl:1@0017cfe5410be1bf2b587a163c5a440146e5fae4 (kind 'run', op 'start', run 'daily-summary-20261012T201439Z-fe1f5e', routine, trigger 'cloud', code_sha, rulebook_sha256, command_sha256, model_id)
- `state/events.jsonl:2@0017cfe5410be1bf2b587a163c5a440146e5fae4 (op 'finish' for the same run, outcome 'incident', incidents list)`
- scripts/run_record.py:9@0017cfe5410be1bf2b587a163c5a440146e5fae4 (a run is a start line and a finish line in the committed state store; a start with no finish marks an unfinished run), with commits at :440 (run-start) and :490 (run-finish)
- .github/workflows/protection-monitor.yml:86@0017cfe5410be1bf2b587a163c5a440146e5fae4 (run_record.py start) and :107 (run_record.py finish, if: always() && start succeeded)
- `commit a17f159 'state: weekly-review-20261204T210214Z-a5d884 run-finish [skip ci]' (adds 1 line to state/events.jsonl)`
- $ python3 -I -c "...fold(replay(open('state/events.jsonl').read()))... trigger in ('cloud','schedule')" → 219 218 [('market-open-20261112T133336Z-668c3c', None)]; Counter: protection-monitor/schedule 61, pre-market/cloud 40, daily-summary/cloud 39, market-open/cloud 36, midday/cloud 35, weekly-review/cloud 8
- $ gh run list --workflow protection-monitor.yml --limit 500 --event schedule --json createdAt --jq '[.[]\|select(.createdAt>="2026-10-12T20" and .createdAt<"2026-12-05")]\|length' → 61 (equal to the 61 protection-monitor schedule run records)
- `state/events.jsonl:346@0017cfe5410be1bf2b587a163c5a440146e5fae4 (start record of market-open-20261112T133336Z-668c3c, which has no finish)`
- `memory/TRADE-LOG.md:4731@0017cfe5410be1bf2b587a163c5a440146e5fae4 (the next routine flagged that this run had a start but no finish)`

## OP3 (B): met

> Failures are loud: a failed or missing run triggers an alert, issue or notification through code the grader can cite, not just a log line.

**claude: met.** A missing routine commit or a failed watched workflow triggers an email. If the email fails, a GitHub issue is opened (heartbeat.yml issue step).

- .github/workflows/heartbeat.yml:22@0017cfe5410be1bf2b587a163c5a440146e5fae4 (cron '45 22 * * 1-5'), plus the workflow_run trigger on failure of protection-monitor, dashboard-data or tests
- `.github/workflows/heartbeat.yml:75@0017cfe5410be1bf2b587a163c5a440146e5fae4 (python3 scripts/heartbeat.py)`
- `scripts/heartbeat.py:184@0017cfe5410be1bf2b587a163c5a440146e5fae4 ("routine {routine}: no commit ... on main")`
- `scripts/heartbeat.py:315@0017cfe5410be1bf2b587a163c5a440146e5fae4 (emails 'HEARTBEAT <date>: N missed expectation(s)' through send_alert)`
- `$ pytest tests/test_heartbeat.py ... -> included in '300 passed in 114.76s'`

**codex: met.** The heartbeat emails missing routine expectations, and a failed watched workflow triggers an immediate email. If the alert path fails, the workflow opens or updates a GitHub issue.

- `scripts/heartbeat.py:181@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/heartbeat.py:314@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alert_delivery.py:26@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:58@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:95@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## OP4 (B): met

> At least 3 production incidents are written up with root cause and the commit that fixed each.

**claude: met.** Four production incidents are written up with a root cause, and each fix commit exists in history: the rulebook self-edit, the engine that was never called, the fabricated daytrade count, and the DUK holiday EOD reconcile.

- `README.md:45-87@0017cfe5410be1bf2b587a163c5a440146e5fae4 (incidents A, B and C, each with cause and fix commit)`
- commit 445ff83 'feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)' (body: 'Rule 14 was added by the weekly review on 2026-09-25 (c92afde) without a bump, and MPC 2026-09-28 traded on it.')
- `commit a9f1f5c 'fix(safety): implement 2026-09-17 audit findings' (incident B fix)`
- `commit 8e9ae63 'routines: weekly-review and daily-summary take closed-trade stats from broker fills (#85)' (incident C fix)`
- memory/WEEKLY-REVIEW.md:2352@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Root cause: the 11/27 early-close portfolio-history point (stamped 22:00Z) was dated 11/26; fixed by PR #233 + PR #248')
- commit fac240d 'Merge pull request #233: NYSE holiday handling for EOD reconcile...'; commit d482561 'Merge pull request #248 from .../fix/session-equity-eastern-date'

**codex: met.** The fixing commits document three production causes: bold markup broke the October 15 dashboard parse, an unrecognized October 16 midday header blocked publication, and an early-close timestamp was assigned to Thanksgiving, stopping reconciliation. The regression checks for all three fixes passed.

- `da3cb052b734982db2186df5d7f2847633a526a9 — dashboard parser: tolerate bold around Portfolio-line values; add --parse gate to daily-summary`
- `f7b5be41ceffd459c0c84387730b5d805fe3ddcd — Log-format gate in every routine; heartbeat stays green on an emailed miss`
- `621c92a76600bd86b2241cfea6254d847b983dbb — Reconcile: date each history point by its Eastern session, not stamp minus one day`
- $ python3 -m pytest -q tests/test_build_dashboard_data.py::test_portfolio_line_tolerates_bold_wrapped_values tests/test_build_brain_index.py::test_every_log_writing_routine_runs_the_parse_gate_before_committing tests/test_reconcile_equity.py::test_black_friday_early_close_point_reconciles_to_its_own_session → 12 passed in 0.35s

## OP5 (B): met

> Runs are idempotent: re-running a step does not duplicate a broker mutation (the mechanism in code plus a test).

**claude: met.** Client order ids derived from the intent let a rerun find the earlier order instead of submitting again. Tests cover rerun without a duplicate for entry, stop replacement and close.

- `scripts/submit_entry.py:12@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('client_order_id = the intent id, then -r1 .. -r5')`
- `scripts/submit_entry.py:237@0017cfe5410be1bf2b587a163c5a440146e5fae4 (attempt = {**body, 'client_order_id': cid})`
- `tests/test_submit_entry.py:118@0017cfe5410be1bf2b587a163c5a440146e5fae4 (test_rerun_finds_the_earlier_buy_and_does_not_submit asserts broker.submitted == [])`
- `tests/test_replace_stop.py:195@0017cfe5410be1bf2b587a163c5a440146e5fae4 (test_rerun_after_crash_post_cancel_resumes_without_duplicates)`
- $ uv run --offline pytest -q tests/test_submit_entry.py tests/test_replace_stop.py tests/test_close_position.py tests/test_heartbeat.py tests/test_protection_monitor.py tests/test_run_record.py tests/test_rerun_routine.py -> '300 passed in 114.76s (0:01:54)'

**codex: met.** Entry and stop-replacement retries look up stable client order IDs before submitting. The close path checks the earlier fill and current holdings, and the offline tests confirm that repeating each operation avoids a duplicate mutation.

- `scripts/submit_entry.py:190@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replace_stop.py:307@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/close_position.py:255@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -m pytest -q tests/test_submit_entry.py::test_rerun_finds_the_earlier_buy_and_does_not_submit tests/test_replace_stop.py::test_rerun_after_crash_post_cancel_resumes_without_duplicates tests/test_close_position.py::test_repeated_close_after_a_filled_exit_is_complete_only_because_holdings_are_zero → 3 passed in 4.08s

## OP6 (A): met

> A runbook covers the top failure modes (broker unavailable, missed run, unprotected position), and each entry names the script that carries out the recovery.

**claude: met.** The runbook covers all three named failure modes, plus others. Each entry names a recovery script, and each named script exists.

- `docs/RUNBOOK.md:36@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Broker unavailable -> alpaca.sh verify-account, coordinator.py recover, rerun_routine.py)`
- `docs/RUNBOOK.md:37@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Missed scheduled run -> rerun_routine.py)`
- `docs/RUNBOOK.md:39@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Unprotected position -> coordinator.py recover, replace_stop.py, close_position.py)`
- `$ ls scripts -> rerun_routine.py, coordinator.py, replace_stop.py, close_position.py, alpaca.sh all present`

**codex: met.** For broker outages the runbook names account verification and coordinator recovery. For missed runs it names rerun_routine.py, and for uncovered positions it identifies the applicable restore, replacement, or close command.

- `docs/RUNBOOK.md:36@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/RUNBOOK.md:127@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/RUNBOOK.md:242@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:143@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coordinator.py:1363@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 -m pytest -q tests/test_coordinator.py::test_crash_between_cancel_and_sell_restores_coverage_as_dead_restored tests/test_rerun_routine.py::test_a_missed_claude_routine_opens_its_local_twin_for_the_owner tests/test_rerun_routine.py::test_a_missed_protection_monitor_is_dispatched_live_on_main → 3 passed in 4.13s

## OP7 (A): unmet

> Over the last 30 calendar days before the graded SHA, every expected scheduled run has its record, or the gap is explained in an incident record.

**claude: unmet.** Window 2026-11-07..2026-12-07. Method: grouped every run record in state/events.jsonl by day and routine, for the five Claude routines and protection-monitor. The Claude routines are nearly complete. The scheduled protection-monitor has 0–2 records a day against 16 expected, with none on 11-23 or 11-30, and no incident record explains these gaps. The 11-12 market-open has no finish record and is only cited as a runbook example.

- `.github/workflows/protection-monitor.yml:36@0017cfe5410be1bf2b587a163c5a440146e5fae4 (cron '0,30 13-20 * * 1-5', i.e. 16 scheduled runs per weekday)`
- $ python3 -I (count protection-monitor run-start records per day in state/events.jsonl) -> [('2026-11-09', 1), ('2026-11-10', 1), ..., ('2026-11-20', 1), ('2026-11-24', 2), ..., ('2026-12-04', 2)]; no records at all on 2026-11-23 or 2026-11-30
- `$ grep -n market-open-20261112 state/events.jsonl -> only line 346, op 'start'; no finish record`

**codex: unmet.** November 7 through December 6 contained 20 weekdays, giving 320 scheduled protection-monitor slots under the UTC cron. Only 23 monitor runs have records, and the committed incident records do not account for the missing slots.

- `.github/workflows/protection-monitor.yml:36@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ git show 6eb8de1:.github/workflows/protection-monitor.yml \| rg 'cron: "' →     - cron: "0,30 13-20 * * 1-5"`
- $ python3 -c "import json; from collections import Counter; rows=map(json.loads,open('state/events.jsonl')); print(Counter(e['op'] for e in rows if e['kind']=='run' and e['run'].startswith('protection-monitor-') and '2026-11-07'<=e['at'][:10]<='2026-12-06'))" → Counter({'start': 23, 'finish': 23})

## OP8 (A): met

> Safety invariants (every position protected) are checked by a scheduled job that does not depend on the LLM.

**claude: met.** A GitHub Actions cron runs a deterministic Python protection check that reconciles coverage and fixes gaps. It makes no LLM call. Records in state/events.jsonl show it ran in production.

- `.github/workflows/protection-monitor.yml:36@0017cfe5410be1bf2b587a163c5a440146e5fae4 (scheduled cron)`
- `.github/workflows/protection-monitor.yml:96@0017cfe5410be1bf2b587a163c5a440146e5fae4 (python3 scripts/protection_monitor.py --email)`
- scripts/protection_monitor.py:64-77@0017cfe5410be1bf2b587a163c5a440146e5fae4 (imports only risk_engine.monitor, risk_engine.reconciliation and repo scripts; no LLM client)
- `$ grep -nE 'anthropic\|claude\|openai' scripts/protection_monitor.py -> no matches`

**codex: met.** GitHub Actions invokes the Python monitor directly. It reads positions and open orders, totals the qualifying unexpired stop quantity for each position, and flags any mismatch without invoking an LLM.

- `.github/workflows/protection-monitor.yml:36@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/protection-monitor.yml:96@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/protection_monitor.py:197@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/monitor.py:95@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/reconciliation.py:74@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_protection_monitor.py:63@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## Top gaps (as reported by each grader)

**claude:**
- OP7: scheduled protection-monitor runs (16 per weekday by cron) mostly have no run record over 2026-11-07..12-07 (0–2 a day, none on 11-23 and 11-30), and nothing explains the gap. To satisfy it, record every expected run, or define the expected schedule to match what actually runs (the dispatcher slots) and write incident records for the misses.
- OP7: market-open-20261112T133336Z-668c3c has a start record but no finish. To satisfy it, close it with run_record.py finish --incident, or add an incident record explaining the gap.
- OP4 (strengthening only): incidents are spread across README and WEEKLY-REVIEW and cite PR numbers. A dedicated incidents log, with root cause and fix SHA per entry, would make the evidence easier to verify.

**codex:**
- OP2 is the grade-limiting gap. Close the November 12 run with a machine-checkable incident outcome and ensure interrupted runs receive a terminal record.
- OP7 requires a record or a dated incident explanation for every expected monitor slot across the 30-day window. Reconcile the cron schedule against recorded runs and account for each gap.
