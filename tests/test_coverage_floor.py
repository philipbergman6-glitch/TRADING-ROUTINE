"""scripts/coverage_floor.py: the two coverage floors CI enforces (#272)."""

from __future__ import annotations

import json

import pytest

from scripts.coverage_floor import ENGINE_BRANCH_FLOOR, TOTAL_LINE_FLOOR, main


def report(engine_branches=(95, 100), lines=(80, 100)):
    return {
        "files": {
            "risk_engine/engine.py": {
                "summary": {
                    "covered_branches": engine_branches[0],
                    "num_branches": engine_branches[1],
                }
            },
            # Branches outside the engine never count toward its floor.
            "scripts/replay.py": {"summary": {"covered_branches": 0, "num_branches": 500}},
        },
        "totals": {"covered_lines": lines[0], "num_statements": lines[1]},
    }


def run(tmp_path, data, capsys):
    path = tmp_path / "coverage.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data))
    code = main([str(path)])
    return code, capsys.readouterr()


def test_the_floors_are_the_ones_the_ticket_set():
    assert (ENGINE_BRANCH_FLOOR, TOTAL_LINE_FLOOR) == (90.0, 70.0)


def test_both_floors_held_passes(tmp_path, capsys):
    code, out = run(tmp_path, report(), capsys)
    assert code == 0
    assert "risk_engine branch coverage 95/100 = 95.0% (floor 90%) ok" in out.out
    assert "whole-codebase line coverage 80/100 = 80.0% (floor 70%) ok" in out.out


def test_exactly_on_the_floor_passes(tmp_path, capsys):
    code, _ = run(tmp_path, report(engine_branches=(90, 100), lines=(70, 100)), capsys)
    assert code == 0


@pytest.mark.parametrize(
    "kwargs, missed",
    [
        ({"engine_branches": (89, 100)}, "risk_engine branch"),
        ({"lines": (69, 100)}, "whole-codebase line"),
    ],
)
def test_a_missed_floor_fails(tmp_path, capsys, kwargs, missed):
    code, out = run(tmp_path, report(**kwargs), capsys)
    assert code == 1
    assert f"{missed} coverage" in out.out and "BELOW FLOOR" in out.out


@pytest.mark.parametrize(
    "data",
    [
        "not json",
        {
            "files": {},
            "totals": {"covered_lines": 1, "num_statements": 1},
        },  # no engine branches
        {"meta": {}},  # not a coverage report
        report(lines=(0, 0)),
    ],
    ids=["unparseable", "no-engine-branches", "not-a-report", "no-statements"],
)
def test_a_report_that_measured_nothing_is_an_error_not_a_pass(tmp_path, capsys, data):
    code, out = run(tmp_path, data, capsys)
    assert code == 2
    assert out.err.startswith("coverage_floor:")


def test_a_missing_report_is_an_error(tmp_path, capsys):
    assert main([str(tmp_path / "absent.json")]) == 2
