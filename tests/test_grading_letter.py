"""The grading harness turns per-criterion verdicts into the letter that
docs/RUBRIC.md section 1 defines, and parses every dimension from the rubric."""

import json

import pytest

from scripts.grading.grade import criteria, letter, load

CRIT = (
    [{"id": f"X{i}", "bar": "C"} for i in (1, 2)]
    + [{"id": f"X{i}", "bar": "B"} for i in (3, 4, 5, 6)]
    + [{"id": f"X{i}", "bar": "A"} for i in (7, 8, 9)]
)


def verdicts(unmet=()):
    return {c["id"]: c["id"] not in unmet for c in CRIT}


@pytest.mark.parametrize(
    "unmet, grade",
    [
        ((), "A"),
        (("X9",), "A-"),
        (("X8", "X9"), "B"),  # 1 of 3 A met, under half (2): not B+
        (("X7", "X8", "X9"), "B"),
        (("X6",), "B-"),  # one B unmet, 3 of 4 >= half
        (("X5", "X6"), "B-"),  # 2 of 4 = half
        (("X4", "X5", "X6"), "C"),
        (("X1",), "D"),  # 1 of 2 C = half
        (("X1", "X2"), "F"),
    ],
)
def test_letter_follows_section_1(unmet, grade):
    assert letter(CRIT, verdicts(unmet)) == grade


def test_b_plus_needs_half_the_a_criteria_rounded_up():
    crit = CRIT + [{"id": "X10", "bar": "A"}]  # 4 A criteria: half = 2
    v = {c["id"]: True for c in crit}
    v["X9"] = v["X10"] = False
    assert letter(crit, v) == "B+"


def test_rubric_parses_nine_dimensions_with_c_b_a_bars():
    dims = criteria("docs/RUBRIC.md")
    assert list(dims) == ["RE", "AR", "TE", "CI", "OP", "PL", "SE", "DS", "HO"]
    for d in dims.values():
        assert {c["bar"] for c in d["crit"]} == {"A", "B", "C"}


def test_met_without_evidence_counts_as_unmet(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(
        json.dumps(
            {
                "criteria": [
                    {"id": "X1", "met": True, "evidence": [], "note": ""},
                    {"id": "X2", "met": True, "evidence": ["a.py:1@abc"], "note": ""},
                ]
            }
        )
    )
    _, _, eff = load(str(p), ["X1", "X2"])
    assert eff == {"X1": False, "X2": True}


def test_missing_criterion_hard_fails(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(
        json.dumps({"criteria": [{"id": "X1", "met": True, "evidence": ["e"], "note": ""}]})
    )
    with pytest.raises(SystemExit):
        load(str(p), ["X1", "X2"])
