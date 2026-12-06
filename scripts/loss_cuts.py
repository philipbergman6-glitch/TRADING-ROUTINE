#!/usr/bin/env python3
"""Rule 5 cut list: which held positions are at or below -7%?

Rule 5 ("cut losers at -7% manually") is Script class (#249, ADR 0015): the
threshold is computed here from broker positions, not read by the model from
`unrealized_plpc`. Midday STEP 3 runs it and must act on every listed symbol:
validate_order.py then close_position.py, or log the engine refusal verbatim.

This script never sells. "Manually" in the rulebook means the routine executes
the exit, not a resting order, so a scheduled check stays structurally late: a
gap between middays can pass -7% unseen (STRATEGY-SPEC section 2.3).

    python3 scripts/loss_cuts.py        # live positions via scripts/alpaca.sh

Prints one JSON object:
    threshold, positions_checked,
    cuts: [{symbol, qty, unrealized_plpc, current_price}]  (broker strings,
          unchanged; current_price is P for the validate_order sell)

Exit codes (branch on these, never on reading the JSON):
    0  no held position is at or below -7%
    5  cuts due: midday MUST validate and close each listed symbol
    2  usage error (argparse)
    4  broker state unavailable or malformed: no cut list is printed
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.validate_order import adapter  # noqa: E402

CUT_AT_PLPC = Decimal("-0.07")  # rule 5: "Cut losers at -7%"; at the line is a cut
EXIT_OK = 0
EXIT_NO_STATE = 4
EXIT_CUTS_DUE = 5


class MalformedPositions(ValueError):
    """The broker answered, but not with positions this rule can be judged on."""


def cut_list(positions: object) -> list[dict]:
    """Every long position whose unrealized_plpc is at or below the threshold."""
    if not isinstance(positions, list):
        raise MalformedPositions(f"expected a list of positions, got {type(positions).__name__}")
    cuts = []
    for p in positions:
        if not isinstance(p, dict):
            raise MalformedPositions(f"position is not an object: {p!r}")
        symbol = p.get("symbol")
        if not isinstance(symbol, str) or not symbol:
            raise MalformedPositions(f"position has no symbol: {p!r}")
        if p.get("side") != "long":
            raise MalformedPositions(f"{symbol}: side {p.get('side')!r}; v1 holds long stock only")
        qty = _number(p, "qty")
        if qty <= 0:
            raise MalformedPositions(f"{symbol}: qty {p['qty']!r} is not a held quantity")
        _number(p, "current_price")
        if _number(p, "unrealized_plpc") <= CUT_AT_PLPC:
            cuts.append(
                {field: p[field] for field in ("symbol", "qty", "unrealized_plpc", "current_price")}
            )
    return cuts


def _number(position: dict, field: str) -> Decimal:
    """A broker numeric string as a finite Decimal, or MalformedPositions."""
    raw = position.get(field)
    symbol = position.get("symbol")
    if not isinstance(raw, str):
        raise MalformedPositions(f"{symbol}: {field} missing or not a string: {raw!r}")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise MalformedPositions(f"{symbol}: {field} {raw!r} is not a number") from None
    if not value.is_finite():
        raise MalformedPositions(f"{symbol}: {field} {raw!r} is not finite")
    return value


def main(argv: list[str] | None = None, *, read=adapter) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    try:
        positions = read("positions")
    except SystemExit as exc:  # adapter exits 4 on any broker failure
        print(f"LOSS CUTS UNAVAILABLE: broker read failed (exit {exc.code})", file=sys.stderr)
        return EXIT_NO_STATE
    try:
        cuts = cut_list(positions)
    except MalformedPositions as exc:
        print(f"LOSS CUTS UNAVAILABLE: {exc}", file=sys.stderr)
        return EXIT_NO_STATE
    print(
        json.dumps(
            {
                "threshold": str(CUT_AT_PLPC),
                "positions_checked": len(positions),
                "cuts": cuts,
            }
        )
    )
    return EXIT_CUTS_DUE if cuts else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
