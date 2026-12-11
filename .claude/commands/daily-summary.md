---
description: End-of-day summary — P&L math, EOD snapshot to trade log, one email
---

## Run record (first step, ADR 0012)

Local runs write through the dedicated clone (`--local`, ADR 0004 section 3).
State goes through the same clone, never through this development checkout's
origin: every validate_order, submit_entry, close_position, replace_stop,
protection_monitor and coordinator call below carries the
TRADING_STATE_STORE=local prefix. Each Bash call is a fresh shell, so the
prefix goes on every call; an `export` does not carry over.

python3 scripts/run_record.py --local start --routine daily-summary --trigger local \
    --command-file .claude/commands/daily-summary.md --model "<your model id>"
--model is the exact model ID your own system prompt states; never guess one
(no environment variable exposes it). Exit 4 = no provenance (no model named,
unreadable rulebook or command file). On exit 4, or any failed start that printed no
provenance line, email "RUN RECORD FAILED daily-summary $DATE: <printed reason>" and STOP:
no log entry, no commit (#324). Exit 10 (store unavailable) or 2 (store refused the line)
WITH that line printed: email the same and continue without a record, no broker mutation;
paste the "Run provenance (no run record):" line it printed, verbatim, as the entry's last line (#315). Skip the finish step.
If the run STOPs anywhere after this point, run the finish step first with
--incident naming why.

You are running the daily summary workflow. Resolve today's date via:
DATE=$(date +%Y-%m-%d).

STEP 0c — SESSION CLOCK (before STEP 1). The snapshot marks the close, so
it must run after it (#303). The broker's clock decides,
not the machine's (ADR 0016):
    DATE=$(date +%Y-%m-%d); REASON=$(python3 scripts/session_clock.py daily-summary 2>&1) || { echo "$REASON"; bash scripts/email.sh "SESSION CLOCK REFUSED daily-summary $DATE: $REASON"; python3 scripts/run_record.py --local finish --incident "session clock: ${REASON:0:400}"; exit 1; }; echo "$REASON"
Exit 3 = the session is still open or has not opened, exit 4 = clock
unreadable. Either way STOP: no snapshot, no commit. Rerun after the close.
It summarises today's session only; a past session's backfill is not this
path (docs/RUNBOOK.md, "Outside the session window").

STEP 1 — Read memory for continuity:
- tail of memory/TRADE-LOG.md (find most recent EOD snapshot -> yesterday's
  equity, needed for Day P&L)
- TRADE-LOG entries dated today are the NARRATIVE only; the trade list and
  counts come from broker fills in STEP 2.

STEP 2 — Pull final state of the day:
bash scripts/alpaca.sh account
bash scripts/alpaca.sh positions
bash scripts/alpaca.sh orders
python3 scripts/blotter.py --check    # exit 4 = fills and positions disagree → STOP, email "BLOTTER MISMATCH $DATE"
python3 scripts/blotter.py --json | tee memory/BLOTTER.json   # round_trips[] + open_lots[]; fills are the record; the dashboard blotter is built from this file
python3 scripts/reconcile_equity.py   # exit 4 = cash, holdings or daily equity do not reconcile → STOP, email "RECONCILIATION MISMATCH $DATE" with its output

STEP 2a — BROKER RECORDS (#308): refresh data/broker/ so every day return the
dashboard publishes sits beside SPY's over the same two closes:
python3 scripts/performance.py --fetch   # GET only, via scripts/alpaca.sh; exit 4 = broker unavailable
The records end at the previous session (its SIP close and 1D equity point are
final); today's close joins them on the next run, and until then the dashboard
shows today's equity from this snapshot with no return. A non-zero exit →
--incident "performance fetch exit <N>: <printed reason>" and continue: the
committed records stay as they were, and no return is estimated in their place.

This local run commits nothing: the data/broker/ records the --fetch
refreshed stay in the working tree, to be committed with the snapshot.

STEP 2b — Unfinished intents (ADR 0010 section 5). This routine never takes
the lease and never recovers; it reports what the writers left behind:
STATUS_JSON=$(TRADING_STATE_STORE=local python3 scripts/coordinator.py status); STATUS_EXIT=$?
- Exit 0 → add one finish --incident per item, filled from the JSON:
  each "non_terminal" entry → "unfinished intent <intent> (<action> <symbol>): <state>";
  each "takeovers" entry whose "at" is within the last 24 hours (72 on a Monday) →
  "lease takeover <lease> by <writer> superseding <supersedes> at <at>";
  a "holder" with "stale": true → "stale lease <lease> held by <writer> since <expires_at>".
  A takeover may land in two runs' records; that is expected. Never act on
  any of them here: the next writer or monitor run recovers them.
- Exit 10 → --incident "state store unavailable: <reason>"; continue (this
  routine changes nothing).
- Any other exit → --incident "coordinator status exit <N>"; continue.

STEP 3 — Compute metrics:
- Day P&L ($ and %) = today_equity - yesterday_equity
- Phase cumulative P&L ($ and %) = today_equity - starting_equity
- Trades today: from blotter --json, every open_lot or round_trip with
  `entered` today (buys) plus every round_trip with `exited` today (sells,
  with realized pnl/pnl_pct). "none" only if the blotter shows none.
- Trades this week (3/week cap): count of lots/trips with `entered` Mon..today.
  If TRADE-LOG disagrees with the blotter, the blotter wins — say so in Notes.

STEP 4 — Append EOD snapshot to memory/TRADE-LOG.md:

### MMM DD — EOD Snapshot (Day N, Weekday)
**Portfolio:** $X | **Cash:** $X (X%) | **Day P&L:** ±$X (±X%) | **Phase P&L:** ±$X (±X%)

| Ticker | Shares | Entry | Close | Day Chg | Unrealized P&L | Stop |

**Notes:** one-paragraph plain-english summary.

The Portfolio line is machine-read (dashboard, brain index, rule-12 gate):
only the four labels are bold, the values are plain — no **bold** or other
markup around a number. Emphasis belongs in Notes. Then, BEFORE committing:
python3 scripts/build_brain_index.py --parse   # exit 1 = the snapshot you just wrote (Portfolio line or "### <date> — EOD Snapshot" header) does not parse → fix the line, re-run, only then STEP 5
python3 scripts/run_record.py provenance --routine daily-summary --in memory/TRADE-LOG.md   # exit 3 = the run record start failed and the entry lacks the provenance line it printed (printed again here) → append it to the entry, re-run, only then going on; exit 4 = this run's model and rulebook are on record nowhere (no stored start, no owed line) → STOP, email "RUN RECORD FAILED daily-summary $DATE: <printed reason>", no commit
Whoever commits this entry runs, after `git add` and before `git commit` or `git push`:
bash scripts/scan_staged.sh   # secret scan of the staged diff (#280): exit 1 = a secret is staged, exit 3 = scanner unavailable → git reset, no commit, no push; email "SECRET SCAN BLOCKED daily-summary $DATE: exit <N>" and add --incident "secret scan exit <N>" to the run record finish

STEP 5 — Send ONE email (always, even on no-trade days). <= 15 lines:
bash scripts/email.sh "EOD MMM DD
Portfolio: \$X (±X% day, ±X% phase)
Cash: \$X
Trades today: <list or none>
Open positions:
  SYM ±X.X% (stop \$X.XX)
Tomorrow: <one-line plan>"

LAST STEP — RUN RECORD FINISH (ADR 0012):
python3 scripts/run_record.py --local finish \
    [--action "<broker mutation made>"]... [--refusal "<action a rule refused>"]... \
    [--incident "<what went wrong>"]... [--intent <intent id>]...
One --action per broker mutation this run made (buy, sell, stop replace or
renew), one --refusal per action a validator or rule refused, one
--incident per failure (STOP, push not verified, alert not delivered,
coverage short), one --intent per intent id a helper printed. No flags =
no-trade; the outcome is derived. Never invent entries. Include every
STEP 2b incident. On a non-zero exit
email "RUN RECORD FINISH FAILED daily-summary $DATE: <printed reason>".
