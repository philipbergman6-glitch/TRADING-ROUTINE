---
type: adr
tags:
  - adr
---

# ADR A buy is protected by an OTO fixed leg, converted to a trailing stop after fill

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing.md`.

> Status: accepted; the conversion is amended by ADR 0013 (a fixed stop is held while converting would lower the floor) and, under v2, by ADR 0003 (convert at +5%). Resolves Wayfinder ticket [#36](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/36). Rests on the empirical findings in [`docs/research/0001-alpaca-atomic-entry-plus-protective-stop.md`](../research/0001-alpaca-atomic-entry-plus-protective-stop.md).

## Decision (quoted, first paragraph)

> Every buy is submitted as a single `oto` order carrying a **fixed** `stop_price` leg at the rule-4 distance (9.5–10.5% below entry). Once the entry fills completely, a separate step cancels that leg and places the standalone 10% GTC `trailing_stop` the strategy actually wants. The position is therefore protected from the instant it exists, and converges on a trailing stop shortly after.

Cites: [[adr/0003-versioned-strategy-params-and-independent-protection|ADR 0003]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0013-a-floor-preserving-fixed-stop-is-permitted-protection|ADR 0013]].

## Linked notes

### Routines

- [[routines/market-open|market-open]]
- [[routines/midday|midday]]

### Decisions

- [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]]

### Rulebook

- [[Rulebook|Rulebook]]
