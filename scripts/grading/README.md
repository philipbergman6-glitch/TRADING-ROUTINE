# Grading harness

Runs a blind grading pass of this repository against
[`docs/RUBRIC.md`](../../docs/RUBRIC.md), using the protocol in that
rubric's section 4. A pass gives every dimension two independent graders,
Claude (`claude -p`) and Codex (`codex exec`), each in its own fresh clone.
Where the two split on a criterion, a third blind Claude grader decides it.
Letter grades are then computed from the merged criteria.

## Run a pass

```bash
scripts/grading/run_pass.sh <SHA> <RUN_ID> [DIM...]   # default: all nine dimensions
scripts/grading/run_pass.sh f45a763 calibration RE    # rubric section 6 calibration
```

The pass writes `docs/scorecard/<RUN_ID>/` in this checkout: `<DIM>.md`
(the merged report) and the raw grader JSON. Two things are left to do by
hand: the run's `README.md` (deviations, incidents), and the row in
`docs/SCORECARD.md`.

Rerunning `run_pass.sh` with the same `RUN_ID` skips every grader whose
result already exists. To redo one grader, delete its result in the work
directory, or set `GRADING_FORCE=1` and call `run_grader.sh` directly.

## Pieces

| File | Does |
|---|---|
| `run_pass.sh` | Runs the whole pass: graders, merge, tie-breaks, publish. |
| `run_grader.sh <claude\|codex> <DIM> <SHA> <RUN_ID>` | One grader for one dimension, in a fresh clone. Uses the section 4 prompt, verbatim apart from the placeholders, from `prompts/grader.v1.txt` (tie-break: `prompts/tiebreak.v1.txt`). |
| `run_tiebreak.sh <DIM> <SHA> <RUN_ID>` | Third grader for the criteria that split. It gets the criterion text and both evidence lists, never a verdict. |
| `make_clone.sh <SHA> <DIR>` | Clone holding only the history of `<SHA>`: no remotes, no other refs, and no `docs/SCORECARD.md` or `docs/scorecard/` in any commit (see [Earlier grades](#earlier-grades)). |
| `bin/gh` | The `gh` graders see. It allows only `gh run list` and `gh run view`. |
| `grade.py` | Merges verdicts, computes the section 1 letter, renders the reports, and escapes placeholders for the pre-commit secret scan. |
| `schema.json` | The grader output shape (section 4), enforced by both CLIs. |

## Isolation

Graders run with every credential-shaped environment variable unset
(`*KEY*`, `*TOKEN*`, `*SECRET*`, `*PASSW*`, `*CREDENTIAL*`; exceptions go in
`GRADING_KEEP_ENV`), and with `bin/gh` first on `PATH`.

- **Claude** gets no MCP servers, project settings only, and no
  `WebFetch`, `WebSearch`, `Agent` or `curl`.
- **Codex** ignores the user config and runs in the `workspace-write`
  sandbox. Network is on, so it can install locked dependencies and query
  CI.

This isolation is by tool restriction, not by VM: a grader can still read
files outside its clone.

## Earlier grades

`make_clone.sh` removes `docs/SCORECARD.md` and `docs/scorecard/` from
every commit in the clone, not just from the working tree, then prunes the
original objects. It also replaces letter grades in commit messages ("RE A-,
AR B-, ...", "graded F"; `GRADE_TEXT` in `grade.py`) with
`[grades redacted]`, rewriting those commits too. In the 2026-12-07-final pass the baseline grades were
reachable through `git status` and `git log -p`
([run notes](../../docs/scorecard/2026-12-07-final/README.md)). The clone
then hard-fails unless: HEAD holds every file of `<SHA>` except those
paths; no object reachable from any ref names them, with or without
replace refs; no reachable commit message matches `GRADE_TEXT`; `git fsck`
finds no unreachable object; and the working tree is clean. `tests/test_grading_clone.py` checks this on a small history.

What the rewrite keeps and changes:

- **Kept:** every other file, every commit message apart from its grade
  text, and the ID of every commit whose history never held those paths or
  a graded message. At `0017cfe` that is all but the 70 commits from the
  baseline scorecard commit `12aa981` onward.
- **Changed:** those later commits get new IDs, so when `<SHA>` is one of
  them, HEAD is its rewrite, not `<SHA>`. Each rewritten commit has a
  `refs/replace/<old>` ref, so a full old SHA still resolves in the clone:
  `git show <SHA>`, `git log <SHA>`, `git checkout <SHA>`. The prompt
  names the real `<SHA>`, which is what `gh run list --commit` and
  `gh run view` know. HEAD is not detached at `<SHA>` itself: with the
  original objects pruned, `git clone`, `git gc` and `git fsck` of such a
  clone fail on a missing HEAD object.
- **Blame:** `.git-blame-ignore-revs` lists old IDs, so the clone's
  `blame.ignoreRevsFile` points at a copy translated to the new IDs.
- **Not resolved:** an abbreviated old SHA of a rewritten commit (the old
  objects are gone), for example `49e7347` in `docs/PROJECT-STATUS.md`.
  Commits before the first scorecard commit keep their IDs, so the SHAs the
  history docs cite resolve as usual. A grader's own `git gc` or `git fsck`
  is unaffected; `git checkout <SHA>` then `git gc` is not supported.
- **Not removed:** other files' text that names those paths (README links,
  a test comment). That is content of the graded commit.

## Settings

| Variable | Default |
|---|---|
| `GRADING_WORK` | `$TMPDIR/trading-grading` (clones, raw output, logs) |
| `GRADING_JOBS` | `6` graders at a time |
| `GRADING_CLAUDE_MODEL` / `GRADING_CODEX_MODEL` | `claude-opus-5-5` / `gpt-6.2-astra` |
| `GRADING_GH_REPO` | the slug `gh repo view` reports |
| `GRADING_DEST` | `docs/scorecard/<RUN_ID>` |
| `GRADING_RUBRIC_REF` | `HEAD`: the rubric copy used when the graded commit predates `docs/RUBRIC.md` |

Requires `claude`, `codex`, `gh` (logged in), `git`, `python3`, and
optionally `uv`, whose cache Codex may write to.
