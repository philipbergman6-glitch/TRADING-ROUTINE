"""The weekly review benchmarks against broker SPY, not a web-searched index (#300).

Both copies of the routine (cloud and local) must carry the same benchmark step."""

from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
COPIES = ("routines/weekly-review.md", ".claude/commands/weekly-review.md")


def flat(path: str) -> str:
    return " ".join((REPO / path).read_text(encoding="utf-8").replace("\\\n", " ").split())


def benchmark_step(path: str) -> str:
    text = flat(path)
    return text[
        text.index("- Benchmark:") : text.index("- Closed-trade stats come from BROKER FILLS")
    ]


@pytest.mark.parametrize("path", COPIES)
def test_the_benchmark_comes_from_broker_records_not_a_search(path):
    text = flat(path)
    assert "scripts/perplexity.sh" not in text
    assert "S&P 500 weekly performance" not in text
    step = benchmark_step(path)
    fetch, week = (
        "python3 scripts/performance.py --fetch",
        "python3 scripts/performance.py --week $DATE --markdown",
    )
    assert fetch in step and week in step and step.index(fetch) < step.index(week)


@pytest.mark.parametrize("path", COPIES)
def test_a_failed_fetch_or_week_is_marked_unavailable_never_estimated(path):
    step = benchmark_step(path)
    assert '--incident "performance fetch exit <N>' in step
    assert "| SPY week | unavailable (performance.py --week exit <N>: <printed reason>) |" in step
    assert '--incident "SPY benchmark unavailable: <reason>"' in step
    assert "Never estimate it" in step


@pytest.mark.parametrize("path", COPIES)
def test_the_sample_size_rule_forbids_edge_claims(path):
    step = benchmark_step(path)
    assert '"beat", "outperformed", "alpha" or "edge"' in step
    assert "fewer than 30 closed round trips" in step


@pytest.mark.parametrize("path", COPIES)
def test_the_email_compares_with_spy_and_states_the_sample(path):
    text = flat(path)
    assert "vs S&P 500" not in text
    assert "vs SPY: ±X.XX pp (bot ±X.XX% vs SPY ±X.XX% total return, MMM DD → MMM DD close;" in text
    assert "closed trades in M sessions, no edge claim)" in text


def test_both_copies_carry_the_same_benchmark_step():
    assert benchmark_step(COPIES[0]) == benchmark_step(COPIES[1])


def test_the_cloud_run_commits_the_records_its_rows_came_from():
    assert "git add memory/WEEKLY-REVIEW.md data/broker/" in flat(COPIES[0])


@pytest.mark.parametrize("path", COPIES)
def test_the_window_is_fixed_by_the_date_and_never_estimated(path):
    step = benchmark_step(path)
    assert "fixed by $DATE alone" in step and "Never add Friday from a quote" in step


@pytest.mark.parametrize("path", COPIES)
def test_an_unavailable_benchmark_has_an_email_form(path):
    assert '"vs SPY: unavailable (<reason>)"' in flat(path)
