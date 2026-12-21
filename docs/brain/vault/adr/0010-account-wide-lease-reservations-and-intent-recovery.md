---
type: adr
tags:
  - adr
---

# ADR 0010. The coordinator: one account-wide lease, reservations derived from intents, recovery that only restores coverage

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0010-account-wide-lease-reservations-and-intent-recovery.md`.

> Date: 2026-10-12. Status: accepted. Resolves [#99](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/99) on map [#93](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/93). Builds on ADR 0004 (store: append-only `state/` JSONL on `main`, push is the compare-and-swap, fail closed) and ADR 0005 (identity: intent, attempt, position lifecycle). Neither is redefined here. Implementation is [#100](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/100) on the store mechanics of [#115](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/115).

## Decision (quoted, first paragraph)

> 

Cites: [[adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing|ADR 0002]], [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]], [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]], [[adr/0006-recovery-exit-codes-derive-from-broker-coverage|ADR 0006]].

## Linked notes

### Routines

- [[routines/close_position|close_position]]
- [[routines/daily-summary|daily-summary]]
- [[routines/market-open|market-open]]
- [[routines/midday|midday]]
- [[routines/pre-market|pre-market]]
- [[routines/protection-monitor|protection-monitor]]
- [[routines/weekly-review|weekly-review]]

### Decisions

- [[adr/0007-protection-check-service-level|ADR 0007]]
- [[adr/0012-run-records-live-in-the-state-store|ADR 0012]]
