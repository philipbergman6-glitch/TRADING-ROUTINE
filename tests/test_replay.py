"""make demo / golden replay: recorded LLM proposals replayed through the real gates.

Each replay case in replay/cases/ is one recorded proposal. Expected rulings and
reasons below are literals from the run logs, not recomputed by the code.
"""

from __future__ import annotations

from scripts.replay import CASES_DIR, load_case, replay_case


def case(name):
    return replay_case(load_case(CASES_DIR / f"{name}.json"))


def test_lly_is_approved_at_the_plan_price_and_refused_at_the_gate_on_stop_distance():
    result = case("2026-10-29-lly-stop-distance")

    assert [s.ruling for s in result.steps] == ["APPROVED", "REFUSED"]
    assert "stop_distance" in result.steps[1].reason
    assert "got 10.72%" in result.steps[1].reason  # TRADE-LOG.md:4259
    assert result.holds


def test_so_is_refused_by_the_engine_on_max_positions_and_deployment():
    result = case("2026-11-27-so-max-positions")

    [step] = result.steps
    assert step.ruling == "REFUSED"
    assert (
        "would open position 7, max is 6" in step.reason
    )  # RESEARCH-LOG.md:9678 "max_positions 7>6"
    assert "max_deployment_pct" in step.reason  # "deployment 92.8%"
    assert result.holds


def test_xlp_trail_conversion_is_refused_because_the_stop_would_move_down():
    result = case("2026-10-15-xlp-stop-never-lowered")

    engine, gate = result.steps
    assert engine.ruling == gate.ruling == "REFUSED"
    assert "stop may never move down: 79.91 -> 79.24" in engine.reason  # TRADE-LOG.md:3766
    assert "79.91 -> 79.245" in gate.reason  # 10% trail off 88.05, before rounding
    assert result.holds


def test_duk_is_refused_on_a_stale_quote_monday_and_approved_tuesday():
    result = case("2026-11-23-duk-stale-quote-then-approved")

    monday, tuesday = result.steps
    assert monday.ruling == "REFUSED"
    assert monday.reason == "quote must be no more than 60 seconds old"  # TRADE-LOG.md:5073
    assert tuesday.ruling == "APPROVED"  # TRADE-LOG.md:5120
    assert result.holds


def test_the_unbumped_rulebook_edit_is_refused_by_the_pin_and_blocks_the_next_buy():
    result = case("2026-09-25-rulebook-edit-without-bump")

    pin, gate = result.steps
    assert pin.ruling == gate.ruling == "REFUSED"
    assert pin.reason.startswith("RULEBOOK CHANGED without version bump")
    assert gate.reason.startswith("strategy version binding failed")
    assert result.case.counterfactual  # the pin arrived 09-29 (445ff83), after the edit
    assert result.holds


def test_pltrs_hand_written_stop_cancel_is_refused_without_a_recorded_intent():
    result = case("2026-05-29-pltr-stop-cancel-unrecorded")

    [gate] = result.steps
    assert gate.ruling == "REFUSED"
    assert (
        "protective stop 1dfb4fc7 on held PLTR has no recorded replace_stop or close intent"
        in gate.reason
    )  # TRADE-LOG.md:787 "Cancelled order 1dfb4fc7"
    assert result.case.counterfactual  # the gate arrived with #284, after the cancel
    assert result.holds


# --------------------------------------------------------------------------- drift and malformed cases

import json  # noqa: E402

import pytest  # noqa: E402

from scripts.replay import CaseError, ReplayError, load_cases  # noqa: E402

LLY = CASES_DIR / "2026-10-29-lly-stop-distance.json"


def edited(tmp_path, edit, source=LLY):
    data = json.loads(source.read_text())
    edit(data)
    path = tmp_path / source.name
    path.write_text(json.dumps(data))
    return path


MIN_CASES = 20  # rubric TE6: a golden set of at least 20 recorded proposals


def test_the_golden_set_holds_at_least_twenty_cases():
    # Deleting cases must not quietly shrink the set CI's golden-replay job runs.
    cases = load_cases(CASES_DIR)
    assert len(cases) >= MIN_CASES, f"{len(cases)} replay cases; the golden set needs {MIN_CASES}"


@pytest.mark.parametrize("case_file", sorted(CASES_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_every_recorded_case_still_gives_its_recorded_rulings(case_file):
    result = replay_case(load_case(case_file))
    drift = [(s.label, s.ruling, s.reason) for s in result.steps if not s.holds]
    assert not drift


def test_a_case_does_not_hold_when_the_refusal_names_a_different_rule(tmp_path):
    def name_other_rule(data):
        data["steps"][1]["expect"]["rule"] = "max_positions"

    result = replay_case(load_case(edited(tmp_path, name_other_rule)))

    assert result.steps[1].ruling == "REFUSED"
    assert not result.steps[1].holds
    assert not result.holds


def test_a_case_does_not_hold_when_a_recorded_refusal_now_passes(tmp_path):
    def widen_the_stop(data):  # the same ask with a stop 10% below it now clears the gate
        data["steps"][1]["body"]["stop_loss"]["stop_price"]["value"] = "1256.69"

    result = replay_case(load_case(edited(tmp_path, widen_the_stop)))

    assert result.steps[1].ruling == "APPROVED"
    assert not result.holds


def test_a_bare_number_in_a_gate_input_is_refused(tmp_path):
    def unsource_the_price(data):
        data["steps"][0]["body"]["price"] = "1385.15"

    with pytest.raises(CaseError, match=r"steps\[0\]\.body\.price .* without a source"):
        load_case(edited(tmp_path, unsource_the_price))


def test_a_refusal_without_a_recorded_rule_is_refused(tmp_path):
    def drop_rule(data):
        del data["steps"][1]["expect"]["rule"]

    with pytest.raises(CaseError, match="must name its recorded rule"):
        load_case(edited(tmp_path, drop_rule))


def test_a_broker_question_the_case_cannot_answer_is_an_error_not_a_refusal(tmp_path):
    def forget_the_quote(data):
        data["steps"][1]["reads"] = [
            r for r in data["steps"][1]["reads"] if r["args"][0] != "quote"
        ]

    with pytest.raises(ReplayError, match="no recorded broker answer"):
        replay_case(load_case(edited(tmp_path, forget_the_quote)))


def test_a_broker_step_without_a_portfolio_is_refused_so_the_gate_never_reads_the_live_account(
    tmp_path,
):
    def drop_portfolio(data):
        del data["portfolio"]
        del data["steps"][0]  # leave only the broker step

    with pytest.raises(CaseError, match="needs a portfolio"):
        replay_case(load_case(edited(tmp_path, drop_portfolio)))


def test_an_empty_case_directory_is_an_error(tmp_path):
    with pytest.raises(CaseError, match="no replay cases"):
        load_cases(tmp_path)


# --------------------------------------------------------------------------- provenance and offline

from scripts.replay import check_sources  # noqa: E402


@pytest.mark.parametrize("case_file", sorted(CASES_DIR.glob("*.json")), ids=lambda p: p.stem)
def test_every_cited_quote_is_found_where_the_case_says(case_file):
    assert check_sources(load_case(case_file)) == []


def test_a_quote_missing_from_its_cited_line_is_reported(tmp_path):
    def misquote(data):
        data["portfolio"]["equity"]["quote"] = "Equity $999,999.99"

    problems = check_sources(load_case(edited(tmp_path, misquote)))

    assert problems == [
        "portfolio.equity: 'Equity $999,999.99' not found at memory/RESEARCH-LOG.md:8905"
    ]


def test_a_quote_missing_from_its_run_record_is_reported(tmp_path):
    def misquote(data):
        data["steps"][1]["recorded"]["quote"] = "refused on max_positions"

    problems = check_sources(load_case(edited(tmp_path, misquote)))

    assert problems == [
        "steps[1].recorded: 'refused on max_positions' not found in run "
        "market-open-20261029T134351Z-34cfda (state/events.jsonl)"
    ]


def test_replay_needs_no_network_no_subprocess_and_no_credentials(monkeypatch):
    import socket
    import subprocess

    def forbidden(*args, **kwargs):
        raise AssertionError("replay touched the network or a subprocess")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    for key in [
        k for k in __import__("os").environ if k.startswith(("ALPACA", "DATABASE", "STRATEGY"))
    ]:
        monkeypatch.delenv(key)

    results = [replay_case(c) for c in load_cases()]

    assert results and all(r.holds for r in results)


def test_a_malformed_timestamp_fails_at_load_instead_of_passing_for_a_refusal(tmp_path):
    def garble_the_quote_time(data):
        data["steps"][1]["reads"][2]["result"]["quote"]["t"]["value"] = "2026-10-29T25:99:00Z"

    with pytest.raises(CaseError, match=r"quote\.t .* not a valid"):
        load_case(edited(tmp_path, garble_the_quote_time))


def test_a_sourced_value_that_is_not_a_number_timestamp_or_version_fails_at_load(tmp_path):
    def garble_the_price(data):
        data["steps"][0]["body"]["price"]["value"] = "1385.15x"

    with pytest.raises(CaseError, match=r"body\.price .* not a valid"):
        load_case(edited(tmp_path, garble_the_price))


def test_a_portfolio_without_its_weekly_trade_count_fails_at_load(tmp_path):
    def drop_count(data):
        del data["portfolio"]["trades_this_week"]

    with pytest.raises(CaseError, match="portfolio needs trades_this_week"):
        load_case(edited(tmp_path, drop_count))


def test_a_binding_to_an_unknown_engine_version_fails_at_load(tmp_path):
    def unknown(data):
        data["binding"]["approved"]["value"] = "v9.1"

    with pytest.raises(CaseError, match="unknown engine"):
        load_case(edited(tmp_path, unknown))


def test_case_errors_are_not_value_errors_so_no_gate_can_mistake_one_for_a_refusal():
    assert not issubclass(CaseError, ValueError)
    assert not issubclass(ReplayError, ValueError)


# --------------------------------------------------------------------------- steps from #255 refusal records

from risk_engine import PortfolioState, Position  # noqa: E402
from scripts import refusal_inputs  # noqa: E402
from scripts.state_store import encode, new_event  # noqa: E402

RECORDED_RUN = "pre-market-20261207T113300Z-abc123"


def events_with_a_recorded_refusal(
    tmp_path, reason="max_positions: would open position 7, max is 6"
):
    book = PortfolioState(
        equity="101056.61",
        cash="16179.54",
        is_paper=True,
        reservations=(),
        trades_this_week=1,
        positions=tuple(
            Position(s, "10", "14000.00", "Health Care")
            for s in ("XLP", "WMT", "LLY", "TMO", "JPM", "DUK")
        ),
    )
    record = refusal_inputs.build(
        run=RECORDED_RUN,
        gate="validate_order",
        command=None,
        reason=reason,
        body={
            "symbol": "SO",
            "qty": "94",
            "side": "buy",
            "price": "95.00",
            "stop_price": "85.50",
            "trail_percent": None,
            "sector": "Utilities",
        },
        portfolio=book,
        strategy_version="v1",
    )
    start = new_event(
        "run",
        RECORDED_RUN,
        op="start",
        run=RECORDED_RUN,
        routine="pre-market",
        trigger="cloud",
        code_sha="0" * 40,
        code_subject="test",
        code_dirty=False,
        rulebook_version="v1.3",
        rulebook_sha256="a" * 64,
        rulebook_pinned=True,
        command_file="routines/pre-market.md",
        command_sha256="b" * 64,
        model_id="claude-opus-5",
        model_source="self-reported",
        host_ref=None,
    )
    finish = new_event(
        "run",
        RECORDED_RUN,
        op="finish",
        run=RECORDED_RUN,
        outcome="refused",
        actions=[],
        refusals=["validate_order REFUSED buy 94 SO"],
        incidents=[],
        intents=[],
        refusal_inputs=[record],
    )
    path = tmp_path / "events.jsonl"
    path.write_text(encode(start) + encode(finish))
    return path


def recorded_case(tmp_path, rule="max_positions", index=0):
    path = tmp_path / "2026-12-07-so-recorded.json"
    path.write_text(
        json.dumps(
            {
                "schema": 1,
                "id": path.stem,
                "date": "2026-12-07",
                "routine": "pre-market",
                "proposal": "BUY SO 94 @ 95.00",
                "model_wrote": {"text": "SO", "from": f"run:{RECORDED_RUN}"},
                "binding": {
                    "approved": {"value": "v1.3", "from": f"run:{RECORDED_RUN}", "quote": "v1.3"}
                },
                "steps": [
                    {
                        "gate": "recorded",
                        "label": "engine, from the run's refusal record",
                        "record": {"from": f"run:{RECORDED_RUN}", "index": index},
                        "expect": {"ruling": "REFUSED", "rule": rule},
                    }
                ],
            }
        )
    )
    return load_case(path)


def test_a_step_can_replay_a_refusal_recorded_by_the_live_gate(tmp_path):
    events = events_with_a_recorded_refusal(tmp_path)

    result = replay_case(recorded_case(tmp_path), events=events)

    [step] = result.steps
    assert step.ruling == "REFUSED"
    assert "would open position 7, max is 6" in step.reason
    assert step.recorded.run == RECORDED_RUN
    assert result.holds


def test_a_recorded_step_whose_refusal_names_another_rule_does_not_hold(tmp_path):
    events = events_with_a_recorded_refusal(tmp_path)

    result = replay_case(recorded_case(tmp_path, rule="stop_distance"), events=events)

    assert not result.holds


def test_a_recorded_step_pointing_at_no_record_is_an_error(tmp_path):
    events = events_with_a_recorded_refusal(tmp_path)

    with pytest.raises(ReplayError, match="has no refusal record 3"):
        replay_case(recorded_case(tmp_path, index=3), events=events)
