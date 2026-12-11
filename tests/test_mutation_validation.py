"""Exercise payload validation with complete offline broker snapshots."""

import json
from datetime import datetime, timezone

import pytest

from risk_engine import PortfolioState, Position
from scripts.validate_mutation import validate_mutation
from tests.test_risk_engine_fail_closed import Boom, broken_v1

NOW = datetime(2026, 9, 17, 14, 0, tzinfo=timezone.utc)


@pytest.fixture
def snapshot():
    return {
        ("asset", "AAPL"): {
            "symbol": "AAPL",
            "class": "us_equity",
            "status": "active",
            "tradable": True,
        },
        ("orders", "open"): [],
        ("quote", "AAPL"): {"quote": {"ap": "100.00", "t": "2026-09-17T14:00:00Z"}},
    }


def order(**changes):
    return {
        "symbol": "AAPL",
        "qty": "100",
        "side": "buy",
        "type": "market",
        "time_in_force": "gtc",
        "order_class": "oto",
        "stop_loss": {"stop_price": "90"},
        **changes,
    }


def check(body, snapshot, **state):
    validate_mutation(
        "order",
        json.dumps(body),
        read=lambda *args: snapshot[args],
        now=NOW,
        portfolio=PortfolioState(
            equity="100000",
            cash=str(100000 - sum(p.market_value for p in state.get("positions", ()))),
            is_paper=True,
            reservations=(),
            **state,
        ),
    )


def test_exact_valid_oto_is_accepted(snapshot):
    check(order(), snapshot)


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"qty": "201"}, "max_position_pct"),
        ({"order_class": "simple"}, "OTO"),
        ({"stop_loss": {"stop_price": "1"}}, "stop_distance"),
        ({"stop_loss": {"stop_price": "90", "trail_percent": "10"}}, "fixed stop_loss"),
        ({"extended_hours": True}, "unsupported order fields"),
        ({"time_in_force": "day"}, "GTC"),
    ],
)
def test_changed_payload_cannot_reuse_an_approval(snapshot, change, reason):
    check(order(), snapshot)
    with pytest.raises(ValueError, match=reason):
        check(order(**change), snapshot)


def test_broker_class_is_checked_even_for_stock_shaped_symbol(snapshot):
    snapshot[("asset", "AAPL")]["class"] = "crypto"
    with pytest.raises(ValueError, match="US equity"):
        check(order(), snapshot)


def test_pending_buy_blocks_additional_commitment(snapshot):
    snapshot[("orders", "open")] = [
        {"side": "buy", "symbol": "MSFT", "type": "market", "status": "new"}
    ]
    with pytest.raises(ValueError, match="pending buy"):
        check(order(), snapshot)


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-09-17T14:00:00.112598Z",  # #155: host clock 0.11 s behind the broker's
        "2026-09-17T14:00:05Z",  # host clock behind by exactly the allowed skew
        "2026-09-17T13:59:00Z",  # 60 s old
    ],
)
def test_fresh_quote_passes_within_the_clock_skew(snapshot, timestamp):
    snapshot[("quote", "AAPL")]["quote"]["t"] = timestamp
    check(order(), snapshot)


@pytest.mark.parametrize(
    "timestamp,reason",
    [
        ("2026-09-17T13:58:59Z", "no more than 60 seconds old"),
        ("2026-09-17T14:00:05.001Z", "ahead of the host clock"),
        ("2026-09-17T14:00:00", "quote"),
    ],
)
def test_stale_future_or_naive_quote_refuses(snapshot, timestamp, reason):
    snapshot[("quote", "AAPL")]["quote"]["t"] = timestamp
    with pytest.raises(ValueError, match=reason):
        check(order(), snapshot)


def test_actual_resting_stop_is_not_lowered(snapshot):
    snapshot[("orders", "open")] = [
        {"symbol": "AAPL", "side": "sell", "type": "stop", "status": "new", "stop_price": "117"}
    ]
    snapshot[("orders", "closed", "2026-09-17T13:45:00Z")] = []
    with pytest.raises(ValueError, match="stop_never_lowered"):
        check(
            {
                "symbol": "AAPL",
                "qty": "100",
                "side": "sell",
                "type": "trailing_stop",
                "time_in_force": "gtc",
                "trail_percent": "5",
            },
            snapshot,
            positions=(Position("AAPL", "100", "12000"),),
        )


@pytest.mark.parametrize("command", ["cancel-all", "close-all"])
def test_bulk_actions_fail_before_broker_reads(command):
    with pytest.raises(ValueError, match="bulk"):
        validate_mutation(command, "", read=lambda *args: pytest.fail("unexpected read"))


# ---- version binding (ADR 0011): an unbound runner may not trade ----------------


@pytest.mark.parametrize("env", [None, "", "V1", "v2"])
def test_unbound_runner_cannot_buy(snapshot, monkeypatch, env):
    if env is None:
        monkeypatch.delenv("STRATEGY_VERSION")
    else:
        monkeypatch.setenv("STRATEGY_VERSION", env)
    with pytest.raises(ValueError, match="version binding"):
        check(order(), snapshot)


@pytest.mark.parametrize("command,argument", [("close", "AAPL"), ("cancel", "abc-1")])
def test_unbound_runner_cannot_close_or_cancel(monkeypatch, command, argument):
    monkeypatch.delenv("STRATEGY_VERSION")
    with pytest.raises(ValueError, match="version binding"):
        validate_mutation(
            command, argument, read=lambda *a: pytest.fail("refused before broker reads")
        )


def test_unreadable_pins_refuse_every_mutation(snapshot, monkeypatch, tmp_path):
    from scripts import strategy_version

    monkeypatch.setattr(strategy_version, "PINS_FILE", tmp_path / "missing.json")
    with pytest.raises(ValueError, match="pins unreadable"):
        check(order(), snapshot)


# ---- fail closed (RE6): malformed rows and exceptions inside a check refuse -------


@pytest.mark.parametrize(
    "row",
    [
        {},
        {"symbol": "MSFT"},
        {"side": "sell"},
        {"side": "", "symbol": "MSFT"},
        {"side": "sell", "symbol": None},
        "buy",
    ],
)
def test_a_malformed_open_order_row_refuses_a_buy(snapshot, row):
    snapshot[("orders", "open")] = [row]
    with pytest.raises(ValueError, match="malformed"):
        check(order(), snapshot)


def trailing_sell(snapshot, opens=(), closed=()):
    snapshot[("orders", "open")] = list(opens)
    snapshot[("orders", "closed", "2026-09-17T13:45:00Z")] = list(closed)
    check(
        {
            "symbol": "AAPL",
            "qty": "100",
            "side": "sell",
            "type": "trailing_stop",
            "time_in_force": "gtc",
            "trail_percent": "10",
        },
        snapshot,
        positions=(Position("AAPL", "100", "12000"),),
    )


def test_a_well_formed_trailing_stop_passes(snapshot):
    trailing_sell(
        snapshot,
        opens=[
            {"symbol": "MSFT", "side": "sell", "type": "stop", "status": "new", "stop_price": "50"}
        ],
    )


@pytest.mark.parametrize("snapshot_key", ["opens", "closed"])
@pytest.mark.parametrize(
    "row",
    [
        {},
        {"symbol": "AAPL", "type": "stop", "stop_price": "117", "status": "canceled"},
        {"side": "sell", "type": "stop", "stop_price": "117", "status": "canceled"},
    ],
)
def test_a_malformed_order_row_refuses_a_stop(snapshot, snapshot_key, row):
    # A resting or just-canceled stop with no side or symbol could be the floor.
    with pytest.raises(ValueError, match="malformed"):
        trailing_sell(snapshot, **{snapshot_key: [row]})


@pytest.mark.parametrize("qty", [True, False])
def test_a_boolean_quantity_in_the_body_refuses(snapshot, qty):
    with pytest.raises(TypeError, match="bool"):
        check(order(qty=qty), snapshot)


def failing_read(snapshot, key):
    def read(*args):
        if args == key:
            raise Boom(f"read {args} failed")
        return snapshot[args]

    return read


def gate(snapshot, read=None, **kwargs):
    from scripts.validate_mutation import checked_mutation

    return checked_mutation(
        "order",
        json.dumps(order()),
        read=read or (lambda *a: snapshot[a]),
        now=NOW,
        portfolio=PortfolioState(equity="100000", cash="100000", is_paper=True, reservations=()),
        **kwargs,
    )


@pytest.mark.parametrize("key", [("asset", "AAPL"), ("orders", "open"), ("quote", "AAPL")])
def test_an_exception_inside_a_gate_read_is_a_refusal(snapshot, key):
    with pytest.raises(ValueError, match="Boom") as refused:
        gate(snapshot, read=failing_read(snapshot, key))
    assert isinstance(refused.value.__cause__, Boom)


def test_an_exception_inside_an_engine_check_is_a_refusal(snapshot):
    from risk_engine.versions import V1

    assert gate(snapshot, params=V1) is not None  # the same order is approved when the check runs
    with pytest.raises(ValueError, match="max_position_pct unreadable"):
        gate(snapshot, params=broken_v1())


def test_a_crash_on_recorded_inputs_is_recorded_and_replays_to_the_same_refusal(
    snapshot, tmp_path, monkeypatch
):
    import subprocess

    from scripts import refusal_inputs as ri

    run = "midday-20260917T140000Z-a1b2c3"
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".git" / "trading-routine-run.json").write_text(json.dumps({"run": run}))
    monkeypatch.setattr(ri, "REPO", tmp_path)
    snapshot[("quote", "AAPL")] = {"quote": "not an object"}  # the quote check calls .get on it
    with pytest.raises(ValueError, match="AttributeError inside a check") as refused:
        gate(snapshot)
    (record,) = ri.take_pending(tmp_path, run)
    assert record["reason"] == str(refused.value)
    assert ri.replay(json.loads(json.dumps(record))) == record["reason"]


def test_an_exception_inside_a_check_exits_refused_on_the_cli(snapshot, monkeypatch, capsys):
    # The CLI reads the live broker and has no read seam, so the gate itself is replaced.
    from scripts import validate_mutation as vm

    monkeypatch.setattr(
        vm, "validate_mutation", lambda *a, **k: (_ for _ in ()).throw(Boom("inside a check"))
    )
    monkeypatch.setattr(vm.sys, "argv", ["validate_mutation.py", "order", json.dumps(order())])
    assert vm.main() == 3
    assert "REFUSED mutation" in capsys.readouterr().err


def test_a_broker_read_that_exits_is_not_turned_into_a_refusal(snapshot):
    def read(*args):
        raise SystemExit(4)

    with pytest.raises(SystemExit):
        gate(snapshot, read=read)


# ---- protective-stop cancel (#284): only a recorded coordinated action may cancel -----

STOP_ID = "11111111-2222-3333-4444-555555555555"


def cancel_stop(snapshot, gate=validate_mutation, **kwargs):
    snapshot[("order-info", STOP_ID)] = {
        "id": STOP_ID,
        "symbol": "AAPL",
        "side": "sell",
        "type": "trailing_stop",
        "status": "new",
    }
    return gate(
        "cancel",
        STOP_ID,
        read=lambda *a: snapshot[a],
        now=NOW,
        portfolio=PortfolioState(
            equity="100000",
            cash="88000",
            is_paper=True,
            reservations=(),
            positions=(Position("AAPL", "100", "12000"),),
        ),
        **kwargs,
    )


def test_a_bare_cancel_of_a_held_positions_protective_stop_refuses(snapshot):
    with pytest.raises(
        ValueError, match="protective stop .* no recorded replace_stop or close intent"
    ):
        cancel_stop(snapshot, recorded_cancels=frozenset())


def test_a_protective_stop_cancel_named_by_a_recorded_intent_passes(snapshot):
    assert cancel_stop(snapshot, recorded_cancels=frozenset({STOP_ID})) is None


def test_a_protective_stop_cancel_refuses_when_the_store_is_unreachable(snapshot):
    # conftest points TRADING_STATE_REPO at a path that does not exist
    with pytest.raises(ValueError, match="state store unreachable"):
        cancel_stop(snapshot)


def test_a_pending_buy_cancel_needs_no_intent(snapshot):
    snapshot[("order-info", "buy-1")] = {
        "id": "buy-1",
        "symbol": "AAPL",
        "side": "buy",
        "type": "market",
        "status": "new",
    }
    validate_mutation(
        "cancel",
        "buy-1",
        read=lambda *a: snapshot[a],
        portfolio=PortfolioState(equity="100000", cash="100000", is_paper=True, reservations=()),
        recorded_cancels=frozenset(),
    )


def test_a_recorded_bare_cancel_refusal_replays_offline_to_the_same_refusal(
    snapshot, tmp_path, monkeypatch
):
    import subprocess

    from scripts import refusal_inputs as ri
    from scripts.validate_mutation import checked_mutation

    run = "midday-20260917T140000Z-a1b2c3"
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".git" / "trading-routine-run.json").write_text(json.dumps({"run": run}))
    monkeypatch.setattr(ri, "REPO", tmp_path)
    with pytest.raises(ValueError, match="no recorded replace_stop") as refused:
        cancel_stop(snapshot, gate=checked_mutation, recorded_cancels=frozenset())
    (record,) = ri.take_pending(tmp_path, run)
    assert ri.replay(json.loads(json.dumps(record))) == str(refused.value)


@pytest.mark.parametrize("change", [{"type": "Trailing_Stop"}, {"type": None}, {"side": "SELL"}])
def test_a_cancel_target_spelt_unlike_the_broker_refuses(snapshot, change):
    # Spelt differently, a protective stop would drop out of the stop filter and pass.
    snapshot[("order-info", "odd-1")] = {
        "id": "odd-1",
        "symbol": "AAPL",
        "side": "sell",
        "status": "new",
        "type": "trailing_stop",
        **change,
    }
    with pytest.raises(ValueError, match="malformed"):
        validate_mutation(
            "cancel",
            "odd-1",
            read=lambda *a: snapshot[a],
            portfolio=PortfolioState(
                equity="100000",
                cash="88000",
                is_paper=True,
                reservations=(),
                positions=(Position("AAPL", "100", "12000"),),
            ),
            recorded_cancels=frozenset(),
        )
