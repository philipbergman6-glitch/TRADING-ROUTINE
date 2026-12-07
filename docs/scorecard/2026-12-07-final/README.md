# Run 2026-12-07-final

The final grading pass of [`docs/RUBRIC.md`](../../RUBRIC.md) version 1.0,
run under its section 4 protocol with the harness in
[`scripts/grading/`](../../../scripts/grading/README.md). The table is in
[`docs/SCORECARD.md`](../../SCORECARD.md).

- **Pinned SHA:** `0017cfe5410be1bf2b587a163c5a440146e5fae4` (`origin/main`,
  "Merge pull request #290 from philipbergman6-glitch/272-ci-hygiene").
- **Rubric:** 1.0, the version the baseline was graded under. `docs/RUBRIC.md`
  is unchanged between the baseline SHA `8d548a5` and `0017cfe`.
- **Command:** `scripts/grading/run_pass.sh 0017cfe5410be1bf2b587a163c5a440146e5fae4 2026-12-07-final`,
  all nine dimensions, default settings (`GRADING_JOBS=6`).
- **Ran:** 2026-12-07, 08:30 to 08:49 UTC.

## Files

For each dimension `<ID>`:

- `<ID>.md`: the merged report. It holds each criterion's verdict from each
  grader, the tie-break verdict, the merged verdict, and every grader's
  evidence and notes.
- `<ID>-claude.json`, `<ID>-codex.json`: raw grader output.
- `<ID>-tiebreak.json`: raw tie-break output, present only when the two
  graders split.

## How the pass ran

**Clone.** Each grader run, tie-breaks included, got its own fresh clone
from `scripts/grading/make_clone.sh`: cloned with `--no-local --no-checkout`,
detached at `0017cfe`, origin removed, every other ref deleted, reflog
expired and garbage collected, then `docs/SCORECARD.md` and `docs/scorecard/`
deleted from the working tree. The clone holds no credentials or secrets
file.

**Graders.** Every dimension had two graders, 18 runs in all:

- **Claude:** `claude -p --model claude-opus-5-5` (Claude Code 2.1.337), with
  structured JSON output. Settings: no MCP servers (`--strict-mcp-config`
  with an empty config), project settings only, no session persistence.
  Disallowed tools: `WebFetch`, `WebSearch`, `Agent`, `curl`, and
  `gh issue|pr|api|search|browse`. No run hit a permission denial.
- **Codex:** `codex exec` (codex-cli 0.172.0), model `gpt-6.2-astra`,
  reasoning effort high, with structured output. Settings: user config
  ignored, ephemeral session, sandbox `workspace-write` with network on.

Both graders ran with the `gh` shim first on `PATH` (only `gh run list` and
`gh run view`), and with every credential-shaped environment variable
unset. The prompt is the section 4 prompt word for word from
`prompts/grader.v1.txt`, placeholders filled in, plus one line giving the
JSON envelope values. Each run's exact prompt is kept with the run's working
files outside the repo.

**Tie-break.** Six dimensions split on seven criteria. Each got one fresh
`claude -p` tie-break run in its own clone, given the criterion text and
both evidence lists, never a verdict:

| Criterion | Claude | Codex | Tie-break |
|---|---|---|---|
| RE6 | met | unmet | unmet |
| AR3 | unmet | met | unmet |
| OP2 | met | unmet | met |
| SE2 | met | unmet | met |
| DS5 | met | unmet | met |
| HO1 | met | unmet | unmet |
| HO7 | met | unmet | unmet |

TE, CI and PL had no splits.

**Merge.** As in the baseline: a criterion is met only if both graders
marked it met with evidence, or the tie-break did. The letter was computed
by `scripts/grading/grade.py` from the merged criteria, using the rubric's
section 1 table. Each grader's own letter is shown in the merged report.

## Deviations and incidents

- **No grader failures, no reruns.** All 18 graders and all six tie-breaks
  exited 0 on the first launch, each in its own clone. Every published
  report comes from exactly one Claude run, one Codex run and, where there
  was a split, one tie-break run.
- **Earlier grades were reachable in the clone's git history.** The
  baseline pass was committed before `0017cfe`, so `docs/SCORECARD.md` and
  `docs/scorecard/2026-12-06-baseline/` are part of the pinned SHA's
  history. `make_clone.sh` deletes them from the working tree, as rubric
  section 4 step 2 says, but not from history. At the baseline this did not
  arise, because neither path existed at `8d548a5`. What was seen:
  - Every Codex grader ran `git status`, which lists the deleted files
    (`D docs/scorecard/2026-12-06-baseline/AR-claude.json` and so on). That
    shows the file names, not their content. Several Codex graders then
    excluded those paths from their searches by name.
  - The SE Claude grader ran `git log --all -p | grep` for secret patterns
    over all history. Its SE1 evidence says the only matches were false
    positives, including "earlier scorecard JSON quoting the same regex". So
    some lines of baseline grader output passed through that grader's
    context.
  - The Codex logs show no command that read a baseline report or
    `SCORECARD.md` content: no `git show`, `git log -p` or `git grep` over
    `docs/scorecard/` and no excerpt of a baseline grade, target or gaps
    section. The Claude graders ran without session persistence, so their
    commands are not kept and cannot be audited the same way. Only their
    returned evidence can be checked, and none of it cites a baseline grade
    or target.
  - Repository content at the pinned SHA also names the baseline. For
    example, a test comment points at "the OP7 gap in
    docs/scorecard/2026-12-06-baseline/OP.md". That is part of the graded
    commit, not something the harness exposed.

  No verdict was changed because of this. The grades are what the graders
  returned.
- **Isolation is by tool restriction, not by VM.** Same as the baseline:
  file reads were not sandboxed at the filesystem level. Mentions of
  `gh issue` and `gh api` in the Codex logs are lines of repository files
  the graders read (alerting scripts, `docs/RUNBOOK.md`,
  `docs/THREAT-MODEL.md`), not commands they ran.
- **Paths.** Some evidence cites temporary files under `/tmp` or
  `/private/tmp` that graders made during their runs, such as coverage JSON
  or mutation logs. Those files were not kept. The command and output
  excerpts quoted beside them are the evidence.
- **Placeholder escaping.** `grade.py escape` ran and found nothing to
  escape in this run. Codex JSON was re-serialized when published (layout
  only; content unchanged). No other edit was made to grader output.
