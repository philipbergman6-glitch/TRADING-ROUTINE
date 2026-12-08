# Run 2026-12-08-final3

The third final grading pass of [`docs/RUBRIC.md`](../../RUBRIC.md) version
1.0, run under its section 4 protocol with the harness in
[`scripts/grading/`](../../../scripts/grading/README.md). It re-grades all
nine dimensions after tickets #306, #307 and #308 (PRs #311, #310, #309),
which addressed the gaps the [second final pass](../2026-12-08-final/README.md)
left in RE (RE6), DS (DS8) and HO (HO1, HO2, HO7). The table is in
[`docs/SCORECARD.md`](../../SCORECARD.md).

- **Pinned SHA:** `38209e98c871b68d3ff4ba4ac87500264166fd7e` (`origin/main`,
  "Merge pull request #311 from philipbergman6-glitch/306-re-sign").
- **Rubric:** 1.0, the version every earlier pass was graded under.
  `docs/RUBRIC.md`, `prompts/`, and all of `scripts/grading/` (harness,
  prompts, schema) are unchanged between `31a76b7` (the second final pass)
  and `38209e9`: `git diff --stat 31a76b7 38209e9` over those paths is empty.
- **Command:** run outside the cmux shims (see below), all nine dimensions,
  default settings (`GRADING_JOBS=6`):

  ```
  env PATH="$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e cmux-cli-shims -e 'cmux.app' | paste -sd: -)" \
    scripts/grading/run_pass.sh 38209e98c871b68d3ff4ba4ac87500264166fd7e 2026-12-08-final3
  ```
- **Ran:** 2026-12-08, 10:55 to 11:23 UTC.

## Files

For each dimension `<ID>`:

- `<ID>.md`: the merged report. It holds each criterion's verdict from each
  grader, the tie-break verdict, the merged verdict, and every grader's
  evidence and notes.
- `<ID>-claude.json`, `<ID>-codex.json`: raw grader output.
- `<ID>-tiebreak.json`: raw tie-break output, present only when the two
  graders split.

## Grader binaries

The second final pass ran `claude` and `codex` through cmux's `PATH`
wrappers, which injected hooks. This pass left the harness unchanged and
removed the wrapper directories from `PATH` before launching it. Before the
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
  `~/Library/Application Support/cmux`) contain none of the 16 Claude session
  IDs of this pass, and no path of this pass's clones. As a control, the 15
  Claude session IDs of the second final pass appear in two files under
  `~/.cmuxterm`, so the same search finds sessions that did go through the
  wrapper.
- The Codex logs name no MCP server and show no hook or computer-use call.
  Every "hook" match in them is repository text (the coordinator's drill
  hooks, rubric criterion SE3).

The `CMUX_*` environment variables of the launching terminal were inherited
as usual. Only `PATH` was changed, as instructed. No wrapper sat between the
harness and the real binaries.

## How the pass ran

**Clone.** Each grader run, tie-breaks included, got its own fresh clone
from `scripts/grading/make_clone.sh` (25 in all). In each,
`docs/SCORECARD.md` and `docs/scorecard/` were removed from every commit,
letter grades in commit messages were redacted, the original objects were
pruned, and the clone's own checks passed. No clone hard-failed. HEAD is the
rewrite of `38209e9` (for example `dda5334` in the RE Claude clone), not
`38209e9` itself. Its tree, `dc82300dca48c5bd91fe70b3b4b51ac7b8743881`, is
the tree of `38209e9` minus those two paths. That was checked here by
removing them from a scratch index of `38209e9` and running
`git write-tree`. `refs/replace/` resolves the full pinned SHA in the clone,
and several graders quote `git rev-parse 38209e98…^{tree} HEAD^{tree}` →
`dc82300d…` (both) in their evidence.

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

**Tie-break.** Seven dimensions split on nine criteria. Each dimension got
one fresh `claude -p` tie-break run in its own clone, given the criterion
text and both evidence lists, never a verdict:

| Criterion | Claude | Codex | Tie-break |
|---|---|---|---|
| RE6 | met | unmet | met |
| TE7 | unmet | met | met |
| OP2 | met | unmet | met |
| PL7 | met | unmet | met |
| PL8 | met | unmet | unmet |
| SE2 | met | unmet | met |
| DS8 | met | unmet | unmet |
| HO1 | met | unmet | unmet |
| HO2 | met | unmet | unmet |

AR and CI had no splits.

**Merge.** As in the earlier passes: a criterion is met only if both graders
marked it met with evidence, or the tie-break did. The letter was computed
by `scripts/grading/grade.py` from the merged criteria, using the rubric's
section 1 table. Each grader's own letter is shown in the merged report.

| Dimension | Claude | Codex | Merged |
|---|---|---|---|
| RE | A | A- | A |
| AR | A- | A- | A- |
| TE | B | A- | A- |
| CI | A- | A- | A- |
| OP | A- | D | A- |
| PL | A | B | A- |
| SE | A | D | A |
| DS | B- | B- | B- |
| HO | A | F | F |

Merged criteria left unmet: AR8, TE8, CI8, OP7, PL8, DS4, DS8, HO1, HO2.

## Earlier grades

No grader report cites `docs/SCORECARD.md`, `docs/scorecard/` or an earlier
grade. Checked by grepping every raw JSON file in this folder:

- `SCORECARD` and `scorecard` (any case) appear in no raw JSON file.
- `2026-12-06-baseline`, `2026-12-07-final`, `2026-12-08-final` (other than
  this run's own `run_id`), "baseline pass", "final pass",
  "earlier/previous/prior grade", `[grades redacted]` and "graded <letter>"
  appear in no raw JSON file.

## Documented test command

It passed in every grading clone that ran it. The `test_doc_paths` clone
failure of the second final pass is gone: no grader mentions
`test_doc_paths`, and no grader reports a failing test in an unmodified
tree. Quoted results:

- DS Claude: `uv sync --locked --extra dev && .venv/bin/python -m pytest -q -m 'not integration'`
  → `1949 passed, 1 skipped, 1 deselected`.
- DS Codex, TE Codex: the same command (TE Codex with `env -u DATABASE_URL`)
  → `1949 passed, 1 skipped, 1 deselected`.
- TE Claude: the same with `--cov --cov-branch` → `1949 passed, 1 skipped, 1 deselected`.
- TE tie-break: four runs, `1949 passed, 21 deselected` or `1949 passed, 21 skipped`.

The only `failed` lines in the raw output are TE Claude's deliberate
mutation runs for TE3 (a mutated engine line, killed by a test).

## Deviations and incidents

- **Grader binaries resolved outside cmux.** This is the one deviation from
  the second final pass's launch: `PATH` was filtered as described above.
  The harness, prompts, rubric and settings were not changed.
- **No grader failures, no reruns.** All 18 graders and all seven tie-breaks
  exited 0 on the first launch, each in its own clone. Every published
  report comes from exactly one Claude run, one Codex run and, where there
  was a split, one tie-break run.
- **One permission denial.** As in the second final pass, the SE Claude
  grader tried to `curl` a gitleaks release to scan history, and the `curl`
  ban refused it. It graded SE with other evidence. No other run hit a
  denial.
- **DS Claude did not install the ledger extra.** It marked DS4 unmet
  because `scripts/readme_numbers.py --check` exited 2 in its clone ("a test
  module was skipped at collection … 1949/1950 tests collected"), so it
  could not reconcile the README's 1,970-test and 21-Postgres counts. The
  DS Codex grader ran the same check in an environment it built and got a
  pass, but marked DS4 unmet on a different number (the exit code
  `ARCHITECTURE.md:120` gives for a failed outcome write). DS4 was unmet for
  both graders, so it did not go to the tie-break. The verdicts stand as the
  graders gave them.
- **Short final turns.** The DS Claude and TE Claude graders ran long
  checks as background tasks and waited on them, so their raw output shows
  a short `duration_ms` and few `num_turns` (the last turn only). The TE
  tie-break ran about 11 minutes, repeating the suite four times.
- **Isolation is by tool restriction, not by VM.** Same as the earlier
  passes: file reads were not sandboxed at the filesystem level.
- **Paths.** Some evidence cites temporary files under `/tmp` or
  `/private/tmp` that graders made during their runs. Those files were not
  kept. The command and output excerpts quoted beside them are the evidence.
- **Placeholder escaping.** `grade.py escape` rewrote placeholders in
  `SE-claude.json`, `SE-codex.json`, `SE-tiebreak.json` and `SE.md` for the
  pre-commit secret scan. Codex JSON was re-serialized when published
  (layout only; content unchanged). No other edit was made to grader output.
