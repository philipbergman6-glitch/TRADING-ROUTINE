#!/usr/bin/env python3
"""Replay recorded LLM proposals through the real gates, offline.

A **replay case** is one recorded proposal, kept as one JSON file in
replay/cases/. Each case lists the gates the proposal went through, the
**ruling** each gave on the day (APPROVED or REFUSED) and, for a refusal, the
rule it named. Replaying runs the
same inputs through today's code: `risk_engine.validate_order` and
`validate_stop_change` (the engine), `scripts.validate_mutation.validate_mutation`
(the broker-boundary gate, with a fake broker `read` serving the recorded
answers) and `scripts.strategy_version.bind` (the rulebook pin). A case
**holds** when every gate gives its recorded ruling and every refusal still
names its recorded rule.

`make demo` prints the cases as receipts (scripts/demo.py); the CI golden replay
runs the same cases as tests. No network, no credentials, no git, no state
store: everything a gate reads comes from the case file.

Case format (schema 1). Every number or timestamp a gate consumes is a
**sourced value**, `{"value", "from", "quote", "derived"?}`:

- `from` is `<repo path>:<line>` (a log line) or `run:<run id>` (a run record
  in state/events.jsonl); `quote` is text found there, verbatim.
- `derived` says how the value was rebuilt when the log holds only its inputs.

A value must be a decimal number, an ISO timestamp or a version (v1.3). A bare
number anywhere in a gate's inputs is refused at load time. A broker read's
`args` is the question the gate asks, not an input, so it is matched as written.

Gates and their inputs, keyed as in #255's refusal records (scripts/refusal_inputs.py):
`validate_order` (`body`: symbol, qty, side, price, stop_price?, trail_percent?,
sector?; and the step's own `composition_waiver?`, a malformed one being the
engine's refusal of that input), `validate_mutation` (`body`: the order body; `now`; `reads`:
[{"args", "result"}] answering every broker read; `command`: "order" (default)
or "cancel", whose `body` is the order id and whose `recorded_cancels` lists the
stop ids the state store's unfinished intents named, #284), `validate_stop_change`
(`current_stop`, `new_stop`, `price`) and `bind` (the case's rulebook binding).
`validate_order` and `validate_mutation` judge `portfolio`: the case's, or the
step's own. A `recorded` step instead points at a refusal the live gate
recorded (`record`: {"from": "run:<id>", "index"}) and replays it with
`refusal_inputs.replay`; the run record is its provenance.
Top-level keys: `schema`, `id`, `date`, `routine`, `proposal` (one line),
`model_wrote` (`{"text", "from"}`), `counterfactual` (optional label),
`binding` (`{"approved"}`, or `{"rulebook": {...}}`), `portfolio` and `steps`.
A step is `{"gate", "label", "expect": {"ruling", "rule"?}, "recorded"?}` plus
the gate's inputs; `rule` is text (or a list of texts) a refusal must contain;
`recorded` cites where the recorded ruling was written.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from risk_engine import (  # noqa: E402
    OrderProposal,
    PortfolioState,
    Position,
    check_composition_waiver,
    validate_order,
    validate_stop_change,
)
from risk_engine.versions import VERSIONS  # noqa: E402
from scripts import refusal_inputs  # noqa: E402
from scripts.run_record import Run, fold  # noqa: E402
from scripts.state_store import encode, replay  # noqa: E402
from scripts.strategy_version import VERSION, Binding, bind, engine_version, rulebook_sha256  # noqa: E402
from scripts.validate_mutation import validate_mutation  # noqa: E402

CASES_DIR = ROOT / "replay" / "cases"
EVENTS_FILE = ROOT / "state" / "events.jsonl"
SCHEMA = 1
APPROVED, REFUSED = "APPROVED", "REFUSED"
RULINGS = (APPROVED, REFUSED)
# Named for the function each runs; the same names #255's refusal records use.
GATES = ("validate_order", "validate_stop_change", "validate_mutation", "bind", "recorded")
_SOURCED_KEYS = {"value", "from", "quote", "derived"}
_FROM = re.compile(r"(?:run:[\w.-]+|[\w./-]+:\d+)")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T[\d:.]+(?:Z|[+-]\d{2}:\d{2})")
# Keys never sourced: text for people, the expectation, and the broker
# question (`args`), which the gate asks rather than consumes.
_NARRATIVE = {
    "schema",
    "id",
    "date",
    "routine",
    "proposal",
    "model_wrote",
    "counterfactual",
    "label",
    "gate",
    "expect",
    "recorded",
    "args",
    "record",
}


class CaseError(Exception):
    """The case file is malformed or carries an unsourced number. Not a
    ValueError: gates refuse by raising ValueError, and a broken case must
    never pass for a refusal."""


class ReplayError(RuntimeError):
    """The replay could not run as recorded (e.g. a gate asked the broker
    something the case has no answer for). Never a ValueError either."""


@dataclass(frozen=True)
class Source:
    where: str  # JSON path inside the case, for error messages
    origin: str  # "memory/TRADE-LOG.md:4259" or "run:<run id>"
    quote: str

    @property
    def run(self) -> str | None:
        """The run id when the source is a run record."""
        return self.origin[len("run:") :] if self.origin.startswith("run:") else None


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
    ruling: str
    reason: str
    expected: str  # the recorded ruling
    rules: tuple[str, ...]  # every rule the recorded refusal named
    recorded: Source | None  # where the recorded ruling was written

    @property
    def holds(self) -> bool:
        return self.ruling == self.expected and all(r in self.reason for r in self.rules)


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
        if expect.get("ruling") not in RULINGS:
            raise CaseError(f"{path.name}: {at}expect.ruling must be one of {RULINGS}")
        rule = expect.get("rule", [])
        rules = [rule] if isinstance(rule, str) else rule
        if not (isinstance(rules, list) and all(isinstance(r, str) and r for r in rules)):
            raise CaseError(f"{path.name}: {at}expect.rule must be a string or a list of strings")
        if expect["ruling"] == REFUSED and not rules:
            raise CaseError(f"{path.name}: {at}a refusal must name its recorded rule (expect.rule)")
        if step["gate"] == "recorded":
            pointer = step.get("record")
            if not (
                isinstance(pointer, dict)
                and isinstance(pointer.get("from"), str)
                and pointer["from"].startswith("run:")
                and _FROM.fullmatch(pointer["from"])
                and type(pointer.get("index")) is int
                and pointer["index"] >= 0
            ):
                raise CaseError(
                    f'{path.name}: {at}record must be {{"from": "run:<id>", "index": n}}'
                )
        if step["gate"] == "validate_mutation" and step.get("command", "order") != "order":
            # A cancel names the order and what the store held: no store is read.
            if not (
                step.get("command") == "cancel"
                and isinstance(step.get("body"), str)
                and isinstance(step.get("recorded_cancels"), list)
                and all(isinstance(c, str) for c in step["recorded_cancels"])
            ):
                raise CaseError(
                    f"{path.name}: {at}command must be order or cancel; a cancel's body is the "
                    "order id and it lists recorded_cancels"
                )
        if (
            step["gate"] in ("validate_order", "validate_mutation")
            and "portfolio" not in step
            and "portfolio" not in raw
        ):
            # Without one, validate_mutation would read the live account.
            raise CaseError(f"{path.name}: {at}an {step['gate']} step needs a portfolio")
    counterfactual = raw.get("counterfactual")
    if counterfactual is not None and not isinstance(counterfactual, str):
        raise CaseError(f"{path.name}: counterfactual must be a string label")

    sources: list[Source] = []
    data = _unwrap(raw, "", sources, path.name)
    for i, (step, unwrapped) in enumerate(zip(steps, data["steps"], strict=True)):
        rule = step["expect"].get("rule", [])
        unwrapped["rules"] = (rule,) if isinstance(rule, str) else tuple(rule)
        if "recorded" in step:
            unwrapped["recorded"] = _source(step["recorded"], f"steps[{i}].recorded", path.name)
            sources.append(unwrapped["recorded"])
        elif step["gate"] == "recorded":
            unwrapped["recorded"] = Source(f"steps[{i}].record", step["record"]["from"], "")
    for where, spec in ([("portfolio", data["portfolio"])] if "portfolio" in data else []) + [
        (f"steps[{i}].portfolio", st["portfolio"])
        for i, st in enumerate(data["steps"])
        if "portfolio" in st
    ]:
        for key in ("equity", "cash", "trades_this_week"):
            if not isinstance(spec, dict) or key not in spec:
                raise CaseError(f"{path.name}: {where}: a portfolio needs {key}")
    _check_binding(data["binding"], path.name)
    sources.append(
        Source(
            "model_wrote", need("from", where=model, at="model_wrote."), need("text", where=model)
        )
    )
    return Case(
        path=path,
        id=raw["id"],
        date=need("date"),
        routine=need("routine"),
        proposal=need("proposal"),
        model_wrote=model["text"],
        model_wrote_from=model["from"],
        counterfactual=counterfactual,
        binding=data["binding"],
        portfolio=data.get("portfolio"),
        steps=tuple(data["steps"]),
        sources=tuple(sources),
    )


def _check_binding(spec: dict, name: str) -> None:
    rulebook = spec.get("rulebook")
    if rulebook is not None:
        approved = rulebook.get("approved") if isinstance(rulebook, dict) else None
        for key in ("pinned", "edited"):
            if not (
                isinstance(rulebook, dict)
                and isinstance(rulebook.get(key), str)
                and (ROOT / rulebook[key]).is_file()
            ):
                raise CaseError(
                    f"{name}: binding.rulebook.{key} must name a vendored rulebook file"
                )
    else:
        approved = spec.get("approved")
    if not (isinstance(approved, str) and VERSION.fullmatch(approved)):
        raise CaseError(f"{name}: binding must name the approved version, got {approved!r}")
    if engine_version(approved) not in VERSIONS:
        raise CaseError(
            f"{name}: binding names {approved}, an unknown engine; known: {sorted(VERSIONS)}"
        )


def _source(node: Any, where: str, name: str) -> Source:
    if not (
        isinstance(node, dict)
        and isinstance(node.get("from"), str)
        and isinstance(node.get("quote"), str)
        and node["quote"]
    ):
        raise CaseError(f'{name}: {where} must cite {{"from", "quote"}}')
    if not _FROM.fullmatch(node["from"]):
        raise CaseError(
            f"{name}: {where}.from must be <path>:<line> or run:<run id>, got {node['from']!r}"
        )
    return Source(where, node["from"], node["quote"])


def _unwrap(node: Any, where: str, sources: list[Source], name: str) -> Any:
    """Replace each sourced value by its value; refuse a bare number in gate inputs."""
    if isinstance(node, dict):
        if "value" in node:
            if set(node) - _SOURCED_KEYS or not isinstance(node["value"], str):
                raise CaseError(
                    f"{name}: {where} sourced value must be {{value (string), from, quote, derived?}}"
                )
            _check_value(node["value"], where, name)
            sources.append(_source(node, where, name))
            return node["value"]
        return {
            k: (v if k in _NARRATIVE else _unwrap(v, f"{where}.{k}" if where else k, sources, name))
            for k, v in node.items()
        }
    if isinstance(node, list):
        return [_unwrap(v, f"{where}[{i}]", sources, name) for i, v in enumerate(node)]
    if isinstance(node, bool) or node is None:
        return node
    if isinstance(node, (int, float)) or (
        isinstance(node, str) and (_NUMBER.fullmatch(node) or _TIMESTAMP.fullmatch(node))
    ):
        raise CaseError(
            f"{name}: {where} = {node!r} is a number without a source; "
            'write it as {"value", "from", "quote"}'
        )
    return node


def _check_value(value: str, where: str, name: str) -> None:
    """A sourced value is a decimal, a real ISO timestamp or a version, so a
    typo fails here rather than inside a gate, where it could pass for a refusal."""
    if _NUMBER.fullmatch(value) or VERSION.fullmatch(value):
        return
    if _TIMESTAMP.fullmatch(value):
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            return
        except ValueError:
            pass
    raise CaseError(f"{name}: {where} = {value!r} is not a valid number, timestamp or version")


# --------------------------------------------------------------------------- provenance


def check_sources(case: Case, root: Path = ROOT, events: Path | None = None) -> list[str]:
    """Every citation in the case that its source does not bear out, as messages.

    A `<path>:<line>` quote must appear verbatim on that line; a `run:<id>`
    quote in that run's record: its start event as stored, or one of the
    actions, refusals or incidents it finished with."""
    events = events or EVENTS_FILE
    shown = events.relative_to(root) if events.is_relative_to(root) else events
    runs: dict[str, Run] | None = None
    problems = []
    for src in case.sources:
        if src.run is not None:
            if runs is None:
                runs = {r.run: r for r in read_runs(events)}
            run = runs.get(src.run)
            texts = [encode(run.start), *run.actions, *run.refusals, *run.incidents] if run else []
            if not any(src.quote in text for text in texts):
                problems.append(f"{src.where}: {src.quote!r} not found in run {src.run} ({shown})")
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


def read_runs(events: Path = EVENTS_FILE) -> list[Run]:
    """The run records in the committed state file, through the store's own
    validator and fold (ADR 0012); a malformed record raises."""
    return fold(replay(events.read_text(encoding="utf-8")))


# --------------------------------------------------------------------------- replaying


def replay_case(case: Case, events: Path = EVENTS_FILE) -> CaseResult:
    """Run every step of the case through the real gates. `events` holds the
    run records a `recorded` step reads its refusal record from."""
    binding = _binding(case.binding)
    runs: dict[str, Run] = {}
    results = []
    for step in case.steps:
        if step["gate"] == "recorded":
            runs = runs or {r.run: r for r in read_runs(events)}
            ruling, reason = _recorded(step, runs)
        else:
            ruling, reason = _GATE[step["gate"]](step, case, binding)
        results.append(
            StepResult(
                label=step["label"],
                gate=step["gate"],
                ruling=ruling,
                reason=reason,
                expected=step["expect"]["ruling"],
                rules=step["rules"],
                recorded=step.get("recorded"),
            )
        )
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
        # events=[]: a case replays the rulebook pin only; no state store is read.
        return bind(
            {"STRATEGY_VERSION": engine_version(approved)}, pins=pins, text=edited, events=[]
        )
    # The run record says the run was bound to this version (rulebook pinned),
    # and the rulebook text of that day is not vendored, so the binding is
    # rebuilt from the record rather than recomputed by bind().
    approved = spec["approved"]
    return Binding(approved, VERSIONS[engine_version(approved)], None)


def _portfolio(step: dict, case: Case) -> PortfolioState:
    spec = step.get(
        "portfolio", case.portfolio
    )  # load_case guarantees one for engine and broker steps
    return PortfolioState(
        equity=spec["equity"],
        cash=spec["cash"],
        is_paper=True,
        reservations=(),
        trades_this_week=int(spec["trades_this_week"]),
        positions=tuple(
            Position(p["symbol"], p["qty"], p["market_value"], p.get("sector"))
            for p in spec.get("positions", ())
        ),
    )


def _fake_broker(reads: list[dict]) -> Callable[..., Any]:
    table = {tuple(r["args"]): r["result"] for r in reads}

    def read(*args):
        if args not in table:
            raise ReplayError(f"the case has no recorded broker answer for read{args}")
        return table[args]

    return read


def _engine(step, case, binding):
    o = step["body"]
    proposal = OrderProposal(
        symbol=o["symbol"],
        qty=o["qty"],
        side=o["side"],
        price=o["price"],
        stop_price=o.get("stop_price"),
        trail_percent=o.get("trail_percent"),
        sector=o.get("sector"),
    )
    waiver = step.get("composition_waiver")
    try:
        check_composition_waiver(waiver)
    except ValueError as exc:  # the engine refuses this input before judging any rule
        return REFUSED, str(exc)
    return _engine_ruling(
        validate_order(proposal, _portfolio(step, case), binding.params, composition_waiver=waiver),
        "every engine rule cleared",
    )


def _stop_change(step, case, binding):
    result = validate_stop_change(
        step["current_stop"], step["new_stop"], step["price"], binding.params
    )
    return _engine_ruling(result, "stop change allowed")


def _engine_ruling(result, cleared: str) -> tuple[str, str]:
    return (APPROVED, cleared) if result.approved else (REFUSED, "; ".join(result.reasons()))


def _broker(step, case, binding):
    now = datetime.fromisoformat(step["now"].replace("Z", "+00:00"))
    cancel = step.get("command") == "cancel"
    try:
        validate_mutation(
            "cancel" if cancel else "order",
            step["body"] if cancel else json.dumps(step["body"]),
            read=_fake_broker(step.get("reads", [])),
            portfolio=_portfolio(step, case),
            now=now,
            binding=binding,
            reservations=(),
            recorded_cancels=frozenset(step["recorded_cancels"]) if cancel else None,
        )
    except ValueError as exc:  # the gate's refusal; case and replay errors are not ValueErrors
        return REFUSED, str(exc)
    return APPROVED, "every gate cleared"


def _recorded(step, runs: dict[str, Run]) -> tuple[str, str]:
    run_id, index = step["record"]["from"][len("run:") :], step["record"]["index"]
    run = runs.get(run_id)
    if run is None or index >= len(run.refusal_inputs):
        raise ReplayError(f"run {run_id} has no refusal record {index}")
    try:
        refusal = refusal_inputs.replay(run.refusal_inputs[index])
    except ValueError as exc:  # the record cannot be replayed; not a refusal
        raise ReplayError(f"run {run_id} refusal record {index}: {exc}") from None
    return (APPROVED, "every gate cleared") if refusal is None else (REFUSED, refusal)


def _rulebook(step, case, binding):
    return (REFUSED, binding.error) if binding.error else (APPROVED, f"bound to {binding.approved}")


_GATE = {
    "validate_order": _engine,
    "validate_stop_change": _stop_change,
    "validate_mutation": _broker,
    "bind": _rulebook,
}
