---
type: adr
tags:
  - adr
---

# ADR 0015. Selection is model judgement; risk is engine-enforced

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md`.

> Date: 2026-12-06. Status: accepted. Wayfinder tickets #247 (decision, HITL with the owner), #249 (implementation).

## Decision (quoted, first paragraph)

> A rule may stay with the model only when it is **selection, not safety**, and only with its **mechanical bound** named: the engine or script rules that cap the harm a bad call can do. That is a new enforcement class, **Judgement**. Anything that is a numeric threshold on risk is mechanised.
