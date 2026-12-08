# CI: CI and code hygiene

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** The tests workflow runs pytest on every pull_request and on every push to main. On push the golden data.js staleness marker is excluded, for a reason the workflow states; it still runs on PRs.

- `.github/workflows/tests.yml:7-11@b1e5d47f754d3526e47430eaba501c875322c344 (on: push: branches: [main]; pull_request:; workflow_dispatch:)`
- `.github/workflows/tests.yml:94@b1e5d47f754d3526e47430eaba501c875322c344 (pytest -v -m "$MARKERS" --cov ...)`
- `.github/workflows/tests.yml:133@b1e5d47f754d3526e47430eaba501c875322c344 (pytest -v -m integration against a Postgres service)`

**codex: met.** Pull requests and pushes to main trigger the Python, dispatcher and Postgres integration tests without path filters. Pushes exclude the dashboard golden-file check from the Python suite.

- `.github/workflows/tests.yml:7@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:90@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:103@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:133@b1e5d47f754d3526e47430eaba501c875322c344`

## CI2 (C): met

> The test workflow is green on the graded SHA, or on its nearest default-branch ancestor that has a run (`gh run` output).

**claude: met.** The test workflow is green on the graded SHA itself, with all five jobs passing. The clone's HEAD shows as 63a0317 because of git replace refs, but its tree a069f4f is identical to b1e5d47's.

- $ gh run list --workflow tests.yml --commit b1e5d47f754d3526e47430eaba501c875322c344 -> completed	success	Merge pull request #320 ...	tests	main	push	48061425268
- `$ gh run view 48061425268 -> ✓ ledger, ✓ typecheck, ✓ golden-replay, ✓ lint, ✓ risk-engine`

**codex: met.** The test workflow passed on the graded SHA itself.

- $ gh run list -R "$GRADING_GH_REPO" --workflow tests.yml --branch main --commit b1e5d47f754d3526e47430eaba501c875322c344 --json databaseId,headSha,status,conclusion,event -> [{"conclusion":"success","databaseId":48061425268,"event":"push","headSha":"b1e5d47f754d3526e47430eaba501c875322c344","status":"completed"}]

## CI3 (B): met

> CI runs a linter and a formatter check, and both pass.

**claude: met.** CI runs a linter (ruff check) and a formatter check (ruff format --check). Both pass locally and in CI.

- `.github/workflows/tests.yml:30-33@b1e5d47f754d3526e47430eaba501c875322c344 (ruff check; ruff format --check .)`
- `$ ruff check . -> All checks passed!`
- `$ ruff format --check . -> 114 files already formatted`
- `$ gh run view 48061425268 -> ✓ lint in 8s`

**codex: met.** Both Ruff steps passed in run 48061425268 and in the locked local environment.

- `.github/workflows/tests.yml:31@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:33@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ .venv/bin/ruff check . && .venv/bin/ruff format --check . -> All checks passed! 114 files already formatted`

## CI4 (B): met

> CI runs a static type checker over at least the risk-engine package, and it passes.

**claude: met.** CI runs mypy --strict over the risk_engine package, and it passes locally and in CI.

- `.github/workflows/tests.yml:45-46@b1e5d47f754d3526e47430eaba501c875322c344 (mypy)`
- `pyproject.toml:45-48@b1e5d47f754d3526e47430eaba501c875322c344 (files = ["risk_engine"], strict = true)`
- `$ mypy -> Success: no issues found in 11 source files`
- `$ gh run view 48061425268 -> ✓ typecheck in 9s`

**codex: met.** CI runs mypy in strict mode over risk_engine. The check passed in CI and locally.

- `.github/workflows/tests.yml:46@b1e5d47f754d3526e47430eaba501c875322c344`
- `pyproject.toml:47@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ .venv/bin/mypy -> Success: no issues found in 11 source files`

## CI5 (B): met

> Over the last 30 runs of the test workflow on the default branch, at least 90% passed (`gh run list` output).

**claude: met.** All of the last 30 test-workflow runs on main passed (100%, against a 90% bar).

- `$ gh run list --workflow tests.yml --branch main -L 30 --json conclusion,event -q '...group_by...' -> [{"success":30}]`
- $ gh run list --workflow tests.yml --branch main --event push -L 30 -> 30 rows, all 'completed success', from 47653635221 (2026-12-06) to 48061425268 (2026-12-08)

**codex: met.** All 30 consecutive main-branch runs ending at the graded SHA passed, exceeding the 90% threshold.

- $ gh run list -R "$GRADING_GH_REPO" --workflow tests.yml --branch main --limit 30 --json conclusion,headSha --jq '{latest: .[0].headSha, runs: length, passed: (map(select(.conclusion == "success")) \| length)}' -> {"latest":"b1e5d47f754d3526e47430eaba501c875322c344","passed":30,"runs":30}

## CI6 (A): met

> CI enforces a coverage floor and runs the offline golden-set replay (TE6) as a job.

**claude: met.** CI enforces two coverage floors through a dedicated script step. A separate golden-replay job replays 27 recorded proposal cases offline through tests/test_replay.py and make demo.

- `.github/workflows/tests.yml:95-96@b1e5d47f754d3526e47430eaba501c875322c344 (python scripts/coverage_floor.py coverage.json)`
- `scripts/coverage_floor.py:27-29@b1e5d47f754d3526e47430eaba501c875322c344 (ENGINE_BRANCH_FLOOR = 90.0; TOTAL_LINE_FLOOR = 70.0)`
- `.github/workflows/tests.yml:48-64@b1e5d47f754d3526e47430eaba501c875322c344 (golden-replay job: pytest -v tests/test_replay.py; make demo)`
- $ gh run view --job=147460192615 --log -> risk_engine branch coverage 541/572 = 94.6% (floor 90%) ok / whole-codebase line coverage 6579/7696 = 85.5% (floor 70%) ok
- $ pytest -q -m 'not integration' --cov --cov-report=json:/tmp/cov_ci.json; python scripts/coverage_floor.py /tmp/cov_ci.json -> 2102 passed, 21 deselected / risk_engine branch coverage 541/572 = 94.6% (floor 90%) ok / rc=0
- `$ pytest -q tests/test_replay.py -> 78 passed in 4.80s`
- `$ ls replay/cases \| wc -l -> 27`

**codex: met.** CI enforces 90% risk-engine branch coverage and 70% whole-codebase line coverage. A dedicated offline job replays all 27 cases through the gates and fails on a changed ruling or refusal rule.

- `.github/workflows/tests.yml:48@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:96@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/coverage_floor.py:28@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/coverage_floor.py:89@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/replay.py:488@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_replay.py:96@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ git ls-files 'replay/cases/*.json' \| wc -l -> 27`
- `$ .venv/bin/pytest -q tests/test_replay.py tests/test_coverage_floor.py -> 88 passed in 4.66s`

## CI7 (A): met

> The environment is reproducible: the lockfile is committed, CI installs from it, and the Python version is pinned.

**claude: met.** The lockfile is committed, and every CI job installs from it with --locked. Python is pinned to 3.12.13 by .python-version, which CI uses.

- `$ git ls-files \| grep uv.lock -> uv.lock`
- `.github/workflows/tests.yml:26,43,59,80,131@b1e5d47f754d3526e47430eaba501c875322c344 (uv sync --locked ...)`
- `.python-version:1@b1e5d47f754d3526e47430eaba501c875322c344 (3.12.13)`
- `$ gh run view --job=147460192615 --log -> Using CPython 3.12.13`
- `$ uv sync --locked --extra dev && git diff --exit-code uv.lock -> lock-unchanged`

**codex: met.** All five test-workflow jobs install with uv sync --locked. A fresh local installation used the committed lockfile and the exact Python patch version.

- `$ git ls-files .python-version uv.lock -> .python-version uv.lock`
- `$ cat .python-version -> 3.12.13`
- `.github/workflows/tests.yml:26@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:131@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ uv sync --locked --extra dev -> Using CPython 3.12.13 Creating virtual environment at: .venv Resolved 19 packages in 11ms`

## CI8 (A): unmet

> No build or cache artifacts are tracked (`git ls-files`), and every tracked file over 500 KB is documented data with a stated rotation or archive policy.

**claude: unmet.** No build or cache artifacts are tracked. However, three tracked files exceed 500 KB, and I found no stated rotation or archive policy for any of them.

- $ git ls-files \| grep -iE '__pycache__\|\.pyc$\|\.egg-info\|build/\|dist/\|\.coverage\|coverage\.(json\|xml)\|htmlcov\|_cache\|node_modules\|\.venv\|\.DS_Store' -> (no output)
- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1>512000' -> 795780 docs/brain/index.json / 997348 memory/RESEARCH-LOG.md / 728978 memory/TRADE-LOG.md`
- $ git ls-files \| grep -v '^memory/' \| xargs grep -l -iE '500 ?KB\|large files?\|rotation policy\|archive policy\|retention' -> docs/RUBRIC.md, docs/research/0009-alert-delivery-confirmation.md (neither states a policy for these files)
- `docs/brain/README.md:19-27@b1e5d47f754d3526e47430eaba501c875322c344 (describes index.json; no rotation or archive policy)`

**codex: unmet.** Three tracked data files exceed 500 KB. The repository describes rebuilding the index and repairing citations after log rotation, but I found no stated rotation or archive policy covering all three files.

- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1 > 500000' -> 795780 docs/brain/index.json 997348 memory/RESEARCH-LOG.md 728978 memory/TRADE-LOG.md`
- $ git grep -inE 'rotat(e\|ed\|ion)\|archiv(e\|ed\|ing)\|retention' -- docs/brain/README.md replay/README.md -> replay/README.md:54:Line citations break if a log is rotated or rewritten. The provenance test

## Top gaps (as reported by each grader)

**claude:**
- CI8: write a documented rotation or archive policy for memory/RESEARCH-LOG.md (~997 KB), memory/TRADE-LOG.md (~729 KB) and docs/brain/index.json (~796 KB), for example yearly archive files with a size cap, and link it from a doc the README reaches. Alternatively, rotate them below 500 KB.

**codex:**
- CI8: State how the two logs and the generated index are retained, rotated or archived, including how replay citations remain resolvable.
