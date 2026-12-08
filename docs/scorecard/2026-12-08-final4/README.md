# Run 2026-12-08-final4

The fourth final grading pass of [`docs/RUBRIC.md`](../../RUBRIC.md) version
1.0, run under its section 4 protocol with the harness in
[`scripts/grading/`](../../../scripts/grading/README.md). It re-grades all
nine dimensions after tickets #315, #314 and #313 (PRs #316, #317, #319,
with follow-ups #318 and #320). Those tickets addressed the gaps the
[third final pass](../2026-12-08-final3/README.md) left in PL (PL8), DS
(DS4, DS8) and HO (HO1, HO2). The table is in
[`docs/SCORECARD.md`](../../SCORECARD.md).

- **Pinned SHA:** `b1e5d47f754d3526e47430eaba501c875322c344` (`origin/main`,
  "Merge pull request #320 from philipbergman6-glitch/315-provenance-docs").
- **Rubric:** 1.0, the version every earlier pass was graded under.
  `docs/RUBRIC.md`, `prompts/`, and all of `scripts/grading/` (harness,
  prompts, schema) are unchanged between `38209e9` (the third final pass)
  and `b1e5d47`: `git diff --stat 38209e9 b1e5d47` over those paths is empty.
- **Command:** run outside the cmux shims (see below), all nine dimensions,
  default settings (`GRADING_JOBS=6`):

  ```
  env PATH="$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e cmux-cli-shims -e 'cmux.app' | paste -sd: -)" \
    scripts/grading/run_pass.sh b1e5d47f754d3526e47430eaba501c875322c344 2026-12-08-final4
  ```
- **Ran:** 2026-12-08, 12:37 to 12:59 UTC.

## Files

For each dimension `<ID>`:

- `<ID>.md`: the merged report. It holds each criterion's verdict from each
  grader, the tie-break verdict, the merged verdict, and every grader's
  evidence and notes.
- `<ID>-claude.json`, `<ID>-codex.json`: raw grader output.
- `<ID>-tiebreak.json`: raw tie-break output, present only when the two
  graders split.

## Grader binaries

As in the third final pass, the harness was left unchanged and the cmux
wrapper directories were removed from `PATH` before launching it. Before the
pass, with that same `PATH`:

```
$ command -v claude codex
/Users/philipbergman/.local/bin/claude
/opt/homebrew/bin/codex
$ claude --version; codex --version
2.1.339 (Claude Code)
codex-cli 0.172.0
```

With the session's ordinary `PATH`, the same command printed the two
`~/.cmuxterm/cmux-cli-shims/.../claude` and `.../codex` wrappers.

Checked after the pass:

- No grader prompt, raw output or log under the work directory mentions
  `cmux`.
- cmux's state directories (`~/.cmuxterm`, `~/.cmux`,
  `~/Library/Application Support/cmux`) contain none of the 15 Claude session
  IDs of this pass, and no path of this pass's clones
  (`trading-grading/clones/2026-12-08-final4-*`). The string
  `2026-12-08-final4` does appear in three files under `~/.cmuxterm`, but every
  occurrence is a message or working directory of the coordinating session
  that launched the pass and wrote this README (paths under the
  `TRADING-ROUTINE-regrade4` worktree), not a grader. As a control, the 15
  Claude session IDs of the second final pass, which did go through the
  wrapper, appear in `~/.cmuxterm/claude-hook-sessions.json`.
- The Codex logs name no MCP server and show no hook or computer-use call.
  The one "mcp" match is a directory name in the osv-scanner source tarball
  the SE Codex grader listed. Every "hook" match is a Python audit hook the
  graders installed themselves to block sockets.

The `CMUX_*` environment variables of the launching terminal were inherited
as usual. Only `PATH` was changed, as instructed. No wrapper sat between the
harness and the real binaries.

## How the pass ran

**Clone.** Each grader run, tie-breaks included, got its own fresh clone
from `scripts/grading/make_clone.sh` (24 in all). In each,
`docs/SCORECARD.md` and `docs/scorecard/` were removed from every commit,
letter grades in commit messages were redacted, the original objects were
pruned, and the clone's own checks passed. No clone hard-failed. HEAD is the
rewrite of `b1e5d47` (for example `63a0317` in the RE Claude clone), not
`b1e5d47` itself. Its tree, `a069f4f32c3dea94ac0a8496bb1b4012c6949c6c`, is
the tree of `b1e5d47` minus those two paths. That was checked here by
removing them from a scratch index of `b1e5d47` and running
`git write-tree`. `refs/replace/` resolves the full pinned SHA in the clone,
and several graders quote `git rev-parse b1e5d47f…^{tree} HEAD^{tree}` →
`a069f4f3…` (both) in their evidence.

**Graders.** Every dimension had two graders, 18 runs in all:

- **Claude:** `claude -p --model claude-opus-5-5` (Claude Code 2.1.339), with
  structured JSON output. Settings: no MCP servers (`--strict-mcp-config`
  with an empty config), project settings only, no session persistence.
  Disallowed tools: `WebFetch`, `WebSearch`, `Agent`, `curl`, and
  `gh issue|pr|api|search|browse`.
- **Codex:** `codex exec` (codex-cli 0.172.0), model `gpt-6.2-astra`,
  reasoning effort high, with structured output. Settings: user config
  ignored, ephemeral session, sandbox `workspace-write` with network on.

Both graders ran with the `gh` shim first on `PATH` (only `gh run list` and
`gh run view`), and with every credential-shaped environment variable
unset. The prompt is the section 4 prompt word for word from
`prompts/grader.v1.txt`, placeholders filled in, plus one line giving the
JSON envelope values. Each run's exact prompt is kept with the run's working
files outside the repo.

**Tie-break.** Six dimensions split on nine criteria. Each dimension got
one fresh `claude -p` tie-break run in its own clone, given the criterion
text and both evidence lists, never a verdict:

| Criterion | Claude | Codex | Tie-break |
|---|---|---|---|
| RE6 | met | unmet | unmet |
| OP2 | met | unmet | met |
| PL7 | met | unmet | met |
| PL8 | met | unmet | unmet |
| SE2 | met | unmet | met |
| DS4 | met | unmet | unmet |
| DS8 | met | unmet | unmet |
| HO1 | met | unmet | unmet |
| HO2 | met | unmet | unmet |

AR, TE and CI had no splits.

**Merge.** As in the earlier passes: a criterion is met only if both graders
marked it met with evidence, or the tie-break did. The letter was computed
by `scripts/grading/grade.py` from the merged criteria, using the rubric's
section 1 table. Each grader's own letter is shown in the merged report.

| Dimension | Claude | Codex | Merged |
|---|---|---|---|
| RE | A | A- | A- |
| AR | A- | A- | A- |
| TE | A- | A- | A- |
| CI | A- | A- | A- |
| OP | A- | D | A- |
| PL | A | B | A- |
| SE | A | D | A |
| DS | A | B- | B- |
| HO | A | F | F |

Merged criteria left unmet: RE6, AR8, TE8, CI8, OP7, PL8, DS4, DS8, HO1, HO2.

## Earlier grades

No grader report cites `docs/SCORECARD.md`, `docs/scorecard/` or an earlier
grade. Checked by grepping every raw JSON file in this folder:

- `scorecard` (any case) appears in two raw files, `HO-codex.json` and
  `PL-codex.json`, and only as a git pathspec exclude in a check that the
  working tree matches the pinned commit:
  `git diff --quiet b1e5d47f… -- . ':(exclude)docs/scorecard' ':(exclude)docs/SCORECARD.md'`
  → "Working tree matches pinned commit outside grader output". Neither
  grader read, quoted or cited a grade. Those paths are absent from the
  clone, so the excludes only keep their absence out of the diff.
- `2026-12-06-baseline`, `2026-12-07-final`, `2026-12-08-final` (other than
  this run's own `run_id` and the SE Codex clone path
  `clones/2026-12-08-final4-SE-codex`), "baseline pass", "final pass",
  "earlier/previous/prior grade", `[grades redacted]` and "graded <letter>"
  appear in no raw JSON file.

## Documented test command

It still passes: it passed in every grading clone that ran it, as it did in
the third final pass. No grader reports a failing test in an unmodified
tree. Quoted results:

- DS Claude: `uv sync --locked --extra dev && .venv/bin/python -m pytest -q -m 'not integration'`
  → `2102 passed, 21 deselected in 235.18s`.
- DS Codex: the same command under `env -i` → `2102 passed, 21 deselected in 222.09s`.
- TE Codex: `.venv/bin/python -m pytest -q -m 'not integration'` →
  `2102 passed, 21 deselected in 248.81s`.
- TE Claude: the same with `-p no:cacheprovider`, twice, and with an API key
  variable unset → `2102 passed, 21 deselected` each time.
- CI Claude: the same with `--cov` → `2102 passed, 21 deselected`.

The only failing counts in the raw output come from deliberate mutation
runs. TE Claude's TE3 mutation gave `76 failed, 2026 passed`, against an
unmutated control at `2102 passed, 21 deselected`. TE Codex's TE8 probe
widened the v2 upper stop-distance limit from 7.50% to 7.51% and still got
`2102 passed`, which is why TE8 is unmet.

## Deviations and incidents

- **Grader binaries resolved outside cmux.** Same launch as the third final
  pass: `PATH` was filtered as described above. The harness, prompts, rubric
  and settings were not changed.
- **No grader failures, no reruns.** All 18 graders and all six tie-breaks
  exited 0 on the first launch, each in its own clone. Every published
  report comes from exactly one Claude run, one Codex run and, where there
  was a split, one tie-break run.
- **One permission denial.** As in the second and third final passes, the
  SE Claude grader tried to `curl` a gitleaks release to scan history, and
  the `curl` ban refused it. It graded SE with other evidence (a pattern
  search over every added line, and CI's gitleaks run). No other Claude run
  hit a denial. The SE Codex grader, whose network is on by design,
  downloaded osv-scanner into `/tmp` to scan `uv.lock` offline (SE7).
- **RE dropped from A to A-.** RE6 split again. The third pass's tie-break
  met it; this pass's tie-break reproduced Codex's new input and marked it
  unmet (a closed buy with `status` "filled", `filled_qty` 0 and no
  `filled_at` is skipped by `risk_engine/weekly.py:64`, lowering the weekly
  count). No ticket in this round touched `risk_engine/`. The verdicts stand
  as the graders gave them.
- **Short final turns.** The CI Claude grader shows 3 turns and about 22
  seconds in its raw output, and TE Claude 13 turns over about 12 minutes.
  As in the third pass, the graders ran long checks as background tasks and
  waited on them, so the raw output counts only the last turn.
- **Isolation is by tool restriction, not by VM.** Same as the earlier
  passes: file reads were not sandboxed at the filesystem level.
- **Paths.** Some evidence cites temporary files under `/tmp` or
  `/private/tmp` that graders made during their runs. Those files were not
  kept. The command and output excerpts quoted beside them are the evidence.
- **Placeholder escaping.** `grade.py escape` rewrote placeholders in
  `SE-claude.json`, `SE-tiebreak.json` and `SE.md` for the pre-commit secret
  scan. Codex JSON was re-serialized when published (layout only; content
  unchanged). No other edit was made to grader output.
