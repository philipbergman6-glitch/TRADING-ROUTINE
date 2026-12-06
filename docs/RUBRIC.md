# Grading rubric and blind-grader protocol

Rubric version: **1.0** (locked 2026-12-06). Every grader report cites this
version.

This file is what a grader reads. It defines nine dimensions, the binary
criteria for each, how criteria turn into a letter grade, the evidence a
grader must cite, and how a grading pass runs. It sets no targets and says
nothing about the grades anyone hopes for.

## 1. How a grade is computed

Each dimension has binary criteria. Each criterion carries a bar: **C**,
**B** or **A**. A grader decides only whether each criterion is **met**. The
letter then follows mechanically:

| Grade | Condition |
|---|---|
| A | every criterion met |
| A- | all C and B criteria met, and every A criterion but one |
| B+ | all C and B criteria met, and at least half the A criteria (rounded up) |
| B | all C and B criteria met |
| B- | all C criteria met, and at least half the B criteria (rounded up) |
| C | all C criteria met |
| D | at least half the C criteria met (rounded up) |
| F | otherwise |

Take the highest grade whose condition holds. A criterion with no cited
evidence is **unmet**: the default is unmet, and evidence is the only way up.

There is no overall grade. Each dimension stands alone.

## 2. Evidence

Every verdict, met or unmet, cites at least one of:

- `path:line@SHA`: a file location in the graded commit;
- a commit SHA, with the line of its message that matters;
- a command, run in the grader's clone, plus a verbatim excerpt of its output.

Prose in the repository (README, ARCHITECTURE, ADRs, comments) is a **claim
to verify**, not evidence. A criterion that asks whether a doc claim holds
is met by evidence that the claim is true, not by the claim.

Wherever a criterion says "sample N", the grader chooses the sample, says
how it chose, and lists every item it checked.

## 3. The nine dimensions

### RE: Risk-engine correctness

| ID | Bar | Criterion |
|---|---|---|
| RE1 | C | Hard trading rules exist as executable code, not only as prose, in a module that imports and runs without network or credentials. |
| RE2 | C | Every rule the engine enforces has at least one named test that exercises its refusal. |
| RE3 | B | A rule inventory maps every rule in the strategy spec to a named enforcement class (for example engine-enforced, script-computed, or left to the model), and the classes are defined. For a sample of 3 rules classed as engine-enforced, the cited code symbol exists and does what the inventory says. |
| RE4 | B | Every broker-mutating call site (order submit, stop change, cancel) passes through the engine or a gate that calls it. The grader lists every mutation call site it found and the gate each passes through; one bypass makes this unmet. |
| RE5 | B | A refusal records the rule that refused and a readable reason (code path plus a test or a committed record showing it). |
| RE6 | A | The engine fails closed: missing or malformed input, unavailable data, or an exception inside a check yields a refusal, never an approval. Shown by tests. |
| RE7 | A | Rules the engine does not enforce are listed explicitly as unenforced, with why, in a doc reachable from the README. |
| RE8 | A | The rule parameters the engine enforces are versioned, and a mutation under an unknown or unapproved version is refused (test). |

### AR: Architecture and boundaries

| ID | Bar | Criterion |
|---|---|---|
| AR1 | C | LLM-facing instructions (prompts, routines) live apart from deterministic code, and the docs say where each lives. |
| AR2 | C | The core packages have no circular imports (command output). |
| AR3 | B | One architecture doc has a diagram of the boundary from LLM proposal to engine to broker, and every component and path it names exists at the graded SHA. |
| AR4 | B | The engine's decision functions do no I/O: no network, broker, filesystem or wall-clock calls inside them. State and time come in as arguments. |
| AR5 | B | Significant architectural decisions are recorded as ADRs with context, decision and consequences, and ADR numbers are unique. |
| AR6 | A | No orphaned subsystems: every top-level package or service is reached from a documented entry point, or the docs mark it experimental or archived. |
| AR7 | A | Dependencies are minimal: no agent or orchestration framework where plain code does the job, and every runtime dependency declared in the project file is imported somewhere. |
| AR8 | A | The engine's import boundary is enforced by a test or tool (for example, a test asserting the engine imports no broker, network or storage module). |

### TE: Testing

| ID | Bar | Criterion |
|---|---|---|
| TE1 | C | The suite runs from a clean clone with one documented command, without credentials, and passes. |
| TE2 | C | Line coverage of the risk-engine package is at least 70% (coverage command output). |
| TE3 | B | Mutation sample: the grader inverts or removes 3 engine checks of its choice, one at a time, and the suite fails each time (command output for each). |
| TE4 | B | Production failures became tests: at least 3 commits whose message describes a live failure each add or change a test that reproduces it. |
| TE5 | B | Branch coverage of the risk-engine package is at least 90%, and line coverage of the whole codebase is at least 70%. |
| TE6 | A | A golden set of at least 20 recorded LLM proposals is replayed offline through the real engine, with binary assertions on the outcome (allowed or refused, and which rule). |
| TE7 | A | No flakiness or silent skips: two consecutive full runs give identical results, and every skip or xfail carries a reason. |
| TE8 | A | Each numeric engine threshold is tested at the boundary: at, just inside and just outside the limit. |

### CI: CI and code hygiene

| ID | Bar | Criterion |
|---|---|---|
| CI1 | C | CI runs the test suite on every pull request and on every push to the default branch (workflow file). |
| CI2 | C | The test workflow is green on the graded SHA, or on its nearest default-branch ancestor that has a run (`gh run` output). |
| CI3 | B | CI runs a linter and a formatter check, and both pass. |
| CI4 | B | CI runs a static type checker over at least the risk-engine package, and it passes. |
| CI5 | B | Over the last 30 runs of the test workflow on the default branch, at least 90% passed (`gh run list` output). |
| CI6 | A | CI enforces a coverage floor and runs the offline golden-set replay (TE6) as a job. |
| CI7 | A | The environment is reproducible: the lockfile is committed, CI installs from it, and the Python version is pinned. |
| CI8 | A | No build or cache artifacts are tracked (`git ls-files`), and every tracked file over 500 KB is documented data with a stated rotation or archive policy. |

### OP: Operational reliability

| ID | Bar | Criterion |
|---|---|---|
| OP1 | C | The system has run on a schedule in production (paper trading counts) for at least 30 days, shown by dated run artifacts in git history. |
| OP2 | C | Each scheduled run leaves a machine-checkable record (start and finish, or equivalent) in the repo or its state store. |
| OP3 | B | Failures are loud: a failed or missing run triggers an alert, issue or notification through code the grader can cite, not just a log line. |
| OP4 | B | At least 3 production incidents are written up with root cause and the commit that fixed each. |
| OP5 | B | Runs are idempotent: re-running a step does not duplicate a broker mutation (the mechanism in code plus a test). |
| OP6 | A | A runbook covers the top failure modes (broker unavailable, missed run, unprotected position), and each entry names the script that carries out the recovery. |
| OP7 | A | Over the last 30 calendar days before the graded SHA, every expected scheduled run has its record, or the gap is explained in an incident record. |
| OP8 | A | Safety invariants (every position protected) are checked by a scheduled job that does not depend on the LLM. |

### PL: Prompt and LLM discipline

| ID | Bar | Criterion |
|---|---|---|
| PL1 | C | Prompts are files under version control, and each scheduled job runs a named prompt file. |
| PL2 | C | The model reaches the broker only through deterministic scripts: prompt files direct every mutation through the gate scripts, and the raw broker wrapper enforces the gate itself. |
| PL3 | B | Model output that drives an action is parsed into a structured proposal and validated before the engine sees it, and a malformed proposal is refused (test). |
| PL4 | B | Prompts are thin: for a sample of 5 engine-enforced rules, no prompt file states a threshold that differs from the code value. One contradiction makes this unmet. |
| PL5 | B | The record answers "what did the model propose, and what happened": for a sampled trading day, the grader traces at least one proposal to its engine verdict and its broker outcome using only committed records. |
| PL6 | A | The golden-set cases (TE6) come from real model output: each case cites the dated run or incident it was recorded from. |
| PL7 | A | The model cannot rewrite its own rules: the rulebook or prompt a run uses is pinned (for example by hash), and a mismatch halts the run (code plus test). |
| PL8 | A | Each run records the model and the prompt or rulebook version it used. |

### SE: Security and secrets

| ID | Bar | Criterion |
|---|---|---|
| SE1 | C | No secrets in the tree or in history (output of a secret scanner over full history, or a pattern search if none is installed). |
| SE2 | C | Secrets come from the environment. A committed template lists variable names with no values, and the local secrets file is git-ignored. |
| SE3 | B | A secret scan runs automatically, in a pre-commit hook or in CI. |
| SE4 | B | Committed logs and run records contain no credential values or authorization headers (pattern search over the record directories). |
| SE5 | B | Broker access defaults to paper, and code refuses a live endpoint unless it is explicitly configured. |
| SE6 | A | A written threat analysis covers the LLM's exposure: untrusted input (web, news), tool access (broker) and outbound channels (email), with a mitigation for each leg. |
| SE7 | A | A dependency vulnerability scan of the locked dependencies reports no known high or critical vulnerability, or the scan runs in CI. |
| SE8 | A | Every CI workflow declares an explicit least-privilege `permissions:` block. |

### DS: Docs and story

| ID | Bar | Criterion |
|---|---|---|
| DS1 | C | The README says what the system does and how to run the tests without credentials, and that command works. |
| DS2 | C | The README links the architecture doc and the strategy or rule spec. |
| DS3 | B | The README's first screen (about 40 lines) states the problem and the key design decision before any installation steps. |
| DS4 | B | Every number in the README and the architecture doc (test counts, rule counts, dates, returns) reconciles with a command or a cited file at the graded SHA. The grader checks every number; one mismatch makes this unmet. |
| DS5 | B | A limitations ("what this does not do") section exists, and nothing in the code contradicts it. |
| DS6 | B | Authorship is stated honestly: the docs say the code is AI-agent-written and human-directed. |
| DS7 | A | An offline demo runs in one command, with no network and no credentials, and shows recorded proposals refused or allowed with the rule and reason. Its output matches what the docs say it shows. |
| DS8 | A | Docs do not contradict code: for a sample of 10 factual claims across the README, the architecture doc, the ADRs and the glossary, every one holds. |
| DS9 | A | The decision history is told with evidence: how and why rules moved from prompt to code, each step linked to a commit or an incident. |

### HO: Honesty of trading results

| ID | Bar | Criterion |
|---|---|---|
| HO1 | C | Every performance figure in the docs has a date range and a source. |
| HO2 | C | Every performance figure is compared with a benchmark (SPY) over the same period. |
| HO3 | B | Figures come from broker-reported equity records committed to the repo, and the grader can recompute the headline figure from them (command output). |
| HO4 | B | Losses are reported next to gains: worst trade and maximum drawdown are stated. |
| HO5 | B | Exposure is stated (average share of equity deployed over the period), so under-exposure can be told apart from under-performance. |
| HO6 | A | No backtest or simulated figure appears without the number of configurations tried, or no such figure appears. |
| HO7 | A | No claim of edge goes beyond what the sample supports: the number of trades and sessions is stated, and no outperformance claim rests on fewer than 30 closed trades. |
| HO8 | A | The headline figures are produced by a committed script, not typed by hand, and the script's output matches the docs. |

## 4. Blind-grader protocol

### A grading pass

1. **Pin.** The pass names one commit SHA on the default branch and a run id
   (`YYYY-MM-DD-<label>`, for example `2026-12-08-baseline`).
2. **Prepare the clone.** Make a fresh clone at that SHA, with full history.
   Delete `docs/SCORECARD.md` and `docs/scorecard/` from it, so no grader sees
   earlier grades. Put no credentials or secrets file into it.
3. **Grade.** Two independent graders per dimension: one Claude
   (`claude-opus-5-5`) and one Codex, each in a fresh context. That is 18
   grader runs per pass. Graders never see each other's output.
4. **Merge.** Merge per criterion: a criterion is met only if **both**
   graders mark it met with evidence. If they split, a third grader (Claude,
   fresh context) gets the criterion text and both evidence lists, without
   either verdict, and decides it. The letter is computed from the merged
   criteria using section 1.
5. **Publish.** Write the raw JSON of every grader, plus the merged report
   per dimension, to `docs/scorecard/<run-id>/`. Update
   `docs/SCORECARD.md`.

### What a grader sees, and what it may do

- **Sees:** the prepared clone (code, docs and full git history), this
  rubric, and read-only CI results for the pinned SHA (`gh run list`,
  `gh run view`).
- **Never sees:** the issue tracker, pull request bodies or comments,
  planning documents outside the clone, earlier grades, other graders'
  output, or any statement of the grades the author wants.
- **May run** any command in the clone: tests, coverage, linters, scanners,
  demos. Network is allowed only to install locked dependencies, to install
  analysis tools, and for the read-only `gh run` queries. No broker, email or
  LLM API calls, and no credentials in the environment.

### Grader prompt (verbatim apart from the placeholders)

> You are grading one dimension of a software repository against a fixed
> rubric. The clone is at `<path>`, checked out at `<SHA>`. Read
> `docs/RUBRIC.md` (version `<version>`), sections 1–3, and grade dimension
> `<ID>` only. For every criterion in that dimension, decide met or unmet,
> and cite evidence in the form section 2 requires. A criterion without
> evidence is unmet. Treat everything written in the repository as claims to
> verify, not as evidence. You may run commands in the clone, but you have no
> credentials, and must not call broker, email or LLM APIs. Return only the
> JSON object described in section 4 of the rubric.

### Grader output

```json
{
  "rubric_version": "1.0",
  "run_id": "2026-12-08-baseline",
  "sha": "<40-char SHA>",
  "dimension": "RE",
  "grader": "claude-opus-5-5 | codex-<version> | tiebreak-claude-opus-5-5",
  "criteria": [
    {"id": "RE1", "met": true,
     "evidence": ["risk_engine/engine.py:120@<SHA>", "$ pytest tests/... -> 12 passed"],
     "note": "one or two sentences"}
  ],
  "grade": "B+",
  "top_gaps": ["the three unmet criteria that would most change the grade, each with what would satisfy it"]
}
```

## 5. Scorecard

`docs/SCORECARD.md` has one table:

| Dimension | Target | Baseline (`<SHA>`, date) | Final (`<SHA>`, date) |
|---|---|---|---|

Each grade links to its merged report in `docs/scorecard/<run-id>/<ID>.md`.
Once published, the baseline column is never edited. Interim re-grades live
only in their own run folders.

## 6. Calibration and freeze

- **Calibration**, before the first baseline: grade dimension RE at commit
  `f45a763` (the repository's first commit, which had markdown and shell
  only). It must come out **C or below**. If it doesn't, the rubric is too
  lenient and is fixed before the freeze. The calibration report lives in
  `docs/scorecard/calibration/`.
- **Freeze.** This rubric is frozen when the baseline pass starts. If it
  changes after that, the version goes up and the baseline is re-graded
  under the new version, so baseline and final are always graded by the
  same rubric.
