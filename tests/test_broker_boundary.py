"""End-to-end wrapper tests: real validation, fake HTTP transport, no secrets."""

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests.store_support import make_origin, writer_store

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def broker(tmp_path):
    for name in ("scripts", "risk_engine", "ledger"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in (
        "docs/rulebook-pins.json",
        "memory/TRADING-STRATEGY.md",
    ):  # version binding (ADR 0011)
        (tmp_path / name).parent.mkdir(exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    (tmp_path / "state").mkdir()  # the gate reads the trading halt here (#280)
    (tmp_path / "state" / "events.jsonl").write_text("")
    (tmp_path / "scripts" / "_env.sh").write_text(":\n")
    (tmp_path / "scripts" / "accounts.json").write_text(
        '{"production": {"account_number": "PATEST000001", "id": null}, "drill": {"account_number": null, "id": null}}'
    )
    curl = tmp_path / "curl"
    curl.write_text(
        f"#!{sys.executable}\n"
        + """
import json, os, sys
from datetime import datetime, timezone
from pathlib import Path
a = sys.argv[1:]
url = a[-1]
if os.environ.get("FAKE_TRANSPORT_FAILURE"):
    print("000", end="")
    sys.exit(7)
if "-X" in a:
    assert a[a.index("-X") + 1] == "POST"
    body = a[a.index("-d") + 1]
    with open(os.environ["POSTS"], "a") as f:
        f.write(body + "\\n")
    data = {"id": "paper-order", "status": "accepted"}
elif url.endswith("/account"):
    data = {"account_number": "PATEST000001", "equity": "100000", "cash": "100000",
            "long_market_value": "0", "short_market_value": "0"}
elif "/orders?status=closed" in url and os.environ.get("FAKE_CLOSED_ORDERS"):
    data = json.loads(os.environ["FAKE_CLOSED_ORDERS"])
elif url.endswith("/positions") or "/orders?" in url:
    data = []
elif "/assets/" in url:
    data = {"symbol": "AAPL", "class": "us_equity", "status": "active", "tradable": True}
elif "/quotes/latest" in url:
    data = {"quote": {"ap": 100.0, "t": datetime.now(timezone.utc).isoformat()}}
else:
    raise AssertionError("unexpected read " + url)
out = json.dumps(data)
if "-o" in a:
    Path(a[a.index("-o") + 1]).write_text(out)
    print(os.environ.get("FAKE_HTTP_STATUS", "200"), end="")
else:
    print(out)
"""
    )
    curl.chmod(0o700)
    env = {
        "PATH": f"{tmp_path}:{Path(sys.executable).parent}:/usr/bin:/bin",
        "ALPACA_API_KEY": "offline",
        "ALPACA_SECRET_KEY": "offline",
        "ALPACA_RISK_OK": "1",
        "POSTS": str(tmp_path / "posts"),
        "ALPACA_HTTP_STATUS_FILE": str(tmp_path / "status"),
        "STRATEGY_VERSION": os.environ["STRATEGY_VERSION"],
        # An empty, reachable state store: no reservations (ADR 0010).
        "TRADING_STATE_REPO": str(
            writer_store(tmp_path, make_origin(tmp_path), "store-clone").repo
        ),
    }

    def run(command, body="", **extra):
        return subprocess.run(
            ["/bin/bash", str(tmp_path / "scripts/alpaca.sh"), command, body],
            env={**env, **extra},
            text=True,
            capture_output=True,
            timeout=10,
        )

    return run, tmp_path


def payload(qty="100"):
    return json.dumps(
        {
            "symbol": "AAPL",
            "qty": qty,
            "side": "buy",
            "type": "market",
            "order_class": "oto",
            "time_in_force": "gtc",
            "stop_loss": {"stop_price": "90"},
        }
    )


def test_validated_body_is_the_body_posted(broker):
    run, path = broker
    body = payload()
    result = run("order", body)
    assert result.returncode == 0, result.stderr
    assert (path / "posts").read_text().splitlines() == [body]
    assert json.loads(result.stdout)["id"] == "paper-order"
    assert (path / "status").read_text() == "200"


def test_changed_quantity_never_reaches_post(broker):
    run, path = broker
    result = run("order", payload("201"))
    assert result.returncode == 3, result.stderr
    assert "max_position_pct" in result.stderr
    assert not (path / "posts").exists()
    assert (path / "status").read_text() == "000"


def week_of_buys(*, third_side="buy", **third):
    """Three filled buys this week, as the broker sends them; `third` rewrites the last."""
    filled = datetime.now(timezone.utc).isoformat()
    rows = [
        {
            "id": f"b{i}",
            "symbol": "AAPL",
            "side": "buy",
            "type": "market",
            "status": "filled",
            "qty": "1",
            "filled_qty": "1",
            "filled_avg_price": "100",
            "submitted_at": filled,
            "filled_at": filled,
        }
        for i in (1, 2, 3)
    ]
    rows[2].update(side=third_side, **third)
    return json.dumps(rows)


def test_a_fourth_buy_in_a_week_never_reaches_post(broker):
    run, path = broker
    result = run("order", payload("1"), FAKE_CLOSED_ORDERS=week_of_buys())
    assert result.returncode == 3, result.stderr
    assert "max_trades_per_week" in result.stderr
    assert not (path / "posts").exists()


@pytest.mark.parametrize("side", [None, ""])
def test_a_sideless_closed_order_never_turns_a_refusal_into_a_post(broker, side):
    # Before #292 the sideless row was skipped: the count fell to 2 and this buy was sent.
    run, path = broker
    result = run("order", payload("1"), FAKE_CLOSED_ORDERS=week_of_buys(third_side=side))
    assert result.returncode == 4, result.stderr
    assert "no buy/sell side" in result.stderr
    assert not (path / "posts").exists()


def test_a_buy_marked_filled_with_nothing_filled_never_turns_a_refusal_into_a_post(broker):
    # The graders' row (RE6 at b1e5d47): skipped, it lowered the count to 2 and
    # this fourth buy was POSTed.
    run, path = broker
    rewritten = week_of_buys(filled_qty="0", filled_at=None)
    result = run("order", payload("1"), FAKE_CLOSED_ORDERS=rewritten)
    assert result.returncode == 4, result.stderr
    assert "status 'filled' with filled_qty 0 of 1" in result.stderr
    assert not (path / "posts").exists()


def test_naked_buy_never_reaches_post(broker):
    run, path = broker
    result = run(
        "order",
        json.dumps(
            {"symbol": "AAPL", "qty": "1", "side": "buy", "type": "market", "time_in_force": "gtc"}
        ),
    )
    assert result.returncode == 3
    assert "OTO" in result.stderr
    assert not (path / "posts").exists()
    assert (path / "status").read_text() == "000"


def test_transport_error_survives_status_capture(broker):
    run, path = broker
    result = run("account", FAKE_TRANSPORT_FAILURE="1")
    assert result.returncode == 7
    assert (path / "status").read_text() == "000"


@pytest.mark.parametrize("status", ["302", "422", "500", "000"])
def test_non_success_status_fails(broker, status):
    run, _ = broker
    assert run("account", FAKE_HTTP_STATUS=status).returncode == 22
