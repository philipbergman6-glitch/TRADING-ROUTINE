"""Refusal inputs (#255, ADR 0012 section "Refusal inputs"): the exact inputs a
gate judged when it refused, so a refusal replays offline unchanged.

A run's `refusals[]` is free text the routine writes. This records, beside it,
what the gate saw: the proposal body, every broker read with its answer (the
quote and its timestamp among them), the portfolio it judged, the gate's clock,
and the rules named in the refusal. Golden-replay cases (`make demo`, the CI
replay) are built from these records without rebuilding inputs from logs.

`replay(record)` runs the same gate on nothing but the record, offline.

Two halves, both I/O shells around the pure engine:

* the gates (`validate_mutation.checked_mutation`, `validate_order.py`) call
  `record_refusal` when they refuse. It appends one JSON line to a file in the
  checkout's git directory, tagged with the run `run_record.py start`
  remembered there. No network, no store push, and it never raises: a
  recording failure prints a warning and the refusal stands as it was.
* `run_record.py finish` calls `take_pending` and carries the run's records on
  its finish line as `refusal_inputs`; readers validate them with
  `validate_record`, which hard-fails like every run-record check.

No run started in the checkout (a manual `/trade`, a test) means nothing is
recorded. Records hold broker payloads and account figures, never credentials.

One record (schema 1), every key always present:

    run                 run id the record belongs to
    at                  wall-clock UTC time of the refusal (ISO 8601)
    gate                "validate_mutation" | "validate_order"
    command             "order" | "close" | "cancel" (validate_mutation), null (validate_order)
    body                the order body / argument as the gate got it;
                        validate_order: its CLI proposal {symbol, qty, side, price, stop_price,
                        trail_percent, sector}
    quote               {"ap", "t"} the gate read for a buy, else null
    reads               [{"args": [...], "result": ...}] every broker read through the gate's
                        `read` adapter, in order ([] for validate_order, whose price is the
                        caller's and whose account reads are the portfolio); null when
                        the record would exceed MAX_RECORD_BYTES with them
    portfolio           {"equity", "cash", "is_paper", "positions": [{symbol, qty, market_value,
                        sector, current_price}], "reservations": [{intent_id, symbol, qty, price, sector}],
                        "trades_this_week", "cooldown_symbols"}, or null if refused before it was read
    now                 the gate's clock (ISO 8601), or null when the refused path read none
                        (close, cancel, market sell, or a refusal before the quote)
    composition_waiver  the waiver the gate judged with (given, or read from the store), or null
    sector              the sector a buy was judged under (memory/SECTORS.json then), or null
    strategy_version    the engine parameter set's name (StrategyParams.name), or null
    rules               engine rule names in the refusal (risk_engine.Rule values); [] when a
                        boundary check (stale quote, shape) refused before the engine
    reason              the refusal text, as the gate printed it
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import fields as dataclass_fields
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path

from risk_engine import OrderProposal, PortfolioState, Position, Rule, params_for, validate_order
from risk_engine.models import Reservation

SCHEMA = 1
PENDING = "trading-routine-refusals.jsonl"
CURRENT_RUN = (
    "trading-routine-run.json"  # run_record.CURRENT_RUN (no import: run_record imports this)
)
GATES = frozenset({"validate_mutation", "validate_order"})
COMMANDS = frozenset({"order", "close", "cancel"})
KEYS = (
    "schema",
    "run",
    "at",
    "gate",
    "command",
    "body",
    "quote",
    "reads",
    "portfolio",
    "now",
    "composition_waiver",
    "sector",
    "strategy_version",
    "rules",
    "reason",
)
MAX_REASON = 2000
MAX_RECORD_BYTES = 64 * 1024
RUN_ID = re.compile(r"[a-z-]+-\d{8}T\d{6}Z-[0-9a-f]{6}")
_RULES = frozenset(r.value for r in Rule)

# The checkout whose git directory holds the current run: the one these
# scripts run from, as for run_record.py. Tests set it to a
# temporary checkout, or None so that nothing is recorded (tests/conftest.py).
REPO: Path | None = Path(__file__).resolve().parent.parent


class MalformedRefusalInputs(ValueError):
    """A refusal-inputs record that cannot be a true record."""


# --- building a record (pure) ----------------------------------------------------


def rules_in(reason: str) -> list[str]:
    """Engine rule names a refusal text names: each `<rule>: detail` part."""
    named = []
    for part in reason.split("; "):
        head = part.split(":", 1)[0].strip()
        if head in _RULES and head not in named:
            named.append(head)
    return named


def _plain(value):
    """JSON-safe copy: Decimal → str, tuples → lists, sets → sorted lists."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted(_plain(v) for v in value)
    if isinstance(value, Enum):
        return value.value
    return value


def portfolio_record(state: PortfolioState | None) -> dict | None:
    if state is None:
        return None
    return _plain(
        {
            "equity": state.equity,
            "cash": state.cash,
            "is_paper": state.is_paper,
            "positions": [
                {f.name: getattr(p, f.name) for f in dataclass_fields(p)} for p in state.positions
            ],
            "reservations": [
                {f.name: getattr(r, f.name) for f in dataclass_fields(r)}
                for r in state.reservations
            ],
            "trades_this_week": state.trades_this_week,
            "cooldown_symbols": state.cooldown_symbols,
        }
    )


def build(
    *,
    run: str,
    gate: str,
    command: str | None,
    body,
    reason: str,
    reads=None,
    portfolio=None,
    now: datetime | None = None,
    composition_waiver: str | None = None,
    sector: str | None = None,
    strategy_version: str | None = None,
    at: datetime | None = None,
) -> dict:
    """One record, validated. `reads` is [(args tuple, result)]."""
    reads = [{"args": list(args), "result": _plain(result)} for args, result in (reads or [])]
    quote = None
    for read in reads:
        if read["args"][:1] == ["quote"] and isinstance(read["result"], dict):
            q = read["result"].get("quote")
            quote = {"ap": q.get("ap"), "t": q.get("t")} if isinstance(q, dict) else None
    record = {
        "schema": SCHEMA,
        "run": run,
        "at": (at or datetime.now(timezone.utc)).isoformat(),
        "gate": gate,
        "command": command,
        "body": _plain(body),
        "quote": _plain(quote),
        "reads": reads,
        "portfolio": portfolio_record(portfolio),
        "now": now.isoformat() if now else None,
        "composition_waiver": composition_waiver,
        "sector": sector,
        "strategy_version": strategy_version,
        "rules": rules_in(reason),
        "reason": reason[:MAX_REASON],
    }
    if len(json.dumps(record)) > MAX_RECORD_BYTES:
        record["reads"] = None
    return validate_record(record)


def validate_record(record: object) -> dict:
    """Return the record if every field is right, else raise MalformedRefusalInputs."""

    def bad(msg):
        raise MalformedRefusalInputs(f"refusal inputs: {msg}")

    if not isinstance(record, dict):
        bad(f"must be an object, got {type(record).__name__}")
    if set(record) != set(KEYS):
        bad(
            f"fields missing {sorted(set(KEYS) - set(record))}, unexpected {sorted(set(record) - set(KEYS))}"
        )
    if record["schema"] != SCHEMA:
        bad(f"unknown schema {record['schema']!r}")
    if not isinstance(record["run"], str) or not RUN_ID.fullmatch(record["run"]):
        bad(f"invalid run {record['run']!r}")
    for key in ("at", "now"):
        value = record[key]
        if value is None and key == "now":
            continue
        try:
            if datetime.fromisoformat(value).tzinfo is None:
                bad(f"{key!r} has no timezone")
        except (TypeError, ValueError):
            bad(f"invalid {key!r}: {value!r}")
    if record["gate"] not in GATES:
        bad(f"unknown gate {record['gate']!r}")
    if (record["gate"] == "validate_mutation") != (record["command"] in COMMANDS):
        bad(f"command {record['command']!r} is wrong for gate {record['gate']}")
    if record["quote"] is not None and (
        not isinstance(record["quote"], dict) or set(record["quote"]) != {"ap", "t"}
    ):
        bad(f"quote must be {{ap, t}} or null, got {record['quote']!r}")
    reads = record["reads"]
    if reads is not None and not (
        isinstance(reads, list)
        and all(
            isinstance(r, dict)
            and set(r) == {"args", "result"}
            and isinstance(r["args"], list)
            and all(isinstance(a, str) for a in r["args"])
            for r in reads
        )
    ):
        bad("reads must be a list of {args: [str], result} or null")
    if record["portfolio"] is not None:
        try:
            portfolio_from_record(record["portfolio"])
        except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
            bad(f"portfolio does not rebuild: {exc}")
    for key in ("composition_waiver", "sector", "strategy_version"):
        if record[key] is not None and not (isinstance(record[key], str) and record[key].strip()):
            bad(f"{key!r} must be a non-empty string or null")
    if not isinstance(record["rules"], list) or not all(r in _RULES for r in record["rules"]):
        bad(f"rules must be engine rule names, got {record['rules']!r}")
    reason = record["reason"]
    if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON:
        bad(f"reason must be non-empty text of at most {MAX_REASON} chars")
    if len(json.dumps(record)) > MAX_RECORD_BYTES:
        bad(f"record exceeds {MAX_RECORD_BYTES} bytes")
    return record


# --- replaying a record (pure) ---------------------------------------------------


def portfolio_from_record(data: dict) -> PortfolioState:
    return PortfolioState(
        equity=data["equity"],
        cash=data["cash"],
        is_paper=data["is_paper"],
        reservations=tuple(
            Reservation(r["intent_id"], r["symbol"], r["qty"], r["price"], r.get("sector"))
            for r in data["reservations"]
        ),
        positions=tuple(
            Position(
                p["symbol"], p["qty"], p["market_value"], p.get("sector"), p.get("current_price")
            )
            for p in data["positions"]
        ),
        trades_this_week=data["trades_this_week"],
        cooldown_symbols=frozenset(data["cooldown_symbols"]),
    )


def reader_from_record(reads: list[dict]):
    """A broker `read(*args)` that answers only what the gate read, as it read it."""
    answers = {tuple(r["args"]): r["result"] for r in reads}

    def read(*args):
        if args not in answers:
            raise ValueError(f"recorded refusal holds no broker answer for {args}")
        return json.loads(json.dumps(answers[args]))  # a fresh copy per read

    return read


def replay(record: dict) -> str | None:
    """Run the recorded gate again on the record alone: offline, no clock, no
    store. Returns the refusal text, or None if the gate now approves. Raises
    ValueError for a record that cannot be replayed (reads omitted, unknown
    version)."""
    validate_record(record)
    params = params_for(record["strategy_version"]) if record["strategy_version"] else None
    portfolio = portfolio_from_record(record["portfolio"]) if record["portfolio"] else None
    if record["gate"] == "validate_order":
        body = {k: v for k, v in record["body"].items() if v is not None}
        result = validate_order(
            OrderProposal(**body),
            portfolio,
            *([params] if params else []),
            composition_waiver=record["composition_waiver"],
        )
        return None if result.approved else "; ".join(result.reasons())
    if record["reads"] is None:
        raise ValueError(
            "record omitted its broker reads (over the size cap); it cannot be replayed"
        )
    from scripts.validate_mutation import as_refusal, validate_mutation  # noqa: PLC0415 (imports this module)

    argument = json.dumps(record["body"]) if record["command"] == "order" else record["body"]
    sector = record["sector"]
    try:
        validate_mutation(
            record["command"],
            argument,
            read=reader_from_record(record["reads"]),
            portfolio=portfolio,
            params=params,
            now=datetime.fromisoformat(record["now"]) if record["now"] else None,
            reservations=(),  # judged with the recorded portfolio: no store read
            # A refused protective-stop cancel had no recorded intent naming it (#284);
            # the record does not carry the store, so one refused because the store
            # was unreachable replays as that same missing intent.
            recorded_cancels=frozenset() if record["command"] == "cancel" else None,
            composition_waiver=record["composition_waiver"],
            sectors={record["body"].get("symbol"): sector}
            if sector and isinstance(record["body"], dict)
            else {},
        )
    except Exception as exc:  # noqa: BLE001 — the gate's own fail-closed conversion
        refusal = as_refusal(exc)
        return str(refusal) or type(refusal).__name__
    return None


# --- the pending file (I/O; never raises from record_refusal) -------------------


def _git_dir(repo: Path) -> Path:
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--absolute-git-dir"],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired as exc:
        raise OSError(f"git rev-parse timed out: {exc}") from None
    if done.returncode != 0:
        raise OSError(f"not a git checkout: {done.stderr.strip()}")
    return Path(done.stdout.strip())


def record_refusal(**fields) -> bool:
    """Append a record for the checkout's current run. True when written. Any
    failure warns on stderr and returns False: the gate's refusal is unchanged."""
    if REPO is None:
        return False
    try:
        git_dir = _git_dir(REPO)
        try:
            run = json.loads((git_dir / CURRENT_RUN).read_text(encoding="utf-8"))["run"]
        except FileNotFoundError:
            return False
        line = json.dumps(build(run=run, **fields), sort_keys=True)
        with open(git_dir / PENDING, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        return True
    except Exception as exc:  # noqa: BLE001 — recording must never change a verdict
        print(f"REFUSAL INPUTS NOT RECORDED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return False


def take_pending(repo: Path, run: str) -> list[dict]:
    """The valid records of `run`, in order. Lines that are unreadable or
    malformed, or belong to another run, are skipped with a warning."""
    try:
        path = _git_dir(repo) / PENDING
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    except OSError as exc:
        print(f"REFUSAL INPUTS UNREADABLE: {exc}", file=sys.stderr)
        return []
    records, skipped = [], 0
    for line in lines:
        try:
            record = validate_record(json.loads(line))
        except Exception:  # noqa: BLE001 — any unreadable line is skipped, never fatal to the finish
            skipped += 1
            continue
        if record["run"] == run:
            records.append(record)
        else:
            skipped += 1
    if skipped:
        print(
            f"REFUSAL INPUTS: skipped {skipped} pending line(s) not valid for {run}",
            file=sys.stderr,
        )
    return records


def clear_pending(repo: Path) -> None:
    try:
        (_git_dir(repo) / PENDING).unlink(missing_ok=True)
    except OSError as exc:
        print(f"REFUSAL INPUTS NOT CLEARED: {exc}", file=sys.stderr)
