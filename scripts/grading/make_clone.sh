#!/bin/bash
# usage: make_clone.sh <sha> <dir>
# Fresh clone holding only the history of <sha>: no remotes, no other refs,
# and no earlier grades anywhere in it, history included (rubric section 4,
# step 2).
#
# docs/SCORECARD.md and docs/scorecard/ are removed from every commit, and the
# original objects are pruned, so neither `git status` nor `git log -p` (with or
# without replace refs) can reach them. Letter grades in commit messages ("RE
# A-, AR B-", "graded F"; the pattern is GRADE_TEXT in grade.py) become
# "[grades redacted]". Every other file and the rest of every message are kept.
# A commit whose tree, parents and message are unchanged keeps its ID.
#
# A rewritten commit gets a new ID, so when <sha> has the grades in its history
# HEAD is not <sha>. Each rewritten commit gets refs/replace/<old> -> <new>, so
# <sha> (the SHA the prompt names and CI knows) and any older SHA the repo
# cites still resolve in the clone: `git show <sha>`, `git log <sha>`.
set -euo pipefail
. "$(dirname "$0")/lib.sh"
SHA=$(full_sha "$1"); DIR=$2
HIDE=(docs/SCORECARD.md docs/scorecard)
# A path is hidden when it is one of HIDE or under one (ERE, built from HIDE).
export HIDE_RE="^($(printf '%s\n' "${HIDE[@]}" | sed 's/\./\\./g' | paste -sd'|' -))(/|\$)"
rm -rf "$DIR"
git clone -q --no-local --no-checkout "$REPO" "$DIR"
cd "$DIR"
git remote remove origin
git for-each-ref --format='%(refname)' | while read -r r; do git update-ref -d "$r"; done
GITDIR=$(git rev-parse --absolute-git-dir)
export GRADE_PY=$GRADING_DIR/grade.py
fail() { echo "make_clone: $*" >&2; exit 1; }
# SHAs of commits reachable from the given revs whose message states a grade.
graded_commits() {
  local log
  log=$(git "$@" --format='%H%x1f%B%x1e') || fail "git $* failed"
  printf '%s' "$log" | python3 -I "$GRADE_PY" graded-commits || fail "grade.py graded-commits failed"
}

GRADED=$(graded_commits log "$SHA")
TOUCH=$(git rev-list --full-history "$SHA" -- "${HIDE[@]}")
TOUCH=$(printf '%s\n' $TOUCH $GRADED | sort -u)
if [ -z "$TOUCH" ]; then
  git checkout -q --detach "$SHA"
else
  # Rewrite only what can hold a hidden path or a graded message: stop at
  # every parent of such a commit whose own history holds neither.
  BOTTOM=()
  for c in $TOUCH; do
    PARENTS=$(git rev-list --no-walk --parents "$c")
    for p in $(printf '%s\n' "$PARENTS" | cut -s -d' ' -f2-); do
      PT=$(git rev-list --full-history -n1 "$p" -- "${HIDE[@]}")
      [ -z "$PT" ] || continue
      clean=1
      for g in $GRADED; do git merge-base --is-ancestor "$g" "$p" && { clean=; break; }; done
      [ -n "$clean" ] && BOTTOM+=("^$p")
    done
  done
  export GRADING_MAP=$GITDIR/grading-map
  : > "$GRADING_MAP"
  git checkout -q -B grading-rewrite "$SHA"
  # Keep a commit as it is (signature included) when its tree, parents and
  # message are unchanged; otherwise write the rewrite and log "old new".
  FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f \
    --index-filter "git rm -r -q --cached --ignore-unmatch -- ${HIDE[*]}" \
    --msg-filter 'python3 -I "$GRADE_PY" redact-grades' \
    --commit-filter '
      tree=$1; shift
      cat > "$GRADING_MAP.msg"
      git cat-file commit "$GIT_COMMIT" | sed "1,/^\$/d" > "$GRADING_MAP.orig"
      orig=$(git rev-list --no-walk --parents "$GIT_COMMIT" | cut -s -d" " -f2- | sed "s/[^ ]*/-p &/g")
      if [ "$tree" = "$(git rev-parse "$GIT_COMMIT^{tree}")" ] && [ "$*" = "$orig" ] \
        && cmp -s "$GRADING_MAP.msg" "$GRADING_MAP.orig"; then
        echo "$GIT_COMMIT"
      else
        new=$(git commit-tree "$tree" "$@" < "$GRADING_MAP.msg") \
          && echo "$GIT_COMMIT $new" >> "$GRADING_MAP" && echo "$new"
      fi' \
    -- grading-rewrite ${BOTTOM[@]+"${BOTTOM[@]}"} > /dev/null
  NEW=$(git rev-parse grading-rewrite)
  git checkout -q --detach "$NEW"
  git update-ref -d refs/heads/grading-rewrite
  git for-each-ref --format='%(refname)' refs/original | while read -r r; do git update-ref -d "$r"; done
  while read -r old new; do git update-ref "refs/replace/$old" "$new"; done < "$GRADING_MAP"
  # blame walks the rewritten parents, so it needs the new IDs of the commits
  # .git-blame-ignore-revs names. The config adds to any --ignore-revs-file.
  if git cat-file -e "$NEW:.git-blame-ignore-revs" 2>/dev/null; then
    # Every listed rev, under its new ID where it was rewritten.
    LISTED=$(git show "$NEW:.git-blame-ignore-revs")
    printf '%s\n' "$LISTED" | sed -n 's/^\([0-9a-f]\{40\}\).*/\1/p' | while read -r rev; do
      awk -v r="$rev" '$1 == r { n = $2 } END { print (n ? n : r) }' "$GRADING_MAP"
    done > "$GITDIR/grading-blame-ignore-revs"
    git config blame.ignoreRevsFile "$GITDIR/grading-blame-ignore-revs"
  fi
  rm -f "$GRADING_MAP" "$GRADING_MAP.msg" "$GRADING_MAP.orig"
fi
git reflog expire --expire=now --all
git gc -q --prune=now

# Each check captures its git output first, so a failing git command fails
# the clone instead of reading as "nothing found".
# HEAD is <sha> minus the hidden paths, file for file.
HAVE=$(git ls-tree -r HEAD) || fail "git ls-tree failed"
WANT=$(git -C "$REPO" ls-tree -r "$SHA") || fail "git ls-tree failed in $REPO"
WANT=$(printf '%s\n' "$WANT" | awk -F'\t' '$2 !~ ENVIRON["HIDE_RE"]')
[ "$HAVE" = "$WANT" ] || fail "HEAD's files differ from $SHA's"
[ "$(git rev-parse --verify "$SHA^{commit}")" = "$SHA" ] || fail "$SHA does not resolve"
# No hidden path reachable from any ref, replace refs honoured or not, and no
# unreachable object left behind, so nothing hidden is stored at all.
for mode in "" --no-replace-objects; do
  OBJS=$(git $mode rev-list --objects --all) || fail "git rev-list failed ($mode)"
  [ -n "$OBJS" ] || fail "git rev-list listed no objects ($mode)"
  if printf '%s\n' "$OBJS" | cut -s -d' ' -f2- | grep -E "$HIDE_RE" > /dev/null; then
    fail "a hidden path is still in the clone's history ($mode)"
  fi
done
# No commit message the clone can reach states a grade.
for mode in "" --no-replace-objects; do
  LEFT=$(graded_commits $mode log --all)
  [ -z "$LEFT" ] || fail "a commit message still states a grade ($mode): $LEFT"
done
FSCK=$(git fsck --no-progress --unreachable --no-reflogs 2>&1) || fail "git fsck failed: $FSCK"
[ -z "$FSCK" ] || fail "git fsck: $FSCK"
STATUS=$(git status --porcelain) || fail "git status failed"
[ -z "$STATUS" ] || fail "clone working tree is not clean"
