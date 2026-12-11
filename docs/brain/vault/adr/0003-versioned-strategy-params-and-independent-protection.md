---
type: adr
tags:
  - adr
---

# ADR 0003. Versioned strategy parameters and an independent protection monitor

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0003-versioned-strategy-params-and-independent-protection.md`.

> Date: 2026-09-20. Status: accepted; §3 amended by ADR 0005 (client order ids are attempts of an intent, not the unit of identity); §1 amended by ADR 0011 (the approved version comes from `docs/rulebook-pins.json`; `STRATEGY_VERSION` must agree with it and unset is refused, not v1).

## Decision (quoted, first paragraph)

> Engine constants live in `risk_engine/versions.py` as frozen `StrategyParams` (`V1`, `V2`). Every engine function takes `params`; every CLI reads `STRATEGY_VERSION` once at its boundary. Unset means v1; unknown is a hard error. 2. Protection is enforced by `scripts/protection_monitor.py` on a GitHub Actions cron, planned by the pure `risk_engine/monitor.py`, executed only through `scripts/replace_stop.py`. It never consults the ledger and never opens or closes positions. 3. Buys and exits carry deterministic client order IDs (`en-<day>-<sym>`, `cl-<day>-<sym>`) and look the ID up before …

Cites: [[adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing|ADR 0002]], [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005]], [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011]], [[adr/0012-run-records-live-in-the-state-store|ADR 0012]].

## Linked notes

### Decisions

- [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]]
