# 0015. Selection is model judgement; risk is engine-enforced

Date: 2026-12-06. Status: accepted.
Wayfinder tickets #247 (decision, HITL with the owner), #249 (implementation).

## Context

After the risk engine arrived, three v1 rules were still Advisory: text the
routine was expected to follow, with nothing checking it. Rule 5 ("cut losers
at −7% manually"), rule 9 ("follow sector momentum") and rule 11 ("patience >
activity"). Advisory blurred two different things: a rule nobody had got round
to mechanising, and a rule that should never be mechanised. A reader of the
enforcement table (`docs/STRATEGY-SPEC.md` §2.1) could not tell a gap from a
choice.

## Decision

A rule may stay with the model only when it is **selection, not safety**, and
only with its **mechanical bound** named: the engine or script rules that cap
the harm a bad call can do. That is a new enforcement class, **Judgement**.
Anything that is a numeric threshold on risk is mechanised.

- **Rule 5 → Script.** A −7% line is a number; leaving it to the model can't
  be defended. `scripts/loss_cuts.py` computes the cut list from broker
  positions and exits 5 when it is non-empty; midday STEP 3 must validate and
  close each name or log the engine refusal, branching on the exit code.
- **Rule 9 → Judgement.** Which sector leads is a selection. v1 never defines
  "momentum", and defining it would be a strategy change. Bounded by rule 3
  (position caps), rule 10 (sector ban after two losses) and rule 14
  (composition mandate).
- **Rule 11 → Judgement.** A disposition, not a predicate. The harm it did
  (0–60% deployment for weeks) is bounded by rule 12's Script mandate: a
  forced add after 3 under-band sessions.

Advisory remains only for record-keeping clauses nothing checks (rule 7's
trade-log record, the checklist's 2:1 target, rule 14's waiver reason). No
whole rule is Advisory.

## Consequences

- Rule 5 stays structurally late in v1: a scheduled check cannot fire at
  exactly −7%. (Restated 2026-12-08, #313, with fills and SPY.) GS gapped
  through it between the 2026-11-19 and 2026-11-20 middays and was cut at −9.73% (fills 2026-11-19 14:36 UTC → 2026-11-20
  17:05 UTC, SPY −5.06% over the same fills, `scripts/performance.py --trips`;
  the midday readings are in `docs/STRATEGY-SPEC.md` §2.3). The misses since the engine arrived
  were timing, not the model ignoring the rule. The fix is v2 rule 5's resting −7% stop, a strategy
  change outside v1.
- The protection monitor stays stop-only. An unattended process gets no sell
  authority; rule 5 exits run inside a routine, through `close_position.py`.
- No rulebook text changes, so no rulebook pin bump. "Manually" already means
  the routine executes the exit rather than a resting order. The prompt hash
  changes as it does for any routine edit.
- Considered and rejected: give the monitor sell authority for rule 5 (an
  unattended seller is a larger risk than a late cut); define momentum and
  move rule 9 into the engine (a strategy change chasing a rule that bounds
  nothing the caps don't already bound); leave all three Advisory (hides the
  difference between a gap and a choice, which is the story the table tells).
