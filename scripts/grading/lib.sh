# Shared settings for the grading harness. Sourced, not run.
# Every path is derived or overridable; nothing is machine-specific.
GRADING_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PROMPTS_DIR=$(cd "$GRADING_DIR/../.." && pwd)/prompts   # grader prompt templates (routines/README.md)
REPO=${GRADING_REPO:-$(git -C "$GRADING_DIR" rev-parse --show-toplevel)}
WORK=${GRADING_WORK:-${TMPDIR:-/tmp}/trading-grading}
CLAUDE_MODEL=${GRADING_CLAUDE_MODEL:-claude-opus-5-5}
CODEX_MODEL=${GRADING_CODEX_MODEL:-gpt-6.2-astra}
mkdir -p "$WORK/clones" "$WORK/out" "$WORK/logs"

# The gh stand-in needs the real gh and the repo slug.
REAL_GH=${GRADING_REAL_GH:-$(PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v "$GRADING_DIR/bin" | paste -sd: -) command -v gh)}
GH_REPO_SLUG=${GRADING_GH_REPO:-$("$REAL_GH" repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null)}
[ -n "$REAL_GH" ] && [ -n "$GH_REPO_SLUG" ] || { echo "grading: need gh and a repo slug (set GRADING_GH_REPO)" >&2; exit 2; }

# env -u arguments for every credential-shaped variable, minus GRADING_KEEP_ENV.
clean_env_args() {
  local v
  for v in $(env | sed -n 's/^\([A-Za-z_][A-Za-z0-9_]*\)=.*/\1/p' | grep -E 'KEY|TOKEN|SECRET|PASSW|CREDENTIAL'); do
    case " ${GRADING_KEEP_ENV:-} " in *" $v "*) continue;; esac
    printf -- '-u\n%s\n' "$v"
  done
}

# run_env CMD...: run with credentials stripped and the gh stand-in first on PATH.
run_env() {
  local args=() line
  while IFS= read -r line; do args+=("$line"); done < <(clean_env_args)
  env ${args[@]+"${args[@]}"} PATH="$GRADING_DIR/bin:$PATH" \
    GRADING_REAL_GH="$REAL_GH" GRADING_GH_REPO="$GH_REPO_SLUG" "$@"
}

full_sha() { git -C "$REPO" rev-parse --verify "$1^{commit}"; }

# rubric_for SHA -> sets RUBRIC (the path shown to the grader) and RUBRIC_DIR
# (an extra readable dir, or empty). A commit that predates docs/RUBRIC.md (the
# calibration commit) gets a copy from GRADING_RUBRIC_REF (default HEAD) kept
# outside the clone.
rubric_for() {
  if git -C "$REPO" cat-file -e "$1:docs/RUBRIC.md" 2>/dev/null; then
    RUBRIC=docs/RUBRIC.md; RUBRIC_DIR=
  else
    mkdir -p "$WORK/rubric"
    git -C "$REPO" show "${GRADING_RUBRIC_REF:-HEAD}:docs/RUBRIC.md" > "$WORK/rubric/RUBRIC.md"
    RUBRIC=$WORK/rubric/RUBRIC.md; RUBRIC_DIR=$WORK/rubric
  fi
}

rubric_version() { sed -n 's/^Rubric version: \*\*\([0-9.]*\)\*\*.*/\1/p' "$1" | head -1; }

# lock NAME: refuse a second concurrent run of the same grader (the 2026-12-06
# baseline ran three graders twice when a queued batch outlived its relaunch).
lock() {
  mkdir "$OUT/.lock-$1" 2>/dev/null || { echo "grading: $1 is already running (lock $OUT/.lock-$1)" >&2; exit 3; }
  trap "rmdir '$OUT/.lock-$1'" EXIT
}

CLAUDE_FLAGS=(--model "$CLAUDE_MODEL" --output-format json
  --strict-mcp-config --mcp-config '{"mcpServers":{}}'
  --setting-sources project --permission-mode bypassPermissions --no-session-persistence
  --disallowedTools WebFetch WebSearch Agent "Bash(gh issue:*)" "Bash(gh pr:*)" "Bash(gh api:*)"
  "Bash(gh search:*)" "Bash(gh browse:*)" "Bash(curl:*)")
