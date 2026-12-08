# 0012. Run records: two lines per run in the state store, written by the run itself

Date: 2026-10-12. Status: accepted. Resolves
[#108](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/108)
on map [#93](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/93).
Builds on ADR 0004 (store: append-only `state/events.jsonl` on `main`, push is
the compare-and-swap, fail closed) and ADR 0010 (read-only routines report in
their run record, never take the lease).

## Context

No run ID, model ID, commit or prompt hash is recorded per run
(`docs/STRATEGY-SPEC.md` §1: Model ID "Not recorded anywhere in the
repository"). Routines quote the `STRATEGY_VERSION` line into TRADE-LOG; the
monitor's JSON report carries `strategy_version` and is printed, not kept. A
scored segment needs the code, rulebook, instructions and model of every run
(`docs/PAPER-EXPERIMENT.md`), and "did the run happen and end" is today read
from commit subjects.

Facts this leans on:

- The writers are the five Claude routines (cloud copies in `routines/`, local
  copies in `.claude/commands/`; #78, which would merge them behind shared
  preflight and persist scripts, was open. *Update 2026-12-08:* #78 was closed as not
  planned on 2026-12-06; both copies stay) and the
  protection monitor on GitHub Actions.
- **No environment we run in is known to expose the model ID.** The cloud
  trigger pins `claude-opus-5` in the scheduler configuration (*update
  2026-12-08:* `claude-opus-5-5` since 2026-10-18, self-reported in the run
  records), outside the
  repo. A local Claude Code session exposes `CLAUDE_CODE_SESSION_ID` and
  `CLAUDE_EFFORT` but no model variable (checked 2026-10-12); the cloud
  environment is unverified. The model does know its own ID: the system prompt
  states it.
- The monitor's pushes with `GITHUB_TOKEN` trigger no workflow, and
  `dashboard.yml` regenerates `docs/dashboard/data.js` on pushes that change
  its inputs (`memory/**`, `data/broker/**`, its scripts), never on `state/**`
  (*Corrected 2026-12-08.*); the golden check requires data.js to reproduce exactly.

## Decision

### 1. Store: the intent store, not a second file

Run records are lines of `kind: "run"` in `state/events.jsonl`, written with
ADR 0004's protocol (`scripts/state_store.py`), commit subject
`state: <run id> run-start|run-finish [skip ci]`. One store means one fetch,
one validator and one replay for every reader, and a run's `intents` point at
lines in the same file.

### 2. Two lines per run

- **start**, before the run does anything else: `run`, `routine`, `trigger`,
  `code_sha`, `code_subject`, `code_dirty`, `rulebook_version`,
  `rulebook_sha256`, `rulebook_pinned`, `command_file`, `command_sha256`,
  `model_id`, `model_source`, `host_ref`.
- **finish**, at the end: `outcome`, `actions`, `refusals`, `incidents`,
  `intents`.

Start and end are the envelope `at` of each line. The run ID is
`<routine>-<YYYYMMDDTHHMMSSZ>-<6 hex>` and is also the line's `writer`. A start
with no finish is an **unfinished** run, shown as such: a crash cannot leave a
false "no-trade". Field rules worth stating:

- `code_subject` is kept beside `code_sha` because the cloud proxy rewrites
  SHAs; verification is by subject everywhere else too.
- `rulebook_pinned` records whether the file matches its pin. The record
  states the fact; `scripts/strategy_version.py` stays the gate.
- `command_file` is the instruction file the run follows (`routines/<r>.md`,
  `.claude/commands/<r>.md` or the monitor workflow), hashed per run. This
  replaces the spec's concatenated "prompt hash" for per-run provenance.
- `model_source` is one of `self-reported` (the agent passes the ID its system
  prompt states), `env:ANTHROPIC_MODEL` or `not-applicable` (the monitor runs
  no model). A self-reported ID is the best evidence available, and labelled
  as exactly that. (`unexposed`, a model run with a null ID, was removed
  2026-12-06: see the amendment below.)
- `trigger` is `cloud` or `local` for a Claude routine (a cloud run cannot
  tell its cron from "run now") and `schedule` or `workflow_dispatch` for the
  monitor. `host_ref` is `github-actions:<run id>/<attempt>` or
  `claude-code-session:<id>` when the environment provides one.
- `outcome` is derived, never chosen: `incident` if any incident, else
  `actions`, else `refused`, else `no-trade`. A line whose outcome
  contradicts its lists is malformed.

Every line has exactly its op's fields. A malformed line, a finish without a
start, a second start or finish, or a writer that is not the run ID is a hard
failure for every reader (`scripts/run_record.py fold`), the dashboard build
included. The writer validates against the stored lines before pushing, so
it cannot land one.

### 3. Writer: the run, through one helper

`scripts/run_record.py start|finish` is the only writer. `start` remembers the
run ID in the checkout's git directory (never committed, survives
`git reset --hard`), so `finish` names the same run. The routine files call
it directly, in both copies. (#78's shared preflight and persist scripts were
never built: closed as not planned on 2026-12-06. *Corrected 2026-12-08.*)

- **Claude routines**: start right after the sync, finish after the memory
  push is verified, and finish with an incident before any early STOP. Local
  copies pass `--local` (ADR 0004 §3's dedicated clone). If start fails,
  market-open and midday STOP (no mutation without the store, ADR 0004 §1);
  the read-only routines alert and continue unrecorded, because their log is
  still due and they change nothing.
- **Protection monitor**: start, monitor, finish from its JSON report. A
  failed start never blocks protection; the job fails afterwards with exit 10
  (the last step of `.github/workflows/protection-monitor.yml`)
  so the heartbeat sees it. A missing or unreadable report is recorded as the
  incident.

### 4. History is unprovenanced, never backfilled

Runs before the first run record have no record and get none. No model ID,
commit or hash is reconstructed from logs or git history: a backfilled line
would be indistinguishable from evidence. The dashboard and the glossary call
these runs **unprovenanced**.

### 5. Dashboard: a generated section, apart from the curated ones

`build_dashboard_data.py` emits `RUNS` (counts, outcomes, the 12 most recent
runs) between the generated `BOOK` and the curated block dated by
`ANALYSIS_ASOF`, and the page renders it as its own panel. Only runs whose
lines are dated before `LOG_ASOF` (the latest EOD snapshot, UTC dates) are
shown: every such line was on `main` when that log's rebuild ran, so monitor
records pushed afterwards cannot make the committed data.js stale. The cost
is a lag of at least one trading day.

### Refusal inputs (amended 2026-12-06, #255)

`refusals[]` is the routine's free text, so every golden-replay case for
`make demo` (#246) had to rebuild the gate's inputs from narrative logs. A
finish line now also carries `refusal_inputs`: one record per gate refusal
in the run, holding exactly what the gate judged — the proposal body, every
broker read through its `read` adapter with its answer (the quote and its timestamp among them), the
portfolio it judged, the gate's clock, the waiver, sector and engine
parameter set, the engine rules named, and the refusal text. The schema is in
`scripts/refusal_inputs.py`; `replay(record)` runs the same gate on the
record alone (no network, clock, store or SECTORS.json) to the same refusal.
The record is the proposed fixture shape for golden-replay cases (#254).

- **Who records.** The two gates: `validate_mutation.checked_mutation` (the
  path of `alpaca.sh` and of `submit_entry.py`, `replace_stop.py` and
  `close_position.py`) and `validate_order.py`. On a refusal each appends a
  line to `trading-routine-refusals.jsonl` in the checkout's git directory,
  tagged with the run `start` remembered there. No network and no store push
  in the gate; a refusal before the version binding or a broker read that
  exits records nothing.
- **Never changes a verdict.** Recording never raises: a failure prints
  `REFUSAL INPUTS NOT RECORDED` and the refusal stands. No started run (a
  manual `/trade`) means nothing is recorded.
- **Carried by the finish.** `finish` takes the run's valid lines (others are
  skipped with a warning), at most 20, writes them on the finish line, and
  clears the file after the push. A set the store would refuse is dropped
  with a warning rather than leaving the run unfinished. A run that dies
  before its finish loses its records with its outcome.
- **Optional field.** Finish lines from before this amendment have no
  `refusal_inputs`; readers treat it as empty. A present field is validated
  like every other run field and hard-fails when malformed.
- `refusals[]` is unchanged, so its readers (brain index, dashboard) are too.
  Records hold broker payloads and account figures, never credentials.
- **Limits.** A record is not keyed to a `refusals[]` line: the routine
  writes the text, the gate writes the record; they meet on the reason text
  and, for orders, the `client_order_id` in the body. The coordinator's
  `refused` intent lines are unchanged. A record over 64 KiB keeps
  everything but its reads and cannot be replayed. Version-binding refusals
  and the monitor's holds record nothing.

### Every model run names its model, and no gate runs before the start (amended 2026-12-06, #264)

Section 3 says a Claude routine starts its record "right after the sync" and
finishes with an incident "before any early STOP". The cloud copies of
market-open and midday did not do that: their strategy-version gate (ADR
0011) sat in the preamble, ahead of STEP 0b, and exited without a record.
Separately, the writer accepted a model run with no model, as `unexposed`.
Either way a model-driven run could leave no record of its model or
rulebook version.

**Incident: runs the gate stopped before their record (2026-10-13, 2026-10-16).**
`STRATEGY_VERSION` was unset in the cloud environment, so
`scripts/strategy_version.py` exited 5 and the runs stopped. Each one made no
broker call and logged its stop, and none has a start event:

| Run | Commit | Log |
|---|---|---|
| market-open 2026-10-13 | `049ad4e` 13:37Z | `memory/TRADE-LOG.md:3701`: "the routine's pre-STEP-0b gate fired and the run stopped before the run record" |
| market-open 2026-10-16 | `1f4bcbf` 13:37Z | `memory/TRADE-LOG.md:3813`: "No run record was started (the gate precedes STEP 0b)" |
| midday 2026-10-16 | `7981ec6` 17:11Z | `memory/TRADE-LOG.md:3826`: same text |

Other market-open and midday slots between the first run record (2026-10-12)
and 2026-10-19 also have no start event and no commit: midday 10-12 to 10-15
and market-open 10-14. The routine then committed only when a memory file
changed. So the repository cannot tell a run the gate stopped from a run that
never fired. They are reported here as gaps, not as runs. The market-open run
of 2026-10-12 (`5a9dfc0`, 13:39Z) came before run records merged (`df39494`,
15:17Z), so it is unprovenanced (section 4). Nothing is backfilled for any of
these runs.

**Decision.**

- **The start comes before every early-exit gate.** Cloud market-open and
  midday run the gate at a new STEP 0c, after STEP 0b. Its failure branch
  emails, then runs `run_record.py finish --incident "strategy version gate:
  <reason>"` (emailing `RUN RECORD FINISH FAILED` if that fails), then
  exits. The local copies already started first; their gate
  now finishes the record the same way. A halted run is a start and a finish
  with `outcome: incident`, and its start carries the model and rulebook
  fields. `tests/test_run_record.py` checks the order in all ten routine
  copies and the finish in all four gated ones.
- **A model run must name its model.** `run_record.py start` refuses (exit 2, nothing
  written) a Claude routine or drill that has neither `--model` nor
  `ANTHROPIC_MODEL`. The protection monitor still records `not-applicable`.
  `unexposed` is no longer a valid `model_source`. A `model_id` must look like
  an ID (`[A-Za-z0-9][A-Za-z0-9._:@/-]{0,99}`), so an unfilled
  `"<your model id>"` placeholder is refused too. Before this change every
  start line passed `--model` (all ten routine copies and `docs/DRILLS.md`),
  and no stored line used `unexposed`. On 2026-12-06 there were 160
  model-run starts on `main`, all `self-reported`, plus 61 monitor starts. On
  `drill-state` there were 4, all `self-reported`. So the stricter validator
  rejects no stored line.
- **Remaining gap.** A run whose start itself fails (store unavailable, or a
  rulebook with an unreadable version marker) still records nothing. It emails
  `RUN RECORD FAILED` and STOPs before any broker call, as section 3 requires.
  Recording a run needs the store. The sync failure in STEP 0 is the same
  case.

### A failed start still leaves its provenance (amended 2026-12-08, #315)

**Context.** The 2026-11-03 daily summary hit a store fetch timeout at its
start and carried on, as pre-market, daily-summary and weekly-review may
(they make no broker mutation). Its EOD entry said only "Run record
unavailable", so that run's model and rulebook version were lost. The
"Remaining gap" above was wrong on one point: only market-open and midday
STOP when the start fails.

**Decision.**

- `scripts/run_record.py start` builds and validates the start line before
  it opens the store. If opening, fetching or committing then fails (exit 10,
  or 2 when the store refuses the line), it saves a `Run provenance (no run
  record):` line in the checkout's git directory and prints it. The line holds
  the start's fields except the commit subject and host reference: run id,
  routine, trigger, code commit, rulebook version, hash and pin status,
  command file and hash, and model.
- The three routines that carry on paste that line as the last line of their
  dated entry (both copies). `run_record.py provenance --in <log>` exits 3
  until the log's last entry holds it; it runs beside the log-format gate,
  before the commit. `parse_provenance` reads the line back with the
  start-line checks.
- market-open and midday still STOP before any broker call and write no log
  entry; their `RUN RECORD FAILED` email carries the line.
- Section 4 stands: the line is written by the run itself, never
  reconstructed later. For 2026-11-03 the TRADE-LOG carries a dated
  correction that says what the record would have held. The rulebook
  version, rulebook hash and command hash are proven from git history; the
  model is not. Nothing was written to the store.

**Remaining gap.** A start refused before its provenance is known (no model
named, an unreadable rulebook, a missing command file) owes no line;
`run_record.py` prints the reason and exits 2. Provenance from a stopped
market-open or midday run reaches the email, not the repo.

### No routine carries on without its provenance (amended 2026-12-08, #324)

**Context.** After #315, a `run_record.py start` refused before its
provenance was known exited 2, the same code as a store that refused a known
line. The three read-only routines read "2" as "continue without a record",
and the provenance gate passed a log when nothing was owed. So a pre-market,
daily-summary or weekly-review run whose start never named a model, could not
read the rulebook or lacked its command file could still write and commit its
dated entry with no model or rulebook version anywhere in the repo. That is
the same loss as 2026-11-03, by a different cause (PL8, final grading pass 4).
The #315 "Remaining gap" above treated this as acceptable; it is not.

**Decision.** A routine carries on only once its model ID and rulebook
version are in the store or in a line the run itself printed.

- `run_record.py start` exits **4** (`no_provenance`) whenever it fails
  without a provenance line to print: no model named, a placeholder model, an
  unreadable rulebook or pin file, a missing or out-of-repo command file, an
  unknown routine, a missing or misspelt argument (argparse's own exit 2 is
  replaced for `start`), a git failure before the line is built, or an owed
  line it cannot read back. Exit 2 from `start` now comes only with a printed
  line (the store refused it), and so does exit 10. A failed start with no line is a misconfigured call or
  checkout, not a store outage, so every routine, read-only ones included,
  emails `RUN RECORD FAILED <routine> <date>` and STOPs: no log entry, no
  commit. The read-only copies carry on only on exit 10 or 2 *with* the
  printed line, so a failure no code anticipates also stops them.
- `start` also forgets the run an earlier start stored in this checkout
  before it can fail, as it already forgot an earlier owed line. A failed
  start never inherits another run's record, and `finish` (and the gates'
  refusal inputs) can no longer land on that earlier run.
- The provenance gate takes the routine: `run_record.py provenance --routine
  <r> --in <log>`. It exits 0 only when this checkout holds a stored start of
  `<r>` or the log's last entry holds the line `<r>`'s failed start printed.
  It exits 4 when neither exists (start never ran, or failed before its
  provenance was known), when the stored start or owed line belongs to
  another routine, or when the stored start is more than 12 hours old (an
  earlier run that never finished, not this one). The routine then STOPs before `git add`. The STOP rule in
  STEP 0b is prose, but this exit is a second check on the same rule, at the
  commit.
- market-open and midday already STOP on any failed start. Their copies now
  list `run_record.py` exit 4 next to 10 and 2.

**Trade-off.** A daily summary that STOPs on exit 4 writes no EOD snapshot
that day. The cause is a call or checkout fault that `rerun_routine.py
daily-summary` can rerun the same evening once fixed (docs/RUNBOOK.md, "Run
record start refused"). A snapshot whose model nobody can name is the worse
outcome: it is the 2026-11-03 gap again.

**Not changed.** Section 4 stands: the 2026-11-03 run's missing record is
history, and nothing backfills it. A model that skips both STEP 0b and the
gate is outside what a script can stop. The scheduled runs on `main` and the
heartbeat's missed-run check still catch a run that never recorded a start.

## Considered and rejected

- **A separate committed JSONL for runs.** A second file with the same
  protocol doubles the readers' work and splits run from intent for no gain.
- **The coordinator writes run records.** Read-only routines never reach the
  coordinator (ADR 0010 §5), and a run's start must land before it acts.
- **One line at the end of the run.** A run that dies leaves nothing, and
  "did not run" becomes indistinguishable from "died".
- **Read the model from the scheduler configuration.** Not reachable from the
  run, and it records what was configured, not what ran.
- **Show every run on the dashboard.** The golden check would fail after each
  monitor run, because nothing regenerates data.js on those pushes.

## Consequences

- Two `state:` commits per run: eight a trading day from the routines (ten on
  Fridays, with the weekly review; *corrected 2026-12-08* from "ten"), two per
  monitor run (up to about 32 monitor runs a day with the dispatcher and
  GitHub's own schedule both firing). At roughly 0.5 KB a line that is about
  40 KB a day, so ADR 0004's 5 MB revisit trigger is reached in roughly six
  months of trading; the revisit (or archiving old lines) is due before
  then, not a surprise. Each routine's
  memory push now always takes the rebase path once; that path is already in
  every routine.
- The model ID is only as good as the agent's report. If a model variable is
  ever exposed, `env:` takes it without a schema change.
- Read-only routines will add non-terminal intents and lease takeovers as
  incidents once the coordinator (#100) exists; the field is already there.
  *Update 2026-12-08:* it does; pre-market, daily-summary and weekly-review read
  `scripts/coordinator.py status` and record each unfinished intent.
- #78 was to move the start and finish calls into shared scripts and delete
  the `routines/` copies. *Update 2026-12-08:* #78 was closed as not planned; both
  copies stay and the wiring test checks both.
- `/trade` and `/conviction` are not runs of a routine and write no run
  record; adding one is a new routine name in `scripts/run_record.py`.
