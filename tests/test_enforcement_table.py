"""Every rule in the rulebook has an owner in the v1 enforcement table (#107).

The table in docs/STRATEGY-SPEC.md section 2.1 is the contract for who
enforces what. A rule added to memory/TRADING-STRATEGY.md without a row is a
standing intention with no mechanism, which is how rule 14 entered unowned.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
RULEBOOK = REPO / "memory" / "TRADING-STRATEGY.md"
SPEC = REPO / "docs" / "STRATEGY-SPEC.md"
CLASSES = ("Engine", "Script", "Monitor", "Judgement", "Advisory")


def _section(text: str, start: str, end: str) -> str:
    return text[text.index(start) : text.index(end, text.index(start))]


def rulebook_rules(text: str) -> set[int]:
    core = _section(text, "## Core Rules", "\n## ")
    return {int(n) for n in re.findall(r"^(\d+)\. ", core, re.MULTILINE)}


def table_rows(text: str) -> dict[str, list[str]]:
    """Section 2.1 rows keyed by the # cell ("1".."14", "checklist")."""
    table = _section(text, "### 2.1 ", "\n### ")
    rows: dict[str, list[str]] = {}
    for line in table.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or cells[0] in ("#", "") or set(cells[0]) <= {"-"}:
            continue
        if cells[0] in rows:
            raise AssertionError(f"duplicate row {cells[0]}")
        rows[cells[0]] = cells
    return rows


def test_every_rulebook_rule_has_a_row() -> None:
    rules = rulebook_rules(RULEBOOK.read_text())
    rows = table_rows(SPEC.read_text())
    assert rules, "no numbered rules found under ## Core Rules"
    assert {str(n) for n in rules} | {"checklist"} == set(rows)


@pytest.mark.parametrize("key,cells", sorted(table_rows(SPEC.read_text()).items()))
def test_each_row_names_a_class_and_an_enforcing_file(key: str, cells: list[str]) -> None:
    _, _, owner_class, enforced_by, *_ = cells
    assert any(c in owner_class for c in CLASSES), (
        f"row {key}: no enforcement class in {owner_class!r}"
    )
    paths = re.findall(r"`([\w./-]+\.(?:py|md|json|yml))", enforced_by)
    assert paths, f"row {key}: names no enforcing file"
    for path in paths:
        assert (REPO / path).exists(), f"row {key}: {path} does not exist"


def test_a_rule_without_a_row_is_caught() -> None:
    text = RULEBOOK.read_text().replace(
        "## Entry Checklist", "15. A new rule\n\n## Entry Checklist"
    )
    assert rulebook_rules(text) - {int(k) for k in table_rows(SPEC.read_text()) if k.isdigit()} == {
        15
    }


BUY_PATHS = (
    REPO / "routines" / "market-open.md",
    REPO / ".claude" / "commands" / "market-open.md",
    REPO / ".claude" / "commands" / "trade.md",
)


@pytest.mark.parametrize("path", BUY_PATHS, ids=lambda p: str(p.relative_to(REPO)))
def test_buy_paths_check_rules_10_and_14_before_validating(path: Path) -> None:
    text = path.read_text()
    validate = text.index("validate_order.py --symbol SYM --qty N --side buy")
    assert text.index("blotter.py --sector-streaks") < validate, (
        "rule 10 is Script: computed before the buy"
    )
    assert text.index("Composition waiver") < validate, (
        "rule 14: a broad ETF needs a recorded waiver"
    )


@pytest.mark.parametrize("path", BUY_PATHS, ids=lambda p: str(p.relative_to(REPO)))
def test_buy_paths_pass_the_composition_waiver_to_both_calls(path: Path) -> None:
    # Rule 14 is Engine (#136): the alpaca.sh gate reads the waiver back from
    # the entry intent, so a waiver given only to validate_order.py is refused.
    text = path.read_text()
    assert "Rule 14 (Engine)" in text and "Advisory until #136" not in text
    start = text.index("validate_order.py --symbol SYM --qty N --side buy")
    validate = text[start : text.index("VALIDATE_EXIT=$?", start)]
    entry = next(line for line in text.splitlines() if "submit_entry.py --symbol SYM" in line)
    for name, call in (("validate_order.py", validate), ("submit_entry.py", entry)):
        assert "--composition-waiver" in call or "WAIVER_ARGS" in call, (
            f"{name} buy call carries no waiver"
        )


@pytest.mark.parametrize(
    "path",
    (REPO / "routines" / "pre-market.md", REPO / ".claude" / "commands" / "pre-market.md"),
    ids=lambda p: str(p.relative_to(REPO)),
)
def test_mandate_fallback_is_constrained_by_rule_14(path: Path) -> None:
    mandate = _section(path.read_text(), "Exit 5 → MANDATE DUE", "\nSTEP 3")
    assert "single name" in mandate and "Composition waiver" in mandate
    assert "never a reason to defer or skip the add" in mandate


@pytest.mark.parametrize(
    "key,expected",
    (("5", "Script"), ("9", "Judgement"), ("11", "Judgement")),
)
def test_rules_5_9_11_are_classed_as_decided_in_247(key: str, expected: str) -> None:
    # #247: rule 5 is a numeric threshold, so Script; rules 9 and 11 are
    # selection and disposition, deliberately the model's, so Judgement.
    assert table_rows(SPEC.read_text())[key][2] == expected


def test_no_rule_is_advisory_only() -> None:
    # Advisory is kept for record-keeping clauses nothing checks (rule 7's
    # trade-log record, the checklist target); a whole rule left unchecked
    # must be a named Judgement, with its reason and bound written down.
    rows = table_rows(SPEC.read_text())
    named = {k: {c for c in CLASSES if c in cells[2]} for k, cells in rows.items()}
    assert [k for k, classes in named.items() if classes == {"Advisory"}] == []


def test_judgement_rows_name_their_mechanical_bound() -> None:
    rows = table_rows(SPEC.read_text())
    assert "rules 3, 10, 14" in rows["9"][3]
    assert "rule 12" in rows["11"][3]


def test_the_engine_texts_match_the_classes() -> None:
    from risk_engine.engine import UNMECHANISED

    assert "scripts/loss_cuts.py" in UNMECHANISED["cut_losers_at_7pct"]
    for key in ("sector_momentum", "patience_over_activity"):
        assert "Judgement" in UNMECHANISED[key], key


MIDDAY_PATHS = (REPO / "routines" / "midday.md", REPO / ".claude" / "commands" / "midday.md")


@pytest.mark.parametrize("path", MIDDAY_PATHS, ids=lambda p: str(p.relative_to(REPO)))
def test_midday_computes_the_rule_5_cut_list_before_selling(path: Path) -> None:
    # Rule 5 is Script (#249): the script computes the cut list and the
    # routine branches on its exit code; the model never reads plpc itself.
    step3 = _section(path.read_text(), "STEP 3 ", "\nSTEP 4 ")
    cuts = step3.index("scripts/loss_cuts.py")
    assert cuts < step3.index("validate_order.py --symbol SYM --qty N --side sell")
    assert cuts < step3.index("scripts/close_position.py --symbol SYM")
    assert "CUTS_EXIT=$?" in step3 and "never on reading the JSON" in step3
    assert "unrealized_plpc <= -0.07" not in step3
