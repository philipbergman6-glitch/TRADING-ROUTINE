---
type: week
tags:
  - week
---

# Week ending 2026-08-21

Up: [[Weeks]] · [[Home]]

← [[weeks/week-ending-2026-08-14|week ending 2026-08-14]] · [[weeks/week-ending-2026-08-28|week ending 2026-08-28]] →

Overall grade **B**, `memory/WEEKLY-REVIEW.md` line 1071.

## Closed trades

None exited this week.

## Held at week end (from fills)

[[trades/XLB-2026-06-29-to-2026-09-30|XLB 2026-06-29 → 2026-09-30]], [[trades/XLI-2026-06-29-to-2026-09-14|XLI 2026-06-29 → 2026-09-14]], [[trades/XLK-2026-08-10-to-2026-10-16|XLK 2026-08-10 → 2026-10-16]], [[trades/XLP-2026-06-30-open|XLP 2026-06-30 → open]]

## Key lessons (quoted)

- The in-band book is now symmetric. Last week it matched a melt-up ([figure omitted]); this week it beat a sell-off ([figure omitted]). Fixing deployment didn't just stop the up-tape bleed — it converted the book from a structural laggard into one that tracks up and cushions down. The deployment-backstop rule is validated in both tape directions now.
- Sector mix is the correct way to be defensive — not idle cash. XLP/XLB ballast let the book fall less than the index while staying 80% deployed, capturing the downside protection that a 40% cash pile used to buy badly (and at a huge melt-up cost). Diversification, not deferral, is the defensive tool.
- The remaining edge is alpha, not structure. Two weeks of XLK dragging confirms that adding a sector sleeve is not the same as adding a leader. Cushioning a sell-off by [figure omitted] is repeatable but modest; a genuine high-conviction single-name is what would turn a relative win into a decisive one.

## Corrections (quoted)

- **Correction (2026-12-06, #267):** "proof the fix works" (What Worked), "validated in both tape directions" (Key Lessons) and "proof the deployment fix now works in both directions" (grade) are withdrawn: one down week cannot prove a rule change, and by Aug 21 the account had 14 closed round trips in 81 sessions. Broker records for the same week (Aug 14 close to Aug 21 close, 5 sessions): bot [figure omitted] against SPY [figure omitted] total return, [figure omitted] rather than [figure omitted]. Source: `python3 scripts/performance.py --through 2026-08-14 --json` and `--through 2026-08-21 --json` over `data/broker/` (ratio of …
- **Correction (2026-12-08, #308):** "[figure omitted] (OUTPERFORMED)" (Stats); "First clear relative WIN of the phase in weeks.", "The in-band, multi-sector book cushioned a risk-off tape instead of trailing it", "downside protection without paying the melt-up cash-drag tax" and "Being in-band was validated as the right posture even in a DOWN week" (What Worked); "The in-band book is now symmetric.", "it converted the book from a structural laggard into one that tracks up and cushions down", "Sector mix is the correct way to be defensive — not idle cash." and "Cushioning a sell-off by [figure omitted] is …

## Linked notes

### Symbols

- [[symbols/GOOGL|GOOGL]]
- [[symbols/XLB|XLB]]
- [[symbols/XLI|XLI]]
- [[symbols/XLK|XLK]]
- [[symbols/XLP|XLP]]

### Days

- [[days/2026-08-17|2026-08-17]]
- [[days/2026-08-18|2026-08-18]]
- [[days/2026-08-19|2026-08-19]]
- [[days/2026-08-20|2026-08-20]]
- [[days/2026-08-21|2026-08-21]]
