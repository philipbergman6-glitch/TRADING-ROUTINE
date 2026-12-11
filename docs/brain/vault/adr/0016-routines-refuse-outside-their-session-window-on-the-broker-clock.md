---
type: adr
tags:
  - adr
---

# ADR 0016. Routines refuse outside their session window on the broker's clock

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock.md`.

> Date: 2026-12-08. Status: accepted. Wayfinder ticket #303 (map #236).

## Decision (quoted, first paragraph)

> A routine whose work belongs to part of the exchange day checks the **session window** itself, from the broker's clock, before it does anything that trades or marks:

## Linked notes

### Routines

- [[routines/daily-summary|daily-summary]]
- [[routines/market-open|market-open]]

### Decisions

- [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]]
