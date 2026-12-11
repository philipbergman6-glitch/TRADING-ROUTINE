#!/bin/bash
# usage: run_tiebreak.sh <DIM> <SHA> <RUN_ID>
# Third blind Claude grader for the criteria the two graders split on
# (rubric section 4, step 4). Reads <DIM>.split.json written by
# `grade.py merge`; it sees each criterion and both evidence lists, never a verdict.
set -uo pipefail
. "$(dirname "$0")/lib.sh"
D=$1; SHA=$(full_sha "$2"); RUN=$3
OUT=$WORK/out/$RUN; CL=$WORK/clones/$RUN-$D-tiebreak
RES=$OUT/$D-tiebreak.json
[ -s "$OUT/$D.split.json" ] || { echo "grading: no $D.split.json" >&2; exit 2; }
[ -s "$RES" ] && [ -z "${GRADING_FORCE:-}" ] && { echo "grading: $RES exists (GRADING_FORCE=1 to redo)" >&2; exit 3; }
lock "$D-tiebreak"
"$GRADING_DIR/make_clone.sh" "$SHA" "$CL" || exit 9
rubric_for "$SHA"
VER=$(rubric_version "$REPO/docs/RUBRIC.md")
SPLITS=$(python3 -I "$GRADING_DIR/grade.py" split-prompt "$OUT/$D.split.json")
# The text lives in prompts/tiebreak.v1.txt.
PROMPT=$(python3 -I "$GRADING_DIR/grade.py" prompt "$PROMPTS_DIR/tiebreak.v1.txt" \
  CL="$CL" SHA="$SHA" RUBRIC="$RUBRIC" VER="$VER" D="$D" RUN="$RUN" CLAUDE_MODEL="$CLAUDE_MODEL" SPLITS="$SPLITS") || exit 2
printf '%s\n' "$PROMPT" > "$OUT/$D-tiebreak.prompt.txt"
cd "$CL"
ADD=(); [ -n "$RUBRIC_DIR" ] && ADD=(--add-dir "$RUBRIC_DIR")
run_env claude -p "$PROMPT" "${CLAUDE_FLAGS[@]}" --json-schema "$(cat "$GRADING_DIR/schema.json")" ${ADD[@]+"${ADD[@]}"} \
  > "$OUT/$D-tiebreak.raw.json" 2> "$WORK/logs/$RUN-$D-tiebreak.err"
rc=$?
[ $rc = 0 ] && python3 -I "$GRADING_DIR/grade.py" unwrap "$OUT/$D-tiebreak.raw.json" "$RES"
echo "exit=$rc tiebreak $D $RUN"
exit $rc
