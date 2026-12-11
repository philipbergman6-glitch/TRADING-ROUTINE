---
type: adr
tags:
  - adr
---

# ADR 0014. Isolated drill account: separate key names, one pair per process, committed account pin

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0014-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md`.

> Date: 2026-10-12. Status: accepted. Wayfinder ticket #111 (map #93), research 0010. Renumbered from 0004 on 2026-12-06 (#262): 0004 is the committed state store, and mentions of "ADR 0004" before that date mean the state store unless they are about drill keys or the account pin.

## Decision (quoted, first paragraph)

> Drill credentials use distinct names, `DRILL_ALPACA_API_KEY` / `DRILL_ALPACA_SECRET_KEY`, in a separate local file `.env.drill` and separate GitHub secrets. The `ALPACA_*` names stay production-only. - `scripts/alpaca.sh` (and `scripts/heartbeat.py`) select the pair by `ALPACA_PROFILE` (`production` default, or `drill`; also `--account`). A process holding both pairs is refused (exit 6) before any HTTP call, so a drill can never silently pick up production keys or vice versa. - Each profile's expected `account_number` (and `id`) is committed in `scripts/accounts.json`. Every mutating …

Cites: [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004]].
