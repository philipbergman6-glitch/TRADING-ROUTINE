# CI: CI and code hygiene

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: C**  (grade computed from criteria: Claude C, Codex C)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| CI1 | C | met | met | — | **met** |
| CI2 | C | met | met | — | **met** |
| CI3 | B | unmet | unmet | — | **unmet** |
| CI4 | B | unmet | unmet | — | **unmet** |
| CI5 | B | met | met | — | **met** |
| CI6 | A | unmet | unmet | — | **unmet** |
| CI7 | A | unmet | unmet | — | **unmet** |
| CI8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](CI-claude.json), [codex](CI-codex.json).

## CI1 (C): met

> CI runs the test suite on every pull request and on every push to the default branch (workflow file).

**claude: met.** The tests workflow runs on every pull_request and on every push to main. It runs pytest in two jobs, risk-engine and ledger (Postgres). One caveat: on push, the golden marker is excluded.

- `.github/workflows/tests.yml:7-11@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (on: push: branches: [main]; pull_request:)`
- `.github/workflows/tests.yml:37@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (run: pytest -v -m "$MARKERS")`
- `.github/workflows/tests.yml:73@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (pytest -v -m integration)`

**codex: met.** Pull requests and pushes to main trigger the Python suite, Node dispatcher tests, and Postgres integration tests without path filters. On pushes, the Python suite excludes tests marked golden.

- `.github/workflows/tests.yml:8@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:10@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:37@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:44@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:73@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## CI2 (C): met

> The test workflow is green on the graded SHA, or on its nearest default-branch ancestor that has a run (`gh run` output).

**claude: met.** The tests workflow run on the graded SHA itself succeeded, and both of its jobs passed.

- $ gh run list --workflow tests.yml --commit 8d548a53cd20ce6a3aa08e2deae1350e0db675ff --json databaseId,conclusion,event,headSha -> [{"conclusion":"success","databaseId":47635302874,"event":"push","headBranch":"main","headSha":"8d548a53cd20ce6a3aa08e2deae1350e0db675ff"}]
- $ gh run view 47635302874 --json conclusion,jobs -> {"conclusion":"success","jobs":[{"conclusion":"success","name":"ledger"},{"conclusion":"success","name":"risk-engine"}]}

**codex: met.** The test workflow passed on the graded commit.

- $ gh run list --repo philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --commit 8d548a53cd20ce6a3aa08e2deae1350e0db675ff --json databaseId,headSha,conclusion,status -> [{"conclusion":"success","databaseId":47635302874,"headSha":"8d548a53cd20ce6a3aa08e2deae1350e0db675ff","status":"completed"}]

## CI3 (B): unmet

> CI runs a linter and a formatter check, and both pass.

**claude: unmet.** No workflow runs a linter or a formatter check, and pyproject.toml configures neither.

- `$ grep -rniE 'ruff\|black\|flake8\|mypy\|pyright\|cov' .github/ pyproject.toml -> no linter/formatter matches (only unrelated substrings such as 'covered'/'covers')`
- .github/workflows/tests.yml:18-44@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (steps are checkout, setup-python, pip install, pytest, setup-node, node --test; no lint or format step)

**codex: unmet.** CI has neither a lint step nor a formatter check.

- $ rg -in 'ruff\|flake8\|pylint\|black\b\|isort\|prettier\|lint\|fmt\|format --check\|pre-commit' .github/workflows pyproject.toml \|\| echo 'No lint or formatter check found' -> No lint or formatter check found

## CI4 (B): unmet

> CI runs a static type checker over at least the risk-engine package, and it passes.

**claude: unmet.** No CI job runs a static type checker over risk_engine or over any other package.

- `.github/workflows/tests.yml:18-44@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (no type-checker step)`
- `pyproject.toml:1-22@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (dev = ["pytest>=8.0"] only; no mypy/pyright config)`

**codex: unmet.** No CI step runs a static type checker over risk_engine.

- $ rg -in 'mypy\|pyright\|pyre\b\|pytype\|ty check\|typecheck\|type-check' .github/workflows pyproject.toml \|\| echo 'No static type checker found' -> No static type checker found

## CI5 (B): met

> Over the last 30 runs of the test workflow on the default branch, at least 90% passed (`gh run list` output).

**claude: met.** All of the last 30 tests runs on main succeeded (30/30 = 100%), which is above the 90% bar.

- `$ gh run list --workflow tests.yml --branch main --limit 30 --json conclusion --jq 'group_by(.conclusion)\|map({(.[0].conclusion):length})' -> [{"success":30}]`
- $ gh run list --workflow tests.yml --branch main --limit 30 --json conclusion,event,headSha,createdAt -> newest 8d548a5… 2026-12-06T09:51:12Z success … oldest 22e8951… 2026-11-25T20:10:26Z success

**codex: met.** All 30 runs passed, exceeding the 90% threshold.

- $ gh run list --repo philipbergman6-glitch/TRADING-ROUTINE --workflow tests.yml --branch main --limit 30 --json conclusion --jq 'group_by(.conclusion) \| map({conclusion: .[0].conclusion, runs: length})' -> [{"conclusion":"success","runs":30}]

## CI6 (A): unmet

> CI enforces a coverage floor and runs the offline golden-set replay (TE6) as a job.

**claude: unmet.** CI enforces no coverage floor and has no separate golden-set replay job. The 'golden' marker only checks whether dashboard data.js is stale, and the push run excludes it.

- `$ grep -rniE 'cov' .github/workflows/tests.yml pyproject.toml -> no coverage tooling or --cov-fail-under`
- `pyproject.toml:10@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (dev = ["pytest>=8.0"], no pytest-cov)`
- `.github/workflows/tests.yml:13-85@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (jobs: risk-engine, ledger; no golden-set replay job)`

**codex: unmet.** CI enforces no coverage floor and has no job that replays recorded LLM proposals through the engine. The existing golden tests check generated files.

- `.github/workflows/tests.yml:37@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:73@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_build_brain_index.py:31@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_build_dashboard_data.py:27@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## CI7 (A): unmet

> The environment is reproducible: the lockfile is committed, CI installs from it, and the Python version is pinned.

**claude: unmet.** uv.lock is committed and CI pins python-version 3.12. But CI installs with pip against unpinned ranges (pytest>=8.0, psycopg>=3.1) and never reads the lockfile, so it does not install from it.

- `$ git ls-files uv.lock -> uv.lock (lockfile is committed)`
- `.github/workflows/tests.yml:23@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (run: pip install -e ".[dev]")`
- `.github/workflows/tests.yml:71@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (run: pip install -e ".[dev,ledger]")`
- `$ grep -n 'uv' .github/workflows/*.yml -> (no output)`
- `pyproject.toml:5@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (requires-python = ">=3.11")`

**codex: unmet.** Both test jobs select Python 3.12 and use editable pip installs that resolve dependencies independently of the committed uv.lock.

- `$ git ls-files uv.lock -> uv.lock`
- `.github/workflows/tests.yml:22@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:23@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:70@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:71@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## CI8 (A): unmet

> No build or cache artifacts are tracked (`git ls-files`), and every tracked file over 500 KB is documented data with a stated rotation or archive policy.

**claude: unmet.** No build or cache artifacts are tracked. Three tracked files are over 500 KB, and I found no documented rotation or archive policy for any of them.

- `$ git ls-files \| grep -iE '__pycache__\|\.pyc$\|\.egg-info\|node_modules\|\.pytest_cache\|dist/\|build/\|\.coverage\|\.DS_Store' -> (no output)`
- `$ git ls-files -z \| xargs -0 stat -f '%z %N' \| awk '$1>512000' -> 989986 memory/RESEARCH-LOG.md; 781083 docs/brain/index.json; 717830 memory/TRADE-LOG.md`
- $ grep -rnE 'RESEARCH-LOG\|TRADE-LOG\|brain/index' --include='*.md' docs ARCHITECTURE.md README.md CLAUDE.md AGENTS.md CONTEXT.md \| grep -iE 'size\|grow\|rotat\|archiv\|split\|trim\|prune\|KB\|MB' -> (no output)

**codex: unmet.** The dashboard workflow rebuilds and commits its generated outputs. Three tracked files exceed 500 KB, and I found no stated rotation or archive policy covering all three.

- $ git ls-files docs/brain/index.json docs/dashboard/data.js memory/RESEARCH-LOG.md memory/TRADE-LOG.md -> docs/brain/index.json docs/dashboard/data.js memory/RESEARCH-LOG.md memory/TRADE-LOG.md
- `$ git ls-tree -rl HEAD \| awk '$4 > 500000 {print $4, $5}' -> 781083 docs/brain/index.json 989986 memory/RESEARCH-LOG.md 717830 memory/TRADE-LOG.md`
- `.github/workflows/dashboard.yml:52@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/dashboard.yml:59@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## Top gaps (as reported by each grader)

**claude:**
- CI3: add a ruff check plus a ruff format --check (or black --check) step to tests.yml and get both passing. Together with CI4 this raises the grade to B.
- CI4: add a mypy or pyright step that covers at least risk_engine/ and get it passing. With CI3 and CI5 this means all B criteria are met.
- CI7: install from the committed uv.lock in CI (e.g. astral-sh/setup-uv + uv sync --frozen) in place of pip install -e with unpinned ranges, keeping the pinned Python 3.12.

**codex:**
- CI3. Add a linter and a formatter check to CI and demonstrate a passing run. This would raise the grade to B-.
- CI4. Run a static type checker over risk_engine in CI and demonstrate a passing run. Meeting both CI3 and CI4 would raise the grade to B.
- CI7. Pin an exact Python version and have CI install its dependencies from the committed uv.lock.
