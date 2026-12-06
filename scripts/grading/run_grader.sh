#!/bin/bash
# usage: run_grader.sh <claude|codex> <DIM> <SHA> <RUN_ID>
# One blind grader, one dimension, its own fresh clone (rubric section 4).
# Writes $WORK/out/<RUN_ID>/<DIM>-<claude|codex>.json.
set -uo pipefail
. "$(dirname "$0")/lib.sh"
G=$1; D=$2; SHA=$(full_sha "$3"); RUN=$4
OUT=$WORK/out/$RUN; mkdir -p "$OUT"; CL=$WORK/clones/$RUN-$D-$G
RES=$OUT/$D-$G.json
[ -s "$RES" ] && [ -z "${GRADING_FORCE:-}" ] && { echo "grading: $RES exists (GRADING_FORCE=1 to redo)" >&2; exit 3; }
lock "$D-$G"
"$GRADING_DIR/make_clone.sh" "$SHA" "$CL" || exit 9
rubric_for "$SHA"
VER=$(rubric_version "$REPO/docs/RUBRIC.md")
case $G in claude) GRADER=$CLAUDE_MODEL;; codex) GRADER=codex-$(codex --version | awk '{print $NF}');; *) echo "bad grader $G" >&2; exit 2;; esac
# Section 4 prompt, verbatim apart from the placeholders, plus one line giving
# the JSON envelope values. The text lives in prompts/grader.v1.txt.
PROMPT=$(python3 -I "$GRADING_DIR/grade.py" prompt "$PROMPTS_DIR/grader.v1.txt" \
  CL="$CL" SHA="$SHA" RUBRIC="$RUBRIC" VER="$VER" D="$D" RUN="$RUN" GRADER="$GRADER") || exit 2
printf '%s\n' "$PROMPT" > "$OUT/$D-$G.prompt.txt"
cd "$CL"
if [ "$G" = claude ]; then
  ADD=(); [ -n "$RUBRIC_DIR" ] && ADD=(--add-dir "$RUBRIC_DIR")
  run_env claude -p "$PROMPT" "${CLAUDE_FLAGS[@]}" --json-schema "$(cat "$GRADING_DIR/schema.json")" ${ADD[@]+"${ADD[@]}"} \
    > "$OUT/$D-$G.raw.json" 2> "$WORK/logs/$RUN-$D-$G.err"
  rc=$?
  [ $rc = 0 ] && python3 -I "$GRADING_DIR/grade.py" unwrap "$OUT/$D-$G.raw.json" "$RES"
else
  ADD=(); UVC=$(uv cache dir 2>/dev/null) && ADD=(--add-dir "$UVC"); [ -n "$RUBRIC_DIR" ] && ADD+=(--add-dir "$RUBRIC_DIR")
  run_env codex exec --ignore-user-config --ephemeral -m "$CODEX_MODEL" \
    -c model_reasoning_effort='"high"' -c sandbox_workspace_write.network_access=true \
    --disable apps --disable browser_use --disable computer_use --disable in_app_browser \
    -s workspace-write --skip-git-repo-check -C "$CL" ${ADD[@]+"${ADD[@]}"} \
    --output-schema "$GRADING_DIR/schema.json" -o "$RES" "$PROMPT" \
    > "$WORK/logs/$RUN-$D-$G.out" 2> "$WORK/logs/$RUN-$D-$G.err" < /dev/null
  rc=$?
fi
echo "exit=$rc $G $D $RUN"
exit $rc
