# Run 2026-12-06-baseline

The baseline grading pass of [`docs/RUBRIC.md`](../../RUBRIC.md) version 1.0,
run under its section 4 protocol. The table is in
[`docs/SCORECARD.md`](../../SCORECARD.md).

- **Pinned SHA:** `8d548a53` (`origin/main`, "Merge pull request #253 … docs/rubric-239").
- **Rubric:** 1.0, frozen when this pass started (2026-12-06 09:55 UTC).
- **Calibration** (rubric section 6): dimension RE at `f45a763` graded **F**
  by both graders, with no splits. The bar was C or below, so it passed. Report:
  [`../calibration/RE.md`](../calibration/RE.md).

## Files

For each dimension `<ID>`:

- `<ID>.md`: the merged report. It holds each criterion's verdict from each
  grader, the tie-break verdict, the merged verdict, and every grader's
  evidence and notes.
- `<ID>-claude.json`, `<ID>-codex.json`: raw grader output.
- `<ID>-tiebreak.json`: raw tie-break output, present only when the two
  graders split.

## How the pass ran

**Clone.** Each grader run, tie-breaks included, got its own fresh clone,
made like this:

```
git clone --no-local --no-checkout <repo> <dir>
git checkout --detach 8d548a5
git remote remove origin
# delete every remaining ref, so only the history of 8d548a5 is reachable
git reflog expire --expire=now --all
git gc --prune=now
rm -rf docs/SCORECARD.md docs/scorecard
```

Neither `docs/SCORECARD.md` nor `docs/scorecard/` existed at the pinned SHA.
The clone holds no credentials or secrets file.

**Graders.** Every dimension had two graders, 18 runs in all:

- **Claude:** `claude -p --model claude-opus-5-5` (Claude Code 2.1.337), with
  structured JSON output (`--json-schema`). Settings: no MCP servers
  (`--strict-mcp-config` with an empty config), project settings only (no
  user hooks or memory), no session persistence. Disallowed tools:
  `WebFetch`, `WebSearch`, `Agent`, `curl`, and `gh issue|pr|api|search|browse`.
- **Codex:** `codex exec` (codex-cli 0.172.0), model `gpt-6.2-astra`,
  reasoning effort high, with structured output (`--output-schema`).
  Settings: user config ignored, ephemeral session, `apps`, `browser_use`,
  `computer_use` and `in_app_browser` disabled. Sandbox `workspace-write`,
  with network on so the grader could install locked dependencies and query
  CI.

Both graders ran with a `gh` shim first on `PATH`. The shim allows only
`gh run list` and `gh run view`; every other `gh` command exits with an
error. The credential environment variables (`*_API_KEY`, `GH_TOKEN`,
`GITHUB_TOKEN`) were unset. The prompt is the section 4 prompt word for word,
with the placeholders filled in. One line was appended, giving the values
for the JSON envelope fields (`run_id`, `sha`, `dimension`, `grader`). Each
run's exact prompt is kept with the run's working files outside the repo.

**Tie-break.** Where the two graders split on a criterion, a third fresh
`claude -p` context decided it. Each dimension with splits got one
tie-break run, and that run decided each of its split criteria on its own
terms. The tie-break grader got the criterion text and both evidence lists.
It did not get either grader's verdict or notes. It worked in its own fresh
clone, so it could check the evidence.

**Merge.** The rubric's rule that a criterion with no cited evidence is
unmet (section 1) was applied mechanically. A criterion is met only if both
graders marked it met with evidence, or the tie-break did. The letter grade
was then computed by script from the merged criteria, using the section 1
table. Each grader's own `grade` field is kept in its raw JSON. The merged
report shows the letter that each grader's verdicts produce on their own.

## Deviations and incidents

- **Calibration rubric path.** `f45a763` predates `docs/RUBRIC.md`, so the
  calibration prompt pointed at a copy of RUBRIC.md 1.0 outside the clone.
  Nothing else about the calibration differs.
- **Duplicate Claude runs (harness bug).** A shell bug (an empty bash 3.2
  array under `set -u`) made the first launch of the nine Claude runs exit
  before the grader started. After the fix, three of those queued jobs
  (SE, DS, HO) ran anyway, alongside the relaunched batch:
  - **SE:** the first run finished before the second started. Only the
    second run's output was kept.
  - **HO:** the second run truncated the first run's output file when it
    started. The first run's verdicts gave F. The second run is the one
    published. It split with Codex on HO3 and HO6, and the tie-break
    decided those.
  - **DS:** two runs shared one clone for about 90 seconds. Both were
    killed. DS was then graded by a single clean run in a fresh clone,
    which is the run published.

  Every dimension's published report comes from exactly one Claude run and
  one Codex run.
- **Isolation is by tool restriction, not by VM.** The graders' file reads
  were not sandboxed at the filesystem level. Keeping them away from the
  tracker, pull requests and targets relied on the `gh` shim, the
  disallowed-tool list, the clone holding only the pinned history, and the
  prompt itself. No grader output cites content from the issue tracker, a
  pull request or earlier grades. The only mentions are one Codex command
  that excludes `docs/SCORECARD.md` and `docs/scorecard/` by path (names it
  took from the rubric), and repo code that calls `gh issue create`.
- **Paths.** Some evidence cites temporary files under `/private/tmp` that
  graders made during their runs, such as coverage JSON or mutation copies.
  Those files were not kept. The command and output excerpts quoted beside
  them are the evidence.
- **Placeholder escaping.** Some quoted evidence (template placeholders
  such as the value `your_alpaca_api_key_here` after `ALPACA_API_KEY=`, and variable names
  after `API_KEY:`) set off the repository's pre-commit secret scan. In the
  committed JSON and reports, the value after `…KEY=` / `…KEY:` (and the
  like) is wrapped in angle brackets, e.g. `API_KEY=<your_alpaca_api_key_here>`.
  This was the only edit made to grader output, and the calibration files
  got the same treatment. None of the escaped values is a credential: each
  is a committed template placeholder or a variable name.
