---
type: adr
tags:
  - adr
---

# ADR 0005. Execution identity: intent, attempt and position lifecycle

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0005-intent-attempt-and-position-lifecycle-identity.md`.

> Date: 2026-10-12. Status: accepted. Amends ADR 0003 §3 (deterministic client order IDs are kept as *attempt* IDs; they stop being the unit of identity or the evidence of completion).

## Decision (quoted, first paragraph)

> Three concepts replace "the client order id":

Cites: [[adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing|ADR 0002]], [[adr/0003-versioned-strategy-params-and-independent-protection|ADR 0003]], [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011]], [[adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock|ADR 0016]].

## Linked notes

### Routines

- [[routines/close_position|close_position]]
- [[routines/market-open|market-open]]
- [[routines/midday|midday]]
