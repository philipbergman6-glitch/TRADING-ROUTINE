# AR: Architecture and boundaries

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** LLM-facing instructions are markdown or txt files in routines/, .claude/commands/ and prompts/, separate from the Python and shell code. routines/README.md maps every prompt to the code that reads it, and the scripts I checked match that map.

- routines/README.md:17-27@b1e5d47f754d3526e47430eaba501c875322c344 ('Where prompts live' table: routines/<name>.md, .claude/commands/<name>.md, prompts/perplexity-system.v1.txt, prompts/grader.v1.txt, prompts/tiebreak.v1.txt, each with its reader)
- `scripts/perplexity.sh:22-29@b1e5d47f754d3526e47430eaba501c875322c344 (PROMPT_FILE="$ROOT/prompts/perplexity-system.v1.txt"; exits 2 if it is missing or empty)`
- `scripts/grading/run_grader.sh:18@b1e5d47f754d3526e47430eaba501c875322c344 (prompt read from $PROMPTS_DIR/grader.v1.txt)`
- $ grep -rniE 'anthropic\|openai\|perplexity\.ai\|claude -p\|"role"' scripts risk_engine ledger dispatcher \| grep -v ^scripts/grading -> only scripts/perplexity.sh:51 (the API call; its system text comes from the prompts/ file) and scripts/run_record.py ANTHROPIC_MODEL provenance lines; no embedded prompt text
- $ ls routines prompts .claude/commands -> routines/{daily-summary,market-open,midday,pre-market,weekly-review,README}.md; prompts/{grader.v1,perplexity-system.v1,tiebreak.v1}.txt; .claude/commands/{conviction,daily-summary,market-open,midday,portfolio,pre-market,trade,weekly-review}.md

**codex: met.** The documented layout matches the checkout: cloud routines and local commands have separate Markdown files, research and grading scripts load prompt text from prompts/, and order validation lives in Python. The research test changed the prompt file and observed the changed message in a stubbed request.

- `routines/README.md:23@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:280@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/perplexity.sh:27@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/grading/run_grader.sh:18@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/grading/run_tiebreak.sh:19@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ pytest -q tests/test_perplexity_prompt.py tests/test_grading_prompts.py tests/test_t1_validate_gate.py -> 34 passed in 2.99s`

## AR2 (C): met

> The core packages have no circular imports (command output).

**claude: met.** The declared core packages, risk_engine and ledger, have no import cycle of any kind. scripts/ has no __init__.py, so it is not a package, and it has no module-level cycle. It does have a six-module cycle that is broken only by function-local imports, which the code's own comments admit. I count this as met on the 'core packages' wording. A stricter reading that treats scripts/ as core would fail it.

- $ python3 -I /tmp/argrade/cycles.py .  (AST import graph over risk_engine/, ledger/, scripts/, including function-local imports) -> 'modules: 49 edges: 135' / 'cycles: [['scripts.blotter', 'scripts.validate_order', 'scripts.refusal_inputs', 'scripts.validate_mutation', 'scripts.replace_stop', 'scripts.coordinator']]'
- `$ TOP=1 python3 -I /tmp/argrade/cycles.py .  (module-level imports only) -> 'modules: 49 edges: 120' / 'cycles: none'`
- `pyproject.toml [tool.setuptools.packages.find] include = ["risk_engine*", "ledger*"]@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:264@b1e5d47f754d3526e47430eaba501c875322c344 ('from scripts.coordinator import ...  # (local: avoids a cycle)')`

**codex: met.** The import graph for both packaged cores, risk_engine and ledger, has a topological ordering. The scan includes function-local and type-checking imports.

- `pyproject.toml:24@b1e5d47f754d3526e47430eaba501c875322c344`
- $ python3 - <<'PY' import ast, pathlib, graphlib files = {str(p.with_suffix('')).replace('/', '.').removesuffix('.__init__'): p for d in ('risk_engine','ledger') for p in pathlib.Path(d).glob('*.py')} graph = {} for m,p in files.items():     refs = set()     for n in ast.walk(ast.parse(p.read_text())):         if isinstance(n,ast.Import): refs.update(a.name for a in n.names)         if isinstance(n,ast.ImportFrom):             prefix = m.split('.')[0]+'.' if n.level else ''             refs.update(prefix+x for x in ([n.module] if n.module else [a.name for a in n.names]))     graph[m] = refs & files.keys() print(len(tuple(graphlib.TopologicalSorter(graph).static_order())), 'core modules topologically sorted') PY -> 14 core modules topologically sorted

## AR3 (B): met

> One architecture doc has a diagram of the boundary from LLM proposal to engine to broker, and every component and path it names exists at the graded SHA.

**claude: met.** ARCHITECTURE.md has a control-flow diagram from model proposal through the engine and the gate wrapper to the broker. Every file it names exists, and every symbol I checked exists, including the exit codes and the check order in alpaca.sh.

- ARCHITECTURE.md:28-45@b1e5d47f754d3526e47430eaba501c875322c344 (diagram: Model proposes -> scripts/validate_order.py -> risk_engine.validate_order() -> scripts/alpaca.sh -> scripts/validate_mutation.py -> scripts/account_pin.py check -> Alpaca paper API -> ledger)
- $ grep -oE '<path regex>' ARCHITECTURE.md \| sort -u \| test -e -> only bare names unresolved (alpaca.sh, validate_order.py, validate_mutation.py, submit_entry.py, close_position.py, replace_stop.py, doctor.py, protection_monitor.py, protection-monitor.yml); all exist: 'ls scripts/<each>' succeeded and .github/workflows/protection-monitor.yml listed
- `risk_engine/engine.py:122@b1e5d47f754d3526e47430eaba501c875322c344 'def validate_order('`
- scripts/validate_order.py:346,435@b1e5d47f754d3526e47430eaba501c875322c344 (calls validate_order; 'return 0 if result.approved else EXIT_REFUSED', EXIT_REFUSED = 3 at :76)
- scripts/alpaca.sh:120-133@b1e5d47f754d3526e47430eaba501c875322c344 (exit 5 without ALPACA_RISK_OK=1, then validate_mutation.py, then _verify_account \|\| exit 8; set -euo pipefail at :4)
- scripts/coordinator.py:1134 'def coordinate(', :293 'def fold(', :99 'EXIT_FAULT = 97'; ledger/live_path.py:69 'def persist_decision(', :89 'def persist_broker_response('; ledger/store.py:132 record_submission, :184 record_stop; scripts/strategy_version.py:138 'def bind('; risk_engine/versions.py:149 V1, :168 V2; docs/rulebook-pins.json:3 "active"; dispatcher/wrangler.toml:18 crons = ["0,30 13-20 * * MON-FRI"] (all @b1e5d47f754d3526e47430eaba501c875322c344)

**codex: met.** The diagram traces a proposal through engine preflight, exact-payload validation and account-pin verification to paper submission and optional ledger recording. The architecture path checks passed, and the stubbed broker received the approved body while an oversized order stopped before POST.

- `ARCHITECTURE.md:29@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/market-open.md:261@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:346@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:130@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:78@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:271@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/record_broker_response.py:109@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ pytest -q tests/test_doc_paths.py -k 'ARCHITECTURE' -> 4 passed, 79 deselected in 0.28s`
- `$ pytest -q tests/test_broker_boundary.py -k 'validated_body_is_the_body_posted or changed_quantity_never_reaches_post' -> 2 passed, 9 deselected in 2.38s`

## AR4 (B): met

> The engine's decision functions do no I/O: no network, broker, filesystem or wall-clock calls inside them. State and time come in as arguments.

**claude: met.** The static check finds no network, broker, filesystem or clock calls in risk_engine. A runtime audit hook over 586 engine tests saw file opens only while modules were importing. None happened inside a decision function. Time and environment come in as arguments.

- $ grep -nE '^\s*(import\|from) ' risk_engine/*.py (excluding stdlib pure modules) -> only datetime, zoneinfo (accounting.py:27), types; no os, socket, urllib, subprocess, pathlib or psycopg
- $ grep -nE '\.now\(\|\.today\(\|time\.time\|open\(\|Path\(\|os\.\|environ\|urllib\|socket\|requests\|subprocess\|utcnow\|getenv' risk_engine/*.py -> only a docstring print and versions.py:197 'def params_from_env(environ: Mapping[str, str])' (mapping passed in)
- risk_engine/reconciliation.py:15@b1e5d47f754d3526e47430eaba501c875322c344 'def reconcile_protection(positions, orders, now: datetime)'; risk_engine/weekly.py:29 'def trades_this_week(orders, now: datetime)' (time passed as an argument)
- $ PYTHONPATH=/tmp/argrade python -m pytest -p auditplug tests/test_risk_engine*.py tests/test_protection_monitor.py tests/test_reconciliation.py tests/test_accounting.py tests/test_blotter.py tests/test_market_calendar.py tests/test_versions.py -> '586 passed'; audit hook for open, socket, subprocess, os.system, urllib and sleep events from risk_engine frames: every hit has co_name '<module>' (import machinery, and ZoneInfo('America/New_York') at accounting.py:33 at import time), none inside a function

**codex: met.** Order and stop decisions compute from the supplied proposal, portfolio, prices and strategy parameters. The CLI reads the clock and assembles the snapshot; time-sensitive engine functions accept now as an argument.

- `risk_engine/engine.py:122@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:543@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/monitor.py:94@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/weekly.py:29@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:327@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ pytest -q tests/test_risk_engine.py tests/test_reconciliation.py tests/test_risk_engine_fail_closed.py -> 178 passed in 0.52s`

## AR5 (B): met

> Significant architectural decisions are recorded as ADRs with context, decision and consequences, and ADR numbers are unique.

**claude: met.** There are 17 ADRs (0001-0017) with unique numbers. Each has Context, Decision and Consequences sections. They cover the main architectural choices: OTO protection, versioned params, state store, coordinator, dispatcher, run records, engine input consistency.

- `$ ls docs/adr \| sed -E 's/^([0-9]+).*/\1/' \| sort \| uniq -d -> (empty: 0001-0017 unique)`
- $ for f in docs/adr/*.md; count ^#+ Context / Decision / Consequences -> every one of the 17 ADRs has at least 1 of each (e.g. '1 1 1 0003-versioned-strategy-params-and-independent-protection.md')
- docs/adr/0003-versioned-strategy-params-and-independent-protection.md:8,17,32@b1e5d47f754d3526e47430eaba501c875322c344 (## Context, ## Decision, ## Consequences)

**codex: met.** ADRs 0001 through 0017 each contain context, a decision and consequences. ADR 0016 has a traceable implementation: the routine invokes the session guard, and tests exercise pre-open refusal, in-session acceptance and unreadable-clock handling.

- $ awk '/^## Context([ :]\|$)/ {c[FILENAME]=1} /^## Decision([ :]\|$)/ {d[FILENAME]=1} /^## Consequences([ :]\|$)/ {k[FILENAME]=1} END {for(i=1;i<ARGC;i++){f=ARGV[i]; ids[substr(f,10,4)]++; if(!(c[f]&&d[f]&&k[f])) missing++} print ARGC-1,"ADRs,",length(ids),"distinct IDs,",missing+0,"missing section sets"}' docs/adr/*.md -> 17 ADRs, 17 distinct IDs, 0 missing section sets
- `docs/adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock.md:29@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/session_clock.py:140@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/market-open.md:131@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ pytest -q tests/test_session_clock.py -> 27 passed in 0.13s`

## AR6 (A): met

> No orphaned subsystems: every top-level package or service is reached from a documented entry point, or the docs mark it experimental or archived.

**claude: met.** Every top-level directory or service (risk_engine, ledger, scripts, replay, dispatcher, data, state, memory, routines, prompts, docs/brain, docs/dashboard, docker-compose) is reached from a documented entry point. Every script is referenced by a routine, workflow, Makefile, another script or a linked doc.

- `README.md:280-290@b1e5d47f754d3526e47430eaba501c875322c344 (component table: risk_engine/, scripts/*, replay/cases/, ledger/, memory/, routines/)`
- ARCHITECTURE.md:364-365@b1e5d47f754d3526e47430eaba501c875322c344 (dispatcher/worker.js, dispatcher/setup.sh); README.md:320 'docker compose up -d'; README.md:215 data/broker/ via scripts/performance.py; .github/workflows/dashboard.yml:16,52 (scripts/build_brain_index.py -> docs/brain/)
- `scripts/validate_order.py:8@b1e5d47f754d3526e47430eaba501c875322c344 (ledger reached via ledger.live_path.persist_decision)`
- $ for each scripts/*.py\|*.sh, grep references in routines .claude/commands .github Makefile scripts README.md ARCHITECTURE.md AGENTS.md dispatcher -> 'UNREF scripts/rerun_routine.py', 'UNREF scripts/setup_drill_account.sh'; both documented: docs/RUNBOOK.md:36-39 (rerun_routine.py), docs/ACCOUNTS.md:49 (setup_drill_account.sh), and ACCOUNTS.md and RUNBOOK.md are linked from README

**codex: met.** Order preflight reaches both packaged Python components, and the configured ledger connects to Postgres. The Worker cron reaches the protection workflow, while heartbeat and dashboard generation each have a workflow that calls their script.

- `README.md:280@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:346@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_order.py:376@b1e5d47f754d3526e47430eaba501c875322c344`
- `ledger/live_path.py:63@b1e5d47f754d3526e47430eaba501c875322c344`
- `docker-compose.yml:9@b1e5d47f754d3526e47430eaba501c875322c344`
- `dispatcher/wrangler.toml:10@b1e5d47f754d3526e47430eaba501c875322c344`
- `dispatcher/worker.js:74@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/protection-monitor.yml:96@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/heartbeat.yml:77@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/dashboard.yml:50@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ pytest -q tests/test_protection_dispatcher.py -> 6 passed in 0.28s`

## AR7 (A): met

> Dependencies are minimal: no agent or orchestration framework where plain code does the job, and every runtime dependency declared in the project file is imported somewhere.

**claude: met.** The project declares no required runtime dependencies. The only optional runtime extra, psycopg, is imported by ledger/store.py. There is no agent or orchestration framework: orchestration is plain Python and shell.

- `pyproject.toml@b1e5d47f754d3526e47430eaba501c875322c344: 'dependencies = []'; optional ledger = ["psycopg[binary]>=3.1"]; dev = pytest, pytest-cov, ruff, mypy`
- `ledger/store.py:21@b1e5d47f754d3526e47430eaba501c875322c344 'import psycopg' (the one optional runtime dependency is imported)`
- `dispatcher/package.json@b1e5d47f754d3526e47430eaba501c875322c344 has no dependencies`
- `$ grep -rlniE 'langchain\|crewai\|autogen\|llama_index\|langgraph' --exclude-dir=.git . -> (no output)`

**codex: met.** The base Python runtime dependency list is empty. The optional ledger imports psycopg and calls psycopg.connect, and the dispatcher uses the Worker runtime’s fetch API with no npm dependencies or orchestration framework.

- `pyproject.toml:6@b1e5d47f754d3526e47430eaba501c875322c344`
- `pyproject.toml:9@b1e5d47f754d3526e47430eaba501c875322c344`
- `ledger/store.py:21@b1e5d47f754d3526e47430eaba501c875322c344`
- `ledger/store.py:37@b1e5d47f754d3526e47430eaba501c875322c344`
- `dispatcher/package.json:1@b1e5d47f754d3526e47430eaba501c875322c344`
- `dispatcher/worker.js:36@b1e5d47f754d3526e47430eaba501c875322c344`

## AR8 (A): unmet

> The engine's import boundary is enforced by a test or tool (for example, a test asserting the engine imports no broker, network or storage module).

**claude: unmet.** Neither a test nor a tool enforces risk_engine's import boundary. Purity holds today, as AR4 shows, but nothing would fail if the engine imported psycopg, urllib or a broker module. The replay network-ban test covers replay runtime behaviour, not engine imports.

- $ grep -rnE 'psycopg\|urllib\|socket\|requests\|FORBIDDEN\|forbidden\|purity\|pure' tests/*.py \| grep -iE 'risk_engine\|engine\|forbid\|pure' -> only tests/test_replay.py:203-209 (monkeypatches socket and subprocess during replay; asserts runtime behaviour of replay, not engine imports) and unrelated hits
- `$ grep -rnE '"risk_engine"' tests/*.py -> only copytree fixtures and test_doc_paths.py:174 / test_exit_code_docs.py:67; no test scans risk_engine imports`
- pyproject.toml [tool.ruff.lint] select = ["E4","E7","E9","F","B","I"]@b1e5d47f754d3526e47430eaba501c875322c344 (no banned-api / tidy-imports rule); no .importlinter config present

**codex: unmet.** The ledger test blocks psycopg to verify optional installation. I found no engine-wide import restriction, and adding a socket import to risk_engine/models.py in a temporary copy left the engine and ledger-boundary tests green.

- `pyproject.toml:38@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:46@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_t4_ledger_live_path.py:415@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ git grep -nE 'ast\.Import\|lint-imports\|importlinter\|banned-api\|sys\.meta_path\|grimp' -- tests scripts .github pyproject.toml \| wc -l -> 0`
- $ probe=$(mktemp -d) && git archive HEAD \| tar -x -C "$probe" && (cd "$probe" && sed -i.bak '/^import re$/a\ import socket as socket ' risk_engine/models.py && rg -n '^import socket' risk_engine/models.py && pytest -q tests/test_risk_engine.py tests/test_t4_ledger_live_path.py -m 'not integration') -> 11:import socket as socket 109 passed, 1 deselected in 0.23s

## Top gaps (as reported by each grader)

**claude:**
- AR8: add a test (or import-linter / ruff banned-api config run in CI) that parses every risk_engine/*.py and fails on importing os, socket, urllib, http, subprocess, pathlib, psycopg, ledger or scripts, or on calling datetime.now / date.today / time.time.
- AR2 (at risk under a strict reading): scripts.blotter -> validate_order -> refusal_inputs -> validate_mutation -> replace_stop -> coordinator form an import cycle hidden only by function-local imports. Move the shared pieces (adapter, record_refusal, intent helpers) into a lower-level module so the scripts/ graph is acyclic even when deferred imports are counted.
- AR3/AR6 upkeep: ARCHITECTURE.md names scripts by bare filename (e.g. 'alpaca.sh', 'submit_entry.py'). Full paths, plus an existing doc-path test that covers those names, would keep the 'every named component exists' property mechanically checked.

**codex:**
- AR8 — Add an import-boundary test over every risk_engine module. It should fail when an engine module imports a network client, broker adapter or storage module, including inside a function.
