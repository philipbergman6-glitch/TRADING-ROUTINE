---
type: hub
tags:
  - hub
---

# Decisions

Up: [[Home]]

Architecture decision records, `docs/adr/`.

- [[adr/0001-decision-skill-is-advice-only|ADR Decision skill is advice-only; execution stays in /trade]]
- [[adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing|ADR A buy is protected by an OTO fixed leg, converted to a trailing stop after fill]]
- [[adr/0003-versioned-strategy-params-and-independent-protection|ADR 0003. Versioned strategy parameters and an independent protection monitor]]
- [[adr/0004-durable-intent-lives-in-a-committed-state-file|ADR 0004. Durable intent lives in a committed state file; git push is the lock]]
- [[adr/0005-intent-attempt-and-position-lifecycle-identity|ADR 0005. Execution identity: intent, attempt and position lifecycle]]
- [[adr/0006-recovery-exit-codes-derive-from-broker-coverage|ADR 0006. Recovery exit codes derive from broker coverage]]
- [[adr/0007-protection-check-service-level|ADR Protection checks have a 90-minute service level, measured by the heartbeat from run history, and a lost alert fails the job]]
- [[adr/0008-equity-reconciles-to-sip-closes-with-recorded-exceptions|ADR 0008. Daily equity reconciles to SIP closes, with recorded exceptions]]
- [[adr/0009-protection-monitor-is-dispatched-by-a-cloudflare-cron-worker|ADR The protection monitor is dispatched every 30 minutes by a Cloudflare cron Worker]]
- [[adr/0010-account-wide-lease-reservations-and-intent-recovery|ADR 0010. The coordinator: one account-wide lease, reservations derived from intents, recovery that only restores coverage]]
- [[adr/0011-mutations-bind-to-the-approved-strategy-version|ADR 0011. Mutations bind to the approved strategy version; only restoration is exempt]]
- [[adr/0012-run-records-live-in-the-state-store|ADR 0012. Run records: two lines per run in the state store, written by the run itself]]
- [[adr/0013-a-floor-preserving-fixed-stop-is-permitted-protection|ADR 0013. A floor-preserving fixed stop is permitted protection]]
- [[adr/0014-isolated-drill-account-with-key-only-isolation-and-a-committed-pin|ADR 0014. Isolated drill account: separate key names, one pair per process, committed account pin]]
- [[adr/0015-selection-is-model-judgement-risk-is-engine-enforced|ADR 0015. Selection is model judgement; risk is engine-enforced]]
- [[adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock|ADR 0016. Routines refuse outside their session window on the broker's clock]]
- [[adr/0017-the-engine-refuses-input-that-contradicts-itself|ADR 0017. The engine refuses input that contradicts itself]]
