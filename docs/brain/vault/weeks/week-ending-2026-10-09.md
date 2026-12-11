---
type: week
tags:
  - week
---

# Week ending 2026-10-09

Up: [[Weeks]] · [[Home]]

← [[weeks/week-ending-2026-10-02|week ending 2026-10-02]] · [[weeks/week-ending-2026-10-16|week ending 2026-10-16]] →

Overall grade **A-**, `memory/WEEKLY-REVIEW.md` line 1576.

## Closed trades

None exited this week.

## Held at week end (from fills)

[[trades/MPC-2026-09-28-to-2026-10-20|MPC 2026-09-28 → 2026-10-20]], [[trades/PSX-2026-10-02-to-2026-10-27|PSX 2026-10-02 → 2026-10-27]], [[trades/XLE-2026-09-17-to-2026-11-04|XLE 2026-09-17 → 2026-11-04]], [[trades/XLK-2026-08-10-to-2026-10-16|XLK 2026-08-10 → 2026-10-16]], [[trades/XLP-2026-06-30-open|XLP 2026-06-30 → open]]

## Key lessons (quoted)

- **The composition thesis is now evidenced, not merely argued.** For eight consecutive reviews the diagnosis of the relative lag was "the book has no idiosyncratic leader." Rule 14 forced one on 9/28; two weeks later the two single names are [figure omitted] and [figure omitted], they produced the bulk of a [figure omitted] week, and the book has beaten the index by [figure omitted] on a week the index rose [figure omitted]. The sequence that worked was: name the cause in prose for weeks (no effect) → write it as a mechanism (bound in one session) → wait two weeks for the result. The lesson is about the ordering, and it has now repeated three …
- **A week with zero trades can be the best week of a phase, and the engine is what makes that legible.** Previous zero-trade weeks in this phase were indistinguishable from drift, which is why rule 12 exists. This one was different in kind because `deployment_status.py` returned in-band with `target_notional` 0 on all five days: "do nothing" was a confirmed state rather than an absence of action. Patience is only a strategy when something independent can tell it apart from neglect.
- **Protection that locks a gain changes what the position is, and the rulebook should probably notice.** MPC's trail crossing above its fill converted the leg from a risk to be managed into a floor of [figure omitted] and the correct behaviour from that moment is different: there is no downside left to protect, only upside to leave alone. Rule 6's ladder handles this mechanically (tighten at +15%, again at +20%), but nothing in the rulebook distinguishes "stop below fill, loss capped" from "stop above fill, gain locked" — and the discretionary partial-trim instinct (the standing GOOGL lesson) pulls in …
- **Concentration that arrives by appreciation is the hardest kind to govern, and entry-only caps are why rule 15 is still the correct proposal.** The stack went through 40% without a single buy. An exposure rule that forced sales would have had the routine liquidating MPC at [figure omitted] and PSX at [figure omitted] to satisfy an accounting line — selling the two things that were working, in a week they produced the outperformance. The right design remains the one proposed last Friday: reject new entries into an over-cap sector, never force an exit. Three weeks of evidence now say the cap is needed; this …

## Corrections (quoted)

- **Correction (2026-12-06, #267):** "the week the composition thesis stopped being an argument" above is withdrawn as an edge claim: it rests on two weeks of relative gains, and by Oct 9 the account had 16 closed round trips in 115 sessions; from the Apr 27 close it was [figure omitted] against SPY [figure omitted] (`--through 2026-10-09`). Broker records for the same week (Oct 2 close to Oct 9 close, 5 sessions): bot [figure omitted] against SPY [figure omitted] total return, [figure omitted] rather than [figure omitted]. Source: `python3 scripts/performance.py --through 2026-10-02 --json` and `--through 2026-10-09 --json` over `data/broker/` …
- **Correction (2026-12-08, #308):** "OUTPERFORMED — the largest relative win of the phase, second in a row" (Stats), "the largest relative win of the phase ([figure omitted])" and "and it passed" (What Worked), "The composition thesis is now evidenced, not merely argued.", "The sequence that worked was" and "in a week they produced the outperformance" (Key Lessons), "during the week they delivered a [figure omitted] relative win" (rule 15 evidence) and "The best week of the phase" (grade) above are withdrawn as edge claims: they rest on two 5-session weeks, and by Oct 9 the account had 16 closed round trips in …

## Linked notes

### Symbols

- [[symbols/GEV|GEV]]
- [[symbols/GOOGL|GOOGL]]
- [[symbols/MPC|MPC]]
- [[symbols/PSX|PSX]]
- [[symbols/XLB|XLB]]
- [[symbols/XLE|XLE]]
- [[symbols/XLK|XLK]]
- [[symbols/XLP|XLP]]

### Days

- [[days/2026-10-05|2026-10-05]]
- [[days/2026-10-06|2026-10-06]]
- [[days/2026-10-07|2026-10-07]]
- [[days/2026-10-08|2026-10-08]]
- [[days/2026-10-09|2026-10-09]]
