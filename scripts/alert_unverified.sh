#!/usr/bin/env bash
# Once-a-day alert for a send-only Resend key (tickets #147, #241; ADR 0007).
# Usage: bash scripts/alert_unverified.sh <marker-file>
#
# The marker is EMAIL_UNVERIFIED_FILE: scripts/email.sh appends a line each
# time Resend accepted an email whose delivery could not be read because
# RESEND_API_KEY is send-only (401 restricted_api_key on GET /emails/{id}).
# The alerts still went out, so the send-only key itself never fails the job
# (a failing gh call does: set -e). It emits one workflow warning and records
# the day on ONE rolling GitHub issue, the channel that does not depend on
# Resend:
#   - no issue with the rolling title yet  -> open it;
#   - open, today not yet noted            -> add today's comment;
#   - open, today already noted            -> nothing (once a day);
#   - closed while the key is still send-only -> reopen it with today's note.
# One dated issue per day (#162-#235, 39 of them) was noise; see #241.
# A missing or empty marker means nothing to do. Needs gh with GH_TOKEN
# (issues: write) and GITHUB_REPOSITORY.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "usage: bash scripts/alert_unverified.sh <marker-file>" >&2
  exit 1
fi
marker="$1"
[[ -s "$marker" ]] || exit 0
: "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY unset}"

count="$(grep -c . "$marker")"
echo "::warning title=Alert delivery unverifiable::delivery unverifiable: restricted key. $count email(s) sent but not verified: RESEND_API_KEY is send-only. Replace it with a full-access key (ticket #147)."

# $title and $stamp are spliced into jq programs (gh --jq has no --arg): keep
# them free of quotes and backslashes.
title="ALERT DELIVERY UNVERIFIED: Resend key is send-only"
today="$(date -u +%F)"
stamp="Unverified on $today"

# Lowest-numbered issue whose title is exactly the rolling title, in state $1.
# A plain listing, not --search: the search index lags a just-created issue,
# which would let the heartbeat and the monitor each open one.
find_rolling() {
  gh issue list -R "$GITHUB_REPOSITORY" --state "$1" --limit 1000 \
    --json number,title --jq "[.[] | select(.title == \"$title\") | .number] | sort | first // empty"
}

run_url="${GITHUB_SERVER_URL:-https://github.com}/$GITHUB_REPOSITORY/actions/runs/${GITHUB_RUN_ID:-unknown}"
note="$stamp: $count alert email(s) went out but their delivery could not be checked.

Run: $run_url

Emails sent, unverified:
\`\`\`
$(cat "$marker")
\`\`\`"

open_issue="$(find_rolling open)"
if [[ -n "$open_issue" ]]; then
  # Today is noted if the issue was opened today (its body) or already has a
  # comment from today. Only today's comments are fetched (?since=), so a long
  # history cannot push today's note past a page limit.
  in_body="$(gh issue view "$open_issue" -R "$GITHUB_REPOSITORY" --json body \
    --jq "(.body // \"\") | startswith(\"$stamp\")")"
  in_comments="$(gh api "repos/$GITHUB_REPOSITORY/issues/$open_issue/comments?since=${today}T00:00:00Z&per_page=100" \
    --jq "[.[] | select((.body // \"\") | startswith(\"$stamp\"))] | length")"
  if [[ "$in_body" == "true" || "$in_comments" != "0" ]]; then
    echo "already alerted today: issue #$open_issue"
    exit 0
  fi
  gh issue comment "$open_issue" -R "$GITHUB_REPOSITORY" --body "$note"
  exit 0
fi

closed_issue="$(find_rolling closed)"
if [[ -n "$closed_issue" ]]; then
  gh issue reopen "$closed_issue" -R "$GITHUB_REPOSITORY" --comment "$note

Reopened: the key is still send-only."
  exit 0
fi

body="$note

---
Resend answered \`GET /emails/{id}\` with 401 \`restricted_api_key\`, so \`RESEND_API_KEY\` is a sending-only key and a bounce would go unnoticed. This is the one rolling issue for it: each affected day adds a comment here instead of opening a new issue.

**Owner:** replace the \`RESEND_API_KEY\` repository secret with a full-access Resend key, then close this issue. See ticket #147."
gh issue create -R "$GITHUB_REPOSITORY" --title "$title" --body "$body"
