#!/usr/bin/env bash
# Research wrapper. All market research goes through Perplexity.
# Usage: bash scripts/perplexity.sh "<query>"
# Exits with code 3 if PERPLEXITY_API_KEY is unset so callers can fall back.
# Exits with code 2 if the system prompt file is missing or empty: that is a
# repo defect, not a reason to fall back.
#
# The system prompt lives in prompts/ (AGENTS.md task map). To change it, add
# the next version's file (perplexity-system.v3.txt) and point PROMPT_FILE at
# it, so the version that ran on a given date is readable from git history.
set -euo pipefail

# shellcheck source=scripts/_env.sh
source "$(dirname "$0")/_env.sh"

query="${1:-}"
if [[ -z "$query" ]]; then
  echo "usage: bash scripts/perplexity.sh \"<query>\"" >&2
  exit 1
fi

PROMPT_FILE="$ROOT/prompts/perplexity-system.v2.txt"   # ROOT: set by _env.sh
if [[ ! -f "$PROMPT_FILE" ]]; then
  echo "ERROR: system prompt file missing: $PROMPT_FILE" >&2
  exit 2
fi
system_prompt="$(<"$PROMPT_FILE")"
if [[ -z "${system_prompt//[[:space:]]/}" ]]; then
  echo "ERROR: system prompt file is empty: $PROMPT_FILE" >&2
  exit 2
fi

if [[ -z "${PERPLEXITY_API_KEY:-}" ]]; then
  echo "WARNING: PERPLEXITY_API_KEY not set. Fall back to WebSearch." >&2
  exit 3
fi

MODEL="${PERPLEXITY_MODEL:-sonar}"

payload="$(python3 -c "
import json, sys
print(json.dumps({
  'model': sys.argv[1],
  'messages': [
    {'role': 'system', 'content': sys.argv[3]},
    {'role': 'user', 'content': sys.argv[2]},
  ],
}))
" "$MODEL" "$query" "$system_prompt")"

curl -fsS https://api.perplexity.ai/chat/completions \
  -H "Authorization: Bearer $PERPLEXITY_API_KEY" \
  -H "Content-Type: application/json" \
  -d "$payload"
echo
