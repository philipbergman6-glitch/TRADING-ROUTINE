# Runbook

What to do when something fails, organised by failure mode. Each entry gives
three things:

- **Detect**: the alert, exit code or issue that fires.
- **Recover**: the command to run, and the script that carries it out.
- **Verify**: how to tell that the recovery worked.

`docs/DRILLS.md` proves these paths by inducing each fault on purpose. This
page is for the day a fault happens unplanned.

"Recover" here means the operator's step. **Recovery** in `CONTEXT.md` is
narrower: the coordinator settling unfinished intents
(`coordinator.py recover`), which is one of the steps below.

## Before you run anything

- Run commands from the main checkout. Its `scripts/_env.sh` loads the broker
  and email credentials, and every script sources it. Never print the values.
- Mutation helpers run from a development checkout carry the
  `TRADING_STATE_STORE=local` prefix, so their state goes through the dedicated
  clone and not this checkout's origin (ADR 0004 section 3;
  `.claude/commands/*.md`). Each shell call is fresh, so put the prefix on
  every call.
- Every recovery goes back through the gates. The coordinator, the mutation
  gate and the version binding still judge each mutation, and none of them
  has an override.
- Each script lists its exit codes in its header. `--help` prints them for the
  Python scripts.

## Index

| Failure mode | First signal | Recovery script |
|---|---|---|
| [Broker unavailable](#broker-unavailable) | helper exit 4; monitor exit 4 → `WORKFLOW FAILED: protection-monitor` email | `alpaca.sh verify-account`, then `coordinator.py recover`, `rerun_routine.py` |
| [Missed scheduled run](#missed-scheduled-run) | `HEARTBEAT <date>: N missed expectation(s)` email | `rerun_routine.py <routine or protection-monitor>` |
| [Outside the session window](#outside-the-session-window) | `SESSION CLOCK REFUSED <routine> <date>` email; heartbeat line `cloud triggers: set for UTC-5 but New York is on UTC-4` | owner moves the trigger, then `rerun_routine.py <routine> --after <run id>` |
| [Run started, never finished](#run-started-never-finished) | `rerun_routine.py` exit 3 `unfinished_run` | `run_record.py --local finish --run <id>`, then `rerun_routine.py --after <id>` |
| [Run record start refused](#run-record-start-refused) | `RUN RECORD FAILED <routine> <date>` email; `run_record.py` exit 4 `no_provenance` | fix the call or the checkout, then `rerun_routine.py <routine>` |
| [Unprotected position](#unprotected-position) | monitor or helper exit 8; `UNPROTECTED <SYM>` email | `coordinator.py recover`, `replace_stop.py`, `close_position.py` |
| [Stale quote](#stale-quote) | exit 3 `quote must be no more than 60 seconds old` | rerun the same `submit_entry.py` command |
| [Rulebook pin mismatch](#rulebook-pin-mismatch) | `strategy_version.py` exit 5; helpers refuse `version_binding_refused`; monitor exit 6 | fix the variable or the rulebook, then `strategy_version.py` |
| [Trading halted by the routine push guard](#trading-halted-by-the-routine-push-guard) | `WORKFLOW FAILED: routine-push-guard` email; `strategy_version.py` exit 5 `TRADING HALTED …` | review the commit, then `routine_push_guard.py --local clear` |
| [Secret scan blocked a push](#secret-scan-blocked-a-push) | `SECRET SCAN BLOCKED <routine> <date>` email; `scan_staged.sh` exit 1 or 3 | remove the secret, or restore the scanner download; then `rerun_routine.py` |
| [Ledger down](#ledger-down) | `validate_order.py` exit 6 `LEDGER FAIL: …` | `validate_order.py` once the database is back |
| [Alert delivery unverified or failed](#alert-delivery-unverified-or-failed) | issue `ALERT DELIVERY UNVERIFIED: Resend key is send-only`; exit 9; issue `ALERT PATH FAILED …` | `gh secret set RESEND_API_KEY`, then `email.sh` |
| [State store unavailable](#state-store-unavailable) | exit 10 `store_unavailable`; `STORE UNAVAILABLE` alert | `coordinator.py status`, then rerun the refused command |

---

## Broker unavailable

**Detect.** The Alpaca API does not answer, or answers with an error.

- `scripts/alpaca.sh` exits with curl's code: 6 (host not resolved),
  7 (no connection), 28 (timeout), 22 (HTTP 4xx/5xx, `alpaca.sh: HTTP 503`).
  A write first reads `/account` for the pin check. If that read fails, the
  script prints `alpaca.sh: could not read /account to verify the production pin.`
  and exits 8, and nothing is sent.
- The gates never guess at broker state. `validate_order.py`,
  `submit_entry.py`, `close_position.py` and `replace_stop.py` exit **4**
  (`broker adapter failed (positions): exit 7`, `could not establish broker
  state`), and nothing changes.
- `protection_monitor.py` exits **4** with `"state": "broker_state_unavailable"`.
  The failed workflow sets off the heartbeat's `workflow_run` trigger, which
  emails `WORKFLOW FAILED: protection-monitor (<date>) <run url>`.
- `heartbeat.py` exits **4** with `{"error": …}` when the exchange calendar is
  unreachable. In that case nothing was assessed.
- The dangerous case is **exit 8** from a helper during the outage. The POST
  may have landed, or a protective stop may be gone. Go to
  [Unprotected position](#unprotected-position) first.

**Recover.**

1. Wait until the broker answers as the pinned account. Retry no mutation
   before this command succeeds:
   ```bash
   bash scripts/alpaca.sh verify-account      # {"profile": "production", "account_number": "PA…"}
   ```
2. Settle what the outage interrupted. `status` is read-only. `recover` runs
   one recovery-only coordinated action: each unfinished intent is settled
   from broker state, and the only mutation is re-placing a protective stop that a dead
   writer canceled (ADR 0010 section 4).
   ```bash
   TRADING_STATE_STORE=local python3 scripts/coordinator.py status
   TRADING_STATE_STORE=local python3 scripts/coordinator.py recover
   ```
3. If a helper exited 8 or 4 mid-action, rerun the `rerun` command it printed.
   That command carries `--intent`. The client order id makes it resume
   instead of acting twice.
4. Restore the protection checks that the outage skipped, then rerun any
   routine it stopped (see [Missed scheduled run](#missed-scheduled-run)).
   A routine that started and then stopped on the outage needs `--after`
   (see [Run started, never finished](#run-started-never-finished)):
   ```bash
   python3 scripts/rerun_routine.py protection-monitor
   python3 scripts/rerun_routine.py <routine>
   ```

**Verify.**

```bash
python3 scripts/doctor.py --broker            # "broker_verified": true, no coverage issue
TRADING_STATE_STORE=local python3 scripts/coordinator.py status   # no holder, no unfinished intent
python3 scripts/heartbeat.py --no-email       # exit 0 once the day's runs are in
```

---

## Missed scheduled run

**Detect.** `scripts/heartbeat.py` runs from `.github/workflows/heartbeat.yml`:
on a cron at 22:45 UTC on weekdays, and again whenever protection-monitor,
dashboard-data or tests fails. It emails
`HEARTBEAT <date>: N missed expectation(s)`, one line per miss, and exits 5:

| Scheduled run | Schedule | The heartbeat line that fires |
|---|---|---|
| pre-market | 11:30 UTC, weekdays | `routine pre-market: no commit 'pre-market research <date>' on main` |
| market-open | 14:30 UTC (EST) / 13:30 UTC (EDT), weekdays | `routine market-open: no commit 'market-open <trades\|no-trade> <date>' on main` |
| midday | 17:00 UTC, weekdays | `routine midday: no commit 'midday scan <date>' on main` |
| daily-summary | 21:00 UTC (EST) / 20:00 UTC (EDT), weekdays | `routine eod: no commit 'EOD snapshot <date>' on main` |
| weekly-review | 22:00 UTC, Fridays | `routine weekly-review: no commit 'weekly review <date>' on main` |
| protection-monitor | every 30 min, 13:00–20:30 UTC, weekdays | `workflow protection-monitor: no successful live run today (N run(s) seen, M dry run(s))`, or `protection check: stale X min of the Y-min session, over the 90-min level: <windows>` |

The five Claude routines run on the cloud scheduler (`routines/README.md`),
and the protection monitor runs on GitHub Actions. A heartbeat that cannot
reach its sources exits 4 instead, and that is not a miss: rerun the heartbeat.
GitHub fires the heartbeat's own cron hours late (07:52 UTC on 2026-12-08). A
run before pre-market's 11:30 UTC trigger assesses the previous day, the
session its slot belongs to (`assessment_date`).

**Recover.** `scripts/rerun_routine.py` carries out the recovery for every
row above, on the same session day:

```bash
python3 scripts/rerun_routine.py market-open                   # today's session, New York date
python3 scripts/rerun_routine.py midday --dry-run              # check only; print what it would launch
python3 scripts/rerun_routine.py protection-monitor
```

For a Claude routine, it first fetches `origin/main` and refuses a duplicate
run. A second market-open or midday on one day is the failure this guards
against:

- If the routine's dated commit is already on `origin/main`, the script
  launches nothing and exits 0 with `"state": "already_ran"`.
- If a run record for that routine started that day and has no finish, the
  script launches nothing and exits 3 with `"state": "unfinished_run"`. See
  the next entry.
- If a run record for that routine finished that day, the routine ran even
  though its commit is missing: the twin's log commit is still unpushed, or
  a cloud push failed. The script exits 0 with `"state": "already_ran"`. If
  that run stopped on an incident before any broker mutation, its `next`
  field gives the `--after <run id>` rerun.
- Otherwise it opens the routine's local twin, `claude "/<routine>"`
  (`.claude/commands/<routine>.md`), as an interactive session. The owner
  approves each broker call. The twin records its own run with
  `--trigger local` through the dedicated store clone.

A past session can be checked with `--date`, but it is never relaunched: the
twin stamps its run with today's date. The script exits 5 with
`"state": "missed_past_session"`, and the gap needs an incident record
instead. `weekly-review` is accepted only on a Friday.

For `protection-monitor`, the script dispatches the live workflow on main with
`gh workflow run protection-monitor.yml --ref main -f dry_run=false`. A manual
dispatch from the Actions page defaults to a dry run, which the heartbeat does
not count.

Whether a late run should still trade is up to the routine. Its own gates
(strategy version, rules, coordinator) refuse what the rules refuse. If the
script itself fails, it exits 4 when it could not tell whether the routine
ran, and 1 when the launched command failed. Exit 4 means nothing was
launched.

**Verify.**

```bash
python3 scripts/rerun_routine.py market-open --dry-run        # now "already_ran", naming the twin's finished run
gh run list --workflow protection-monitor.yml --limit 3       # newest: "protection-monitor live", success
```

The heartbeat matches commits on `main`. If the twin committed its log entry
in the checkout, push that commit; after the push,
`python3 scripts/heartbeat.py --no-email --date <date>` no longer lists the
routine.

---

## Outside the session window

The cloud triggers are UTC cron and New York changes its UTC offset twice a
year, so a trigger set for one offset fires an hour off on the other. From
2026-11-02 to 12-07 market-open fired at 08:3x ET, before the open, and
daily-summary at 15:0x ET, 50 minutes before the close (#303; dated
correction at the end of `memory/TRADE-LOG.md`). The two routines with a
window now check the broker's clock themselves (`scripts/session_clock.py`,
GET `/v2/clock` through `alpaca.sh clock`):

| Routine | Window | Refused when |
|---|---|---|
| market-open | the market is open | pre-open, after the close, no session today |
| daily-summary | no session left today (after the close, early closes included; weekend; holiday) | the session is open, or today's has not opened |

The next changeovers: **DST starts 2027-03-14** (New York to UTC-4) and **ends
2027-11-07** (back to UTC-5). Each needs the owner to move two triggers at
claude.ai/code (scheduled tasks; the trigger config is not in this repo):

| Trigger | EST (UTC-5), Nov–Mar | EDT (UTC-4), Mar–Nov |
|---|---|---|
| market-open | `30 14 * * 1-5` | `30 13 * * 1-5` |
| daily-summary | `0 21 * * 1-5` | `0 20 * * 1-5` |

pre-market (`30 11`), midday (`0 17`) and weekly-review (`0 22 * * 5`) stay
inside their windows on either offset and do not move. Weekly-review runs at
17:00 EST or 18:00 EDT, an hour after daily-summary, so Friday's EOD snapshot
is on `main` before the review reads the week (moved from `0 21` on
2026-12-08, when the EST daily-summary trigger also became `0 21`).

**Detect.**

- The guard refuses the run: `session_clock.py` exits **3**, and the routine
  emails `SESSION CLOCK REFUSED <routine> <date>: session clock <routine>:
  REFUSED, <reason> (broker clock <timestamp>)`, finishes its run record with
  the incident `session clock: …`, and stops before any order or snapshot.
  Exit **4** (`UNAVAILABLE`) means the clock could not be read; the run stops
  the same way. The heartbeat then lists the routine's commit as missing.
- From the Friday before a changeover, the heartbeat warns on every trading
  day whose New York offset, or the next weekday's, differs from
  `TRIGGERS_UTC_OFFSET_HOURS` in `scripts/heartbeat.py`, so the first warning
  arrives before the first wrong trigger fires: `cloud triggers: set for UTC-5 but New York is on
  UTC-4 on 2027-03-15. Move market-open to 30 13 * * 1-5 and daily-summary to 0 20
  * * 1-5, …`. On EST triggers in summer the two routines still pass the guard
  (market-open at 10:30 ET, daily-summary at 17:00 ET), an hour late; this
  line is the only signal.

**Recover.**

1. Move the two triggers to the column for the new offset (owner only).
2. Set `TRIGGERS_UTC_OFFSET_HOURS` in `scripts/heartbeat.py` to the new offset
   through a PR, so the heartbeat stops warning.
3. Rerun the refused run inside its window. It finished on an incident with
   no broker mutation, so `--after` accepts it:

```bash
python3 scripts/session_clock.py market-open                 # exit 0 once the market is open
python3 scripts/rerun_routine.py market-open --after <run id>
python3 scripts/session_clock.py daily-summary               # exit 0 once no session remains today
python3 scripts/rerun_routine.py daily-summary --after <run id>
```

A past session is not rerun (`missed_past_session`); record the gap as an
incident instead.

**Verify.** The next scheduled runs start inside their windows: their run
records (`state/events.jsonl`, `op: start`) show market-open after 09:30 ET
and daily-summary after 16:00 ET, and their commits are on `main`.
`python3 scripts/heartbeat.py --no-email` prints no `cloud triggers:` line.

---

## Run started, never finished

A run record with a start and no finish (ADR 0012) means the run died or
stopped before it recorded an outcome. One example is
`market-open-20261112T133336Z-668c3c`, which has no finish line in
`state/events.jsonl` and no commit for 2026-11-12.

**Detect.** `rerun_routine.py <routine>` (or `--date <date>` for a past
session) exits 3:

```json
{"state": "unfinished_run", "runs": ["market-open-20261112T133336Z-668c3c"], "next": "still running: wait for it. Dead: python3 scripts/run_record.py --local finish --run … --incident '<why it died>', then rerun with --after …"}
```

**Recover.** If the run may still be going, wait for it. If it is dead,
close its record with the reason and settle any intent it left behind:

```bash
python3 scripts/run_record.py --local finish --run <run id> --incident "<why it died>"
TRADING_STATE_STORE=local python3 scripts/coordinator.py recover
```

If that was today's session, rerun it by naming the run you just closed. The
script accepts `--after` only for the day's latest run, and only if that run
finished on an incident with no broker mutation:

```bash
python3 scripts/rerun_routine.py <routine> --after <run id>
```

A past session's dead run ends at the incident record. `--date` on a past day
never launches.

**Verify.** `rerun_routine.py <routine> --dry-run` (with `--date` for a past
session) no longer exits 3. The run's finish line is on `origin/main` in
`state/events.jsonl`.

---

## Run record start refused

`run_record.py start` failed before it knew the run's provenance: no model
named, a placeholder model, an unreadable rulebook or `docs/rulebook-pins.json`,
a missing command file, or a missing or misspelt argument (ADR 0012, amended
2026-12-08, #324). Nothing records
which model or rulebook the run would have used, so every routine STOPs,
read-only ones included. It writes no log entry and makes no commit.

**Detect.** A `RUN RECORD FAILED <routine> <date>` email whose reason starts
`start failed before its model and rulebook were known`. On stderr:

```json
{"state": "no_provenance", "exit": 4, "reason": "start failed before its model and rulebook were known: daily-summary runs a model: pass --model <the model id your system prompt states>; STOP: fix the call or the checkout, then rerun"}
```

The heartbeat then reports the session missed, because no dated commit lands.
If a routine carried on anyway, its provenance gate refuses the commit with
the same exit 4. It also refuses a stored start more than 12 hours old,
which is an earlier run that never finished:

```bash
python3 scripts/run_record.py provenance --routine daily-summary --in memory/TRADE-LOG.md
```

**Recover.** Fix what the reason names. A model fault is in the prompt: the
routine's STEP 0b passes `--model` with the ID its own system prompt states. A
rulebook fault is in [Rulebook pin mismatch](#rulebook-pin-mismatch). A missing
command file means the checkout is not `main`; sync it. Then rerun the
session:

```bash
python3 scripts/rerun_routine.py <routine>
```

Exit 10 or 2 from `run_record.py start` is a different case. It prints a `Run provenance (no
run record):` line, and a read-only routine carries on with it (see [State
store unavailable](#state-store-unavailable)).

**Verify.** The rerun's start line is on `origin/main` in `state/events.jsonl`
with `model_id` and `rulebook_sha256`, and `rerun_routine.py <routine>
--dry-run` exits 0 `already_ran`.

---

## Unprotected position

A held position without a verified protective stop: an unexpired GTC stop
resting as `new` for the full held quantity (`risk_engine/reconciliation.py`).

**Detect.**

- `protection_monitor.py` exits **8**: a position may be unprotected, or
  recovery could not restore one. The red workflow sets off the heartbeat's
  `WORKFLOW FAILED: protection-monitor` email. Exit **5** with a coverage
  issue, such as `<SYM>: held 10, verified protective quantity 0`, is emailed
  by the monitor (`--email`).
- `replace_stop.py` or `close_position.py` exits **8** with a state ending in
  `_position_unprotected` or with `cancel_accepted_but_unconfirmed_rerun`. The
  routines then email `UNPROTECTED <SYM>`.
- `coordinator.py` exits **8** with `recovery_restore_failed_position_unprotected`.
- `doctor.py --broker` shows `"broker_verified": false` and names the symbol.

**Recover**, by cause:

1. **A writer died between the cancel and the new stop.** Its intent
   `rs-<old id>` or `cl-…` is still unfinished. Recovery re-places the old
   level as `rr-<canceled id>` once the dead writer's lease is stale (10 min
   plus 2 min skew). Before then it reports `lease_held` and does nothing.
   Every live monitor run does this first, so either command works:
   ```bash
   TRADING_STATE_STORE=local python3 scripts/coordinator.py recover
   python3 scripts/rerun_routine.py protection-monitor
   ```
2. **A helper exited 8 mid-replacement or mid-close.** Rerun the exact command
   it printed. The command resumes from broker state. The routines allow 3
   tries; after that a human takes over (case 3 or 4).
3. **The protective stop was canceled outside a coordinated action** (the
   old order id reads `canceled`). Restoration goes ahead even when the store is down or the
   run is not bound to the approved version, and it raises an alert:
   ```bash
   TRADING_STATE_STORE=local python3 scripts/replace_stop.py --order-id <canceled stop id> --trail-percent 10
   ```
4. **The protective stop expired, or was never placed.** `replace_stop.py`
   exits 8 with `old_stop_gone_position_unprotected`, and no script re-places
   a protective stop from nothing. The scripted recovery is to exit the position. `close_position.py`
   sells under one coordinated close intent:
   ```bash
   TRADING_STATE_STORE=local python3 scripts/close_position.py --symbol <SYM> --reason "unprotected: no restorable stop"
   ```

**Verify.**

```bash
python3 scripts/doctor.py --broker            # "broker_verified": true
bash scripts/alpaca.sh orders open            # a sell stop for the full quantity of <SYM>, or no position
TRADING_STATE_STORE=local python3 scripts/coordinator.py status   # nothing unfinished
```

---

## Stale quote

**Detect.** The mutation gate refuses an entry whose latest quote is older
than 60 seconds, or more than 5 s in the future (`QUOTE_CLOCK_SKEW`, #155).
`submit_entry.py` exits **3**, and the reason is
`quote must be no more than 60 seconds old`. The intent is recorded as
`refused`, and nothing is POSTed. This happens before the open, and on thinly
traded ETFs.

**Recover.** Check the quote's timestamp. Once it is fresh, rerun the same
entry command. The refused intent never reached the broker, so the rerun
mints the next free intent instead of resolving the refused one. The #155
rerun in `docs/DRILLS.md` passed this way as `en-20261013-SPY-5`.

```bash
bash scripts/alpaca.sh quote <SYM>            # "t" within the last minute
TRADING_STATE_STORE=local python3 scripts/submit_entry.py --symbol <SYM> --qty <N> --price <P>
```

**Verify.** `submit_entry.py` exits 0 with `submitted` or `already_submitted`.
`bash scripts/alpaca.sh orders open` shows the buy with its OTO stop leg.

---

## Rulebook pin mismatch

The run is not bound to the approved strategy version named by
`docs/rulebook-pins.json` (ADR 0011).

**Detect.**

- `python3 scripts/strategy_version.py`, the first gate of every routine,
  exits **5** with the reason:
  `STRATEGY_VERSION is unset; the approved version is v1.3: set STRATEGY_VERSION=v1`,
  `STRATEGY_VERSION MISMATCH: env v2, approved v1.3 (set STRATEGY_VERSION=v1)`,
  or `RULEBOOK CHANGED without version bump: …`. Exit **1** means the pins
  file is unreadable. The routines email `STRATEGY_VERSION MISMATCH <date>`.
- Entries and closes refuse with `version_binding_refused` (exit 3).
- `protection_monitor.py` exits **6** and always alerts. Restoration of a
  protective stop on an uncovered position still proceeds and raises
  `VERSION BINDING INCIDENT`.

**Recover.** Fix whichever side disagrees. Never edit the pins to match the
rulebook: a version bump is an owner-reviewed commit.

```bash
gh variable set STRATEGY_VERSION --body v1    # the monitor workflow reads vars.STRATEGY_VERSION
git diff origin/main -- memory/TRADING-STRATEGY.md   # a rulebook edit without a bump: revert it
```

A cloud routine's `STRATEGY_VERSION` is set on the routine at claude.ai/code,
and only the owner can set it. Locally, prefix the run with
`STRATEGY_VERSION=v1`.

**Verify.**

```bash
STRATEGY_VERSION=v1 python3 scripts/strategy_version.py   # exit 0: "STRATEGY_VERSION: v1 (env v1, approved v1.3, rulebook pinned)"
gh variable get STRATEGY_VERSION              # v1
```

---

## Trading halted by the routine push guard

A cloud routine pushed a commit that touches code, the rulebook or its pins
(#280, `docs/THREAT-MODEL.md` T1.2). The guard does not undo the push; it
writes a `trading-halt` event to `state/events.jsonl` on main, and every run
refuses until you clear it.

**Detect.**

- The `routine-push-guard` workflow fails (exit 3) and the heartbeat emails
  `WORKFLOW FAILED: routine-push-guard`. The job log names the halt id, each
  commit and the paths it touched.
- `python3 scripts/strategy_version.py` exits **5** with
  `TRADING HALTED by the routine push guard (#280): halt <id> …`; market-open
  and midday email `STRATEGY_VERSION MISMATCH <date>` with that text. Entries,
  closes and stop changes refuse with `version_binding_refused`; the protection
  monitor exits 6 and still restores a missing protective stop.

**Recover.** Review first, then clear. Never clear a halt you have not read.

```bash
python3 scripts/routine_push_guard.py status          # the active halts, with commits and paths
git fetch origin main && git show <sha>               # each commit the halt names
```

If the change is unwanted, revert it in a reviewed commit of your own (never
a force push), and rotate any credential the run could have read. Whether you
keep or revert it, then clear the halt through the store's dedicated clone:

```bash
python3 scripts/routine_push_guard.py --local clear --halt <id> \
    --reason "<what you reviewed and what you did>"
```

`clear` refuses an unknown or already-cleared halt and an empty reason. Clear
each active halt separately. A clear written by a routine trips the guard
again, so only your own clear lifts a halt.

**Verify.**

```bash
python3 scripts/routine_push_guard.py status          # prints nothing: no active halt
git pull --ff-only origin main && STRATEGY_VERSION=v1 python3 scripts/strategy_version.py   # exit 0
```

A missed market-open or midday reruns with `rerun_routine.py <routine>`.

---

## Secret scan blocked a push

`scripts/scan_staged.sh` runs between `git add` and `git commit` in every
routine that pushes (#280). The routine stopped before committing.

**Detect.** `SECRET SCAN BLOCKED <routine> <date>: exit <N>` email; the run
record finish carries `--incident "secret scan exit <N>"`; the heartbeat then
reports the missing log commit.

- Exit **1**: gitleaks found a secret in the staged diff (redacted in the
  output). Nothing left the VM through git.
- Exit **3**: the scanner was unavailable: unsupported platform, the pinned
  release download failed (the cloud environment must reach GitHub's release
  host, on its default allowlist), checksum mismatch, or a gitleaks error.

**Recover.** Exit 1: find what wrote the value into a memory or data file,
remove it, and rotate the credential: the routine's VM held it in a file.
Exit 3: check the environment's network level at claude.ai/code. Then rerun:
`rerun_routine.py <routine>`.

**Verify.** Locally, stage the same files and run
`bash scripts/scan_staged.sh`: exit 0 prints `SECRET SCAN CLEAN: staged diff`.

---

## Ledger down

The Postgres audit ledger is optional: it is on only when `DATABASE_URL` is
set. When it is configured but failing, it fails closed.

**Detect.** `validate_order.py` exits **6** with `LEDGER FAIL: <error>` on
stderr. The verdict is not written, so the routine does not submit.
`doctor.py` reports `ledger configured but psycopg unavailable` when the
driver is missing.

**Recover.** Restore the database, then rerun the same `validate_order.py`
command. Do not unset `DATABASE_URL` to get one order through: a configured
ledger is mandatory on the live path (`.claude/commands/market-open.md`,
"T4"). Turning the ledger off is a configuration decision for the owner, and
the run that skips the ledger records it with
`--incident "ledger disabled: <why>"`.

```bash
TRADING_STATE_STORE=local python3 scripts/validate_order.py --symbol <SYM> --qty <N> --side buy --price <P> --trail-percent 10 --json
```

**Verify.** `validate_order.py --json` exits 0 or 3, with
`"ledger_enabled": true` and a `ledger_order_id`.
`python3 scripts/doctor.py` reports no ledger issue.

---

## Alert delivery unverified or failed

**Detect.**

- **Unverified:** `email.sh` exits 0, and its last line is
  `delivery=unverified reason=restricted_api_key`. The email went out, but a
  send-only `RESEND_API_KEY` cannot read it back. `alert_unverified.sh`
  then posts a workflow warning
  `delivery unverifiable: restricted key` and adds a daily note to the
  one rolling issue `ALERT DELIVERY UNVERIFIED: Resend key is send-only`.
- **Failed:** `email.sh` exits 1 to 5 (2 = send rejected, 3 = credentials
  unset, 4 = bounced, 5 = status unreadable). The heartbeat and the monitor
  turn this into exit **9**, the job goes red, and the heartbeat opens or
  comments on the issue `ALERT PATH FAILED <date>: heartbeat <event>`.
  Coordinator alerts report `alerts_delivered: false`.

**Recover.** Install a full-access Resend key as the repository secret, and on
each cloud routine at claude.ai/code. Then send one verified test:

```bash
gh secret set RESEND_API_KEY                  # prompts for the value; never echo it
bash scripts/email.sh "alert path test $(date -u +%F)"
```

**Verify.** The test's last line reads `delivery=verified`. The next monitor
and heartbeat runs post no unverified warning. Close the rolling issue: it
reopens itself if the key is still send-only.

```bash
gh issue list --search '"ALERT DELIVERY UNVERIFIED" in:title' --state open
```

---

## State store unavailable

The committed state store (`state/events.jsonl` on `main`, ADR 0004) cannot
be fetched, pushed or trusted.

**Detect.** Exit **10** with `"state": "store_unavailable"` from
`submit_entry.py`, `close_position.py`, `replace_stop.py`,
`validate_order.py` (buys), `coordinator.py` and `run_record.py`. Nothing is
sent. The one exception is placing a stop on a held position that has none,
which goes ahead and alerts `STORE UNAVAILABLE: placed protection on
uncovered <SYM> without the state store`. A routine whose run record cannot
start emails `RUN RECORD FAILED <routine> <date>`; market-open and midday then
stop. pre-market, daily-summary and weekly-review carry on and paste the
`Run provenance (no run record):` line that `run_record.py start` printed as
the last line of their dated entry; `run_record.py provenance --routine <r>
--in <log>` exits **3** until they do (ADR 0012, amended 2026-12-08). A start
that printed no such line exits **4**, and every routine stops: see [Run
record start refused](#run-record-start-refused). Exit **11**
(`lease_wait_exhausted`) means another writer held the lease past the wait
budget, and nothing changed.

**Recover.** Restore access, which usually means the network or a push
rejected by GitHub, then rerun the refused command. Recovery runs first in
every coordinated action, so the rerun also settles whatever the outage
interrupted:

```bash
TRADING_STATE_STORE=local python3 scripts/coordinator.py status   # exit 0 once the store reads
TRADING_STATE_STORE=local python3 scripts/coordinator.py recover
```

**Verify.** `coordinator.py status` exits 0 with no unfinished intent, and the
rerun helper exits 0.
