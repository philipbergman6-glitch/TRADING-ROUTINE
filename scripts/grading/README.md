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
| `make_clone.sh <SHA> <DIR>` | Clone holding only the history of `<SHA>`: no remotes, no other refs, and no `docs/SCORECARD.md` or `docs/scorecard/`. |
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
