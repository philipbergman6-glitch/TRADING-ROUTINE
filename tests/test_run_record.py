"""Run records (ADR 0012): one start and one finish line per run in the
committed state store, folded into runs; anything malformed hard-fails."""

import json
import subprocess

import pytest

from scripts import run_record as rr
from scripts.state_store import STATE_FILE, StateStore, encode, new_event

RUN = "market-open-20261013T133000Z-a1b2c3"


def start(run=RUN, **over):
    fields = {
        "op": "start",
        "run": run,
        "routine": "market-open",
        "trigger": "cloud",
        "code_sha": "0" * 40,
        "code_subject": "dashboard data: 2026-10-12 [skip ci]",
        "code_dirty": False,
        "rulebook_version": "v1.1",
        "rulebook_sha256": "a" * 64,
        "rulebook_pinned": True,
        "command_file": "routines/market-open.md",
        "command_sha256": "b" * 64,
        "model_id": "claude-opus-5",
        "model_source": "self-reported",
        "host_ref": None,
    }
    fields.update(over)
    return new_event("run", run, **fields)


def finish(run=RUN, **over):
    fields = {
        "op": "finish",
        "run": run,
        "outcome": "no-trade",
        "actions": [],
        "refusals": [],
        "incidents": [],
        "intents": [],
    }
    fields.update(over)
    return new_event("run", run, **fields)


# --- folding the store into runs ----------------------------------------------


def test_a_start_and_its_finish_fold_into_one_finished_run():
    s, f = start(), finish(outcome="actions", actions=["buy XLK 10"], intents=["en-20261013-XLK"])
    (run,) = rr.fold([s, f])
    assert run.run == RUN and run.routine == "market-open"
    assert run.started_at == s["at"] and run.ended_at == f["at"]
    assert run.outcome == "actions" and run.intents == ("en-20261013-XLK",)


def test_a_start_without_a_finish_is_an_unfinished_run():
    (run,) = rr.fold([start()])
    assert run.ended_at is None and run.outcome is None


def test_other_kinds_in_the_store_are_ignored():
    assert rr.fold([new_event("lease", "midday/1", op="acquire")]) == []


@pytest.mark.parametrize(
    "events, reason",
    [
        (lambda: [finish()], "no start"),
        (lambda: [start(), start()], "started twice"),
        (lambda: [start(), finish(), finish()], "finished twice"),
        (lambda: [start(), {**finish(), "writer": "midday-20261013T170000Z-ffffff"}], "writer"),
    ],
)
def test_fold_hard_fails_on_an_impossible_sequence(events, reason):
    with pytest.raises(rr.MalformedRunRecord, match=reason):
        rr.fold(events())


@pytest.mark.parametrize(
    "line",
    [
        lambda: {**start(), "extra": 1},
        lambda: {k: v for k, v in start().items() if k != "code_sha"},
        lambda: start(routine="lunch"),
        lambda: start(trigger="schedule"),  # cloud routines are not GitHub schedules
        lambda: start(
            routine="protection-monitor",
            trigger="cloud",
            run="protection-monitor-20261013T133000Z-a1b2c3",
        ),
        lambda: start(run="midday-20261013T133000Z-a1b2c3"),  # run id names another routine
        lambda: start(code_sha="abc"),
        lambda: start(rulebook_pinned="yes"),
        lambda: start(model_source="self-reported", model_id=None),
        lambda: start(
            model_source="self-reported", model_id="<your model id>"
        ),  # unfilled placeholder
        lambda: start(model_source="self-reported", model_id=""),
        lambda: start(model_source="unexposed", model_id=None),  # a model run with no model (#264)
        lambda: start(
            model_source="not-applicable", model_id=None
        ),  # only the monitor runs no model
        lambda: start(command_file="/etc/passwd"),
        lambda: finish(outcome="profit"),
        lambda: finish(outcome="no-trade", actions=["buy XLK 10"]),  # outcome contradicts lists
        lambda: finish(actions="buy XLK"),
        lambda: finish(actions=[""]),
        lambda: finish(intents=["XLK please"]),
        lambda: {**finish(), "op": "pause"},
    ],
)
def test_a_malformed_line_hard_fails(line):
    event = line()
    with pytest.raises(rr.MalformedRunRecord):
        rr.fold([start(), event] if event.get("op") == "finish" else [event])


@pytest.mark.parametrize(
    "lists, expected",
    [
        ({}, "no-trade"),
        ({"refusals": ["rule 8: 3 trades this week"]}, "refused"),
        ({"actions": ["tighten MU 7%"], "refusals": ["x"]}, "actions"),
        ({"incidents": ["push not on main"], "actions": ["buy XLK 10"]}, "incident"),
    ],
)
def test_outcome_is_derived_from_what_happened(lists, expected):
    assert rr.outcome_of(**{"actions": [], "refusals": [], "incidents": [], **lists}) == expected


# --- the writer: start and finish against a bare origin ------------------------

RULEBOOK = "# Rules\n- Active strategy version: v1.1\n"


def git(*args, cwd):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def checkout(tmp_path):
    """A routine's checkout of a bare origin holding a pinned rulebook and the
    instruction files, as a cloud routine sees after its sync."""
    import hashlib

    bare = tmp_path / "origin.git"
    git("init", "-q", "--bare", "-b", "main", str(bare), cwd=tmp_path)
    work = tmp_path / "work"
    git("init", "-q", "-b", "main", str(work), cwd=tmp_path)
    git("config", "user.name", "routine", cwd=work)
    git("config", "user.email", "routine@example.invalid", cwd=work)
    (work / "memory").mkdir()
    (work / "memory" / "TRADING-STRATEGY.md").write_text(RULEBOOK)
    (work / "docs").mkdir()
    pin = hashlib.sha256(RULEBOOK.encode()).hexdigest()
    (work / "docs" / "rulebook-pins.json").write_text(json.dumps({"v1.1": {"sha256": pin}}))
    (work / "routines").mkdir()
    (work / "routines" / "market-open.md").write_text("STEP 1 — trade\n")
    git("add", ".", cwd=work)
    git("commit", "-q", "-m", "seed main", cwd=work)
    git("remote", "add", "origin", str(bare), cwd=work)
    git("push", "-q", "origin", "HEAD:main", cwd=work)
    return work


def runs_on_origin(work):
    return rr.fold(StateStore(work).fetch().events)


def cli(work, *args, environ=None):
    return rr.main(["--repo", str(work), *args], environ={} if environ is None else environ)


def start_market_open(work, model="claude-opus-5", environ=None):
    """Start a cloud market-open run; model=None passes no --model."""
    return cli(
        work,
        "start",
        "--routine",
        "market-open",
        "--trigger",
        "cloud",
        "--command-file",
        "routines/market-open.md",
        *(() if model is None else ("--model", model)),
        environ=environ,
    )


def test_start_records_the_provenance_of_the_checkout(checkout, capsys):
    import hashlib

    assert start_market_open(checkout) == rr.EXIT_OK
    printed = json.loads(capsys.readouterr().out)
    (run,) = runs_on_origin(checkout)
    assert run.run == printed["run"] and run.ended_at is None
    s = run.start
    assert s["code_sha"] == git("rev-parse", "HEAD", cwd=checkout).strip()
    assert s["code_subject"] == "seed main" and s["code_dirty"] is False
    assert (s["rulebook_version"], s["rulebook_pinned"]) == ("v1.1", True)
    assert s["command_sha256"] == hashlib.sha256(b"STEP 1 \xe2\x80\x94 trade\n").hexdigest()
    assert (s["model_id"], s["model_source"]) == ("claude-opus-5", "self-reported")


def test_finish_closes_the_run_start_remembered(checkout):
    start_market_open(checkout)
    assert (
        cli(
            checkout,
            "finish",
            "--action",
            "buy XLK 10",
            "--refusal",
            "rule 8: MU",
            "--intent",
            "en-20261013-XLK",
        )
        == rr.EXIT_OK
    )
    (run,) = runs_on_origin(checkout)
    assert run.outcome == "actions" and run.actions == ("buy XLK 10",)
    assert run.refusals == ("rule 8: MU",) and run.intents == ("en-20261013-XLK",)
    # the run is done: a second finish has nothing to close
    assert cli(checkout, "finish") == rr.EXIT_USAGE


def test_a_finish_with_no_started_run_is_refused(checkout):
    assert cli(checkout, "finish") == rr.EXIT_USAGE
    assert runs_on_origin(checkout) == []


def test_an_unpinned_rulebook_is_recorded_as_unpinned_not_hidden(checkout):
    (checkout / "memory" / "TRADING-STRATEGY.md").write_text(RULEBOOK + "- rule 15\n")
    start_market_open(checkout)
    (run,) = runs_on_origin(checkout)
    assert run.start["rulebook_pinned"] is False and run.start["code_dirty"] is True


def test_a_run_finished_with_the_gate_incident_keeps_its_model_and_rulebook(checkout):
    """#264: the routine starts the record, the gate refuses, and the gate's
    failure branch finishes with the reason (the command the wiring tests
    below find in each gated copy). The finished run still names its model
    and rulebook version."""
    assert start_market_open(checkout, "claude-opus-5-5") == rr.EXIT_OK
    reason = "strategy version gate: STRATEGY_VERSION is unset; the approved version is v1.1"
    assert cli(checkout, "finish", "--incident", reason) == rr.EXIT_OK
    (run,) = runs_on_origin(checkout)
    assert (run.outcome, run.incidents) == ("incident", (reason,))
    assert (run.start["model_id"], run.start["model_source"]) == (
        "claude-opus-5-5",
        "self-reported",
    )
    assert (run.start["rulebook_version"], run.start["rulebook_pinned"]) == ("v1.1", True)


@pytest.mark.parametrize("routine", sorted(rr.CLAUDE_ROUTINES))
def test_a_model_run_that_names_no_model_is_refused_and_never_stored(checkout, routine, capsys):
    """#264: a Claude routine with neither --model nor ANTHROPIC_MODEL writes
    no start at all, rather than a start whose model id is null."""
    (checkout / "routines" / f"{routine}.md").write_text("STEP 1\n")
    assert (
        cli(
            checkout,
            "start",
            "--routine",
            routine,
            "--trigger",
            "cloud",
            "--command-file",
            f"routines/{routine}.md",
        )
        == rr.EXIT_USAGE
    )
    assert "--model" in json.loads(capsys.readouterr().err)["reason"]
    assert runs_on_origin(checkout) == []
    assert cli(checkout, "finish") == rr.EXIT_USAGE  # and remembers no run


@pytest.mark.parametrize("model", ["<your model id>", "", " "])
def test_a_placeholder_or_blank_model_id_is_refused(checkout, model):
    assert start_market_open(checkout, model) == rr.EXIT_USAGE
    assert runs_on_origin(checkout) == []


def test_model_from_the_environment_is_labelled_as_such(checkout):
    start_market_open(checkout, None, environ={"ANTHROPIC_MODEL": "claude-opus-5"})
    (run,) = runs_on_origin(checkout)
    assert run.start["model_source"] == "env:ANTHROPIC_MODEL"


def test_a_github_run_is_referenced_by_its_run_id(checkout):
    (checkout / ".github").mkdir()
    (checkout / ".github" / "monitor.yml").write_text("on: schedule\n")
    assert (
        cli(
            checkout,
            "start",
            "--routine",
            "protection-monitor",
            "--trigger",
            "schedule",
            "--command-file",
            ".github/monitor.yml",
            environ={"GITHUB_RUN_ID": "123", "GITHUB_RUN_ATTEMPT": "2"},
        )
        == rr.EXIT_OK
    )
    (run,) = runs_on_origin(checkout)
    assert run.start["host_ref"] == "github-actions:123/2"
    assert run.start["model_source"] == "not-applicable"


@pytest.mark.parametrize(
    "args",
    [
        ["--routine", "lunch", "--trigger", "cloud", "--command-file", "routines/market-open.md"],
        ["--routine", "market-open", "--trigger", "cloud", "--command-file", "routines/missing.md"],
        ["--routine", "market-open", "--trigger", "cloud", "--command-file", "../outside.md"],
        [
            "--routine",
            "market-open",
            "--trigger",
            "schedule",
            "--command-file",
            "routines/market-open.md",
        ],
        [
            "--routine",
            "protection-monitor",
            "--trigger",
            "schedule",
            "--command-file",
            "routines/market-open.md",
            "--model",
            "claude-opus-5",
        ],
    ],
)
def test_a_start_that_would_be_malformed_never_reaches_the_store(checkout, args):
    assert cli(checkout, "start", *args) == rr.EXIT_USAGE
    assert runs_on_origin(checkout) == []


def test_a_finish_that_would_be_malformed_never_reaches_the_store(checkout):
    start_market_open(checkout)
    assert cli(checkout, "finish", "--intent", "buy XLK") == rr.EXIT_USAGE
    (run,) = runs_on_origin(checkout)
    assert run.ended_at is None


def test_unreachable_store_fails_closed_and_remembers_no_run(checkout):
    git("remote", "set-url", "origin", str(checkout.parent / "gone.git"), cwd=checkout)
    assert start_market_open(checkout) == rr.EXIT_STORE_UNAVAILABLE
    git("remote", "set-url", "origin", str(checkout.parent / "origin.git"), cwd=checkout)
    assert cli(checkout, "finish") == rr.EXIT_USAGE


def test_a_corrupt_store_is_a_store_failure(checkout):
    (checkout / STATE_FILE).parent.mkdir()
    (checkout / STATE_FILE).write_text(encode(finish()))  # a finish with no start
    git("add", ".", cwd=checkout)
    git("commit", "-q", "-m", "corrupt", cwd=checkout)
    git("push", "-q", "origin", "HEAD:main", cwd=checkout)
    assert start_market_open(checkout) == rr.EXIT_STORE_UNAVAILABLE


# --- refusal inputs on the finish line (#255) -----------------------------------

from scripts import refusal_inputs as ri  # noqa: E402


def refusal_record(
    run=RUN, reason="stop_distance: entry fixed stop must be 9.5-10.5% below entry, got 10.72%"
):
    return ri.build(
        run=run,
        gate="validate_mutation",
        command="order",
        body={"symbol": "LLY", "qty": "11", "side": "buy"},
        reason=reason,
        reads=[(("quote", "LLY"), {"quote": {"ap": "1396.32", "t": "2026-10-29T13:43:55Z"}})],
    )


def pending(work, *lines):
    with open(work / ".git" / ri.PENDING, "a", encoding="utf-8") as fh:
        for line in lines:
            fh.write((line if isinstance(line, str) else json.dumps(line)) + "\n")


def started_run(work):
    return json.loads((work / ".git" / rr.CURRENT_RUN).read_text())["run"]


def test_finish_carries_the_refusal_inputs_its_gates_recorded(checkout):
    start_market_open(checkout)
    record = refusal_record(started_run(checkout))
    pending(checkout, record)
    assert cli(checkout, "finish", "--refusal", "BUY LLY 11: stop_distance 10.72%") == rr.EXIT_OK
    (run,) = runs_on_origin(checkout)
    assert run.refusals == ("BUY LLY 11: stop_distance 10.72%",)
    assert run.refusal_inputs == (record,)
    assert not (checkout / ".git" / ri.PENDING).exists()


def test_bad_or_foreign_pending_lines_never_stop_the_finish(checkout, capsys):
    start_market_open(checkout)
    own = refusal_record(started_run(checkout))
    pending(
        checkout,
        "{not json",
        {**own, "rules": ["no_such_rule"]},
        {**own, "gate": ["unhashable"]},
        refusal_record("midday-20261013T170000Z-ffffff"),
        own,
    )
    assert cli(checkout, "finish", "--refusal", "LLY refused") == rr.EXIT_OK
    (run,) = runs_on_origin(checkout)
    assert run.refusal_inputs == (own,)
    assert "skipped 4" in capsys.readouterr().err


def test_a_finish_line_from_before_refusal_inputs_still_folds():
    (run,) = rr.fold([start(), finish(outcome="refused", refusals=["rule 8: MU"])])
    assert run.refusal_inputs == ()


def test_a_stored_finish_with_malformed_refusal_inputs_hard_fails():
    bad = finish(outcome="refused", refusals=["x"], refusal_inputs=[{"run": RUN}])
    with pytest.raises(rr.MalformedRunRecord, match="refusal inputs"):
        rr.fold([start(), bad])


# --- the protection monitor's report -------------------------------------------


def report_file(tmp_path, report):
    path = tmp_path / "report.json"
    path.write_text(report if isinstance(report, str) else json.dumps(report))
    return path


def test_an_overlong_monitor_issue_is_cut_so_the_finish_still_lands(tmp_path):
    report = {
        "exit": 5,
        "results": [],
        "coverage": {"ok": False, "issues": ["x" * 2000]},
        "holds": [],
    }
    (issue, _) = rr.monitor_lists(report_file(tmp_path, report))["incidents"]
    assert len(issue) == rr.MAX_TEXT


def test_a_clean_monitor_run_with_nothing_due_is_no_trade(tmp_path):
    report = {
        "exit": 0,
        "results": [],
        "coverage": {"ok": True, "issues": []},
        "holds": [],
        "standing": [],
    }
    lists = rr.monitor_lists(report_file(tmp_path, report))
    assert lists == {"actions": [], "refusals": [], "incidents": []}


def test_monitor_actions_holds_and_issues_map_to_the_record(tmp_path):
    report = {
        "exit": 8,
        "results": [{"kind": "tighten", "symbol": "MU", "state": "unprotected", "exit": 8}],
        "coverage": {"ok": False, "issues": ["XLB uncovered: 412 held, 0 covered"]},
        "holds": ["XLP: HOLD fixed 80.10"],
        "standing": [],
    }
    lists = rr.monitor_lists(report_file(tmp_path, report))
    assert lists["actions"] == ["tighten MU -> unprotected"]
    assert lists["refusals"] == ["XLP: HOLD fixed 80.10"]
    assert lists["incidents"] == ["XLB uncovered: 412 held, 0 covered", "monitor exit 8"]


@pytest.mark.parametrize("content", [None, "", "{not json", "[]", '{"exit": "zero"}'])
def test_a_missing_or_unreadable_report_is_itself_the_incident(tmp_path, content):
    path = tmp_path / "absent.json" if content is None else report_file(tmp_path, content)
    lists = rr.monitor_lists(path)
    assert lists["actions"] == [] and len(lists["incidents"]) == 1
    assert "no readable report" in lists["incidents"][0]


def test_finish_from_a_monitor_report_closes_the_monitor_run(checkout, tmp_path):
    (checkout / "wf.yml").write_text("on: schedule\n")
    cli(
        checkout,
        "start",
        "--routine",
        "protection-monitor",
        "--trigger",
        "schedule",
        "--command-file",
        "wf.yml",
    )
    report = {"exit": 4, "state": "broker_state_unavailable", "adapter_exit": 4}
    assert (
        cli(checkout, "finish", "--monitor-report", str(report_file(tmp_path, report)))
        == rr.EXIT_OK
    )
    (run,) = runs_on_origin(checkout)
    assert run.outcome == "incident" and run.incidents == (
        "broker_state_unavailable",
        "monitor exit 4",
    )


# --- wiring: every routine and the monitor write a run record -------------------

from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
COPIES = [
    (r, trigger, path)
    for r in sorted(rr.CLAUDE_ROUTINES)
    for trigger, path in (("cloud", f"routines/{r}.md"), ("local", f".claude/commands/{r}.md"))
]


def local_flag(trigger: str) -> str:
    """Local copies write through the dedicated clone (ADR 0004 section 3)."""
    return "--local " if trigger == "local" else ""


def flat(path: str) -> str:
    """The instruction file with line continuations joined and whitespace collapsed."""
    return " ".join((REPO / path).read_text(encoding="utf-8").replace("\\\n", " ").split())


@pytest.mark.parametrize("routine, trigger, path", COPIES)
def test_every_routine_copy_starts_and_finishes_its_own_run_record(routine, trigger, path):
    text = flat(path)
    start_cmd = (
        f"python3 scripts/run_record.py {local_flag(trigger)}start "
        f"--routine {routine} --trigger {trigger} --command-file {path} --model"
    )
    assert start_cmd in text
    assert f"python3 scripts/run_record.py {local_flag(trigger)}finish" in text
    assert text.index(start_cmd) < text.rindex("scripts/run_record.py")


@pytest.mark.parametrize("routine, trigger, path", COPIES)
def test_no_routine_copy_runs_the_strategy_gate_before_its_run_record_starts(
    routine, trigger, path
):
    """#264: a run that stops at an early gate must already have
    recorded its model and rulebook version, so the start comes first."""
    text = flat(path)
    start_cmd = f"python3 scripts/run_record.py {local_flag(trigger)}start"
    if "scripts/strategy_version.py" in text:
        assert text.index(start_cmd) < text.index("scripts/strategy_version.py"), path


@pytest.mark.parametrize(
    "routine, trigger, path", [c for c in COPIES if c[0] in ("market-open", "midday")]
)
def test_a_run_the_strategy_gate_stops_finishes_its_run_record(routine, trigger, path):
    """2026-10-16: market-open and midday stopped at the gate and left no
    record. The gate's failure branch now finishes the started run."""
    text = flat(path)
    gate = "REASON=$(python3 scripts/strategy_version.py 2>&1) || {"
    assert text.count(gate) == 1, f"{path}: expected exactly one strategy gate"
    branch = text[text.index(gate) :].split("exit 1; }")[0]
    finish_cmd = (
        f"python3 scripts/run_record.py {local_flag(trigger)}finish "
        '--incident "strategy version gate:'
    )
    assert finish_cmd in branch, f"{path}: the gate stops without finishing the run record"


def test_the_monitor_workflow_starts_and_finishes_a_run_record():
    text = (REPO / ".github/workflows/protection-monitor.yml").read_text(encoding="utf-8")
    assert "run_record.py start --routine protection-monitor" in text
    assert "--command-file .github/workflows/protection-monitor.yml" in text
    assert "run_record.py finish --monitor-report" in text
    assert (
        text.index("run_record.py start")
        < text.index("scripts/protection_monitor.py")
        < text.index("run_record.py finish")
    )


READ_ONLY = ("pre-market", "daily-summary", "weekly-review")


@pytest.mark.parametrize("routine, trigger, path", [c for c in COPIES if c[0] in READ_ONLY])
def test_read_only_routines_report_unfinished_intents_in_their_run_record(routine, trigger, path):
    """ADR 0010 section 5: read-only routines never take the lease or recover;
    they pass non-terminal intents, stale leases and takeovers to finish."""
    text = flat(path)
    prefix = "TRADING_STATE_STORE=local " if trigger == "local" else ""
    status = f"STATUS_JSON=$({prefix}python3 scripts/coordinator.py status); STATUS_EXIT=$?"
    assert status in text
    assert text.index(status) < text.rindex("scripts/run_record.py")
    step = text[text.index(status) :]
    for incident in (
        '"unfinished intent <intent>',
        '"lease takeover <lease>',
        '"stale lease <lease>',
        '"state store unavailable: <reason>"',
        "Any other exit",
    ):
        assert incident in step, f"{path}: lacks {incident}"
    assert "coordinator.py recover" not in text
    assert "every STEP 2b incident" in text[text.rindex("LAST STEP") :]
