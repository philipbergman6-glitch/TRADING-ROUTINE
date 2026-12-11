---
type: adr
tags:
  - adr
---

# ADR 0008. Daily equity reconciles to SIP closes, with recorded exceptions

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0008-equity-reconciles-to-sip-closes-with-recorded-exceptions.md`.

> Date: 2026-10-12. Status: accepted.

## Decision (quoted, first paragraph)

> **Cash and holdings reconcile to the cent, with no tolerance.** Every cash-moving activity (FILL, FEE, JNLC, and the dividend/interest/transfer types Alpaca documents) is summed and must equal `/account` cash; signed fill quantities must equal `/positions`. No price is involved, so any difference is a missing or unknown activity. Activity types this module does not know, and quantity-moving ones (JNLS, splits, reorganisations), are rejected rather than ignored. 2. **Past sessions are priced at the SIP daily close, tolerance $1.** Broker portfolio-history equity equals cash plus held lots at …
