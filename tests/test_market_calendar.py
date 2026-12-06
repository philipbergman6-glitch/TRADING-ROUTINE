"""NYSE calendar: holidays, early closes, and trading-session arithmetic."""
from datetime import date, time

import pytest

from risk_engine.market_calendar import (
    EARLY_CLOSE,
    REGULAR_CLOSE,
    early_closes,
    full_closes,
    is_trading_session,
    prior_trading_session,
    session_after,
    session_close_time,
    sessions_between,
    thanksgiving,
)


def test_thanksgiving_2026_is_closed():
    assert thanksgiving(2026) == date(2026, 11, 26)
    assert not is_trading_session(date(2026, 11, 26))
    assert is_trading_session(date(2026, 11, 25))


def test_black_friday_2026_is_early_close():
    fri = date(2026, 11, 27)
    assert is_trading_session(fri)
    assert session_close_time(fri) == EARLY_CLOSE
    assert early_closes(2026)[fri] == EARLY_CLOSE


@pytest.mark.parametrize(
    "day",
    [
        date(2026, 1, 1),   # New Year observed
        date(2026, 1, 19),  # MLK
        date(2026, 2, 16),  # Presidents
        date(2026, 4, 3),   # Good Friday
        date(2026, 5, 25),  # Memorial
        date(2026, 6, 19),  # Juneteenth
        date(2026, 7, 3),   # Independence observed (Sat Jul 4)
        date(2026, 9, 7),   # Labor
        date(2026, 12, 25),  # Christmas
    ],
)
def test_nyse_full_closures_2026(day):
    assert day in full_closes(2026)
    assert not is_trading_session(day)


def test_prior_trading_session_skips_thanksgiving_weekend():
    assert prior_trading_session(date(2026, 11, 26)) == date(2026, 11, 25)
    assert prior_trading_session(date(2026, 11, 30)) == date(2026, 11, 27)


def test_sessions_between_counts_trading_days_not_weekends_only():
    # Fri 2026-05-15 (before Memorial Mon 25) through Mon 2026-05-18
    assert sessions_between(date(2026, 5, 15), date(2026, 5, 18)) == 1
    # Across Thanksgiving: Wed 25 -> Mon 30 skips Thu holiday; Fri + Mon
    assert sessions_between(date(2026, 11, 25), date(2026, 11, 30)) == 2


def test_session_after_respects_holidays():
    # 20 sessions after 2026-06-09 (Tue) skips Juneteenth Fri 19 and Jul 3
    lift = session_after(date(2026, 6, 9), 20)
    assert lift == date(2026, 7, 9)


def test_regular_close_on_plain_tuesday():
    assert session_close_time(date(2026, 9, 15)) == REGULAR_CLOSE


def test_juneteenth_2022_is_closed_and_years_before_2022_hard_fail():
    assert not is_trading_session(date(2022, 6, 20))  # observed Monday
    with pytest.raises(ValueError, match="not modelled"):
        is_trading_session(date(2021, 6, 18))


def test_early_closes_mapping_is_read_only():
    with pytest.raises(TypeError):
        early_closes(2026)[date(2026, 11, 27)] = time(12, 0)  # type: ignore[index]
