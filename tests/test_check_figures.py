"""Every performance figure in the graded docs has a window, a source and
same-period SPY (#313, rubric HO1/HO2), enforced by scripts/check_figures.py."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import check_figures as cf

ROOT = Path(__file__).resolve().parent.parent
MAX_EXEMPT = 3


def verdicts(text: str) -> list[tuple[str, tuple[str, ...]]]:
    return [(f.text, f.missing) for f in cf.scan_text("x.md", text) if not f.exempt]


# --- the repo ---------------------------------------------------------------


def test_graded_docs_have_no_figure_lacking_window_source_or_spy():
    figs = cf.scan(cf.graded_files())
    bad = [
        f"{f.path}:{f.line}: {f.text} — missing {', '.join(f.missing)}" for f in cf.findings(figs)
    ]
    assert not bad, "\n".join(bad)
    # The scan is not vacuous: the known figure-bearing docs are in it.
    paths = {f.path for f in figs}
    assert {"README.md", "docs/brain/INDEX.md", "docs/STRATEGY-ASSESSMENT.md"} <= paths
    assert len(figs) > 50


def test_exemptions_are_rare_and_reasoned():
    exempt = [f for f in cf.scan(cf.graded_files()) if f.exempt]
    assert len(exempt) <= MAX_EXEMPT, [f"{f.path}:{f.line}" for f in exempt]
    for f in exempt:
        assert len(f.exempt or "") >= 20, f"{f.path}:{f.line}"


def test_scope_is_readme_and_docs_minus_grader_output_and_rubric():
    rel = {str(p.relative_to(ROOT)) for p in cf.graded_files()}
    assert "README.md" in rel
    assert "docs/brain/INDEX.md" in rel
    assert any(r.startswith("docs/research/") for r in rel)
    assert "docs/RUBRIC.md" not in rel
    assert "docs/SCORECARD.md" not in rel
    assert not any(r.startswith("docs/scorecard/") for r in rel)
    assert not any(r.startswith("memory/") for r in rel)
    # Generated files a grader reads are in scope too (#323).
    assert {"docs/brain/index.json", "docs/dashboard/data.js"} <= rel


# --- SPY's own figures, other file types, mixed windows (#323) ---------------


def test_a_spy_figure_alone_still_needs_a_window_and_a_source():
    # PROJECT-STATUS.md before #323: SPY's return with no date escaped the scan.
    text = "- **SPY over the same fills:** scripts/performance.py prices it. WMT's\n  82-second trip: SPY −0.003% over the same two minutes.\n"
    assert verdicts(text) == [("−0.003%", ("window",))]
    dated = text.replace("82-second trip:", "82-second trip (2026-05-21 13:37–13:38 UTC):")
    assert verdicts(dated) == [("−0.003%", ())]


def test_a_whole_unsigned_percent_after_spy_is_a_threshold():
    assert verdicts("Total invested (active + SPY fallback) must be ≥ 75% at every EOD.\n") == []


def test_json_and_js_are_read_one_line_at_a_time():
    # index.json before #323: a log excerpt quoting a position's P&L.
    line = '   "decision_text": "NVDA -4.85%: above $193.26 trailing stop — HOLD.",\n'
    figs = cf.scan_text(
        "docs/brain/index.json", '{\n   "file": "memory/RESEARCH-LOG.md",\n' + line + "}\n"
    )
    assert [(f.line, f.text, f.missing) for f in figs] == [
        (3, "-4.85%", ("window", "source", "SPY"))
    ]
    note = 'note:"Review Jul 3, broker records (data/broker/) Jun 25 close → Jul 2 close: bot +1.93% vs SPY +1.43%"'
    assert [f.missing for f in cf.scan_text("data.js", note)] == [()]
    assert [f.missing for f in cf.scan_text("data.js", note.replace(" (data/broker/)", ""))] == [
        ("source",)
    ]


def test_a_figure_from_an_entry_fill_against_spy_from_a_close_is_not_same_period():
    # STRATEGY-ASSESSMENT.md rule 12 before #323.
    row = (
        "XLE +0.59% from its 2026-09-17 entry to the 2026-09-18 close vs SPY +0.13% from the "
        "Sep 17 close (scripts/performance.py).\n"
    )
    assert verdicts(row) == [("+0.59%", ("SPY",))]
    fixed = row.replace(
        "vs SPY +0.13% from the Sep 17 close", "vs SPY +0.20% from the same entry fill"
    )
    assert verdicts(fixed) == [("+0.59%", ())]


def test_redact_leaves_no_figure_the_scanner_reads():
    text = "NVDA -4.85%: HOLD. PLTR +4.15%, gain 20.61%; SPY −0.5%; OIL ~+$10. Deployed 77.1%."
    out = cf.redact(text)
    assert out == (
        f"NVDA {cf.OMITTED}: HOLD. PLTR {cf.OMITTED}, gain {cf.OMITTED}; SPY {cf.OMITTED}; "
        f"OIL ~{cf.OMITTED}. Deployed 77.1%."
    )
    assert cf.scan_text("x.json", out) == []
    assert cf.redact("no figures here") == "no figures here"


# --- detection --------------------------------------------------------------


def test_bare_figure_is_missing_window_source_and_spy():
    assert verdicts("GS fell to −9.73% and was cut.\n") == [("−9.73%", ("window", "source", "SPY"))]


def test_figure_with_window_source_and_spy_passes():
    text = (
        "GS was cut at −9.73% (−$946.66), fills 2026-11-19 14:36 → 2026-11-20 17:05 UTC "
        "(data/broker/); SPY −5.06% over the same fills.\n"
    )
    assert verdicts(text) == [("−$946.66, −9.73%", ())]


def test_each_requirement_is_checked_on_its_own():
    window = "fills 2026-11-19 → 2026-11-20"
    src = "(data/broker/)"
    spy = "SPY −5.06% same fills"
    assert verdicts(f"GS −9.73% {src}; {spy}.\n")[0][1] == ("window",)
    assert verdicts(f"GS −9.73% {window}; {spy}.\n")[0][1] == ("source",)
    assert verdicts(f"GS −9.73% {window} {src}.\n")[0][1] == ("SPY",)


def test_one_date_and_a_time_is_a_window():
    text = "WMT −$11.43 over 2026-05-21 13:37 to 13:38 UTC (data/broker/); SPY −0.003%.\n"
    assert verdicts(text)[0][1] == ()


def test_no_same_period_spy_statement_satisfies_spy():
    text = (
        "GS read −4.14% on 2026-11-18 and −9.64% on 2026-11-19 (memory/TRADE-LOG.md); "
        "no same-period SPY: the log quotes the reading, not the minute.\n"
    )
    assert verdicts(text)[0][1] == ()


@pytest.mark.parametrize(
    "text",
    [
        "Cut any loser at −7% and trail winners at +15%.\n",  # whole-percent thresholds
        "The API answered 422 after 97 retries on 2026-05-21.\n",
        "A long worth −$18,000 is refused.\n",  # a position's value
        "A market value of −$18,000 is refused.\n",
    ],
)
def test_non_figures_are_not_flagged(text):
    assert verdicts(text) == []


@pytest.mark.parametrize(
    ("text", "figure"),
    [
        ("GS took a 9.7% loss.\n", "9.7%"),
        ("NVDA and MSFT were a $3,509 loss.\n", "$3,509"),
        ("AMD fell 10% after the cut.\n", "10%"),
        ("Re-entries cost 1.3% per round trip.\n", "1.3%"),
        ("The bot made $9,820.\n", "$9,820"),
        ("The book rose another\n27.9% that month.\n", "27.9%"),
        ("The gap was 3.76 pp.\n", "3.76 pp"),
        ("## GS fell 9.73%\n\nIt was cut.\n", "9.73%"),
    ],
)
def test_other_phrasings_of_a_result_are_figures(text, figure):
    found = verdicts(text)
    assert found and figure in found[0][0] and found[0][1], found


def test_points_gap_naming_spy_is_measured_against_it():
    text = "The bot trailed SPY by 3.76 pp, 2026-04-27 → 2026-09-18 (scripts/performance.py).\n"
    assert verdicts(text) == [("3.76 pp", ())]


@pytest.mark.parametrize(
    "text",
    [
        "Pause new entries at $1,000 net loss.\n",
        "Cost: $0 (Workers Free).\n",
    ],
)
def test_thresholds_and_prices_are_not_results(text):
    assert verdicts(text) == []


def test_a_spy_cell_holding_a_date_is_not_spy():
    text = (
        TABLE_CAPTION + "| Metric | Period | Result | SPY |\n|---|---|---|---|\n"
        "| Change | Apr 27 to Sep 16 | +2.83% | SPY's Apr 27 close |\n"
    )
    assert verdicts(text) == [("+2.83%", ("SPY",))]


def test_a_paragraph_under_a_table_reads_its_header_window_and_next_source():
    text = (
        "| | 2026-04-27 → 2026-09-18 | SPY |\n|---|---|---|\n| Bot | +3.28% | +7.04% |\n\n"
        "The bot trailed SPY by 3.76 pp.\n\n<sub>From data/broker/ by scripts/performance.py.</sub>\n"
    )
    assert ("3.76 pp", ()) in verdicts(text)


def test_perf_word_figure_is_detected():
    assert verdicts("The book returned 4.09% last month.\n") == [
        ("4.09%", ("window", "source", "SPY"))
    ]


def test_fenced_code_is_skipped():
    assert verdicts("```\nGS −9.73% −$946.66\n```\n") == []


def test_an_unclosed_fence_is_refused_not_skipped():
    with pytest.raises(cf.ScanError, match="line 2: code fence never closed"):
        cf.scan_text("x.md", "Intro.\n```\nGS fell −9.73%.\n")


# --- tables -----------------------------------------------------------------

TABLE_CAPTION = "Closed trips, from data/broker/ via scripts/performance.py --trips.\n\n"


def test_table_row_with_empty_spy_cell_is_flagged_and_filled_cell_passes():
    head = "| Symbol | Window | P&L | SPY |\n|---|---|---|---|\n"
    empty = TABLE_CAPTION + head + "| GS | 2026-11-19 → 2026-11-20 | −$946.66 |  |\n"
    filled = TABLE_CAPTION + head + "| GS | 2026-11-19 → 2026-11-20 | −$946.66 | −5.06% |\n"
    assert verdicts(empty) == [("−$946.66", ("SPY",))]
    assert verdicts(filled) == [("−$946.66", ())]


def test_bare_pnl_column_number_is_a_figure():
    text = (
        TABLE_CAPTION
        + "| Symbol | Window | P&L |\n|---|---|---|\n| XOM | 05-12 → 06-01 | 95.21 |\n"
    )
    assert verdicts(text) == [("95.21", ("SPY",))]


def test_count_in_a_result_column_is_not_a_figure():
    text = "| Check | Result |\n|---|---|\n| retries | 97 |\n"
    assert verdicts(text) == []


def test_caption_spy_covers_only_rows_without_their_own_window():
    caption = "From 2026-05-01 to 2026-06-01 (data/broker/), SPY +2.10%.\n\n"
    head = "| Month | Return |\n|---|---|\n"
    dateless = caption + head + "| May | +3.28% |\n"
    dated = caption + head + "| 05-12 → 05-20 | +3.28% |\n"
    # The caption's SPY figure is the benchmark, judged on its own window and source.
    assert verdicts(dateless) == [("+2.10%", ()), ("+3.28%", ())]
    assert verdicts(dated) == [("+2.10%", ()), ("+3.28%", ("SPY",))]


def test_spy_row_covers_a_table_whose_columns_are_windows():
    text = (
        "Returns from data/broker/ (scripts/performance.py).\n\n"
        "| | 2026-04-27 → 2026-12-07 | 2026-11-09 → 2026-12-07 |\n"
        "|---|---|---|\n"
        "| Bot | +3.28% | +1.08% |\n"
        "| SPY | +7.04% | +2.32% |\n"
    )
    assert all(missing == () for _, missing in verdicts(text))


# --- exemption --------------------------------------------------------------


def test_exemption_marker_needs_a_reason():
    reasoned = (
        "<!-- figures-exempt: engineering test order, not a strategy result -->\nF −$12.50 fill.\n"
    )
    terse = "<!-- figures-exempt: test -->\nF −$12.50 fill.\n"
    figs = cf.scan_text("x.md", reasoned)
    assert len(figs) == 1 and figs[0].exempt and not cf.findings(figs)
    assert cf.findings(cf.scan_text("x.md", terse))


# --- CLI --------------------------------------------------------------------


def test_cli_exit_codes(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cf, "ROOT", tmp_path)
    good = tmp_path / "good.md"
    good.write_text("Nothing measured here.\n", encoding="utf-8")
    bad = tmp_path / "bad.md"
    bad.write_text("GS fell −9.73%.\n", encoding="utf-8")
    assert cf.main([str(good)]) == cf.EXIT_OK
    assert cf.main([str(bad)]) == cf.EXIT_FINDINGS
    assert "bad.md:1: −9.73% — missing window, source, SPY" in capsys.readouterr().out
    assert cf.main([str(tmp_path / "absent.md")]) == cf.EXIT_USAGE
    unclosed = tmp_path / "unclosed.md"
    unclosed.write_text("```\nGS fell −9.73%.\n", encoding="utf-8")
    assert cf.main([str(unclosed)]) == cf.EXIT_USAGE
    assert "unclosed.md: line 1: code fence never closed" in capsys.readouterr().err


def test_a_figure_after_spy_and_another_ticker_is_that_tickers():
    text = "Compared with SPY: NVDA -4.85% 2026-05-04 to 2026-05-08 (data/broker/).\n"
    assert verdicts(text) == [("-4.85%", ("SPY",))]


def test_a_figure_equal_to_spys_is_still_a_figure():
    text = (
        "NVDA +1.20% from its entry fill 2026-05-04 to the 2026-05-08 close vs SPY +1.20% "
        "from the May 4 close (data/broker/).\n"
    )
    assert verdicts(text) == [("+1.20%", ("SPY",))]
