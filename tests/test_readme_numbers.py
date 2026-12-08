"""README numbers: computed from committed files, never typed (#252)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from scripts import performance
from scripts import readme_numbers as rn

ROOT = Path(__file__).resolve().parent.parent


def spec(rows: list[str]) -> str:
    return "\n".join(
        [
            "## 2. v1",
            "### 2.1 Rules and who enforces each (v1.3)",
            "",
            "| # | Rule | Enforced by | Where | Record |",
            "|---|---|---|---|---|",
            *rows,
            "",
            "### 2.2 Universe",
            "| 1 | not a rule row | Engine | x | y |",
        ]
    )


def rows(classes: dict[int, str]) -> list[str]:
    return [f"| {n} | rule {n} | {cls} | file | ok |" for n, cls in classes.items()]


def test_rules_in_code_counts_engine_script_and_monitor_but_not_judgement_or_advisory():
    classes = {n: "Engine" for n in range(1, 15)}
    classes |= {
        2: "Engine (upper); Script (lower)",
        4: "Monitor (coverage)",
        9: "Judgement",
        11: "Judgement",
        12: "Advisory",
    }

    assert rn.rules_in_code(spec(rows(classes))) == (11, 14)


def test_rules_in_code_hard_fails_on_a_missing_or_repeated_rule():
    with pytest.raises(rn.SourceError, match="expected 1..14"):
        rn.rules_in_code(spec(rows({n: "Engine" for n in range(1, 14)})))
    with pytest.raises(rn.SourceError, match="appears twice"):
        rn.rules_in_code(
            spec(rows({n: "Engine" for n in range(1, 15)}) + ["| 3 | again | Engine | f | ok |"])
        )
    with pytest.raises(rn.SourceError, match="no '### 2.1 ' section"):
        rn.rules_in_code("## nothing here")


def test_the_committed_spec_puts_12_of_14_rules_in_code():
    # Rules 9 and 11 are Judgement (ADR 0015); every other row names code.
    assert rn.rules_in_code((ROOT / "docs" / "STRATEGY-SPEC.md").read_text(encoding="utf-8")) == (
        12,
        14,
    )


def test_run_counts_split_the_models_refusals_from_the_monitors():
    c = rn.run_counts(ROOT / "state" / "events.jsonl")

    assert c.runs_from == "2026-10-12" and c.runs_through >= "2026-12-06"
    assert c.runs >= 220 and c.refusals >= 56 and c.refusals_model >= 27
    assert c.refusals - c.refusals_model >= 29


def numbers(**kw) -> rn.Numbers:
    base = dict(
        since="2026-04-27",
        rules_in_code=12,
        rules_total=14,
        runs=220,
        runs_from="2026-10-12",
        runs_through="2026-12-06",
        refusals=56,
        refusals_model=27,
        tests=1137,
        tests_postgres=21,
    )
    return rn.Numbers(**(base | kw))


def test_render_shows_the_four_numbers_between_the_markers():
    block = rn.render(numbers())

    assert block.startswith(rn.START) and block.endswith(rn.END)
    assert (
        "| 2026-04-27 | 12 of 14 | 56 in 220 runs, **27 of them on the model's own proposals** | 1,137 |"
        in block
    )
    assert "the other 29 refusals are the protection monitor's" in block


def test_splice_replaces_only_the_block_and_hard_fails_without_markers():
    readme = f"# Title\n\n{rn.START}\nold\n{rn.END}\n\nrest\n"

    assert rn.splice(readme, "NEW") == "# Title\n\nNEW\n\nrest\n"
    with pytest.raises(rn.SourceError, match="markers"):
        rn.splice("# no markers", "NEW")
    with pytest.raises(rn.SourceError, match="markers"):
        rn.splice(readme + rn.START, "NEW")


def test_check_flags_a_stale_block_and_write_fixes_it(tmp_path, monkeypatch, capsys):
    readme = tmp_path / "README.md"
    readme.write_text(
        f"top\n{rn.START}\n| hand-typed | 979 |\n{rn.END}\n\n## Results\n"
        f"{rn.RETURNS_START}\n| Bot | +9.99% |\n{rn.RETURNS_END}\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(rn, "README", readme)
    monkeypatch.setattr(rn, "compute", lambda root=rn.ROOT: numbers())

    assert rn.main(["--check"]) == rn.EXIT_STALE
    assert rn.main(["--write"]) == rn.EXIT_OK
    assert rn.main(["--check"]) == rn.EXIT_OK
    text = readme.read_text(encoding="utf-8")
    assert "979" not in text and "+9.99%" not in text and "| Bot, broker equity |" in text


def test_a_source_failure_exits_2(tmp_path, monkeypatch, capsys):
    def broken(root=rn.ROOT):
        raise rn.SourceError("spec section 2.1 lists rules [1], expected 1..14")

    monkeypatch.setattr(rn, "compute", broken)

    assert rn.main(["--check"]) == rn.EXIT_SOURCE
    assert "expected 1..14" in capsys.readouterr().err


def test_readme_carries_the_generated_block_once():
    text = (ROOT / "README.md").read_text(encoding="utf-8")

    assert text.count(rn.START) == 1 and text.count(rn.END) == 1


def test_test_count_refuses_a_collection_that_skipped_a_module(monkeypatch):
    out = (
        "tests/test_a.py::test_x\n\n=== short test summary info ===\n"
        "SKIPPED [1] tests/test_ledger.py:25: psycopg not installed\n1125/1126 tests collected (1 deselected) in 0.1s\n"
    )
    monkeypatch.setattr(
        rn.subprocess, "run", lambda *a, **k: rn.subprocess.CompletedProcess(a, 0, out, "")
    )

    with pytest.raises(rn.SourceError, match="skipped at collection"):
        rn.collected_tests()


def test_test_count_reads_pytests_summary_line(monkeypatch):
    out = "tests/test_a.py::test_x\n\n1116/1137 tests collected (21 deselected) in 0.5s\n"
    monkeypatch.setattr(
        rn.subprocess, "run", lambda *a, **k: rn.subprocess.CompletedProcess(a, 0, out, "")
    )

    assert rn.collected_tests() == (1137, 21)


def test_test_count_turns_a_hung_collection_into_a_source_error(monkeypatch):
    def hang(*a, **k):
        raise rn.subprocess.TimeoutExpired(a, 300)

    monkeypatch.setattr(rn.subprocess, "run", hang)

    with pytest.raises(rn.SourceError, match="did not run"):
        rn.collected_tests()


# ---- returns table (scripts/performance.py over data/broker/) -------------


@pytest.mark.golden
def test_readme_returns_block_is_the_scripts_output_from_the_committed_records():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    block = rn.returns_block(performance.load_records())

    assert text.count(rn.RETURNS_START) == 1 and block in text, (
        "README returns table is stale: run python3 scripts/readme_numbers.py --write"
    )
    assert "| Bot, broker equity | +3.28% |" in block and "| SPY, total return | +7.04% |" in block


DAYS = [date(2026, 4, 27), date(2026, 4, 28), date(2026, 4, 29), date(2026, 4, 30)]


def synthetic(equity: list[str], spy: list[str]) -> performance.Records:
    fills, flows = performance.parse_activities(
        [{"id": "j", "activity_type": "JNLC", "date": "2026-04-17", "net_amount": equity[0]}]
    )
    closes = dict(zip(DAYS, map(Decimal, spy), strict=True))
    return performance.Records(
        dict(zip(DAYS, map(Decimal, equity), strict=True)),
        closes,
        dict(closes),
        fills,
        flows,
        date(2026, 5, 1),
    )


def test_returns_block_states_the_gap_and_refuses_an_edge_claim_under_30_trades(monkeypatch):
    monkeypatch.setattr(performance, "RESEARCH_0006_END", DAYS[2])
    block = rn.returns_block(
        synthetic(["1000", "1010", "1050", "1020"], ["100", "100", "101", "103"])
    )

    assert "| From the 2026-04-27 close to | 2026-04-29 close | 2026-04-30 close |" in block
    assert (
        "The bot beat SPY by 4.00 pp to 2026-04-29 and trailed SPY by 1.00 pp to 2026-04-30."
        in block
    )
    assert (
        "With 0 closed round trips, fewer than 30, neither figure supports a claim of edge either way."
        in block
    )
    assert "| Worst closed round trip | none closed | none closed |" in block


def test_returns_block_turns_a_record_problem_into_a_source_error(monkeypatch):
    monkeypatch.setattr(performance, "RESEARCH_0006_END", date(2026, 9, 18))
    with pytest.raises(rn.SourceError, match="performance records: .*past the records"):
        rn.returns_block(synthetic(["1000", "1010", "1050", "1020"], ["100", "100", "101", "103"]))


BLOCK_PSYCOPG = (
    "import sys; sys.modules['psycopg'] = None; import pytest; "
    "sys.exit(pytest.main(['--collect-only', '-q', '-rs', '-m', 'not integration', "
    "'-p', 'no:cacheprovider']))"
)


def test_the_test_count_needs_no_ledger_extra():
    """`--check` must pass in a clone set up with `uv sync --locked --extra dev` (#314, DS4):
    with psycopg unimportable, collection skips no module and counts the same tests."""
    import subprocess
    import sys

    done = subprocess.run(
        [sys.executable, "-c", BLOCK_PSYCOPG],
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=300,
    )
    m = rn.COLLECTED.search(done.stdout)

    assert done.returncode == 0 and m, done.stdout[-500:] + done.stderr[-500:]
    assert "SKIPPED" not in done.stdout
    assert (int(m.group(2)), int(m.group(3))) == rn.collected_tests()
