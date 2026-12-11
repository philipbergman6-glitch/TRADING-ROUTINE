"""Rule 5 is Script (#249): the cut list is computed from broker positions, not read by the model."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import loss_cuts  # noqa: E402


def pos(symbol: str, plpc: str, qty: str = "10", side: str = "long", price: str = "800.00") -> dict:
    """The fields Alpaca's /v2/positions returns that the cut list reads (all strings)."""
    return {
        "symbol": symbol,
        "qty": qty,
        "side": side,
        "unrealized_plpc": plpc,
        "current_price": price,
    }


def run(positions, capsys) -> tuple[int, dict | None]:
    code = loss_cuts.main([], read=lambda *args: positions)
    out = capsys.readouterr().out
    return code, (json.loads(out) if out.strip() else None)


def test_no_position_at_or_below_minus_7_exits_0(capsys) -> None:
    code, report = run([pos("AMD", "0.12"), pos("XLE", "-0.0699")], capsys)
    assert code == 0
    assert report["cuts"] == []
    assert report["positions_checked"] == 2


def test_a_position_at_exactly_minus_7_is_cut_and_exits_5(capsys) -> None:
    code, report = run(
        [pos("AMD", "0.12"), pos("GS", "-0.0700000", qty="12", price="799.31")], capsys
    )
    assert code == 5
    assert report["cuts"] == [
        {"symbol": "GS", "qty": "12", "unrealized_plpc": "-0.0700000", "current_price": "799.31"}
    ]


def test_every_breached_position_is_listed(capsys) -> None:
    code, report = run([pos("GS", "-0.0973"), pos("MSFT", "-0.081"), pos("XLK", "-0.02")], capsys)
    assert code == 5
    assert [c["symbol"] for c in report["cuts"]] == ["GS", "MSFT"]


def test_an_empty_book_exits_0(capsys) -> None:
    code, report = run([], capsys)
    assert code == 0 and report["cuts"] == []


def test_broker_unavailable_exits_4(capsys) -> None:
    def down(*args):
        raise SystemExit(4)  # scripts.validate_order.adapter's failure mode

    assert loss_cuts.main([], read=down) == 4
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "positions",
    (
        {"message": "forbidden"},  # not a list
        [{"symbol": "GS", "qty": "12", "side": "long"}],  # no unrealized_plpc
        [pos("GS", "n/a")],  # unparseable plpc
        [pos("GS", "-0.08", side="short")],  # stocks long only: a short is an anomaly
        [
            {"symbol": "GS", "side": "long", "unrealized_plpc": "-0.08", "current_price": "1"}
        ],  # no qty
        [pos("GS", "-0.08", qty="abc")],  # qty not a number
        [pos("GS", "-0.08", qty="0")],  # nothing held to close
        [{**pos("GS", "-0.08"), "symbol": None}],  # no symbol to close
        [{k: v for k, v in pos("GS", "-0.08").items() if k != "current_price"}],  # no mark
    ),
    ids=(
        "not-a-list",
        "missing-plpc",
        "unparseable-plpc",
        "short",
        "missing-qty",
        "non-numeric-qty",
        "zero-qty",
        "missing-symbol",
        "missing-price",
    ),
)
def test_malformed_broker_state_exits_4_and_prints_no_cut_list(positions, capsys) -> None:
    code, report = run(positions, capsys)
    assert code == 4
    assert report is None


def test_unexpected_arguments_are_usage_errors() -> None:
    with pytest.raises(SystemExit) as exc:
        loss_cuts.main(["--threshold", "-0.05"], read=lambda *a: [])
    assert exc.value.code == 2
