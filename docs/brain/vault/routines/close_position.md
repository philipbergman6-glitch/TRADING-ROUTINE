---
type: routine
tags:
  - routine
---

# Routine close_position

Up: [[Routines]] · [[Home]]

Source: `scripts/close_position.py`.

## What it does (quoted)

> Close a position through a resumable cancel -> close (spec section 6: recovered exits).

Decisions it cites: [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]], [[adr/0006-recovery-exit-codes-derive-from-broker-coverage|ADR 0006]], [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]], [[adr/0012-run-records-live-in-the-state-store|ADR 0012]].
