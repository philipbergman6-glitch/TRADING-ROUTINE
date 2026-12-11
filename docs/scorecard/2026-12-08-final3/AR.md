# AR: Architecture and boundaries

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A-, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| AR1 | C | met | met | — | **met** |
| AR2 | C | met | met | — | **met** |
| AR3 | B | met | met | — | **met** |
| AR4 | B | met | met | — | **met** |
| AR5 | B | met | met | — | **met** |
| AR6 | A | met | met | — | **met** |
| AR7 | A | met | met | — | **met** |
| AR8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](AR-claude.json), [codex](AR-codex.json).

## AR1 (C): met

> LLM-facing instructions (prompts, routines) live apart from deterministic code, and the docs say where each lives.

**claude: met.** LLM instructions live in routines/, .claude/commands/ and prompts/, separate from Python/shell code, and routines/README.md documents where each lives and what reads it. Grep found no prompt text embedded in scripts.

- routines/README.md:15-24@38209e98c871b68d3ff4ba4ac87500264166fd7e (table: routines/<name>.md, .claude/commands/<name>.md, prompts/perplexity-system.v1.txt, prompts/grader.v1.txt, prompts/tiebreak.v1.txt)
- `AGENTS.md:34@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/perplexity.sh:22-27@38209e98c871b68d3ff4ba4ac87500264166fd7e (reads its system prompt from prompts/, exit 2 if missing)`
- $ git grep -n -i -E "you are \|system_prompt\|\"role\"" -- scripts risk_engine ledger -> only scripts/perplexity.sh:27 system_prompt="$(<"$PROMPT_FILE")" and a setup_drill_account.sh confirm string; no embedded prompt text

**codex: met.** The prompt inventory identifies the cloud routines, local commands, research prompt and grader templates. The market-open routine calls a Python validator, and the prompt tests verify that the scripts read their instructions from separate files.

- `routines/README.md:23@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `routines/market-open.md:261@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_order.py:346@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/perplexity.sh:27@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ PATH="$PWD/.venv/bin:$PATH" .venv/bin/python -m pytest -q tests/test_perplexity_prompt.py tests/test_grading_prompts.py → 16 passed in 15.53s`

## AR2 (C): met

> The core packages have no circular imports (command output).

**claude: met.** An AST import graph (Tarjan SCC) of the declared packages risk_engine and ledger has no cycles. The scripts/ directory is not a declared package. It has a cycle only through function-local imports, e.g. scripts/coordinator.py:1355, which is commented 'local: replace_stop imports this module'. Its top-level import graph is acyclic.

- `$ python3 -I /tmp/argrade/cycles.py . risk_engine ledger -> modules: 14 edges: 27 / cycles: []`
- `pyproject.toml:21-22@38209e98c871b68d3ff4ba4ac87500264166fd7e (packages.find include = ["risk_engine*", "ledger*"])`
- `$ python3 -I /tmp/argrade/cycles_top.py . risk_engine ledger scripts -> modules: 48 edges: 120 / cycles: []`

**codex: met.** The import graph covers every Python module in the two packaged components, including imports inside functions and type-checking blocks. The ledger depends on the engine in one direction.

- `pyproject.toml:24@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ python3 - <<'PY' import ast, graphlib, pathlib g={} for p in [*pathlib.Path('risk_engine').glob('*.py'), *pathlib.Path('ledger').glob('*.py')]:     pkg=p.parent.name     g[(pkg+'.'+p.stem).removesuffix('.__init__')]={d for n in ast.walk(ast.parse(p.read_text())) if isinstance(n,(ast.Import,ast.ImportFrom)) for d in ([a.name for a in n.names] if isinstance(n,ast.Import) else [pkg+'.'+(n.module or a.name) if n.level else n.module for a in n.names])} print(len(tuple(graphlib.TopologicalSorter({m:g[m]&g.keys() for m in g}).static_order())), 'core modules sorted without a cycle') PY → 14 core modules sorted without a cycle

## AR3 (B): met

> One architecture doc has a diagram of the boundary from LLM proposal to engine to broker, and every component and path it names exists at the graded SHA.

**claude: met.** ARCHITECTURE.md has a diagram of the path from LLM proposal through the engine and gates to the broker. Every file it names exists. The symbols it names (risk_engine.validate_order, the exit codes, persist_decision, coordinate, fold) exist and do what the doc says.

- ARCHITECTURE.md:26-46@38209e98c871b68d3ff4ba4ac87500264166fd7e (Control flow diagram: Model proposes -> scripts/validate_order.py -> risk_engine.validate_order() -> scripts/alpaca.sh -> scripts/validate_mutation.py -> scripts/account_pin.py -> Alpaca -> ledger)
- `$ grep -o file/dir paths from ARCHITECTURE.md \| test -e each -> only non-path fragments missing (com/, issues/, glitch/, trail/, ...)`
- `risk_engine/engine.py:122@38209e98c871b68d3ff4ba4ac87500264166fd7e def validate_order(`
- `scripts/alpaca.sh:122-130@38209e98c871b68d3ff4ba4ac87500264166fd7e (ALPACA_RISK_OK check, exit 5, then validate_mutation.py)`
- `scripts/alpaca.sh:78@38209e98c871b68d3ff4ba4ac87500264166fd7e (account_pin.py check)`
- `scripts/account_pin.py:24@38209e98c871b68d3ff4ba4ac87500264166fd7e EXIT_PIN = 8`
- `scripts/validate_order.py:346,376@38209e98c871b68d3ff4ba4ac87500264166fd7e (calls validate_order, persist_decision)`
- `ledger/live_path.py:69@38209e98c871b68d3ff4ba4ac87500264166fd7e def persist_decision(`

**codex: met.** The diagram traces the proposal through engine preflight, exact-payload validation, account pinning, paper submission and optional ledger recording. The offline broker-boundary tests confirm that an approved body reaches the simulated transport unchanged and an oversized order never reaches it.

- `ARCHITECTURE.md:29@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ PATH="$PWD/.venv/bin:$PATH" .venv/bin/python -m pytest -q tests/test_doc_paths.py -k ARCHITECTURE → 4 passed, 79 deselected in 0.03s`
- `scripts/validate_order.py:346@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:388@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:78@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:130@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:259@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/record_broker_response.py:109@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ .venv/bin/python -m pytest -q tests/test_broker_boundary.py → 11 passed in 11.15s`

## AR4 (B): met

> The engine's decision functions do no I/O: no network, broker, filesystem or wall-clock calls inside them. State and time come in as arguments.

**claude: met.** risk_engine makes no clock, environment, filesystem or network calls. Time and environment values come in as arguments, and importing the package loads no network or storage modules.

- $ grep -n -E "\.now\(\|\.today\(\|utcnow\|time\.time\|open\(\|os\.\|sys\.\|urllib\|requests\|socket\|subprocess\|Path\(\|environ\|print\(\|input\(\|logging" risk_engine/*.py -> only a docstring print (risk_engine/__init__.py:9) and versions.params_from_env(environ: Mapping) taking a mapping
- `risk_engine/reconciliation.py:15@38209e98c871b68d3ff4ba4ac87500264166fd7e def reconcile_protection(positions, orders, now: datetime)`
- `risk_engine/weekly.py:29@38209e98c871b68d3ff4ba4ac87500264166fd7e def trades_this_week(orders, now: datetime)`
- `risk_engine/versions.py:197@38209e98c871b68d3ff4ba4ac87500264166fd7e def params_from_env(environ: Mapping[str, str])`
- $ python3 -c 'import risk_engine and all submodules; list new sys.modules in socket/urllib/http/ssl/psycopg/ledger/scripts/subprocess/sqlite3/requests' -> bad: []

**codex: met.** Order and stop decisions compute from the supplied proposal, portfolio, prices and strategy parameters. Time-sensitive functions take an explicit clock value, and the CLI reads the clock and gathers portfolio state before calling the engine.

- `risk_engine/engine.py:122@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:543@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/monitor.py:94@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/reconciliation.py:15@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/weekly.py:29@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_order.py:327@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## AR5 (B): met

> Significant architectural decisions are recorded as ADRs with context, decision and consequences, and ADR numbers are unique.

**claude: met.** There are 17 ADRs, numbered 0001-0017 with no duplicates. Each has Context, Decision and Consequences headings, and they cover significant decisions: OTO protection, the state store, leases, version binding and the dispatcher.

- `$ for f in docs/adr/*.md: grep headings Context/Decision/Consequences -> all 17 (0001-0017) have all three`
- `$ ls docs/adr \| cut -c1-4 \| sort \| uniq -d -> (empty)`
- `docs/adr/0010-account-wide-lease-reservations-and-intent-recovery.md@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**codex: met.** All 17 ADRs have unique numbers and populated context, decision and consequences sections. Implemented decisions include dispatching the protection monitor from a cron worker and rejecting position values inconsistent with quantity and price.

- $ git ls-files 'docs/adr/[0-9]*.md' \| cut -c10-13 \| sort \| uniq -c →    1 0001    1 0002    1 0003    1 0004    1 0005    1 0006    1 0007    1 0008    1 0009    1 0010    1 0011    1 0012    1 0013    1 0014    1 0015    1 0016    1 0017
- $ for heading in Context Decision Consequences; do rg -l "^## $heading\b" docs/adr \| awk -v h="$heading" 'END{print h, NR}'; done → Context 17 Decision 17 Consequences 17
- `docs/adr/0009-protection-monitor-is-dispatched-by-a-cloudflare-cron-worker.md:17@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `dispatcher/worker.js:73@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/adr/0017-the-engine-refuses-input-that-contradicts-itself.md:21@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/models.py:211@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## AR6 (A): met

> No orphaned subsystems: every top-level package or service is reached from a documented entry point, or the docs mark it experimental or archived.

**claude: met.** Every top-level directory (risk_engine, ledger, scripts, replay, dispatcher, prompts, routines, memory, state, data, docs/dashboard, docs/brain) and every script is reached from a documented entry point, workflow or Makefile target. alert_delivery.py has no doc mention of its own but is reached through heartbeat.py, which is documented.

- `README.md:274-286@38209e98c871b68d3ff4ba4ac87500264166fd7e (component table: risk_engine/, scripts/*, replay/cases/, ledger/, memory/, routines/)`
- `ARCHITECTURE.md:360-361@38209e98c871b68d3ff4ba4ac87500264166fd7e (dispatcher/worker.js, dispatcher/setup.sh)`
- `AGENTS.md:34@38209e98c871b68d3ff4ba4ac87500264166fd7e (prompts/, scripts/grading/)`
- `Makefile:12-14@38209e98c871b68d3ff4ba4ac87500264166fd7e (demo -> scripts/demo.py)`
- `.github/workflows/dashboard.yml:6,19,57@38209e98c871b68d3ff4ba4ac87500264166fd7e (data/broker/** via scripts/performance.py)`
- $ per-script git grep for references in docs/routines/.claude/.github/Makefile -> only alert_delivery.py has 0 doc hits; it is imported at scripts/heartbeat.py:56 (documented heartbeat entry point); coverage_floor.py reached from .github/workflows/tests.yml:96

**codex: met.** The validator reaches both packaged Python components, including Postgres when configured. The worker cron, workflow definitions, grading harness and demo each lead to executable entry points for their respective subsystems.

- `README.md:274@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_order.py:346@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_order.py:376@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `ledger/live_path.py:63@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `dispatcher/wrangler.toml:18@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ node --test dispatcher/worker.test.js → ok 1 - dispatches a live (dry_run=false) protection-monitor run on main`
- `.github/workflows/protection-monitor.yml:96@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/heartbeat.yml:77@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/dashboard.yml:50@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/grading/run_pass.sh:23@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/demo.py:164@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## AR7 (A): met

> Dependencies are minimal: no agent or orchestration framework where plain code does the job, and every runtime dependency declared in the project file is imported somewhere.

**claude: met.** There are no required runtime dependencies. The only optional runtime dependency, psycopg, is imported in ledger/store.py. No agent or orchestration framework is declared or locked.

- `pyproject.toml:6@38209e98c871b68d3ff4ba4ac87500264166fd7e dependencies = []`
- `pyproject.toml:9@38209e98c871b68d3ff4ba4ac87500264166fd7e ledger = ["psycopg[binary]>=3.1"]`
- `ledger/store.py:21@38209e98c871b68d3ff4ba4ac87500264166fd7e import psycopg`
- `dispatcher/package.json@38209e98c871b68d3ff4ba4ac87500264166fd7e (no dependencies)`
- $ git grep -l -i -E "langchain\|langgraph\|crewai\|autogen\|llama_index\|openai\|anthropic" -- '*.py' '*.toml' '*.json' '*.lock' '*.js' -> only docs/brain/index.json, scripts/run_record.py (ANTHROPIC_MODEL env-name string), tests; no framework in uv.lock package list

**codex: met.** The base Python installation has zero runtime dependencies. The optional ledger imports and uses its sole runtime dependency, psycopg, and the dispatcher uses platform fetch with no package dependencies or orchestration framework.

- `pyproject.toml:6@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `pyproject.toml:9@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `ledger/store.py:21@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `ledger/store.py:37@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `dispatcher/package.json:1@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `dispatcher/worker.js:36@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## AR8 (A): unmet

> The engine's import boundary is enforced by a test or tool (for example, a test asserting the engine imports no broker, network or storage module).

**claude: unmet.** I found no test or tool that asserts risk_engine imports no broker, network or storage module. The boundary holds today (see AR4) but nothing enforces it.

- $ git grep -n -i -E "import boundary\|engine imports\|import-linter\|importlinter\|sys\.modules\|ast\.(Import\|parse)" -- tests scripts .github Makefile pyproject.toml -> only sys.modules aliasing in test_build_brain_index.py:22, test_build_dashboard_data.py:20, test_deployment_status.py:16, and psycopg stub in test_t4_ledger_live_path.py:415
- `tests/test_replay.py:199@38209e98c871b68d3ff4ba4ac87500264166fd7e (blocks network for replay, not an engine import-boundary assertion)`

**codex: unmet.** The replay test blocks network operations during replay. A network-module import added to the engine passed lint, type checking and all 552 selected tests, and inspection found no separate rule enforcing the import boundary.

- `pyproject.toml:38@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:46@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `tests/test_replay.py:206@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- In a temporary copy of the graded tree with `import socket as socket` added to risk_engine/engine.py: `$ ruff check risk_engine` → All checks passed!
- Same copy: `$ mypy risk_engine` → Success: no issues found in 11 source files
- Same copy: `$ python -m pytest -q tests/test_risk_engine*.py tests/test_replay.py` → 552 passed in 1.59s

## Top gaps (as reported by each grader)

**claude:**
- AR8: add a test, e.g. AST-walk risk_engine/*.py or import it in a subprocess and inspect sys.modules, that fails if the engine imports socket, urllib, http, ssl, subprocess, psycopg, ledger or scripts. Running an import-linter contract in CI would also satisfy it.
- AR2 (holding, but fragile): scripts/ has an import cycle among coordinator, replace_stop, validate_mutation, refusal_inputs, validate_order and blotter. It is only avoided by function-local imports. If graders count scripts as a core package, this would fail.
- AR6 (holding, but fragile): scripts/alert_delivery.py is reached only through heartbeat.py and is not named in the README component table or AGENTS.md.

**codex:**
- AR8 — Add a CI-run import check covering every risk_engine module and verify that introducing a broker, network or storage import makes it fail.
