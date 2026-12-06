"""T1: order-mutating alpaca paths must hit validate_order; read paths stay open.

Hard gate: scripts/alpaca.sh refuses mutating subcommands unless
ALPACA_RISK_OK=1. Routines must call validate_order.py before setting that
flag. Stop-change / trail ladder wiring is covered by T2 (#32 / test_t2_midday_trail_validators).
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
ALPACA = REPO / "scripts" / "alpaca.sh"

# Subcommands that change broker state.
MUTATING = ("order", "close", "close-all", "cancel", "cancel-all")
READ_ONLY = ("account", "positions", "orders")

# Live unattended routines that place/modify orders (T1 scope).
LIVE_MUTATING_WORKFLOWS = (
    REPO / "routines" / "market-open.md",
    REPO / "routines" / "midday.md",
    REPO / ".claude" / "commands" / "market-open.md",
    REPO / ".claude" / "commands" / "midday.md",
    REPO / ".claude" / "commands" / "trade.md",
)


def _run_alpaca(
    *args: str, env_extra: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    # Paper endpoint + dummy keys so the paper/credential guards pass and we
    # reach the mutation gate (or curl). Never touch a real account.
    env["ALPACA_ENDPOINT"] = "https://paper-api.alpaca.markets/v2"
    env["ALPACA_API_KEY"] = "test-key-not-real"
    env["ALPACA_SECRET_KEY"] = "test-secret-not-real"
    # Drop any inherited approval so tests control it explicitly.
    env.pop("ALPACA_RISK_OK", None)
    # Default: exercise unset ALPACA_HTTP_STATUS_FILE (legacy curl -fsS path).
    # Opt in via env_extra when testing the status-capture branch.
    env.pop("ALPACA_HTTP_STATUS_FILE", None)
    if env_extra:
        env.update(env_extra)
    with tempfile.TemporaryDirectory() as directory:
        fake = Path(directory) / "curl"
        fake.write_text("#!/bin/sh\nprintf '%s\\n' '{}'\n")
        fake.chmod(0o700)
        env["PATH"] = directory + os.pathsep + env["PATH"]
        return subprocess.run(
            ["bash", str(ALPACA), *args],
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )


@pytest.mark.parametrize(
    "cmd,argv",
    [
        ("order", ["order", "{}"]),
        ("close", ["close", "AAPL"]),
        ("close-all", ["close-all"]),
        ("cancel", ["cancel", "ord-1"]),
        ("cancel-all", ["cancel-all"]),
    ],
)
def test_mutating_cmd_refuses_without_risk_ok(cmd: str, argv: list[str]) -> None:
    """Mutating paths hard-fail before any broker write when ungated."""
    result = _run_alpaca(*argv)
    assert result.returncode == 5, (
        f"{cmd} without ALPACA_RISK_OK should exit 5, got {result.returncode}\n"
        f"stderr={result.stderr!r}"
    )
    assert "ALPACA_RISK_OK" in result.stderr
    # Must not have attempted a real HTTP mutation (curl would mention http / api).
    assert "paper-api.alpaca.markets" not in result.stdout


@pytest.mark.parametrize(
    "cmd,argv",
    [
        ("order", ["order", "{}"]),
        ("close", ["close", "AAPL"]),
    ],
)
def test_flagged_mutation_still_requires_valid_payload_and_state(cmd: str, argv: list[str]) -> None:
    """The flag clears caller-intent checks but never approves invalid mutations."""
    result = _run_alpaca(*argv, env_extra={"ALPACA_RISK_OK": "1"})
    assert result.returncode != 5, (
        f"{cmd} with ALPACA_RISK_OK=1 must not hit the risk gate\nstderr={result.stderr!r}"
    )
    assert result.returncode in (2, 3, 4), result.stderr
    # Exit 139 = SIGSEGV/stack overflow from _curl recursion — must not greenwash.
    assert result.returncode != 139, (
        f"{cmd} with ALPACA_RISK_OK=1 must not stack-overflow (_curl recursion); "
        f"got {result.returncode}\nstderr={result.stderr!r}"
    )
    # Exit 5 is reserved for the risk gate; any other failure is curl/API.


@pytest.mark.parametrize("cmd", READ_ONLY)
def test_read_only_cmds_do_not_require_risk_ok(cmd: str) -> None:
    """daily-summary / account reads must keep working without ALPACA_RISK_OK."""
    argv = [cmd] if cmd != "orders" else ["orders", "open"]
    result = _run_alpaca(*argv)
    assert result.returncode != 5, (
        f"read-only {cmd} must not require ALPACA_RISK_OK\nstderr={result.stderr!r}"
    )
    assert result.returncode != 139, (
        f"read-only {cmd} must not stack-overflow when ALPACA_HTTP_STATUS_FILE "
        f"is unset; got {result.returncode}\nstderr={result.stderr!r}"
    )


def test_unset_http_status_file_does_not_exit_139() -> None:
    """Unset ALPACA_HTTP_STATUS_FILE must use curl -fsS, never recurse _curl.

    Regression for ship-blocker: empty status-file branch called `_curl "$@"`
    and overflowed (exit 139). T1 only asserted != 5 and greenwashed it.
    """
    result = _run_alpaca("account")  # helper pops ALPACA_HTTP_STATUS_FILE
    assert result.returncode != 139, (
        f"unset ALPACA_HTTP_STATUS_FILE must not exit 139 (stack overflow); "
        f"got {result.returncode}\nstderr={result.stderr!r}"
    )
    assert result.returncode != 5, (
        f"read-only account must not hit risk gate; got {result.returncode}"
    )
    # Succeed or fail cleanly via curl — never a fatal signal (>= 128).
    assert result.returncode < 128, (
        f"unset path should succeed or fail cleanly via curl, not signal; "
        f"got {result.returncode}\nstderr={result.stderr!r}"
    )


_RAW_MUTATION = re.compile(r"alpaca\.sh\s+(order|close|close-all|cancel|cancel-all)\b")
# Sanctioned scripts that mutate through alpaca.sh internally (they set
# ALPACA_RISK_OK themselves and the wrapper still revalidates the exact body).
_SCRIPTED_MUTATION = re.compile(r"(submit_entry|close_position|replace_stop)\.py\s+--")


def _mutating_line_indexes(text: str) -> list[int]:
    """0-based line indexes that invoke a mutating alpaca.sh subcommand or script."""
    return [
        i
        for i, line in enumerate(text.splitlines())
        if _RAW_MUTATION.search(line) or _SCRIPTED_MUTATION.search(line)
    ]


@pytest.mark.parametrize("path", LIVE_MUTATING_WORKFLOWS, ids=lambda p: p.name)
def test_workflow_requires_validate_order_before_mutations(path: Path) -> None:
    """Every mutating alpaca line must carry ALPACA_RISK_OK and follow a validate."""
    text = path.read_text()
    lines = text.splitlines()
    mutating_idxs = _mutating_line_indexes(text)
    assert mutating_idxs, f"{path.name}: expected at least one mutating alpaca.sh call"
    for i in mutating_idxs:
        line = lines[i]
        if _RAW_MUTATION.search(line):
            assert "ALPACA_RISK_OK" in line, (
                f"{path.relative_to(REPO)}: mutating line must set ALPACA_RISK_OK "
                f"on the invocation itself:\n{line}"
            )
        preceding = "\n".join(lines[:i])
        assert "validate_order.py" in preceding, (
            f"{path.relative_to(REPO)}: validate_order.py must appear before "
            f"this mutating line:\n{line}"
        )


def test_market_open_checklist_defers_sizing_to_engine() -> None:
    """STEP 3 must not hand-check engine-owned rules; cash + 85% via validate_order."""
    text = (REPO / "routines" / "market-open.md").read_text()
    # Engine owns these — prose must not be the sole authority (stale list risk).
    assert "validate_order.py" in text
    assert "85%" in text or "deployment" in text.lower() or "MAX_DEPLOYMENT" in text
    assert "cash" in text.lower() or "SUFFICIENT_CASH" in text
    # Phantom PDT hand-check removed from the authoritative checklist.
    assert "daytrade_count" not in text
    # Catalyst remains (UNMECHANISED).
    assert "catalyst" in text.lower() or "RESEARCH-LOG" in text


def test_midday_still_gates_through_validate_order() -> None:
    """T1 scope: closes / replacement orders still hit validate_order.

    Trail/stop-change wiring lives in T2 (`tests/test_t2_midday_trail_validators.py`).
    """
    for path in (
        REPO / "routines" / "midday.md",
        REPO / ".claude" / "commands" / "midday.md",
    ):
        text = path.read_text()
        assert "validate_order.py" in text
