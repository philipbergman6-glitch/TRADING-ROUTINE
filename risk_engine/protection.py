"""Buy protection payloads and ordered exit sequences (T3 / ADR 0002).

Alpaca offers atomicity *or* a trailing protective leg, not both
(docs/research/0001). ADR 0002 therefore submits every buy as an `oto` with a
**fixed** `stop_price` leg, then converts to a standalone trailing stop after
a complete fill.

This module is pure (no I/O): it makes the silent-downgrade request
unrepresentable, and it encodes cancel-then-act order so routines cannot
invert the sequence that left losers unprotected (#38).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from typing import Any, Literal, Mapping

from .engine import BASE_TRAIL_PCT
from .models import EQUITY_SYMBOL, require_collection, to_money

__all__ = [
    "FixedStop",
    "TrailingStop",
    "Protection",
    "fixed_stop_at_distance",
    "build_oto_entry",
    "build_trailing_stop",
    "assert_leg_matches_fixed",
    "is_leftover_fixed_stop",
    "CUT_LOSER_STEPS",
    "TRAIL_TIGHTEN_STEPS",
    "CONVERT_FIXED_TO_TRAIL_STEPS",
    "RENEW_EXPIRING_STOP_STEPS",
    "RENEWAL_WINDOW_DAYS",
    "build_fixed_stop",
    "expiring_protective_stops",
    "check_order_row",
    "trailing_level",
    "ORDER_STATUSES",
    "FILL_STATES",
    "broker_time",
    "ORDER_TYPES",
]


@dataclass(frozen=True)
class FixedStop:
    """Protective leg for an OTO entry. Trail fields are intentionally absent."""

    stop_price: Decimal

    def __post_init__(self) -> None:
        object.__setattr__(self, "stop_price", to_money(self.stop_price, "FixedStop.stop_price"))
        if self.stop_price <= 0:
            raise ValueError(f"FixedStop.stop_price must be positive, got {self.stop_price}")

    def stop_loss_body(self) -> dict[str, str]:
        """Alpaca `stop_loss` object — `stop_price` only (ADR 0002 silent-downgrade guard)."""
        return {"stop_price": _money_str(self.stop_price)}


@dataclass(frozen=True)
class TrailingStop:
    """Standalone trailing protective sell (never an OTO leg)."""

    trail_percent: Decimal

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "trail_percent",
            to_money(self.trail_percent, "TrailingStop.trail_percent"),
        )
        if self.trail_percent <= 0:
            raise ValueError(
                f"TrailingStop.trail_percent must be positive, got {self.trail_percent}"
            )


Protection = FixedStop | TrailingStop


def fixed_stop_at_distance(entry_price: object, distance_pct: object = BASE_TRAIL_PCT) -> FixedStop:
    """Rule-4 distance fixed stop: entry * (1 - distance_pct/100)."""
    entry = to_money(entry_price, "entry_price")
    distance = to_money(distance_pct, "distance_pct")
    if entry <= 0:
        raise ValueError(f"entry_price must be positive, got {entry}")
    if distance <= 0 or distance >= 100:
        raise ValueError(f"distance_pct must be in (0, 100), got {distance}")
    stop = (entry * (Decimal(1) - distance / Decimal(100))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return FixedStop(stop_price=stop)


def build_oto_entry(
    *,
    symbol: str,
    qty: object,
    protection: FixedStop,
    time_in_force: Literal["day", "gtc"] = "gtc",
) -> dict[str, Any]:
    """One POST body: market buy + fixed protective leg (`order_class=oto`).

    Rejects TrailingStop — Alpaca hard-rejects trailing OTO legs, and sending
    both stop_price and trail_percent silently drops the trail (0001).
    """
    if not isinstance(protection, FixedStop):
        raise TypeError(
            "OTO entry requires FixedStop; trailing cannot be an OTO leg (ADR 0002 / research 0001)"
        )
    qty_dec = to_money(qty, "qty")
    if qty_dec <= 0:
        raise ValueError(f"qty must be positive, got {qty_dec}")
    if qty_dec != qty_dec.to_integral_value():
        raise ValueError(f"OTO requires whole shares, got {qty_dec}")
    sym = _clean_symbol(symbol)
    body = {
        "symbol": sym,
        "qty": str(int(qty_dec)),
        "side": "buy",
        "type": "market",
        "time_in_force": time_in_force,
        "order_class": "oto",
        "stop_loss": protection.stop_loss_body(),
    }
    # Defence in depth: never allow a trail key onto the wire payload.
    assert "trail_percent" not in body["stop_loss"]
    assert "trail_price" not in body["stop_loss"]
    return body


def build_trailing_stop(
    *,
    symbol: str,
    qty: object,
    protection: TrailingStop,
    time_in_force: Literal["day", "gtc"] = "gtc",
) -> dict[str, Any]:
    """Standalone GTC trailing stop — the post-fill conversion target."""
    if not isinstance(protection, TrailingStop):
        raise TypeError("build_trailing_stop requires TrailingStop")
    qty_dec = to_money(qty, "qty")
    if qty_dec <= 0:
        raise ValueError(f"qty must be positive, got {qty_dec}")
    if qty_dec != qty_dec.to_integral_value():
        raise ValueError(f"qty must be whole shares, got {qty_dec}")
    return {
        "symbol": _clean_symbol(symbol),
        "qty": str(int(qty_dec)),
        "side": "sell",
        "type": "trailing_stop",
        "time_in_force": time_in_force,
        "trail_percent": _money_str(protection.trail_percent),
    }


def build_fixed_stop(
    *,
    symbol: str,
    qty: object,
    protection: FixedStop,
    time_in_force: Literal["day", "gtc"] = "gtc",
) -> dict[str, Any]:
    """Standalone GTC fixed stop sell — the renewal target for an expiring stop.

    A fresh trailing stop would restart its high-water mark at today's price and
    so move the effective stop down; a fixed stop at the old level cannot.
    """
    if not isinstance(protection, FixedStop):
        raise TypeError("build_fixed_stop requires FixedStop")
    qty_dec = to_money(qty, "qty")
    if qty_dec <= 0:
        raise ValueError(f"qty must be positive, got {qty_dec}")
    if qty_dec != qty_dec.to_integral_value():
        raise ValueError(f"qty must be whole shares, got {qty_dec}")
    return {
        "symbol": _clean_symbol(symbol),
        "qty": str(int(qty_dec)),
        "side": "sell",
        "type": "stop",
        "time_in_force": time_in_force,
        "stop_price": _money_str(protection.stop_price),
    }


def assert_leg_matches_fixed(leg: Mapping[str, Any], expected: FixedStop) -> None:
    """Post-submit readback: leg must be a fixed stop with no trail fields set.

    ADR 0002 detection half of the silent-downgrade guard.
    """
    leg_type = str(leg.get("type", "")).lower()
    if leg_type != "stop":
        raise AssertionError(f"OTO leg type must be 'stop' (fixed), got {leg.get('type')!r}")
    raw_stop = leg.get("stop_price")
    if raw_stop is None:
        raise AssertionError("OTO leg missing stop_price")
    got = to_money(raw_stop, "leg.stop_price")
    if got != expected.stop_price:
        raise AssertionError(f"OTO leg stop_price {got} != expected {expected.stop_price}")
    for trail_key in ("trail_percent", "trail_price"):
        val = leg.get(trail_key)
        if val is not None and str(val).strip() not in ("", "null", "None"):
            raise AssertionError(f"OTO leg has {trail_key}={val!r}; silent downgrade / wrong leg")


def is_leftover_fixed_stop(order: Mapping[str, Any]) -> bool:
    """True for an open fixed protective sell — ADR 0002 on-entry convergence target.

    A leftover OTO leg is ``type=stop`` (not ``trailing_stop``) with no trail
    fields set. Routines must scan open orders on entry and convert these via
    ``CONVERT_FIXED_TO_TRAIL_STEPS`` rather than hoping the next run notices.
    """
    if str(order.get("side", "")).lower() != "sell":
        return False
    status = str(order.get("status", "")).lower()
    if status in ("filled", "canceled", "cancelled", "expired", "rejected", "done_for_day"):
        return False
    if str(order.get("type", "")).lower() != "stop":
        return False
    for trail_key in ("trail_percent", "trail_price"):
        val = order.get(trail_key)
        if val is not None and str(val).strip() not in ("", "null", "None"):
            return False
    return True


# Ordered broker acts. Routines must follow these exactly — #38 was close-then-
# cancel, which 403s the close and strips protection. Trail tighten still has a
# naked window between cancel and place; collapsing it needs PATCH (#40 OPEN).
CUT_LOSER_STEPS: tuple[str, ...] = ("cancel", "close")
TRAIL_TIGHTEN_STEPS: tuple[str, ...] = ("cancel", "order")
CONVERT_FIXED_TO_TRAIL_STEPS: tuple[str, ...] = ("cancel", "order")
RENEW_EXPIRING_STOP_STEPS: tuple[str, ...] = ("cancel", "order")

# Alpaca GTC orders expire ~90 days after creation. Renew with this much slack so
# a skipped midday (holiday, failed run) cannot let protection lapse.
RENEWAL_WINDOW_DAYS = 10

_OPEN_STATUSES = ("new", "accepted", "held", "pending_new", "partially_filled")

# The broker's vocabulary, spelt as the broker spells it. A row outside it is
# malformed: the exact-match filters that find a resting or recently canceled
# stop would otherwise skip it, and a skipped stop is a floor nobody checks.
ORDER_TYPES = frozenset({"market", "limit", "stop", "stop_limit", "trailing_stop"})
ORDER_STATUSES = frozenset(
    {
        "new",
        "partially_filled",
        "filled",
        "done_for_day",
        "canceled",
        "expired",
        "replaced",
        "pending_cancel",
        "pending_replace",
        "accepted",
        "pending_new",
        "accepted_for_bidding",
        "stopped",
        "rejected",
        "suspended",
        "calculated",
        "held",
    }
)


# What each status says about the fill, from Alpaca's order lifecycle
# (docs.alpaca.markets/us/docs/orders-at-alpaca and the trade_updates events):
# how much of the order may have filled, whether it still rests at the broker,
# and the end time it must carry. `filled` is done with every share filled and
# `partially_filled` has filled some; nothing has executed on an order still
# being accepted or routed, held as an OTO leg, or rejected. An order that
# ended or paused otherwise (canceled, expired, replaced...) may have filled
# part, not all: a full fill is `filled`. `calculated` is filled or done for
# the day, settlement pending.
@dataclass(frozen=True)
class FillState:
    filled: Literal["all", "some", "none", "part", "any"]
    resting: bool = False
    ends_with: str | None = None


FILL_STATES: dict[str, FillState] = {
    "new": FillState("none", resting=True),
    "accepted": FillState("none", resting=True),
    "pending_new": FillState("none", resting=True),
    "accepted_for_bidding": FillState("none", resting=True),
    "held": FillState("none", resting=True),
    "partially_filled": FillState("some", resting=True),
    "filled": FillState("all", ends_with="filled_at"),
    "rejected": FillState("none"),
    "canceled": FillState("part", ends_with="canceled_at"),
    "expired": FillState("part"),
    "done_for_day": FillState("part"),
    "replaced": FillState("part"),
    "pending_cancel": FillState("part"),
    "pending_replace": FillState("part"),
    "stopped": FillState("part"),
    "suspended": FillState("part"),
    "calculated": FillState("any"),
}
# When an order stopped resting. None precedes its submission.
_END_TIMES = ("filled_at", "canceled_at", "expired_at", "failed_at", "replaced_at")
# A trailing stop's stop_price is its high-water mark less the trail (a buy:
# its low-water mark plus the trail). The broker reported it exactly on every
# trailing row in the account's history (checked 2026-12-08); one cent allows
# the broker's rounding and nothing more.
TRAIL_TOLERANCE = Decimal("0.01")


def _present(row: Mapping[str, Any], key: str) -> bool:
    """The broker sent a value for `key` (not absent, null or blank)."""
    return row.get(key) is not None and str(row.get(key)).strip() != ""


def check_order_row(row: object, *, adds_risk: bool = False) -> Mapping[str, Any]:
    """A broker order row whose fields agree with each other, or ValueError.

    Every reader of order rows -- the mutation gate's stop floor, the
    protection planner, stop renewal -- filters on exact symbol, side, type
    and status, and reads a stop's level from stop_price. A row spelt
    differently would drop out of those filters, and a trailing stop whose
    stop_price disagrees with its high-water mark and trail would set a floor
    below the real stop (ADR 0017).

    `adds_risk` also requires the row's status to agree with its fill
    (`_check_fill_state`). Only a reader that can approve a buy asks for it:
    the weekly trade count. The readers that close, renew or repair
    protection do not, so a row that turns contradictory mid-session can
    never stop a de-risking action.
    """
    if not isinstance(row, Mapping):
        raise TypeError(f"order row must be an object, got {type(row).__name__}")
    oid = row.get("id")
    symbol = row.get("symbol")
    if not isinstance(symbol, str) or not EQUITY_SYMBOL.fullmatch(symbol):
        raise ValueError(
            f"order {oid!r}: symbol {symbol!r} is not a ticker as the broker spells it"
        )
    for key, allowed in (
        ("side", frozenset({"buy", "sell"})),
        ("type", ORDER_TYPES),
        ("status", ORDER_STATUSES),
    ):
        if row.get(key) not in allowed:
            raise ValueError(
                f"order {oid!r}: {key} {row.get(key)!r} is not one of {sorted(allowed)}"
            )
    for key in ("qty", "stop_price", "hwm", "trail_price"):
        if _present(row, key) and to_money(str(row[key]), f"order {key}") <= 0:
            raise ValueError(f"order {oid!r}: {key} must be positive, got {row[key]!r}")
    if adds_risk:
        _check_fill_state(row, oid)
    trails = [k for k in ("trail_percent", "trail_price") if _present(row, k)]
    if row["type"] != "trailing_stop":
        # The broker echoes a trail it dropped on a fixed leg (docs/research
        # 0001: the OTO downgrade); such a stop stands at its stop_price.
        return row
    if len(trails) > 1:
        raise ValueError(f"order {oid!r}: a trailing stop carries both {trails}")
    if trails == ["trail_percent"]:
        trail = to_money(str(row["trail_percent"]), "order trail_percent")
        if not 0 < trail < 100:
            raise ValueError(f"order {oid!r}: trail_percent must be in (0, 100), got {trail}")
    # A trailing stop not yet activated may arrive without an hwm; its level
    # is then bounded from below by trailing_level, never taken on trust.
    if _present(row, "stop_price") and not trails:
        raise ValueError(f"order {oid!r}: a trailing stop's stop_price comes with its trail")
    if _present(row, "stop_price") and _present(row, "hwm"):
        hwm = to_money(str(row["hwm"]), "order hwm")
        sign = -1 if row["side"] == "sell" else 1
        if trails == ["trail_percent"]:
            implied = hwm * (1 + sign * trail / 100)
        else:
            implied = hwm + sign * to_money(str(row["trail_price"]), "order trail_price")
        stop = to_money(str(row["stop_price"]), "order stop_price")
        if abs(stop - implied) > TRAIL_TOLERANCE:
            raise ValueError(
                f"order {oid!r}: trailing stop_price {stop} is not hwm {hwm} "
                f"{'less' if sign < 0 else 'plus'} the trail ({implied})"
            )
    return row


def _check_fill_state(row: Mapping[str, Any], oid: object) -> None:
    """The row's status agrees with what it says filled, and when (ADR 0017).

    The weekly count reads `filled_qty` and the time the buy filled or ended.
    A row whose status disagrees with them could be counted on whichever field
    is wrong: a buy marked filled with nothing filled, or one whose end time
    falls before its own submission, would drop out of the count.
    """
    status = row["status"]
    state = FILL_STATES[status]
    if not _present(row, "filled_qty"):
        raise ValueError(f"order {oid!r}: status {status!r} with no filled_qty")
    filled = to_money(row["filled_qty"], f"order {oid!r} filled_qty")
    if filled < 0:
        raise ValueError(f"order {oid!r}: filled_qty must not be negative, got {filled}")
    qty = to_money(row["qty"], f"order {oid!r} qty") if _present(row, "qty") else None
    if qty is not None and filled > qty:
        raise ValueError(f"order {oid!r}: filled_qty {filled} exceeds qty {qty}")
    if filled == 0 and _present(row, "filled_at"):
        raise ValueError(f"order {oid!r}: a filled_at with nothing filled")
    if filled > 0 and not (
        _present(row, "filled_avg_price")
        and to_money(row["filled_avg_price"], f"order {oid!r} filled_avg_price") > 0
    ):
        raise ValueError(f"order {oid!r}: {filled} filled with no positive filled_avg_price")
    complete = qty is not None and filled == qty
    agrees = {
        "all": filled > 0 and (qty is None or complete),
        "some": filled > 0 and not complete,
        "none": filled == 0,
        "part": not complete,
        "any": True,
    }[state.filled]
    if not agrees:
        raise ValueError(f"order {oid!r}: status {status!r} with filled_qty {filled} of {qty}")
    ended = [k for k in _END_TIMES if _present(row, k)]
    if state.resting and [k for k in ended if k != "filled_at"]:
        raise ValueError(f"order {oid!r}: status {status!r} but it has {ended}")
    if state.ends_with and state.ends_with not in ended:
        raise ValueError(f"order {oid!r}: status {status!r} with no {state.ends_with}")
    if status == "filled" and ended != ["filled_at"]:
        raise ValueError(f"order {oid!r}: status filled but it has {ended}")
    if not _present(row, "submitted_at"):
        raise ValueError(f"order {oid!r}: no submitted_at to order its fill and end times by")
    start = broker_time(row["submitted_at"], f"order {oid!r} submitted_at")
    for key in ended:
        if broker_time(row[key], f"order {oid!r} {key}") < start:
            raise ValueError(f"order {oid!r}: {key} {row[key]!r} precedes submitted_at")


def broker_time(value: object, what: str) -> datetime:
    """A broker timestamp: an ISO-8601 string with its timezone, or an error."""
    if not isinstance(value, str):
        raise TypeError(f"{what}: timestamp must be a string, got {value!r}")
    try:
        at = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{what}: unreadable timestamp {value!r}") from exc
    if at.tzinfo is None:
        raise ValueError(f"{what}: timestamp must be timezone-aware, got {value!r}")
    return at


def trailing_level(row: Mapping[str, Any], price: Decimal) -> Decimal | None:
    """The level a checked protective row stands at, as a floor: its
    stop_price, and for a sell trailing stop never below the trail measured
    from `price`. The hwm of a live sell trail is at least the current price,
    so the real stop is at least that: an hwm stated below the market, or
    none at all (not yet activated), cannot lower the floor."""
    level = to_money(str(row["stop_price"]), "stop_price") if _present(row, "stop_price") else None
    if level is None or row.get("type") != "trailing_stop" or row.get("side") != "sell":
        return level
    if _present(row, "trail_percent"):
        trailed = price * (1 - to_money(str(row["trail_percent"]), "trail_percent") / 100)
    elif _present(row, "trail_price"):
        trailed = price - to_money(str(row["trail_price"]), "trail_price")
    else:
        return level
    return max(level, trailed)


def expiring_protective_stops(
    orders: list[Mapping[str, Any]],
    now: datetime,
    window_days: int = RENEWAL_WINDOW_DAYS,
) -> list[dict[str, str]]:
    """Open protective sells (stop / trailing_stop) expiring within the window.

    Returns renewal instructions: the replacement is a FixedStop at the order's
    *current* stop level rounded up to the cent — never lower. Hard-fails on an
    order missing the fields renewal depends on rather than skipping it.
    """
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    cutoff = now + timedelta(days=window_days)
    due: list[dict[str, str]] = []
    for order in require_collection(orders, "orders"):
        # Side, type and status are present and spelt as the broker spells
        # them, or this raises: a resting stop is never skipped unrenewed.
        check_order_row(order)
        if order["side"] != "sell" or order["type"] not in ("stop", "trailing_stop"):
            continue
        if order["status"] not in _OPEN_STATUSES:
            continue
        missing = [
            k for k in ("id", "symbol", "qty", "stop_price", "expires_at") if not order.get(k)
        ]
        if missing:
            raise ValueError(f"protective order {order.get('id')!r} missing {missing}")
        expires = datetime.fromisoformat(str(order["expires_at"]).replace("Z", "+00:00"))
        if expires > cutoff:
            continue
        if order["type"] == "trailing_stop" and not _present(order, "hwm"):
            # Renewal fixes the level at stop_price: it must be checkable.
            raise ValueError(
                f"expiring trailing stop {order['id']!r} has no hwm to check its level"
            )
        level = to_money(str(order["stop_price"]), "stop_price").quantize(
            Decimal("0.01"), rounding=ROUND_CEILING
        )
        due.append(
            {
                "order_id": str(order["id"]),
                "symbol": _clean_symbol(str(order["symbol"])),
                "qty": str(order["qty"]),
                "type": str(order["type"]),
                "expires_at": str(order["expires_at"]),
                "renew_stop_price": _money_str(level),
            }
        )
    return due


def _money_str(value: Decimal) -> str:
    # Alpaca accepts plain decimal strings; strip trailing zeros for trail %.
    normalized = value.normalize() if value == value.to_integral_value() else value
    text = format(normalized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _clean_symbol(symbol: object) -> str:
    if not isinstance(symbol, str):
        raise TypeError(f"symbol must be a string, got {type(symbol).__name__}")
    cleaned = symbol.strip().upper()
    if not cleaned:
        raise ValueError("symbol must not be empty")
    return cleaned
