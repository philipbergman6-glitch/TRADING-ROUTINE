"""Trading halt (#280): the routine push guard writes a `trading-halt` event into
the committed state store; only an owner's `trading-halt-clear` naming it lifts
it. The strategy-version gate refuses while any halt is active."""

import pytest

from scripts import trading_halt as th
from scripts.state_store import new_event


def halt(**over):
    fields = {
        "head": "a" * 40,
        "commits": [
            {
                "sha": "b" * 40,
                "author": "noreply@anthropic.com",
                "subject": "pre-market research 2026-12-11",
                "reasons": ["docs/rulebook-pins.json"],
            }
        ],
    }
    fields.update(over)
    return new_event(th.HALT_KIND, "routine-push-guard-1", **fields)


def clear(halt_id, **over):
    fields = {"halt": halt_id, "reason": "reviewed b, intended"}
    fields.update(over)
    return new_event(th.CLEAR_KIND, "owner-local", **fields)


def test_no_halt_events_means_trading_is_not_halted():
    assert th.active_halts([new_event("run-start", "x", run="r")]) == []


def test_a_halt_stays_active_until_a_clear_names_it():
    h = halt()
    assert [e["id"] for e in th.active_halts([h])] == [h["id"]]
    assert th.active_halts([h, clear(h["id"])]) == []


def test_a_clear_lifts_only_the_halt_it_names():
    first, second = halt(), halt()
    assert [e["id"] for e in th.active_halts([first, second, clear(first["id"])])] == [second["id"]]


def test_a_clear_naming_no_earlier_halt_is_corrupt_state():
    with pytest.raises(th.HaltStateError, match="names no earlier halt"):
        th.active_halts([clear("f" * 32)])


@pytest.mark.parametrize(
    "bad,match",
    [
        ({"head": "nope"}, "head"),
        ({"commits": []}, "commits"),
        ({"commits": [{"sha": "b" * 40}]}, "commits"),
    ],
)
def test_a_malformed_halt_is_corrupt_state(bad, match):
    with pytest.raises(th.HaltStateError, match=match):
        th.active_halts([halt(**bad)])


@pytest.mark.parametrize("bad,match", [({"halt": ""}, "halt"), ({"reason": " "}, "reason")])
def test_a_malformed_clear_is_corrupt_state(bad, match):
    h = halt()
    with pytest.raises(th.HaltStateError, match=match):
        th.active_halts([h, clear(h["id"], **bad)])


def test_refusal_names_the_halt_the_commit_and_how_to_clear():
    h = halt()
    text = th.refusal(th.active_halts([h]))
    assert text.startswith("TRADING HALTED")
    assert h["id"] in text and "b" * 12 in text and "docs/rulebook-pins.json" in text
    assert "RUNBOOK" in text
