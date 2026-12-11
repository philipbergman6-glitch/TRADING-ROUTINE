"""Fill-based blotter: FIFO pairing, cooldown and sector streaks, all offline."""

import json
from datetime import date

import pytest

from risk_engine.blotter import (
    build_blotter,
    cooldown_symbols,
    parse_fills,
    sector_bans,
    sector_failure_streaks,
    sessions_between,
)
from scripts import blotter as cli


def fill(i, t, sym, side, qty, price, order=None):
    return {
        "id": str(i),
        "activity_type": "FILL",
        "transaction_time": t,
        "symbol": sym,
        "side": side,
        "qty": str(qty),
        "price": str(price),
        "order_id": order or f"o{i}",
    }


FILLS = [
    fill(1, "2026-04-28T13:30:00Z", "AMD", "buy", 62, "314.97"),
    fill(2, "2026-04-28T13:31:00Z", "PLTR", "buy", 142, "142.30"),
    fill(3, "2026-05-06T15:00:00Z", "PLTR", "sell", 142, "132.33"),
    fill(4, "2026-05-06T18:00:00Z", "AMD", "sell", 62, "408.93"),
    fill(5, "2026-05-07T13:30:00Z", "AMD", "buy", 49, "414.16"),
    fill(6, "2026-05-18T14:00:00Z", "AMD", "sell", 20, "421.44"),  # partial exit
    fill(7, "2026-05-18T14:01:00Z", "AMD", "sell", 29, "421.44"),  # rest, same order
]
FILLS[6]["order_id"] = FILLS[5]["order_id"]


def test_fifo_round_trips_match_research_0006():
    b = build_blotter(parse_fills(FILLS))
    assert [(t.symbol, str(t.qty), str(t.pnl), str(t.pnl_pct)) for t in b.round_trips] == [
        ("PLTR", "142", "-1415.74", "-7.01"),
        ("AMD", "62", "5825.52", "29.83"),
        ("AMD", "49", "356.72", "1.76"),
    ]
    assert b.round_trips[2].exit_order_ids == ("o6",)
    assert b.open_lots == ()


def test_open_lots_and_partial_close_are_both_reported():
    b = build_blotter(
        parse_fills(FILLS[:5] + [fill(8, "2026-05-19T14:00:00Z", "AMD", "sell", 9, "430")])
    )
    assert [(o.symbol, str(o.qty), str(o.avg_in)) for o in b.open_lots] == [
        ("AMD", "40", "414.1600")
    ]
    assert [str(t.qty) for t in b.round_trips if t.symbol == "AMD"] == ["62", "9"]


def test_sell_without_lot_is_an_error_not_a_skip():
    with pytest.raises(ValueError, match="exceeds open lots"):
        build_blotter(parse_fills([fill(1, "2026-05-01T14:00:00Z", "F", "sell", 1, "12")]))


def test_missing_fields_and_non_fill_rows_are_rejected():
    bad = dict(FILLS[0])
    del bad["price"]
    with pytest.raises(ValueError, match="missing"):
        parse_fills([bad])
    with pytest.raises(ValueError, match="not a FILL"):
        parse_fills([{**FILLS[0], "activity_type": "FEE"}])


def test_exclusion_drops_test_symbol_only():
    rows = FILLS + [
        fill(9, "2026-08-11T14:00:00Z", "F", "buy", 1, "12"),
        fill(10, "2026-08-11T14:01:00Z", "F", "sell", 1, "11.92"),
    ]
    b = build_blotter(parse_fills(rows), frozenset({"F"}))
    assert {t.symbol for t in b.round_trips} == {"AMD", "PLTR"}


def test_sessions_between_counts_weekdays():
    assert sessions_between(date(2026, 5, 18), date(2026, 5, 18)) == 0  # Monday -> same day
    assert sessions_between(date(2026, 5, 15), date(2026, 5, 18)) == 1  # Fri -> Mon
    assert sessions_between(date(2026, 5, 18), date(2026, 6, 1)) == 9  # Memorial Day 2026-05-25


def test_cooldown_uses_latest_exit_and_version_window():
    b = build_blotter(parse_fills(FILLS))
    assert cooldown_symbols(b, date(2026, 5, 29), 10) == frozenset(
        {"AMD"}
    )  # 9 sessions after May 18
    assert cooldown_symbols(b, date(2026, 6, 2), 10) == frozenset()  # 10 sessions: expired
    assert cooldown_symbols(b, date(2026, 5, 7), 10) == frozenset({"AMD", "PLTR"})
    assert cooldown_symbols(b, date(2026, 5, 7), 0) == frozenset()


def test_sector_streaks_reset_on_a_winner_and_require_every_sector():
    b = build_blotter(parse_fills(FILLS))
    tech = {"AMD": "Information Technology", "PLTR": "Information Technology"}
    assert sector_failure_streaks(b, tech) == {"Information Technology": 0}
    losers = build_blotter(parse_fills(FILLS[:4]))  # PLTR lost, then AMD won
    assert sector_failure_streaks(losers, tech) == {"Information Technology": 0}
    two = build_blotter(
        parse_fills(
            [
                fill(1, "2026-06-03T13:30:00Z", "NVDA", "buy", 90, "219.64"),
                fill(2, "2026-06-03T13:31:00Z", "MSFT", "buy", 48, "436.20"),
                fill(3, "2026-06-09T14:00:00Z", "NVDA", "sell", 90, "199.37"),
                fill(4, "2026-06-09T15:00:00Z", "MSFT", "sell", 48, "401.09"),
            ]
        )
    )
    assert sector_failure_streaks(two, {"NVDA": "IT", "MSFT": "IT"}) == {"IT": 2}
    with pytest.raises(ValueError, match="no sector recorded for MSFT"):
        sector_failure_streaks(two, {"NVDA": "IT"})


TECH = {"NVDA": "IT", "MSFT": "IT", "AMD": "IT", "XOM": "Energy"}


def trips(*legs):
    """(symbol, buy price, sell price, exit day) -> one-share round trips, in order."""
    rows = []
    for i, (sym, buy, sell, day) in enumerate(legs):
        rows += [
            fill(2 * i, f"{day}T13:30:00Z", sym, "buy", 1, buy),
            fill(2 * i + 1, f"{day}T19:00:00Z", sym, "sell", 1, sell),
        ]
    return build_blotter(parse_fills(rows))


def test_two_consecutive_losses_ban_the_sector_for_20_sessions():
    b = trips(("NVDA", 100, 90, "2026-06-03"), ("MSFT", 100, 95, "2026-06-09"))
    bans = sector_bans(b, TECH, date(2026, 6, 10))
    # 20 trading sessions after Tue 2026-06-09 (skips Juneteenth and Jul 3) is Thu 2026-07-09.
    assert (bans["IT"].streak, bans["IT"].banned, bans["IT"].lifts_on) == (
        2,
        True,
        date(2026, 7, 9),
    )
    assert sector_bans(b, TECH, date(2026, 7, 8))["IT"].banned is True  # 19 sessions
    lifted = sector_bans(b, TECH, date(2026, 7, 9))["IT"]  # 20 sessions
    assert (lifted.streak, lifted.banned, lifted.lifts_on) == (2, False, date(2026, 7, 9))


def test_a_win_between_losses_means_no_ban():
    b = trips(
        ("NVDA", 100, 90, "2026-06-03"),
        ("AMD", 100, 110, "2026-06-04"),
        ("MSFT", 100, 95, "2026-06-09"),
    )
    it = sector_bans(b, TECH, date(2026, 6, 10))["IT"]
    assert (it.streak, it.banned, it.lifts_on) == (1, False, None)


def test_a_third_loss_restarts_the_window_from_the_latest_loss():
    b = trips(
        ("NVDA", 100, 90, "2026-06-03"),
        ("MSFT", 100, 95, "2026-06-09"),
        ("AMD", 100, 97, "2026-07-08"),
    )
    it = sector_bans(b, TECH, date(2026, 7, 9))["IT"]
    assert (it.streak, it.banned, it.lifts_on) == (3, True, date(2026, 8, 5))


def test_every_recorded_sector_is_reported_and_other_sectors_are_untouched():
    b = trips(("NVDA", 100, 90, "2026-06-03"), ("MSFT", 100, 95, "2026-06-09"))
    bans = sector_bans(b, TECH, date(2026, 6, 10))
    assert set(bans) == {"IT", "Energy"}
    assert (bans["Energy"].streak, bans["Energy"].banned, bans["Energy"].lifts_on) == (
        0,
        False,
        None,
    )


def test_an_exit_dated_after_today_keeps_the_ban():
    b = trips(("NVDA", 100, 90, "2026-06-03"), ("MSFT", 100, 95, "2026-06-09"))
    assert sector_bans(b, TECH, date(2026, 6, 8))["IT"].banned is True


def test_unmapped_symbol_is_an_error_for_the_ban_too():
    b = trips(("NVDA", 100, 90, "2026-06-03"), ("MSFT", 100, 95, "2026-06-09"))
    with pytest.raises(ValueError, match="no sector recorded for MSFT"):
        sector_bans(b, {"NVDA": "IT"}, date(2026, 6, 10))


def test_sector_streaks_report_is_json_ready():
    b = trips(("NVDA", 100, 90, "2026-06-03"), ("MSFT", 100, 95, "2026-06-09"))
    assert cli.sector_streaks_report(b, TECH, date(2026, 6, 10)) == {
        "Energy": {"streak": 0, "banned": False, "lifts_on": None},
        "IT": {"streak": 2, "banned": True, "lifts_on": "2026-07-09"},
    }


def test_sectors_file_missing_or_empty_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="not found"):
        cli.load_sectors(tmp_path / "SECTORS.json")
    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"_note": "x"}))
    with pytest.raises(ValueError, match="no sectors"):
        cli.load_sectors(empty)
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"AMD": ""}))
    with pytest.raises(ValueError, match="AMD"):
        cli.load_sectors(bad)


def test_fetch_pages_by_last_id_until_short_page():
    pages = {
        "": [fill(i, "2026-05-01T14:00:00Z", "AMD", "buy", 1, "1") for i in range(100)],
        "99": [fill(100, "2026-05-01T15:00:00Z", "AMD", "buy", 1, "1")],
    }
    calls = []

    def read(*args):
        calls.append(args)
        return pages[args[2] if len(args) > 2 else ""]

    rows = cli.fetch_fills(read)
    assert len(rows) == 101 and calls == [("activities", ""), ("activities", "", "99")]


def test_check_positions_reports_every_quantity_difference():
    b = build_blotter(parse_fills(FILLS[:5]))
    assert cli.check_positions(b, [{"symbol": "AMD", "qty": "49"}]) == []
    issues = cli.check_positions(
        b, [{"symbol": "AMD", "qty": "48"}, {"symbol": "XLB", "qty": "412"}]
    )
    assert issues == [
        "AMD: broker holds 48, fills imply 49",
        "XLB: broker holds 412, fills imply 0",
    ]


def test_json_and_markdown_render(tmp_path):
    b = build_blotter(parse_fills(FILLS))
    out = cli.to_json(b)
    assert out["round_trips"][1]["pnl"] == "5825.52" and out["open_lots"] == []
    md = cli.to_markdown(b)
    assert "| AMD | 04-28 | 05-06 | 62 | 314.97 | 408.93 | +5,825.52 | +29.83 |" in md
    sectors = tmp_path / "SECTORS.json"
    sectors.write_text(json.dumps({"_note": "x", "amd": "IT"}))
    assert cli.load_sectors(sectors) == {"AMD": "IT"}


def test_sector_streaks_cli_prints_the_report_and_exits_4_without_sectors(
    monkeypatch, capsys, tmp_path
):
    b = trips(("NVDA", 100, 90, "2026-06-03"), ("MSFT", 100, 95, "2026-06-09"))
    real_load = cli.load_sectors
    monkeypatch.setattr(cli, "blotter_from_broker", lambda **_: b)
    monkeypatch.setattr(cli, "load_sectors", lambda: TECH)
    monkeypatch.setattr("sys.argv", ["blotter.py", "--sector-streaks"])
    assert cli.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert out["IT"]["streak"] == 2 and out["IT"]["lifts_on"] == "2026-07-09"
    monkeypatch.setattr(cli, "load_sectors", lambda: real_load(tmp_path / "missing.json"))
    assert cli.main() == 4
    assert "not found" in capsys.readouterr().err
