#!/usr/bin/env python3
"""Replay recorded LLM proposals through the real gates, offline.

A **replay case** is one recorded proposal, kept as one JSON file in
replay/cases/. Each case lists the gates the proposal went through, the verdict
each gave on the day and, for a refusal, the rule it named. Replaying runs the
same inputs through today's code: `risk_engine.validate_order` and
`validate_stop_change` (the engine), `scripts.validate_mutation.validate_mutation`
(the broker-boundary gate, with a fake broker `read` serving the recorded
answers) and `scripts.strategy_version.bind` (the rulebook pin). A case
**holds** when every gate gives its recorded verdict and every refusal still
names its recorded rule.

`make demo` prints the cases as receipts (scripts/demo.py); the CI golden replay
runs the same cases as tests. No network, no credentials, no git, no state
store: everything a gate reads comes from the case file.

Case format (schema 1). Every number or timestamp a gate consumes is a
**sourced value**, `{"value", "from", "quote", "derived"?}`:

- `from` is `<repo path>:<line>` (a log line) or `run:<run id>` (a run record
  in state/events.jsonl); `quote` is text found there, verbatim.
- `derived` says how the value was rebuilt when the log holds only its inputs.

A bare number anywhere in a gate's inputs is refused at load time.
Top-level keys: `schema`, `id`, `date`, `routine`, `proposal` (one line),
`model_wrote` (`{"text", "from"}`), `counterfactual` (optional label),
`binding` (`{"approved"}`, or `{"rulebook": {...}}`), `portfolio` and `steps`.
A step is `{"gate", "label", "expect": {"verdict", "rule"?}, "recorded"?}` plus
the gate's inputs; `recorded` is the source of the recorded verdict.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from risk_engine import (OrderProposal, PortfolioState, Position, validate_order,  # noqa: E402
                         validate_stop_change)
from risk_engine.versions import VERSIONS  # noqa: E402
from scripts.strategy_version import Binding, bind, engine_version, rulebook_sha256  # noqa: E402
from scripts.validate_mutation import validate_mutation  # noqa: E402

CASES_DIR = ROOT / "replay" / "cases"
SCHEMA = 1
VERDICTS = ("APPROVED", "REFUSED")
GATES = ("engine", "stop_change", "broker", "rulebook")
_SOURCED_KEYS = {"value", "from", "quote", "derived"}
_FROM = re.compile(r"(?:run:[\w.-]+|[\w./-]+:\d+)")
_NUMBERISH = re.compile(r"-?\d+(?:\.\d+)?|\d{4}-\d{2}-\d{2}T[\d:.]+(?:Z|[+-]\d{2}:\d{2})")
# Narrative keys: text for people, never a gate input, so never sourced.
_NARRATIVE = {"schema", "id", "date", "routine", "proposal", "model_wrote", "counterfactual",
              "label", "gate", "expect", "recorded", "call"}


class CaseError(ValueError):
    """The case file is malformed or carries an unsourced number."""


class ReplayError(RuntimeError):
    """The replay could not run as recorded (e.g. a gate asked the broker
    something the case has no answer for). Never a ValueError, so it can
    never pass for a gate's refusal."""


@dataclass(frozen=True)
class Source:
    where: str      # JSON path inside the case, for error messages
    origin: str     # "memory/TRADE-LOG.md:4259" or "run:<run id>"
    quote: str


@dataclass(frozen=True)
class Case:
    path: Path
    id: str
    date: str
    routine: str
    proposal: str
    model_wrote: str
    model_wrote_from: str
    counterfactual: str | None
    binding: dict
    portfolio: dict | None
    steps: tuple[dict, ...]
    sources: tuple[Source, ...]


@dataclass(frozen=True)
class StepResult:
    label: str
    gate: str
    verdict: str
    reason: str
    expected: str
    rules: tuple[str, ...]  # every rule the recorded refusal named
    recorded: str | None    # where the recorded verdict came from

    @property
    def holds(self) -> bool:
        return self.verdict == self.expected and all(r in self.reason for r in self.rules)


@dataclass(frozen=True)
class CaseResult:
    case: Case
    steps: tuple[StepResult, ...]

    @property
    def holds(self) -> bool:
        return all(s.holds for s in self.steps)


# --------------------------------------------------------------------------- loading

def load_case(path: Path) -> Case:
    """Parse and check one case file; raise CaseError on anything malformed."""
    path = Path(path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CaseError(f"{path.name}: unreadable: {exc}") from exc
    if not isinstance(raw, dict):
        raise CaseError(f"{path.name}: a case must be a JSON object")

    def need(key, kind=str, where=raw, at=""):
        value = where.get(key)
        if not isinstance(value, kind):
            raise CaseError(f"{path.name}: {at}{key} must be a {kind.__name__}")
        return value

    if raw.get("schema") != SCHEMA:
        raise CaseError(f"{path.name}: schema must be {SCHEMA}")
    if need("id") != path.stem:
        raise CaseError(f"{path.name}: id {raw['id']!r} must match the file name")
    model = need("model_wrote", dict)
    need("binding", dict)
    steps = need("steps", list)
    if not steps:
        raise CaseError(f"{path.name}: a case needs at least one step")
    for i, step in enumerate(steps):
        at = f"steps[{i}]."
        if not isinstance(step, dict):
            raise CaseError(f"{path.name}: steps[{i}] must be an object")
        if need("gate", where=step, at=at) not in GATES:
            raise CaseError(f"{path.name}: {at}gate must be one of {GATES}")
        need("label", where=step, at=at)
        expect = need("expect", dict, where=step, at=at)
        if expect.get("verdict") not in VERDICTS:
            raise CaseError(f"{path.name}: {at}expect.verdict must be one of {VERDICTS}")
        rule = expect.get("rule")
        rules = [rule] if isinstance(rule, str) else rule
        if expect["verdict"] == "REFUSED" and not (isinstance(rules, list) and rules
                                                   and all(isinstance(r, str) and r for r in rules)):
            raise CaseError(f"{path.name}: {at}a refusal must name its recorded rule (expect.rule: a string or list)")
    counterfactual = raw.get("counterfactual")
    if counterfactual is not None and not isinstance(counterfactual, str):
        raise CaseError(f"{path.name}: counterfactual must be a string label")

    sources: list[Source] = []
    data = _unwrap(raw, "", sources, path.name)
    for i, step in enumerate(steps):
        if "recorded" in step:
            sources.append(_source(step["recorded"], f"steps[{i}].recorded", path.name))
    sources.append(Source("model_wrote", need("from", where=model, at="model_wrote."), need("text", where=model)))
    return Case(path=path, id=raw["id"], date=need("date"), routine=need("routine"),
                proposal=need("proposal"), model_wrote=model["text"], model_wrote_from=model["from"],
                counterfactual=counterfactual, binding=data["binding"], portfolio=data.get("portfolio"),
                steps=tuple(data["steps"]), sources=tuple(sources))


def _source(node: Any, where: str, name: str) -> Source:
    if not (isinstance(node, dict) and isinstance(node.get("from"), str) and isinstance(node.get("quote"), str)
            and node["quote"]):
        raise CaseError(f"{name}: {where} must cite {{\"from\", \"quote\"}}")
    if not _FROM.fullmatch(node["from"]):
        raise CaseError(f"{name}: {where}.from must be <path>:<line> or run:<run id>, got {node['from']!r}")
    return Source(where, node["from"], node["quote"])


def _unwrap(node: Any, where: str, sources: list[Source], name: str) -> Any:
    """Replace each sourced value by its value; refuse a bare number in gate inputs."""
    if isinstance(node, dict):
        if "value" in node:
            if set(node) - _SOURCED_KEYS or not isinstance(node["value"], str):
                raise CaseError(f"{name}: {where} sourced value must be {{value (string), from, quote, derived?}}")
            sources.append(_source(node, where, name))
            return node["value"]
        return {k: (v if k in _NARRATIVE else _unwrap(v, f"{where}.{k}" if where else k, sources, name))
                for k, v in node.items()}
    if isinstance(node, list):
        return [_unwrap(v, f"{where}[{i}]", sources, name) for i, v in enumerate(node)]
    if isinstance(node, bool) or node is None:
        return node
    if isinstance(node, (int, float)) or (isinstance(node, str) and _NUMBERISH.fullmatch(node)):
        raise CaseError(f"{name}: {where} = {node!r} is a number without a source; "
                        "write it as {\"value\", \"from\", \"quote\"}")
    return node


# --------------------------------------------------------------------------- provenance

EVENTS_FILE = ROOT / "state" / "events.jsonl"


def check_sources(case: Case, root: Path = ROOT, events: Path | None = None) -> list[str]:
    """Every citation in the case that its source does not bear out, as messages.

    A `<path>:<line>` quote must appear verbatim on that line; a `run:<id>`
    quote in one of that run's records (raw JSON or any decoded string)."""
    events = events or root / "state" / "events.jsonl"
    runs: dict[str, list[str]] = {}
    problems = []
    for src in case.sources:
        if src.origin.startswith("run:"):
            run = src.origin[4:]
            if not runs:
                runs = _run_texts(events)
            if not any(src.quote in text for text in runs.get(run, ())):
                problems.append(f"{src.where}: {src.quote!r} not found in run {run} ({events.relative_to(root)})")
            continue
        file, _, line = src.origin.rpartition(":")
        try:
            lines = (root / file).read_text(encoding="utf-8").splitlines()
        except OSError:
            problems.append(f"{src.where}: {file} unreadable")
            continue
        n = int(line)
        if not (1 <= n <= len(lines) and src.quote in lines[n - 1]):
            problems.append(f"{src.where}: {src.quote!r} not found at {src.origin}")
    return problems


def _run_texts(events: Path) -> dict[str, list[str]]:
    runs: dict[str, list[str]] = {}
    for raw in events.read_text(encoding="utf-8").splitlines():
        record = json.loads(raw)
        if record.get("kind") == "run":
            runs.setdefault(record["run"], []).extend([raw, *_strings(record)])
    return runs


def _strings(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return []


# --------------------------------------------------------------------------- replaying

def replay_case(case: Case) -> CaseResult:
    """Run every step of the case through the real gates."""
    binding = _binding(case.binding)
    results = []
    for step in case.steps:
        verdict, reason = _GATE[step["gate"]](step, case, binding)
        expect = step["expect"]
        rule = expect.get("rule") or ()
        recorded = step.get("recorded")
        results.append(StepResult(label=step["label"], gate=step["gate"], verdict=verdict, reason=reason,
                                  expected=expect["verdict"], rules=(rule,) if isinstance(rule, str) else tuple(rule),
                                  recorded=recorded["from"] if recorded else None))
    return CaseResult(case, tuple(results))


def load_cases(directory: Path = CASES_DIR) -> list[Case]:
    paths = sorted(Path(directory).glob("*.json"))
    if not paths:
        raise CaseError(f"no replay cases in {directory}")
    return [load_case(p) for p in paths]


def _binding(spec: dict) -> Binding:
    if "rulebook" in spec:
        rb = spec["rulebook"]
        approved = rb["approved"]
        pinned = (ROOT / rb["pinned"]).read_text(encoding="utf-8")
        edited = (ROOT / rb["edited"]).read_text(encoding="utf-8")
        pins = {"active": approved, approved: {"sha256": rulebook_sha256(pinned)}}
        return bind({"STRATEGY_VERSION": engine_version(approved)}, pins=pins, text=edited)
    approved = spec.get("approved")
    if not isinstance(approved, str):
        raise CaseError("binding must name the approved version or a rulebook edit")
    # The run record says the run was bound to this version (rulebook pinned).
    return Binding(approved, VERSIONS[engine_version(approved)], None)


def _portfolio(spec: dict | None) -> PortfolioState | None:
    if spec is None:
        return None
    return PortfolioState(
        equity=spec["equity"], cash=spec["cash"], is_paper=True, reservations=(),
        trades_this_week=int(spec.get("trades_this_week", "0")),
        positions=tuple(Position(p["symbol"], p["qty"], p["market_value"], p.get("sector"))
                        for p in spec.get("positions", ())))


def _fake_broker(answers: list[dict]) -> Callable[..., Any]:
    table = {tuple(a["call"]): a["answer"] for a in answers}

    def read(*args):
        if args not in table:
            raise ReplayError(f"the case has no recorded broker answer for read{args}")
        return table[args]
    return read


def _engine(step, case, binding):
    o = step["order"]
    proposal = OrderProposal(symbol=o["symbol"], qty=o["qty"], side=o["side"], price=o["price"],
                             stop_price=o.get("stop_price"), trail_percent=o.get("trail_percent"),
                             sector=o.get("sector"))
    state = _portfolio(step.get("portfolio", case.portfolio))
    if state is None:
        raise CaseError(f"{case.id}: an engine step needs a portfolio")
    result = validate_order(proposal, state, binding.params)
    return ("APPROVED", "every engine rule cleared") if result.approved else ("REFUSED", "; ".join(result.reasons()))


def _stop_change(step, case, binding):
    result = validate_stop_change(step["current_stop"], step["new_stop"], step["price"], binding.params)
    return ("APPROVED", "stop change allowed") if result.approved else ("REFUSED", "; ".join(result.reasons()))


def _broker(step, case, binding):
    now = datetime.fromisoformat(step["now"].replace("Z", "+00:00"))
    state = _portfolio(step.get("portfolio", case.portfolio))
    if state is None:   # without one, validate_mutation would read the live account
        raise CaseError(f"{case.id}: a broker step needs a portfolio")
    try:
        validate_mutation("order", json.dumps(step["body"]), read=_fake_broker(step.get("broker", [])),
                          portfolio=state, now=now,
                          binding=binding, reservations=())
    except ValueError as exc:
        return "REFUSED", str(exc)
    return "APPROVED", "every gate cleared"


def _rulebook(step, case, binding):
    return ("REFUSED", binding.error) if binding.error else ("APPROVED", f"bound to {binding.approved}")


_GATE = {"engine": _engine, "stop_change": _stop_change, "broker": _broker, "rulebook": _rulebook}
