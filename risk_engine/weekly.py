"""Rule 8's input: buys that filled anything this week, counted from broker orders.

Pure, so the count the engine judges is provable offline. A row this cannot
read is an error, never skipped: a buy left out of the count lowers it, and a
lower count turns a refused fourth buy into an approval.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from decimal import Decimal

from .models import records, to_money

__all__ = ["MAX_ORDER_ROWS", "buys_this_week", "week_start"]

# The broker's page cap. A response this long may be cut short, and a cut-short
# history undercounts.
MAX_ORDER_ROWS = 500
_ENDED = ("filled_at", "canceled_at", "expired_at", "updated_at")


def week_start(now: datetime) -> datetime:
    """Monday 00:00 of `now`'s week, in `now`'s timezone (UTC for every caller)."""
    _require_aware(now, "now")
    return (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def buys_this_week(orders: object, now: datetime) -> int:
    """Count closed buy orders that filled anything since Monday 00:00.

    `orders` is the broker's closed-order history from before Monday (a buy
    submitted last week can fill this week). A partly filled buy that was later
    canceled has `filled_at` null and a positive `filled_qty`, so it is counted
    and windowed by the time it ended. A buy whose end time is missing is
    counted: that refuses more, never less.

    Raises on a history that is not a list of order objects, may be truncated,
    or holds a row with no buy/sell side or an unreadable fill or timestamp.
    """
    monday = week_start(now)
    rows = records(orders, "closed-order history")
    if len(rows) >= MAX_ORDER_ROWS:
        raise ValueError(
            f"closed-order history has {len(rows)} rows, the page cap; it may be truncated"
        )
    count = 0
    for row in rows:
        if not isinstance(row, Mapping):
            raise TypeError(f"closed-order row must be an object, got {type(row).__name__}")
        side = row.get("side")
        if side not in ("buy", "sell"):
            raise ValueError(f"closed order {row.get('id')!r} has no buy/sell side: {side!r}")
        if side == "sell":
            continue
        raw_qty = row.get("filled_qty")
        filled = Decimal(0) if raw_qty in (None, "") else to_money(raw_qty, "filled_qty")
        if not row.get("filled_at") and filled <= 0:
            continue
        ended = next((row[k] for k in _ENDED if row.get(k)), None)
        if ended is None or _timestamp(ended, row.get("id")) >= monday:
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
