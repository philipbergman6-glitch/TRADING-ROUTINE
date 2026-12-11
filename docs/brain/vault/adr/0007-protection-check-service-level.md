---
type: adr
tags:
  - adr
---

# ADR Protection checks have a 90-minute service level, measured by the heartbeat from run history, and a lost alert fails the job

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0007-protection-check-service-level.md`.

> Date: 2026-10-12. Status: accepted. Resolves Wayfinder ticket [#103](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/103) (map [#93](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/93)).

## Decision (quoted, first paragraph)

> **The number: 90 minutes.** While the exchange is open (09:30 ET to the close, 13:00 on early closes, on the NYSE sessions of `risk_engine/market_calendar.py`; *Corrected 2026-12-08.*) the newest *successful* protection check is never older than 90 minutes. That is three 30-minute cron slots — it tolerates two consecutive dropped slots and is the smallest bound that separates a scheduler hiccup from nobody watching. It is a target the deployed scheduler is measured against, not a description of it: GitHub cron breaches it every session today, and that breach is now reported rather than hidden …

Cites: [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010]].

## Linked notes

### Routines

- [[routines/market-open|market-open]]
- [[routines/midday|midday]]
- [[routines/protection-monitor|protection-monitor]]

### Decisions

- [[adr/0009-protection-monitor-is-dispatched-by-a-cloudflare-cron-worker|ADR 0009]]
