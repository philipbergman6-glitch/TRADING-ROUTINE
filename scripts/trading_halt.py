"""Trading halt (#280): a flag in the committed state store that stops every
mutation until the owner clears it.

The routine push guard (scripts/routine_push_guard.py) appends a `trading-halt`
event when a routine-authored commit on main touches code, the rulebook or its
pins. The owner lifts it with a `trading-halt-clear` event naming the halt
(docs/RUNBOOK.md, "Trading halted by the routine push guard"). The strategy
version gate (scripts/strategy_version.py) reads the state file and refuses
while any halt is active; protective-stop restoration still proceeds under the
approved version's parameters (ADR 0011).

A halt or clear event that fails its schema, or a clear naming no earlier halt,
raises HaltStateError: the gate refuses rather than guess whether trading is
halted.
"""

from __future__ import annotations

import re
from typing import Iterable

HALT_KIND = "trading-halt"
CLEAR_KIND = "trading-halt-clear"
SHA = re.compile(r"[0-9a-f]{40}")
RUNBOOK = 'docs/RUNBOOK.md, "Trading halted by the routine push guard"'


class HaltStateError(ValueError):
    """A halt or clear event in the state store is malformed or dangling."""


def _text(event: dict, field: str) -> str:
    value = event.get(field)
    if not isinstance(value, str) or not value.strip():
        raise HaltStateError(f"{event['kind']} {event['id']}: {field!r} must be non-empty text")
    return value


def _sha(event: dict, field: str) -> str:
    value = event.get(field)
    if not isinstance(value, str) or not SHA.fullmatch(value):
        raise HaltStateError(
            f"{event['kind']} {event['id']}: {field!r} must be a full commit sha, got {value!r}"
        )
    return value


def check_halt(event: dict) -> dict:
    _sha(event, "head")
    commits = event.get("commits")
    if not isinstance(commits, list) or not commits:
        raise HaltStateError(f"{HALT_KIND} {event['id']}: 'commits' must be a non-empty list")
    for commit in commits:
        if (
            not isinstance(commit, dict)
            or not isinstance(commit.get("sha"), str)
            or not SHA.fullmatch(commit["sha"])
            or not isinstance(commit.get("subject"), str)
            or not isinstance(commit.get("author"), str)
            or not isinstance(commit.get("reasons"), list)
            or not commit["reasons"]
            or not all(isinstance(r, str) and r for r in commit["reasons"])
        ):
            raise HaltStateError(
                f"{HALT_KIND} {event['id']}: 'commits' entries need sha, author, subject "
                f"and non-empty reasons, got {commit!r}"
            )
    return event


def check_clear(event: dict) -> dict:
    _text(event, "halt")
    _text(event, "reason")
    return event


def active_halts(events: Iterable[dict]) -> list[dict]:
    """Halt events, in file order, that no later clear names."""
    halts: dict[str, dict] = {}
    for event in events:
        if event["kind"] == HALT_KIND:
            halts[event["id"]] = check_halt(event)
        elif event["kind"] == CLEAR_KIND:
            target = check_clear(event)["halt"]
            if target not in halts:
                raise HaltStateError(
                    f"{CLEAR_KIND} {event['id']} names no earlier halt: {target!r}"
                )
            halts.pop(target)
    return list(halts.values())


def halted_shas(events: Iterable[dict]) -> set[str]:
    """Every commit any halt (active or cleared) already names."""
    return {
        commit["sha"]
        for event in events
        if event["kind"] == HALT_KIND
        for commit in check_halt(event)["commits"]
    }


def refusal(halts: list[dict]) -> str:
    """The gate's refusal text: each active halt, its commits and how to clear it."""
    parts = []
    for event in halts:
        commits = "; ".join(
            f"{c['sha'][:12]} {c['subject']!r} touched {', '.join(c['reasons'])}"
            for c in event["commits"]
        )
        parts.append(f"halt {event['id']} ({event['at']}): {commits}")
    return (
        f"TRADING HALTED by the routine push guard (#280): {' | '.join(parts)}. "
        f"The owner reviews and clears it: {RUNBOOK}"
    )
