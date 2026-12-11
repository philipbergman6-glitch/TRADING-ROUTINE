---
type: week
tags:
  - week
---

# Week ending 2026-09-18

Up: [[Weeks]] · [[Home]]

← [[weeks/week-ending-2026-09-11|week ending 2026-09-11]] · [[weeks/week-ending-2026-09-25|week ending 2026-09-25]] →

Overall grade **C+**, `memory/WEEKLY-REVIEW.md` line 1325.

## Closed trades

[[trades/XLI-2026-06-29-to-2026-09-14|XLI 2026-06-29 → 2026-09-14]]

## Held at week end (from fills)

[[trades/XLB-2026-06-29-to-2026-09-30|XLB 2026-06-29 → 2026-09-30]], [[trades/XLE-2026-09-17-to-2026-11-04|XLE 2026-09-17 → 2026-11-04]], [[trades/XLK-2026-08-10-to-2026-10-16|XLK 2026-08-10 → 2026-10-16]], [[trades/XLP-2026-06-30-open|XLP 2026-06-30 → open]]

## Key lessons (quoted)

- **The deployment backstop is now proven in execution, not just on paper.** Its first real trigger (XLI stop-out → 3 under-band sessions → forced XLE add post-FOMC) ran cleanly with the one-deferral logic respected. That retires any remaining doubt that "patience" will mask under-deployment — the rule mechanically re-band the book. The remaining gap is entirely the *quality* of the mandated add (correlated ETF vs. leadership single-name), not whether the add happens.
- **Protection continuity is a two-part problem and both parts are now handled.** Last week exposed that spotless broker-side stops don't help if the routine's own mutating path is down (DATABASE_URL); PR #66 made the ledger optional and PR #67 codified pre-expiry stop renewal as a fixed GTC at/above the prior level. The risk engine can now both refresh expiring stops and submit a cut/tighten without the ledger — the execution path matches the "Protection at all times" rule again.
- **Converging trail + -7% cut resolves to the trail on a gap.** XLI is the clean case study: when a losing position's 10% trail ratchets down to the -7% cut level, a gap-down open fills the resting stop before a discretionary midday cut can fire, and the realized loss runs slightly past -7%. Acceptable by rule (the stop is the backstop and it worked), but it means the -7% "manual cut" is only ever tighter than the trail intraday, before the trail catches up — not on the open.

## Corrections (quoted)

- **Correction (2026-12-08, #308):** "The deployment backstop is now proven in execution, not just on paper." (Key Lessons) and "the deployment backstop is now proven in live execution" (grade) above stand only as mechanical statements: the rule fired once and the mandated order filled. They are not evidence that the rule improves returns: by Sep 18 the account had 15 closed round trips in 100 sessions, below the 30 closed trades an outperformance claim needs. Broker records for the same week (Sep 11 close to Sep 18 close, 5 sessions): bot [figure omitted] against SPY [figure omitted] total return, [figure omitted]. …

## Linked notes

### Symbols

- [[symbols/GOOGL|GOOGL]]
- [[symbols/XLB|XLB]]
- [[symbols/XLE|XLE]]
- [[symbols/XLI|XLI]]
- [[symbols/XLK|XLK]]
- [[symbols/XLP|XLP]]

### Days

- [[days/2026-09-14|2026-09-14]]
- [[days/2026-09-15|2026-09-15]]
- [[days/2026-09-16|2026-09-16]]
- [[days/2026-09-17|2026-09-17]]
- [[days/2026-09-18|2026-09-18]]
