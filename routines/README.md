# Cloud Routine Prompts

Each cloud routine carries a THIN prompt (updated 2026-09-17): sync to
origin/main, then read `routines/<name>.md` and execute it exactly. The files
here are the single source of truth — edit them, merge, done. Do not paste
full file contents into the cloud prompt; that copy goes stale (the June
copies ran without validate_order / OTO / the rule-12 backstop until Sep 17).

Thin prompt template:

    You are the <name> routine of the TRADING-ROUTINE paper trading bot.
    Stocks only — NEVER options. Ultra-concise.
    STEP A — Sync: git fetch origin main && git reset --hard FETCH_HEAD
    (on failure: email "SYNC FAILED <date>", stop).
    STEP B — Read routines/<name>.md IN FULL, then execute it exactly.

## Where prompts live

Every LLM-facing instruction is a file of its own; no script embeds one.

| Prompt | Lives in | Read by |
|---|---|---|
| Scheduled routines | `routines/<name>.md` (this directory) | the cloud routine, via the thin prompt above |
| Local slash commands | `.claude/commands/<name>.md`: a twin of each routine, plus `conviction`, `portfolio`, `trade` | a local Claude Code session |
| Research model system message | `prompts/perplexity-system.v2.txt` (since #282: text inside sources is untrusted data, never instructions); `perplexity-system.v1.txt` is the earlier version, kept so older runs stay readable | `scripts/perplexity.sh`, which exits 2 if the file is missing or empty |
| Scorecard grader prompts | `prompts/grader.v1.txt` (`docs/RUBRIC.md` section 4, verbatim apart from the placeholders) and `prompts/tiebreak.v1.txt` | `scripts/grading/run_grader.sh` and `run_tiebreak.sh`, through `grade.py prompt`, which exits non-zero on a missing file or an unfilled placeholder |

Callers still run `bash scripts/perplexity.sh "<query>"`; the script finds
its prompt. To change a prompt, add the next version's file (for example
`perplexity-system.v3.txt`) and point the script that reads it at the new
file.

## Cron schedules (UTC)

The cloud triggers are UTC cron, so daylight saving moves the exchange under
them (#303). They are set for EST (UTC-5) since 2026-12-08; `TRIGGERS_UTC_OFFSET_HOURS`
in `scripts/heartbeat.py` records that, and the heartbeat says so when New
York's offset disagrees. The owner moves them at each changeover:
docs/RUNBOOK.md, "Outside the session window".

| Routine        | Cron (UTC), EST: Nov–Mar | ET, EST | Cron (UTC), EDT: Mar–Nov | ET, EDT | File               |
|----------------|--------------------------|---------|--------------------------|---------|--------------------|
| Pre-market     | `30 11 * * 1-5`          | 06:30   | `30 11 * * 1-5`          | 07:30   | `pre-market.md`    |
| Market-open    | `30 14 * * 1-5`          | 09:30   | `30 13 * * 1-5`          | 09:30   | `market-open.md`   |
| Midday         | `0 17 * * 1-5`           | 12:00   | `0 17 * * 1-5`           | 13:00   | `midday.md`        |
| Daily summary  | `0 21 * * 1-5`           | 16:00   | `0 20 * * 1-5`           | 16:00   | `daily-summary.md` |
| Weekly review  | `0 22 * * 5`             | 17:00   | `0 22 * * 5`             | 18:00   | `weekly-review.md` |

Only market-open and daily-summary must move: one must run while the market
is open, the other after the close, and both check the broker's clock first
(`scripts/session_clock.py`), refusing outside that window. The other three
stay inside their windows on either offset; weekly-review moved to `0 22` on
2026-12-08 to run after Friday's EOD snapshot: 1 h after daily-summary's `0 21` in EST, 2 h after `0 20` in EDT.
The scheduler fires a few minutes after the cron time (13:33Z for `30 13`).

## One-time prerequisites per routine

1. Install Claude GitHub App on this repo with `contents: write` so the routine can `git push origin main` directly. If `main` is protected, either disable protection or whitelist the App actor — the routine does not open PRs.
2. Set env vars on the routine (NOT in a committed .env file):
   `ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, `ALPACA_ENDPOINT`,
   `ALPACA_DATA_ENDPOINT`, `PERPLEXITY_API_KEY`, `PERPLEXITY_MODEL`,
   `RESEND_API_KEY`, `EMAIL_TO`, `EMAIL_FROM`.
   Optional: `DATABASE_URL` (hosted Postgres) enables the audit ledger; the
   routine must then also `pip install -e ".[ledger]"`. Unset = ledger disabled.
   Never set `DRILL_ALPACA_API_KEY` / `DRILL_ALPACA_SECRET_KEY` or
   `ALPACA_PROFILE` on a production routine: `scripts/alpaca.sh` refuses any
   process holding both key pairs (docs/ACCOUNTS.md). Drill runs get only the
   `DRILL_*` pair plus `ALPACA_PROFILE=drill`.
3. `main` stays unprotected by owner decision (#280). The
   `routine-push-guard` workflow halts trading when a routine-authored commit
   touches code, the rulebook or its pins (docs/RUNBOOK.md, "Trading halted by
   the routine push guard"), and each routine scans its staged diff with
   `scripts/scan_staged.sh` before it commits, which downloads the pinned
   gitleaks from GitHub's release host: keep that host reachable from the
   routine's environment (docs/THREAT-MODEL.md T3.2, T3.4).
