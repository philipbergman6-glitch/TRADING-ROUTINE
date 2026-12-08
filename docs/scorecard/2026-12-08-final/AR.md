# AR: Architecture and boundaries

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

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

**claude: met.** Prompts and routines live in routines/, .claude/commands/ and prompts/. Deterministic code reads them from file and does not embed them, and routines/README.md maps each prompt to where it lives and what reads it.

- routines/README.md:20-26@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (table: routines/<name>.md, .claude/commands/<name>.md, prompts/perplexity-system.v1.txt, prompts/grader.v1.txt, prompts/tiebreak.v1.txt, each with its reader)
- `AGENTS.md:33-34@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- scripts/perplexity.sh:22@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (PROMPT_FILE="$ROOT/prompts/perplexity-system.v1.txt"; prompt is loaded from file, not inlined)
- $ grep -rnE "You are \|system_prompt\|\"role\"\|role:" scripts risk_engine ledger dispatcher -> only scripts/perplexity.sh:27,28,49 (reads the prompt from prompts/)

**codex: met.** The documented locations match the tracked files in routines/, .claude/commands/ and prompts/. The market-open routine invokes a Python validator, and offline tests verify that the research and grading scripts read their prompt files.

- `routines/README.md:23@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `README.md:271@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `routines/market-open.md:251@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:288@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/perplexity.sh:27@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/grading/run_grader.sh:18@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ python3 -m pytest -q tests/test_grading_prompts.py tests/test_perplexity_prompt.py -> 16 passed in 0.62s`

## AR2 (C): met

> The core packages have no circular imports (command output).

**claude: met.** The declared core packages (risk_engine, ledger) have no import cycles, and there are no module-level cycles anywhere. The scripts/ namespace (not a declared package) has a dependency cycle that function-local imports work around, so this is met with that caveat.

- $ python3 -I /tmp/argrade/cyc.py . (AST import graph over risk_engine, ledger, scripts incl. function-local imports; Tarjan SCC) -> modules 47 edges 132 cycles [['scripts.replace_stop', 'scripts.validate_mutation', 'scripts.refusal_inputs', 'scripts.blotter', 'scripts.validate_order', 'scripts.coordinator']]
- `$ TOP=1 python3 -I /tmp/argrade/cyc.py . (module-level imports only) -> modules 47 edges 117 cycles []`
- `pyproject.toml:29-30@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (packages.find include = ["risk_engine*", "ledger*"])`
- `scripts/validate_mutation.py:171@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("local: avoids a cycle")`

**codex: met.** All 14 modules in the two packaged Python libraries admit a topological ordering, including imports inside functions and type-checking blocks. The ledger imports the engine in one direction.

- `pyproject.toml:24@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ awk '/^[[:space:]]*from (\.\|risk_engine\|ledger)/{n=FILENAME;sub(/\.py$/,"",n);sub(/\/__init__$/,"",n);sub(/\//,".",n);d=$2;if(d==".")d="."$4;if(d~/^\./){split(FILENAME,a,"/");d=a[1]d}print d,n}' risk_engine/*.py ledger/*.py \| tsort -> risk_engine.market_calendar risk_engine.models risk_engine.weekly risk_engine.reconciliation risk_engine.blotter risk_engine.versions risk_engine.engine risk_engine.accounting risk_engine.protection risk_engine ledger.store ledger.live_path risk_engine.monitor ledger

## AR3 (B): met

> One architecture doc has a diagram of the boundary from LLM proposal to engine to broker, and every component and path it names exists at the graded SHA.

**claude: met.** ARCHITECTURE.md diagrams the path from LLM proposal through the engine and gates to the broker. I checked every named file, function and exit code; each exists at the SHA.

- ARCHITECTURE.md:28-45@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (diagram: Model proposes -> scripts/validate_order.py -> risk_engine.validate_order() -> scripts/alpaca.sh -> scripts/validate_mutation.py -> scripts/account_pin.py check -> Alpaca paper API -> ledger)
- `risk_engine/engine.py:124@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (def validate_order)`
- `scripts/validate_order.py:74,377@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (EXIT_REFUSED = 3; return 0 if approved else EXIT_REFUSED)`
- `scripts/alpaca.sh:122-130@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (ALPACA_RISK_OK check, exit 5, then python3 validate_mutation.py)`
- scripts/alpaca.sh:78@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and scripts/account_pin.py:24,84@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (EXIT_PIN = 8; 'check' subcommand)
- `ledger/live_path.py:89@31a76b79c6cc463cde1a710b2a61447d0b28ff03; scripts/validate_order.py:318 (persist_decision)`
- ARCHITECTURE.md:72-85@31a76b79c6cc463cde1a710b2a61447d0b28ff03 coordinator diagram -> scripts/coordinator.py:291 (fold), :689 (class Session), :971 (run), :986 (post), :1130 (coordinate); state/events.jsonl exists
- $ pytest -q tests/test_doc_paths.py -> 1 failed, 4 passed; only failure: 'README.md names paths that do not resolve: ['docs/SCORECARD.md: does not exist']' (deleted by the grading-clone protocol; ARCHITECTURE.md passes)

**codex: met.** The diagram traces the proposal through preflight, the exported engine function, exact-payload validation and the account pin to the paper order POST, with ledger recording when configured. A fake transport confirmed that the approved body reached the POST and a changed quantity was refused.

- `ARCHITECTURE.md:29@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `routines/market-open.md:251@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:288@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/__init__.py:22@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:130@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:377@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/account_pin.py:54@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:259@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:318@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/record_broker_response.py:109@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_broker_boundary.py::test_validated_body_is_the_body_posted tests/test_broker_boundary.py::test_changed_quantity_never_reaches_post -> 2 passed in 2.36s

## AR4 (B): met

> The engine's decision functions do no I/O: no network, broker, filesystem or wall-clock calls inside them. State and time come in as arguments.

**claude: met.** Static and runtime checks agree: the engine's functions make no network, broker, filesystem or clock calls. Time and the environment come in as arguments. The only file reads happen at import time.

- $ grep -nE "\.now\(\|\.today\(\|time\.time\|open\(\|os\.\|environ\|urllib\|requests\|socket\|subprocess" risk_engine/*.py -> only docstring hits and versions.py:197 'def params_from_env(environ: Mapping[str, str])' (environment passed in as an argument)
- `risk_engine/reconciliation.py:15@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (reconcile_protection(positions, orders, now: datetime))`
- `risk_engine/weekly.py:29@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (trades_this_week(orders, now))`
- $ python3 -I -c '<sys.addaudithook recording open/socket/subprocess/time.sleep events whose nearest frame is in risk_engine/>; pytest tests/test_risk_engine*.py tests/test_reconciliation.py tests/test_versions.py' -> 279 passed; RISK_ENGINE_IO_HITS all have function '<module>' (import-time source loads plus a module-level ZoneInfo('America/New_York') tz read in accounting.py), none inside a decision function

**codex: met.** Order, sizing and stop decisions operate on supplied values. The CLI reads the clock and portfolio before calling the engine, and time-sensitive protection and weekly-count functions receive `now` as an argument.

- `risk_engine/engine.py:124@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:475@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/engine.py:595@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/monitor.py:88@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/reconciliation.py:15@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/weekly.py:29@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:275@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ env -u DATABASE_URL python3 -m pytest -q tests/test_risk_engine.py tests/test_risk_engine_fail_closed.py -> 163 passed in 0.23s`

## AR5 (B): met

> Significant architectural decisions are recorded as ADRs with context, decision and consequences, and ADR numbers are unique.

**claude: met.** 15 ADRs, numbered 0001 to 0015 with none repeated, and each has Context, Decision and Consequences.

- $ for f in docs/adr/*.md; grep headings Context\|Decision\|Consequences -> all 15 files (0001-0015) have Context, Decision and Consequences sections, e.g. docs/adr/0001-decision-skill-is-advice-only.md:3,10,24@31a76b79c6cc463cde1a710b2a61447d0b28ff03
- `$ ls docs/adr \| cut -c1-4 \| sort \| uniq -d -> (empty: no duplicate numbers)`

**codex: met.** Each of the 15 uniquely numbered ADRs contains context, a decision and consequences. ADR 0003’s versioned strategy parameters and independent protection monitor both have corresponding implementations.

- $ git ls-files docs/adr \| cut -d/ -f3 \| cut -d- -f1 \| sort \| uniq -c ->    1 0001    1 0002    1 0003    1 0004    1 0005    1 0006    1 0007    1 0008    1 0009    1 0010    1 0011    1 0012    1 0013    1 0014    1 0015
- `$ rg -n '^(## Context\|## Decision\|## Consequences)' docs/adr/*.md \| wc -l -> 45`
- `docs/adr/0003-versioned-strategy-params-and-independent-protection.md:17@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/versions.py:149@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/versions.py:168@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/protection-monitor.yml:96@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/protection_monitor.py:200@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## AR6 (A): met

> No orphaned subsystems: every top-level package or service is reached from a documented entry point, or the docs mark it experimental or archived.

**claude: met.** Every top-level package or service, including the dispatcher, replay, ledger, data/broker, docs/brain and the grading scripts, is reached from a workflow, routine, Makefile target or documented runbook command. I found no orphans.

- `README.md:270-281@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (component map: risk_engine/, scripts/*, replay/, ledger/, memory/, routines/)`
- $ per-script reference scan over routines/, .claude/, .github/, Makefile, scripts/ -> every scripts/* file referenced; the three with no code/workflow caller are documented: scripts/doctor.py (README.md 'Run it locally'), scripts/rerun_routine.py (docs/RUNBOOK.md:93,131), scripts/setup_drill_account.sh (docs/ACCOUNTS.md:49)
- `Makefile:12-14@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (make demo -> scripts/demo.py -> replay/cases)`
- dispatcher/worker.js documented at ARCHITECTURE.md:348-349 and ADR 0009; data/broker/* read by .github/workflows/dashboard.yml and scripts/performance.py; ledger/migrations used by ledger/store.py:26
- $ grep for risk_engine submodule importers -> accounting, blotter, market_calendar, monitor, protection, reconciliation, versions, weekly each imported by scripts/ or engine.py

**codex: met.** The documented order path reaches both Python packages, and the dispatcher’s configured cron handler targets the protection-monitor workflow. The heartbeat, dashboard builder and offline replay also have concrete workflow or Make entry points.

- `README.md:255@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:288@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_order.py:318@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `ledger/live_path.py:63@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `ARCHITECTURE.md:348@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `dispatcher/wrangler.toml:10@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `dispatcher/worker.js:73@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/protection-monitor.yml:96@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/heartbeat.yml:75@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/dashboard.yml:50@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `Makefile:13@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replay.py:488@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## AR7 (A): met

> Dependencies are minimal: no agent or orchestration framework where plain code does the job, and every runtime dependency declared in the project file is imported somewhere.

**claude: met.** No required runtime dependencies. The single optional runtime extra (psycopg) is imported, and there is no agent or orchestration framework: orchestration is plain Python and shell.

- `pyproject.toml:6-11@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (dependencies = []; optional ledger = ["psycopg[binary]>=3.1"]; dev tools only)`
- `ledger/store.py:21@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (import psycopg)`
- `$ python3 -I <AST scan of all imports in risk_engine, ledger, scripts, excluding stdlib and first-party> -> {'psycopg': {'ledger/store.py'}}`
- dispatcher/package.json (no dependencies); $ grep -iE 'langchain\|crewai\|autogen\|llama_index\|anthropic\|openai' pyproject.toml uv.lock dispatcher/package.json -> no output

**codex: met.** Python has no mandatory runtime dependencies. The sole optional runtime dependency, psycopg, opens the ledger connection, and the dispatcher uses the platform’s native fetch without an agent or orchestration framework.

- `pyproject.toml:6@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `pyproject.toml:9@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `ledger/store.py:21@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `ledger/store.py:37@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `dispatcher/package.json:1@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `dispatcher/worker.js:36@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## AR8 (A): unmet

> The engine's import boundary is enforced by a test or tool (for example, a test asserting the engine imports no broker, network or storage module).

**claude: unmet.** The engine is pure in practice (AR4), but no test or lint rule enforces that it does not import broker, network or storage modules.

- $ grep -rnlE "sys\.modules\|importlib\|__import__\|ast\.(parse\|walk)" tests/ -> test_replay, test_build_brain_index, test_drills, test_t4_ledger_live_path, test_deployment_status, test_doc_paths, test_build_dashboard_data; none asserts on risk_engine's imports
- tests/test_t4_ledger_live_path.py:408-422@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (checks that ledger/validate_order import without psycopg; not an engine boundary check)
- $ grep -rnE "import-linter\|importlinter\|tach\|banned-api\|flake8-tidy\|TID" pyproject.toml .github Makefile -> no output; pyproject.toml ruff select = ["E4","E7","E9","F","B","I"]

**codex: unmet.** The replay test blocks socket and subprocess calls during replay. The configured lint and type checks permit a new broker, network or storage import in risk_engine, and no repository test or tool was found that rejects such an import.

- `pyproject.toml:38@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `pyproject.toml:47@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:206@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ rg -ni 'import.?linter\|lint.imports\|banned-api\|forbidden.import\|ast\.(Import\|ImportFrom)\|sys\.meta_path\|builtins\.__import__\|grimp\|deptry\|pydeps' tests scripts .github pyproject.toml Makefile; echo "rg exit=$?" -> rg exit=1

## Top gaps (as reported by each grader)

**claude:**
- AR8: add a test (or an import-linter / ruff banned-api rule run in CI) asserting that risk_engine/* imports nothing from scripts, ledger, psycopg, socket, urllib, http, subprocess or os.environ access; that would make the dimension an A.
- AR2 (at risk under a stricter reading of 'core'): break the scripts/ dependency cycle (coordinator <-> replace_stop <-> validate_mutation <-> validate_order <-> refusal_inputs <-> blotter), currently hidden by function-local imports, by extracting shared pieces such as adapter and intent_of_attempt into a leaf module.
- AR4 hardening: move the module-level ZoneInfo('America/New_York') load in risk_engine/accounting.py behind an injected tz, or cover it with the AR8 boundary test, so the engine does no filesystem reads even at import time.

**codex:**
- AR8: Add an import-boundary check covering every risk_engine module and verify that introducing a broker, network or storage import makes the check fail.
