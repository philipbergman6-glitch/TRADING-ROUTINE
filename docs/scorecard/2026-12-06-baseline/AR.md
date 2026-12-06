# AR: Architecture and boundaries

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: D**  (grade computed from criteria: Claude B-, Codex D)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| AR1 | C | met | unmet | unmet | **unmet** |
| AR2 | C | met | met | — | **met** |
| AR3 | B | met | met | — | **met** |
| AR4 | B | met | met | — | **met** |
| AR5 | B | unmet | unmet | — | **unmet** |
| AR6 | A | met | met | — | **met** |
| AR7 | A | met | met | — | **met** |
| AR8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](AR-claude.json), [codex](AR-codex.json), [tiebreak](AR-tiebreak.json).

## AR1 (C): unmet

> LLM-facing instructions (prompts, routines) live apart from deterministic code, and the docs say where each lives.

**claude: met.** All prompt and routine files are markdown under routines/ and .claude/commands/, and none of them contain code. The README and AGENTS.md say where prompts live and where the risk engine, scripts and ledger live.

- $ git ls-files routines .claude/commands -> routines/{README,daily-summary,market-open,midday,pre-market,weekly-review}.md and .claude/commands/{conviction,daily-summary,market-open,midday,portfolio,pre-market,trade,weekly-review}.md (markdown only); deterministic code is in risk_engine/*.py, ledger/*.py, scripts/*.py
- README.md:93@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (`routines/` \| The instruction files the scheduled agent runs)
- `AGENTS.md:32@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Routine or command behavior -> routines/<name>.md and .claude/commands/<name>.md)`
- `CLAUDE.md:7@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**codex: unmet.** The documented routine and command directories contain the main instructions. The pre-market routine also invokes a shell wrapper that embeds the research model’s system prompt directly in its JSON payload.

- `AGENTS.md:32@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/pre-market.md:88@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/perplexity.sh:28@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/perplexity.sh:37@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: unmet.** The main agent instructions do sit apart from the code: they are markdown files in routines/ and .claude/commands/, and README.md:93 and AGENTS.md:32 say where they live. The criterion still fails as written. scripts/perplexity.sh hard-codes a system prompt (line 28) inside deterministic shell code and sends it to an LLM API (line 34), and the pre-market routine calls this script every day. No doc I checked (README, AGENTS, ARCHITECTURE, routines/README) names this prompt or says where it lives. So at least one LLM-facing instruction lives inside deterministic code and is undocumented. The breach is small: one line, used only in the research helper. It goes away if the prompt moves to a versioned prompt file, or if the docs record it.

- $ git ls-files routines .claude/commands -> .claude/commands/{conviction,daily-summary,market-open,midday,portfolio,pre-market,trade,weekly-review}.md, routines/{README,daily-summary,market-open,midday,pre-market,weekly-review}.md (markdown only)
- README.md:93@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (`routines/` \| The instruction files the scheduled agent runs)
- AGENTS.md:32@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (Routine or command behavior \| Relevant `routines/<name>.md` and `.claude/commands/<name>.md`)
- scripts/perplexity.sh:28@8d548a53cd20ce6a3aa08e2deae1350e0db675ff ({'role': 'system', 'content': 'You are a precise financial research assistant. Cite every claim. Be concise.'},)
- `scripts/perplexity.sh:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (curl -fsS https://api.perplexity.ai/chat/completions)`
- `routines/pre-market.md:88@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (scheduled routine calls bash scripts/perplexity.sh)`
- $ git grep -nE "'role'\|\"role\"\|system prompt\|You are a" -- scripts risk_engine ledger '*.py' '*.sh' -> scripts/perplexity.sh:28: {'role': 'system', 'content': 'You are a precise financial research assistant. ...'} (only embedded prompt found)
- `$ git grep -n perplexity -- README.md AGENTS.md docs/ARCHITECTURE.md routines/README.md -> (no output)`

## AR2 (C): met

> The core packages have no circular imports (command output).

**claude: met.** The declared packages, risk_engine and ledger, have no cycles. scripts/ is not a package (no __init__.py), but it does have a static cycle. The code avoids it at load time with function-local imports (scripts/validate_order.py:223 says 'local: avoids a cycle'). Met for the declared core packages only; a stricter reading that counts scripts/ as core would make this unmet.

- $ python3 -I /tmp/ar_cyc.py . (AST import graph plus Tarjan SCC over risk_engine, ledger, scripts) -> modules: 37 edges: 97; cycles: [['scripts.blotter', 'scripts.validate_order', 'scripts.validate_mutation', 'scripts.replace_stop', 'scripts.coordinator']]; risk_engine.engine -> ['risk_engine.models', 'risk_engine.versions']; ledger.store -> ['risk_engine']
- `pyproject.toml:23@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (packages include = ["risk_engine*", "ledger*"])`
- $ python3 -c "import risk_engine, risk_engine.accounting, risk_engine.monitor, risk_engine.blotter, risk_engine.reconciliation, ledger, ledger.live_path; print('ok')" -> ok

**codex: met.** The import graph for both packaged Python components sorted successfully, including relative imports, function-local imports and imports guarded by TYPE_CHECKING.

- `pyproject.toml:22@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ python3 - <<'PY' import ast from graphlib import TopologicalSorter from importlib.util import resolve_name from pathlib import Path files = {str(p.with_suffix('')).replace('/', '.').removesuffix('.__init__'): p for root in ('ledger', 'risk_engine') for p in Path(root).rglob('*.py')} edges = {m: set() for m in files} for m, p in files.items():     for n in ast.walk(ast.parse(p.read_text())):         if isinstance(n, ast.Import):             edges[m].update(a.name for a in n.names if a.name in files)         elif isinstance(n, ast.ImportFrom):             base = resolve_name('.' * n.level + (n.module or ''), p.parent.name)             for a in n.names:                 child = base + '.' + a.name                 target = child if child in files else base                 if target in files:                     edges[m].add(target) order = tuple(TopologicalSorter(edges).static_order()) print(f'{len(order)} core modules, {sum(map(len, edges.values()))} internal import edges, no cycles') print(' '.join(order)) PY 13 core modules, 24 internal import edges, no cycles

## AR3 (B): met

> One architecture doc has a diagram of the boundary from LLM proposal to engine to broker, and every component and path it names exists at the graded SHA.

**claude: met.** ARCHITECTURE.md has a control-flow diagram from model proposal through the engine to the broker, plus a coordinator diagram. Every file, function, exit code and env flag they name exists at this SHA.

- ARCHITECTURE.md:29@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (diagram: Model proposes -> scripts/validate_order.py -> risk_engine.validate_order() -> scripts/alpaca.sh -> validate_mutation.py -> account_pin.py check -> Alpaca paper API -> ledger)
- `risk_engine/engine.py:102@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (def validate_order)`
- $ grep -n 'ALPACA_RISK_OK\\|exit 5\\|validate_mutation\\|account_pin' scripts/alpaca.sh -> 78: ... account_pin.py" check; 122: if [[ "${ALPACA_RISK_OK:-0}" != "1" ]]; 126: exit 5; 130: python3 .../validate_mutation.py
- `scripts/account_pin.py:23@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (EXIT_PIN = 8)`
- `scripts/validate_order.py:72@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (EXIT_REFUSED = 3)`
- `ledger/live_path.py:69@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (def persist_decision)`
- scripts/coordinator.py:916@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (def coordinate); scripts/coordinator.py:265 (def fold); :778 run; :793 post; state/events.jsonl exists; docs/ACCOUNTS.md exists

**codex: met.** The diagram’s preflight, engine, mutation gate, account pin, paper order endpoint and optional ledger all have corresponding call sites. With fake HTTP transport, the approved payload reached POST unchanged and the oversized order stopped before POST.

- `ARCHITECTURE.md:29@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `routines/market-open.md:245@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_order.py:298@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:130@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:250@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:78@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:254@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/record_broker_response.py:109@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ledger/live_path.py:109@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -u DATABASE_URL python3 -m pytest -q tests/test_broker_boundary.py::test_validated_body_is_the_body_posted tests/test_broker_boundary.py::test_changed_quantity_never_reaches_post → 2 passed in 2.52s

## AR4 (B): met

> The engine's decision functions do no I/O: no network, broker, filesystem or wall-clock calls inside them. State and time come in as arguments.

**claude: met.** risk_engine makes no network, subprocess, file or env calls and never reads the clock; time comes in as a `now` argument. The only I/O-adjacent line is a module-level tz lookup, ZoneInfo('America/New_York'), at risk_engine/accounting.py:32, and it is not inside a decision function.

- $ grep -nE "datetime\.now\|date\.today\|time\.time\|utcnow\|open\(\|os\.environ\|subprocess\|socket\|urllib\|requests\|Path\(\|\.read_text\|getenv\|sleep" risk_engine/*.py -> (no output)
- `$ grep imports in risk_engine/*.py (non-stdlib-pure filtered) -> only datetime, zoneinfo, types`
- `risk_engine/monitor.py:76@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (plan_protection(positions, orders, now: datetime, ...))`
- `risk_engine/reconciliation.py:12@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (reconcile_protection(positions, orders, now))`

**codex: met.** The CLI reads the clock and assembles the portfolio before calling the engine. Order, sizing and stop decisions compute from their arguments, and time-sensitive protection checks receive positions, orders and the evaluation time from the caller.

- `scripts/validate_order.py:285@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:102@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:146@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:446@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/engine.py:545@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/monitor.py:76@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/reconciliation.py:12@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `$ env -u DATABASE_URL python3 -m pytest -q tests/test_risk_engine.py tests/test_reconciliation.py → 68 passed in 0.24s`

## AR5 (B): unmet

> Significant architectural decisions are recorded as ADRs with context, decision and consequences, and ADR numbers are unique.

**claude: unmet.** Two ADRs share number 0004. Also, ADRs 0001, 0002, 0006 and 0008 lack an explicit Context, Decision or Consequences heading.

- `$ ls docs/adr/*.md \| sed 's#.*/##' \| cut -c1-4 \| sort \| uniq -c \| awk '$1>1' -> 2 0004`
- docs/adr/0004-durable-intent-lives-in-a-committed-state-file.md@8d548a53cd20ce6a3aa08e2deae1350e0db675ff and docs/adr/0004-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md@8d548a53cd20ce6a3aa08e2deae1350e0db675ff
- `$ grep -ciE '^#+ *(context\|decision\|consequences)' per ADR -> 0001: 1, 0002: 0, 0006: 2 (no Consequences), 0008: 0`

**codex: unmet.** Two distinct architectural decisions share number 0004. A reference to that number alone can mean either durable intent storage or drill-account isolation.

- $ git ls-files 'docs/adr/0004-*.md' → docs/adr/0004-durable-intent-lives-in-a-committed-state-file.md docs/adr/0004-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md

## AR6 (A): met

> No orphaned subsystems: every top-level package or service is reached from a documented entry point, or the docs mark it experimental or archived.

**claude: met.** risk_engine, ledger, scripts, dispatcher, routines and every risk_engine submodule are reached from a documented entry point: a workflow, routine, command or README instruction. I found no orphaned subsystem.

- $ for each scripts/* grep references in .github routines .claude/commands scripts README dispatcher docs/DRILLS.md -> every script has at least one referrer (e.g. doctor.py: README.md docs/DRILLS.md; setup_drill_account.sh: README.md; protection_sla.py: scripts/heartbeat.py)
- $ grep risk_engine submodule imports in scripts/ledger -> accounting: scripts/reconcile_equity.py; monitor: scripts/protection_monitor.py; blotter: scripts/blotter.py scripts/validate_order.py; reconciliation: scripts/doctor.py ...; versions: scripts/strategy_version.py; market_calendar: scripts/coordinator.py
- `ledger/live_path.py:69@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (persist_decision, called from scripts/validate_order.py)`
- ARCHITECTURE.md:42@8d548a53cd20ce6a3aa08e2deae1350e0db675ff; dispatcher/worker.js is documented in the ARCHITECTURE Monitoring service level table (Dispatcher row)

**codex: met.** The documented order preflight reaches both Python packages, opening Postgres when configured. The dispatcher has a deployment entry point and scheduled handler, and the monitor, heartbeat and dashboard builder have workflow callers. These links establish repository reachability only.

- `README.md:32@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_order.py:298@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_order.py:307@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ledger/live_path.py:63@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ARCHITECTURE.md:327@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `dispatcher/setup.sh:248@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `dispatcher/wrangler.toml:10@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `dispatcher/worker.js:74@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/protection-monitor.yml:92@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/heartbeat.yml:68@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/dashboard.yml:32@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/dashboard/index.html:221@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## AR7 (A): met

> Dependencies are minimal: no agent or orchestration framework where plain code does the job, and every runtime dependency declared in the project file is imported somewhere.

**claude: met.** No runtime dependencies are declared. The only optional runtime extra is psycopg, which is imported. Every other import is stdlib, and there is no agent or orchestration framework.

- `pyproject.toml:6@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (dependencies = [])`
- `pyproject.toml:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (ledger = ["psycopg[binary]>=3.1"])`
- `ledger/store.py:21@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (import psycopg)`
- $ grep -rliE "langchain\|crewai\|autogen\|llama_index\|import anthropic\|import openai" --include='*.py' --include='*.toml' --include='*.json' . ; echo rc=$? -> rc=1
- `dispatcher/package.json@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (no dependencies)`

**codex: met.** The base Python install declares zero runtime dependencies. The optional ledger imports and uses its declared psycopg driver, and the dispatcher uses platform fetch with no npm dependencies or agent framework.

- `pyproject.toml:6@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `pyproject.toml:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ledger/store.py:21@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ledger/store.py:39@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `dispatcher/package.json:1@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `dispatcher/worker.js:36@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## AR8 (A): unmet

> The engine's import boundary is enforced by a test or tool (for example, a test asserting the engine imports no broker, network or storage module).

**claude: unmet.** No test or tool checks that risk_engine imports no broker, network or storage module. Engine purity is stated in AGENTS.md and ARCHITECTURE.md, but nothing enforces it mechanically.

- $ grep -rlnE "import ast\|ast\.parse\|importlib\|risk_engine/\*\|glob\(.*risk_engine" tests/ -> test_build_brain_index.py test_drills.py test_t4_ledger_live_path.py test_deployment_status.py test_build_dashboard_data.py (none inspect risk_engine imports; test_drills.py:160 imports test modules named in DRILLS.md)
- $ grep -nE 'run:\|lint\|import' .github/workflows/tests.yml -> 23: pip install; 37: pytest -v -m "$MARKERS"; 44: node --test ...; 73: pytest -v -m integration (no import-linter or boundary tool)

**codex: unmet.** The import regression test blocks psycopg while loading the ledger and CLI modules. No committed test or tool was found that would reject a new network, broker or storage import inside risk_engine.

- `tests/test_t4_ledger_live_path.py:417@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `.github/workflows/tests.yml:37@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ git grep -nEi 'lint-imports\|import.?linter\|grimp\|ast\.(Import\|ImportFrom)\|modulefinder\|pydeps\|forbidden_modules\|banned-api' -- tests scripts .github pyproject.toml; echo "search exit $?" → search exit 1

## Top gaps (as reported by each grader)

**claude:**
- AR5 (B): renumber one of the two 0004 ADRs so every number is unique, and add explicit Context/Decision/Consequences sections to ADRs 0001, 0002, 0006 and 0008. With AR5 met the grade becomes B+ (all C and B met, 5 of 7 overall).
- AR8 (A): add a test (e.g. AST-walk risk_engine/*.py) asserting that it imports none of socket, urllib, http, subprocess, psycopg, ledger or scripts, and run it in CI.
- AR2 hardening: remove the scripts/ import cycle (blotter -> validate_order -> coordinator -> replace_stop -> validate_mutation) that is currently hidden by function-local imports, so a stricter reading that counts scripts/ as core still passes.

**codex:**
- AR1 is the missing C criterion. Move the Perplexity system prompt into a documented instruction file and have the wrapper load it.
- AR5 is the missing B criterion. Assign one of the two ADR 0004 records a unique number and update references to that decision.
- AR8 is the missing A criterion. Add an automated import-boundary check covering every risk_engine module and verify that a forbidden import makes it fail.
