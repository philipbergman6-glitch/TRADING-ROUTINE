"""scripts/alert_unverified.sh: a send-only Resend key is raised as one rolling
GitHub issue (a comment at most once a day) and one workflow warning, never as
a failed job (tickets #147, #241)."""

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "alert_unverified.sh"
WORKFLOWS = ROOT / ".github" / "workflows"
TITLE = "ALERT DELIVERY UNVERIFIED: Resend key is send-only"

# A stub gh: records every call; `issue list --state S` answers with
# $STUB_LIST_<S>, `issue view` with $STUB_VIEW and `api` (today's comments)
# with $STUB_COMMENTS, each passed through the caller's --jq filter the way gh
# applies it.
GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$GH_LOG"
data=""; filter="."; state=""
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  case "${args[i]}" in
    --jq) filter="${args[i+1]}" ;;
    --state) state="${args[i+1]}" ;;
  esac
done
case "$1 $2" in
  "issue list") var="STUB_LIST_${state}"; data="${!var:-[]}" ;;
  "issue view") data="$STUB_VIEW" ;;
  "api repos/"*) data="${STUB_COMMENTS:-[]}" ;;
  *) exit 0 ;;
esac
printf '%s' "$data" | jq -r "$filter"
"""

OLD_DATED = {
    "number": 235,
    "title": "ALERT DELIVERY UNVERIFIED 2026-12-05: Resend key is send-only",
}
ROLLING = {"number": 250, "title": TITLE}


def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def run(tmp_path, marker_text=None, open_=(), closed=(), view=None, comments=()):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    (bin_dir / "gh").write_text(GH)
    (bin_dir / "gh").chmod(0o755)
    marker = tmp_path / "email-unverified"
    if marker_text is not None:
        marker.write_text(marker_text)
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "GH_LOG": str(tmp_path / "gh.log"),
        "GITHUB_REPOSITORY": "o/r",
        "STUB_LIST_open": json.dumps(list(open_)),
        "STUB_LIST_closed": json.dumps(list(closed)),
        "STUB_COMMENTS": json.dumps(list(comments)),
    }
    if view is not None:
        env["STUB_VIEW"] = json.dumps(view)
    r = subprocess.run(
        ["bash", str(SCRIPT), str(marker)], env=env, capture_output=True, text=True, timeout=30
    )
    log = (tmp_path / "gh.log").read_text() if (tmp_path / "gh.log").exists() else ""
    return r, log


def mutations(log):
    return [
        line
        for line in log.splitlines()
        if line.startswith(("issue create", "issue comment", "issue reopen"))
    ]


def test_no_unverified_email_means_no_alert(tmp_path):
    r, log = run(tmp_path)
    assert r.returncode == 0 and log == "" and "::warning" not in r.stdout


def test_first_alert_ever_opens_the_one_rolling_issue(tmp_path):
    # Old dated issues (one a day, #162-#235) do not count as the rolling issue.
    r, log = run(tmp_path, "2026-10-13T22:50:00Z id=e1 restricted_api_key\n", open_=[OLD_DATED])
    assert r.returncode == 0, r.stderr
    assert r.stdout.count("::warning") == 1 and "delivery unverifiable: restricted key" in r.stdout
    (create,) = mutations(log)
    assert create.startswith("issue create") and f"--title {TITLE}" in create
    assert f"Unverified on {today()}" in log and "RESEND_API_KEY" in log and "id=e1" in log
    # A plain listing: the search index lags a just-created issue (duplicate risk).
    assert "--search" not in log


def test_open_rolling_issue_gets_todays_comment_instead_of_a_new_issue(tmp_path):
    r, log = run(
        tmp_path,
        "t id=e2 restricted_api_key\n",
        open_=[OLD_DATED, ROLLING],
        view={"body": "Unverified on 2026-12-01 ..."},
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.count("::warning") == 1
    (comment,) = mutations(log)
    assert (
        comment.startswith("issue comment 250")
        and f"Unverified on {today()}" in log
        and "id=e2" in log
    )


def test_already_noted_today_adds_nothing(tmp_path):
    r, log = run(
        tmp_path,
        "t id=e3 restricted_api_key\n",
        open_=[ROLLING],
        view={"body": "Unverified on 2026-12-01"},
        comments=[{"body": f"Unverified on {today()}\nx"}],
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.count("::warning") == 1 and "already alerted today: issue #250" in r.stdout
    assert mutations(log) == []
    assert f"issues/250/comments?since={today()}T00:00:00Z" in log


def test_rolling_issue_opened_today_gets_no_second_note(tmp_path):
    r, log = run(
        tmp_path,
        "t id=e5 restricted_api_key\n",
        open_=[ROLLING],
        view={"body": f"Unverified on {today()}: 1 alert email(s) went out"},
    )
    assert r.returncode == 0, r.stderr
    assert "already alerted today: issue #250" in r.stdout and mutations(log) == []


def test_closed_rolling_issue_is_reopened_not_duplicated(tmp_path):
    r, log = run(tmp_path, "t id=e4 restricted_api_key\n", closed=[ROLLING])
    assert r.returncode == 0, r.stderr
    (reopen,) = mutations(log)
    assert (
        reopen.startswith("issue reopen 250")
        and f"Unverified on {today()}" in log
        and "id=e4" in log
    )


def test_both_alerting_workflows_raise_it():
    for name in ("heartbeat.yml", "protection-monitor.yml"):
        text = (WORKFLOWS / name).read_text()
        assert "EMAIL_UNVERIFIED_FILE" in text and "scripts/alert_unverified.sh" in text, name
        assert "issues: write" in text, name
