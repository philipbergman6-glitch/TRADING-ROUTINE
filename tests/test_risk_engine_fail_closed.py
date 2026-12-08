"""The engine fails closed (rubric RE6): malformed input never becomes an order,
and an exception inside a check never becomes an approval.

The gate half (an exception inside `validate_mutation` ends in a recorded
refusal, exit 3) is in tests/test_mutation_validation.py.
"""

import re
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from risk_engine import OrderProposal, PortfolioState, Position, Rule, validate_order
from risk_engine.accounting import (
    cash_after,
    holdings_after,
    parse_activities,
    session_equity,
    unexplained,
)
from risk_engine.blotter import build_blotter, parse_fills
from risk_engine.models import Reservation
from risk_engine.monitor import plan_protection
from risk_engine.protection import (
    FILL_STATES,
    ORDER_STATUSES,
    check_order_row,
    expiring_protective_stops,
)
from risk_engine.versions import V1, V2, StrategyParams
from risk_engine.weekly import MAX_ORDER_ROWS
from risk_engine.weekly import trades_this_week as weekly_count


def book(**overrides) -> PortfolioState:
    rows = overrides.get("positions", ())
    # Equity is cash plus positions (ADR 0017); a malformed `positions` is
    # left for the constructor to refuse.
    valued = isinstance(rows, tuple) and all(isinstance(p, Position) for p in rows)
    held = sum(p.market_value for p in rows) if valued else 0
    cash = overrides.pop("cash", str(100000 - held))
    return PortfolioState(
        **{"equity": "100000", "cash": cash, "is_paper": True, "reservations": (), **overrides}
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
        cash="99000",
        is_paper=True,
        reservations=(),
        positions=(Position("AAPL", 10, "1000"),),
    )
    with pytest.raises(Boom):
        validate_order(proposal, broken)


def test_decimal_values_still_pass():
    p = OrderProposal("AAPL", Decimal("10"), "buy", Decimal("100"), stop_price=Decimal("90"))
    assert p.qty == 10 and validate_order(p, book()).approved


# ---- a collection must be a collection of records -------------------------------
# A string iterates as characters and a mapping as keys. Before #292, a bare
# "AAPL" became the cooldown set {"A", "P", "L"}, and {} or "" was read as an
# empty book (graders, RE6 at 0017cfe).


def v2_buy() -> OrderProposal:
    return OrderProposal("AAPL", 1, "buy", 100, stop_price=93, sector="Information Technology")


@pytest.mark.parametrize("cooldown", [frozenset({"AAPL"}), {"aapl"}, ["AAPL"], ("AAPL",)])
def test_a_cooldown_collection_refuses_the_named_symbol(cooldown):
    result = validate_order(v2_buy(), book(cooldown_symbols=cooldown), V2)
    assert result.broke(Rule.REENTRY_COOLDOWN)


@pytest.mark.parametrize("cooldown", ["AAPL", b"AAPL", {"AAPL": 1}, 7, None])
def test_a_cooldown_that_is_not_a_collection_is_refused(cooldown):
    with pytest.raises(TypeError, match="cooldown_symbols must be a collection"):
        book(cooldown_symbols=cooldown)


def test_a_cooldown_entry_that_is_not_a_symbol_is_refused():
    with pytest.raises(TypeError, match="symbol must be a string"):
        book(cooldown_symbols=[1])


def six_positions() -> tuple[Position, ...]:
    return tuple(Position(s, 10, "1000") for s in ("MSFT", "NVDA", "JNJ", "XOM", "JPM", "KO"))


def test_a_full_book_refuses_a_seventh_position():
    assert validate_order(buy(), book(positions=six_positions())).broke(Rule.MAX_POSITIONS)


@pytest.mark.parametrize(
    "positions",
    [{}, "", "AAPL", {p.symbol: p for p in six_positions()}, 6, None],
    ids=["empty-dict", "empty-str", "str", "dict", "int", "none"],
)
def test_positions_that_are_not_a_collection_are_refused(positions):
    with pytest.raises(TypeError, match="positions must be a collection"):
        book(positions=positions)


@pytest.mark.parametrize("row", [{"symbol": "AAPL", "qty": 10, "market_value": "1000"}, "AAPL"])
def test_a_position_row_that_is_not_a_position_is_refused(row):
    with pytest.raises(TypeError, match="not a Position"):
        book(positions=(row,))


def test_a_symbol_held_twice_is_refused():
    with pytest.raises(ValueError, match="AAPL held more than once"):
        book(positions=(Position("AAPL", 10, "1000"), Position("aapl", 5, "500")))


@pytest.mark.parametrize("reservations", [{}, "", None])
def test_reservations_that_are_not_a_collection_are_refused(reservations):
    with pytest.raises(TypeError, match="reservations must be a collection"):
        book(reservations=reservations)


# ---- rule 8's weekly count: every closed-order row is read or refused -----------
# Before #292, a filled buy with no side was skipped: the count fell from 3 to 2
# and a refused fourth buy was approved (graders, RE6 at 0017cfe). Before #322,
# so was a buy marked filled with nothing filled (graders, RE6 at b1e5d47): every
# row is now read through check_order_row, whose status must agree with its fill
# quantity and times (ADR 0017).

WEDNESDAY = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
THIS_WEEK = "2026-12-08T15:00:00Z"
LAST_WEEK = "2026-12-04T15:00:00Z"


def filled_buy(oid: str, at: str = THIS_WEEK, **changes) -> dict:
    """A closed buy as the broker sends it (keys and spelling as on the paper account)."""
    row = {
        "id": oid,
        "symbol": "AAPL",
        "side": "buy",
        "type": "market",
        "status": "filled",
        "qty": "10",
        "filled_qty": "10",
        "filled_avg_price": "100",
        "submitted_at": at,
        "filled_at": at,
        "canceled_at": None,
        "expired_at": None,
        "failed_at": None,
        "replaced_at": None,
    }
    return {**row, **changes}


def three_buys() -> list[dict]:
    return [filled_buy("b1"), filled_buy("b2"), filled_buy("b3")]


def test_three_filled_buys_refuse_a_fourth():
    count = weekly_count(three_buys(), WEDNESDAY)
    assert count == 3
    assert validate_order(buy(), book(trades_this_week=count)).broke(Rule.MAX_TRADES_PER_WEEK)


def test_a_buy_marked_filled_with_nothing_filled_is_refused():
    # The graders' row: before #322 it was skipped, the count fell to 2 and the
    # fourth buy was approved.
    rows = three_buys()
    rows[2].update(filled_at=None, filled_qty="0")
    with pytest.raises(ValueError, match="'b3': status 'filled' with filled_qty 0 of 10"):
        weekly_count(rows, WEDNESDAY)


def test_the_order_gate_exits_with_no_state_on_a_self_contradicting_buy(monkeypatch):
    from scripts import validate_order as vo

    rows = three_buys()
    rows[2].update(filled_at=None, filled_qty="0")
    monkeypatch.setattr(vo, "adapter", lambda *a: rows)
    with pytest.raises(SystemExit) as info:
        vo.trades_this_week(WEDNESDAY)
    assert info.value.code == vo.EXIT_NO_STATE


# What each broker status says about the fill (Alpaca's order lifecycle): a
# consistent buy row in each, and whether it is a trade.
PART = {"filled_qty": "4", "filled_at": None}
NONE = {"filled_qty": "0", "filled_at": None, "filled_avg_price": None}


def test_every_broker_status_has_a_fill_state():
    assert set(FILL_STATES) == ORDER_STATUSES


def consistent_rows(status: str) -> list[tuple[dict, bool]]:
    state = FILL_STATES[status]
    ends = {state.ends_with: THIS_WEEK} if state.ends_with not in (None, "filled_at") else {}
    return {
        "all": [({}, True)],
        "some": [(PART, True)],
        "none": [(NONE, False)],
        "part": [({**PART, **ends}, True), ({**NONE, **ends}, False)],
        "any": [({**PART, **ends}, True), ({}, True), ({**NONE, **ends}, False)],
    }[state.filled]


@pytest.mark.parametrize("status", sorted(ORDER_STATUSES))
def test_every_broker_status_is_counted_as_the_broker_means_it(status):
    for changes, is_trade in consistent_rows(status):
        rows = [*three_buys()[:2], filled_buy("b3", status=status, **changes)]
        assert weekly_count(rows, WEDNESDAY) == 2 + is_trade, (status, changes)


@pytest.mark.parametrize(
    "changes,error",
    [
        ({"filled_at": None}, "status 'filled' with no filled_at"),
        ({"filled_qty": "4"}, "status 'filled' with filled_qty 4 of 10"),
        ({"filled_qty": "0"}, "a filled_at with nothing filled"),
        ({"canceled_at": THIS_WEEK}, "status filled but it has"),
        ({"status": "partially_filled"}, "status 'partially_filled' with filled_qty 10 of 10"),
        (
            {"status": "partially_filled", **NONE},
            "status 'partially_filled' with filled_qty 0 of 10",
        ),
        ({"status": "rejected", "filled_at": None}, "status 'rejected' with filled_qty 10"),
        ({"status": "new", **PART}, "status 'new' with filled_qty 4"),
        ({"status": "held", **PART}, "status 'held' with filled_qty 4"),
        ({"status": "accepted", **NONE, "canceled_at": THIS_WEEK}, "status 'accepted' but it"),
        ({"status": "canceled", "filled_qty": "0"}, "a filled_at with nothing filled"),
        ({"status": "canceled", "filled_at": None}, "status 'canceled' with filled_qty 10 of 10"),
        ({"status": "canceled", **PART}, "status 'canceled' with no canceled_at"),
        ({"status": "expired", "filled_at": None}, "status 'expired' with filled_qty 10 of 10"),
        ({"submitted_at": None}, "no submitted_at"),
        ({"filled_qty": "11"}, "filled_qty 11 exceeds qty 10"),
        ({"filled_avg_price": None}, "no positive filled_avg_price"),
        ({"filled_avg_price": "0"}, "no positive filled_avg_price"),
        # Submitted this week, "filled" last week: windowed out by a time that
        # contradicts the row's own submission.
        ({"filled_at": LAST_WEEK}, "filled_at '2026-12-04T15:00:00Z' precedes submitted_at"),
        ({"status": "FILLED"}, "status 'FILLED' is not one of"),
        ({"status": None}, "status None is not one of"),
        ({"symbol": None}, "not a ticker"),
    ],
)
def test_a_buy_whose_status_contradicts_its_fill_is_refused(changes, error):
    rows = [*three_buys()[:2], filled_buy("b3", **changes)]
    with pytest.raises(ValueError, match=re.escape(error)):
        weekly_count(rows, WEDNESDAY)


# Every value each fill field can take, as far as the count is concerned.
FILL_FIELDS = {
    "status": sorted(ORDER_STATUSES),
    "filled_qty": ["0", "4", "10", "11", None],
    "filled_at": [None, THIS_WEEK, "2026-12-09T14:00:00Z"],
    "filled_avg_price": [None, "0", "100"],
    "qty": [None, "4", "10", "20"],
    "canceled_at": [None, THIS_WEEK, LAST_WEEK],
    "expired_at": [None, LAST_WEEK],
    "submitted_at": [None, LAST_WEEK],
    "updated_at": [None, LAST_WEEK],
}


def test_no_one_or_two_field_change_to_a_filled_buy_lowers_the_count():
    # Dropping a filled buy from the count takes a row that is consistent and
    # unfilled: a status other than filled, filled_qty 0 and no filled_at --
    # three fields. Any one or two changed (the graders changed two) is either
    # still a trade or refused.
    fields = list(FILL_FIELDS.items())
    changes = [{k: v} for k, vs in fields for v in vs]
    changes += [
        {k1: v1, k2: v2}
        for i, (k1, vs1) in enumerate(fields)
        for k2, vs2 in fields[i + 1 :]
        for v1 in vs1
        for v2 in vs2
    ]
    refused = 0
    for change in changes:
        rows = [*three_buys()[:2], filled_buy("b3", **change)]
        try:
            count = weekly_count(rows, WEDNESDAY)
        except (ValueError, TypeError):
            refused += 1
            continue
        assert count == 3, change
    assert refused > len(changes) // 2  # the sweep reaches the contract, not just the count


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "canceled", "filled_at": None},
        {"status": "expired", "filled_qty": "4", "filled_at": None},
        {"status": "replaced", "filled_at": None},
    ],
)
def test_a_stale_updated_at_never_windows_a_fill_out_of_the_week(changes):
    # The spec review's row (#322): a fill with no fill or end time was windowed
    # by updated_at, which nothing checks; last week's updated_at lowered the
    # count to 2. It is refused, or counted: never dropped.
    rows = [*three_buys()[:2], filled_buy("b3", updated_at=LAST_WEEK, **changes)]
    try:
        assert weekly_count(rows, WEDNESDAY) == 3
    except ValueError:
        pass


# A row that turns contradictory mid-session must never stop a close, a stop
# renewal or a protection repair: only the weekly count (adds_risk) refuses it.
CONTRADICTORY_STOPS = [
    {"status": "new", "filled_qty": "5"},
    {"status": "new", "canceled_at": "2026-12-08T15:00:00Z"},
    {"status": "filled", "filled_qty": "0"},
    {"filled_qty": None},
]


@pytest.mark.parametrize("changes", CONTRADICTORY_STOPS)
def test_only_the_risk_adding_reader_refuses_a_contradictory_stop(changes):
    row = stop_order(**changes)
    assert check_order_row(row) is row
    with pytest.raises(ValueError):
        check_order_row(row, adds_risk=True)
    expiring_protective_stops([row], datetime(2026, 12, 9, tzinfo=timezone.utc))
    plan_protection([], [row], datetime(2026, 12, 9, tzinfo=timezone.utc), V1)


def _broker_with_a_refused_history(monkeypatch):
    from scripts import validate_order as vo

    rows = three_buys()
    rows[2].update(filled_at=None, filled_qty="0")
    reads = []

    def adapter(*args):
        reads.append(args[0])
        if args[0] == "orders":
            return rows
        if args[0] == "account":
            return {
                "equity": "100000",
                "cash": "100000",
                "long_market_value": "0",
                "short_market_value": "0",
            }
        return []

    monkeypatch.setattr(vo, "adapter", adapter)
    return vo, reads


def test_a_sell_or_stop_never_reads_the_weekly_history(monkeypatch):
    # Rule 8 judges buys only: a closed history the count refuses must never
    # block an order that reduces risk (the #311 lesson, #322).
    vo, reads = _broker_with_a_refused_history(monkeypatch)
    state = vo.read_portfolio(WEDNESDAY, None, V1, reservations=(), adds_risk=False)
    assert state.trades_this_week == 0 and "orders" not in reads


def test_a_buy_reads_the_weekly_history_and_refuses_it(monkeypatch):
    vo, reads = _broker_with_a_refused_history(monkeypatch)
    with pytest.raises(SystemExit) as info:
        vo.read_portfolio(WEDNESDAY, None, V1, reservations=(), adds_risk=True)
    assert info.value.code == vo.EXIT_NO_STATE and "orders" in reads


@pytest.mark.parametrize("side", [None, "", "short", 1, "BUY"])
def test_a_closed_order_without_a_buy_or_sell_side_is_refused(side):
    rows = three_buys()
    rows[2]["side"] = side
    with pytest.raises(ValueError, match="'b3' has no buy/sell side"):
        weekly_count(rows, WEDNESDAY)


def test_a_closed_order_missing_its_side_key_is_refused():
    rows = three_buys()
    del rows[2]["side"]
    with pytest.raises(ValueError, match="no buy/sell side"):
        weekly_count(rows, WEDNESDAY)


@pytest.mark.parametrize("orders", [{}, "", {"b1": filled_buy("b1")}, None, 3])
def test_a_history_that_is_not_a_list_of_orders_is_refused(orders):
    with pytest.raises(TypeError, match="closed-order history must be a collection"):
        weekly_count(orders, WEDNESDAY)


@pytest.mark.parametrize("row", ["buy", ["buy"], None])
def test_a_closed_order_row_that_is_not_an_object_is_refused(row):
    with pytest.raises(TypeError, match="closed-order row must be an object"):
        weekly_count([*three_buys(), row], WEDNESDAY)


def test_a_history_at_the_page_cap_is_refused():
    rows = [{"id": f"s{i}", "side": "sell"} for i in range(MAX_ORDER_ROWS)]
    with pytest.raises(ValueError, match="may be truncated"):
        weekly_count(rows, WEDNESDAY)


@pytest.mark.parametrize(
    "changes,error",
    [
        ({"filled_qty": "ten"}, ValueError),
        ({"filled_qty": 1.5}, TypeError),
        ({"filled_at": "yesterday"}, ValueError),
        ({"filled_at": "2026-12-08T15:00:00"}, ValueError),  # naive
        ({"filled_at": 1765206000}, TypeError),
    ],
)
def test_an_unreadable_fill_is_refused_not_skipped(changes, error):
    rows = [*three_buys()[:2], filled_buy("b3", **changes)]
    with pytest.raises(error):
        weekly_count(rows, WEDNESDAY)


@pytest.mark.parametrize(
    "changes",
    [{"filled_qty": None}, {"filled_qty": ""}, {"filled_qty": "-1"}],
    ids=["none", "empty", "negative"],
)
def test_a_buy_without_a_readable_filled_qty_is_refused(changes):
    # Read as 0, the third buy would drop out of the count (spec review, #292).
    rows = [*three_buys()[:2], filled_buy("b3", filled_at=None, **changes)]
    with pytest.raises(ValueError, match="filled_qty"):
        weekly_count(rows, WEDNESDAY)


def test_a_buy_missing_its_fill_keys_is_refused():
    row = filled_buy("b3")
    del row["filled_qty"], row["filled_at"]
    with pytest.raises(ValueError, match="no filled_qty"):
        weekly_count([*three_buys()[:2], row], WEDNESDAY)


def test_a_naive_clock_is_refused():
    with pytest.raises(ValueError, match="timezone-aware"):
        weekly_count([], WEDNESDAY.replace(tzinfo=None))


def test_what_the_weekly_count_counts():
    rows = [
        filled_buy("this-week"),
        filled_buy("last-week", at=LAST_WEEK),
        filled_buy("sold", side="sell"),
        filled_buy("unfilled", status="canceled", canceled_at=THIS_WEEK, **NONE),
        # Partly filled then canceled, as the paper account reports it: windowed
        # by the fill.
        filled_buy("partial", status="canceled", filled_qty="4", canceled_at=THIS_WEEK),
        # Partly filled then canceled with no fill time: windowed by the cancel.
        filled_buy(
            "partial-old",
            at=LAST_WEEK,
            status="canceled",
            filled_qty="4",
            filled_at=None,
            canceled_at=LAST_WEEK,
        ),
        # Partly filled and no end time at all: counted, since that refuses
        # more, never less.
        filled_buy("undated", status="expired", filled_qty="4", filled_at=None),
    ]
    assert weekly_count(rows, WEDNESDAY) == 3


def test_the_order_gate_exits_with_no_state_on_a_sideless_row(monkeypatch):
    from scripts import validate_order as vo

    rows = three_buys()
    del rows[2]["side"]
    monkeypatch.setattr(vo, "adapter", lambda *a: rows)
    with pytest.raises(SystemExit) as info:
        vo.trades_this_week(WEDNESDAY)
    assert info.value.code == vo.EXIT_NO_STATE


# ---- the other record inputs: fills, activities, history, open orders -----------

NOT_RECORDS = [{}, "", "AAPL", None]


@pytest.mark.parametrize("rows", NOT_RECORDS)
def test_fill_rows_that_are_not_a_collection_are_refused(rows):
    with pytest.raises(TypeError, match="fill rows must be a collection"):
        parse_fills(rows)


@pytest.mark.parametrize("rows", NOT_RECORDS)
def test_activity_rows_that_are_not_a_collection_are_refused(rows):
    with pytest.raises(TypeError, match="activity rows must be a collection"):
        parse_activities(rows)


def test_a_blotter_refuses_a_bare_string_of_excluded_symbols():
    with pytest.raises(TypeError, match="exclude_symbols must be a collection"):
        build_blotter([], exclude_symbols="AAPL")


@pytest.mark.parametrize("fills", [[{"symbol": "AAPL", "side": "buy"}], "AAPL", {}])
def test_a_blotter_refuses_fills_that_are_not_fills(fills):
    with pytest.raises(TypeError, match="Fill|fills must be a collection"):
        build_blotter(fills)


def test_portfolio_history_that_is_not_a_collection_is_refused():
    with pytest.raises(TypeError, match="timestamps must be a collection"):
        session_equity({}, [])


def stop_order(**changes) -> dict:
    return {
        "id": "s1",
        "symbol": "AAPL",
        "side": "sell",
        "type": "stop",
        "filled_qty": "0",
        "status": "new",
        "qty": "10",
        "stop_price": "90",
        "expires_at": "2026-12-10T21:00:00Z",
        **changes,
    }


def test_an_expiring_stop_is_due_for_renewal():
    (due,) = expiring_protective_stops([stop_order()], WEDNESDAY)
    assert due["order_id"] == "s1"


@pytest.mark.parametrize("orders", NOT_RECORDS)
def test_open_orders_that_are_not_a_collection_are_refused(orders):
    with pytest.raises(TypeError, match="orders must be a collection"):
        expiring_protective_stops(orders, WEDNESDAY)


def test_an_open_order_that_is_not_an_object_is_refused():
    with pytest.raises(TypeError, match="order row must be an object"):
        expiring_protective_stops(["s1"], WEDNESDAY)


@pytest.mark.parametrize("key", ["side", "type", "status"])
@pytest.mark.parametrize("value", [None, ""])
def test_a_stop_missing_a_key_is_refused_not_left_to_expire(key, value):
    with pytest.raises(ValueError, match=f"{key} {value!r} is not one of"):
        expiring_protective_stops([stop_order(**{key: value})], WEDNESDAY)
    position = {"symbol": "AAPL", "qty": "10", "avg_entry_price": "100", "current_price": "100"}
    with pytest.raises(ValueError, match="is not one of"):
        plan_protection([position], [stop_order(**{key: value})], WEDNESDAY)


def test_an_order_with_an_unknown_side_is_refused():
    with pytest.raises(ValueError, match="side 'short' is not one of"):
        expiring_protective_stops([stop_order(side="short")], WEDNESDAY)


@pytest.mark.parametrize("value", NOT_RECORDS)
def test_accounting_inputs_that_are_not_collections_are_refused(value):
    for call in (
        lambda: holdings_after(value),
        lambda: cash_after(value, []),
        lambda: cash_after([], value),
        lambda: unexplained(value),
    ):
        with pytest.raises(TypeError, match="must be a collection"):
            call()


# ---- a version's trail ladder is a collection of rungs ---------------------------
# An empty ladder ({} or "") left every trail at the base: never tightened.


@pytest.mark.parametrize("ladder", [{}, "", (), None])
def test_a_ladder_that_is_not_a_collection_of_rungs_is_refused(ladder):
    with pytest.raises((TypeError, ValueError), match="trail_ladder"):
        replace(V1, trail_ladder=ladder)


def test_a_ladder_given_as_a_list_is_kept_as_a_tuple():
    ladder = [(Decimal("15"), Decimal("7"))]
    assert replace(V1, trail_ladder=ladder).trail_ladder == tuple(ladder)
