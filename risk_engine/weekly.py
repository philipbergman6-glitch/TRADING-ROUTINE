"""Rule 8's input: the weekly trade count, from the broker's closed orders.

Pure, so the count the engine judges is provable offline. A row this cannot
read is an error, never skipped: a buy left out of the count lowers it, and a
lower count turns a refused fourth buy into an approval.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Mapping

from .models import require_collection, to_money

__all__ = ["MAX_ORDER_ROWS", "trades_this_week", "week_start"]

# The broker's page cap. A response this long may be cut short, and a cut-short
# history undercounts.
MAX_ORDER_ROWS = 500
_ENDED = ("filled_at", "canceled_at", "expired_at", "updated_at")


def week_start(now: datetime) -> datetime:
    """Monday 00:00 of `now`'s week, in `now`'s timezone (UTC for every caller)."""
    _require_aware(now, "now")
    return (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def trades_this_week(orders: object, now: datetime) -> int:
    """Count closed buy orders that filled anything since Monday 00:00.

    `orders` is the broker's closed-order history from before Monday (a buy
    submitted last week can fill this week). A partly filled buy that was later
    canceled has `filled_at` null and a positive `filled_qty`, so it is counted
    and windowed by the time it ended. A buy whose end time is missing is
    counted: that refuses more, never less.

    Raises on a history that is not a list of order objects or may be
    truncated, and on a row with no buy/sell side, a buy with no readable
    non-negative `filled_qty`, or an unreadable timestamp.
    """
    monday = week_start(now)
    rows = require_collection(orders, "closed-order history")
    if len(rows) >= MAX_ORDER_ROWS:
        raise ValueError(
            f"closed-order history has {len(rows)} rows, the page cap; it may be truncated"
        )
    count = 0
    for row in rows:
        if not isinstance(row, Mapping):
            raise TypeError(f"closed-order row must be an object, got {type(row).__name__}")
        oid = row.get("id")
        side = row.get("side")
        side = side.lower() if isinstance(side, str) else side
        if side not in ("buy", "sell"):
            raise ValueError(f"closed order {oid!r} has no buy/sell side: {side!r}")
        if side == "sell":
            continue
        if row.get("filled_qty") in (None, ""):
            raise ValueError(f"closed buy {oid!r} has no filled_qty")
        filled = to_money(row["filled_qty"], f"closed buy {oid!r} filled_qty")
        if filled < 0:
            raise ValueError(f"closed buy {oid!r} has a negative filled_qty: {filled}")
        if not row.get("filled_at") and filled == 0:
            continue
        ended = next((row[k] for k in _ENDED if row.get(k)), None)
        if ended is None or _timestamp(ended, oid) >= monday:
            count += 1
    return count


def _timestamp(value: object, order_id: object) -> datetime:
    if not isinstance(value, str):
        raise TypeError(f"closed order {order_id!r}: timestamp must be a string, got {value!r}")
    try:
        at = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"closed order {order_id!r}: unreadable timestamp {value!r}") from exc
    _require_aware(at, f"closed order {order_id!r} timestamp")
    return at


def _require_aware(at: datetime, name: str) -> None:
    if at.tzinfo is None:
        raise ValueError(f"{name} must be timezone-aware")
