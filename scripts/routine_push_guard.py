#!/usr/bin/env python3
"""Routine push guard (#280): halt trading when a routine-authored commit on
main touches code, the rulebook or its pins.

Cloud routines push straight to an unprotected main (routines/README.md). A
routine steered by injected text could, in one push, edit the rulebook and
re-pin its hash, or weaken a gate. This guard does not prevent that push; it
detects it after the fact and writes a `trading-halt` event to the committed
state store (scripts/trading_halt.py). The strategy-version gate refuses every
run while a halt is active, until the owner reviews the commit and clears it
(docs/RUNBOOK.md, "Trading halted by the routine push guard").

**A routine commit** is one whose author or committer email is
ROUTINE_EMAIL. Observed on every cloud-routine commit on main (e.g. c2d69fd
"pre-market research 2026-12-11": `Claude <noreply@anthropic.com>`), while the
Actions `actor` of those pushes is the owner's login, so the pusher cannot tell
them apart. Owner sessions commit under the owner's identity; workflows under
github-actions[bot] or the state store's fallback identity. The email is set
by the cloud environment, not verified by GitHub: a routine that rewrites its
git identity evades the guard (accepted, docs/THREAT-MODEL.md T1.2).

**What trips it**, per first-parent commit on main after BASELINE:
- any path under GUARDED_PREFIXES or equal to GUARDED_FILES;
- in state/events.jsonl, a removed line (the store is append-only), an added
  `trading-halt` or `trading-halt-clear` line (only this guard halts and only
  the owner clears), or an added line that is not a JSON object.

**Range**: every scan reads main from BASELINE (main when the guard shipped)
to the tip, and skips commits a halt already names, cleared or not. A clear
never moves the range, so a routine that forges one is caught by the next
scan. Every scan covers the whole range, so a push whose workflows were
skipped (`[skip ci]`) is caught by the next scheduled or push-triggered run.
Three routine commits before BASELINE touched guarded paths and are accepted
as history: 6d1fc06 and c92afde (weekly reviews editing the rulebook before
ADR 0011's pin) and 80de30d (editing scripts/build_dashboard_data.py).

    python3 scripts/routine_push_guard.py scan --writer routine-push-guard-<run id>
    python3 scripts/routine_push_guard.py status
    python3 scripts/routine_push_guard.py --local clear --halt <id> --reason "<what was reviewed>"

Exit codes: 0 no new finding (an earlier halt may still be active: `status`)
· 2 usage or git error (bad base, unknown halt, empty reason) · 3 tripped: a
halt was written · 10 store unavailable (a finding could not be recorded).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.state_store import (  # noqa: E402
    STATE_FILE,
    GitError,
    StateStore,
    StoreUnavailable,
    local_store,
    new_event,
)
from scripts.trading_halt import CLEAR_KIND, HALT_KIND, active_halts, halted_shas  # noqa: E402

ROUTINE_EMAIL = "noreply@anthropic.com"
GUARDED_PREFIXES = (
    "risk_engine/",
    "scripts/",
    "ledger/",
    "prompts/",
    "routines/",
    ".claude/",
    ".github/",
)
GUARDED_FILES = ("docs/rulebook-pins.json", "memory/TRADING-STRATEGY.md", "pyproject.toml")
BASELINE = "f564dd00c27188b2bf776317e3a97bffebeb010b"
BRANCH = "main"  # halts live on main whatever ALPACA_PROFILE says: the gate reads main's file
EXIT_OK, EXIT_USAGE, EXIT_TRIPPED, EXIT_STORE_UNAVAILABLE = 0, 2, 3, 10


@dataclass(frozen=True)
class Result:
    head: str
    scanned: int
    halt: dict | None  # the halt this scan wrote, if any
    active: list[dict] = field(default_factory=list)  # every active halt after the scan

    @property
    def tripped(self) -> bool:
        return self.halt is not None


def guarded(path: str) -> bool:
    return path in GUARDED_FILES or path.startswith(GUARDED_PREFIXES)


def _state_reasons(diff: str) -> list[str]:
    reasons: list[str] = []
    for line in diff.splitlines():
        if line.startswith(("---", "+++")):
            continue
        if line.startswith("-"):
            reasons.append(f"{STATE_FILE}: removed a line (the store is append-only)")
        elif line.startswith("+"):
            try:
                kind = json.loads(line[1:]).get("kind")
            except (ValueError, AttributeError):
                reasons.append(f"{STATE_FILE}: added a line that is not a JSON object")
                continue
            if kind in (HALT_KIND, CLEAR_KIND):
                reasons.append(f"{STATE_FILE}: {kind} written by a routine")
    return sorted(set(reasons))


def _commits(store: StateStore, base: str, head: str) -> list[tuple[str, str, str, str, list[str]]]:
    """(sha, author, committer, subject, paths) for each first-parent commit in
    base..head, oldest first; a merge's paths are its diff against its first parent."""
    sep = "\x1e"
    out = store._git(
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--no-renames",
        "--reverse",
        "--name-only",
        f"--format={sep}%H%x00%ae%x00%ce%x00%s",
        f"{base}..{head}",
    )
    commits = []
    for record in out.split(sep)[1:]:
        header, _, names = record.partition("\n")
        sha, author, committer, subject = header.split("\x00", 3)
        commits.append((sha, author, committer, subject, names.split()))
    return commits


def _finding(store: StateStore, commit: tuple[str, str, str, str, list[str]]) -> dict | None:
    sha, author, committer, subject, paths = commit
    if ROUTINE_EMAIL not in (author.lower(), committer.lower()):
        return None
    reasons = sorted(p for p in paths if guarded(p))
    if STATE_FILE in paths:
        reasons += _state_reasons(
            store._git("diff", "--no-renames", "-U0", f"{sha}^1", sha, "--", STATE_FILE)
        )
    if not reasons:
        return None
    return {"sha": sha, "author": author, "subject": subject, "reasons": reasons}


def scan(store: StateStore, *, baseline: str | None = None, writer: str) -> Result:
    """Scan main after the baseline; write one halt naming every new finding."""
    base = baseline or BASELINE
    snap = store.fetch()
    head = snap.base
    try:
        store._git("merge-base", "--is-ancestor", base, head)
    except GitError:
        raise ValueError(f"scan base {base} is not an ancestor of {BRANCH} {head}") from None
    commits = _commits(store, base, head)
    known = halted_shas(snap.events)
    found = [f for f in (_finding(store, c) for c in commits if c[0] not in known) if f]
    if not found:
        return Result(head, len(commits), None, active_halts(snap.events))
    halt = new_event(HALT_KIND, writer, head=head, commits=found)
    done = store.commit(snap, [halt], writer=writer, intent=f"halt-{head[:12]}")
    return Result(head, len(commits), halt, active_halts(done.events))


def clear(store: StateStore, halt_id: str, *, reason: str, writer: str) -> dict:
    """Append the owner's clear for one active halt."""
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("a clear needs a non-empty reason: what was reviewed")
    snap = store.fetch()
    active = {e["id"] for e in active_halts(snap.events)}
    if halt_id not in active:
        raise ValueError(f"no active halt {halt_id!r}; active: {sorted(active) or 'none'}")
    event = new_event(CLEAR_KIND, writer, halt=halt_id, reason=reason)

    def still_active(events: list[dict]) -> bool:  # another clear may have landed first
        rest = (x for x in events if x["id"] != event["id"])
        return halt_id in {e["id"] for e in active_halts(rest)}

    store.commit(
        snap, [event], writer=writer, intent=f"clear-{halt_id[:12]}", still_wins=still_active
    )
    return event


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", default=".", help="git repository whose origin is the store")
    parser.add_argument(
        "--local", action="store_true", help="write through the state store's dedicated clone"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("scan", help="scan main and halt on a routine commit to guarded paths")
    s.add_argument("--writer", required=True, help="routine-push-guard-<run id>")
    sub.add_parser("status", help="print the active halts")
    c = sub.add_parser("clear", help="owner: clear one active halt after review")
    c.add_argument("--halt", required=True, help="the halt event id")
    c.add_argument("--reason", required=True, help="what was reviewed and why trading resumes")
    c.add_argument("--writer", default="owner-local")
    args = parser.parse_args(argv)

    try:
        store = StateStore(args.repo, branch=BRANCH)
        if args.local:
            try:
                url = store._git("remote", "get-url", "origin").strip()
            except GitError as exc:
                raise StoreUnavailable(f"no origin to clone for local mode: {exc}") from None
            store = local_store(url, branch=BRANCH)
        if args.command == "scan":
            result = scan(store, writer=args.writer)
            print(
                json.dumps(
                    {
                        "tripped": result.tripped,
                        "head": result.head,
                        "scanned": result.scanned,
                        "halt": result.halt,
                        "active": [e["id"] for e in result.active],
                    }
                )
            )
            if result.tripped:
                print(
                    f"::error::TRADING HALTED: routine commit touched guarded paths; halt "
                    f"{result.halt['id']}. Review and clear: docs/RUNBOOK.md",
                    file=sys.stderr,
                )
                return EXIT_TRIPPED
            if result.active:
                print(
                    f"::warning::trading still halted: {[e['id'] for e in result.active]}",
                    file=sys.stderr,
                )
            return EXIT_OK
        if args.command == "status":
            for event in active_halts(store.fetch().events):
                print(json.dumps(event))
            return EXIT_OK
        event = clear(store, args.halt, reason=args.reason, writer=args.writer)
        print(json.dumps({"cleared": args.halt, "id": event["id"]}))
        return EXIT_OK
    except StoreUnavailable as exc:
        print(json.dumps({"state": "store_unavailable", "reason": str(exc)}), file=sys.stderr)
        return EXIT_STORE_UNAVAILABLE
    except (ValueError, GitError) as exc:
        print(json.dumps({"state": "usage", "reason": str(exc)}), file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
