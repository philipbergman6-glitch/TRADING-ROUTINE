---
type: week
tags:
  - week
---

# Week ending 2026-05-08

Up: [[Weeks]] · [[Home]]

← [[weeks/week-ending-2026-05-01|week ending 2026-05-01]] · [[weeks/week-ending-2026-05-15|week ending 2026-05-15]] →

Overall grade **B+**, `memory/WEEKLY-REVIEW.md` line 153.

## Closed trades

[[trades/AMD-2026-04-28-to-2026-05-06|AMD 2026-04-28 → 2026-05-06]], [[trades/PLTR-2026-04-28-to-2026-05-06|PLTR 2026-04-28 → 2026-05-06]]

## Held at week end (from fills)

[[trades/AMD-2026-05-07-to-2026-05-18|AMD 2026-05-07 → 2026-05-18]], [[trades/NVDA-2026-04-28-to-2026-05-26|NVDA 2026-04-28 → 2026-05-26]], [[trades/PLTR-2026-05-07-to-2026-06-02|PLTR 2026-05-07 → 2026-06-02]], [[trades/XOM-2026-05-07-to-2026-05-27|XOM 2026-05-07 → 2026-05-27]]

## Key lessons (quoted)

- Trailing stops work: AMD's $94/share gain was locked in cleanly; system is earning its keep
- Re-entries after stop-outs should be smaller (correct — 49 vs 62 shares on AMD)
- Earnings binaries hit PLTR and AMD — hold through with stops, not discretionary exits
- Energy sector (XOM) correctly identified as portfolio diversifier vs. all-tech concentration

## Corrections (quoted)

- **Correction (2026-12-06, #267):** "edge of [figure omitted]" and "the system is earning its keep" above are withdrawn as edge claims: by May 8 the account had 2 closed round trips in 9 sessions, far below the 30 closed trades an outperformance claim needs. Broker records for the same week (May 1 close to May 8 close, 5 sessions): bot [figure omitted] against SPY [figure omitted] total return. Source: `python3 scripts/performance.py --through 2026-05-01 --json` and `--through 2026-05-08 --json` over `data/broker/` (ratio of `equity_end` and of `spy_end`).
- **Correction (2026-12-08, #308):** "Trailing stops work: AMD's $94/share gain was locked in cleanly" (Key Lessons) above is withdrawn as an edge claim: it rests on one trade in one 5-session week, and by May 8 the account had 2 closed round trips in 9 sessions, below the 30 closed trades an outperformance claim needs. That the stop filled and kept the AMD gain is an observation from one trade, not evidence that the trailing-stop rule adds return. Broker figures for this week are in the correction above.

## Linked notes

### Symbols

- [[symbols/AMD|AMD]]
- [[symbols/NVDA|NVDA]]
- [[symbols/PLTR|PLTR]]
- [[symbols/XOM|XOM]]

### Days

- [[days/2026-05-02|2026-05-02]]
- [[days/2026-05-03|2026-05-03]]
- [[days/2026-05-04|2026-05-04]]
- [[days/2026-05-05|2026-05-05]]
- [[days/2026-05-06|2026-05-06]]
- [[days/2026-05-07|2026-05-07]]
- [[days/2026-05-08|2026-05-08]]
