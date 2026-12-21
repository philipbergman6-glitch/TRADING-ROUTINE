"""Tests for scripts/build_brain_vault.py: the Fund Brain as an Obsidian vault.

The vault is generated from docs/brain/index.json and the source files it
points at, committed at docs/brain/vault/, and opened in Obsidian as a folder.
Seams: build(index) -> {path: text}; main(argv, root) for --check and write.
"""

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "build_brain_vault", REPO / "scripts" / "build_brain_vault.py"
)
bv = importlib.util.module_from_spec(spec)
sys.modules["build_brain_vault"] = bv
spec.loader.exec_module(bv)

WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")


@pytest.fixture(scope="module")
def index():
    return json.loads((REPO / "docs" / "brain" / "index.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def vault(index):
    return bv.build(index)


def targets(text):
    """Every wikilink target in `text`: the part before an alias or heading."""
    return [re.split(r"\\?\||#", m)[0] for m in WIKILINK.findall(text)]


def test_every_link_resolves_to_a_note(vault):
    notes = {p[: -len(".md")] for p in vault if p.endswith(".md")}
    dangling = sorted(
        {(p, t) for p, text in vault.items() if p.endswith(".md") for t in targets(text)}
        - {(p, t) for p, text in vault.items() for t in targets(text) if t in notes}
    )
    assert dangling == []
    assert "Home" in notes
    home = set(targets(vault["Home.md"]))
    for hub in ("Symbols", "Trades", "Days", "Weeks", "Runs", "Intents", "Refusals"):
        assert hub in home, hub


CHAIN = ("symbol", "trade", "day", "week", "run", "intent", "refusal")


def note_type(text):
    return re.search(r"^type: (\S+)$", text, re.MULTILINE).group(1)


def test_one_note_per_record_of_each_kind(index, vault):
    by_type = bv.counts(vault)
    trips = sum(len(r["round_trips"]) + len(r["open_lots"]) for r in index["symbols"].values())
    assert by_type["symbol"] == len(index["symbols"])
    assert by_type["trade"] == trips
    assert by_type["day"] == len(index["dates"])
    assert by_type["week"] == len(index["weeks"])
    assert by_type["run"] == len(index["runs"])
    assert by_type["intent"] == len(index["intents"])
    assert by_type["refusal"] == len(index["refusals"])
    assert by_type["adr"] == len(list((REPO / "docs" / "adr").glob("[0-9]*.md")))
    assert by_type["rulebook"] == 1 and by_type["home"] == 1
    for path, text in vault.items():
        if path.endswith(".md"):
            assert text.startswith("---\ntype: "), path
            assert f"tags:\n  - {note_type(text)}\n" in text, path


def test_a_closed_trade_links_idea_entry_exit_and_lesson_both_ways(vault):
    """PSX: bought 2026-10-02, trailing stop filled 2026-10-27 (memory/TRADE-LOG.md),
    reviewed in the week ending 2026-10-30."""
    trade = "trades/PSX-2026-10-02-to-2026-10-27"
    links = set(targets(vault[trade + ".md"]))
    for other in (
        "symbols/PSX",
        "days/2026-10-01",  # research naming PSX the day before entry
        "days/2026-10-02",
        "days/2026-10-27",
        "weeks/week-ending-2026-10-30",
    ):
        assert other in links, other
        assert trade in targets(vault[other + ".md"]), f"{other} does not link back"


def test_links_between_chain_notes_are_reciprocated(vault):
    kind = {p[:-3]: note_type(t) for p, t in vault.items() if p.endswith(".md")}
    out = {p: set(targets(vault[p + ".md"])) for p in kind}
    one_way = sorted(
        (a, b)
        for a in kind
        for b in out[a]
        if kind[a] in CHAIN and kind[b] in CHAIN and a not in out[b]
    )
    assert one_way == []


def test_no_generated_file_has_a_figure_the_scanner_flags(vault):
    from scripts import check_figures as cf

    for path, text in vault.items():
        assert cf.findings(cf.scan_text(f"docs/brain/vault/{path}", text)) == [], path
    # The EOD excerpt's day P&L is replaced; the trade table keeps P&L beside SPY.
    assert "**Day P&L:** [figure omitted]" in vault["days/2026-10-27.md"]
    assert "| 283.86 | +1.88% | -0.13% |" in vault["trades/PSX-2026-10-02-to-2026-10-27.md"]


def test_build_is_deterministic(index, vault):
    assert bv.build(json.loads(json.dumps(index))) == vault


def test_held_at_week_end_comes_from_fills_not_from_names_in_the_review(vault):
    """The review's 'Open Positions at Week End' section names PSX in prose
    after its table; PSX exited 2026-10-27 and was not held on 2026-10-30."""
    week = vault["weeks/week-ending-2026-10-30.md"]
    held = week.split("## Held at week end (from fills)")[1].split("##")[0]
    assert "PSX" not in held
    for sym in ("XLE", "XLP", "SLB", "TMO"):
        assert f"trades/{sym}-" in held, sym


@pytest.mark.golden
def test_check_reproduces_the_committed_vault(capsys):
    assert bv.main(["--check"]) == 0, capsys.readouterr().err


def test_write_deletes_stale_notes_and_check_reports_every_difference(vault, tmp_path):
    out = tmp_path / "vault"
    bv.write(vault, out)
    assert bv.check(vault, out) == []
    (out / "days" / "1999-01-01.md").write_text("old\n", encoding="utf-8")
    (out / "Home.md").write_text("edited\n", encoding="utf-8")
    (out / "Trades.md").unlink()
    assert bv.check(vault, out) == [
        "stale: days/1999-01-01.md",
        "missing: Trades.md",
        "differs: Home.md",
    ]
    bv.write(vault, out)
    assert bv.check(vault, out) == []
    assert not (out / "days" / "1999-01-01.md").exists()


def test_hard_fails_when_an_entry_is_not_at_its_indexed_line(index):
    bad = json.loads(json.dumps(index))
    entry = bad["entries"]["research/2026-10-27/pre-market-research/1"]
    entry["line"] += 1
    with pytest.raises(bv.ParseError, match="is not its header"):
        bv.build(bad)


def test_hard_fails_on_a_routine_without_a_prompt_or_script(index):
    bad = json.loads(json.dumps(index))
    next(iter(bad["runs"].values()))["routine"] = "night-shift"
    with pytest.raises(bv.ParseError, match="night-shift"):
        bv.build(bad)


def test_a_refusal_from_a_script_with_no_run_record_links_to_its_routine_note(index):
    # 2026-12-11: scripts/close_position.py, run by hand, refused an intent outside
    # any run; the index named the routine from the writer prefix, and the vault
    # had no note for it, so the build failed on a dangling link.
    ix = json.loads(json.dumps(index))
    r = next(r for r in ix["refusals"] if r["source"] == "intent")
    writer = "close_position-19990101T000000Z-00000"
    assert writer not in ix["runs"]
    r.update(run=writer, routine="close_position")
    vault = bv.build(ix)
    assert "routines/close_position.md" in vault
    notes = [t for p, t in vault.items() if p.startswith("refusals/") and writer in t]
    assert len(notes) == 1
    assert "[[routines/close_position" in notes[0]


def test_hard_fails_on_a_refusal_routine_without_a_prompt_or_script(index):
    bad = json.loads(json.dumps(index))
    bad["refusals"][0]["routine"] = "night-shift"
    with pytest.raises(bv.ParseError, match="'night-shift', which has no routines/night-shift.md"):
        bv.build(bad)


def test_unknown_flag_is_a_usage_error():
    assert bv.main(["--chek"]) == 2


def test_wired_into_the_eod_workflow_make_and_docs():
    wf = (REPO / ".github" / "workflows" / "dashboard.yml").read_text(encoding="utf-8")
    assert "python3 scripts/build_brain_vault.py\n" in wf
    assert "python3 scripts/build_brain_vault.py --check" in wf
    assert '"scripts/build_brain_vault.py"' in wf  # paths filter
    assert "git add -A docs/brain/vault" in wf
    assert "brain-vault:" in (REPO / "Makefile").read_text(encoding="utf-8")
    readme = (REPO / "docs" / "brain" / "README.md").read_text(encoding="utf-8")
    assert "Open folder as vault" in readme and "docs/brain/vault" in readme
    assert "build_brain_vault.py" in (REPO / "AGENTS.md").read_text(encoding="utf-8")
