"""The EOD routine refreshes the broker records the dashboard's day returns come from (#308).

Without it, every session after the last hand fetch was published as a log point,
and the 2026-12-07 day return reached the page with no SPY figure (HO2)."""

from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
COPIES = ("routines/daily-summary.md", ".claude/commands/daily-summary.md")


def flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").replace("\\\n", " ").split())


def records_step(path: str) -> str:
    text = flat(path)
    return text[text.index("STEP 2a — BROKER RECORDS") : text.index("STEP 2b — Unfinished")]


@pytest.mark.parametrize("path", COPIES)
def test_eod_refreshes_the_broker_records_read_only(path):
    step = records_step(path)
    assert "python3 scripts/performance.py --fetch" in step
    assert "GET only, via scripts/alpaca.sh" in step
    # after the snapshot's own broker reads and reconciliation, before the log is written
    text = flat(path)
    assert (
        text.index("python3 scripts/reconcile_equity.py")
        < text.index("STEP 2a")
        < text.index("STEP 4")
    )


@pytest.mark.parametrize("path", COPIES)
def test_a_failed_fetch_is_an_incident_and_never_an_estimate(path):
    step = records_step(path)
    assert '--incident "performance fetch exit <N>: <printed reason>"' in step
    assert "no return is estimated" in step


def test_both_copies_carry_the_same_records_step():
    local = records_step(COPIES[1])
    cloud = records_step(COPIES[0]).strip()
    assert cloud == local[: local.index("This local run commits nothing")].strip()


def test_the_cloud_run_commits_the_records():
    assert "git add memory/TRADE-LOG.md memory/BLOTTER.json data/broker/" in flat(COPIES[0])
