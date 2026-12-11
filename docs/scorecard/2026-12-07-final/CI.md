# CI: CI and code hygiene

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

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

**claude: met.** The tests workflow runs on every pull_request and on every push to main, and its jobs run pytest. On push it deselects only the golden data.js staleness test, which dashboard.yml runs after rebuilding.

- `.github/workflows/tests.yml:7@0017cfe5410be1bf2b587a163c5a440146e5fae4 (on: push: branches: [main] / pull_request:)`
- `.github/workflows/tests.yml:94@0017cfe5410be1bf2b587a163c5a440146e5fae4 (pytest -v -m "$MARKERS" --cov ...)`
- `.github/workflows/tests.yml:133@0017cfe5410be1bf2b587a163c5a440146e5fae4 (pytest -v -m integration)`

**codex: met.** Pull requests and pushes to main trigger the Python, dispatcher, and Postgres integration tests without path filters. On pushes, the Python job excludes tests marked `golden` for generated-data freshness.

- `.github/workflows/tests.yml:7@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:90@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:103@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:133@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## CI2 (C): met

> The test workflow is green on the graded SHA, or on its nearest default-branch ancestor that has a run (`gh run` output).

**claude: met.** The tests workflow run on the graded SHA itself (run 47780508076) succeeded, with all five jobs green.

- $ gh run list --workflow tests.yml --branch main --limit 30 --json headSha,conclusion,... -> first entry {"conclusion":"success","event":"push","headSha":"0017cfe5410be1bf2b587a163c5a440146e5fae4","status":"completed"}
- `$ gh run view 47780508076 -> ✓ main tests · 47780508076 / ✓ lint / ✓ ledger / ✓ golden-replay / ✓ risk-engine / ✓ typecheck`

**codex: met.** The tests workflow passed on the exact graded commit.

- $ gh run list -R philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --commit 0017cfe5410be1bf2b587a163c5a440146e5fae4 --json databaseId,headSha,conclusion,status -> [{"conclusion":"success","databaseId":47780508076,"headSha":"0017cfe5410be1bf2b587a163c5a440146e5fae4","status":"completed"}]

## CI3 (B): met

> CI runs a linter and a formatter check, and both pass.

**claude: met.** CI runs ruff lint and a ruff format check in the lint job. Both passed in CI on the graded SHA and again locally.

- `.github/workflows/tests.yml:30-33@0017cfe5410be1bf2b587a163c5a440146e5fae4 (ruff check --output-format=github . ; ruff format --check .)`
- `$ gh run view 47780508076 -> ✓ lint in 9s`
- `$ .venv/bin/ruff check . -> All checks passed!`
- `$ .venv/bin/ruff format --check . -> 103 files already formatted`

**codex: met.** CI runs both Ruff checks. Both also passed locally with the locked dependencies.

- `.github/workflows/tests.yml:31@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:33@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ .venv/bin/ruff check . -> All checks passed!`
- `$ .venv/bin/ruff format --check . -> 103 files already formatted`

## CI4 (B): met

> CI runs a static type checker over at least the risk-engine package, and it passes.

**claude: met.** CI runs mypy --strict over the risk_engine package. It passed in CI on the graded SHA and locally.

- `.github/workflows/tests.yml:45-46@0017cfe5410be1bf2b587a163c5a440146e5fae4 (mypy)`
- `pyproject.toml:45-48@0017cfe5410be1bf2b587a163c5a440146e5fae4 (files = ["risk_engine"], strict = true)`
- `$ .venv/bin/mypy -> Success: no issues found in 10 source files`
- `$ gh run view 47780508076 -> ✓ typecheck in 10s`

**codex: met.** CI invokes mypy in strict mode over `risk_engine`. The same configuration passed locally.

- `.github/workflows/tests.yml:46@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `pyproject.toml:47@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `pyproject.toml:48@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ .venv/bin/mypy -> Success: no issues found in 10 source files`

## CI5 (B): met

> Over the last 30 runs of the test workflow on the default branch, at least 90% passed (`gh run list` output).

**claude: met.** All 30 of the last 30 tests-workflow runs on main succeeded (100%), from 2026-12-03 to 2026-12-07.

- `$ gh run list --workflow tests.yml --branch main --limit 30 --json conclusion --jq 'group_by(.conclusion)\|map({(.[0].conclusion):length})' -> [{"success":30}]`

**codex: met.** All 30 of the latest main-branch test runs passed, exceeding the 90% threshold.

- $ gh run list -R philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --limit 30 --json conclusion --jq '{total:length,passed:([.[]\|select(.conclusion=="success")]\|length)}' -> {"passed":30,"total":30}

## CI6 (A): met

> CI enforces a coverage floor and runs the offline golden-set replay (TE6) as a job.

**claude: met.** A CI step enforces the coverage floors and fails when one is missed (exit 1). The offline golden replay of 27 recorded cases runs as its own job (golden-replay), which was green on the graded SHA.

- `.github/workflows/tests.yml:95-96@0017cfe5410be1bf2b587a163c5a440146e5fae4 (python scripts/coverage_floor.py coverage.json)`
- `scripts/coverage_floor.py:28-29@0017cfe5410be1bf2b587a163c5a440146e5fae4 (ENGINE_BRANCH_FLOOR = 90.0, TOTAL_LINE_FLOOR = 70.0)`
- `.github/workflows/tests.yml:48-64@0017cfe5410be1bf2b587a163c5a440146e5fae4 (golden-replay job: pytest -v tests/test_replay.py; make demo)`
- $ python scripts/coverage_floor.py /tmp/ci-grade-cov.json -> risk_engine branch coverage 437/464 = 94.2% (floor 90%) ok / whole-codebase line coverage 5536/6587 = 84.0% (floor 70%) ok / rc=0
- `$ pytest -q tests/test_replay.py -> 78 passed in 4.02s; $ ls replay/cases \| wc -l -> 27`

**codex: met.** CI fails below 90% risk-engine branch coverage or 70% overall Python line coverage. The dedicated offline replay job enforces a 20-case minimum and checks each case’s verdict and expected refusal rules against the production gates.

- `.github/workflows/tests.yml:96@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coverage_floor.py:28@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coverage_floor.py:89@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:61@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:93@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:98@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replay.py:155@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replay.py:488@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ git ls-files replay/cases/'*.json' \| awk 'END {print NR " tracked cases"}' -> 27 tracked cases`
- `$ .venv/bin/pytest -q tests/test_replay.py -> 78 passed in 5.68s`

## CI7 (A): met

> The environment is reproducible: the lockfile is committed, CI installs from it, and the Python version is pinned.

**claude: met.** uv.lock is committed, and every CI job installs with uv sync --locked. The Python version is pinned to 3.12.13 in .python-version, which uv honours; a local sync resolved exactly that version.

- `$ git ls-files uv.lock .python-version -> .python-version / uv.lock`
- `.python-version:1@0017cfe5410be1bf2b587a163c5a440146e5fae4 (3.12.13)`
- `.github/workflows/tests.yml:26@0017cfe5410be1bf2b587a163c5a440146e5fae4 (uv sync --locked --extra dev; same at lines 43, 59, 80, 131)`
- `.github/workflows/tests.yml:22-24@0017cfe5410be1bf2b587a163c5a440146e5fae4 (setup-uv pinned by commit SHA, uv version 0.13.9)`
- `$ uv sync --locked --extra dev && .venv/bin/python --version -> Python 3.12.13`

**codex: met.** All five test-workflow jobs install from the committed uv lockfile. A fresh local environment selected the pinned Python 3.12.13 and installed successfully offline.

- `$ git ls-files --stage -- .python-version uv.lock && cat .python-version -> 100644 40a2793044c3282d2e317b4f58c78cf779149daa 0	uv.lock 3.12.13`
- `.github/workflows/tests.yml:26@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:43@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:59@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:80@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/tests.yml:131@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ uv sync --locked --extra dev --offline -> Using CPython 3.12.13`

## CI8 (A): unmet

> No build or cache artifacts are tracked (`git ls-files`), and every tracked file over 500 KB is documented data with a stated rotation or archive policy.

**claude: unmet.** No build or cache artifacts are tracked. However, three tracked files are over 500 KB, and none of them has a stated rotation or archive policy. The only mention of rotation (replay/README.md:54) notes that rotating a log would break line citations; it does not set a policy.

- $ git ls-files \| grep -E '(__pycache__\|\.pyc$\|\.egg-info\|dist/\|build/\|\.coverage\|coverage\.json\|\.pytest_cache\|\.mypy_cache\|\.ruff_cache\|node_modules\|\.DS_Store\|\.venv)' -> (no output, rc=1)
- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1>512000' -> 989986 memory/RESEARCH-LOG.md / 781083 docs/brain/index.json / 717830 memory/TRADE-LOG.md`
- `$ git grep -n -iE "(rotat\|archiv).*(RESEARCH-LOG\|TRADE-LOG\|index\.json)\|(RESEARCH-LOG\|TRADE-LOG\|index\.json).*(rotat\|archiv)" -> only docs/RUBRIC.md:100`
- `replay/README.md:54@0017cfe5410be1bf2b587a163c5a440146e5fae4 ("Line citations break if a log is rotated or rewritten")`

**codex: unmet.** Three tracked data files exceed 500 KB. The repository explains how log rotation affects replay citations, but I found no stated rotation or archive policy covering all three files.

- `$ git ls-files --format='%(objectsize) %(path)' \| awk '$1 > 500000' -> 781083 docs/brain/index.json 989986 memory/RESEARCH-LOG.md 717830 memory/TRADE-LOG.md`
- `.github/workflows/dashboard.yml:84@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `replay/README.md:54@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `tests/test_replay.py:173@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## Top gaps (as reported by each grader)

**claude:**
- CI8: memory/RESEARCH-LOG.md (990 KB), memory/TRADE-LOG.md (718 KB) and docs/brain/index.json (781 KB) are tracked files over 500 KB with no stated rotation or archive policy. To meet it, document each one as data and state when and how it is rotated or archived (for example yearly archive files), keeping replay line citations valid, or bring the files under 500 KB.

**codex:**
- CI8: Document when and how the research log, trade log, and generated brain index are rotated, archived, or deliberately retained, including how replay citations remain verifiable.
