"""make demo / golden replay: recorded LLM proposals replayed through the real gates.

Each fixture in replay/cases/ is one recorded proposal. Expected verdicts and
reasons below are literals from the run logs, not recomputed by the code.
"""
from __future__ import annotations

from scripts.replay import CASES_DIR, load_case, replay_case


def case(name):
    return replay_case(load_case(CASES_DIR / f"{name}.json"))


def test_lly_is_approved_at_the_plan_price_and_refused_at_the_gate_on_stop_distance():
    result = case("2026-10-29-lly-stop-distance")

    assert [s.verdict for s in result.steps] == ["APPROVED", "REFUSED"]
    assert "stop_distance" in result.steps[1].reason
    assert "got 10.72%" in result.steps[1].reason   # TRADE-LOG.md:4259
    assert result.holds


def test_so_is_refused_by_the_engine_on_max_positions_and_deployment():
    result = case("2026-11-27-so-max-positions")

    [step] = result.steps
    assert step.verdict == "REFUSED"
    assert "would open position 7, max is 6" in step.reason   # RESEARCH-LOG.md:9678 "max_positions 7>6"
    assert "max_deployment_pct" in step.reason                # "deployment 92.8%"
    assert result.holds


def test_xlp_trail_conversion_is_refused_because_the_stop_would_move_down():
    result = case("2026-10-15-xlp-stop-never-lowered")

    engine, gate = result.steps
    assert engine.verdict == gate.verdict == "REFUSED"
    assert "stop may never move down: 79.91 -> 79.24" in engine.reason   # TRADE-LOG.md:3766
    assert "79.91 -> 79.245" in gate.reason   # 10% trail off 88.05, before rounding
    assert result.holds


def test_duk_is_refused_on_a_stale_quote_monday_and_approved_tuesday():
    result = case("2026-11-23-duk-stale-quote-then-approved")

    monday, tuesday = result.steps
    assert monday.verdict == "REFUSED"
    assert monday.reason == "quote must be no more than 60 seconds old"   # TRADE-LOG.md:5073
    assert tuesday.verdict == "APPROVED"                                  # TRADE-LOG.md:5120
    assert result.holds


def test_the_unbumped_rulebook_edit_is_refused_by_the_pin_and_blocks_the_next_buy():
    result = case("2026-09-25-rulebook-edit-without-bump")

    pin, gate = result.steps
    assert pin.verdict == gate.verdict == "REFUSED"
    assert pin.reason.startswith("RULEBOOK CHANGED without version bump")
    assert gate.reason.startswith("strategy version binding failed")
    assert result.case.counterfactual   # the pin arrived 09-29 (445ff83), after the edit
    assert result.holds
