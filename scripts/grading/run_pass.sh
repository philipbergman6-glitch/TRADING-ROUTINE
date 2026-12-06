#!/bin/bash
# usage: run_pass.sh <SHA> <RUN_ID> [DIM...]
# One grading pass (rubric section 4): two blind graders per dimension, a
# tie-break wherever they split, merged letters, and reports published to
# docs/scorecard/<RUN_ID>/ in this checkout. Default: all nine dimensions.
# Calibration (rubric section 6): run_pass.sh f45a763 calibration RE
set -euo pipefail
. "$(dirname "$0")/lib.sh"
SHA=$(full_sha "$1"); RUN=$2; shift 2
DIMS=("$@"); [ ${#DIMS[@]} -gt 0 ] || DIMS=(RE AR TE CI OP PL SE DS HO)
OUT=$WORK/out/$RUN; mkdir -p "$OUT"
RUBRIC_FILE=$REPO/docs/RUBRIC.md
DEST=${GRADING_DEST:-$REPO/docs/scorecard/$RUN}
GRADE="python3 -I $GRADING_DIR/grade.py"
export SHA RUN
date -u +%FT%TZ > "$OUT/started"
echo "pass $RUN at $SHA, rubric $(rubric_version "$RUBRIC_FILE"), work dir $WORK"

# 1. Two graders per dimension, GRADING_JOBS at a time. A grader whose result
#    already exists is skipped, so a rerun picks up only what is missing.
for d in "${DIMS[@]}"; do
  for g in claude codex; do [ -s "$OUT/$d-$g.json" ] || echo "$g $d"; done
done | xargs -P "${GRADING_JOBS:-6}" -L 1 sh -c '"$0" "$1" "$2" "$SHA" "$RUN"' "$GRADING_DIR/run_grader.sh" || true
for d in "${DIMS[@]}"; do for g in claude codex; do
  [ -s "$OUT/$d-$g.json" ] || { echo "missing $OUT/$d-$g.json (see $WORK/logs/$RUN-$d-$g.err)" >&2; exit 1; }
done; done

# 2. Merge; tie-break the dimensions that split; merge again.
TB=()
for d in "${DIMS[@]}"; do
  rm -f "$OUT/$d.split.json"
  $GRADE merge "$OUT" "$RUBRIC_FILE" "$d"
  [ -s "$OUT/$d.split.json" ] && TB+=("$d")
done
if [ ${#TB[@]} -gt 0 ]; then
  printf '%s\n' "${TB[@]}" | xargs -P "${GRADING_JOBS:-6}" -I{} "$GRADING_DIR/run_tiebreak.sh" {} "$SHA" "$RUN" || true
  for d in "${TB[@]}"; do $GRADE merge "$OUT" "$RUBRIC_FILE" "$d"; done
fi
for d in "${DIMS[@]}"; do [ -s "$OUT/$d.merged.json" ] || { echo "no merged report for $d" >&2; exit 1; }; done

# 3. Publish raw JSON + merged reports, then escape placeholders for the secret scan.
$GRADE render "$OUT" "$RUBRIC_FILE" "$DEST" "${DIMS[@]}"
$GRADE escape "$DEST"/*.json "$DEST"/*.md
echo "published to $DEST; write the run README and update docs/SCORECARD.md by hand"
