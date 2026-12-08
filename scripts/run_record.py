"""Run records (ADR 0012): who ran, on what code, rulebook, instructions and
model, and what came of it, for every routine and protection-monitor run.

    python3 scripts/run_record.py start --routine market-open --trigger cloud \\
        --command-file routines/market-open.md --model <model id>
    python3 scripts/run_record.py finish --action "buy XLK 10" --intent en-20261013-XLK
    python3 scripts/run_record.py finish --monitor-report report.json   # protection monitor

A run is two lines of `kind: "run"` in the committed state store (ADR 0004):
`op: "start"` before the run does anything, `op: "finish"` at its end. `start`
mints the run id, writes it and the code/rulebook/command/model provenance,
and remembers the run id in the checkout's git directory so `finish` (or a
rerun of it) names the same run. A start without a finish is an unfinished
run: the run died or stopped before recording its outcome.

A run that drives a model must name it: `start` refuses a Claude routine or
drill with neither --model nor ANTHROPIC_MODEL, so no stored model run has a
null model id (ADR 0012, amended 2026-12-06). Only the protection monitor,
which runs no model, records `not-applicable`.

A run that cannot reach the store still leaves its provenance in the repo
(#315). The start line is built before the store is touched, so when the
store fails, or refuses the line, `start` saves that provenance as one line
in the checkout's git directory and prints it. A routine that carries on
without a record pastes it into its dated log entry, and `run_record.py
provenance --routine <r> --in <log>` refuses the commit until the entry
holds it; `parse_provenance` reads it back. On 2026-11-03 the daily summary
ran through a store fetch timeout and its model and rulebook were lost; this
is the path that run would now take. market-open and midday never carry on
without a record: they STOP before any broker call and mail the line.

No routine carries on without its provenance (#324). A start refused before
its provenance is known (no model named, an unreadable rulebook, a missing
command file) has no line to offer: the call or the checkout is wrong, not
the store, so it exits 4 and every routine STOPs. The provenance gate checks
the same thing again before the commit: `provenance --routine <r> --in <log>`
exits 4 unless this checkout holds a stored start of <r> or the log's last
entry holds the line its failed start printed.

Runs before the first run record are unprovenanced. Nothing here backfills
them: there is no record of which model or commit they used, and inventing
one would be worse than the gap.

Hard-fails on any malformed record, here and for every reader (fold).

Exit codes: 0 recorded (provenance: the run's start is stored, or the log
holds its line) · 2 usage or a record that would be malformed (from start:
the store refused a line whose provenance was printed) · 3 provenance owed
and missing from the log's last entry · 4 no provenance: start failed before
its model and rulebook were known, or the gate finds neither a stored start
nor an owed line, so the routine STOPs · 10 store unavailable or holding a
malformed record (state_store.EXIT_STORE_UNAVAILABLE).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Mapping

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import refusal_inputs  # noqa: E402
from scripts.state_store import (  # noqa: E402
    EXIT_STORE_UNAVAILABLE,
    GitError,
    StateStore,
    StoreUnavailable,
    local_store,
    new_event,
    store_branch,
    validate,
)

EXIT_OK, EXIT_USAGE, EXIT_PROVENANCE_MISSING, EXIT_NO_PROVENANCE = 0, 2, 3, 4
# The run id `start` minted, kept in the checkout's git directory: never
# committed, and survives the routines' `git reset --hard`.
CURRENT_RUN = refusal_inputs.CURRENT_RUN  # "trading-routine-run.json"
# The provenance of a run whose start never reached the store (#315), kept
# beside CURRENT_RUN until the run's dated log entry carries it.
UNRECORDED_RUN = "trading-routine-unrecorded-run.txt"

KIND = "run"
CLAUDE_ROUTINES = frozenset(
    {"pre-market", "market-open", "midday", "daily-summary", "weekly-review"}
)
MONITOR = "protection-monitor"
# A freeze-rehearsal session on the drill account (docs/DRILLS.md); its records
# live on the drill store branch, so only the drill profile may start one.
DRILL = "drill"
ROUTINES = CLAUDE_ROUTINES | {MONITOR, DRILL}
# Claude routines run in the cloud (scheduled or "run now"; the run cannot tell
# which) or locally as a slash command; the monitor runs on GitHub Actions.
TRIGGERS = {
    **{r: frozenset({"cloud", "local"}) for r in CLAUDE_ROUTINES},
    MONITOR: frozenset({"schedule", "workflow_dispatch"}),
    DRILL: frozenset({"local"}),
}
# No source for a model run with a null id (ADR 0012, amended 2026-12-06).
MODEL_SOURCES = frozenset({"self-reported", "env:ANTHROPIC_MODEL", "not-applicable"})
OUTCOMES = ("incident", "actions", "refused", "no-trade")
LISTS = ("actions", "refusals", "incidents")
ENVELOPE = ("id", "kind", "at", "writer", "schema")
START_FIELDS = (
    "op",
    "run",
    "routine",
    "trigger",
    "code_sha",
    "code_subject",
    "code_dirty",
    "rulebook_version",
    "rulebook_sha256",
    "rulebook_pinned",
    "command_file",
    "command_sha256",
    "model_id",
    "model_source",
    "host_ref",
)
FINISH_FIELDS = ("op", "run", "outcome", *LISTS, "intents")
# Added 2026-12 (#255): finish lines written since carry it; older ones do not.
OPTIONAL_FINISH_FIELDS = ("refusal_inputs",)
MAX_REFUSAL_INPUTS = 20

RUN_ID = re.compile(r"([a-z-]+)-(\d{8}T\d{6}Z)-([0-9a-f]{6})")
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
VERSION = re.compile(r"v\d+(?:\.\d+)?")
# A model id as a system prompt states it (claude-opus-5-5). No spaces or angle
# brackets, so an unfilled "<your model id>" placeholder is refused.
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@/-]{0,99}")
# Repo-relative instruction file: no leading slash, no parent hops.
COMMAND_FILE = re.compile(r"(?!/)(?!.*(?:^|/)\.\.(?:/|$))[A-Za-z0-9_./-]{1,200}")
# ADR 0005 intent ids (en-/cl-) and ADR 0002 stop replace/restore ids (rs-/rr-).
INTENT_ID = re.compile(
    r"(?:en|cl)-\d{8}-[A-Z0-9]{1,10}(?:-[A-Za-z0-9]{1,8})?|r[sr]-[A-Za-z0-9-]{1,45}"
)
MAX_TEXT = 500


class MalformedRunRecord(ValueError):
    """A run line, or a sequence of them, that cannot be a true record."""


@dataclass(frozen=True)
class Run:
    run: str
    routine: str
    trigger: str
    started_at: str
    start: dict
    ended_at: str | None = None
    outcome: str | None = None
    actions: tuple[str, ...] = ()
    refusals: tuple[str, ...] = ()
    incidents: tuple[str, ...] = ()
    intents: tuple[str, ...] = ()
    # The inputs each gate refusal judged (scripts/refusal_inputs.py); () for
    # runs finished before #255 and for runs whose gates refused nothing.
    refusal_inputs: tuple[dict, ...] = ()


def outcome_of(*, actions, refusals, incidents) -> str:
    """The one-word summary: an incident outranks actions, which outrank refusals."""
    if incidents:
        return "incident"
    if actions:
        return "actions"
    if refusals:
        return "refused"
    return "no-trade"


def _bad(event: dict, msg: str):
    raise MalformedRunRecord(f"run record {event.get('id', '?')} ({event.get('run', '?')}): {msg}")


def _texts(event: dict, field: str, pattern: re.Pattern | None = None) -> tuple[str, ...]:
    value = event[field]
    if not isinstance(value, list):
        _bad(event, f"{field!r} must be a list, got {type(value).__name__}")
    for item in value:
        if not isinstance(item, str) or not item.strip() or len(item) > MAX_TEXT:
            _bad(
                event,
                f"{field!r} entries must be non-empty strings of at most {MAX_TEXT} chars: {item!r}",
            )
        if pattern is not None and not pattern.fullmatch(item):
            _bad(event, f"{field!r} entry {item!r} is not a valid id")
    return tuple(value)


def _refusal_inputs(event: dict) -> tuple[dict, ...]:
    records = event.get("refusal_inputs", [])
    if not isinstance(records, list) or len(records) > MAX_REFUSAL_INPUTS:
        _bad(event, f"'refusal_inputs' must be a list of at most {MAX_REFUSAL_INPUTS} records")
    for record in records:
        try:
            refusal_inputs.validate_record(record)
        except refusal_inputs.MalformedRefusalInputs as exc:
            _bad(event, str(exc))
        if record["run"] != event["run"]:
            _bad(event, f"refusal inputs of run {record['run']!r} on another run's finish")
    return tuple(records)


def validate_line(event: dict) -> dict:
    """Return a run line if its fields are exactly right for its op, else raise."""
    op = event.get("op")
    fields = {"start": START_FIELDS, "finish": FINISH_FIELDS}.get(op)
    if fields is None:
        _bad(event, f"'op' must be start or finish, got {op!r}")
    keys, want = set(event), set(ENVELOPE) | set(fields)
    if op == "finish":
        want |= keys & set(OPTIONAL_FINISH_FIELDS)
    if keys != want:
        _bad(event, f"fields missing {sorted(want - keys)}, unexpected {sorted(keys - want)}")
    run = event["run"]
    m = RUN_ID.fullmatch(run) if isinstance(run, str) else None
    if m is None:
        _bad(event, f"'run' must be <routine>-<YYYYMMDDTHHMMSSZ>-<6 hex>, got {run!r}")
    if event["writer"] != run:
        _bad(event, f"writer {event['writer']!r} is not the run id")
    if op == "finish":
        lists = {f: _texts(event, f) for f in LISTS}
        _texts(event, "intents", INTENT_ID)
        _refusal_inputs(event)
        if event["outcome"] != outcome_of(**lists):
            _bad(
                event,
                f"outcome {event['outcome']!r} contradicts its lists "
                f"(expected {outcome_of(**lists)!r})",
            )
        return event

    return _validate_start(event, m)


def _validate_start(event: dict, run_match: re.Match) -> dict:
    """The provenance checks every start line (and every provenance line read
    back from a log) must pass. `run_match` is the run id's RUN_ID match."""
    routine, trigger = event["routine"], event["trigger"]
    if routine not in ROUTINES:
        _bad(event, f"unknown routine {routine!r}")
    if run_match.group(1) != routine:
        _bad(event, f"run id names {run_match.group(1)!r}, line names {routine!r}")
    if trigger not in TRIGGERS[routine]:
        _bad(event, f"trigger {trigger!r} is not one of {sorted(TRIGGERS[routine])} for {routine}")
    checks = [
        ("code_sha", lambda v: isinstance(v, str) and SHA1.fullmatch(v)),
        ("code_subject", lambda v: isinstance(v, str) and v.strip() and len(v) <= MAX_TEXT),
        ("code_dirty", lambda v: type(v) is bool),
        ("rulebook_version", lambda v: isinstance(v, str) and VERSION.fullmatch(v)),
        ("rulebook_sha256", lambda v: isinstance(v, str) and SHA256.fullmatch(v)),
        ("rulebook_pinned", lambda v: type(v) is bool),
        ("command_file", lambda v: isinstance(v, str) and COMMAND_FILE.fullmatch(v)),
        ("command_sha256", lambda v: isinstance(v, str) and SHA256.fullmatch(v)),
        ("model_source", lambda v: v in MODEL_SOURCES),
        ("host_ref", lambda v: v is None or (isinstance(v, str) and v.strip() and len(v) <= 200)),
    ]
    for field, ok in checks:
        # validate_line has already required every field; a provenance line
        # carries all but code_subject and host_ref (PROVENANCE_FIELDS).
        if field in event and not ok(event[field]):
            _bad(event, f"invalid {field!r}: {event[field]!r}")
    model, source = event["model_id"], event["model_source"]
    has_model = isinstance(model, str) and MODEL_ID.fullmatch(model) is not None
    if source in ("self-reported", "env:ANTHROPIC_MODEL") and not has_model:
        _bad(event, f"model_source {source!r} needs a model_id like claude-opus-5-5, got {model!r}")
    if source == "not-applicable" and model is not None:
        _bad(event, f"model_source {source!r} must carry model_id null, got {model!r}")
    if (routine == MONITOR) != (source == "not-applicable"):
        _bad(
            event, f"model_source {source!r} is wrong for {routine}: only the monitor runs no model"
        )
    return event


# --- provenance of a run the store never recorded (#315) -------------------------

# The start fields a provenance line carries: everything but the free-text
# commit subject and the host reference, so each value is one space-free token.
PROVENANCE_FIELDS = tuple(f for f in START_FIELDS if f not in ("op", "code_subject", "host_ref"))
PROVENANCE_LABEL = "Run provenance (no run record):"
PROVENANCE_LINE = re.compile(re.escape(PROVENANCE_LABEL) + r" `([^`\n]+)`")


def _provenance_token(value) -> str:
    if value is None:
        return "null"
    if type(value) is bool:
        return "true" if value else "false"
    return str(value)


def provenance_line(start_line: dict) -> str:
    """The one line a routine pastes into its dated log entry when its start
    never reached the store: the start's provenance, readable by parse_provenance."""
    pairs = " ".join(f"{f}={_provenance_token(start_line[f])}" for f in PROVENANCE_FIELDS)
    return f"{PROVENANCE_LABEL} `{pairs}`"


def parse_provenance(text: str) -> list[dict]:
    """Every provenance line in a log's text, as start fields, in order. Raises
    MalformedRunRecord on a line that is not exactly what provenance_line writes."""
    found = []
    for match in PROVENANCE_LINE.finditer(text):
        event: dict = {"op": "start"}
        for pair in match.group(1).split(" "):
            key, sep, raw = pair.partition("=")
            if not sep or key not in PROVENANCE_FIELDS or key in event:
                _bad(event, f"provenance line has a bad or repeated field: {pair!r}")
            value: object = raw
            if key in ("code_dirty", "rulebook_pinned"):
                if raw not in ("true", "false"):
                    _bad(event, f"provenance {key} must be true or false, got {raw!r}")
                value = raw == "true"
            elif key == "model_id" and raw == "null":
                value = None
            event[key] = value
        missing = set(PROVENANCE_FIELDS) - set(event)
        if missing:
            _bad(event, f"provenance line lacks {sorted(missing)}")
        run = event["run"]
        m = RUN_ID.fullmatch(run) if isinstance(run, str) else None
        if m is None:
            _bad(event, f"provenance 'run' is not a run id: {run!r}")
        _validate_start(event, m)
        found.append({k: event[k] for k in PROVENANCE_FIELDS})
    return found


def fold(events: list[dict]) -> list[Run]:
    """Fold the store's events into runs, in start order. Other kinds are
    ignored. Raises MalformedRunRecord on any bad line or impossible sequence."""
    runs: dict[str, Run] = {}
    for event in events:
        if event.get("kind") != KIND:
            continue
        validate_line(event)
        run_id = event["run"]
        current = runs.get(run_id)
        if event["op"] == "start":
            if current is not None:
                _bad(event, "run started twice")
            runs[run_id] = Run(run_id, event["routine"], event["trigger"], event["at"], event)
            continue
        if current is None:
            _bad(event, "finish with no start")
        if current.ended_at is not None:
            _bad(event, "run finished twice")
        if datetime.fromisoformat(event["at"]) < datetime.fromisoformat(current.started_at):
            _bad(event, "finish is earlier than its start")
        runs[run_id] = Run(
            current.run,
            current.routine,
            current.trigger,
            current.started_at,
            current.start,
            event["at"],
            event["outcome"],
            *(tuple(event[f]) for f in (*LISTS, "intents")),
            tuple(event.get("refusal_inputs", ())),
        )
    return list(runs.values())


# --- the writer -----------------------------------------------------------------


class Usage(ValueError):
    """The caller asked for a record that cannot be written."""


def _git(repo: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Usage(f"git {args[0]}: {exc}") from None
    if done.returncode != 0:
        raise Usage(f"git {args[0]} exited {done.returncode}: {done.stderr.strip()}")
    return done.stdout


def _sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise Usage(f"cannot hash {path}: {exc}") from None


def _rulebook(root: Path) -> tuple[str, str, bool]:
    """(declared version, sha256 of the file, whether the pin matches). An
    unpinned rulebook is recorded as such; strategy_version.py is the gate."""
    from scripts.strategy_version import declared_version, rulebook_sha256

    try:
        text = (root / "memory" / "TRADING-STRATEGY.md").read_text(encoding="utf-8")
        pins = json.loads((root / "docs" / "rulebook-pins.json").read_text(encoding="utf-8"))
        version = declared_version(text)
    except (OSError, ValueError) as exc:
        raise Usage(f"rulebook unreadable: {exc}") from None
    digest = rulebook_sha256(text)
    pin = pins.get(version) if isinstance(pins, dict) else None
    return version, digest, isinstance(pin, dict) and pin.get("sha256") == digest


def _model(routine: str, flag: str | None, environ: Mapping[str, str]) -> tuple[str | None, str]:
    """No environment we run in is known to expose the model id (ADR 0012):
    a Claude routine reports the id from its own system prompt."""
    if routine == MONITOR:
        if flag is not None:
            raise Usage("the protection monitor runs no model; drop --model")
        return None, "not-applicable"
    if flag is not None:
        return flag, "self-reported"
    if environ.get("ANTHROPIC_MODEL"):
        return environ["ANTHROPIC_MODEL"], "env:ANTHROPIC_MODEL"
    raise Usage(f"{routine} runs a model: pass --model <the model id your system prompt states>")


def _host_ref(environ: Mapping[str, str]) -> str | None:
    if environ.get("GITHUB_RUN_ID"):
        return f"github-actions:{environ['GITHUB_RUN_ID']}/{environ.get('GITHUB_RUN_ATTEMPT', '1')}"
    if environ.get("CLAUDE_CODE_SESSION_ID"):
        return f"claude-code-session:{environ['CLAUDE_CODE_SESSION_ID']}"
    return None


def monitor_lists(path: Path) -> dict[str, list[str]]:
    """Actions, refusals and incidents from scripts/protection_monitor.py's JSON
    report. A report that is missing or unreadable is recorded as the incident:
    the finish must still land, and the job fails on the monitor's own exit."""
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(report, dict) or type(report.get("exit")) is not int:
            raise ValueError("not a monitor report object with an integer exit")
        actions = [f"{r['kind']} {r['symbol']} -> {r['state']}" for r in report.get("results", [])]
        refusals = [str(h) for h in report.get("holds", [])]
        incidents = [str(i) for i in report.get("coverage", {}).get("issues", [])]
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        return {
            "actions": [],
            "refusals": [],
            "incidents": [f"monitor wrote no readable report: {exc}"[:MAX_TEXT]],
        }
    if "coverage" not in report and report.get("state"):
        incidents.append(str(report["state"]))
    if report["exit"] != 0:
        incidents.append(f"monitor exit {report['exit']}")
    # A record that fails validation would leave the run unfinished; cut long text.
    return {
        k: [t[:MAX_TEXT] for t in v]
        for k, v in (("actions", actions), ("refusals", refusals), ("incidents", incidents))
    }


def _git_dir(repo: Path) -> Path:
    return Path(_git(repo, "rev-parse", "--absolute-git-dir").strip())


def _current_file(repo: Path) -> Path:
    return _git_dir(repo) / CURRENT_RUN


def _unrecorded_file(repo: Path) -> Path:
    return _git_dir(repo) / UNRECORDED_RUN


def owed_provenance(repo: Path) -> str | None:
    """The provenance line this checkout's last start could not store, or None."""
    try:
        return _unrecorded_file(repo).read_text(encoding="utf-8").strip() or None
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Usage(f"unreadable {UNRECORDED_RUN}: {exc}") from None


class NoProvenance(Exception):
    """This run has neither a stored start nor an owed provenance line."""


def stored_run(repo: Path) -> str | None:
    """The run id this checkout's last start stored, or None."""
    current = _current_file(repo)
    try:
        run = json.loads(current.read_text(encoding="utf-8"))["run"]
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Usage(f"unreadable {current}: {exc}") from None
    if not isinstance(run, str) or not RUN_ID.fullmatch(run):
        raise Usage(f"{current} names no run id: {run!r}")
    return run


# A stored start older than this is an earlier run's that never finished, not
# this run's: every routine reaches its gate within an hour of its start.
MAX_RUN_AGE_HOURS = 12


def _stale(run: str, now: datetime) -> bool:
    started = datetime.strptime(RUN_ID.fullmatch(run).group(2), "%Y%m%dT%H%M%SZ")
    age = now - started.replace(tzinfo=timezone.utc)
    return age.total_seconds() > MAX_RUN_AGE_HOURS * 3600


def check_provenance(
    repo: Path, log: Path, routine: str, now: datetime | None = None
) -> str | None:
    """None when this run's start of `routine` is stored, or when the log's
    last entry holds the line its failed start owes, as a line of its own;
    the owed line when the entry lacks it. Raises NoProvenance when neither
    exists: start never ran, or failed before its provenance was known (#324).
    The last entry is everything after the log's last header line (a dated
    header or a section of it)."""
    if routine not in CLAUDE_ROUTINES:
        raise Usage(f"--routine must be a model routine, one of {sorted(CLAUDE_ROUTINES)}")
    now = datetime.now(timezone.utc) if now is None else now
    owed = owed_provenance(repo)
    if owed is None:
        run = stored_run(repo)
        if run is None or RUN_ID.fullmatch(run).group(1) != routine or _stale(run, now):
            raise NoProvenance(
                f"no {routine} run start is stored in this checkout and none is owed"
                + (f" (the stored start, {run}, is another run's)" if run else "")
                + ": start never ran, or failed before its model and rulebook were known"
            )
        return None
    parsed = parse_provenance(owed)
    if len(parsed) != 1:
        raise Usage(f"{UNRECORDED_RUN} holds {len(parsed)} provenance lines, not one")
    if parsed[0]["routine"] != routine:
        raise NoProvenance(f"the owed provenance line is {parsed[0]['routine']}'s, not {routine}'s")
    try:
        lines = Path(log).read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise Usage(f"cannot read {log}: {exc}") from None
    headers = [i for i, line in enumerate(lines) if line.startswith("#")]
    last_entry = lines[headers[-1] + 1 :] if headers else lines
    return None if owed in (line.strip() for line in last_entry) else owed


def _clear_owed(repo: Path) -> None:
    """Forget an earlier start's owed line before this start can fail."""
    _unrecorded_file(repo).unlink(missing_ok=True)


def _checked(line: dict, prior: list[dict]) -> dict:
    """Validate the line as every reader will, against what is already stored."""
    try:
        fold(prior + [validate(line)])
    except ValueError as exc:
        raise Usage(str(exc)) from None
    return line


def _stored(store: StateStore) -> tuple:
    snap = store.fetch()
    try:
        fold(snap.events)
    except MalformedRunRecord as exc:
        raise StoreUnavailable(f"store holds a malformed run record: {exc}") from None
    return snap


def start(
    open_store: Callable[[], StateStore],
    repo: Path,
    *,
    routine: str,
    trigger: str,
    command_file: str,
    model: str | None,
    environ: Mapping[str, str],
) -> dict:
    # A provenance line or stored run left by an earlier start in this
    # checkout is not this run's; a start that fails once its provenance is
    # known writes its own line, and one that fails before leaves neither (#324).
    _clear_owed(repo)
    _current_file(repo).unlink(missing_ok=True)
    unrecorded = _unrecorded_file(repo)
    if routine not in ROUTINES:
        raise Usage(f"unknown routine {routine!r}; one of {sorted(ROUTINES)}")
    if routine == DRILL and environ.get("ALPACA_PROFILE") != "drill":
        raise Usage("a drill run is recorded only with ALPACA_PROFILE=drill")
    if not COMMAND_FILE.fullmatch(command_file):
        raise Usage(f"--command-file must be a repo-relative path, got {command_file!r}")
    root = Path(_git(repo, "rev-parse", "--show-toplevel").strip())
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run = f"{routine}-{stamp}-{secrets.token_hex(3)}"
    version, digest, pinned = _rulebook(root)
    model_id, source = _model(routine, model, environ)
    line = new_event(
        KIND,
        run,
        op="start",
        run=run,
        routine=routine,
        trigger=trigger,
        code_sha=_git(repo, "rev-parse", "HEAD").strip(),
        code_subject=_git(repo, "log", "-1", "--format=%s").strip(),
        code_dirty=bool(_git(repo, "status", "--porcelain").strip()),
        rulebook_version=version,
        rulebook_sha256=digest,
        rulebook_pinned=pinned,
        command_file=command_file,
        command_sha256=_sha256(root / command_file),
        model_id=model_id,
        model_source=source,
        host_ref=_host_ref(environ),
    )
    # A line that is malformed on its own (a placeholder model id) is refused
    # here, so no provenance line is ever written for it.
    try:
        validate_line(validate(line))
    except ValueError as exc:
        raise Usage(str(exc)) from None
    try:
        # The store is opened only now, after the provenance is known: opening
        # it can fail too (the --local clone), and that must not lose it.
        store = open_store()
        snap = _stored(store)
        store.commit(snap, [_checked(line, snap.events)], writer=run, intent="run-start")
    except (StoreUnavailable, Usage):
        # The run may carry on without a record (pre-market, daily-summary,
        # weekly-review): its provenance must still reach the repo (#315).
        unrecorded.write_text(provenance_line(line) + "\n", encoding="utf-8")
        raise
    _current_file(repo).write_text(json.dumps({"run": run}), encoding="utf-8")
    return line


def finish(
    store: StateStore,
    repo: Path,
    *,
    run: str | None,
    actions: list[str],
    refusals: list[str],
    incidents: list[str],
    intents: list[str],
) -> dict:
    current = _current_file(repo)
    if run is None:
        run = stored_run(repo)
        if run is None:
            raise Usage("no run started in this checkout; pass --run <id>")
    # What the gates recorded for this run (#255). They ride on the finish but
    # never stop it: a set the store would refuse is dropped with a warning.
    recorded = refusal_inputs.take_pending(repo, run)
    if len(recorded) > MAX_REFUSAL_INPUTS:
        print(
            f"REFUSAL INPUTS: kept the first {MAX_REFUSAL_INPUTS} of {len(recorded)}",
            file=sys.stderr,
        )
        recorded = recorded[:MAX_REFUSAL_INPUTS]
    fields = dict(
        op="finish",
        run=run,
        outcome=outcome_of(actions=actions, refusals=refusals, incidents=incidents),
        actions=actions,
        refusals=refusals,
        incidents=incidents,
        intents=intents,
    )
    snap = _stored(store)
    line = new_event(KIND, run, **fields, refusal_inputs=recorded)
    try:
        line = _checked(line, snap.events)
    except Usage as exc:
        if not recorded:
            raise
        print(f"REFUSAL INPUTS DROPPED from the finish: {exc}", file=sys.stderr)
        line = _checked(new_event(KIND, run, **fields, refusal_inputs=[]), snap.events)
    store.commit(snap, [line], writer=run, intent="run-finish")
    current.unlink(missing_ok=True)
    refusal_inputs.clear_pending(repo)
    return line


def main(argv: list[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    environ = os.environ if environ is None else environ
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", default=".", help="the run's checkout; its origin is the store")
    parser.add_argument(
        "--local",
        action="store_true",
        help="write through the dedicated local clone (ADR 0004 section 3)",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("start", help="record that a run began, before it does anything")

    def start_misused(message: str):
        """A start call argparse refuses has no provenance either: exit 4, not 2 (#324)."""
        s.print_usage(sys.stderr)
        _report("no_provenance", EXIT_NO_PROVENANCE, f"start {message}; STOP: fix the call")
        sys.exit(EXIT_NO_PROVENANCE)

    s.error = start_misused  # type: ignore[method-assign]
    s.add_argument("--routine", required=True)
    s.add_argument("--trigger", required=True)
    s.add_argument(
        "--command-file", required=True, help="repo-relative instruction file the run follows"
    )
    s.add_argument(
        "--model",
        help="model id, as the agent's own system prompt states it; "
        "required for every routine but the protection monitor (or ANTHROPIC_MODEL)",
    )
    prov = sub.add_parser(
        "provenance",
        help="exit 3 until the log holds the provenance line a failed start owes (#315)",
    )
    prov.add_argument("--in", dest="log", required=True, help="the run's dated log file")
    prov.add_argument("--routine", required=True, help="the routine whose run this is")
    f = sub.add_parser("finish", help="record what the run did; outcome is derived")
    f.add_argument("--run", help="run id (default: the one start remembered in this checkout)")
    f.add_argument(
        "--action", action="append", default=[], help="broker mutation done (repeatable)"
    )
    f.add_argument(
        "--refusal", action="append", default=[], help="action the rules refused (repeatable)"
    )
    f.add_argument(
        "--incident", action="append", default=[], help="something that went wrong (repeatable)"
    )
    f.add_argument(
        "--intent", action="append", default=[], help="intent id this run created (repeatable)"
    )
    f.add_argument(
        "--monitor-report", help="protection monitor JSON report to derive the lists from"
    )
    args = parser.parse_args(argv)
    repo = Path(args.repo)
    if args.command == "provenance":
        return _provenance_main(repo, Path(args.log), args.routine)

    def open_store() -> StateStore:
        if args.local:
            return local_store(
                _git(repo, "remote", "get-url", "origin").strip(), branch=store_branch(environ)
            )
        return StateStore(repo, branch=store_branch(environ))

    try:
        if args.command == "start":
            line = start(
                open_store,
                repo,
                routine=args.routine,
                trigger=args.trigger,
                command_file=args.command_file,
                model=args.model,
                environ=environ,
            )
        else:
            lists = {"actions": args.action, "refusals": args.refusal, "incidents": args.incident}
            if args.monitor_report:
                report = monitor_lists(Path(args.monitor_report))
                lists = {k: lists[k] + report[k] for k in LISTS}
            line = finish(open_store(), repo, run=args.run, intents=args.intent, **lists)
        print(
            json.dumps(
                {
                    "state": "recorded",
                    "op": line["op"],
                    "run": line["run"],
                    **({"outcome": line["outcome"]} if "outcome" in line else {}),
                }
            )
        )
        return EXIT_OK
    except StoreUnavailable as exc:
        return _failed(repo, args.command, "store_unavailable", EXIT_STORE_UNAVAILABLE, exc)
    except (Usage, ValueError, GitError) as exc:
        return _failed(repo, args.command, "usage", EXIT_USAGE, exc)


def _report(state: str, code: int, reason: str) -> None:
    print(json.dumps({"state": state, "exit": code, "reason": reason}), file=sys.stderr)


def _failed(repo: Path, command: str, state: str, code: int, exc: Exception) -> int:
    """Report a failed command. A failed start prints the provenance line the
    run's log now owes; one with no line to print exits 4, whatever its
    cause: the run's model and rulebook are on record nowhere, so it must
    STOP (#324). An owed line that cannot be read counts as none."""
    if command != "start":
        _report(state, code, str(exc))
        return code
    reason = str(exc)
    try:
        owed = owed_provenance(repo)
    except (Usage, GitError) as unreadable:
        owed, reason = None, f"{reason}; and {unreadable}"
    if not owed:
        _report(
            "no_provenance",
            EXIT_NO_PROVENANCE,
            f"start failed before its model and rulebook were known: {reason}; "
            "STOP: fix the call or the checkout, then rerun",
        )
        return EXIT_NO_PROVENANCE
    _report(state, code, reason)
    print(owed)
    return code


def _provenance_main(repo: Path, log: Path, routine: str) -> int:
    try:
        owed = check_provenance(repo, log, routine)
    except NoProvenance as exc:
        _report("no_provenance", EXIT_NO_PROVENANCE, f"{exc}; STOP: no commit")
        return EXIT_NO_PROVENANCE
    except (Usage, GitError, MalformedRunRecord) as exc:
        _report("usage", EXIT_USAGE, str(exc))
        return EXIT_USAGE
    if owed is None:
        print(json.dumps({"state": "provenance_ok", "log": str(log)}))
        return EXIT_OK
    _report(
        "provenance_missing",
        EXIT_PROVENANCE_MISSING,
        f"the last entry of {log} lacks this run's provenance line; append it as its own line",
    )
    print(owed)
    return EXIT_PROVENANCE_MISSING


if __name__ == "__main__":
    sys.exit(main())
