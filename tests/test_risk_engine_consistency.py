"""Well-typed but inconsistent input never approves (ADR 0017, ticket #306).

Each value here has the right type and would pass a type check, but it
contradicts another value or what the field means: a long position worth less
than nothing, equity that is not cash plus positions, a stop at or above the
price it protects. Every one must raise or refuse; none may approve.

The sweep at the end is the graders' method run against the engine: start
from a book the engine refuses, change one field to an inconsistent value, and
check the verdict never turns into an approval.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from risk_engine import (
    OrderProposal,
    PortfolioState,
    Position,
    Reservation,
    Rule,
    max_affordable_shares,
    required_trail_percent,
    validate_order,
)
from risk_engine.models import EQUITY_IDENTITY_TOLERANCE_PCT
from risk_engine.monitor import plan_protection

ROOT = Path(__file__).resolve().parent.parent


def book(*positions: Position, equity: str = "100000", **overrides) -> PortfolioState:
    """A consistent book: cash is equity less what is held."""
    held = sum((p.market_value for p in positions), Decimal(0))
    fields = dict(
        equity=equity,
        cash=str(Decimal(equity) - held),
        is_paper=True,
        reservations=(),
        positions=positions,
    )
    return PortfolioState(**{**fields, **overrides})


def top_up(**overrides) -> OrderProposal:
    """30 AAPL at $100 with a 10% stop: $3,000 on a $18,000 holding is 21%."""
    fields = dict(symbol="AAPL", qty=30, side="buy", price=100, stop_price=90)
    return OrderProposal(**{**fields, **overrides})


# --- The counterexample the RE6 graders ran ----------------------------------

GRADER_COMMAND = (
    "from risk_engine import OrderProposal, PortfolioState, Position, validate_order; "
    'p=OrderProposal("AAPL",30,"buy",100,stop_price=90); '
    "print([(mv,validate_order(p,PortfolioState(100000,82000,True,(),"
    '(Position("AAPL",180,mv),))).approved) for mv in (18000,-18000)])'
)


def test_the_graders_exact_command_no_longer_approves():
    """`env -i PATH="$PATH" python3 -S -c '...'` from RE.md (2026-12-08-final).

    It printed [(18000, False), (-18000, True)]: the sign-flipped market value
    approved. Now the well-formed book still refuses and the flipped one never
    reaches a verdict.
    """
    run = subprocess.run(
        [sys.executable, "-S", "-c", GRADER_COMMAND],
        cwd=ROOT,
        env={"PATH": os.environ.get("PATH", "")},
        capture_output=True,
        text=True,
    )
    assert run.returncode != 0
    assert "True" not in run.stdout
    assert "Position AAPL: market_value must be positive for 180 shares held" in run.stderr


def test_the_well_formed_book_still_refuses_at_21_percent():
    result = validate_order(top_up(), book(Position("AAPL", 180, 18000)))
    assert result.broke(Rule.MAX_POSITION_PCT)
    assert "21.00%" in " ".join(result.reasons())


# --- Positions: a long holding has positive shares and a positive value ------


@pytest.mark.parametrize(
    ("qty", "market_value", "message"),
    [
        (180, -18000, "market_value must be positive"),  # long shares, negative value
        (180, 0, "market_value must be positive"),  # shares held, worth nothing
        (-180, -18000, "qty must be positive"),  # a short: margin, not cash (rule 13)
        (-180, 18000, "qty must be positive"),  # short shares, positive value
        (0, 0, "qty must be positive"),  # an empty row is not a holding
        (0, 18000, "qty must be positive"),  # no shares, some value
    ],
)
def test_a_position_whose_sign_contradicts_a_long_holding_is_refused(qty, market_value, message):
    with pytest.raises(ValueError, match=message):
        Position("AAPL", qty, market_value)


def test_a_mark_that_understates_the_holding_cannot_make_room():
    """180 shares marked at $1 total, equity consistent with that mark: the
    buy is sized at the proposal's $100, so the holding counts as $18,000."""
    cheap = Position("AAPL", 180, 1)
    result = validate_order(top_up(), book(cheap, equity="82001"))
    assert result.broke(Rule.MAX_POSITION_PCT)


def test_a_price_below_the_mark_cannot_shrink_a_top_up():
    """The proposal says $1 a share for a name the broker marks at $100."""
    result = validate_order(top_up(price=1, stop_price="0.9"), book(Position("AAPL", 180, 18000)))
    assert result.broke(Rule.MAX_POSITION_PCT)
    assert max_affordable_shares(book(Position("AAPL", 180, 18000)), "1", "AAPL") == 20


@pytest.mark.parametrize(
    "symbol",
    [
        "AAPL\u200b",  # a zero-width space: reads as AAPL, is not AAPL
        "\u0410APL",  # a Cyrillic capital A
        "AAPL260116C00150000",  # an option contract (rule 1)
        "AA PL",
        "$AAPL",
    ],
)
def test_a_held_symbol_that_is_not_a_ticker_is_refused(symbol):
    """Such a holding would hide from position_for() and drop out of the size
    of a buy of the real name (30% would read as 10%)."""
    with pytest.raises(ValueError, match="not an equity ticker"):
        Position(symbol, 20, 2000)
    with pytest.raises(ValueError, match="not an equity ticker"):
        Reservation("en-1", symbol, 1, 100)
    with pytest.raises(ValueError, match="not an equity ticker"):
        book(cooldown_symbols={symbol})


def test_a_second_spelling_of_a_share_class_is_not_a_second_name():
    """The broker writes BRK.B. BRK-B held is refused; BRK-B proposed is a rule 1
    refusal, so it can never be sized apart from the BRK.B holding."""
    with pytest.raises(ValueError, match="not an equity ticker"):
        Position("BRK-B", 180, 18000)
    held = book(Position("BRK.B", 180, 18000))
    assert validate_order(top_up(symbol="BRK-B", qty=1), held).broke(Rule.STOCKS_ONLY)
    assert validate_order(top_up(symbol="BRK.B"), held).broke(Rule.MAX_POSITION_PCT)


@pytest.mark.parametrize(
    ("market_value", "price"),
    [("4000", "100"), ("2000", "200"), ("2000.01", "100"), ("1999.99", "100")],
)
def test_a_value_that_is_not_the_shares_at_the_brokers_price_is_refused(market_value, price):
    with pytest.raises(ValueError, match="is not 20 shares at"):
        Position("AAPL", 20, market_value, current_price=price)


def test_a_cheap_share_marked_a_cent_off_is_refused():
    """A cent is 2% of a $0.50 share: enough to move a stop across rule 7's 3%."""
    with pytest.raises(ValueError, match="is not 1 shares at"):
        Position("F", 1, "0.51", current_price="0.50")


def test_a_value_rounded_to_the_cent_is_the_shares_at_the_price():
    assert Position("AAPL", 3, "300.37", current_price="100.1234").current_price == Decimal(
        "100.1234"
    )


@pytest.mark.parametrize(
    "sector", ["information technology", "Information  Technology", "Tech", "IT", "Any"]
)
def test_a_sector_that_is_not_a_gics_name_is_refused(sector):
    """The v2 cap counts sectors by name: a second spelling would count apart."""
    with pytest.raises(ValueError, match="not a GICS sector name"):
        Position("AAPL", 20, 2000, sector=sector)
    with pytest.raises(ValueError, match="not a GICS sector name"):
        top_up(sector=sector)


def test_a_reservation_of_the_same_name_counts_at_no_less_than_the_sizing_price():
    """10 AAPL held at $100 and 10 more reserved at $0.0001: the reservation is
    sized at the mark, so the 20% cap still sees 25%."""
    reserved = (Reservation("en-1", "AAPL", 10, "0.0001"),)
    state = book(Position("AAPL", 10, 1000), equity="10000", reservations=reserved)
    result = validate_order(top_up(qty=5), state)
    assert result.broke(Rule.MAX_POSITION_PCT)
    assert "25.00%" in " ".join(result.reasons())
    assert max_affordable_shares(state, "100", "AAPL") == 0


def test_a_reservation_of_another_held_name_counts_at_no_less_than_its_mark():
    """MSFT held at $100 with 70 more reserved at $0.0001: deployment counts the
    reservation at $7,000, so a $1,000 AAPL buy deploys 90%, over the 85% cap,
    and $500 of headroom is left: 5 shares, not the 75 the raw price allows."""
    reserved = (Reservation("en-1", "MSFT", 70, "0.0001"),)
    state = book(Position("MSFT", 10, 1000), equity="10000", reservations=reserved)
    result = validate_order(top_up(qty=10), state)
    assert result.broke(Rule.MAX_DEPLOYMENT_PCT)
    assert "90.00%" in " ".join(result.reasons())
    assert max_affordable_shares(state, "100", "AAPL") == 5


# --- The account: cash is never negative, equity is cash plus positions ------


def test_negative_cash_is_refused():
    with pytest.raises(ValueError, match="cash must not be negative"):
        PortfolioState(equity="100000", cash="-1", is_paper=True, reservations=())


@pytest.mark.parametrize(
    ("equity", "cash", "why"),
    [
        ("1000000", "82000", "equity overstated: the 20% cap would read as 2.1%"),
        ("100000", "100000", "cash overstated: positions counted twice"),
        ("100000", "50000", "cash understated"),
        ("100000", "200000", "cash above equity in a long-only book"),
    ],
)
def test_equity_that_is_not_cash_plus_positions_is_refused(equity, cash, why):
    with pytest.raises(ValueError, match="is not cash .* plus positions"):
        PortfolioState(
            equity=equity,
            cash=cash,
            is_paper=True,
            reservations=(),
            positions=(Position("AAPL", 180, 18000),),
        )


def test_equity_inside_the_tolerance_sizes_on_the_lower_figure():
    """Equity 0.9% above cash plus positions passes the identity, but the
    percentages are measured on cash plus positions, so the slack never loosens
    a limit: 21% stays 21%."""
    assert EQUITY_IDENTITY_TOLERANCE_PCT == 1
    state = PortfolioState(
        equity="100900",
        cash="82000",
        is_paper=True,
        reservations=(),
        positions=(Position("AAPL", 180, 18000),),
    )
    assert state.sizing_equity == 100000
    result = validate_order(top_up(), state)
    assert "21.00%" in " ".join(result.reasons())


# --- Orders: protection must make sense for the order it protects ------------


@pytest.mark.parametrize("stop", [0, -90, "-0.01"])
def test_a_stop_price_that_is_not_positive_is_refused(stop):
    with pytest.raises(ValueError, match="stop_price must be positive"):
        top_up(stop_price=stop)


@pytest.mark.parametrize("trail", [0, -10, 100, 150])
def test_a_trail_percent_outside_0_to_100_is_refused(trail):
    with pytest.raises(ValueError, match=r"trail_percent must be in \(0, 100\)"):
        top_up(stop_price=None, trail_percent=trail)


@pytest.mark.parametrize("stop", [100, 101, 500])
def test_a_stop_at_or_above_the_price_on_a_long_buy_is_refused(stop):
    result = validate_order(top_up(qty=10, stop_price=stop), book())
    assert result.broke(Rule.STOP_DISTANCE)


def sell(**overrides) -> OrderProposal:
    fields = dict(symbol="AAPL", qty=10, side="sell", price=100)
    return OrderProposal(**{**fields, **overrides})


@pytest.mark.parametrize(
    "protection",
    [
        {"stop_price": 100},  # at the price: fills at once
        {"stop_price": 120},  # above the price
        {"stop_price": 99},  # inside rule 7's 3%
        {"trail_percent": 1},  # inside the 3% minimum
        {"trail_percent": 50},  # wider than the base trail
        {"stop_price": 90, "trail_percent": 10},  # two protection types
    ],
)
def test_a_protective_sell_with_inconsistent_protection_is_refused(protection):
    result = validate_order(sell(**protection), book(Position("AAPL", 180, 18000)))
    assert not result.approved


def test_a_protective_sell_with_a_consistent_stop_is_approved():
    held = book(Position("AAPL", 180, 18000))
    assert validate_order(sell(stop_price=90), held).approved
    assert validate_order(sell(trail_percent=10), held).approved
    assert validate_order(sell(), held).approved


# --- Protection is judged at every price the engine knows -------------------

HELD_AT_200 = (Position("AAPL", 10, 2000, current_price=200),)


@pytest.mark.parametrize(
    ("proposal", "match"),
    [
        # A quote above the mark lifts a stop above the market.
        (top_up(qty=5, price=300, stop_price=270), "stop 270 is not below entry 200"),
        # A quote below the mark stretches the stop past the band.
        (top_up(qty=5, price=100, stop_price=90), "below 100 and 55.00% below 200"),
        # A protective sell priced above the mark.
        (sell(price=300, stop_price=195), "within|below price"),
    ],
)
def test_a_price_that_contradicts_the_mark_cannot_stretch_a_stop(proposal, match):
    """The third blind pass: protection used the proposal's price alone, so a
    quote of 300 on a name marked at 200 approved a stop at 270."""
    result = validate_order(proposal, book(*HELD_AT_200))
    assert not result.approved
    assert result.broke(Rule.STOP_DISTANCE)
    assert any(re.search(match, r) for r in result.reasons()), result.reasons()


def test_a_stop_that_fits_both_prices_is_approved():
    assert validate_order(top_up(qty=5, price=200, stop_price=180), book(*HELD_AT_200)).approved
    assert validate_order(top_up(qty=5, price=201, stop_price=181), book(*HELD_AT_200)).approved
    assert validate_order(sell(price=200, stop_price=190), book(*HELD_AT_200)).approved


# --- Other engine inputs -----------------------------------------------------


def test_a_gain_below_minus_100_percent_is_refused():
    with pytest.raises(ValueError, match="below -100%"):
        required_trail_percent("-100.01")
    assert required_trail_percent("-100") == 10


GOOD_ROW = {
    "symbol": "AAPL",
    "side": "long",
    "qty": "180",
    "market_value": "18000",
    "avg_entry_price": "90",
    "current_price": "100",
}
GOOD_ACCOUNT = {
    "equity": "100000",
    "cash": "82000",
    "long_market_value": "18000",
    "short_market_value": "0",
}
DROP = object()


def changed(base: dict, **changes) -> dict:
    """`base` with each change applied; a change to DROP removes the key."""
    merged = {**base, **changes}
    return {k: v for k, v in merged.items() if v is not DROP}


NOW = datetime(2026, 12, 8, 15, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("row", "match"),
    [
        (changed(GOOD_ROW, market_value="17000"), "is not 180 shares at 100"),
        (changed(GOOD_ROW, qty="-180", market_value="-18000"), "qty must be positive"),
        (changed(GOOD_ROW, side="short"), "side must be 'long'"),
        (changed(GOOD_ROW, side=DROP), r"missing \['side'\]"),
        (changed(GOOD_ROW, market_value=DROP), r"missing \['market_value'\]"),
        (changed(GOOD_ROW, avg_entry_price="0"), "avg_entry_price must be positive"),
        (changed(GOOD_ROW, avg_entry_price="-90"), "avg_entry_price must be positive"),
        (changed(GOOD_ROW, avg_entry_price=DROP), "missing .'avg_entry_price'."),
        (changed(GOOD_ROW, symbol="AAPL\u200b"), "not an equity ticker"),
    ],
)
def test_the_monitor_refuses_a_position_row_that_contradicts_itself(row, match):
    """The monitor sets a trail from current_price and the gain from the entry:
    a row that disagrees with itself could rest a stop below the old one."""
    assert plan_protection([GOOD_ROW], [], NOW).holds == []
    with pytest.raises(ValueError, match=match):
        plan_protection([row], [], NOW)


# --- Broker order rows: the floor and the planner read them exactly ----------

GOOD_TRAIL = {
    "id": "t1",
    "symbol": "AAPL",
    "side": "sell",
    "type": "trailing_stop",
    "filled_qty": "0",
    "status": "new",
    "qty": "180",
    "stop_price": "99",
    "hwm": "110",
    "trail_percent": "10",
}


@pytest.mark.parametrize(
    ("row", "match"),
    [
        (changed(GOOD_TRAIL, stop_price="50"), "is not hwm 110 less the trail"),
        (changed(GOOD_TRAIL, hwm="200"), "is not hwm 200 less the trail"),
        (changed(GOOD_TRAIL, stop_price="98.98"), "is not hwm 110 less the trail"),
        (changed(GOOD_TRAIL, trail_percent="40"), "less the trail"),
        (changed(GOOD_TRAIL, trail_percent=DROP), "comes with its trail"),
        (changed(GOOD_TRAIL, trail_price="11"), "carries both"),
        (changed(GOOD_TRAIL, trail_percent="0"), r"trail_percent must be in \(0, 100\)"),
        (changed(GOOD_TRAIL, trail_percent="100"), r"trail_percent must be in \(0, 100\)"),
        (changed(GOOD_TRAIL, side="buy"), "is not hwm 110 plus the trail"),
        (changed(GOOD_TRAIL, symbol="aapl"), "not a ticker as the broker spells it"),
        (changed(GOOD_TRAIL, symbol="AAPL "), "not a ticker as the broker spells it"),
        (changed(GOOD_TRAIL, symbol=DROP), "not a ticker as the broker spells it"),
        (changed(GOOD_TRAIL, type="STOP"), "type 'STOP' is not one of"),
        (changed(GOOD_TRAIL, type=DROP), "type None is not one of"),
        (changed(GOOD_TRAIL, status="CANCELED"), "status 'CANCELED' is not one of"),
        (changed(GOOD_TRAIL, status=DROP), "status None is not one of"),
        (changed(GOOD_TRAIL, side="SELL"), "side 'SELL' is not one of"),
        (changed(GOOD_TRAIL, qty="0"), "qty must be positive"),
        (changed(GOOD_TRAIL, stop_price="-99"), "stop_price must be positive"),
    ],
)
def test_an_order_row_that_contradicts_itself_is_refused_everywhere(row, match):
    """The third blind pass: a trailing stop whose stop_price is below what its
    hwm and trail imply set a floor of 50 under a real 99 and approved a stop
    at 85; a row spelt `aapl`, `STOP` or `CANCELED`, or missing its status,
    dropped out of the floor check. Each is now refused by the gate, the
    planner and renewal alike."""
    from scripts.validate_mutation import validate_mutation

    held = book(Position("AAPL", 180, 18000))
    body = json.dumps(
        {
            "symbol": "AAPL",
            "side": "sell",
            "type": "stop",
            "time_in_force": "gtc",
            "qty": "180",
            "stop_price": "85",
        }
    )
    reads = {
        ("asset", "AAPL"): {
            "symbol": "AAPL",
            "class": "us_equity",
            "status": "active",
            "tradable": True,
        },
        ("orders", "closed", "2026-12-08T14:45:00Z"): [],
    }

    def read_with(opens):
        return lambda *a: {**reads, ("orders", "open"): opens}[a]

    with pytest.raises(ValueError, match="stop_never_lowered: stop may never move down: 99 -> 85"):
        validate_mutation("order", body, read=read_with([GOOD_TRAIL]), now=NOW, portfolio=held)
    with pytest.raises(ValueError, match=match):
        validate_mutation("order", body, read=read_with([row]), now=NOW, portfolio=held)
    with pytest.raises((TypeError, ValueError), match=match):
        plan_protection([GOOD_ROW], [row], NOW)


@pytest.mark.parametrize(
    "row",
    [
        changed(GOOD_TRAIL, hwm=DROP, stop_price="99"),
        changed(GOOD_TRAIL, hwm=DROP, stop_price="50"),
        # The spec review: an hwm stated below the market, consistent with
        # its own stop_price. A live sell trail's hwm is at least the price.
        changed(GOOD_TRAIL, hwm="55", stop_price="49.5"),
    ],
)
def test_a_trailing_stop_is_never_read_below_the_trail_from_the_price(row):
    """The broker may send a trailing stop not yet activated without an hwm,
    and an hwm can only be checked against its own stop_price. The floor is
    never below the trail from the current price: a stated 50 cannot let 85
    in where the real stop is at least 90."""
    from risk_engine.protection import check_order_row, trailing_level

    assert check_order_row(row) is row
    assert trailing_level(row, Decimal(100)) == max(Decimal(row["stop_price"]), Decimal(90))
    assert trailing_level(GOOD_TRAIL, Decimal(100)) == Decimal(99)  # hwm 110 above 100
    from scripts.validate_mutation import validate_mutation

    body = json.dumps(
        {
            "symbol": "AAPL",
            "side": "sell",
            "type": "stop",
            "time_in_force": "gtc",
            "qty": "180",
            "stop_price": "85",
        }
    )
    reads = {
        ("asset", "AAPL"): {
            "symbol": "AAPL",
            "class": "us_equity",
            "status": "active",
            "tradable": True,
        },
        ("orders", "closed", "2026-12-08T14:45:00Z"): [],
    }
    held = book(Position("AAPL", 180, 18000))
    for opens, closed in (([row], []), ([], [changed(row, status="canceled")])):
        snapshot = {**reads, ("orders", "open"): opens}
        snapshot[("orders", "closed", "2026-12-08T14:45:00Z")] = closed
        with pytest.raises(ValueError, match="stop_never_lowered"):
            validate_mutation(
                "order", body, read=lambda *a, s=snapshot: s[a], now=NOW, portfolio=held
            )


def test_a_consistent_buy_side_trailing_stop_is_read():
    """The broker's buy-side trail sits above its low-water mark."""
    from risk_engine.protection import check_order_row, trailing_level

    buy_trail = changed(GOOD_TRAIL, side="buy", stop_price="121", hwm="110")
    assert check_order_row(buy_trail) is buy_trail
    # A real row (2026-08-11): the OTO leg the broker downgraded to a fixed
    # stop still echoes the trail it dropped. It stands at its stop_price.
    downgraded = changed(GOOD_TRAIL, type="stop", hwm=None, stop_price="12.58")
    assert check_order_row(downgraded) is downgraded
    assert trailing_level(downgraded, Decimal(100)) == Decimal("12.58")
    # The broker's cent rounding is allowed, and nothing more.
    for level in ("98.99", "99.01"):
        assert check_order_row(changed(GOOD_TRAIL, stop_price=level))
    assert check_order_row(changed(GOOD_TRAIL, stop_price=DROP, hwm=DROP)) is not None


def test_a_trailing_stop_given_in_dollars_is_checked_in_dollars():
    from risk_engine.protection import check_order_row

    dollars = changed(GOOD_TRAIL, trail_percent=DROP, trail_price="11")
    assert check_order_row(dollars) is dollars
    with pytest.raises(ValueError, match="less the trail"):
        check_order_row(changed(dollars, stop_price="50"))


# --- The production gate: inconsistent broker state exits 4 ------------------


def broker_reads(account: dict, positions: list):
    def adapter(command, *args):
        return {"account": account, "positions": positions}[command]

    return adapter


@pytest.mark.parametrize(
    ("account", "rows", "match"),
    [
        (GOOD_ACCOUNT, [changed(GOOD_ROW, market_value="-18000")], "market_value must be positive"),
        (
            changed(
                GOOD_ACCOUNT, cash="118000", long_market_value="0", short_market_value="-18000"
            ),
            [changed(GOOD_ROW, side="short", qty="-180", market_value="-18000")],
            "side must be 'long'",
        ),
        (  # the third blind pass: a short whose qty and value say long
            changed(GOOD_ACCOUNT, cash="100400", long_market_value="0", short_market_value="-400"),
            [changed(GOOD_ROW, side="short", qty="4", market_value="400")],
            "side must be 'long'",
        ),
        (  # ... and the same with the row's side flipped too
            changed(
                GOOD_ACCOUNT, cash="100400", long_market_value="400", short_market_value="-400"
            ),
            [changed(GOOD_ROW, qty="4", market_value="400")],
            "short_market_value",
        ),
        (  # a row missing from the positions read: the account's total disagrees
            changed(GOOD_ACCOUNT, cash="81100", long_market_value="18900"),
            [GOOD_ROW],
            "long_market_value 18900 then 18900 is not the positions listed (18000)",
        ),
        (changed(GOOD_ACCOUNT, cash=DROP), [GOOD_ROW], "'cash'"),
        (changed(GOOD_ACCOUNT, long_market_value=DROP), [GOOD_ROW], "'long_market_value'"),
        (changed(GOOD_ACCOUNT, short_market_value=DROP), [GOOD_ROW], "'short_market_value'"),
        (changed(GOOD_ACCOUNT, equity="1000000"), [GOOD_ROW], "is not cash 82000 plus positions"),
        (GOOD_ACCOUNT, [changed(GOOD_ROW, market_value="17900")], "is not 180 shares at 100"),
        (GOOD_ACCOUNT, [changed(GOOD_ROW, symbol="AAPL\u200b")], "not an equity ticker"),
        (GOOD_ACCOUNT, [changed(GOOD_ROW, current_price=DROP)], "'current_price'"),
        (GOOD_ACCOUNT, [changed(GOOD_ROW, side=DROP)], "'side'"),
        (
            changed(GOOD_ACCOUNT, cash="-5000", long_market_value="105000"),
            [changed(GOOD_ROW, qty="1050", market_value="105000")],
            "cash must not be negative",
        ),
    ],
)
def test_the_gate_exits_4_on_inconsistent_broker_state(monkeypatch, capsys, account, rows, match):
    from scripts import validate_order as vo

    monkeypatch.setattr(vo, "adapter", broker_reads(account, rows))
    with pytest.raises(SystemExit) as exited:
        vo.read_portfolio(NOW, 0, reservations=(), adds_risk=True)
    assert exited.value.code == vo.EXIT_NO_STATE
    assert match in capsys.readouterr().err


def test_a_small_position_left_out_of_the_read_is_refused(monkeypatch, capsys):
    """The spec review: five $10,000 rows listed, a sixth worth $450 left out,
    long_market_value 50450. Inside a 1% slack it freed the sixth slot."""
    from scripts import validate_order as vo

    rows = [
        changed(GOOD_ROW, symbol=s, qty="100", market_value="10000")
        for s in ("AAA", "BBB", "CCC", "DDD", "EEE")
    ]
    account = changed(GOOD_ACCOUNT, cash="49550", long_market_value="50450")
    monkeypatch.setattr(vo, "adapter", broker_reads(account, rows))
    with pytest.raises(SystemExit) as exited:
        vo.read_portfolio(NOW, 0, reservations=(), adds_risk=True)
    assert exited.value.code == vo.EXIT_NO_STATE
    assert "is not the positions listed (50000)" in capsys.readouterr().err


def test_a_price_move_between_the_reads_is_not_a_missing_row(monkeypatch):
    """The rows are read between two account reads; a move between them
    widens the band by the move, not by a percentage of the book."""
    from scripts import validate_order as vo

    reads = iter(
        [
            changed(GOOD_ACCOUNT, long_market_value="17950"),
            [GOOD_ROW],
            changed(GOOD_ACCOUNT, long_market_value="18050"),
        ]
    )
    monkeypatch.setattr(vo, "adapter", lambda *a: next(reads))
    state = vo.read_portfolio(NOW, 0, reservations=(), adds_risk=True)
    assert state.deployed_value == 18000


# Prices tick between the account and position reads in market hours: the
# rows sum to 18045 while both account reads say 18000.
WHIPSAW_ACCOUNT = changed(GOOD_ACCOUNT, cash="82000", long_market_value="18000")
WHIPSAW_ROW = changed(GOOD_ROW, current_price="100.25", market_value="18045")


def whipsaw_reads(monkeypatch):
    from scripts import validate_order as vo

    broker = {"account": WHIPSAW_ACCOUNT, "positions": [WHIPSAW_ROW]}
    monkeypatch.setattr(vo, "adapter", lambda command, *a: broker.get(command, []))
    snapshot = {
        ("asset", "AAPL"): {
            "symbol": "AAPL",
            "class": "us_equity",
            "status": "active",
            "tradable": True,
        },
        ("orders", "open"): [GOOD_TRAIL],
        ("orders", "closed", "2026-12-08T14:45:00Z"): [],
        ("quote", "AAPL"): {"quote": {"ap": "100.25", "t": "2026-12-08T14:59:59Z"}},
    }
    return lambda *a: snapshot[a]


def test_a_whipsaw_between_reads_refuses_a_buy(monkeypatch, capsys):
    """Only a buy reconciles the rows with the account: a hidden row would
    free a slot or shrink its sizing, and refusing it costs nothing."""
    from scripts.validate_mutation import validate_mutation

    buy_body = {
        "symbol": "AAPL",
        "qty": "10",
        "side": "buy",
        "type": "market",
        "time_in_force": "gtc",
        "order_class": "oto",
        "stop_loss": {"stop_price": "90"},
    }
    with pytest.raises(SystemExit) as exited:
        validate_mutation(
            "order",
            json.dumps(buy_body),
            read=whipsaw_reads(monkeypatch),
            now=NOW,
            reservations=(),
        )
    assert exited.value.code == 4
    assert "is not the positions listed (18045)" in capsys.readouterr().err


def test_a_whipsaw_between_reads_never_blocks_a_close_or_a_stop_renewal(monkeypatch):
    """A false refusal of a close or a stop renewal would block protection
    exactly when it matters, so neither reconciles the rows (the other
    consistency checks still run)."""
    from scripts import validate_order as vo
    from scripts.validate_mutation import validate_mutation

    read = whipsaw_reads(monkeypatch)
    validate_mutation("close", "AAPL", read=read, now=NOW)
    renewal = {
        "symbol": "AAPL",
        "qty": "180",
        "side": "sell",
        "type": "stop",
        "time_in_force": "gtc",
        "stop_price": "99",
    }
    validate_mutation("order", json.dumps(renewal), read=read, now=NOW)
    state = vo.read_portfolio(NOW, 0, reservations=(), adds_risk=False)
    assert state.deployed_value == Decimal("18045")


def test_a_short_is_refused_on_every_path(monkeypatch, capsys):
    from scripts import validate_order as vo

    short = changed(GOOD_ACCOUNT, short_market_value="-400")
    monkeypatch.setattr(vo, "adapter", broker_reads(short, [GOOD_ROW]))
    for adds_risk in (True, False):
        with pytest.raises(SystemExit):
            vo.read_portfolio(NOW, 0, reservations=(), adds_risk=adds_risk)
        assert "short_market_value -400" in capsys.readouterr().err


def test_the_gate_reads_a_consistent_broker_state(monkeypatch):
    from scripts import validate_order as vo

    monkeypatch.setattr(vo, "adapter", broker_reads(GOOD_ACCOUNT, [GOOD_ROW]))
    state = vo.read_portfolio(NOW, 0, reservations=(), adds_risk=True)
    assert not validate_order(top_up(), state).approved
    assert validate_order(top_up(qty=10), state).approved


# --- The sweep: every field, every inconsistent value ------------------------

BASE_RESERVATION = dict(intent_id="en-1", symbol="MSFT", qty=Decimal("1"), price=Decimal("100"))
# Two books the engine refuses, each for one reason: the 21% top-up (rule 3b)
# and a new name that takes deployment to 86.1% (rule 2).
BASELINES = {
    "position_pct": dict(
        proposal={},
        position=dict(
            symbol="AAPL",
            qty=Decimal("180"),
            market_value=Decimal("18000"),
            current_price=Decimal("100"),
        ),
        account=dict(equity=Decimal("100000"), cash=Decimal("82000"), is_paper=True),
        refused_by=Rule.MAX_POSITION_PCT,
        approved_with={"qty": 10},
    ),
    "deployment": dict(
        proposal={"symbol": "NVDA", "qty": Decimal("160")},
        position=dict(
            symbol="AAPL",
            qty=Decimal("700"),
            market_value=Decimal("70000"),
            current_price=Decimal("100"),
        ),
        account=dict(equity=Decimal("100000"), cash=Decimal("30000"), is_paper=True),
        refused_by=Rule.MAX_DEPLOYMENT_PCT,
        approved_with={"symbol": "NVDA", "qty": 140},
    ),
}


def inconsistent(value: Decimal) -> list[Decimal]:
    """Values of the right type that contradict a positive quantity."""
    return [-value, Decimal(0), Decimal("-0.01"), value * 1000, value / 1000]


def judge(proposal: dict, position: dict, account: dict, reservation: dict):
    """The verdict, or None when the input is refused before a verdict."""
    try:
        state = PortfolioState(
            **account,
            positions=(Position(**position),),
            reservations=(Reservation(**reservation),),
        )
        return validate_order(top_up(**proposal), state)
    except (TypeError, ValueError):
        return None


def cases(base: dict) -> list[tuple[str, str, object]]:
    position, account = base["position"], base["account"]
    return (
        [("position", "qty", v) for v in inconsistent(position["qty"])]
        + [("position", "market_value", v) for v in inconsistent(position["market_value"])]
        + [("position", "current_price", v) for v in inconsistent(position["current_price"])]
        + [("account", "equity", v) for v in inconsistent(account["equity"])]
        + [("account", "cash", v) for v in inconsistent(account["cash"])]
        + [("account", "trades_this_week", v) for v in [-1]]
        + [("account", "is_paper", v) for v in [False]]
        + [
            ("account", "cooldown_symbols", v)
            for v in [frozenset({"AAPL\u200b"}), frozenset({"BRK-B"})]
        ]
        + [("reservation", "qty", v) for v in [Decimal(-1), Decimal(0), Decimal("0.5")]]
        + [("reservation", "price", v) for v in [Decimal(-100), Decimal(0)]]
        + [("reservation", "symbol", v) for v in ["AAPL\u200b", "MSFT\u200b", "msft-a"]]
        + [("proposal", "qty", v) for v in [Decimal(-30), Decimal(0), Decimal("0.5")]]
        + [("proposal", "price", v) for v in [Decimal(-100), Decimal(0), Decimal("0.01")]]
        + [
            ("proposal", "stop_price", v)
            for v in [Decimal(-90), Decimal(0), Decimal(100), Decimal(200)]
        ]
        + [
            ("proposal", "trail_percent", v)
            for v in [Decimal(-10), Decimal(0), Decimal(100), Decimal(1000), Decimal("0.5")]
        ]
        + [("proposal", "sector", v) for v in ["Information  Technology"]]
        + [("position", "symbol", v) for v in ["AAPL\u200b", "\u0410APL", "AAPL260116C00150000"]]
        + [("position", "sector", v) for v in ["information technology", "Tech"]]
    )


SWEEP = [(name, *case) for name, base in BASELINES.items() for case in cases(base)]


def parts_for(name: str) -> dict:
    base = BASELINES[name]
    return {
        "proposal": dict(base["proposal"]),
        "position": dict(base["position"]),
        "account": dict(base["account"]),
        "reservation": dict(BASE_RESERVATION),
    }


@pytest.mark.parametrize(("baseline", "part", "name", "value"), SWEEP)
def test_no_single_inconsistent_field_turns_the_refusal_into_an_approval(
    baseline, part, name, value
):
    """The graders' approach: a refused book stays refused when one field is
    changed to a value that contradicts it, or is stopped before a verdict."""
    parts = parts_for(baseline)
    verdict = judge(**parts)
    assert verdict is not None and not verdict.approved
    assert {v.rule for v in verdict.violations} == {BASELINES[baseline]["refused_by"]}
    parts[part][name] = value
    if name == "trail_percent":
        parts["proposal"]["stop_price"] = None  # one protection type
    verdict = judge(**parts)
    assert verdict is None or not verdict.approved, (baseline, part, name, value, verdict)


@pytest.mark.parametrize("baseline", sorted(BASELINES))
def test_the_sweep_has_a_reachable_approval(baseline):
    """Guard: the sweep is not vacuous. A smaller buy on each book is approved."""
    parts = parts_for(baseline)
    parts["proposal"] = dict(BASELINES[baseline]["approved_with"])
    verdict = judge(**parts)
    assert verdict is not None and verdict.approved, verdict
