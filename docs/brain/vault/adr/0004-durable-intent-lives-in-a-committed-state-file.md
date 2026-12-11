---
type: adr
tags:
  - adr
---

# ADR 0004. Durable intent lives in a committed state file; git push is the lock

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0004-durable-intent-lives-in-a-committed-state-file.md`.

> Date: 2026-10-12. Status: accepted. Resolves [#97](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/97) on map [#93](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/93).

## Decision (quoted, first paragraph)

> 

Cites: [[adr/0003-versioned-strategy-params-and-independent-protection|ADR 0003]].

## Linked notes

### Routines

- [[routines/market-open|market-open]]
- [[routines/midday|midday]]

### Decisions

- [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]]
- [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]]
- [[adr/0012-run-records-live-in-the-state-store|ADR 0012]]
- [[adr/0014-isolated-drill-account-with-key-only-isolation-and-a-committed-pin|ADR 0014]]
