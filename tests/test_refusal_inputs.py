"""Refusal inputs (#255): a refusal at either gate leaves, in the checkout's git
directory, the exact inputs the gate judged; the run's finish carries them, and
they replay offline to the same refusal. Recording never changes a verdict."""

import json
import subprocess
from datetime import datetime, timezone

import pytest

from risk_engine import PortfolioState, Position
from scripts import refusal_inputs as ri
from scripts import run_record as rr
from scripts.validate_mutation import checked_mutation

RUN = "market-open-20261013T133000Z-a1b2c3"
NOW = datetime(2026, 9, 17, 14, 0, tzinfo=timezone.utc)


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    """A git checkout where `run_record.py start` has remembered RUN."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    git_dir = tmp_path / ".git"
    (git_dir / rr.CURRENT_RUN).write_text(json.dumps({"run": RUN}))
    monkeypatch.setattr(ri, "REPO", tmp_path)
    return tmp_path


def snapshot(**quote):
    return {
        ("asset", "AAPL"): {
            "symbol": "AAPL",
            "class": "us_equity",
            "status": "active",
            "tradable": True,
        },
        ("orders", "open"): [],
        ("quote", "AAPL"): {"quote": {"ap": "100.00", "t": "2026-09-17T14:00:00Z", **quote}},
    }


def buy(**changes):
    return {
        "symbol": "AAPL",
        "qty": "100",
        "side": "buy",
        "type": "market",
        "time_in_force": "gtc",
        "order_class": "oto",
        "stop_loss": {"stop_price": "90"},
        "client_order_id": "en-20260917-AAPL",
        **changes,
    }


def book(*positions):
    return PortfolioState(
        equity="100000",
        cash=str(100000 - sum(p.market_value for p in positions)),
        is_paper=True,
        reservations=(),
        positions=positions,
        trades_this_week=1,
    )


def gate(body, snap, state, command="order", **kwargs):
    argument = json.dumps(body) if command == "order" else body
    return checked_mutation(
        command, argument, read=lambda *args: snap[args], now=NOW, portfolio=state, **kwargs
    )


def replay(record):
    """The real gate again, on nothing but the record (as stored: JSON round trip)."""
    return ri.replay(json.loads(json.dumps(record)))


def test_a_refused_buy_leaves_inputs_that_replay_to_the_same_refusal(checkout):
    from risk_engine.models import Reservation

    state = PortfolioState(
        equity="100000",
        cash="95000",
        is_paper=True,
        trades_this_week=1,
        positions=(Position("MSFT", 10, "5000", "Information Technology"),),
        reservations=(
            Reservation("en-20260917-XLK", "XLK", "20", "250.00", "Information Technology"),
        ),
    )
    with pytest.raises(ValueError, match="stop_distance") as refused:
        gate(buy(stop_loss={"stop_price": "80"}), snapshot(), state)
    (record,) = ri.take_pending(checkout, RUN)
    assert record["run"] == RUN and record["gate"] == "validate_mutation"
    assert record["body"] == buy(stop_loss={"stop_price": "80"})
    assert record["quote"] == {"ap": "100.00", "t": "2026-09-17T14:00:00Z"}
    assert record["rules"] == ["stop_distance"]
    assert record["portfolio"]["reservations"] == [
        {
            "intent_id": "en-20260917-XLK",
            "symbol": "XLK",
            "qty": "20",
            "price": "250.00",
            "sector": "Information Technology",
        }
    ]
    assert record["reason"] == str(refused.value)
    assert replay(record) == record["reason"]


def test_a_stale_quote_refusal_records_the_quote_and_its_timestamp(checkout):
    with pytest.raises(ValueError, match="60 seconds") as refused:
        gate(buy(), snapshot(t="2026-09-14T20:00:00Z"), book())
    (record,) = ri.take_pending(checkout, RUN)
    assert record["quote"] == {"ap": "100.00", "t": "2026-09-14T20:00:00Z"}
    assert record["now"] == NOW.isoformat() and record["rules"] == []
    assert replay(record) == str(refused.value)


def test_a_lowered_stop_refusal_replays_from_the_recorded_order_snapshots(checkout):
    snap = {
        ("asset", "XLP"): {
            "symbol": "XLP",
            "class": "us_equity",
            "status": "active",
            "tradable": True,
        },
        ("orders", "open"): [
            {
                "symbol": "XLP",
                "side": "sell",
                "type": "stop",
                "filled_qty": "0",
                "status": "new",
                "stop_price": "79.91",
            }
        ],
        ("orders", "closed", "2026-09-17T13:45:00Z"): [],
    }
    state = book(Position("XLP", 250, "22012.50", "Consumer Staples"))
    trail = {
        "symbol": "XLP",
        "qty": "250",
        "side": "sell",
        "type": "trailing_stop",
        "trail_percent": "10",
        "time_in_force": "gtc",
    }
    with pytest.raises(ValueError, match="never move down") as refused:
        gate(trail, snap, state)
    (record,) = ri.take_pending(checkout, RUN)
    assert record["rules"] == ["stop_never_lowered"]
    assert [r["args"] for r in record["reads"]] == [
        ["asset", "XLP"],
        ["orders", "open"],
        ["orders", "closed", "2026-09-17T13:45:00Z"],
    ]
    assert record["portfolio"]["positions"] == [
        {
            "symbol": "XLP",
            "qty": "250",
            "market_value": "22012.50",
            "sector": "Consumer Staples",
            "current_price": None,
        }
    ]
    assert replay(record) == str(refused.value)


def test_a_buy_replays_under_the_sector_it_was_judged_with_not_todays_file(checkout):
    from risk_engine import V2

    energy = book(Position("XOM", 10, "1000", "Energy"), Position("CVX", 10, "1000", "Energy"))
    body = buy(stop_loss={"stop_price": "93"})  # v2's 7% entry stop
    with pytest.raises(ValueError, match="max_sector_positions") as refused:
        gate(body, snapshot(), energy, params=V2, sectors={"AAPL": "Energy"})
    (record,) = ri.take_pending(checkout, RUN)
    assert (record["sector"], record["strategy_version"]) == ("Energy", "v2")
    assert replay(record) == str(refused.value)  # SECTORS.json files AAPL elsewhere


def test_a_close_refusal_has_no_clock_and_still_replays(checkout):
    snap = {("asset", "AAPL"): snapshot()[("asset", "AAPL")]}
    with pytest.raises(ValueError, match="no long position") as refused:
        gate("AAPL", snap, book(), command="close")
    (record,) = ri.take_pending(checkout, RUN)
    assert (record["command"], record["body"], record["now"]) == ("close", "AAPL", None)
    assert replay(record) == str(refused.value)


def test_an_approved_mutation_records_nothing(checkout):
    gate(buy(), snapshot(), book())
    assert ri.take_pending(checkout, RUN) == []


def test_without_a_started_run_nothing_is_recorded_and_the_refusal_stands(checkout):
    (checkout / ".git" / rr.CURRENT_RUN).unlink()
    with pytest.raises(ValueError, match="stop_distance"):
        gate(buy(stop_loss={"stop_price": "80"}), snapshot(), book())
    assert not (checkout / ".git" / ri.PENDING).exists()


def test_a_recording_failure_never_changes_the_refusal(checkout, capsys):
    (checkout / ".git" / ri.PENDING).mkdir()  # the pending file cannot be opened
    with pytest.raises(ValueError, match="stop_distance"):
        gate(buy(stop_loss={"stop_price": "80"}), snapshot(), book())
    assert "REFUSAL INPUTS NOT RECORDED" in capsys.readouterr().err


def test_a_recording_failure_never_turns_a_refusal_into_an_approval(checkout, monkeypatch):
    def broken(**_):
        raise RuntimeError("disk full")

    monkeypatch.setattr("scripts.validate_mutation.record_refusal", broken)
    with pytest.raises(ValueError, match="stop_distance"):
        gate(buy(stop_loss={"stop_price": "80"}), snapshot(), book())


# --- validate_order.py: the engine gate the routines call with a plan price -------


def engine_cli(monkeypatch, state, *args):
    import scripts.validate_order as vo

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(vo, "read_portfolio", lambda *_a, **_k: state)
    monkeypatch.setattr("sys.argv", ["validate_order.py", *args])
    return vo.main()


SO = (
    "--symbol",
    "SO",
    "--qty",
    "94",
    "--side",
    "buy",
    "--price",
    "95.00",
    "--stop-price",
    "85.50",
    "--sector",
    "Utilities",
)


def test_an_engine_refusal_records_the_proposal_portfolio_and_rules(checkout, monkeypatch):
    full = book(
        *(
            Position(s, 100, "14000", sec)
            for s, sec in (
                ("XLP", "Consumer Staples"),
                ("WMT", "Consumer Staples"),
                ("LLY", "Health Care"),
                ("TMO", "Health Care"),
                ("JPM", "Financials"),
                ("DUK", "Utilities"),
            )
        )
    )
    assert engine_cli(monkeypatch, full, *SO) == 3
    (record,) = ri.take_pending(checkout, RUN)
    assert (record["gate"], record["command"], record["quote"], record["reads"]) == (
        "validate_order",
        None,
        None,
        [],
    )
    assert record["body"] == {
        "symbol": "SO",
        "qty": "94",
        "side": "buy",
        "price": "95.00",
        "stop_price": "85.50",
        "trail_percent": None,
        "sector": "Utilities",
    }
    assert "max_positions" in record["rules"] and record["strategy_version"] == "v1"
    assert replay(record) == record["reason"]


def test_an_engine_approval_records_nothing(checkout, monkeypatch):
    assert engine_cli(monkeypatch, book(), *SO) == 0
    assert ri.take_pending(checkout, RUN) == []


# --- wiring: every helper that judges a mutation in-process records its refusals --


def test_coordinated_helpers_judge_through_the_recording_gate():
    import inspect

    from scripts import close_position, replace_stop, submit_entry

    assert (
        inspect.signature(replace_stop._replace_stop).parameters["check"].default
        is checked_mutation
    )
    assert (
        inspect.signature(close_position._close_position).parameters["check"].default
        is checked_mutation
    )
    assert submit_entry.default_check() is checked_mutation


def test_the_run_record_and_the_gates_agree_on_where_the_current_run_lives():
    assert rr.CURRENT_RUN == ri.CURRENT_RUN
