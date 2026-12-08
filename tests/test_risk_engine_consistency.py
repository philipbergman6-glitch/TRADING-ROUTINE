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

import os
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


# --- Other engine inputs -----------------------------------------------------


def test_a_gain_below_minus_100_percent_is_refused():
    with pytest.raises(ValueError, match="below -100%"):
        required_trail_percent("-100.01")
    assert required_trail_percent("-100") == 10


def test_the_monitor_refuses_a_short_position():
    """A short would read as a gain to protect with a tighter trail."""
    short = {"symbol": "AAPL", "qty": "-10", "avg_entry_price": "100", "current_price": "120"}
    with pytest.raises(ValueError, match="qty must be positive"):
        plan_protection([short], [], datetime(2026, 12, 8, 15, tzinfo=timezone.utc))


# --- The production gate: inconsistent broker state exits 4 ------------------


def broker_reads(account: dict, positions: list):
    def adapter(command, *args):
        return {"account": account, "positions": positions}[command]

    return adapter


@pytest.mark.parametrize(
    ("account", "positions"),
    [
        (  # the graders' row: long shares, negative market value
            {"equity": "100000", "cash": "82000"},
            [{"symbol": "AAPL", "qty": "180", "market_value": "-18000"}],
        ),
        (  # a short position
            {"equity": "100000", "cash": "118000"},
            [{"symbol": "AAPL", "qty": "-180", "market_value": "-18000"}],
        ),
        (  # no cash figure (it used to fall back to 0)
            {"equity": "100000"},
            [{"symbol": "AAPL", "qty": "180", "market_value": "18000"}],
        ),
        (  # equity is not cash plus positions
            {"equity": "1000000", "cash": "82000"},
            [{"symbol": "AAPL", "qty": "180", "market_value": "18000"}],
        ),
        (  # a margin debit
            {"equity": "100000", "cash": "-5000"},
            [{"symbol": "AAPL", "qty": "1050", "market_value": "105000"}],
        ),
    ],
)
def test_the_gate_exits_4_on_inconsistent_broker_state(monkeypatch, account, positions):
    from scripts import validate_order as vo

    monkeypatch.setattr(vo, "adapter", broker_reads(account, positions))
    with pytest.raises(SystemExit) as exited:
        vo.read_portfolio(datetime(2026, 12, 8, 15, tzinfo=timezone.utc), 0, reservations=())
    assert exited.value.code == vo.EXIT_NO_STATE


def test_the_gate_reads_a_consistent_broker_state(monkeypatch):
    from scripts import validate_order as vo

    monkeypatch.setattr(
        vo,
        "adapter",
        broker_reads(
            {"equity": "100000", "cash": "82000"},
            [{"symbol": "AAPL", "qty": "180", "market_value": "18000"}],
        ),
    )
    state = vo.read_portfolio(datetime(2026, 12, 8, 15, tzinfo=timezone.utc), 0, reservations=())
    assert not validate_order(top_up(), state).approved


# --- The sweep: every field, every inconsistent value ------------------------

BASE_BOOK = dict(
    equity=Decimal("100000"),
    cash=Decimal("82000"),
    is_paper=True,
    trades_this_week=0,
)
BASE_POSITION = dict(symbol="AAPL", qty=Decimal("180"), market_value=Decimal("18000"))
BASE_RESERVATION = dict(intent_id="en-1", symbol="MSFT", qty=Decimal("1"), price=Decimal("100"))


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


CASES = (
    [("position", "qty", v) for v in inconsistent(BASE_POSITION["qty"])]
    + [("position", "market_value", v) for v in inconsistent(BASE_POSITION["market_value"])]
    + [("account", "equity", v) for v in inconsistent(BASE_BOOK["equity"])]
    + [("account", "cash", v) for v in inconsistent(BASE_BOOK["cash"])]
    + [("reservation", "qty", v) for v in [Decimal(-1), Decimal(0), Decimal("0.5")]]
    + [("reservation", "price", v) for v in [Decimal(-100), Decimal(0)]]
    + [("proposal", "qty", v) for v in [Decimal(-30), Decimal(0), Decimal("0.5")]]
    + [("proposal", "price", v) for v in [Decimal(-100), Decimal(0), Decimal("0.01")]]
    + [
        ("proposal", "stop_price", v)
        for v in [Decimal(-90), Decimal(0), Decimal(100), Decimal(200)]
    ]
    + [("account", "trades_this_week", v) for v in [-1]]
)


@pytest.mark.parametrize(("part", "name", "value"), CASES)
def test_no_single_inconsistent_field_turns_the_refusal_into_an_approval(part, name, value):
    """The graders' approach: the 21% top-up is refused; one inconsistent field
    must leave it refused or stop it before a verdict."""
    parts = {
        "proposal": {},
        "position": dict(BASE_POSITION),
        "account": dict(BASE_BOOK),
        "reservation": dict(BASE_RESERVATION),
    }
    parts["account"]["cash"] = BASE_BOOK["cash"]  # 82,000 + 18,000 = equity
    baseline = judge(**parts)
    assert baseline is not None and not baseline.approved
    parts[part][name] = value
    verdict = judge(**parts)
    assert verdict is None or not verdict.approved, (part, name, value, verdict)


def test_the_sweep_has_a_reachable_approval():
    """Guard: the sweep is not vacuous. A smaller top-up of the same book is approved."""
    state = book(Position("AAPL", 180, 18000), reservations=(Reservation(**BASE_RESERVATION),))
    assert validate_order(top_up(qty=10), state).approved
