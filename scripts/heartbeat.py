#!/usr/bin/env python3
"""Daily liveness check: did every expected routine and workflow run today?

    python3 scripts/heartbeat.py            # report; exit 5 and email when something is missing
                                            # (heartbeat.yml keeps 5 green: the email is the signal)
    python3 scripts/heartbeat.py --no-email

Closes the "merged but never observed running" gap (PROJECT-STATUS, audit
AUD:39): PR #65 blocked orders for six days and PR #83's monitor failed for
eight before anyone looked. This script is the looker. It reads three sources
and never touches the broker beyond the exchange calendar:

  1. Alpaca /v2/calendar          — is today a trading day (holidays excluded)?
  2. git log on the checked-out main — one commit per routine per trading day,
     matched by the subject prefix each routine uses (routines/*.md STEP 7/8).
     market-open commits "market-open trades <date>" or "market-open no-trade
     <date>" every session, so "did not run" and "nothing to do" differ.
  3. GitHub Actions runs (gh api)  — protection-monitor must have succeeded
     live (not as a dry run) at least once today and, per the service level in
     ADR 0007, the newest live check must never have been older than MAX_DELAY
     (90 min) while the exchange was open (scripts/protection_sla.py measures
     it from the runs' completion times); dashboard-data and tests must not
     have failed today. Runs are matched to a workflow by its file path: a
     run-name replaces the run's `name` too (ticket #156). The run list
     carries no dispatch inputs, so the monitor's run-name stamps the mode
     into display_title; a run the heartbeat cannot judge live or dry is
     exit 4, never a guess.

The alert email is delivery-verified by scripts/email.sh; if it cannot be
sent the job fails with exit 9 so the workflow itself becomes the signal. A
send-only Resend key leaves it sent but unverified (scripts/alert_delivery.py):
reported as alert_delivery "unverified", not a failure (ticket #147).

Exit codes (JSON report on stdout):
    0  everything expected happened, or not a trading day
    4  a source was unavailable, or a run could not be judged; nothing assessed
    5  at least one expectation missed (emailed unless --no-email)
    9  expectations missed AND the alert could not be delivered
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import alert_delivery  # noqa: E402
from scripts.protection_sla import MAX_DELAY, session_window, staleness_breaches  # noqa: E402
from scripts.session_clock import WINDOW_TARGET_ET  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXIT_OK, EXIT_NO_STATE, EXIT_ISSUES, EXIT_ALERT_FAILED = 0, 4, 5, 9

# Routine -> subject prefix of the commit it pushes. Keep in sync with routines/*.md.
# market-open's subject is "market-open trades <date>" or "market-open no-trade <date>".
EXPECTED_DAILY = {
    "pre-market": "pre-market research",
    "market-open": "market-open",
    "midday": "midday scan",
    "eod": "EOD snapshot",
}
EXPECTED_LABEL = {"market-open": "market-open <trades|no-trade>"}
EXPECTED_FRIDAY = {"weekly-review": "weekly review"}
# Workflow -> its file: the run list's `path`. `name` is the run-name when the workflow has one.
WORKFLOW_PATH = {
    "protection-monitor": ".github/workflows/protection-monitor.yml",
    "dashboard-data": ".github/workflows/dashboard.yml",
    "tests": ".github/workflows/tests.yml",
}
MONITOR = "protection-monitor"
# display_title of a monitor run, set by run-name in .github/workflows/protection-monitor.yml.
MONITOR_LIVE, MONITOR_DRY = "protection-monitor live", "protection-monitor dry run"
# Before run-name (#103) the title was the workflow's name and only a workflow_dispatch could be
# a dry run (419bd0d, the same condition run-name uses), so a scheduled run of that era is live.
MONITOR_UNSTAMPED = "protection-monitor"
MUST_NOT_FAIL = ("dashboard-data", "tests")
EXCHANGE_TZ = ZoneInfo("America/New_York")


# The next session's first routine: pre-market's cloud trigger, `30 11 * * 1-5` UTC
# (routines/README.md). Until it fires, the day's routines have not begun.
NEXT_SESSION_STARTS_UTC = time(11, 30)
# The New York UTC offset the cloud triggers are set for (routines/README.md). The
# triggers are UTC cron and DST moves the exchange under them (#303); the owner moved
# them to EST on 2026-12-08. Change this when the triggers move again.
TRIGGERS_UTC_OFFSET_HOURS = -5


def assessment_date(now: datetime) -> date:
    """The session the 22:45Z slot belongs to. GitHub fires that cron hours late
    (01:34Z on 2026-09-30, 07:52Z on 2026-12-08, run 48014351868), past New York
    midnight; a run before the next session's first routine (pre-market, 11:30Z)
    still belongs to the previous day's slot, whatever the date says (#303). A slot
    fired after 11:30Z (over 12 h late; the latest seen was 9 h) would assess the new day."""
    utc = now.astimezone(timezone.utc)
    return utc.date() - timedelta(days=1) if utc.time() < NEXT_SESSION_STARTS_UTC else utc.date()


def _cron(target: time, offset_hours: int) -> str:
    return f"{target.minute} {target.hour - offset_hours} * * 1-5"


def _utc_offset_hours(day: date) -> int:
    offset = datetime.combine(day, time(12), tzinfo=EXCHANGE_TZ).utcoffset()
    if offset is None:
        raise RuntimeError(f"{EXCHANGE_TZ} gave no UTC offset for {day}")
    return int(offset.total_seconds() // 3600)


def _next_weekday(day: date) -> date:
    nxt = day + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt


def trigger_offset_issue(day: date) -> str | None:
    """The cloud triggers assume one New York offset. Say so when `day`, or the
    next weekday, is on the other: the Friday before a Sunday changeover warns
    before Monday's triggers fire at the wrong time."""
    for d in (day, _next_weekday(day)):
        hours = _utc_offset_hours(d)
        if hours == TRIGGERS_UTC_OFFSET_HOURS:
            continue
        moves = " and ".join(f"{r} to {_cron(t, hours)}" for r, t in WINDOW_TARGET_ET.items())
        return (
            f"cloud triggers: set for UTC{TRIGGERS_UTC_OFFSET_HOURS:+d} but New York is on "
            f"UTC{hours:+d} on {d}. Move {moves}, then set TRIGGERS_UTC_OFFSET_HOURS in "
            "scripts/heartbeat.py (docs/RUNBOOK.md, Outside the session window)"
        )
    return None


def _completed_at(run: dict) -> datetime:
    raw = run.get("updated_at")
    if not isinstance(raw, str) or not raw:
        raise ValueError(f"successful {MONITOR} run without updated_at: {run!r}")
    stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError(f"updated_at is not timezone-aware: {raw!r}")
    return stamp.astimezone(timezone.utc)


def _is_live(run: dict) -> bool:
    """A dry run plans but does no due work, so it is not a protection check (ADR 0007)."""
    title = run.get("display_title")
    if title == MONITOR_UNSTAMPED and run.get("event") == "schedule":
        return True
    if title not in (MONITOR_LIVE, MONITOR_DRY):
        raise ValueError(
            f"successful {MONITOR} run with unknown display_title {title!r} "
            f"(expected {MONITOR_LIVE!r} or {MONITOR_DRY!r}): {run!r}"
        )
    return title == MONITOR_LIVE


def run_summary(run: dict) -> dict:
    """The fields assess() reads from one /actions/runs entry."""
    return {
        "name": run.get("name"),
        "path": run.get("path"),
        "event": run.get("event"),
        "display_title": run.get("display_title"),
        "conclusion": run.get("conclusion"),
        "status": run.get("status"),
        "url": run.get("html_url"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
    }


def _by_workflow(runs: list[dict]) -> dict[str, list[dict]]:
    names = {path: name for name, path in WORKFLOW_PATH.items()}
    grouped: dict[str, list[dict]] = {name: [] for name in WORKFLOW_PATH}
    for r in runs:
        path = r.get("path")
        if not isinstance(path, str) or not path:
            raise ValueError(f"workflow run without a workflow path: {r!r}")
        if path in names:
            grouped[names[path]].append(r)
    return grouped


def protection_check_status(today: date, monitor_ok: list[dict], now: datetime) -> dict:
    """Measure the service level: when, during today's session, was the newest
    successful protection check older than MAX_DELAY? Evidence is the
    completion time of every successful protection-monitor run today."""
    checks = sorted(_completed_at(r) for r in monitor_ok)
    breaches = staleness_breaches(checks, today, now)
    return {
        "level_minutes": int(MAX_DELAY.total_seconds() // 60),
        "checks": [c.isoformat() for c in checks],
        "stale_minutes": sum(b["minutes"] for b in breaches),
        "breaches": breaches,
    }


def _breach_issue(today: date, status: dict, now: datetime) -> str:
    open_, close = session_window(today)
    session_minutes = int((min(close, now) - open_).total_seconds() // 60)
    windows = ", ".join(
        f"{b['from'][11:16]}-{b['to'][11:16]}Z ({b['minutes']} min)" for b in status["breaches"]
    )
    return (
        f"protection check: stale {status['stale_minutes']} min of the {session_minutes}-min session, "
        f"over the {status['level_minutes']}-min level: {windows}"
    )


def assess(
    today: date, trading_day: bool, commit_subjects: list[str], runs: list[dict], now: datetime
) -> dict:
    """Pure: compare what happened today with what the schedule promises."""
    if not trading_day:
        return {"date": str(today), "trading_day": False, "issues": [], "exit": EXIT_OK}
    expected = dict(EXPECTED_DAILY)
    if today.weekday() == 4:
        expected.update(EXPECTED_FRIDAY)
    stamp = str(today)
    issues = []
    for routine, prefix in expected.items():
        if not any(s.startswith(prefix) and stamp in s for s in commit_subjects):
            issues.append(
                f"routine {routine}: no commit '{EXPECTED_LABEL.get(routine, prefix)} {stamp}' on main"
            )

    by_workflow = _by_workflow(runs)
    succeeded = [r for r in by_workflow[MONITOR] if r.get("conclusion") == "success"]
    monitor_ok = [r for r in succeeded if _is_live(r)]
    if not monitor_ok:
        seen = len(by_workflow[MONITOR])
        issues.append(
            f"workflow {MONITOR}: no successful live run today "
            f"({seen} run(s) seen, {len(succeeded)} dry run(s))"
        )
    protection = protection_check_status(today, monitor_ok, now)
    if monitor_ok and protection["breaches"]:
        issues.append(_breach_issue(today, protection, now))
    for name in MUST_NOT_FAIL:
        failed = [r for r in by_workflow[name] if r.get("conclusion") == "failure"]
        if failed:
            issues.append(
                f"workflow {name}: {len(failed)} failed run(s) today, latest {failed[0].get('url', '')}"
            )
    return {
        "date": stamp,
        "trading_day": True,
        "expected_routines": sorted(expected),
        "commits_seen": commit_subjects,
        "protection_check": protection,
        "issues": issues,
        "exit": EXIT_ISSUES if issues else EXIT_OK,
    }


def send_alert(body: str, run=subprocess.run) -> str:
    """Send through scripts/email.sh: "verified", "unverified" (sent, key cannot read status) or "failed"."""
    return alert_delivery.send(body, run=run)


def exit_code(report_exit: int, alert_delivered: bool | None) -> int:
    """An undeliverable alert is the worse failure: nobody would learn about the miss."""
    return EXIT_ALERT_FAILED if alert_delivered is False else report_exit


# --- sources -----------------------------------------------------------------


def resolve_credentials(environ) -> tuple[str, str]:
    """Same rules as scripts/alpaca.sh: one profile, one key pair, never both."""
    profile = environ.get("ALPACA_PROFILE") or "production"
    if profile not in ("production", "drill"):
        raise RuntimeError(f"unknown ALPACA_PROFILE {profile!r} (production|drill)")
    prod = (environ.get("ALPACA_API_KEY"), environ.get("ALPACA_SECRET_KEY"))
    drill = (environ.get("DRILL_ALPACA_API_KEY"), environ.get("DRILL_ALPACA_SECRET_KEY"))
    if any(prod) and any(drill):
        raise RuntimeError("both ALPACA_* and DRILL_ALPACA_* key pairs are present; refusing")
    key, sec = drill if profile == "drill" else prod
    if not key or not sec:
        raise RuntimeError(f"ALPACA credentials for profile {profile} unset")
    return key, sec


def trading_day_from_alpaca(today: date, environ=os.environ) -> bool:
    endpoint = environ.get("ALPACA_ENDPOINT", "")
    if not endpoint.startswith("https://paper-api.alpaca.markets"):
        raise RuntimeError("ALPACA_ENDPOINT is not the paper endpoint; refusing")
    key, sec = resolve_credentials(environ)
    q = urllib.parse.urlencode({"start": str(today), "end": str(today)})
    req = urllib.request.Request(
        f"{endpoint.rstrip('/')}/calendar?{q}",
        headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        days = json.loads(resp.read().decode("utf-8"))
    if not isinstance(days, list):
        raise RuntimeError("calendar response is not a list")
    return any(isinstance(d, dict) and d.get("date") == str(today) for d in days)


def commit_subjects_since(midnight_utc: datetime) -> list[str]:
    out = subprocess.run(
        ["git", "log", f"--since={midnight_utc.isoformat()}", "--format=%s", "origin/main"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [line for line in out.splitlines() if line.strip()]


def runs_today(repo: str, today: date) -> list[dict]:
    out = subprocess.run(
        [
            "gh",
            "api",
            "--paginate",
            f"repos/{repo}/actions/runs?created={today}&per_page=100",
            "--jq",
            ".workflow_runs[] | del(.actor, .triggering_actor, .repository, .head_repository, .head_commit)",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [run_summary(json.loads(line)) for line in out.splitlines() if line.strip()]


def main(now: datetime | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--no-email", action="store_true")
    parser.add_argument(
        "--date",
        help="YYYY-MM-DD to assess; default the session the 22:45Z slot belongs to (the previous day before 11:30Z)",
    )
    args = parser.parse_args()
    now = now or datetime.now(timezone.utc)
    today = date.fromisoformat(args.date) if args.date else assessment_date(now)
    repo = os.environ.get("GITHUB_REPOSITORY") or "philipbergman6-glitch/TRADING-ROUTINE"
    try:
        trading = trading_day_from_alpaca(today)
        subjects = commit_subjects_since(
            datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)
        )
        runs = runs_today(repo, today)
    except (RuntimeError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(json.dumps({"date": str(today), "exit": EXIT_NO_STATE, "error": str(exc)}))
        return EXIT_NO_STATE
    try:
        report = assess(today, trading, subjects, runs, now)
    except ValueError as exc:  # a run it cannot judge: say so, never guess (ticket #156)
        print(json.dumps({"date": str(today), "exit": EXIT_NO_STATE, "error": str(exc)}))
        return EXIT_NO_STATE
    offset_issue = trigger_offset_issue(today) if report["trading_day"] else None
    if offset_issue:
        report["issues"].append(offset_issue)
        report["exit"] = EXIT_ISSUES
    delivery = None
    if report["issues"] and not args.no_email:
        body = f"HEARTBEAT {today}: {len(report['issues'])} missed expectation(s)\n" + "\n".join(
            f"- {i}" for i in report["issues"]
        )
        delivery = send_alert(body)
    alert_delivered = None if delivery is None else delivery != alert_delivery.FAILED
    report["alert_delivery"] = delivery
    report["alert_delivered"] = alert_delivered
    report["exit"] = exit_code(report["exit"], alert_delivered)
    print(json.dumps(report, indent=2))
    return report["exit"]


if __name__ == "__main__":
    sys.exit(main())
