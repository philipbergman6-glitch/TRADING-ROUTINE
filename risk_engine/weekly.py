"""Rule 8's input: the weekly trade count, from the broker's closed orders.

Pure, so the count the engine judges is provable offline. A row this cannot
read, or whose fields contradict each other, is an error, never skipped: a
buy left out of the count lowers it, and a lower count turns a refused fourth
buy into an approval. Every row is read through `check_order_row`, the
contract every order-row reader shares (ADR 0017).
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Mapping

from .models import require_collection, to_money
from .protection import broker_time, check_order_row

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
    submitted last week can fill this week). A buy counts when its
    `filled_qty` is positive, windowed by the time it filled, or else by the
    time it ended: a partly filled buy that was later canceled is counted. A
    buy whose end time is missing is counted: that refuses more, never less.

    Raises on a history that is not a list of order objects or may be
    truncated, on a row with no buy/sell side, and on any row
    `check_order_row` refuses: one whose status contradicts its fill
    quantity or times (a buy marked filled with nothing filled), or with an
    unreadable or out-of-order timestamp.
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
        if side not in ("buy", "sell"):
            raise ValueError(f"closed order {oid!r} has no buy/sell side: {side!r}")
        check_order_row(row)
        if side == "sell":
            continue
        if to_money(row["filled_qty"], f"closed buy {oid!r} filled_qty") == 0:
            continue  # nothing filled: check_order_row has refused a filled status
        ended = next((row[k] for k in _ENDED if row.get(k)), None)
        if ended is None or broker_time(ended, f"closed order {oid!r}") >= monday:
            count += 1
    return count


def _require_aware(at: datetime, name: str) -> None:
    if at.tzinfo is None:
        raise ValueError(f"{name} must be timezone-aware")
