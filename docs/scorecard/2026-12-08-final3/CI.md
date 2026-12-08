# CI: CI and code hygiene

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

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

**claude: met.** The tests workflow runs on every pull request and on every push to main. Its jobs run pytest, both the non-integration suite and the integration suite against real Postgres.

- `.github/workflows/tests.yml:7-11@38209e98c871b68d3ff4ba4ac87500264166fd7e (on: push: branches: [main]; pull_request:; workflow_dispatch:)`
- `.github/workflows/tests.yml:94@38209e98c871b68d3ff4ba4ac87500264166fd7e (pytest -v -m "$MARKERS" --cov ...)`
- `.github/workflows/tests.yml:133@38209e98c871b68d3ff4ba4ac87500264166fd7e (pytest -v -m integration)`

**codex: met.** Every pull request and every push to main triggers the Python, dispatcher and Postgres integration tests. Pushes exclude the dashboard freshness test from the Python job.

- `.github/workflows/tests.yml:7@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:90@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:103@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:133@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## CI2 (C): met

> The test workflow is green on the graded SHA, or on its nearest default-branch ancestor that has a run (`gh run` output).

**claude: met.** The test workflow ran on the graded SHA itself and passed, with all five jobs green.

- $ gh run list --workflow tests.yml --commit 38209e98c871b68d3ff4ba4ac87500264166fd7e -> completed	success	Merge pull request #311 ...	tests	main	push	48044335951
- $ gh run view 48044335951 --json headSha,conclusion -> {"conclusion":"success","event":"push","headBranch":"main","headSha":"38209e98c871b68d3ff4ba4ac87500264166fd7e"}
- `$ gh run view 48044335951 -> ✓ typecheck, ✓ ledger, ✓ golden-replay, ✓ risk-engine, ✓ lint`

**codex: met.** The test workflow succeeded on the exact graded SHA.

- $ gh run list -R philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --commit 38209e98c871b68d3ff4ba4ac87500264166fd7e --json databaseId,headSha,conclusion,status -> [{"conclusion":"success","databaseId":48044335951,"headSha":"38209e98c871b68d3ff4ba4ac87500264166fd7e","status":"completed"}]

## CI3 (B): met

> CI runs a linter and a formatter check, and both pass.

**claude: met.** CI runs the ruff linter and the ruff format check. Both passed in the run on the graded SHA and both pass locally.

- `.github/workflows/tests.yml:30-33@38209e98c871b68d3ff4ba4ac87500264166fd7e (ruff check; ruff format --check)`
- `$ gh run view --job=147401463612 --log \| grep 'already formatted' -> lint	ruff format --check	... 111 files already formatted`
- `$ .venv/bin/ruff check . -> All checks passed!`
- `$ .venv/bin/ruff format --check . -> 111 files already formatted`

**codex: met.** CI runs both Ruff checks. Both also passed locally with the locked dependencies.

- `.github/workflows/tests.yml:31@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:33@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ uv run --locked --no-sync ruff check . -> All checks passed!`
- `$ uv run --locked --no-sync ruff format --check . -> 111 files already formatted`

## CI4 (B): met

> CI runs a static type checker over at least the risk-engine package, and it passes.

**claude: met.** CI runs mypy --strict over risk_engine/. It passed in CI and passes locally.

- `.github/workflows/tests.yml:45-46@38209e98c871b68d3ff4ba4ac87500264166fd7e (mypy)`
- `pyproject.toml:45-48@38209e98c871b68d3ff4ba4ac87500264166fd7e (files = ["risk_engine"], strict = true)`
- `$ gh run view --job=147401463031 --log -> typecheck	mypy	... Success: no issues found in 11 source files`
- `$ .venv/bin/mypy -> Success: no issues found in 11 source files`

**codex: met.** CI runs mypy in strict mode over the risk_engine package. All 11 source files passed.

- `.github/workflows/tests.yml:46@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `pyproject.toml:47@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `pyproject.toml:48@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ uv run --locked --no-sync mypy -> Success: no issues found in 11 source files`

## CI5 (B): met

> Over the last 30 runs of the test workflow on the default branch, at least 90% passed (`gh run list` output).

**claude: met.** All of the last 30 test-workflow runs on main passed (30 of 30, 100%). They span only about two days.

- $ gh run list --workflow tests.yml --branch main --limit 30 -> 30 rows, all 'completed	success' (from 48044335951 on 2026-12-08T10:53:45Z back to 47639261921 on 2026-12-06T10:35:28Z)

**codex: met.** All 30 most recent test workflow runs on main passed, exceeding the 90% threshold.

- $ gh run list -R philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --limit 30 --json conclusion --jq '{runs:length,passed:(map(select(.conclusion=="success"))\|length)}' -> {"passed":30,"runs":30}

## CI6 (A): met

> CI enforces a coverage floor and runs the offline golden-set replay (TE6) as a job.

**claude: met.** CI enforces two coverage floors through a script that exits non-zero when one is missed. It also runs the offline golden replay (27 case files) as its own job, which passed.

- `.github/workflows/tests.yml:95-96@38209e98c871b68d3ff4ba4ac87500264166fd7e (python scripts/coverage_floor.py coverage.json)`
- `scripts/coverage_floor.py:28-29,89@38209e98c871b68d3ff4ba4ac87500264166fd7e (ENGINE_BRANCH_FLOOR = 90.0; TOTAL_LINE_FLOOR = 70.0; return 1 if missed else 0)`
- $ gh run view --job=147401463581 --log -> risk_engine branch coverage 541/572 = 94.6% (floor 90%) ok / whole-codebase line coverage 6051/7168 = 84.4% (floor 70%) ok
- `.github/workflows/tests.yml:48-64@38209e98c871b68d3ff4ba4ac87500264166fd7e (golden-replay job: pytest -v tests/test_replay.py; make demo)`
- `$ gh run view --job=147401463526 --log -> ============================== 78 passed in 1.32s ==============================`
- `$ ls replay/cases \| wc -l -> 27`

**codex: met.** CI fails below 90% risk-engine branch coverage or 70% whole-codebase line coverage. A dedicated offline job replays all 27 cases through the gates and checks each recorded ruling and refusal rule.

- `.github/workflows/tests.yml:61@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:96@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/coverage_floor.py:28@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/coverage_floor.py:89@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replay.py:96@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/replay.py:488@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ git ls-files replay/cases \| wc -l -> 27`
- `$ env -u DATABASE_URL .venv/bin/python -m pytest -q tests/test_replay.py tests/test_coverage_floor.py -> 88 passed in 4.91s`

## CI7 (A): met

> The environment is reproducible: the lockfile is committed, CI installs from it, and the Python version is pinned.

**claude: met.** uv.lock is committed and every CI job installs from it with --locked. Python is pinned to 3.12.13 in .python-version, and the CI logs show that exact interpreter.

- `$ git ls-files \| grep lock -> uv.lock`
- `.github/workflows/tests.yml:26,43,59,80,131@38209e98c871b68d3ff4ba4ac87500264166fd7e (uv sync --locked ...)`
- `.python-version:1@38209e98c871b68d3ff4ba4ac87500264166fd7e (3.12.13)`
- `$ gh run view --job=147401463581 --log \| grep CPython -> Downloading cpython-3.12.13-linux-x86_64-gnu ... Using CPython 3.12.13`
- `$ uv sync --locked --extra dev -> succeeded (lock is current)`

**codex: met.** All five Python test workflow jobs install from the committed uv.lock with --locked. A fresh local sync selected the pinned CPython 3.12.13.

- $ git ls-files --stage -- .python-version uv.lock -> 100644 28d9a01b1faabb66c0b96a3a32018cf52f6bc077 0	.python-version 100644 40a2793044c3282d2e317b4f58c78cf779149daa 0	uv.lock
- `.python-version:1@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:26@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:131@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ uv sync --locked --extra dev -> Using CPython 3.12.13`

## CI8 (A): unmet

> No build or cache artifacts are tracked (`git ls-files`), and every tracked file over 500 KB is documented data with a stated rotation or archive policy.

**claude: unmet.** No build or cache artifacts are tracked. Three tracked files are over 500 KB, and I found no stated rotation or archive policy for any of them. memory/RESEARCH-LOG.md is about 1 MB and still growing.

- $ git ls-files \| grep -E '(__pycache__\|\.pyc$\|\.egg-info\|\.coverage\|coverage\.json\|htmlcov\|\.pytest_cache\|\.mypy_cache\|\.ruff_cache\|node_modules\|dist/\|build/\|\.DS_Store\|\.venv)' -> (no output)
- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1>512000' -> 993530 memory/RESEARCH-LOG.md / 791698 docs/brain/index.json / 726277 memory/TRADE-LOG.md`
- `$ grep -rnIi -E 'rotation policy\|archive policy\|large files\|500 ?KB\|tracked file' (excluding memory/, index.json) -> only docs/RUBRIC.md:100`
- $ grep -rnI -E 'RESEARCH-LOG\.md\|TRADE-LOG\.md\|brain/index\.json' README.md ARCHITECTURE.md docs AGENTS.md CONTEXT.md scripts \| grep -iE 'rotat\|archiv\|size\|KB\|grow\|large\|500' -> no policy hits

**codex: unmet.** The artifact scan found no common build or cache files. The repository identifies all three files over 500 KB, but I found no stated rotation or archive policy covering them.

- `$ git ls-files \| rg '(^\|/)(__pycache__\|node_modules\|dist\|build\|target\|\.venv\|\.[^/]*cache)(/\|$)\|\.(py[co]\|whl\|o\|class)$' \| wc -l -> 0`
- `$ git ls-tree -rl HEAD \| awk '$4 > 500000 {print $4, $5}' -> 791698 docs/brain/index.json 993530 memory/RESEARCH-LOG.md 726277 memory/TRADE-LOG.md`
- `docs/brain/README.md:19@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/brain/README.md:40@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `replay/README.md:54@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## Top gaps (as reported by each grader)

**claude:**
- CI8: memory/RESEARCH-LOG.md (993 KB), docs/brain/index.json (792 KB) and memory/TRADE-LOG.md (726 KB) are tracked with no documented rotation or archive policy. Fix: document a policy for each (for example, yearly archive to memory/archive/ with a size cap), or rotate them under 500 KB. Doing this would raise the grade to A.
- CI5: met, but the 30-run window covers only about two days (2026-12-06 to 2026-12-08). A longer green history would make it more robust.
- CI1/CI3: met, but actions/checkout@v4 and setup-node@v4 are flagged for Node.js 20 deprecation in run annotations. Pinning updated action versions avoids future breakage.

**codex:**
- CI8: Document how the research log, trade log and generated brain index are retained, rotated or archived, including how replay citations remain resolvable.
