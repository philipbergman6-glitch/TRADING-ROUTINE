# AR: Architecture and boundaries

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

**Merged grade: B-**  (grade computed from criteria: Claude B-, Codex A-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| AR1 | C | met | met | — | **met** |
| AR2 | C | met | met | — | **met** |
| AR3 | B | unmet | met | unmet | **unmet** |
| AR4 | B | met | met | — | **met** |
| AR5 | B | met | met | — | **met** |
| AR6 | A | met | met | — | **met** |
| AR7 | A | met | met | — | **met** |
| AR8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](AR-claude.json), [codex](AR-codex.json), [tiebreak](AR-tiebreak.json).

## AR1 (C): met

> LLM-facing instructions (prompts, routines) live apart from deterministic code, and the docs say where each lives.

**claude: met.** LLM-facing instructions live in routines/, .claude/commands/ and prompts/. Deterministic code reads the prompt files rather than embedding them, and routines/README.md maps where each prompt lives.

- routines/README.md:17-26@0017cfe5410be1bf2b587a163c5a440146e5fae4 (table: routines/<name>.md, .claude/commands/<name>.md, prompts/perplexity-system.v1.txt, prompts/grader.v1.txt / tiebreak.v1.txt, and who reads each)
- `AGENTS.md:33-34@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/perplexity.sh:22@0017cfe5410be1bf2b587a163c5a440146e5fae4 (PROMPT_FILE="$ROOT/prompts/perplexity-system.v1.txt")`
- `$ grep -rn "You are\\|you are " scripts dispatcher risk_engine ledger -> only scripts/setup_drill_account.sh:214 (an interactive confirm, not an LLM prompt)`
- $ ls routines prompts .claude/commands -> daily-summary.md market-open.md midday.md pre-market.md README.md weekly-review.md / grader.v1.txt perplexity-system.v1.txt tiebreak.v1.txt / conviction.md ... weekly-review.md

**codex: met.** The documented locations match the consumers. Cloud routines and local commands invoke deterministic scripts, and the research and grading wrappers load their model instructions from versioned prompt files.

- `routines/README.md:23@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/market-open.md:251@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.claude/commands/trade.md:115@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/perplexity.sh:27@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/grading/run_grader.sh:18@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ env -u DATABASE_URL python3 -m pytest -q tests/test_perplexity_prompt.py tests/test_grading_prompts.py -> 16 passed in 11.57s`

## AR2 (C): met

> The core packages have no circular imports (command output).

**claude: met.** The full intra-package import graph of risk_engine and ledger contains no cycles. models, versions and market_calendar are leaves, and ledger depends on risk_engine only one way.

- $ python3 -I /tmp/ar_cycles.py . (AST import graph of risk_engine and ledger, relative imports resolved, DFS cycle search) -> 'risk_engine.engine -> [risk_engine.models, risk_engine.versions] ... ledger.store -> [risk_engine] ... CYCLES: none'

**codex: met.** The import graph for both packaged modules, risk_engine and ledger, sorted successfully. The scan included package initializers, function-local imports and type-checking imports.

- `pyproject.toml:24@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ python3 - <<'PY' import ast, graphlib, pathlib mods={str(p.with_suffix('')).replace('/','.').removesuffix('.__init__'):p for d in ('risk_engine','ledger') for p in pathlib.Path(d).rglob('*.py')} g={m:set() for m in mods} for m,p in mods.items():  for n in ast.walk(ast.parse(p.read_text())):   if isinstance(n,ast.ImportFrom):    base=(p.parent.name+'.' if n.level else '')+(n.module or '')    names=[base.rstrip('.')+'.'+a.name for a in n.names] if n.module is None else [base]   elif isinstance(n,ast.Import): names=[a.name for a in n.names]   else: continue   g[m].update(set(names)&mods.keys()) print(len(tuple(graphlib.TopologicalSorter(g).static_order())), 'core modules sorted without a cycle') PY 13 core modules sorted without a cycle

## AR3 (B): unmet

> One architecture doc has a diagram of the boundary from LLM proposal to engine to broker, and every component and path it names exists at the graded SHA.

**claude: unmet.** The boundary diagram exists, and every component on it is present. However, the same architecture doc cites docs/research/0008 and 0009 as the basis for its monitoring section, and neither file is in the tree or anywhere in git history, so not every path the doc names exists.

- ARCHITECTURE.md:28-45@0017cfe5410be1bf2b587a163c5a440146e5fae4 (diagram: validate_order.py -> risk_engine.validate_order() -> alpaca.sh -> validate_mutation.py -> account_pin.py -> Alpaca -> ledger). All of these exist, e.g. risk_engine/engine.py:124 def validate_order, scripts/account_pin.py
- ARCHITECTURE.md:328-329@0017cfe5410be1bf2b587a163c5a440146e5fae4 names `docs/research/0008` and `docs/research/0009`
- $ ls docs/research -> 0001-...md through 0006-paper-results-reconciliation.md only; $ git ls-files \| grep -i '0008\\|0009' -> only docs/adr/0008-*.md and docs/adr/0009-*.md; $ git log --all -- 'docs/research/0008*' -> (empty)

**codex: met.** The diagram traces a proposal through engine preflight, exact-payload validation and account-pin verification to the paper order endpoint, with optional ledger recording. Offline tests exercised the wrapper with fake HTTP transport and verified the ledger calls.

- `ARCHITECTURE.md:29@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `routines/market-open.md:251@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_order.py:308@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_order.py:338@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:377@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:39@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:130@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/account_pin.py:94@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:259@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `ledger/live_path.py:109@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ env -u DATABASE_URL python3 -m pytest -q tests/test_broker_boundary.py -> 8 passed in 11.58s`
- `$ env -u DATABASE_URL python3 -m pytest -q -m 'not integration' tests/test_t4_ledger_live_path.py -> 47 passed, 1 deselected in 0.25s`

**tiebreak: unmet.** The diagram exists at ARCHITECTURE.md:28-45, and every component in it exists at the SHA. That includes risk_engine.validate_order, the exit 3, 5 and 8 gates, alpaca.sh calling validate_mutation.py and account_pin.py, and ledger/live_path.py. The criterion is still unmet because it also requires every path the architecture doc names to exist. I read 'it' as the doc, which is the subject of the sentence. ARCHITECTURE.md:328-329 cites docs/research/0008 and docs/research/0009. Neither exists at the graded SHA (docs/research stops at 0006), and git history over all branches has never contained them. Running a check over every backticked path in the doc found exactly these two missing. If 'it' meant only the diagram, the verdict would be met.

- ARCHITECTURE.md:28-45@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Control flow diagram: Model proposes -> scripts/validate_order.py -> risk_engine.validate_order() -> scripts/alpaca.sh -> scripts/validate_mutation.py -> scripts/account_pin.py check -> Alpaca paper API (docs/ACCOUNTS.md) -> ledger)
- `risk_engine/engine.py:124@0017cfe5410be1bf2b587a163c5a440146e5fae4 (def validate_order()`
- `scripts/validate_order.py:397@0017cfe5410be1bf2b587a163c5a440146e5fae4 (return 0 if result.approved else EXIT_REFUSED; EXIT_REFUSED = 3 at line 73)`
- scripts/alpaca.sh:126@0017cfe5410be1bf2b587a163c5a440146e5fae4 (exit 5 when ALPACA_RISK_OK != 1); scripts/alpaca.sh:130 (python3 .../validate_mutation.py); scripts/alpaca.sh:78 (account_pin.py check)
- `scripts/account_pin.py:24@0017cfe5410be1bf2b587a163c5a440146e5fae4 (EXIT_PIN = 8)`
- $ ls scripts/validate_order.py scripts/alpaca.sh scripts/validate_mutation.py scripts/account_pin.py docs/ACCOUNTS.md ledger/live_path.py -> all six listed, no errors
- ARCHITECTURE.md:328-329@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Decided in ADR 0007 from the run history in `docs/research/0008` and the delivery survey in `docs/research/0009`.')
- $ grep -oE '`[A-Za-z0-9_./-]+/[A-Za-z0-9_./-]*`' ARCHITECTURE.md \| tr -d '`' \| sort -u \| while read p; do [ -e "$p" ] \|\| echo "MISSING: $p"; done -> 'MISSING: docs/research/0008' / 'MISSING: docs/research/0009'
- `$ ls docs/research -> 0001-alpaca-atomic-entry-plus-protective-stop.md ... 0006-paper-results-reconciliation.md (nothing numbered 0008 or 0009)`
- `$ git log --oneline --all -- 'docs/research/0008*' 'docs/research/0009*' -> (empty output)`

## AR4 (B): met

> The engine's decision functions do no I/O: no network, broker, filesystem or wall-clock calls inside them. State and time come in as arguments.

**claude: met.** risk_engine imports only pure stdlib modules and makes no file, network, env or clock calls. Time enters as a `now` argument and portfolio state as PortfolioState.

- $ grep -nE "open\(\|datetime\.now\|date\.today\|time\.time\|utcnow\|os\.environ\|requests\|urllib\|socket\|subprocess\|Path\(\|read_text\|getenv\|now\(" risk_engine/*.py -> (no matches)
- $ grep -nE '^\s*(import\|from) ' risk_engine/*.py \| grep -v 'from risk_engine\|from \.' -> only re, decimal, dataclasses, datetime (types), typing, enum, functools, types, zoneinfo
- `risk_engine/engine.py:124-130@0017cfe5410be1bf2b587a163c5a440146e5fae4 (validate_order(proposal, portfolio, params, *, composition_waiver): state passed in)`
- risk_engine/monitor.py:88-91@0017cfe5410be1bf2b587a163c5a440146e5fae4 and risk_engine/reconciliation.py:14-16@0017cfe5410be1bf2b587a163c5a440146e5fae4 (now: datetime is an argument and must be tz-aware)

**codex: met.** Order validation, sizing and stop decisions compute from supplied proposals, portfolio state, prices and strategy parameters. Protection planning passes its explicit `now` argument through coverage and expiry checks.

- `risk_engine/engine.py:124@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:231@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:475@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/engine.py:595@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/monitor.py:95@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `risk_engine/reconciliation.py:14@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_risk_engine.py tests/test_risk_engine_inputs.py tests/test_risk_engine_fail_closed.py -> 157 passed in 0.29s

## AR5 (B): met

> Significant architectural decisions are recorded as ADRs with context, decision and consequences, and ADR numbers are unique.

**claude: met.** There are 15 ADRs with unique numbers 0001-0015, each with Context, Decision and Consequences sections.

- `$ for f in docs/adr/*.md; do grep -ciE '^#+ *context\|decision\|consequences'; done -> every ADR 0001-0015 has ctx=1 dec>=1 cons=1`
- `$ ls docs/adr \| cut -c1-4 \| sort \| uniq -d -> (empty: numbers unique)`
- docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:6,16,39@0017cfe5410be1bf2b587a163c5a440146e5fae4 (## Context / ## Decision / ## Consequences)

**codex: met.** All 15 ADRs have unique numbers and contain context, decision and consequences sections. The state store’s Git push and the dispatcher’s scheduled handler implement two of the recorded decisions.

- $ python3 -c "import pathlib,re; files=list(pathlib.Path('docs/adr').glob('*.md')); print(len(files),len({p.name.split('-')[0] for p in files}),sum(all(re.search('^## '+h+r'\b',p.read_text(),re.M) for h in ('Context','Decision','Consequences')) for p in files))" -> 15 15 15
- `docs/adr/0004-durable-intent-lives-in-a-committed-state-file.md:73@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/state_store.py:302@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/adr/0009-protection-monitor-is-dispatched-by-a-cloudflare-cron-worker.md:19@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `dispatcher/worker.js:74@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## AR6 (A): met

> No orphaned subsystems: every top-level package or service is reached from a documented entry point, or the docs mark it experimental or archived.

**claude: met.** Every top-level package or service (risk_engine, ledger, scripts, dispatcher, replay, routines, prompts, memory, state, data, docs/dashboard) is reached from a documented entry point, workflow or Makefile target. The least-referenced scripts are imported by documented entry points.

- `README.md:257-269@0017cfe5410be1bf2b587a163c5a440146e5fae4 (component table: risk_engine/, scripts/*, replay/cases/ via make demo, ledger/, memory/, routines/)`
- `ARCHITECTURE.md:339@0017cfe5410be1bf2b587a163c5a440146e5fae4 (dispatcher/worker.js, dispatcher/setup.sh)`
- $ git grep -ln 'data/broker' -- ':!tests' -> .github/workflows/dashboard.yml, README.md ...; $ git grep -ln 'docs/dashboard' -- .github -> dashboard.yml, tests.yml
- `$ git grep -ln 'alert_delivery.py\|import alert_delivery' -> scripts/heartbeat.py, scripts/protection_monitor.py (least-referenced script, reached as a library)`

**codex: met.** Order preflight reaches the risk engine and configured Postgres ledger. The Worker cron dispatches the protection monitor, workflows invoke the heartbeat and dashboard builders, and the documented demo reaches the replay cases.

- `README.md:259@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_order.py:308@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `ledger/live_path.py:63@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docker-compose.yml:9@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `dispatcher/wrangler.toml:10@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `dispatcher/worker.js:38@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/protection-monitor.yml:96@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/dashboard.yml:50@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:75@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ make demo -> source: replay/cases/2026-09-25-rulebook-edit-without-bump.json  ✓ refused as the pin would`
- `$ node --test dispatcher/worker.test.js \| tail -9 -> # pass 19`

## AR7 (A): met

> Dependencies are minimal: no agent or orchestration framework where plain code does the job, and every runtime dependency declared in the project file is imported somewhere.

**claude: met.** There are no core runtime dependencies. The one optional runtime dependency (psycopg) is imported by ledger/store.py, and no agent or orchestration framework is present.

- `pyproject.toml:6@0017cfe5410be1bf2b587a163c5a440146e5fae4 (dependencies = [])`
- `pyproject.toml:9@0017cfe5410be1bf2b587a163c5a440146e5fae4 (ledger = ["psycopg[binary]>=3.1"])`
- `ledger/store.py:21@0017cfe5410be1bf2b587a163c5a440146e5fae4 (import psycopg)`
- `$ grep -rniE 'langchain\|crewai\|autogen\|llama_index\|langgraph' --include='*.py' --include='*.toml' --include='*.lock' . -> (no matches)`
- `dispatcher/package.json has no dependencies`

**codex: met.** The base Python runtime declares zero dependencies. The sole optional runtime dependency, psycopg, opens ledger connections, and the Worker dispatches with native fetch. Neither uses an agent or orchestration framework.

- `pyproject.toml:6@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `pyproject.toml:9@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `ledger/store.py:21@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `ledger/store.py:37@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `dispatcher/package.json:1@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `dispatcher/worker.js:36@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## AR8 (A): unmet

> The engine's import boundary is enforced by a test or tool (for example, a test asserting the engine imports no broker, network or storage module).

**claude: unmet.** The engine is pure today, but no test or lint rule asserts that risk_engine imports no broker, network or storage module. The only import-related test checks that the ledger imports without psycopg.

- `$ grep -rln "ast.parse\\|sys.modules\\|banned" tests pyproject.toml .github -> none target risk_engine's imports (hits are fixture/loader code)`
- `pyproject.toml:33-38@0017cfe5410be1bf2b587a163c5a440146e5fae4 (ruff select E4,E7,E9,F,B,I; no flake8-tidy-imports banned-api)`
- `tests/test_broker_boundary.py:1@0017cfe5410be1bf2b587a163c5a440146e5fae4 (an end-to-end wrapper test with fake HTTP, not an engine import-boundary assertion)`

**codex: unmet.** The replay test blocks socket and subprocess calls during replay. An engine module can still import a network, broker or storage module without triggering that test, and the configured lint and type checks impose no import restriction.

- `tests/test_replay.py:206@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `pyproject.toml:38@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `pyproject.toml:45@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ rg -n -i 'import.linter\|lint.imports\|forbidden.modules\|banned.api\|flake8.tidy.imports\|sys.meta_path\|ast\.(import\|walk)\|modulefinder\|pydeps\|grimp\|tach check\|deptry' pyproject.toml Makefile tests scripts .github \|\| echo 'No matching import-boundary checks' -> No matching import-boundary checks

## Top gaps (as reported by each grader)

**claude:**
- AR3 (B): ARCHITECTURE.md:328-329 and :347 cite docs/research/0008 and 0009, which do not exist at this SHA. Either commit those research notes or repoint or remove the references so every path the architecture doc names exists.
- AR8 (A): add a test (for example, AST-walk risk_engine/*.py and assert its imports are a stdlib allowlist with no socket/urllib/http/subprocess/psycopg/ledger/scripts) or a ruff flake8-tidy-imports banned-api rule scoped to risk_engine.
- AR3 follow-through: add a check, like tests/test_threat_model_citations.py, that verifies every backticked path in ARCHITECTURE.md exists, so the doc cannot drift again.

**codex:**
- AR8: Add an import-boundary check to the test suite or CI that scans every risk_engine module and fails on a network, broker or storage import, including imports inside functions.
