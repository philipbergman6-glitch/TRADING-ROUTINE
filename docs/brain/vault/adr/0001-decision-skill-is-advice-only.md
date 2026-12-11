---
type: adr
tags:
  - adr
---

# ADR Decision skill is advice-only; execution stays in /trade

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0001-decision-skill-is-advice-only.md`.

> 

## Decision (quoted, first paragraph)

> The research-driven decision skill produces a ranked **decision** (TRADE/PASS verdicts + rationale) but never places orders. Execution — order placement, GTC trailing stop, and trade logging — remains the sole job of `/trade`, which already enforces the hard mechanical rules at the boundary.
