"""Malformed input at every risk_engine entry point is not accepted, not guessed.

Companion to tests/test_risk_engine_fail_closed.py (rubric RE6). Each case is
a value a caller could plausibly pass by mistake: zero, negative, the wrong
type, an expired or unverifiable broker order. The engine raises, refuses
(a rule violation) or reports an issue; it never returns a payload or a clean
bill built on it. A few well-formed cases anchor each group.
"""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from risk_engine import OrderProposal, PortfolioState, validate_order, validate_stop_change
from risk_engine.engine import max_affordable_shares, validate_stop_placement, validate_stop_renewal
from risk_engine.models import Rule, to_money
from risk_engine.protection import (
    FixedStop,
    TrailingStop,
    assert_leg_matches_fixed,
    build_fixed_stop,
    build_oto_entry,
    build_trailing_stop,
    fixed_stop_at_distance,
)
from risk_engine.reconciliation import reconcile_protection
from risk_engine.versions import V1, is_broad_etf

NOW = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)


def book() -> PortfolioState:
    return PortfolioState(equity="100000", cash="100000", is_paper=True, reservations=())


# ---- money --------------------------------------------------------------------


@pytest.mark.parametrize(
    "value,error",
    [
        (None, TypeError),
        ([1], TypeError),
        ("ten", ValueError),
        ("NaN", ValueError),
        ("Infinity", ValueError),
    ],
)
def test_money_that_is_not_a_finite_decimal_is_not_accepted(value, error):
    with pytest.raises(error):
        to_money(value, "x")


def test_non_positive_equity_is_not_accepted():
    with pytest.raises(ValueError, match="equity must be positive"):
        PortfolioState(equity="0", cash="0", is_paper=True, reservations=())


@pytest.mark.parametrize("sector", [5, "   "])
def test_a_sector_that_is_not_a_name_is_not_accepted(sector):
    with pytest.raises((TypeError, ValueError), match="sector"):
        OrderProposal("AAPL", 1, "buy", 100, stop_price=90, sector=sector)


@pytest.mark.parametrize("symbol,error", [(7, TypeError), ("  ", ValueError)])
def test_a_symbol_that_is_not_a_ticker_is_not_accepted(symbol, error):
    with pytest.raises(error, match="symbol"):
        OrderProposal(symbol, 1, "buy", 100, stop_price=90)


@pytest.mark.parametrize("count", [-1, "2"])
def test_a_weekly_trade_count_that_is_not_a_count_is_not_accepted(count):
    with pytest.raises(ValueError, match="non-negative int"):
        PortfolioState(
            equity="100000", cash="0", is_paper=True, reservations=(), trades_this_week=count
        )


@pytest.mark.parametrize("price", ["0", "-1"])
def test_a_non_positive_order_price_is_not_accepted(price):
    with pytest.raises(ValueError, match="price must be positive"):
        OrderProposal("AAPL", 1, "buy", price, stop_price=90)


def test_notional_is_quantity_times_price():
    assert OrderProposal("AAPL", 3, "buy", "100.50", stop_price=90).notional == Decimal("301.50")


# ---- validate_order and the stop validators --------------------------------------


def test_params_that_are_not_a_version_record_are_refused():
    with pytest.raises(TypeError, match="params"):
        validate_order(
            OrderProposal("AAPL", 1, "buy", 100, stop_price=90), book(), {"max_positions": 6}
        )


def test_a_buy_with_both_a_stop_and_a_trail_is_refused():
    result = validate_order(
        OrderProposal("AAPL", 1, "buy", 100, stop_price=90, trail_percent=10), book()
    )
    assert result.broke(Rule.STOP_REQUIRED)
    assert any("exactly one protection type" in r for r in result.reasons())


@pytest.mark.parametrize(
    "current,new,price", [("0", "95", "100"), ("90", "-1", "100"), ("90", "95", "0")]
)
def test_a_stop_change_on_non_positive_levels_is_not_accepted(current, new, price):
    with pytest.raises(ValueError, match="positive"):
        validate_stop_change(current, new, price)


@pytest.mark.parametrize("new,price", [("95", "0"), ("0", "100")])
def test_a_stop_placement_on_non_positive_levels_is_not_accepted(new, price):
    with pytest.raises(ValueError, match="positive"):
        validate_stop_placement(new, price)


def test_a_stop_placed_at_or_above_price_is_refused():
    result = validate_stop_placement("100", "100")
    assert result.broke(Rule.STOP_DISTANCE) and "at or above" in result.reasons()[0]


@pytest.mark.parametrize("stop,price", [("90", "0"), ("0", "100")])
def test_a_renewal_on_non_positive_levels_is_not_accepted(stop, price):
    with pytest.raises(ValueError, match="positive"):
        validate_stop_renewal(stop, stop, price)


def test_a_renewal_at_or_above_price_is_refused():
    assert validate_stop_renewal("90", "90", "89.50").broke(Rule.STOP_DISTANCE)


def test_a_renewal_inside_the_minimum_distance_is_a_hold():
    # 98.00 under 99.00 is 1% away: inside 3%, but a renewal is not a move.
    assert validate_stop_renewal("98", "98", "99").approved


def test_sizing_at_a_non_positive_price_is_not_accepted():
    with pytest.raises(ValueError, match="price must be positive"):
        max_affordable_shares(book(), "0")


# ---- versions ---------------------------------------------------------------------


@pytest.mark.parametrize("symbol", [None, "", "  "])
def test_broad_etf_check_refuses_a_non_symbol(symbol):
    with pytest.raises(TypeError):
        is_broad_etf(symbol)


@pytest.mark.parametrize(
    "change,match",
    [
        ({"composition_mandate": 1}, "composition_mandate must be a bool"),
        ({"max_positions": 0}, "limits must be positive"),
        ({"entry_stop_pct": Decimal("12")}, "inside entry_stop_band"),
        ({"min_stop_distance_pct": Decimal("9.6")}, "minimum distance"),
        ({"trail_ladder": ((Decimal("15"), Decimal("2")),)}, "ladder trail"),
        ({"trail_ladder": ((Decimal("0"), Decimal("7")),)}, "positive gains"),
        ({"max_sector_positions": 0}, "max_sector_positions"),
        ({"reentry_cooldown_sessions": -1}, "non-negative"),
        ({"fallback_symbol": "XLK"}, "sector ETF"),
    ],
)
def test_an_incoherent_version_record_is_not_accepted(change, match):
    with pytest.raises((TypeError, ValueError), match=match):
        replace(V1, **change)


# ---- protection payloads ----------------------------------------------------------


@pytest.mark.parametrize(
    "build",
    [
        lambda: FixedStop("0"),
        lambda: TrailingStop("0"),
        lambda: fixed_stop_at_distance("0"),
        lambda: fixed_stop_at_distance("100", "0"),
        lambda: fixed_stop_at_distance("100", "100"),
    ],
)
def test_a_non_positive_or_impossible_protection_is_not_accepted(build):
    with pytest.raises(ValueError, match="positive|in \\(0, 100\\)"):
        build()


@pytest.mark.parametrize(
    "builder,protection",
    [
        (build_oto_entry, FixedStop("90")),
        (build_trailing_stop, TrailingStop("10")),
        (build_fixed_stop, FixedStop("90")),
    ],
)
@pytest.mark.parametrize("qty,match", [("0", "positive"), ("1.5", "whole shares")])
def test_a_protection_payload_for_a_bad_quantity_is_not_accepted(builder, protection, qty, match):
    with pytest.raises(ValueError, match=match):
        builder(symbol="AAPL", qty=qty, protection=protection)


@pytest.mark.parametrize(
    "builder,wrong",
    [
        (build_trailing_stop, FixedStop("90")),
        (build_fixed_stop, TrailingStop("10")),
    ],
)
def test_a_protection_payload_of_the_wrong_kind_is_not_accepted(builder, wrong):
    with pytest.raises(TypeError):
        builder(symbol="AAPL", qty="10", protection=wrong)


@pytest.mark.parametrize("symbol,error", [(7, TypeError), (" ", ValueError)])
def test_a_protection_payload_for_a_non_symbol_is_not_accepted(symbol, error):
    with pytest.raises(error, match="symbol"):
        build_fixed_stop(symbol=symbol, qty="10", protection=FixedStop("90"))


def test_a_fixed_stop_payload_carries_the_level():
    assert build_fixed_stop(symbol="aapl", qty="10", protection=FixedStop("90.50")) == {
        "symbol": "AAPL",
        "qty": "10",
        "side": "sell",
        "type": "stop",
        "time_in_force": "gtc",
        "stop_price": "90.5",
    }


@pytest.mark.parametrize(
    "leg,match",
    [
        ({"type": "stop"}, "missing stop_price"),
        ({"type": "stop", "stop_price": "89"}, "!= expected"),
    ],
)
def test_an_oto_leg_that_does_not_match_is_not_accepted(leg, match):
    with pytest.raises(AssertionError, match=match):
        assert_leg_matches_fixed(leg, FixedStop("90"))


# ---- protection coverage ----------------------------------------------------------


def stop(**changes):
    return {
        "id": "s1",
        "symbol": "AAPL",
        "side": "sell",
        "type": "stop",
        "status": "new",
        "time_in_force": "gtc",
        "stop_price": "90",
        "qty": "10",
        "filled_qty": "0",
        "expires_at": "2027-03-01T21:00:00Z",
        **changes,
    }


HELD = [{"symbol": "AAPL", "qty": "10"}]


def test_a_fully_covered_position_is_ok():
    report = reconcile_protection(HELD, [stop()], NOW)
    assert report["ok"] and report["positions"][0]["order_ids"] == ["s1"]


def test_a_naive_clock_is_not_accepted():
    with pytest.raises(ValueError, match="timezone-aware"):
        reconcile_protection(HELD, [stop()], NOW.replace(tzinfo=None))


@pytest.mark.parametrize("positions,orders", [({}, []), ([], {})])
def test_snapshots_that_are_not_arrays_are_refused(positions, orders):
    with pytest.raises(ValueError, match="arrays"):
        reconcile_protection(positions, orders, NOW)


@pytest.mark.parametrize(
    "positions,orders,issue",
    [
        (HELD, [stop()] + [{"id": f"x{i}", "side": "buy"} for i in range(499)], "truncated"),
        (HELD, [stop(), "not an order"], "malformed broker order"),
        (HELD, [stop(), stop(stop_price="95")], "conflicting observations"),
        (HELD, [stop(), {"symbol": "AAPL", "side": "sell"}], "without broker id"),
        (HELD + HELD, [stop()], "duplicate position"),
        ([{"symbol": "AAPL", "qty": "0"}], [], "expected a positive long position"),
        (HELD, [stop(expires_at="2026-12-04T14:00:00Z")], "expired or ambiguous expiry"),
        (HELD, [stop(stop_price="0")], "stop_price must be positive"),
        (HELD, [stop(filled_qty="10")], "filled with no positive filled_avg_price"),
        # Marked new, but it says it was canceled: not live coverage.
        (HELD, [stop(canceled_at="2026-12-04T15:00:00Z")], "status 'new' but it has"),
        (HELD, [stop(qty="5")], "held 10, verified protective quantity 5"),
    ],
)
def test_coverage_that_cannot_be_certified_is_reported(positions, orders, issue):
    report = reconcile_protection(positions, orders, NOW)
    assert not report["ok"]
    assert any(issue in i for i in report["issues"]), report["issues"]


def test_an_oto_leg_is_counted_through_its_parent():
    parent = {"id": "p1", "symbol": "AAPL", "side": "buy", "status": "filled", "legs": [stop()]}
    assert reconcile_protection(HELD, [parent], NOW)["ok"]


@pytest.mark.parametrize(
    "order",
    [
        stop(symbol="MSFT"),
        stop(side="buy"),
        stop(type="limit"),
        stop(status="held"),
        stop(time_in_force="day"),
    ],
)
def test_an_order_that_is_not_live_gtc_protection_does_not_count(order):
    report = reconcile_protection(HELD, [order], NOW)
    assert report["positions"][0]["covered_qty"] == "0" and not report["ok"]


def test_an_expiry_far_enough_away_counts():
    later = (NOW + timedelta(days=1)).isoformat()
    assert reconcile_protection(HELD, [stop(expires_at=later)], NOW)["ok"]
