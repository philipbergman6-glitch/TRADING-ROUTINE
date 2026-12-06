#!/bin/bash
# usage: make_clone.sh <sha> <dir>
# Fresh clone holding only the history of <sha>: no remotes, no other refs,
# no earlier grades (rubric section 4, step 2).
set -euo pipefail
. "$(dirname "$0")/lib.sh"
SHA=$(full_sha "$1"); DIR=$2
rm -rf "$DIR"
git clone -q --no-local --no-checkout "$REPO" "$DIR"
cd "$DIR"
git checkout -q --detach "$SHA"
git remote remove origin
git for-each-ref --format='%(refname)' | while read -r r; do git update-ref -d "$r"; done
git reflog expire --expire=now --all
git gc -q --prune=now
rm -rf docs/SCORECARD.md docs/scorecard
[ "$(git rev-parse HEAD)" = "$SHA" ]
