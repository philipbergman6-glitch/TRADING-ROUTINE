"""Run records (ADR 0012): one start and one finish line per run in the
committed state store, folded into runs; anything malformed hard-fails."""

import hashlib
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
        == rr.EXIT_NO_PROVENANCE
    )
    assert "--model" in capsys.readouterr().err
    assert runs_on_origin(checkout) == []
    assert cli(checkout, "finish") == rr.EXIT_USAGE  # and remembers no run


@pytest.mark.parametrize("model", ["<your model id>", "", " "])
def test_a_placeholder_or_blank_model_id_is_refused(checkout, model):
    assert start_market_open(checkout, model) == rr.EXIT_NO_PROVENANCE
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
    assert cli(checkout, "start", *args) == rr.EXIT_NO_PROVENANCE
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


# --- provenance through a store outage (#315) -----------------------------------
#
# 2026-11-03: the daily summary's run-record start hit a store fetch timeout,
# the routine carried on (it makes no broker mutation), and its EOD entry said
# only "Run record unavailable (store fetch timed out; alert emailed)". The
# model and rulebook version of that run were lost. These tests replay that
# failure and check the provenance reaches the dated log instead.

EOD_ENTRY = """
### Nov 03 — EOD Snapshot (Day 136, Tuesday)
**Portfolio:** $104,569.69 | **Cash:** $22,311.20 (21.34%) | **Day P&L:** -$203.28 (-0.19%) | **Phase P&L:** +$4,569.69 (+4.57%)

**Notes:** Quiet session. Run record unavailable (store fetch timed out; alert emailed).
"""


def fetch_times_out(self):
    raise rr.StoreUnavailable(
        "fetch origin/main failed: Command '['git', 'fetch']' timed out after 60 seconds"
    )


def start_daily_summary(work, model="claude-opus-5-5"):
    (work / "routines" / "daily-summary.md").write_text("STEP 4 — EOD snapshot\n")
    return cli(
        work,
        "start",
        "--routine",
        "daily-summary",
        "--trigger",
        "cloud",
        "--command-file",
        "routines/daily-summary.md",
        "--model",
        model,
    )


def test_a_store_fetch_timeout_leaves_the_runs_provenance_for_its_log(
    checkout, monkeypatch, capsys
):
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    assert start_daily_summary(checkout) == rr.EXIT_STORE_UNAVAILABLE
    out = capsys.readouterr().out.strip()
    assert out.startswith(rr.PROVENANCE_LABEL)
    monkeypatch.undo()
    assert runs_on_origin(checkout) == []  # no record: the store never saw the run

    (owed,) = rr.parse_provenance(out)
    assert (owed["model_id"], owed["model_source"]) == ("claude-opus-5-5", "self-reported")
    assert (owed["rulebook_version"], owed["rulebook_pinned"]) == ("v1.1", True)
    assert owed["rulebook_sha256"] == hashlib.sha256(RULEBOOK.encode()).hexdigest()
    assert owed["command_file"] == "routines/daily-summary.md"
    assert owed["code_sha"] == git("rev-parse", "HEAD", cwd=checkout).strip()

    # The same start against a reachable store stores exactly these fields.
    assert start_daily_summary(checkout) == rr.EXIT_OK
    (run,) = runs_on_origin(checkout)
    assert {k: run.start[k] for k in rr.PROVENANCE_FIELDS if k != "run"} == {
        k: v for k, v in owed.items() if k != "run"
    }


def test_the_provenance_gate_refuses_the_log_until_the_entry_carries_the_line(
    checkout, monkeypatch, capsys
):
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    start_daily_summary(checkout)
    line = capsys.readouterr().out.strip()

    # The 11-03 entry as written: no provenance, so the gate refuses it and
    # prints the line again for the routine to paste.
    assert gate(checkout, log) == rr.EXIT_PROVENANCE_MISSING
    assert capsys.readouterr().out.strip() == line

    log.write_text(EOD_ENTRY + line + "\n")
    assert gate(checkout, log) == rr.EXIT_OK
    (read_back,) = rr.parse_provenance(log.read_text())
    assert read_back["model_id"] == "claude-opus-5-5"
    assert read_back["rulebook_version"] == "v1.1"


def test_the_provenance_line_leaves_the_entry_machine_readable():
    """The EOD entry still parses for the brain index (the log-format gate),
    and the line names no ticker the index would attach to the entry."""
    from scripts import build_brain_index as bbi

    run = "daily-summary-20261103T200500Z-0a1b2c"
    line = rr.provenance_line(
        start(run, routine="daily-summary", command_file="routines/daily-summary.md")
    )
    symbols = {"F", "T", "Z", "XLP", "LLY"}
    (plain,) = bbi.parse_log(EOD_ENTRY, "trade", symbols)
    (with_line,) = bbi.parse_log(EOD_ENTRY + line + "\n", "trade", symbols)
    assert {**with_line, "symbols": plain["symbols"]} == plain
    assert set(with_line["symbols"]) <= set(plain["symbols"]) | {"T", "Z"}


def test_a_stored_start_owes_no_provenance_and_clears_an_earlier_owed_line(
    checkout, monkeypatch, capsys
):
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    start_daily_summary(checkout)
    monkeypatch.undo()
    assert gate(checkout, log) == rr.EXIT_PROVENANCE_MISSING
    capsys.readouterr()
    assert start_daily_summary(checkout) == rr.EXIT_OK
    assert gate(checkout, log) == rr.EXIT_OK


def test_an_unreachable_origin_also_leaves_the_provenance(checkout, capsys):
    git("remote", "set-url", "origin", str(checkout.parent / "gone.git"), cwd=checkout)
    assert start_market_open(checkout) == rr.EXIT_STORE_UNAVAILABLE
    (owed,) = rr.parse_provenance(capsys.readouterr().out)
    assert owed["routine"] == "market-open" and owed["model_id"] == "claude-opus-5"


def gate(work, log, routine="daily-summary"):
    return cli(work, "provenance", "--routine", routine, "--in", str(log))


@pytest.mark.parametrize(
    "breaks",
    ["placeholder model", "no model", "unreadable rulebook", "missing command file"],
)
def test_a_start_refused_before_its_provenance_is_known_stops_the_run(
    checkout, monkeypatch, capsys, breaks
):
    """PL8 forward: a failed start that leaves no provenance line exits 4, so
    the routine STOPs, and the gate refuses its commit even if it carried on.
    Nothing half-known is offered as provenance."""
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    model = "claude-opus-5-5"
    if breaks == "placeholder model":
        model = "<your model id>"
    elif breaks == "unreadable rulebook":
        (checkout / "docs" / "rulebook-pins.json").write_text("{not json")
    elif breaks == "missing command file":
        monkeypatch.setattr(rr, "_sha256", lambda path: (_ for _ in ()).throw(rr.Usage("gone")))
    args = ["start", "--routine", "daily-summary", "--trigger", "cloud"]
    args += ["--command-file", "routines/daily-summary.md"]
    (checkout / "routines" / "daily-summary.md").write_text("STEP 4 — EOD snapshot\n")
    if breaks != "no model":
        args += ["--model", model]
    assert cli(checkout, *args) == rr.EXIT_NO_PROVENANCE
    out, err = capsys.readouterr()
    assert out == ""
    assert json.loads(err.strip().splitlines()[-1])["state"] == "no_provenance"
    assert runs_on_origin(checkout) == []
    assert gate(checkout, log) == rr.EXIT_NO_PROVENANCE
    assert gate(checkout, log) == rr.EXIT_NO_PROVENANCE  # pasting nothing never satisfies it


def test_a_failed_start_forgets_the_run_an_earlier_start_stored(checkout, capsys):
    """An earlier run's stored start is not this run's provenance: a start
    that fails before its own is known leaves the gate nothing to accept."""
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    assert start_daily_summary(checkout) == rr.EXIT_OK
    assert gate(checkout, log) == rr.EXIT_OK
    assert start_daily_summary(checkout, "<your model id>") == rr.EXIT_NO_PROVENANCE
    assert gate(checkout, log) == rr.EXIT_NO_PROVENANCE
    assert cli(checkout, "finish") == rr.EXIT_USAGE  # and no run to finish
    (run,) = runs_on_origin(checkout)
    assert run.outcome is None  # the earlier run stays unfinished, never this one's


def test_the_gate_refuses_a_run_that_never_started(checkout, capsys):
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    assert gate(checkout, log) == rr.EXIT_NO_PROVENANCE
    assert "never ran" in capsys.readouterr().err


def test_the_gate_accepts_only_this_routines_provenance(checkout, monkeypatch, capsys):
    """A stored start or an owed line of another routine is not this run's."""
    log = checkout / "memory" / "RESEARCH-LOG.md"
    log.write_text(EOD_ENTRY)
    assert start_daily_summary(checkout) == rr.EXIT_OK
    assert gate(checkout, log, "pre-market") == rr.EXIT_NO_PROVENANCE
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    assert start_daily_summary(checkout) == rr.EXIT_STORE_UNAVAILABLE
    line = capsys.readouterr().out.strip()
    log.write_text(EOD_ENTRY + line + "\n")
    assert gate(checkout, log, "pre-market") == rr.EXIT_NO_PROVENANCE
    assert gate(checkout, log) == rr.EXIT_OK


def test_the_gate_refuses_an_earlier_unfinished_start_of_the_same_routine(checkout):
    """A run that skipped its start must not pass on a run file an earlier run
    of the same routine left behind when its finish never ran."""
    from datetime import datetime, timedelta, timezone

    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    assert start_daily_summary(checkout) == rr.EXIT_OK
    now = datetime.now(timezone.utc)
    assert rr.check_provenance(checkout, log, "daily-summary", now) is None
    later = now + timedelta(hours=rr.MAX_RUN_AGE_HOURS, minutes=1)
    with pytest.raises(rr.NoProvenance, match="another run's"):
        rr.check_provenance(checkout, log, "daily-summary", later)


@pytest.mark.parametrize(
    "args",
    [
        ["--routine", "daily-summary", "--trigger", "cloud"],  # no --command-file
        ["--routine", "daily-summary", "--command-file", "routines/daily-summary.md"],
        ["--routine", "daily-summary", "--trigger", "cloud", "--bogus", "x"],
    ],
)
def test_a_start_call_argparse_refuses_also_exits_no_provenance(checkout, capsys, args):
    """A misspelt or incomplete start call is as unprovenanced as a missing
    model: exit 4, never the 2 a read-only routine may carry on through."""
    with pytest.raises(SystemExit) as exited:
        cli(checkout, "start", *args)
    assert exited.value.code == rr.EXIT_NO_PROVENANCE
    assert json.loads(capsys.readouterr().err.strip().splitlines()[-1])["state"] == "no_provenance"


def test_an_owed_file_that_holds_no_provenance_line_is_a_usage_error(checkout, monkeypatch):
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    start_daily_summary(checkout)
    git_dir = Path(git("rev-parse", "--absolute-git-dir", cwd=checkout).strip())
    (git_dir / rr.UNRECORDED_RUN).write_text("not a provenance line\n")
    assert gate(checkout, log) == rr.EXIT_USAGE


def test_the_gate_names_a_model_routine(checkout):
    log = checkout / "memory" / "TRADE-LOG.md"
    log.write_text(EOD_ENTRY)
    assert gate(checkout, log, "protection-monitor") == rr.EXIT_USAGE


def test_the_provenance_gate_hard_fails_on_an_unreadable_log(checkout, monkeypatch):
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    start_daily_summary(checkout)
    missing = checkout / "memory" / "NO-SUCH-LOG.md"
    assert gate(checkout, missing) == rr.EXIT_USAGE


def test_a_local_store_that_fails_to_open_still_leaves_this_runs_provenance(
    checkout, monkeypatch, capsys
):
    """The local copies start with --local: the dedicated clone can fail to
    open before any fetch. An earlier run's owed line is never the one printed."""
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    start_daily_summary(checkout)
    earlier = capsys.readouterr().out.strip()

    def clone_fails(*args, **kwargs):
        raise rr.StoreUnavailable("local clone: no origin")

    monkeypatch.setattr(rr, "local_store", clone_fails)
    (checkout / "routines" / "pre-market.md").write_text("STEP 4 — research\n")
    args = ("--local", "start", "--routine", "pre-market", "--trigger", "local")
    args += ("--command-file", "routines/pre-market.md", "--model", "claude-opus-5-5")
    assert cli(checkout, *args) == rr.EXIT_STORE_UNAVAILABLE
    printed = capsys.readouterr().out.strip()
    (owed,) = rr.parse_provenance(printed)
    assert printed != earlier and owed["routine"] == "pre-market"
    assert owed["trigger"] == "local" and owed["model_id"] == "claude-opus-5-5"


def test_the_line_counts_only_in_the_last_entry(checkout, monkeypatch, capsys):
    log = checkout / "memory" / "TRADE-LOG.md"
    monkeypatch.setattr(rr.StateStore, "fetch", fetch_times_out)
    start_daily_summary(checkout)
    line = capsys.readouterr().out.strip()
    log.write_text(EOD_ENTRY + line + "\n\n### 2026-11-04 — Market-Open\nNo trades.\n")
    assert gate(checkout, log) == rr.EXIT_PROVENANCE_MISSING


@pytest.mark.parametrize("log", ["research", "trade", "weekly"])
def test_every_log_parser_reads_the_real_log_the_same_with_the_line_appended(log):
    """The three logs a routine may carry on into, read by the brain index and
    the dashboard: appending the line changes none of their parsed content,
    except that a research entry's free-text Decision excerpt (its last
    section) quotes it. No symbol, idea or decision ticker changes."""
    from scripts import build_brain_index as bbi
    from scripts import build_dashboard_data as bdd

    line = rr.provenance_line(start())
    name = {"research": "RESEARCH-LOG", "trade": "TRADE-LOG", "weekly": "WEEKLY-REVIEW"}[log]
    text = (REPO / "memory" / f"{name}.md").read_text(encoding="utf-8")
    symbols = set(bbi.read_sectors())
    if log == "weekly":
        parsers = [lambda t: bbi.parse_weeks(t, symbols), bdd.parse_weekly_review]
    elif log == "trade":
        parsers = [lambda t: bbi.parse_log(t, "trade", symbols), bdd.parse_trade_log]
    else:

        def research(t):
            entries = bbi.parse_log(t, "research", symbols)
            entries[-1].pop("decision_text")
            return entries

        parsers = [research]
    for parse in parsers:
        assert parse(text + "\n" + line + "\n") == parse(text)


GOOD_LINE = rr.provenance_line(start())


@pytest.mark.parametrize(
    "bad",
    [
        GOOD_LINE.replace("model_id=claude-opus-5", "model_id=<your"),
        GOOD_LINE.replace("rulebook_version=v1.1", "rulebook_version=latest"),
        GOOD_LINE.replace("rulebook_pinned=true", "rulebook_pinned=yes"),
        GOOD_LINE.replace(" command_sha256=" + "b" * 64, ""),
        GOOD_LINE.replace("`run=", "`model_id=x run="),
        GOOD_LINE.replace("run=market-open", "run=market_open"),
        GOOD_LINE.replace("model_source=self-reported", "model_source=guessed"),
    ],
)
def test_a_malformed_provenance_line_hard_fails(bad):
    with pytest.raises(rr.MalformedRunRecord):
        rr.parse_provenance(bad)


def test_a_provenance_line_round_trips_every_field():
    line = start(code_dirty=True, rulebook_pinned=False)
    (back,) = rr.parse_provenance(f"text\n{rr.provenance_line(line)}\nmore")
    assert back == {k: line[k] for k in rr.PROVENANCE_FIELDS}


CONTINUES = {
    "pre-market": "memory/RESEARCH-LOG.md",
    "daily-summary": "memory/TRADE-LOG.md",
    "weekly-review": "memory/WEEKLY-REVIEW.md",
}


def failed_start_branch(text: str) -> str:
    """What a routine copy says to do when its run-record start exits non-zero."""
    branch = text[text.index("(no environment variable exposes it).") :]
    return branch[: branch.index("If the run STOPs")]


@pytest.mark.parametrize("routine, trigger, path", [c for c in COPIES if c[0] in CONTINUES])
def test_a_routine_that_continues_without_a_record_logs_its_provenance(routine, trigger, path):
    """Each copy that carries on through a failed start pastes the printed
    provenance line into its dated entry, and gates its log on it next to
    the log-format gate, before any commit."""
    text = flat(path)
    failed = failed_start_branch(text)
    # PL8 forward: only a start that printed its provenance line carries on.
    no_provenance, carries_on = failed.split("Exit 10 (store unavailable) or 2")
    assert no_provenance.startswith(
        f"(no environment variable exposes it). Exit {rr.EXIT_NO_PROVENANCE} = no provenance"
    )
    assert "any failed start that printed no provenance line" in no_provenance
    assert "and STOP: no log entry, no commit" in no_provenance
    assert carries_on.startswith(" (store refused the line) WITH that line printed")
    assert "continue without a record" in carries_on
    assert f'paste the "{rr.PROVENANCE_LABEL}" line it printed, verbatim' in carries_on
    gate = f"python3 scripts/run_record.py provenance --routine {routine} --in {CONTINUES[routine]}"
    assert text.count(gate) == 1, path
    (gate_note,) = [
        line for line in (REPO / path).read_text(encoding="utf-8").splitlines() if gate in line
    ]
    assert f"exit {rr.EXIT_NO_PROVENANCE} = this run's model and rulebook" in gate_note
    assert "STOP" in gate_note.split(f"exit {rr.EXIT_NO_PROVENANCE} =")[1]
    parse = "python3 scripts/build_brain_index.py --parse"
    assert text.index(parse) < text.index(gate)
    if "git commit" in text:
        assert text.index(gate) < text.index("git commit")


@pytest.mark.parametrize("routine, trigger, path", [c for c in COPIES if c[0] not in CONTINUES])
def test_a_routine_that_stops_without_a_record_mails_its_provenance(routine, trigger, path):
    """market-open and midday never continue without a record: no broker
    mutation, no log entry. The alert carries the provenance line."""
    assert set(rr.CLAUDE_ROUTINES) - set(CONTINUES) == {"market-open", "midday"}
    text = flat(path)
    failed = failed_start_branch(text)
    assert "continue without a record" not in failed
    assert f"{rr.EXIT_NO_PROVENANCE} = no provenance" in failed
    assert "and STOP" in failed and f'"{rr.PROVENANCE_LABEL}" line it printed' in failed
