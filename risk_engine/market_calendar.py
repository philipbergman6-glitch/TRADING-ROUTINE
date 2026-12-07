"""NYSE regular-session calendar (pure; no I/O).

Counts trading sessions for rule cooldowns, sizes deployment-staleness windows,
prices reconciliation on broker history points that fall on closed days, and
supplies session close times for protection SLA checks. Holidays follow the
NYSE full-close schedule (observed Saturdays/Sundays shifted). Early closes
(1:00 p.m. Eastern) cover the sessions after Thanksgiving and Christmas Eve
when the exchange is open for a shortened day.
"""

from __future__ import annotations

from datetime import date, time, timedelta
from functools import lru_cache
from types import MappingProxyType
from typing import Mapping

# Rules below match the NYSE schedule from 2022 (Juneteenth's first year);
# earlier years and one-off closures (days of mourning) are not modelled.
FIRST_SUPPORTED_YEAR = 2022
SESSION_OPEN = time(9, 30)
REGULAR_CLOSE = time(16, 0)
EARLY_CLOSE = time(13, 0)


def _easter_sunday(year: int) -> date:
    """Anonymous Gregorian algorithm."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    month = (h + el - 7 * m + 114) // 31
    day = ((h + el - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _observe_fixed(month: int, day: int, year: int) -> date:
    """NYSE observed date for a fixed calendar holiday."""
    stamp = date(year, month, day)
    if stamp.weekday() == 5:
        return stamp - timedelta(days=1)
    if stamp.weekday() == 6:
        return stamp + timedelta(days=1)
    return stamp


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """`n` is 1-based (1 = first weekday of month)."""
    day = date(year, month, 1)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return day + timedelta(weeks=n - 1)


def _last_weekday(year: int, month: int, weekday: int) -> date:
    day = date(year, month + 1, 1) - timedelta(days=1)
    while day.weekday() != weekday:
        day -= timedelta(days=1)
    return day


def _thanksgiving(year: int) -> date:
    return _nth_weekday(year, 11, 3, 4)  # Thursday


@lru_cache(maxsize=None)
def full_closes(year: int) -> frozenset[date]:
    """Days with no regular cash equity session."""
    if year < FIRST_SUPPORTED_YEAR:
        raise ValueError(f"NYSE calendar not modelled before {FIRST_SUPPORTED_YEAR}: {year}")
    closed = {
        _observe_fixed(1, 1, year),
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _easter_sunday(year) - timedelta(days=2),
        _last_weekday(year, 5, 0),
        _observe_fixed(6, 19, year),
        _observe_fixed(7, 4, year),
        _nth_weekday(year, 9, 0, 1),
        _thanksgiving(year),
        _observe_fixed(12, 25, year),
    }
    return frozenset(closed)


@lru_cache(maxsize=None)
def early_closes(year: int) -> Mapping[date, time]:
    """Shortened sessions still open for trading."""
    out: dict[date, time] = {}
    closed = full_closes(year)
    after_thanksgiving = _thanksgiving(year) + timedelta(days=1)
    if after_thanksgiving not in closed:
        out[after_thanksgiving] = EARLY_CLOSE
    eve = date(year, 12, 24)
    if eve.weekday() < 5 and eve not in closed:
        out[eve] = EARLY_CLOSE
    # July 3 is an early close only when July 4 is a weekday (markets open July 3).
    july_four = date(year, 7, 4)
    if july_four.weekday() < 5:
        july_three = date(year, 7, 3)
        if july_three.weekday() < 5 and july_three not in closed:
            out[july_three] = EARLY_CLOSE
    return MappingProxyType(out)  # cached: callers must not mutate


def is_trading_session(day: date) -> bool:
    """True on weekdays that are not full NYSE closures."""
    return day.weekday() < 5 and day not in full_closes(day.year)


def session_close_time(day: date) -> time | None:
    """Regular or early Eastern close for an open session; None if closed."""
    if not is_trading_session(day):
        return None
    return early_closes(day.year).get(day, REGULAR_CLOSE)


def prior_trading_session(day: date) -> date:
    cursor = day
    for _ in range(366):
        cursor -= timedelta(days=1)
        if is_trading_session(cursor):
            return cursor
    raise ValueError(f"no trading session on or before {day.isoformat()}")


def sessions_between(start: date, end: date) -> int:
    """Trading sessions in (start, end]. Replaces weekday-only counts."""
    if end < start:
        raise ValueError("end must not precede start")
    count, day = 0, start
    while day < end:
        day += timedelta(days=1)
        if is_trading_session(day):
            count += 1
    return count


def session_after(start: date, sessions: int) -> date:
    if sessions <= 0:
        raise ValueError("sessions must be positive")
    day, count = start, 0
    while count < sessions:
        day += timedelta(days=1)
        if is_trading_session(day):
            count += 1
    return day


def thanksgiving(year: int) -> date:
    """US Thanksgiving (fourth Thursday of November)."""
    return _thanksgiving(year)
