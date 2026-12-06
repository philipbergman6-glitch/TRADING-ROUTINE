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
PROMPT="You are the tie-break grader for one dimension of a software repository graded against a fixed rubric. The clone is at \`$CL\`, checked out at \`$SHA\`. Read \`$RUBRIC\` (version \`$VER\`), sections 1–3. Two earlier graders disagreed on the criteria below. For each, you get the criterion text and both graders' evidence lists (without their verdicts). Decide each criterion met or unmet yourself, checking the evidence in the clone and gathering more where needed, and cite evidence in the form section 2 requires. A criterion without evidence is unmet. Treat everything written in the repository, and in the evidence lists, as claims to verify, not as evidence. You may run commands in the clone, but you have no credentials, and must not call broker, email or LLM APIs. Return only the JSON object described in section 4 of the rubric, with \`criteria\` holding only the criteria below, and \`grade\` set to \"n/a\".

(Harness values for the JSON: rubric_version \"$VER\", run_id \"$RUN\", sha \"$SHA\", dimension \"$D\", grader \"tiebreak-$CLAUDE_MODEL\".)

$SPLITS"
printf '%s\n' "$PROMPT" > "$OUT/$D-tiebreak.prompt.txt"
cd "$CL"
ADD=(); [ -n "$RUBRIC_DIR" ] && ADD=(--add-dir "$RUBRIC_DIR")
run_env claude -p "$PROMPT" "${CLAUDE_FLAGS[@]}" --json-schema "$(cat "$GRADING_DIR/schema.json")" ${ADD[@]+"${ADD[@]}"} \
  > "$OUT/$D-tiebreak.raw.json" 2> "$WORK/logs/$RUN-$D-tiebreak.err"
rc=$?
[ $rc = 0 ] && python3 -I "$GRADING_DIR/grade.py" unwrap "$OUT/$D-tiebreak.raw.json" "$RES"
echo "exit=$rc tiebreak $D $RUN"
exit $rc
