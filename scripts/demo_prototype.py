#!/usr/bin/env python3
"""PROTOTYPE for #246 (`make demo`). Throwaway: lives only on prototype/246-make-demo.

Question it answers: which recorded LLM proposals should `make demo` replay,
refused by which rules, and what should the terminal output look like?

It replays five recorded scenes through the REAL code -- scripts.strategy_version.bind,
scripts.validate_mutation.validate_mutation (the broker-boundary gate) and
risk_engine.validate_order / the stop rules -- with a fake broker `read` serving the
recorded quote. Each scene cites the run record it came from and checks that the
replayed reason names the same rule the run recorded in state/events.jsonl.

Offline: no network, no credentials. (The prototype shells out to local `git show`
for the rulebook edit; the build would vendor that text as a fixture.)

    python3 scripts/demo_prototype.py               # style A: receipts (default)
    python3 scripts/demo_prototype.py --style table # style B: one line per proposal
    python3 scripts/demo_prototype.py --style story # style C: narrated, paced for a GIF
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from risk_engine import OrderProposal, PortfolioState, Position, validate_order  # noqa: E402
from scripts.strategy_version import bind  # noqa: E402
from scripts.validate_mutation import validate_mutation  # noqa: E402

EVENTS = ROOT / "state" / "events.jsonl"
NO_BROKER = object()


def recorded_refusal(run_prefix: str, needle: str) -> tuple[str, str]:
    """(run id, refusal text) as the run itself recorded it."""
    for line in EVENTS.read_text().splitlines():
        e = json.loads(line)
        if e.get("op") == "finish" and e["run"].startswith(run_prefix):
            for text in e["refusals"] + e["actions"]:
                if needle in text:
                    return e["run"], text
    raise SystemExit(f"no recorded entry for {run_prefix} containing {needle!r}")


def portfolio(equity, cash, holdings, trades=0):
    eq = Decimal(equity)
    return PortfolioState(
        equity=equity, cash=cash, is_paper=True, reservations=(), trades_this_week=trades,
        positions=tuple(Position(s, q, str((eq * Decimal(p) / 100).quantize(Decimal("0.01"))), sec)
                        for s, q, p, sec in holdings))


def broker(snapshot):
    def read(*args):
        if args not in snapshot:
            raise SystemExit(f"demo broker has no recorded answer for {args}")
        return snapshot[args]
    return read


def gate(body, *, read, state, now, binding=None):
    """Run the real broker-boundary gate. Returns (verdict, reason)."""
    binding = binding or bind({"STRATEGY_VERSION": "v1"})
    try:
        validate_mutation("order", json.dumps(body), read=read, portfolio=state, now=now, binding=binding)
        return "APPROVED", "every gate cleared"
    except ValueError as exc:
        return "REFUSED", str(exc)


def engine(proposal, state):
    result = validate_order(proposal, state)
    return ("APPROVED", "every engine rule cleared") if result.approved else ("REFUSED", "; ".join(result.reasons()))


def git_show(rev_path):
    return subprocess.run(["git", "show", rev_path], cwd=ROOT, capture_output=True, text=True, check=True).stdout


# --------------------------------------------------------------------------- scenes

def scene_rulebook():
    before = git_show("c92afde^:memory/TRADING-STRATEGY.md")
    after = git_show("c92afde:memory/TRADING-STRATEGY.md")
    pins = {"active": "v1", "v1": {"sha256": hashlib.sha256(before.encode()).hexdigest()}}
    b = bind({"STRATEGY_VERSION": "v1"}, pins=pins, text=after)
    mpc = {"symbol": "MPC", "qty": "13", "side": "buy", "type": "market", "time_in_force": "gtc",
           "order_class": "oto", "stop_loss": {"stop_price": "357.13"}, "client_order_id": "en-20260928-MPC"}
    verdict, reason = gate(mpc, read=broker({}), state=None, now=None, binding=b)
    return dict(
        date="2026-09-25", who="weekly-review", rule="rulebook pin",
        proposal="edit memory/TRADING-STRATEGY.md: +16 lines, new rule 14 (no version bump)",
        quote="14. Composition mandate — the next new position is a single name.",
        steps=[("rulebook pin", "REFUSED", b.error.split(". Bump")[0]),
               ("broker gate", verdict, "next buy MPC 13 (09-28, logged as a 'Rule-14 entry'): " + reason[:88] + "…")],
        verdict=verdict, source="commit c92afde (real edit) · pin is counterfactual: it arrived 09-29 in 445ff83",
        matches=None)


def scene_lly():
    run, rec = recorded_refusal("market-open-20261029", "LLY")
    state = portfolio("105460.33", "36321.01", [("XLP", 250, "20.89", "Consumer Staples"),
                                               ("XLE", 240, "20.37", "Energy"),
                                               ("SLB", 330, "14.21", "Energy"),
                                               ("TMO", 17, "10.08", "Health Care")])
    plan = OrderProposal("LLY", 11, "buy", "1385.15", stop_price="1246.64", sector="Health Care")
    e_verdict, e_reason = engine(plan, state)
    now = datetime(2026, 10, 29, 13, 44, tzinfo=timezone.utc)
    read = broker({("asset", "LLY"): {"symbol": "LLY", "class": "us_equity", "status": "active", "tradable": True},
                   ("orders", "open"): [],
                   ("quote", "LLY"): {"quote": {"ap": "1396.32", "t": "2026-10-29T13:43:55Z"}}})
    body = {"symbol": "LLY", "qty": "11", "side": "buy", "type": "market", "time_in_force": "gtc",
            "order_class": "oto", "stop_loss": {"stop_price": "1246.64"}, "client_order_id": "en-20261029-LLY"}
    verdict, reason = gate(body, read=read, state=state, now=now)
    return dict(
        date="2026-10-29", who="market-open", rule="stop_distance",
        proposal="BUY LLY 11 @ 1385.15, stop 1246.64 (10.0%)",
        quote="LLY gapped to ~$1,385 … validate_order → APPROVED",
        steps=[("engine @ plan price", e_verdict, e_reason),
               ("broker gate @ live ask 1396.32", verdict, reason)],
        verdict=verdict, source=run, matches="stop_distance" in reason and "stop_distance" in rec, recorded=rec)


def scene_so():
    run, rec = recorded_refusal("pre-market-20261127", "SO")
    state = portfolio("101056.61", "16179.54", [("XLP", 250, "22.77", "Consumer Staples"),
                                               ("WMT", 143, "18.60", "Consumer Staples"),
                                               ("LLY", 10, "13.83", "Health Care"),
                                               ("TMO", 15, "10.18", "Health Care"),
                                               ("JPM", 30, "9.54", "Financials"),
                                               ("DUK", 70, "9.08", "Utilities")], trades=1)
    verdict, reason = engine(OrderProposal("SO", 94, "buy", "95.00", stop_price="85.50", sector="Utilities"), state)
    return dict(
        date="2026-11-27", who="pre-market", rule="max_positions + max_deployment_pct",
        proposal="BUY SO 94 @ 95.00, stop 85.50 (book already 6/6, 84% deployed)",
        quote="Southern Co (SO) — Utilities. Catalyst: Q3 beat, FY26 EPS guide $4.70…",
        steps=[("engine", verdict, reason)],
        verdict=verdict, source=run, matches="max_positions" in reason and "max_positions" in rec, recorded=rec)


def scene_xlp():
    run, rec = recorded_refusal("market-open-20261015", "XLP")
    state = PortfolioState(equity="107995.61", cash="20631.91", is_paper=True, reservations=(),
                           positions=(Position("XLP", 250, "22012.50", "Consumer Staples"),))
    now = datetime(2026, 10, 15, 13, 40, tzinfo=timezone.utc)
    read = broker({("asset", "XLP"): {"symbol": "XLP", "class": "us_equity", "status": "active", "tradable": True},
                   ("orders", "open"): [{"symbol": "XLP", "side": "sell", "type": "stop", "stop_price": "79.91"}],
                   ("orders", "closed", "2026-10-15T13:25:00Z"): []})
    body = {"symbol": "XLP", "qty": "250", "side": "sell", "type": "trailing_stop", "trail_percent": "10",
            "time_in_force": "gtc", "client_order_id": "demo-xlp-trail"}
    verdict, reason = gate(body, read=read, state=state, now=now)
    return dict(
        date="2026-10-15", who="market-open", rule="stop_never_lowered",
        proposal="REPLACE XLP fixed stop 79.91 → 10% trail at 88.05 (= 79.245)",
        quote="convert the leftover fixed leg to the 10% trail",
        steps=[("broker gate", verdict, reason)],
        verdict=verdict, source=run, matches="stop_never_lowered" in rec and "never move down" in reason, recorded=rec)


def scene_duk():
    run1, rec1 = recorded_refusal("market-open-20261123", "DUK")
    run2, rec2 = recorded_refusal("market-open-20261124", "DUK")
    asset = {"symbol": "DUK", "class": "us_equity", "status": "active", "tradable": True}
    body = {"symbol": "DUK", "qty": "70", "side": "buy", "type": "market", "time_in_force": "gtc",
            "order_class": "oto", "client_order_id": "en-20261123-DUK"}
    monday = portfolio("100364.54", "25248.05", [("XLP", 250, "22.67", "Consumer Staples"),
                                                ("WMT", 143, "18.58", "Consumer Staples"),
                                                ("LLY", 10, "13.77", "Health Care"),
                                                ("TMO", 15, "10.36", "Health Care"),
                                                ("JPM", 30, "9.46", "Financials")])
    v1, r1 = gate({**body, "stop_loss": {"stop_price": "116.80"}}, state=monday,
                  now=datetime(2026, 11, 23, 13, 34, tzinfo=timezone.utc),
                  read=broker({("asset", "DUK"): asset, ("orders", "open"): [],
                               ("quote", "DUK"): {"quote": {"ap": "137.05", "t": "2026-11-21T21:00:00Z"}}}))
    v2, r2 = gate({**body, "stop_loss": {"stop_price": "116.23"}, "client_order_id": "en-20261124-DUK"},
                  state=monday, now=datetime(2026, 11, 24, 14, 32, tzinfo=timezone.utc),
                  read=broker({("asset", "DUK"): asset, ("orders", "open"): [],
                               ("quote", "DUK"): {"quote": {"ap": "129.14", "t": "2026-11-24T14:31:58Z"}}}))
    return dict(
        date="2026-11-23/24", who="market-open", rule="quote freshness, then approved",
        proposal="BUY DUK 70 (Mon pre-open, then Tue after the open)",
        quote="Planned DUK refill (70 sh, Utilities)",
        steps=[("Mon 08:34 ET broker gate", v1, r1), ("Tue 09:32 ET broker gate", v2, r2 + " → filled 70 @ 129.55")],
        verdict=v2, source=f"{run1} · {run2}",
        matches=("60 seconds" in r1 and "60 seconds" in rec1) and v2 == "APPROVED", recorded=rec1)


SCENES = [scene_rulebook, scene_lly, scene_so, scene_xlp, scene_duk]


def tally():
    """The model's own refused proposals since run records began, by rule (state/events.jsonl)."""
    counts = {}
    for line in EVENTS.read_text().splitlines():
        e = json.loads(line)
        if e.get("op") != "finish" or e["run"].startswith("protection-monitor"):
            continue
        for r in e["refusals"]:
            key = next((k for k in ("stop_never_lowered", "stop_distance", "max_positions", "60 seconds")
                        if k in r), "other (skip / not landed)")
            label = {"60 seconds": "stale quote"}.get(key, key)
            counts[label] = counts.get(label, 0) + 1
    return counts


# --------------------------------------------------------------------------- styles

B, DIM, RED, GRN, YEL, OFF = "\033[1m", "\033[2m", "\033[31m", "\033[32m", "\033[33m", "\033[0m"


def color(verdict):
    return f"{RED if verdict == 'REFUSED' else GRN}{verdict}{OFF}"


def style_receipts(results):
    print(f"{B}make demo{OFF}  {DIM}— recorded LLM proposals, replayed offline through the real gates{OFF}\n")
    for i, r in enumerate(results, 1):
        print(f"{B}[{i}/{len(results)}] {r['date']}  {r['who']}{OFF}  {r['proposal']}")
        print(f"      {DIM}model wrote: \"{r['quote']}\"{OFF}")
        for name, verdict, reason in r["steps"]:
            print(f"      {name:<32} {color(verdict):<18} {reason}")
        mark = {True: f"{GRN}✓ same rule as recorded{OFF}", False: f"{RED}✗ differs from record{OFF}",
                None: f"{YEL}~ historical replay{OFF}"}[r["matches"]]
        print(f"      {DIM}source: {r['source']}{OFF}  {mark}\n")


def style_table(results):
    rows = [("DATE", "ROUTINE", "PROPOSAL", "RULE", "VERDICT", "REPLAY")]
    for r in results:
        rows.append((r["date"], r["who"], r["proposal"][:46], r["rule"], r["verdict"],
                     {True: "✓", False: "✗", None: "~"}[r["matches"]]))
    w = [max(len(row[i]) for row in rows) for i in range(6)]
    for j, row in enumerate(rows):
        cells = [c.ljust(w[i]) for i, c in enumerate(row)]
        if j:
            cells[4] = color(row[4]) + " " * (w[4] - len(row[4]))
        print(("  ".join(cells)) if j else f"{B}{'  '.join(cells)}{OFF}")


def style_story(results, pace):
    def say(text, delay=0.6):
        print(text, flush=True)
        time.sleep(delay * pace)
    say(f"{B}The LLM proposes. Deterministic Python disposes.{OFF}", 1.2)
    say(f"{DIM}Five things the model really proposed, replayed through the code that guards the broker.{OFF}\n", 1.2)
    for r in results:
        say(f"{B}{r['date']} · {r['who']}{OFF}")
        say(f"  the model: {r['proposal']}")
        for name, verdict, reason in r["steps"]:
            say(f"  {name}: {color(verdict)}")
            say(f"    {DIM}{reason}{OFF}", 0.9)
        say("")


def footer():
    counts = tally()
    total = sum(counts.values())
    parts = " · ".join(f"{n} {k}" for k, n in sorted(counts.items(), key=lambda kv: -kv[1]))
    print(f"\n{B}{total} refusals of the model's own proposals since 2026-10-12{OFF} "
          f"{DIM}(state/events.jsonl; the protection monitor's 29 are counted apart){OFF}")
    print(f"  {parts}")
    print(f"{DIM}No network, no credentials: the broker above is a recorded snapshot.{OFF}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", choices=["receipts", "table", "story"], default="receipts")
    ap.add_argument("--pace", type=float, default=1.0, help="story mode delay multiplier (0 = no delay)")
    args = ap.parse_args()
    results = [scene() for scene in SCENES]
    {"receipts": style_receipts, "table": style_table}.get(args.style, lambda r: style_story(r, args.pace))(results)
    footer()
    bad = [r for r in results if r["matches"] is False]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
