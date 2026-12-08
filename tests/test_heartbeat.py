"""Heartbeat: every expected routine commit and workflow outcome for a trading day, nothing on holidays."""

import json
import re
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from scripts.heartbeat import (
    EXIT_ALERT_FAILED,
    EXIT_ISSUES,
    EXIT_NO_STATE,
    EXIT_OK,
    MONITOR_DRY,
    MONITOR_LIVE,
    assess,
    assessment_date,
    exit_code,
    run_summary,
    send_alert,
    trigger_offset_issue,
)

MONITOR_YML = (
    Path(__file__).resolve().parent.parent / ".github" / "workflows" / "protection-monitor.yml"
)
MONITOR_PATH = ".github/workflows/protection-monitor.yml"
# Real /actions/runs responses (ticket #156): name is the run-name, not the workflow's name.
RECORDED = json.loads(
    (
        Path(__file__).resolve().parent / "fixtures" / "actions_runs_2026-10-07_and_12.json"
    ).read_text()
)

MON = date(2026, 9, 28)
FRI = date(2026, 9, 25)
GOOD_COMMITS = [
    "EOD snapshot 2026-09-28",
    "midday scan 2026-09-28",
    "market-open trades 2026-09-28",
    "pre-market research 2026-09-28",
    "dashboard data: 2026-09-28 [skip ci]",
]
AFTER_CLOSE = datetime(2026, 9, 28, 22, 45, tzinfo=timezone.utc)


def monitor_runs(day, *hhmm_utc, conclusion="success", title="protection-monitor live", event=None):
    # The API's shape: run-name fills both name and display_title and carries the dry-run mode,
    # which the run list does not; the workflow is known only by its path.
    event = event or ("workflow_dispatch" if title == MONITOR_DRY else "schedule")
    return [
        {
            "name": title,
            "display_title": title,
            "path": MONITOR_PATH,
            "event": event,
            "conclusion": conclusion,
            "updated_at": f"{day}T{h:02d}:{m:02d}:00Z",
        }
        for h, m in hhmm_utc
    ]


def workflow_run(name, conclusion, **extra):
    file = {"dashboard-data": "dashboard.yml", "tests": "tests.yml"}[name]
    return {
        "name": name,
        "path": f".github/workflows/{file}",
        "event": "push",
        "conclusion": conclusion,
        **extra,
    }


# EDT session 13:30-20:00Z; a check every 30 minutes keeps every gap inside the level.
EVERY_30 = [
    (13, 30 + 30 * i) if i < 1 else (13 + (30 + 30 * i) // 60, (30 + 30 * i) % 60)
    for i in range(14)
]
GOOD_RUNS = monitor_runs("2026-09-28", *EVERY_30) + [
    workflow_run("dashboard-data", "success"),
    workflow_run("tests", "success"),
]


def test_full_trading_day_is_clean():
    r = assess(MON, True, GOOD_COMMITS, GOOD_RUNS, AFTER_CLOSE)
    assert r["exit"] == EXIT_OK and r["issues"] == []


def test_holiday_expects_nothing():
    r = assess(MON, False, [], [], AFTER_CLOSE)
    assert r["exit"] == EXIT_OK and r["trading_day"] is False


def test_missing_midday_and_eod_are_named():
    r = assess(
        MON,
        True,
        ["pre-market research 2026-09-28", "market-open no-trade 2026-09-28"],
        GOOD_RUNS,
        AFTER_CLOSE,
    )
    assert r["exit"] == EXIT_ISSUES
    assert sorted(i.split(":")[0] for i in r["issues"]) == ["routine eod", "routine midday"]


def test_yesterdays_commit_does_not_count():
    stale = [s.replace("2026-09-28", "2026-09-25") for s in GOOD_COMMITS]
    r = assess(MON, True, stale, GOOD_RUNS, AFTER_CLOSE)
    assert len(r["issues"]) == 4


def test_market_open_must_leave_a_record_even_without_trades():
    # A no-trade session commits "market-open no-trade <date>"; silence is a miss.
    without = [s for s in GOOD_COMMITS if "market-open" not in s]
    assert assess(MON, True, without, GOOD_RUNS, AFTER_CLOSE)["issues"] == [
        "routine market-open: no commit 'market-open <trades|no-trade> 2026-09-28' on main"
    ]
    assert (
        assess(MON, True, without + ["market-open no-trade 2026-09-28"], GOOD_RUNS, AFTER_CLOSE)[
            "issues"
        ]
        == []
    )


def test_friday_requires_weekly_review():
    commits = [s.replace("2026-09-28", "2026-09-25") for s in GOOD_COMMITS]
    runs = monitor_runs("2026-09-25", *EVERY_30) + GOOD_RUNS[-2:]
    fri_close = datetime(2026, 9, 25, 22, 45, tzinfo=timezone.utc)
    assert assess(FRI, True, commits, runs, fri_close)["issues"] == [
        "routine weekly-review: no commit 'weekly review 2026-09-25' on main"
    ]
    assert (
        assess(FRI, True, commits + ["weekly review 2026-09-25"], runs, fri_close)["issues"] == []
    )


def test_monitor_needs_one_success_and_failures_of_others_are_flagged():
    runs = monitor_runs("2026-09-28", (13, 40), (14, 10), conclusion="failure") + [
        workflow_run("dashboard-data", "failure", url="u"),
        workflow_run("tests", "success"),
    ]
    issues = assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)["issues"]
    assert issues == [
        "workflow protection-monitor: no successful live run today (2 run(s) seen, 0 dry run(s))",
        "workflow dashboard-data: 1 failed run(s) today, latest u",
    ]
    runs[0] = monitor_runs("2026-09-28", (13, 40))[0]
    issues = assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)["issues"]
    assert (
        issues[0].startswith("protection check: stale")
        and issues[1] == "workflow dashboard-data: 1 failed run(s) today, latest u"
    )


def test_cron_delayed_past_utc_midnight_still_assesses_the_session_day():
    # 2026-09-30: the 22:45Z cron fired at 01:34Z and assessed a day that had not started.
    assert assessment_date(datetime(2026, 9, 30, 1, 34, tzinfo=timezone.utc)) == date(2026, 9, 29)
    assert assessment_date(datetime(2026, 9, 29, 22, 45, tzinfo=timezone.utc)) == date(2026, 9, 29)


@pytest.mark.parametrize(
    "fired, session",
    [
        # On time: the slot's own day.
        (datetime(2026, 12, 7, 22, 45, tzinfo=timezone.utc), date(2026, 12, 7)),
        # 03:00Z: still the evening before in New York.
        (datetime(2026, 12, 8, 3, 0, tzinfo=timezone.utc), date(2026, 12, 7)),
        # Run 48014351868: the 12-07 slot fired at 07:52Z, past New York midnight (#303).
        (datetime(2026, 12, 8, 7, 52, tzinfo=timezone.utc), date(2026, 12, 7)),
        # Friday's slot fired on Saturday morning is still Friday's.
        (datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc), date(2026, 12, 4)),
        # From the next session's first routine (pre-market, 11:30Z) on, it is that session.
        (datetime(2026, 12, 8, 11, 30, tzinfo=timezone.utc), date(2026, 12, 8)),
    ],
)
def test_a_late_run_assesses_the_session_its_slot_belongs_to(fired, session):
    assert assessment_date(fired) == session


def session_of_dec_7():
    """What main() reads for 2026-12-07 (EST): every routine committed, the monitor every 30 min."""
    commits = [
        "EOD snapshot 2026-12-07",
        "market-open no-trade 2026-12-07",
        "midday scan 2026-12-07",
        "pre-market research 2026-12-07",
    ]
    slots = [(h, m) for h in range(14, 21) for m in (0, 30) if (h, m) >= (14, 30)]
    return commits, monitor_runs("2026-12-07", *slots)


def test_the_dec_8_late_run_reports_the_session_it_belongs_to_and_no_false_alert(
    monkeypatch, capsys
):
    """Run 48014351868 fired at 07:52Z, assessed 12-08 and mailed four false misses (#302)."""
    import scripts.heartbeat as hb

    commits, runs = session_of_dec_7()
    seen = {}
    monkeypatch.setattr(hb, "trading_day_from_alpaca", lambda today: seen.setdefault("day", today))
    monkeypatch.setattr(hb, "commit_subjects_since", lambda since: commits)
    monkeypatch.setattr(hb, "runs_today", lambda repo, today: runs)
    monkeypatch.setattr(hb, "send_alert", lambda body: pytest.fail(f"false alert: {body}"))
    monkeypatch.setattr("sys.argv", ["heartbeat.py"])
    assert hb.main(now=datetime(2026, 12, 8, 7, 52, tzinfo=timezone.utc)) == EXIT_OK
    report = json.loads(capsys.readouterr().out)
    assert seen["day"] == date(2026, 12, 7)
    assert (report["date"], report["issues"]) == ("2026-12-07", [])


@pytest.mark.parametrize(
    "day, offset_issue",
    [
        (date(2026, 12, 7), None),
        (date(2027, 3, 11), None),
        # Friday before DST starts on Sunday 2027-03-14: warn before Monday's triggers fire.
        (
            date(2027, 3, 12),
            "cloud triggers: set for UTC-5 but New York is on UTC-4 on 2027-03-15. Move "
            "market-open to 30 13 * * 1-5 and daily-summary to 0 20 * * 1-5, then set "
            "TRIGGERS_UTC_OFFSET_HOURS in scripts/heartbeat.py (docs/RUNBOOK.md, "
            "Outside the session window)",
        ),
        (
            date(2027, 3, 15),
            "cloud triggers: set for UTC-5 but New York is on UTC-4 on 2027-03-15. Move "
            "market-open to 30 13 * * 1-5 and daily-summary to 0 20 * * 1-5, then set "
            "TRIGGERS_UTC_OFFSET_HOURS in scripts/heartbeat.py (docs/RUNBOOK.md, "
            "Outside the session window)",
        ),
        (date(2027, 11, 8), None),  # back on EST after 2027-11-07
    ],
)
def test_the_heartbeat_warns_when_the_triggers_and_new_yorks_offset_disagree(day, offset_issue):
    assert trigger_offset_issue(day) == offset_issue


def test_the_autumn_changeover_is_announced_the_friday_before(monkeypatch):
    import scripts.heartbeat as hb

    monkeypatch.setattr(hb, "TRIGGERS_UTC_OFFSET_HOURS", -4)  # summer triggers
    assert trigger_offset_issue(date(2027, 11, 4)) is None
    assert trigger_offset_issue(date(2027, 11, 5)).startswith(
        "cloud triggers: set for UTC-4 but New York is on UTC-5 on 2027-11-08. Move "
        "market-open to 30 14 * * 1-5 and daily-summary to 0 21 * * 1-5"
    )


def test_a_trigger_offset_mismatch_is_reported_on_a_trading_day(monkeypatch, capsys):
    import scripts.heartbeat as hb

    commits, runs = session_of_dec_7()
    monkeypatch.setattr(hb, "trading_day_from_alpaca", lambda today: True)
    monkeypatch.setattr(hb, "commit_subjects_since", lambda since: commits)
    monkeypatch.setattr(hb, "runs_today", lambda repo, today: runs)
    monkeypatch.setattr(hb, "TRIGGERS_UTC_OFFSET_HOURS", -4)
    monkeypatch.setattr("sys.argv", ["heartbeat.py", "--no-email"])
    assert hb.main(now=datetime(2026, 12, 7, 22, 45, tzinfo=timezone.utc)) == EXIT_ISSUES
    (issue,) = json.loads(capsys.readouterr().out)["issues"]
    assert issue.startswith("cloud triggers: set for UTC-4 but New York is on UTC-5 on 2026-12-07.")


def test_two_afternoon_checks_breach_the_level_and_name_the_windows():
    # The observed GitHub-cron day (research 0008): successes at 18:16Z and 22:30Z only.
    runs = monitor_runs("2026-09-28", (18, 16), (22, 30)) + GOOD_RUNS[-2:]
    r = assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)
    assert r["exit"] == EXIT_ISSUES
    # Stale from the open until the first check, and again from 19:46Z (18:16Z + 90 min) to the close.
    assert r["issues"] == [
        "protection check: stale 300 min of the 390-min session, over the 90-min level: "
        "13:30-18:16Z (286 min), 19:46-20:00Z (14 min)"
    ]
    assert r["protection_check"] == {
        "level_minutes": 90,
        "checks": ["2026-09-28T18:16:00+00:00", "2026-09-28T22:30:00+00:00"],
        "stale_minutes": 300,
        "breaches": [
            {
                "from": "2026-09-28T13:30:00+00:00",
                "to": "2026-09-28T18:16:00+00:00",
                "minutes": 286,
            },
            {"from": "2026-09-28T19:46:00+00:00", "to": "2026-09-28T20:00:00+00:00", "minutes": 14},
        ],
    }


def test_a_day_of_only_dry_runs_has_no_protection_check():
    # A dry run plans but does no due work, so it is not a protection check (ADR 0007).
    runs = (
        monitor_runs("2026-09-28", *EVERY_30, title="protection-monitor dry run") + GOOD_RUNS[-2:]
    )
    r = assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)
    assert r["exit"] == EXIT_ISSUES
    assert r["issues"] == [
        "workflow protection-monitor: no successful live run today (14 run(s) seen, 14 dry run(s))"
    ]
    assert r["protection_check"]["checks"] == []


def test_dry_runs_do_not_fill_the_gaps_between_live_checks():
    # Live checks at 18:16Z and 22:30Z only; a dry run every 30 minutes changes nothing.
    dry = monitor_runs("2026-09-28", *EVERY_30, title="protection-monitor dry run")
    runs = dry + monitor_runs("2026-09-28", (18, 16), (22, 30)) + GOOD_RUNS[-2:]
    r = assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)
    assert r["issues"] == [
        "protection check: stale 300 min of the 390-min session, over the 90-min level: "
        "13:30-18:16Z (286 min), 19:46-20:00Z (14 min)"
    ]
    assert r["protection_check"]["checks"] == [
        "2026-09-28T18:16:00+00:00",
        "2026-09-28T22:30:00+00:00",
    ]


def test_monitor_workflow_stamps_the_mode_the_step_runs_in():
    # The run list has no dispatch inputs; run-name is the only observable mode. It must
    # use the very condition that selects --dry-run, and yield the titles assess() reads.
    yml = MONITOR_YML.read_text()
    dry_if = re.search(
        r'if \[ "\$\{\{ github.event_name \}\}" = "workflow_dispatch" \] && '
        r'\[ "\$\{\{ inputs.dry_run \}\}" = "true" \]; then\s*\n\s+python3 scripts/protection_monitor.py --dry-run',
        yml,
    )
    assert dry_if, "the dry-run step condition changed; update run-name to match"
    (run_name,) = re.findall(r"^run-name: (.+)$", yml, re.M)
    assert run_name == (
        "${{ github.event_name == 'workflow_dispatch' && format('{0}', inputs.dry_run) == 'true' "
        f"&& '{MONITOR_DRY}' || '{MONITOR_LIVE}' }}}}"
    )


def test_successful_monitor_run_with_unknown_title_is_rejected():
    # A run-name that drifted must not be guessed live or dry.
    runs = monitor_runs("2026-09-28", *EVERY_30) + monitor_runs(
        "2026-09-28", (15, 0), title="protection-monitor maybe"
    )
    with pytest.raises(ValueError, match="display_title 'protection-monitor maybe'"):
        assess(MON, True, GOOD_COMMITS, runs + GOOD_RUNS[-2:], AFTER_CLOSE)


def test_a_dispatched_run_from_before_the_stamp_is_rejected():
    # Before run-name (#103) the title was the workflow's name; a dispatch then defaulted to dry_run=true.
    runs = monitor_runs(
        "2026-09-28", (15, 0), title="protection-monitor", event="workflow_dispatch"
    )
    with pytest.raises(ValueError, match="display_title 'protection-monitor'"):
        assess(MON, True, GOOD_COMMITS, runs + GOOD_RUNS[-2:], AFTER_CLOSE)


def test_a_scheduled_run_from_before_the_stamp_is_live():
    # The pre-stamp workflow ran --dry-run only on workflow_dispatch (419bd0d), as run-name does now.
    runs = (
        monitor_runs("2026-09-28", *EVERY_30, title="protection-monitor", event="schedule")
        + GOOD_RUNS[-2:]
    )
    assert assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)["issues"] == []


def test_a_run_without_its_workflow_path_is_rejected():
    runs = GOOD_RUNS + [{"name": "protection-monitor live", "conclusion": "success"}]
    with pytest.raises(ValueError, match="path"):
        assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)


def test_recorded_monitor_runs_carry_the_run_name_not_the_workflow_name():
    monitor = [
        r
        for day in ("2026-10-07", "2026-10-12")
        for r in RECORDED[day]
        if r["path"] == MONITOR_PATH
    ]
    assert [(r["name"], r["event"]) for r in monitor] == [
        ("protection-monitor", "schedule"),
        ("protection-monitor", "schedule"),
        ("protection-monitor dry run", "workflow_dispatch"),
        ("protection-monitor live", "schedule"),
    ]
    assert all(r["name"] == r["display_title"] for r in monitor)


ALL_ROUTINES_12 = [s.replace("2026-09-28", "2026-10-12") for s in GOOD_COMMITS]


def test_recorded_2026_10_12_counts_the_one_live_run_after_the_close():
    # Live 21:38Z and dry run 15:14Z: no live check inside 13:30-20:00Z, so the whole session is stale.
    runs = [run_summary(r) for r in RECORDED["2026-10-12"]]
    r = assess(
        date(2026, 10, 12),
        True,
        ALL_ROUTINES_12,
        runs,
        datetime(2026, 10, 12, 23, 0, tzinfo=timezone.utc),
    )
    assert r["protection_check"]["checks"] == ["2026-10-12T21:38:36+00:00"]
    dashboard, tests_ = (
        u["html_url"]
        for u in RECORDED["2026-10-12"]
        if u["path"] in (".github/workflows/dashboard.yml", ".github/workflows/tests.yml")
    )
    assert r["issues"] == [
        "protection check: stale 390 min of the 390-min session, over the 90-min level: 13:30-20:00Z (390 min)",
        f"workflow dashboard-data: 1 failed run(s) today, latest {dashboard}",
        f"workflow tests: 1 failed run(s) today, latest {tests_}",
    ]


def test_recorded_2026_10_07_scheduled_pre_stamp_runs_breach_until_19_15z():
    # Research 0008's observed day, through the real API shape: first check 19:15Z.
    runs = [run_summary(r) for r in RECORDED["2026-10-07"]]
    commits = [s.replace("2026-09-28", "2026-10-07") for s in GOOD_COMMITS]
    r = assess(
        date(2026, 10, 7), True, commits, runs, datetime(2026, 10, 8, 0, 0, tzinfo=timezone.utc)
    )
    assert r["protection_check"]["checks"] == [
        "2026-10-07T19:15:28+00:00",
        "2026-10-07T23:41:37+00:00",
    ]
    assert r["issues"] == [
        "protection check: stale 345 min of the 390-min session, over the 90-min level: 13:30-19:15Z (345 min)"
    ]


@pytest.mark.parametrize(
    "bad",
    [
        {
            "name": "protection-monitor",
            "display_title": "protection-monitor",
            "path": MONITOR_PATH,
            "event": "workflow_dispatch",
            "conclusion": "success",
            "updated_at": "2026-09-28T15:00:00Z",
        },
        {
            "name": "protection-monitor live",
            "conclusion": "success",
            "updated_at": "2026-09-28T15:00:00Z",
        },
    ],
)
def test_an_unjudgeable_run_is_a_json_exit_4_not_a_traceback(monkeypatch, capsys, bad):
    import scripts.heartbeat as hb

    monkeypatch.setattr(hb, "trading_day_from_alpaca", lambda today: True)
    monkeypatch.setattr(hb, "commit_subjects_since", lambda since: GOOD_COMMITS)
    monkeypatch.setattr(hb, "runs_today", lambda repo, today: GOOD_RUNS + [bad])
    monkeypatch.setattr(
        hb, "send_alert", lambda body: pytest.fail("nothing was assessed; nothing to alert")
    )
    monkeypatch.setattr("sys.argv", ["heartbeat.py", "--date", "2026-09-28"])
    assert hb.main() == EXIT_NO_STATE
    report = json.loads(capsys.readouterr().out)
    assert report["exit"] == EXIT_NO_STATE and "protection-monitor" in report["error"]


def test_successful_monitor_run_without_completion_time_is_rejected():
    runs = [
        {
            "name": MONITOR_LIVE,
            "display_title": MONITOR_LIVE,
            "path": MONITOR_PATH,
            "event": "schedule",
            "conclusion": "success",
        }
    ] + GOOD_RUNS[-2:]
    with pytest.raises(ValueError, match="updated_at"):
        assess(MON, True, GOOD_COMMITS, runs, AFTER_CLOSE)


def test_alert_failure_fails_the_job_even_when_only_issues_exist():
    def refused(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 2)

    def hung(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, kw.get("timeout"))

    assert send_alert("x", run=refused) == "failed"
    assert send_alert("x", run=hung) == "failed"
    assert exit_code(EXIT_ISSUES, alert_delivered=True) == EXIT_ISSUES
    assert exit_code(EXIT_ISSUES, alert_delivered=False) == EXIT_ALERT_FAILED
    assert exit_code(EXIT_OK, alert_delivered=None) == EXIT_OK


def email_sh(code, stdout=""):
    """A fake scripts/email.sh run: exit code plus the stdout it would print."""
    return lambda cmd, **kw: subprocess.CompletedProcess(cmd, code, stdout=stdout, stderr="")


@pytest.mark.parametrize(
    "code, stdout, delivery",
    [
        (0, "sent id=e1\nlast_event=delivered\ndelivery=verified\n", "verified"),
        (0, "sent id=e1\ndelivery=unverified reason=restricted_api_key\n", "unverified"),
        (
            0,
            "sent id=e1\n",
            "unverified",
        ),  # exit 0 without a verdict proves nothing more than "sent"
        (4, "sent id=e1\nlast_event=bounced\n", "failed"),
        (2, "", "failed"),
    ],
)
def test_alert_delivery_is_verified_unverified_or_failed(code, stdout, delivery):
    assert send_alert("x", run=email_sh(code, stdout)) == delivery


def test_send_only_key_reports_sent_unverified_and_keeps_the_exit(monkeypatch, capsys):
    """Ticket #147: the restricted key is a configuration warning, not a lost alert."""
    import scripts.heartbeat as hb

    monkeypatch.setattr(hb, "trading_day_from_alpaca", lambda today: True)
    monkeypatch.setattr(hb, "commit_subjects_since", lambda since: [])
    monkeypatch.setattr(hb, "runs_today", lambda repo, today: [])
    for code, stdout, expect_exit, expect_delivery in [
        (0, "delivery=unverified reason=restricted_api_key\n", EXIT_ISSUES, "unverified"),
        (0, "delivery=verified\n", EXIT_ISSUES, "verified"),
        (4, "", EXIT_ALERT_FAILED, "failed"),
    ]:
        monkeypatch.setattr(
            hb,
            "send_alert",
            lambda body, c=code, o=stdout: hb.alert_delivery.send(body, run=email_sh(c, o)),
        )
        monkeypatch.setattr("sys.argv", ["heartbeat.py", "--date", "2026-09-28"])
        assert hb.main() == expect_exit
        out = capsys.readouterr().out
        report = json.loads(out)
        assert report["alert_delivery"] == expect_delivery
        assert report["alert_delivered"] is (expect_delivery != "failed")


HEARTBEAT_YML = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "heartbeat.yml"


def test_workflow_keeps_an_emailed_miss_green_and_opens_issues_only_for_a_broken_alert_path():
    # Exit 5 means the miss was emailed: the email is the signal, so the job
    # must not go red (GitHub's "Run failed" mail) nor open an ALERT PATH
    # FAILED issue (#141, #143, #164, #167, #187 were all exit-5 nights).
    text = HEARTBEAT_YML.read_text()
    assert 'echo "exit=$rc" >> "$GITHUB_OUTPUT"' in text
    assert f'[ "$rc" -eq {EXIT_ISSUES} ] && exit 0' in text
    assert f"if: failure() && steps.heartbeat.outputs.exit != '{EXIT_NO_STATE}'" in text
    assert "if: failure()\n" not in text
