# Decision skill is advice-only; execution stays in /trade

## Context

A research-driven decision skill (`/conviction`) was added next to `/trade`.
`/trade` already places the order, sets the GTC trailing stop, logs the trade,
and enforces the hard mechanical rules at the boundary. The open question was
whether the new skill should place orders too.

## Decision

The research-driven decision skill produces a ranked **decision** (TRADE/PASS
verdicts + rationale) but never places orders. Execution — order placement,
GTC trailing stop, and trade logging — remains the sole job of `/trade`, which
already enforces the hard mechanical rules at the boundary.

**Why:** Two experiments depend on this seam. (1) Reliability: the decision is
written down and gradeable *before* any money moves, so we can later audit
whether the agent's judgment respected the strategy independent of the outcome.
(2) System coherence: keeping a human confirm + the validated `/trade` path
between the decision and the live position keeps the existing routines reacting
to a *real, rule-checked* position rather than to an unvetted auto-order.

## Consequences

- Acting on a decision takes two steps: the skill's written decision, then a
  human-confirmed `/trade` run. The skill hands off; it cannot trade alone.
- The skill makes read-only broker calls (account, positions, orders); every
  order it leads to passes through `/trade`'s validation.
- Every decision, TRADE or PASS, is logged to `memory/RESEARCH-LOG.md`, so
  judgment can be graded apart from outcome.

## Considered and rejected

Having the skill place the order directly (one clean run, but it collapses the
auditable gap and removes the human gate).
