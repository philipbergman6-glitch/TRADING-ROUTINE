#!/usr/bin/env python3
"""Validate the exact adapter mutation immediately before transport.

No submission, tokens or flag-based approval here. The wrapper passes the same
body it sends to the broker. Account-wide bulk mutations are intentionally
unsupported. This closes payload/approval drift; cross-process races and
recovery are the coordinator's (scripts/coordinator.py, ADR 0010). A buy is
judged with the state store's reservations, its own intent's excluded; an
unreachable store refuses the buy.

Every mutation is bound to the approved strategy version (ADR 0011,
scripts/strategy_version.py). When the binding fails, the only mutation that
passes is protective-stop restoration: a sell stop whose client_order_id is
rs-/rr-<old id>, which the floor check below admits only when that old stop
is confirmed canceled and no protective stop rests for a held position. It is
validated under the approved version's parameters.

A broad-ETF buy refused under rule 14 (composition mandate) passes only with a
composition waiver: the caller's, or, when the gate runs inside alpaca.sh and
sees only the body, the one its entry intent was recorded with in the state
store (scripts/submit_entry.py --composition-waiver).

A cancel of a held position's protective stop passes only when an unfinished
replace_stop or close intent in the state store names that order in `cancels`
(#284): the coordinated action that records it before cancelling, and whose
recovery re-places the stop. A bare `alpaca.sh cancel <stop id>` refuses, and
so does any protective-stop cancel while the store is unreachable.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from risk_engine import (
    OrderProposal,
    Rule,
    Side,
    validate_order,
    validate_stop_change,
    validate_stop_placement,
    validate_stop_renewal,
)
from risk_engine.engine import is_renewal_level
from risk_engine.models import to_money
from risk_engine.protection import check_order_row, trailing_level
from scripts.refusal_inputs import record_refusal
from scripts.strategy_version import bind
from scripts.validate_order import adapter, buy_reservations, load_sectors, read_portfolio


def require(condition, message):
    if not condition:
        raise ValueError(message)


REPLACE_PREFIX = "rs-"  # replacement of a canceled stop: client_order_id = rs-<old broker id>
RESTORE_PREFIX = "rr-"  # re-placement of the canceled stop's exact level after a failed replacement
RECENT_CANCEL_WINDOW = timedelta(minutes=15)
# A buy's quote age is measured on the host clock against the broker's stamp.
# A fresh quote on a busy symbol is stamped within milliseconds of the broker's
# time, so a host clock even 0.1 s behind gives it a negative age (#155). Ages
# down to -QUOTE_CLOCK_SKEW are fresh; anything further ahead means a wrong
# clock and refuses.
QUOTE_MAX_AGE = timedelta(seconds=60)
QUOTE_CLOCK_SKEW = timedelta(seconds=5)
_STOP_TYPES = ("stop", "trailing_stop")


def _require_order_rows(rows, label):
    """A broker order snapshot, every row naming its symbol and side. A row
    without them could be the pending buy or the resting stop being checked
    for; it is malformed, not evidence of absence."""
    require(isinstance(rows, list) and len(rows) < 500, f"{label} snapshot incomplete")
    for row in rows:
        _require_order_row(row, label)
    return rows


def _require_order_row(row, label):
    """One broker order row whose fields agree with each other (ADR 0017):
    a ticker as the broker spells it, a known side, type and status, and a
    trailing stop's stop_price equal to its high-water mark less the trail.
    Anything else would drop out of the exact-match filters below, or set a
    floor below the real stop."""
    try:
        check_order_row(row)
    except (TypeError, ValueError) as exc:
        require(False, f"{label} snapshot has a malformed row ({exc}): {row!r}")
    return row


def _check_stop_floor(body, symbol, level, price, read, now, params):
    """A new protective level may never sit below the stop it replaces.

    The replaced stop may already be canceled (cancel precedes replacement to
    release reserved shares), so its floor is read from the broker order named
    in client_order_id, and any same-symbol stop canceled in the last 15
    minutes also counts. Resting stops always count.

    Rule 7 (v1.2, #137): a fixed stop at the level of every floor (rounded up
    to the cent) is a renewal -- it neither lowers nor moves the stop, so the
    3% minimum does not apply. Any other level is a change, and a stop with no
    floor is a new placement; both get the 3% minimum.
    """
    opens = _require_order_rows(read("orders", "open"), "open-order")
    live = [
        o
        for o in opens
        if o.get("symbol") == symbol
        and o.get("side") == "sell"
        and (o.get("type") in _STOP_TYPES or o.get("stop_price") is not None)
    ]
    cid = str(body.get("client_order_id", ""))
    if cid.startswith((REPLACE_PREFIX, RESTORE_PREFIX)):
        old_id = cid[len(REPLACE_PREFIX) :]
        old = _require_order_row(read("order-info", old_id), "replaced-order")
        require(
            old.get("id") == old_id
            and old.get("symbol") == symbol
            and old.get("side") == "sell"
            and old.get("type") in _STOP_TYPES,
            "client_order_id does not name this symbol's protective stop",
        )
        require(old.get("status") == "canceled", "replaced stop must be confirmed canceled first")
        require(not live, "another protective stop is still resting; reconcile before replacing")
        floor = to_money(old.get("stop_price"), "replaced stop_price")
        if cid.startswith(RESTORE_PREFIX):
            # Restoring the exact prior level is not a stop change; the 3%
            # distance rule would otherwise leave the position naked.
            require(
                body.get("type") == "stop" and level == floor,
                "restore must be a fixed stop at the canceled stop's exact level",
            )
            return
        floors = [trailing_level(old, price)]
    else:
        start = (now - RECENT_CANCEL_WINDOW).strftime("%Y-%m-%dT%H:%M:%SZ")
        closed = _require_order_rows(read("orders", "closed", start), "recent closed-order")
        recent = [
            o
            for o in closed
            if o.get("symbol") == symbol
            and o.get("side") == "sell"
            and o.get("type") in _STOP_TYPES
            and o.get("status") == "canceled"
        ]
        floors = [trailing_level(o, price) for o in live + recent]
        require(
            all(f is not None for f in floors),
            "protective stop without stop_price; cannot verify floor",
        )
    if not floors:
        result = validate_stop_placement(level, price, params)
        require(result.approved, "; ".join(result.reasons()))
    renewal = body.get("type") == "stop" and all(is_renewal_level(f, level) for f in floors)
    for floor in floors:
        result = (validate_stop_renewal if renewal else validate_stop_change)(
            floor, level, price, params
        )
        require(result.approved, "; ".join(result.reasons()))


def is_restoration(command, body) -> bool:
    """Shape of the one mutation an unbound runner may send (ADR 0011). The floor
    check proves the rest: the named stop is canceled and nothing protective rests."""
    return (
        command == "order"
        and body.get("side") == "sell"
        and body.get("type") in _STOP_TYPES
        and str(body.get("client_order_id", "")).startswith((REPLACE_PREFIX, RESTORE_PREFIX))
    )


def _store_reservations(body):
    """The store's reservations minus this attempt's own intent (it is recorded
    before its POST). An unreachable store is a refusal, not a guess."""
    from scripts.coordinator import intent_of_attempt  # noqa: E402  (local: avoids a cycle)

    cid = str(body.get("client_order_id") or "")
    try:
        return buy_reservations(exclude=intent_of_attempt(cid) if cid else None)
    except SystemExit:
        raise ValueError(
            "state store unreachable; buys are refused without its reservations"
        ) from None


def _store_waiver(body):
    """The composition waiver this attempt's entry intent was recorded with; None
    when it carries none. An unreachable store is a refusal, not a guess."""
    from scripts.coordinator import intent_of_attempt, open_store, recorded_waiver  # noqa: E402  (local: avoids a cycle)
    from scripts.state_store import StoreUnavailable  # noqa: E402

    cid = str(body.get("client_order_id") or "")
    if not cid:
        return None
    try:
        return recorded_waiver(open_store(), intent_of_attempt(cid))
    except StoreUnavailable as exc:
        raise ValueError(
            f"state store unreachable; cannot read the composition waiver: {exc}"
        ) from None


def _store_cancels():
    """The stop ids unfinished coordinated actions recorded they will cancel. An
    unreachable store is a refusal, not a guess."""
    from scripts.coordinator import open_store, recorded_cancels  # noqa: E402  (local: avoids a cycle)
    from scripts.state_store import StoreUnavailable  # noqa: E402

    try:
        return recorded_cancels(open_store())
    except StoreUnavailable as exc:
        raise ValueError(
            f"state store unreachable; a protective-stop cancel needs its recorded intent: {exc}"
        ) from None


def validate_mutation(
    command,
    argument,
    *,
    read=adapter,
    portfolio=None,
    now=None,
    params=None,
    binding=None,
    reservations=None,
    composition_waiver=None,
    sectors=None,
    seen=None,
    recorded_cancels=None,
):
    """Raise on unsafe/unsupported input; injectable reads keep tests offline.
    Returns the validated OrderProposal (None for cancel). `reservations` and
    `composition_waiver` are the coordinator's; without reservations a buy reads
    both from the state store (the waiver only when rule 14 refuses it).
    `sectors` (symbol → sector) replaces memory/SECTORS.json. `seen`, a dict, is filled with what the gate judged (broker reads, portfolio,
    clock, version) so a refusal can be recorded (checked_mutation, #255)."""
    binding = binding or bind(os.environ)
    if seen is not None:
        seen.update(reads=[], composition_waiver=composition_waiver)
        read = _recording(read, seen["reads"])
    from_store = reservations is None
    require(command in ("order", "close", "cancel"), "bulk mutations are disabled")
    unbound = f"strategy version binding failed ({binding.error}); only protective-stop restoration may proceed"
    require(not binding.error or command == "order", unbound)
    if command == "order":
        body = json.loads(argument, parse_float=str)
        require(isinstance(body, dict), "order body must be an object")
        allowed = {
            "symbol",
            "qty",
            "side",
            "type",
            "time_in_force",
            "order_class",
            "stop_loss",
            "stop_price",
            "trail_percent",
            "client_order_id",
        }
        require(not set(body) - allowed, "unsupported order fields")
        require(not binding.error or is_restoration(command, body), unbound)
        symbol = body.get("symbol", "")
    elif command == "cancel":
        require(re.fullmatch(r"[A-Za-z0-9-]+", argument) is not None, "invalid order id")
        body = read("order-info", argument)
        require(isinstance(body, dict) and body.get("id") == argument, "order identity mismatch")
        _require_order_row(body, "cancel-target")  # a misspelt stop must not pass as no stop
        require(
            body.get("status") in ("new", "accepted", "held", "pending_new", "partially_filled"),
            "order is not cancelable; reconcile broker state",
        )
        symbol = body.get("symbol", "")
    else:
        body = {}
        symbol = argument
    require(
        isinstance(symbol, str) and re.fullmatch(r"[A-Z][A-Z0-9]*(?:[.-][A-Z0-9]+)?", symbol),
        "invalid equity symbol",
    )
    asset = read("asset", symbol)
    require(
        isinstance(asset, dict)
        and asset.get("symbol") == symbol
        and asset.get("class") == "us_equity",
        "broker asset must be a US equity",
    )

    params = params or binding.params
    if seen is not None:
        seen["strategy_version"] = params.name
    # Fetching account data through read_portfolio is deliberately not optional
    # on the CLI. Tests inject the snapshot to avoid network access.
    if portfolio is None:
        buying = command == "order" and body.get("side") == "buy"
        if reservations is None:
            reservations = (lambda: _store_reservations(body)) if buying else ()
        portfolio = read_portfolio(
            now or datetime.now(timezone.utc),
            None,
            params,
            reservations=reservations,
            adds_risk=buying,
        )
    state = portfolio
    if seen is not None:
        seen["portfolio"] = state
    require(state.is_paper, "paper account required")
    if command == "cancel":
        if body.get("side") == "sell":
            require(state.position_for(symbol) is not None, "cancel target has no held position")
            if body.get("type") in _STOP_TYPES or body.get("stop_price") is not None:
                if recorded_cancels is None:
                    recorded_cancels = _store_cancels()
                require(
                    argument in recorded_cancels,
                    f"protective stop {argument} on held {symbol} has no recorded replace_stop "
                    "or close intent naming it; cancel it only through scripts/replace_stop.py "
                    "or scripts/close_position.py",
                )
        return None

    if command == "close":
        held = state.position_for(symbol)
        require(held is not None and held.qty > 0, "no long position to close")
        proposal = OrderProposal(
            symbol=symbol, qty=held.qty, side="sell", price=held.market_value / held.qty
        )
    else:
        require(body.get("time_in_force") == "gtc", "execution requires GTC protection/orders")
        side = Side(body.get("side"))
        if side is Side.BUY:
            require(
                asset.get("tradable") is True and asset.get("status") == "active",
                "asset is not active and tradable",
            )
            require(
                body.get("type") == "market" and body.get("order_class") == "oto",
                "buy must be a market OTO with a fixed protective leg",
            )
            stop = body.get("stop_loss")
            require(
                isinstance(stop, dict) and set(stop) == {"stop_price"}, "fixed stop_loss required"
            )
            require(
                not (set(body) & {"stop_price", "trail_percent"}), "ambiguous protection fields"
            )
            opens = _require_order_rows(read("orders", "open"), "open-order")
            require(
                not any(o.get("side") == "buy" for o in opens),
                "pending buy exists; wait for reconciliation before adding risk",
            )
            payload = read("quote", symbol)
            quote = payload.get("quote", {}) if isinstance(payload, dict) else {}
            stamped = datetime.fromisoformat(str(quote.get("t", "")).replace("Z", "+00:00"))
            require(stamped.tzinfo is not None, "quote timestamp has no timezone")
            clock = now or datetime.now(timezone.utc)
            if seen is not None:
                seen["now"] = clock
            age = clock - stamped
            require(
                age >= -QUOTE_CLOCK_SKEW,
                f"quote stamped {-age.total_seconds():.3f}s ahead of the host clock "
                f"(allowed skew {QUOTE_CLOCK_SKEW.total_seconds():.0f}s); check the host clock",
            )
            require(age <= QUOTE_MAX_AGE, "quote must be no more than 60 seconds old")
            price = to_money(quote.get("ap"), "ask")
            proposal = OrderProposal(
                symbol=symbol,
                qty=body.get("qty"),
                side=side,
                price=price,
                stop_price=stop["stop_price"],
                sector=(load_sectors() if sectors is None else sectors).get(symbol),
            )
            if seen is not None:
                seen["sector"] = proposal.sector
        else:
            require(body.get("order_class", "simple") == "simple", "unsupported sell order class")
            require(
                body.get("type") in ("market", "stop", "trailing_stop"), "unsupported sell type"
            )
            require("stop_loss" not in body, "sell must not contain stop_loss")
            held = state.position_for(symbol)
            require(held is not None and held.qty > 0, "no long position to protect/sell")
            price = held.market_value / held.qty
            proposal = OrderProposal(symbol=symbol, qty=body.get("qty"), side=side, price=price)
            if body["type"] == "stop":
                require("trail_percent" not in body, "ambiguous stop fields")
                level = to_money(body.get("stop_price"), "stop_price")
                require(0 < level < price, "fixed stop must be positive and below market")
            elif body["type"] == "trailing_stop":
                require("stop_price" not in body, "ambiguous stop fields")
                trail = to_money(body.get("trail_percent"), "trail_percent")
                require(
                    params.min_stop_distance_pct <= trail <= params.base_trail_pct,
                    f"protective trail must be {params.min_stop_distance_pct}–{params.base_trail_pct}%",
                )
                level = price * (1 - trail / 100)
            else:
                require(
                    not (set(body) & {"stop_price", "trail_percent"}), "market sell has stop fields"
                )
                level = None
            if level is not None:
                clock = now or datetime.now(timezone.utc)
                if seen is not None:
                    seen["now"] = clock
                _check_stop_floor(body, symbol, level, price, read, clock, params)
    result = validate_order(proposal, state, params, composition_waiver=composition_waiver)
    if from_store and composition_waiver is None and result.broke(Rule.COMPOSITION_MANDATE):
        waiver = _store_waiver(body)
        if seen is not None:
            seen["composition_waiver"] = waiver
        if waiver is not None:
            result = validate_order(proposal, state, params, composition_waiver=waiver)
    require(result.approved, "; ".join(result.reasons()))
    if binding.error:
        print(
            f"VERSION BINDING EXCEPTION: protective-stop restoration {body['client_order_id']} validated under "
            f"approved {binding.approved} while {binding.error}",
            file=sys.stderr,
        )
    return proposal


def _recording(read, log):
    def recorded(*args):
        result = read(*args)
        log.append((args, result))
        return result

    return recorded


REFUSALS = (ValueError, TypeError, KeyError, ArithmeticError)


class CheckFailed(ValueError):
    """Any other exception raised inside a check. The gate fails closed: it is a
    refusal, so every caller that refuses on ValueError refuses on it too."""


def as_refusal(exc: Exception) -> Exception:
    """A refusal stands; any other exception inside a check becomes CheckFailed.
    Shared with refusal_inputs.replay, so a crash the recorded inputs cause
    replays to the same refusal."""
    return (
        exc
        if isinstance(exc, REFUSALS)
        else CheckFailed(f"{type(exc).__name__} inside a check: {exc}")
    )


def checked_mutation(command, argument, **kwargs):
    """validate_mutation, and on a refusal record the inputs it judged for the
    checkout's current run (scripts/refusal_inputs.py). A refusal is re-raised
    unchanged; any other exception inside a check is re-raised as CheckFailed,
    a refusal, never passed through as if no check had run. Recording never
    raises. A broker read that exits (SystemExit) is not a refusal and is not
    recorded."""
    seen = {}
    try:
        return validate_mutation(command, argument, seen=seen, **kwargs)
    except Exception as exc:  # noqa: BLE001 — fail closed: every exception refuses
        refusal = as_refusal(exc)
        if command in ("order", "close", "cancel"):  # a bulk mutation is no proposal to replay
            try:
                _record(command, argument, seen, refusal)
            except Exception as failed:  # noqa: BLE001 — the refusal must stand unchanged
                print(
                    f"REFUSAL INPUTS NOT RECORDED: {type(failed).__name__}: {failed}",
                    file=sys.stderr,
                )
        if refusal is exc:
            raise
        raise refusal from exc


def _record(command, argument, seen, exc):
    try:
        body = json.loads(argument, parse_float=str) if command == "order" else argument
    except ValueError:
        body = argument
    record_refusal(
        gate="validate_mutation",
        command=command,
        body=body,
        reason=str(exc) or type(exc).__name__,
        reads=seen.get("reads"),
        portfolio=seen.get("portfolio"),
        now=seen.get("now"),
        composition_waiver=seen.get("composition_waiver"),
        sector=seen.get("sector"),
        strategy_version=seen.get("strategy_version"),
    )


def main():
    if len(sys.argv) != 3:
        print("usage: validate_mutation.py order|close|cancel ARG", file=sys.stderr)
        return 2
    try:
        checked_mutation(sys.argv[1], sys.argv[2])
    except REFUSALS as exc:
        print(f"REFUSED mutation: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
