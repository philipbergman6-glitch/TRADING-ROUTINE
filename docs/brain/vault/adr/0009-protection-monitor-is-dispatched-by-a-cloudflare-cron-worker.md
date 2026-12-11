---
type: adr
tags:
  - adr
---

# ADR The protection monitor is dispatched every 30 minutes by a Cloudflare cron Worker

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0009-protection-monitor-is-dispatched-by-a-cloudflare-cron-worker.md`.

> Date: 2026-10-12. Status: accepted (deployment pending the owner). Resolves Wayfinder ticket [#123](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/123) (map [#93](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/93)).

## Decision (quoted, first paragraph)

> **Dispatcher: a Cloudflare Worker with a cron trigger** (`dispatcher/worker.js`, `dispatcher/wrangler.toml`). Slots `0,30 13-20 * * MON-FRI` UTC, the same slots as the workflow's own cron (13:00–20:30Z is 09:00–16:30 ET in EDT and 08:00–15:30 ET in EST, so in winter the last half hour before the 16:00 close has no slot; *Corrected 2026-12-08.*) Each slot POSTs `workflow_dispatch` for `protection-monitor.yml` on `main` with `dry_run=false`, i.e. the live run the schedule would have made. 2. **Credential: one fine-grained PAT, `GH_DISPATCH_TOKEN`**, scoped to this repository with *Actions: read …

Cites: [[adr/0007-protection-check-service-level|ADR 0007]].
