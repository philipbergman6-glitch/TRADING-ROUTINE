#!/usr/bin/env python3
"""Replace a resting protective stop (trailing or fixed), resumably.

The one sanctioned path for cancel -> replace (midday tighten, fixed-leg
conversion). Every step is derived from broker state, so rerunning the same
command after a crash, timeout or lost response resumes instead of duplicating:

    python3 scripts/replace_stop.py --order-id OLD_BROKER_ID --trail-percent 7
    python3 scripts/replace_stop.py --order-id OLD_BROKER_ID --stop-price 104.50   # expiry renewal

  1. Preflight while the old stop still rests: the exact replacement body goes
     through validate_mutation against the old stop's actual stop_price. A
     refusal changes nothing (exit 3).
  2. Cancel, then poll until the broker confirms `canceled`. If the old stop
     filled instead, the position is gone and nothing is replaced (exit 0).
  3. Submit the replacement with client_order_id rs-<old id>. The broker
     rejects duplicate client ids, and step 0 looks it up first on a rerun.
  4. If the replacement cannot be confirmed, re-place a fixed stop at the old
     stop's exact level (rr-<old id>) and report an incident.

The whole replacement is one coordinated action (scripts/coordinator.py, ADR
0010): the account-wide lease is taken, unfinished intents are recovered, a
refusal is recorded, and the intent rs-<old id> (naming the stop it cancels)
is recorded before the cancel. With the state store unreachable only
restoration proceeds (ADR 0004 section 1: a stop on a held position with none),
and it alerts.

Version binding (ADR 0011): when the run is not bound to the approved strategy
version (scripts/strategy_version.py), nothing is canceled. The one operation
that proceeds is restoration: the old stop is already `canceled` or
`pending_cancel` (an earlier run's cancel), the symbol is held, and its live
coverage is not verified -- steps 3 and 4 then place protection under the
approved version's parameters, the outcome carries `version_exception`, and the
CLI sends a VERSION BINDING INCIDENT alert through scripts/email.sh. Every
other call refuses (exit 3, or 8 when the held position is uncovered).

Exit codes derive from broker coverage, not from what this process did: before
any refusal or read failure is classified, the symbol's live coverage is
checked through risk_engine.reconciliation (an unexpired GTC stop resting as
`new` for the full held quantity). A held position without that verified
coverage is exit 8 whichever process removed the stop, and whether or not this
run changed anything.

Exit codes (JSON state always on stdout):
    0  replaced (or already replaced), or old stop filled -- nothing unprotected
    2  usage / old order is not a replaceable protective stop (and nothing is held) /
       docs/rulebook-pins.json names no approved version
    3  refused in preflight -- the old stop verifiably still protects, untouched
    4  broker state unavailable before any mutation, and no uncovered position
       was observed -- nothing changed, retry later
    7  INCIDENT: replacement failed, old level restored as a fixed stop; email
    8  INCIDENT: position has no verified protective stop (refused, expired or
       unreadable while uncovered, or mid-replacement) -- rerun this exact
       command now; a repeat 8 needs a human
   10  state store unavailable; nothing changed (the old stop still rests)
   11  the lease stayed held past the wait budget; nothing changed
   12  acted, but the outcome could not be recorded in the store (alerted); a 7 or
       8 keeps its own code, which outranks the missing record
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import coordinator  # noqa: E402
from scripts.coordinator import Outcome, live_coverage  # noqa: E402,F401  (re-exported for the helpers)
from scripts.state_store import StoreUnavailable  # noqa: E402
from scripts.strategy_version import VersionBindingError, bind  # noqa: E402
from scripts.validate_mutation import REPLACE_PREFIX, RESTORE_PREFIX, checked_mutation  # noqa: E402
from scripts.validate_order import adapter  # noqa: E402

ADAPTER = Path(__file__).resolve().parent / "alpaca.sh"
EMAIL = Path(__file__).resolve().parent / "email.sh"
OPEN = {"new", "accepted", "pending_new", "held", "accepted_for_bidding"}
LIVE = {"new", "accepted", "pending_new"}
EXIT_OK, EXIT_USAGE, EXIT_REFUSED, EXIT_NO_STATE, EXIT_RESTORED, EXIT_UNPROTECTED = 0, 2, 3, 4, 7, 8


def observed_unprotected(progress: dict) -> bool:
    """True once this process has seen the symbol held without verified coverage, or has
    itself begun removing protection. Drives 8-vs-4 for read failures and 8-vs-3 for refusals."""
    report = progress.get("coverage")
    return bool(progress.get("cancel_sent")) or (report is not None and not report["ok"])


def state_unavailable(progress: dict, state_after_mutation: str, **detail) -> Outcome:
    """Classify a failed broker read: resume-incident after a mutation, incident when an
    uncovered position was observed, otherwise exit 4 (nothing changed, nothing observed)."""
    if progress.get("cancel_sent"):
        return Outcome(EXIT_UNPROTECTED, state_after_mutation, **detail)
    if observed_unprotected(progress):
        return Outcome(
            EXIT_UNPROTECTED,
            "broker_state_unavailable_position_unprotected",
            coverage=progress["coverage"],
            **detail,
        )
    return Outcome(EXIT_NO_STATE, "broker_state_unavailable", **detail)


def mutate(command, argument):
    """Run a mutation through alpaca.sh (which re-validates it). Returns (ok, http, stdout, stderr)."""
    status = Path(os.environ.get("TMPDIR", "/tmp")) / f"replace_stop_{os.getpid()}_{time.time_ns()}"
    env = {**os.environ, "ALPACA_RISK_OK": "1", "ALPACA_HTTP_STATUS_FILE": str(status)}
    try:
        proc = subprocess.run(
            ["bash", str(ADAPTER), command, argument],
            capture_output=True,
            text=True,
            env=env,
            timeout=90,
        )
        http = status.read_text().strip() if status.exists() else "000"
    except subprocess.TimeoutExpired:
        return False, "000", "", "adapter timed out; outcome unknown"
    finally:
        status.unlink(missing_ok=True)
    return proc.returncode == 0, http, proc.stdout.strip(), proc.stderr.strip()


def replace_stop(
    order_id,
    trail_percent=None,
    stop_price=None,
    binding=None,
    *,
    read=adapter,
    run=None,
    store=None,
    writer=None,
    clock=None,
    sleep=time.sleep,
    fault=None,
    **deps,
):
    if (trail_percent is None) == (stop_price is None):
        raise Outcome(EXIT_USAGE, "exactly_one_of_trail_percent_or_stop_price")
    try:
        binding = binding or bind(os.environ)
    except VersionBindingError as exc:
        raise Outcome(
            EXIT_USAGE, "version_binding_unreadable", order_id=order_id, reason=str(exc)
        ) from exc
    storeless = None
    if store is None:
        try:
            store = coordinator.open_store()
        except StoreUnavailable as exc:
            storeless = str(exc)

    def body(session):
        _coordinated_replace(
            session, order_id, trail_percent, stop_price, binding, read=read, sleep=sleep, **deps
        )

    coordinator.coordinate(
        body,
        store=store,
        writer=writer or coordinator.writer_id("replace_stop"),
        read=read,
        run=run or mutate,
        clock=clock or coordinator._now,
        sleep=sleep,
        fault=fault,
        binding=binding,
        storeless_error=storeless,
    )


def _coordinated_replace(session, order_id, trail_percent, stop_price, binding, **deps):
    progress = {
        "cancel_sent": False,
        "coverage": None,
        "binding": binding,
        "version_exception": None,
    }
    try:
        try:
            _replace_stop(order_id, trail_percent, stop_price, progress, session=session, **deps)
        except SystemExit as exc:
            # A broker read failed. Classified from coverage observed so far, not from
            # this process alone: after cancel a rerun resumes; an uncovered position
            # seen before cancel is an incident; otherwise nothing changed.
            raise state_unavailable(
                progress, "broker_state_unavailable_rerun_to_resume", adapter_exit=exc.code
            ) from exc
    except Outcome as outcome:
        if progress["version_exception"]:
            outcome.detail["version_exception"] = progress["version_exception"]
        raise
    raise AssertionError("replace_stop must end in an Outcome")


def version_refusal(progress, symbol):
    """An unbound run changes nothing; the code still derives from broker coverage (ADR 0006)."""
    binding, coverage = progress["binding"], progress["coverage"]
    if observed_unprotected(progress):
        return Outcome(
            EXIT_UNPROTECTED,
            "version_binding_refused_position_unprotected",
            symbol=symbol,
            reason=binding.error,
            coverage=coverage,
        )
    return Outcome(EXIT_REFUSED, "version_binding_refused", symbol=symbol, reason=binding.error)


def alert_version_exception(outcome, run=subprocess.run) -> bool:
    """Email the incident; True only when scripts/email.sh verified delivery."""
    exc = outcome.detail["version_exception"]
    text = (
        f"VERSION BINDING INCIDENT: {outcome.detail.get('symbol')} protective stop restoration ran under "
        f"approved {exc['approved']} while the run was unbound ({exc['error']}). Result: {outcome.state} "
        f"(exit {outcome.code}). Fix STRATEGY_VERSION / the rulebook pin before the next routine."
    )
    try:
        return run(["bash", str(EMAIL), text], check=False, timeout=120).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def _record(session, progress, order_id, symbol, rid, held, coverage, *, restoration=False):
    """Push 1: the intent rs-<old id> (or rs-<old id>-<n> when the store already
    finished an earlier one for this stop) and the stop it cancels."""
    intent, n = rid, 1
    while session.state_of(intent) not in (None, *coordinator.NON_TERMINAL):
        n += 1
        intent = f"{rid}-{n}"

    def refusal(code, state, **detail):
        if held is not None and observed_unprotected(progress):
            return Outcome(
                EXIT_UNPROTECTED,
                f"{state}_position_unprotected",
                symbol=symbol,
                coverage=coverage,
                **detail,
            )
        return Outcome(code, state, symbol=symbol, **detail)

    session.record(
        intent,
        action="replace_stop",
        symbol=symbol,
        cancels=[order_id],
        client_order_id=rid,
        refuse=refusal,
        restoration=restoration,
    )
    return intent


def _replace_stop(
    order_id,
    trail_percent,
    stop_price,
    progress,
    *,
    session,
    read=adapter,
    check=checked_mutation,
    sleep=time.sleep,
    polls=20,
    now=None,
):
    run = session.run
    now = now or datetime.now(timezone.utc)
    old = read("order-info", order_id)
    if not (
        isinstance(old, dict)
        and old.get("id") == order_id
        and old.get("side") == "sell"
        and old.get("type") in ("stop", "trailing_stop")
    ):
        raise Outcome(EXIT_USAGE, "not_a_protective_stop", order_id=order_id)
    symbol = old["symbol"]
    held, coverage = live_coverage(read, symbol, now)
    progress["coverage"] = coverage
    qty = str(Decimal(str(old["qty"])) - Decimal(str(old.get("filled_qty") or 0)))
    rid, restore_id = REPLACE_PREFIX + order_id, RESTORE_PREFIX + order_id
    body = {
        "symbol": symbol,
        "qty": qty,
        "side": "sell",
        "time_in_force": "gtc",
        "client_order_id": rid,
    }
    if trail_percent is not None:
        body.update(type="trailing_stop", trail_percent=str(Decimal(str(trail_percent))))
    else:
        body.update(type="stop", stop_price=str(Decimal(str(stop_price))))

    # 0. Resume: a replacement or restore from an earlier run is authoritative.
    for cid, code, state in (
        (rid, EXIT_OK, "already_replaced"),
        (restore_id, EXIT_RESTORED, "already_restored"),
    ):
        prior = read("order-by-client", cid)
        if isinstance(prior, dict) and prior.get("status") in OPEN | {"filled"}:
            raise Outcome(code, state, symbol=symbol, order=prior)

    status = old.get("status")
    if status == "filled":
        raise Outcome(EXIT_OK, "old_stop_filled", symbol=symbol)
    binding = progress["binding"]

    def refuse(outcome, reason):
        intent = rid
        if session.state_of(intent) is not None:
            intent = next(
                f"{rid}-{n}" for n in range(2, 100) if session.state_of(f"{rid}-{n}") is None
            )
        session.refuse(intent, outcome, action="replace_stop", symbol=symbol, reasons=[reason])

    if status in OPEN:
        if binding.error:
            refuse(version_refusal(progress, symbol), binding.error)
        # 1. Preflight while the old stop still rests and protects.
        try:
            check("order", json.dumps({k: v for k, v in body.items() if k != "client_order_id"}))
        except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
            if observed_unprotected(progress):
                refuse(
                    Outcome(
                        EXIT_UNPROTECTED,
                        "refused_position_unprotected",
                        symbol=symbol,
                        reason=str(exc),
                        coverage=coverage,
                    ),
                    str(exc),
                )
            refuse(Outcome(EXIT_REFUSED, "refused", symbol=symbol, reason=str(exc)), str(exc))
        _record(session, progress, order_id, symbol, rid, held, coverage)
        progress["cancel_sent"] = True
        cancel_ok, http, _, err = run("cancel", order_id)
        if not cancel_ok:
            # Unknown outcome: fall through to polling rather than assuming either way.
            print(f"cancel reported failure (HTTP {http}): {err}", file=sys.stderr)
    else:
        cancel_ok = True  # the broker already holds the cancel from an earlier run
        if status not in ("pending_cancel", "canceled"):
            if held is not None and observed_unprotected(progress):
                # e.g. the old stop expired: the position is held with nothing verified resting.
                raise Outcome(
                    EXIT_UNPROTECTED,
                    "old_stop_gone_position_unprotected",
                    symbol=symbol,
                    status=status,
                    coverage=coverage,
                )
            raise Outcome(EXIT_USAGE, "old_stop_not_replaceable", symbol=symbol, status=status)
        uncovered = held is not None and coverage is not None and not coverage["ok"]
        if binding.error:
            # Restoration (ADR 0011): an earlier run's cancel left a held position without
            # verified coverage; place protection under the approved version, cancel nothing.
            if not uncovered:
                refuse(version_refusal(progress, symbol), binding.error)
            progress["version_exception"] = {
                **binding.as_dict(),
                "operation": "restore_after_confirmed_cancel",
            }
        # Placing a stop on a held position with none may go without the store (ADR 0004 section 1).
        _record(session, progress, order_id, symbol, rid, held, coverage, restoration=uncovered)
        progress["cancel_sent"] = True  # resuming an earlier run's cancel

    # 2. Confirm cancellation from broker state. A cancel the broker ACCEPTED may
    #    still complete after we stop looking, so an accepted cancel gets the full
    #    poll window and, if still open, is an incident (rerun resumes it) rather
    #    than "still protects". Only a broker-REFUSED cancel may be called rejected
    #    after a short look.
    for attempt in range(polls):
        old = read("order-info", order_id)
        status = old.get("status") if isinstance(old, dict) else None
        if status in ("canceled", "filled") or (status in OPEN and not cancel_ok and attempt >= 3):
            break
        sleep(1)
    if status == "filled":
        raise Outcome(EXIT_OK, "old_stop_filled", symbol=symbol)
    if status in OPEN and not cancel_ok:
        raise Outcome(
            EXIT_REFUSED, "cancel_rejected_old_stop_still_protects", symbol=symbol, status=status
        )
    if status in OPEN:
        raise Outcome(
            EXIT_UNPROTECTED,
            "cancel_accepted_but_unconfirmed_rerun",
            symbol=symbol,
            status=status,
            polled_seconds=polls,
        )
    if status != "canceled":
        raise Outcome(EXIT_UNPROTECTED, "cancel_unconfirmed", symbol=symbol, status=status)

    # 3. Submit the replacement; confirm by client id regardless of exit status.
    placed, http, err, _ = session.post(rid, json.dumps(body))
    out = ""
    if isinstance(placed, dict) and placed.get("status") in LIVE | {"filled"}:
        raise Outcome(EXIT_OK, "replaced", symbol=symbol, order=placed, http_status=http)

    # 4. Restore the exact prior level.
    restore = {
        "symbol": symbol,
        "qty": qty,
        "side": "sell",
        "type": "stop",
        "time_in_force": "gtc",
        "stop_price": str(old["stop_price"]),
        "client_order_id": restore_id,
    }
    _, restore_http, _, _ = run("order", json.dumps(restore))
    restored = read("order-by-client", restore_id)
    if isinstance(restored, dict) and restored.get("status") in LIVE | {"filled"}:
        # http_status describes `order` (the restore) so callers can ledger it.
        raise Outcome(
            EXIT_RESTORED,
            "replacement_failed_old_level_restored",
            symbol=symbol,
            order=restored,
            http_status=restore_http,
            replacement_error=err or out,
            replacement_http_status=http,
        )
    raise Outcome(
        EXIT_UNPROTECTED,
        "replacement_and_restore_failed",
        symbol=symbol,
        replacement_error=err or out,
        replacement_http_status=http,
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--order-id", required=True, help="broker id of the resting protective stop"
    )
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--trail-percent", help="replacement trailing stop percent (3-10)")
    kind.add_argument("--stop-price", help="replacement fixed stop price (e.g. GTC expiry renewal)")
    args = parser.parse_args()
    try:
        replace_stop(args.order_id, args.trail_percent, args.stop_price)
    except Outcome as outcome:
        coordinator.send_alerts(outcome)
        alert = (
            {"alert_delivered": alert_version_exception(outcome)}
            if "version_exception" in outcome.detail
            else {}
        )
        print(
            json.dumps(
                {"state": outcome.state, "exit": outcome.code, **outcome.detail, **alert},
                default=str,
            )
        )
        return outcome.code
    raise AssertionError("replace_stop must end in an Outcome")


if __name__ == "__main__":
    raise SystemExit(main())
