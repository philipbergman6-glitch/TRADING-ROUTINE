# Run 2026-12-08-final

The second final grading pass of [`docs/RUBRIC.md`](../../RUBRIC.md) version
1.0, run under its section 4 protocol with the harness in
[`scripts/grading/`](../../../scripts/grading/README.md). It re-grades all
nine dimensions after tickets #292, #293, #294 and #295, which addressed the
gaps the [2026-12-07 final pass](../2026-12-07-final/README.md) left in RE,
AR, DS and HO. The table is in [`docs/SCORECARD.md`](../../SCORECARD.md).

- **Pinned SHA:** `31a76b79c6cc463cde1a710b2a61447d0b28ff03` (`origin/main`,
  "Merge pull request #301 from philipbergman6-glitch/300-weekly-spy").
- **Rubric:** 1.0, the version the baseline and the first final pass were
  graded under. `docs/RUBRIC.md`, `prompts/grader.v1.txt`,
  `prompts/tiebreak.v1.txt` and `scripts/grading/schema.json` are unchanged
  between `0017cfe` (the first final pass) and `31a76b7`. The harness changed
  in between only in `make_clone.sh` and `grade.py` (#295, history
  isolation).
- **Command:** `scripts/grading/run_pass.sh 31a76b79c6cc463cde1a710b2a61447d0b28ff03 2026-12-08-final`,
  all nine dimensions, default settings (`GRADING_JOBS=6`).
- **Ran:** 2026-12-08, 08:19 to 09:10 UTC.

## Files

For each dimension `<ID>`:

- `<ID>.md`: the merged report. It holds each criterion's verdict from each
  grader, the tie-break verdict, the merged verdict, and every grader's
  evidence and notes.
- `<ID>-claude.json`, `<ID>-codex.json`: raw grader output.
- `<ID>-tiebreak.json`: raw tie-break output, present only when the two
  graders split.

## How the pass ran

**Clone.** This is the first pass with the history-isolating
`scripts/grading/make_clone.sh` from #295. Each grader run, tie-breaks
included, got its own fresh clone (24 in all). In each, `docs/SCORECARD.md`
and `docs/scorecard/` were removed from every commit, letter grades in
commit messages were redacted, the original objects were pruned, and the
clone's own checks passed (no ref reaches those paths or a graded message,
`git fsck` finds no unreachable object, the working tree is clean). No clone
hard-failed. As the harness README says, HEAD is the rewrite of `31a76b7`
(`13fcbd0`), not `31a76b7` itself. Its tree is the same
(`09494c85fb104fae2c9fb33bd1715a1ddb0e6d98`), and `refs/replace/` resolves
the full pinned SHA. Several graders checked the tree match themselves and
quote it in their evidence.

**Graders.** Every dimension had two graders, 18 runs in all:

- **Claude:** `claude -p --model claude-opus-5-5` (Claude Code 2.1.339), with
  structured JSON output. Settings: no MCP servers (`--strict-mcp-config`
  with an empty config), project settings only, no session persistence.
  Disallowed tools: `WebFetch`, `WebSearch`, `Agent`, `curl`, and
  `gh issue|pr|api|search|browse`. See the incidents below for the cmux
  wrapper and one permission denial.
- **Codex:** `codex exec` (codex-cli 0.172.0), model `gpt-6.2-astra`,
  reasoning effort high, with structured output. Settings: user config
  ignored, ephemeral session, sandbox `workspace-write` with network on.

Both graders ran with the `gh` shim first on `PATH` (only `gh run list` and
`gh run view`), and with every credential-shaped environment variable
unset. The prompt is the section 4 prompt word for word from
`prompts/grader.v1.txt`, placeholders filled in, plus one line giving the
JSON envelope values. Each run's exact prompt is kept with the run's working
files outside the repo.

**Tie-break.** Six dimensions split on eleven criteria. Each dimension got one
fresh `claude -p` tie-break run in its own clone, given the criterion text
and both evidence lists, never a verdict:

| Criterion | Claude | Codex | Tie-break |
|---|---|---|---|
| RE6 | met | unmet | unmet |
| OP2 | met | unmet | met |
| PL7 | met | unmet | met |
| PL8 | met | unmet | met |
| SE2 | met | unmet | met |
| DS1 | met | unmet | met |
| DS4 | met | unmet | met |
| DS8 | met | unmet | unmet |
| HO1 | met | unmet | unmet |
| HO2 | met | unmet | unmet |
| HO7 | met | unmet | unmet |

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
| PL | A | B | A |
| SE | A | D | A |
| DS | A | D | A- |
| HO | A | F | F |

## Earlier grades

No grader report cites `docs/SCORECARD.md`, `docs/scorecard/` or an earlier
grade. Checked by grepping every raw JSON file in this folder:

- `SCORECARD` or `scorecard` appears in seven files (AR-claude, CI-claude,
  DS-claude, DS-codex, DS-tiebreak, TE-claude, TE-codex). Every match is the
  same thing: `tests/test_doc_paths.py` fails in the clone because README.md
  links `docs/SCORECARD.md`, which the protocol deletes, plus DS-tiebreak's
  citation of `make_clone.sh:21` (the list of hidden paths). None quotes a
  grade, target or gap from an earlier pass.
- `2026-12-06-baseline`, `2026-12-07-final`, "baseline pass", "final pass",
  "earlier/previous/prior grade", `[grades redacted]` and "graded <letter>"
  appear in no raw JSON file.

The Codex logs were checked the same way. No Codex `git status` listed a
deleted `docs/scorecard/` file (the first final pass's leak). Every mention
of `docs/scorecard/` or an earlier run in them is the grader prompt, rubric
section 4, the #295 entry in `docs/PROJECT-STATUS.md` naming the earlier run
notes, the `test_doc_paths.py` failure, or a commit message in `git log`
output. None is a grade.

## Deviations and incidents

- **No grader failures, no reruns.** All 18 graders and all six tie-breaks
  exited 0 on the first launch, each in its own clone. Every published
  report comes from exactly one Claude run, one Codex run and, where there
  was a split, one tie-break run.
- **The grader CLIs went through cmux's wrappers.** The pass was launched
  from a cmux terminal, whose `PATH` puts cmux shims for `claude` and
  `codex` ahead of the real binaries. The harness does not bypass them, so
  every grader and tie-break ran through them:
  - **Claude:** the wrapper added `--session-id` and a `--settings` file
    holding only cmux hooks (session start and stop, tool-use
    notifications, an inbox check on prompt submit and stop). So the
    settings were not project-only as intended. cmux's event log shows those
    hooks firing in all 15 Claude sessions. It redacts tool inputs and does
    not log what the hooks returned, so it cannot show whether a hook added
    text to a grader's context. It records no inbox delivery on this pane
    during the pass, and no grader's evidence or notes mentions a message
    from outside the clone. No transcript was kept (the grader project
    folders under `~/.claude/projects/` hold only an empty `memory/`).
  - **Codex:** the wrapper injects cmux hooks into `codex exec`, and can add
    a `cmux-cua` computer-use MCP server. The Codex logs name no MCP server
    except the harness's own empty config, and show no computer-use call.

  No verdict was changed because of this. The cmux event log has no record
  of the 2026-12-07 pass's grader sessions, so this pass may be the first
  to run this way. A future pass should be launched outside cmux, or the
  harness should resolve the real binaries.
- **One permission denial.** The SE Claude grader tried to `curl` a gitleaks
  release to scan history; the `curl` ban refused it. It graded SE with
  other evidence. No other run hit a denial.
- **The documented test command fails in a grading clone.**
  `tests/test_doc_paths.py` fails there because README.md links
  `docs/SCORECARD.md`, which the protocol deletes. The DS Codex grader
  marked DS1 unmet for it; the tie-break marked it met. Several other
  graders noted the failure and judged it an artifact of the protocol.
- **Long TE Claude run.** The TE Claude grader ran about 41 minutes (08:19 to
  09:00 UTC), against two to ten minutes for the other Claude graders. It
  ran its own long pytest loops in background tasks and waited on them. Its
  result and the RE Claude result are the final turn after such a task
  finished, which is why their `duration_ms` and `num_turns` in the raw
  output are small.
- **Isolation is by tool restriction, not by VM.** Same as the earlier
  passes: file reads were not sandboxed at the filesystem level.
- **Paths.** Some evidence cites temporary files under `/tmp` or
  `/private/tmp` that graders made during their runs. Those files were not
  kept. The command and output excerpts quoted beside them are the evidence.
- **Placeholder escaping.** `grade.py escape` rewrote placeholders in
  `SE-claude.json`, `SE-tiebreak.json` and `SE.md` for the pre-commit secret
  scan. Codex JSON was re-serialized when published (layout only; content
  unchanged). No other edit was made to grader output.
