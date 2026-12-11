#!/usr/bin/env python3
"""Independent protection monitor: runs without Claude and without the ledger.

    python3 scripts/protection_monitor.py            # plan and act
    python3 scripts/protection_monitor.py --dry-run  # plan only, no mutation
    python3 scripts/protection_monitor.py --email    # also email when anything is wrong or was done

Reads positions and open orders, verifies coverage (risk_engine.reconciliation),
then performs every due protection action through scripts/replace_stop.py:
renew expiring GTC stops, convert leftover fixed OTO legs to the trailing stop,
tighten trails per the active version's ladder. Standing conditions the rules
say to leave alone (a fixed stop inside the 3% minimum) are reported, not
touched. Nothing here opens positions or closes them.

The ledger is deliberately not consulted: the Sep 8-16 outage showed protection
must not depend on an optional component.

Recovery (ADR 0010 section 5): every live run first reconciles unfinished
intents in the state store (scripts/coordinator.py recover_only), so a dead
writer's intents do not wait for the next routine; the only mutation is
re-placing a stop a dead writer canceled. Each action then runs as its own
coordinated action inside replace_stop. --dry-run only reports the store's
unfinished intents. An unreachable store does not stop the run: actions that
need it refuse, restoration of a naked position still proceeds.

Version binding (ADR 0011): the plan uses the approved version named by
docs/rulebook-pins.json. When the run is not bound to it (STRATEGY_VERSION
missing, malformed or different; rulebook marker or hash off), every action
still goes to replace_stop, which refuses all of them except restoration of a
naked position after an earlier run's cancel; the run exits 6 and always
alerts. Pins that name no approved version leave nothing to plan with:
coverage is still verified and reported, no action runs, exit 6.

With --email the report is sent through scripts/email.sh, which verifies
delivery with Resend; a lost alert must fail the job (ADR 0007), so exit 9
below. A send-only Resend key leaves the email sent but unverified: the report
says alert_delivery "unverified" and the exit is unchanged (ticket #147).

Exit codes (JSON report always on stdout):
    0  all positions covered, every due action done (or nothing due)
    4  broker state unavailable; nothing changed
    5  coverage issue or a held action that leaves protection short of the rule
    6  not bound to the approved strategy version: maintenance refused (replaces 0 or 5)
    7  an action failed but the prior level was restored
    8  INCIDENT: a position may be unprotected (or recovery could not restore one); rerun immediately
    9  the alert could not be delivered (replaces 0, 5, 6 or 10; 4, 7, 8 and 12 keep their code)
   10  state store unavailable: recovery did not run (replaces 0, 5 or 6)
   12  an action acted but its outcome could not be recorded in the store
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from risk_engine.monitor import Plan, plan_protection  # noqa: E402
from risk_engine.reconciliation import reconcile_protection  # noqa: E402
from scripts import alert_delivery, coordinator  # noqa: E402
from scripts.replace_stop import (  # noqa: E402
    EXIT_OK,
    EXIT_RESTORED,
    EXIT_UNPROTECTED,
    Outcome,
    mutate,
    replace_stop,
)
from scripts.state_store import EXIT_STORE_UNAVAILABLE, StoreUnavailable  # noqa: E402
from scripts.strategy_version import VersionBindingError, bind  # noqa: E402
from scripts.validate_order import EXIT_NO_STATE, adapter  # noqa: E402

EXIT_ISSUES = 5
EXIT_VERSION_BINDING = 6
EXIT_ALERT_FAILED = 9
MAX_RERUNS = 3


def execute(plan, replace=replace_stop, reruns=MAX_RERUNS) -> list[dict]:
    """Run each planned action; an UNPROTECTED outcome is retried in place."""
    results = []
    for action in plan.actions:
        outcome = None
        for _ in range(reruns):
            try:
                replace(
                    action.order_id,
                    trail_percent=action.trail_percent,
                    stop_price=action.stop_price,
                )
            except Outcome as got:
                outcome = got
            if outcome is not None and outcome.code != EXIT_UNPROTECTED:
                break
        results.append(
            {
                **action.as_dict(),
                "exit": outcome.code if outcome else None,
                "state": outcome.state if outcome else "no_outcome",
                **({k: v for k, v in outcome.detail.items() if k != "order"} if outcome else {}),
            }
        )
    return results


def worst_exit(plan, results) -> int:
    codes = [r["exit"] for r in results]
    if any(c is None or c == EXIT_UNPROTECTED for c in codes):
        return EXIT_UNPROTECTED
    if any(c == EXIT_RESTORED for c in codes):
        return EXIT_RESTORED
    if any(c == coordinator.EXIT_NOT_RECORDED for c in codes):
        return coordinator.EXIT_NOT_RECORDED
    if plan.issues or any(c != EXIT_OK for c in codes):
        return EXIT_ISSUES
    return 0


def notify(report: dict, run=subprocess.run) -> str:
    """Email the report: "verified", "unverified" (sent, key cannot read status) or "failed"."""
    lines = [f"protection monitor {report['observed_at']} exit {report['exit']}"]
    binding = report.get("version_binding") or {}
    if binding.get("error"):
        lines.append(
            f"VERSION BINDING FAILED (approved {binding.get('approved')}): {binding['error']}"
        )
    recovery = report.get("recovery") or {}
    if recovery.get("exit"):
        lines.append(
            f"RECOVERY {recovery.get('state')} (exit {recovery['exit']}): {recovery.get('reason', '')}"
        )
    lines += [f"RECOVERY ALERT {a}" for a in recovery.get("alerts", [])]
    lines += [f"ISSUE {i}" for i in report["coverage"].get("issues", [])]
    lines += [f"{r['kind']} {r['symbol']} -> {r['state']}" for r in report["results"]]
    lines += [f"HOLD {h}" for h in report["holds"]]
    lines += [f"STANDING {s}" for s in report["standing"]]
    return alert_delivery.send("\n".join(lines), run=run)


def exit_code(code: int, alert_delivered: bool | None) -> int:
    """A lost alert fails the job. It replaces a clean or coverage-issue code so
    the failure is named; any other code (4, 7, 8, 12) is kept as the more
    urgent signal and the report still records alert_delivered."""
    if alert_delivered is False and code in (
        0,
        EXIT_ISSUES,
        EXIT_VERSION_BINDING,
        EXIT_STORE_UNAVAILABLE,
    ):
        return EXIT_ALERT_FAILED
    return code


def recover(binding, read, *, dry_run, run=mutate) -> dict:
    """Recovery-only coordinated action (ADR 0010 section 5); --dry-run reports only."""
    try:
        store = coordinator.open_store()
        if dry_run:
            return {"exit": 0, "state": "status_only", **coordinator.status(store)}
    except StoreUnavailable as exc:
        return {"exit": EXIT_STORE_UNAVAILABLE, "state": "store_unavailable", "reason": str(exc)}
    return coordinator.recover_only(
        store=store,
        writer=coordinator.writer_id("protection-monitor"),
        read=read,
        run=run,
        binding=binding,
    )


def run_monitor(
    now,
    *,
    dry_run=False,
    email=False,
    read=adapter,
    replace=replace_stop,
    send=notify,
    environ=None,
    recovery=None,
) -> dict:
    """One monitor pass; returns the report (its "exit" is the process exit code)."""
    try:
        binding = bind(os.environ if environ is None else environ)
        version = binding.as_dict()
    except VersionBindingError as exc:
        binding, version = None, {"approved": None, "engine": None, "error": str(exc)}
    # Recovery first, so the plan sees any stop it re-placed.
    recovered = (recovery or recover)(binding, read, dry_run=dry_run)
    try:
        positions = read("positions")
        orders = read("orders", "open")
        plan = (
            plan_protection(positions, orders, now, binding.params)
            if binding
            else Plan(coverage=reconcile_protection(positions, orders, now))
        )
    except SystemExit as exc:
        return {
            "exit": EXIT_NO_STATE,
            "state": "broker_state_unavailable",
            "adapter_exit": exc.code,
            "version_binding": version,
            "recovery": recovered,
        }
    except (ValueError, TypeError, KeyError) as exc:
        return {
            "exit": EXIT_NO_STATE,
            "state": "unreadable_broker_state",
            "error": str(exc),
            "version_binding": version,
            "recovery": recovered,
        }
    results = [] if dry_run else execute(plan, replace=partial(replace, binding=binding))
    code = worst_exit(plan, results) if not dry_run else (EXIT_ISSUES if plan.issues else 0)
    if version["error"] and code in (0, EXIT_ISSUES):
        code = EXIT_VERSION_BINDING
    if recovered["exit"] == EXIT_UNPROTECTED or (
        recovered["exit"] and code in (0, EXIT_ISSUES, EXIT_VERSION_BINDING)
    ):
        code = (
            recovered["exit"]
            if recovered["exit"] in (EXIT_UNPROTECTED, EXIT_STORE_UNAVAILABLE)
            else EXIT_ISSUES
        )
    report = {
        "exit": code,
        "dry_run": dry_run,
        "strategy_version": version["engine"],
        "version_binding": version,
        "observed_at": now.isoformat(),
        "recovery": recovered,
        "results": results,
        **plan.as_dict(),
    }
    restored = any(
        r.get("reason") == "restored" for r in recovered.get("recovery", []) if isinstance(r, dict)
    )
    delivery = send(report) if email and (code != 0 or results or restored) else None
    if delivery not in (
        None,
        alert_delivery.VERIFIED,
        alert_delivery.UNVERIFIED,
        alert_delivery.FAILED,
    ):
        raise ValueError(f"unknown alert delivery verdict {delivery!r}")
    alert_delivered = None if delivery is None else delivery != alert_delivery.FAILED
    report["alert_delivery"] = delivery
    report["alert_delivered"] = alert_delivered
    report["exit"] = exit_code(code, alert_delivered)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--dry-run", action="store_true", help="plan only; no broker mutation")
    parser.add_argument(
        "--email", action="store_true", help="send the report when exit != 0 or an action ran"
    )
    args = parser.parse_args()
    report = run_monitor(datetime.now(timezone.utc), dry_run=args.dry_run, email=args.email)
    print(json.dumps(report, indent=2, default=str))
    return report["exit"]


if __name__ == "__main__":
    raise SystemExit(main())
