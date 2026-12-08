# CI: CI and code hygiene

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A-, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| CI1 | C | met | met | — | **met** |
| CI2 | C | met | met | — | **met** |
| CI3 | B | met | met | — | **met** |
| CI4 | B | met | met | — | **met** |
| CI5 | B | met | met | — | **met** |
| CI6 | A | met | met | — | **met** |
| CI7 | A | met | met | — | **met** |
| CI8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](CI-claude.json), [codex](CI-codex.json).

## CI1 (C): met

> CI runs the test suite on every pull request and on every push to the default branch (workflow file).

**claude: met.** The tests workflow runs pytest on every pull_request and on every push to main. On a push it deselects only the golden data.js staleness test, which dashboard.yml:62 then runs after rebuilding. Note: in the clone, HEAD is 13fcbd0 and refs/replace/31a76b7… points to it. Both have the same tree and parents.

- `.github/workflows/tests.yml:7-11@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (on: push: branches: [main]; pull_request:; workflow_dispatch:)`
- `.github/workflows/tests.yml:94@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (pytest -v -m "$MARKERS" --cov ...)`
- `.github/workflows/tests.yml:133@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (pytest -v -m integration)`

**codex: met.** The workflow triggers on pull requests and pushes to main without path filters. It runs pytest, dispatcher tests, and Postgres integration tests. On pushes, the pytest selector excludes the dashboard freshness check.

- `.github/workflows/tests.yml:7@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:94@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:103@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:133@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## CI2 (C): met

> The test workflow is green on the graded SHA, or on its nearest default-branch ancestor that has a run (`gh run` output).

**claude: met.** The tests workflow is green on the graded SHA itself, with all five jobs passing.

- $ gh run list -R philipbergman6-glitch/TRADING-ROUTINE --commit 31a76b79c6cc463cde1a710b2a61447d0b28ff03 -> {"conclusion":"success","databaseId":48018312925,"event":"push","headBranch":"main","headSha":"31a76b79c6cc463cde1a710b2a61447d0b28ff03","workflowName":"tests"}
- `$ gh run view 48018312925 -> ✓ main tests · 48018312925 / ✓ golden-replay / ✓ typecheck / ✓ ledger / ✓ risk-engine / ✓ lint`

**codex: met.** The test workflow succeeded on the exact graded commit.

- $ gh run list --repo philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --commit 31a76b79c6cc463cde1a710b2a61447d0b28ff03 --limit 1 --json databaseId,headSha,status,conclusion -> [{"conclusion":"success","databaseId":48018312925,"headSha":"31a76b79c6cc463cde1a710b2a61447d0b28ff03","status":"completed"}]

## CI3 (B): met

> CI runs a linter and a formatter check, and both pass.

**claude: met.** CI runs both the ruff linter and the ruff formatter check. Both pass locally from the locked environment and in CI.

- `.github/workflows/tests.yml:30-33@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (ruff check --output-format=github . ; ruff format --check .)`
- `$ ruff check . -> All checks passed!`
- `$ ruff format --check . -> 107 files already formatted`
- `$ gh run view 48018312925 -> ✓ lint in 10s`

**codex: met.** CI runs both Ruff checks, and both passed locally using the locked dependencies.

- `.github/workflows/tests.yml:31@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:33@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ .venv/bin/ruff check . -> All checks passed!`
- `$ .venv/bin/ruff format --check . -> 107 files already formatted`

## CI4 (B): met

> CI runs a static type checker over at least the risk-engine package, and it passes.

**claude: met.** CI runs mypy --strict over risk_engine/, and it passes both locally and in CI.

- `.github/workflows/tests.yml:45-46@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (mypy)`
- `pyproject.toml [tool.mypy] files = ["risk_engine"], strict = true @31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ mypy -> Success: no issues found in 11 source files`
- `$ gh run view 48018312925 -> ✓ typecheck in 9s`

**codex: met.** CI invokes mypy in strict mode over the entire risk_engine package. All 11 source files passed.

- `.github/workflows/tests.yml:46@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `pyproject.toml:47@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `pyproject.toml:48@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ .venv/bin/mypy -> Success: no issues found in 11 source files`

## CI5 (B): met

> Over the last 30 runs of the test workflow on the default branch, at least 90% passed (`gh run list` output).

**claude: met.** All 30 of the last 30 tests runs on main succeeded (100%), and the newest of them is the run on the graded SHA.

- `$ gh run list -R philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main -L 30 --json conclusion,event -> [{"k":"push:success","n":30}]`
- `newest run listed: 48018312925 success 31a76b7 2026-12-08T08:18:20Z push; oldest of the 30: 47635302874 success 8d548a5 2026-12-06T09:51:12Z push`

**codex: met.** All 30 of the latest test workflow runs on main passed, a 100% pass rate against the 90% threshold.

- $ gh run list --repo philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --limit 30 --json conclusion --jq 'group_by(.conclusion)[] \| {conclusion: .[0].conclusion, count: length}' -> {"conclusion":"success","count":30}

## CI6 (A): met

> CI enforces a coverage floor and runs the offline golden-set replay (TE6) as a job.

**claude: met.** CI enforces coverage floors through a dedicated step that exits nonzero when a floor is missed. The offline golden replay runs as its own job, and both pass.

- `.github/workflows/tests.yml:95-96@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (python scripts/coverage_floor.py coverage.json)`
- `scripts/coverage_floor.py ENGINE_BRANCH_FLOOR = 90.0, TOTAL_LINE_FLOOR = 70.0 @31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:48-64@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (golden-replay job: pytest -v tests/test_replay.py; make demo)`
- $ python scripts/coverage_floor.py /tmp/ci-cov.json -> risk_engine branch coverage 477/504 = 94.6% (floor 90%) ok / whole-codebase line coverage 5728/6816 = 84.0% (floor 70%) ok; rc=0
- `$ pytest -q tests/test_replay.py -> 78 passed`
- `$ gh run view 48018312925 -> ✓ golden-replay in 12s`

**codex: met.** CI fails below 90% risk-engine branch coverage or 70% whole-codebase line coverage. A dedicated job replays all 27 cases offline through the real gates and checks each verdict and refusal reason.

- `.github/workflows/tests.yml:61@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:96@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/coverage_floor.py:28@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/coverage_floor.py:89@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replay.py:155@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replay.py:488@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:96@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:215@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ git ls-files 'replay/cases/*.json' \| wc -l -> 27`
- `$ .venv/bin/pytest -q tests/test_replay.py tests/test_coverage_floor.py -> 88 passed in 1.84s`

## CI7 (A): met

> The environment is reproducible: the lockfile is committed, CI installs from it, and the Python version is pinned.

**claude: met.** uv.lock is committed, and every tests.yml job installs with `uv sync --locked`. The Python version is pinned to an exact patch release in .python-version, which uv uses.

- `$ git ls-files uv.lock .python-version -> .python-version / uv.lock`
- `.python-version@31a76b79c6cc463cde1a710b2a61447d0b28ff03 -> 3.12.13`
- `.github/workflows/tests.yml:72-80@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (setup-uv pinned by commit hash, version 0.13.9; uv sync --locked --extra dev)`
- `$ uv sync --locked --extra dev && python --version -> Python 3.12.13`

**codex: met.** All five test workflow jobs install from the committed uv.lock with --locked. The local install selected the pinned Python version, 3.12.13.

- `$ git ls-files .python-version uv.lock -> .python-version uv.lock`
- `.python-version:1@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:26@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:43@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:59@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:80@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:131@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ uv sync --locked --extra dev -> Using CPython 3.12.13`

## CI8 (A): unmet

> No build or cache artifacts are tracked (`git ls-files`), and every tracked file over 500 KB is documented data with a stated rotation or archive policy.

**claude: unmet.** No build or cache artifacts are tracked. However, three tracked files exceed 500 KB, and none of them has a stated rotation or archive policy in the docs.

- $ git ls-files \| grep -E '(__pycache__\|\.pyc$\|\.egg-info\|dist/\|build/\|\.coverage\|coverage\.(json\|xml)$\|\.pytest_cache\|\.mypy_cache\|\.ruff_cache\|node_modules\|\.venv\|\.DS_Store\|htmlcov)' -> (no output)
- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1>512000' -> 993530 memory/RESEARCH-LOG.md / 791041 docs/brain/index.json / 722130 memory/TRADE-LOG.md`
- $ git grep -nEi 'rotat\|archiv' -- ':!memory/*' ':!docs/brain/*' -> no rotation/archive policy for these three files; docs/audits/2026-09-17/REPORT.md:138 only recommends keeping the research log as an archive

**codex: unmet.** Three tracked files exceed 500 KB, including the index that CI regenerates and commits. I found no rotation or archive policy covering those files. The replay guide describes how rotation affects citations, and the ADR’s size trigger applies to the separate state store.

- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1 > 500000' -> 791041 docs/brain/index.json 993530 memory/RESEARCH-LOG.md 722130 memory/TRADE-LOG.md`
- `.github/workflows/dashboard.yml:53@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/dashboard.yml:84@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `replay/README.md:54@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/adr/0012-run-records-live-in-the-state-store.md:239@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## Top gaps (as reported by each grader)

**claude:**
- CI8: document a rotation or archive policy for memory/RESEARCH-LOG.md (994 KB), memory/TRADE-LOG.md (722 KB) and docs/brain/index.json (791 KB), for example size-triggered archiving into dated files, or keep them under 500 KB.
- CI1 (robustness, already met): tests.yml deselects the `golden` marker on pushes to main, so the data.js staleness check runs on main only through dashboard.yml's path-filtered trigger.
- Local note, not a gap at the SHA: tests/test_doc_paths.py fails in the grading clone only because the protocol deletes docs/SCORECARD.md, a file README.md names.

**codex:**
- CI8 is the only unmet criterion. Document how the two logs and the generated index are retained or archived, including how replay citations survive rotation. Publishing the generated index outside the tracked tree would also remove it from the large-file inventory.
