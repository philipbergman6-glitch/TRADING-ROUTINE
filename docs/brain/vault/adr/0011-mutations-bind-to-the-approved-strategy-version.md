---
type: adr
tags:
  - adr
---

# ADR 0011. Mutations bind to the approved strategy version; only restoration is exempt

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0011-mutations-bind-to-the-approved-strategy-version.md`.

> Date: 2026-10-12. Status: accepted. Amends ADR 0003 §1 ("unset means v1"). Wayfinder ticket #106.

## Decision (quoted, first paragraph)

> **One source for the approved version: `"active"` in `docs/rulebook-pins.json`.** The approved version is the one named there, with a pin (sha256) and no `until`. - A GitHub repository variable lives outside git and outside review, and reaches only Actions: cloud routines and local sessions never see it. It cannot be the one source for all three contexts. - The rulebook marker sits in the file whose integrity is in question. The weekly review once edited the rulebook without a bump (rule 14, `c92afde`). A marker cannot vouch for the text around it. - The pins file is changed only by a …

Cites: [[adr/0003-versioned-strategy-params-and-independent-protection|ADR 0003]], [[adr/0006-recovery-exit-codes-derive-from-broker-coverage|ADR 0006]].

## Linked notes

### Routines

- [[routines/market-open|market-open]]
- [[routines/midday|midday]]
- [[routines/protection-monitor|protection-monitor]]

### Decisions

- [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]]
