---
type: adr
tags:
  - adr
---

# ADR 0006. Recovery exit codes derive from broker coverage

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0006-recovery-exit-codes-derive-from-broker-coverage.md`.

> Date: 2026-10-12. Status: accepted.

## Decision (quoted, first paragraph)

> Before classifying any refusal or pre-mutation read failure, each script reads the symbol's **verified coverage** through `risk_engine.reconciliation` — the same conservative definition `doctor.py --broker` uses (unexpired GTC stops resting as `new` for the full held quantity). A held position without verified coverage is exit 8 whichever process removed the stop. Exit 3 now means nothing changed and nothing held is uncovered: a verified stop rests, or the symbol is not held. *Corrected 2026-12-08:* this read "a verified stop rests and nothing changed", but an entry refused on a flat book and …

## Linked notes

### Routines

- [[routines/close_position|close_position]]

### Decisions

- [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]]
- [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011]]
