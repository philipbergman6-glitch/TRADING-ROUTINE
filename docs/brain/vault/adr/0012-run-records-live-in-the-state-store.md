---
type: adr
tags:
  - adr
---

# ADR 0012. Run records: two lines per run in the state store, written by the run itself

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0012-run-records-live-in-the-state-store.md`.

> Date: 2026-10-12. Status: accepted. Resolves [#108](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/108) on map [#93](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/93). Builds on ADR 0004 (store: append-only `state/events.jsonl` on `main`, push is the compare-and-swap, fail closed) and ADR 0010 (read-only routines report in their run record, never take the lease).

## Decision (quoted, first paragraph)

> 

Cites: [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]].

## Linked notes

### Routines

- [[routines/close_position|close_position]]
- [[routines/daily-summary|daily-summary]]
- [[routines/market-open|market-open]]
- [[routines/midday|midday]]
- [[routines/pre-market|pre-market]]
- [[routines/weekly-review|weekly-review]]

### Decisions

- [[adr/0003-versioned-strategy-params-and-independent-protection|ADR 0003]]
