---
type: adr
tags:
  - adr
---

# ADR 0017. The engine refuses input that contradicts itself

Up: [[Decisions]] · [[Home]]

Source: `docs/adr/0017-the-engine-refuses-input-that-contradicts-itself.md`.

> Date: 2026-12-08. Status: accepted. Wayfinder ticket #306 (map #236).

## Decision (quoted, first paragraph)

> The engine's value types (`risk_engine/models.py`) refuse, by raising, any value whose sign or range is implied by what it means, and any snapshot whose numbers disagree with each other. Raising is never an approval: a broker snapshot the engine refuses makes `scripts/validate_order.py` exit 4 ("could not establish broker state"), which stops `scripts/alpaca.sh` before any POST, and any other exception inside the mutation gate becomes a `CheckFailed` refusal.
