"""The engine fails closed (rubric RE6): malformed input never becomes an order,
and an exception inside a check never becomes an approval.

The gate half (an exception inside `validate_mutation` ends in a recorded
refusal, exit 3) is in tests/test_mutation_validation.py.
"""

from dataclasses import replace
from decimal import Decimal

import pytest

from risk_engine import OrderProposal, PortfolioState, Position, validate_order
from risk_engine.models import Reservation
from risk_engine.versions import V1, StrategyParams


def book(**overrides) -> PortfolioState:
    return PortfolioState(
        **{"equity": "100000", "cash": "100000", "is_paper": True, "reservations": (), **overrides}
    )


# ---- a Boolean is not a number --------------------------------------------------
# bool subclasses int, so True used to pass as 1 share (graders, RE6 at 8d548a5).


@pytest.mark.parametrize("field", ["qty", "price", "stop_price", "trail_percent"])
@pytest.mark.parametrize("flag", [True, False])
def test_a_boolean_order_field_is_not_accepted(field, flag):
    fields = {
        "symbol": "AAPL",
        "qty": 1,
        "side": "buy",
        "price": 100,
        "stop_price": 90,
        field: flag,
    }
    with pytest.raises(TypeError, match="bool"):
        OrderProposal(**fields)


@pytest.mark.parametrize("field", ["equity", "cash"])
def test_a_boolean_account_figure_is_not_accepted(field):
    with pytest.raises(TypeError, match="bool"):
        book(**{field: True})


def test_a_boolean_weekly_trade_count_is_not_accepted():
    with pytest.raises(TypeError, match="bool"):
        book(trades_this_week=True)


@pytest.mark.parametrize("field", ["qty", "market_value"])
def test_a_boolean_position_figure_is_not_accepted(field):
    with pytest.raises(TypeError, match="bool"):
        Position(**{"symbol": "AAPL", "qty": 1, "market_value": 100, field: True})


@pytest.mark.parametrize("field", ["qty", "price"])
def test_a_boolean_reservation_figure_is_not_accepted(field):
    with pytest.raises(TypeError, match="bool"):
        Reservation(**{"intent_id": "en-1", "symbol": "AAPL", "qty": 1, "price": 100, field: True})


# ---- an exception inside a check propagates; it is never an approval -----------


class Boom(RuntimeError):
    pass


class BrokenParams(StrategyParams):
    """A version record whose position cap cannot be read."""

    def __getattribute__(self, name):
        if name == "max_position_pct":
            raise Boom("max_position_pct unreadable")
        return super().__getattribute__(name)


def broken_v1() -> BrokenParams:
    """V1's limits, except that reading the position cap raises."""
    return BrokenParams(**{f: getattr(V1, f) for f in V1.__dataclass_fields__})


class BrokenBook(PortfolioState):
    """A snapshot whose position lookup fails mid-check."""

    def position_for(self, symbol):
        raise Boom("position lookup failed")


def buy() -> OrderProposal:
    return OrderProposal("AAPL", 10, "buy", 100, stop_price=90)


def test_the_unbroken_order_is_approved():
    assert validate_order(buy(), book()).approved


def test_an_exception_reading_a_limit_is_raised_not_approved():
    with pytest.raises(Boom):
        validate_order(buy(), book(), broken_v1())


@pytest.mark.parametrize("side", ["buy", "sell"])
def test_an_exception_reading_the_book_is_raised_not_approved(side):
    proposal = replace(buy(), side=side)
    broken = BrokenBook(
        equity="100000",
        cash="100000",
        is_paper=True,
        reservations=(),
        positions=(Position("AAPL", 10, "1000"),),
    )
    with pytest.raises(Boom):
        validate_order(proposal, broken)


def test_decimal_values_still_pass():
    p = OrderProposal("AAPL", Decimal("10"), "buy", Decimal("100"), stop_price=Decimal("90"))
    assert p.qty == 10 and validate_order(p, book()).approved
