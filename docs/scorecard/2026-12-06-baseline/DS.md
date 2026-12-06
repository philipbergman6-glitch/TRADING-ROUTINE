# DS: Docs and story

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: C**  (grade computed from criteria: Claude C, Codex C)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| DS1 | C | met | met | — | **met** |
| DS2 | C | met | met | — | **met** |
| DS3 | B | met | met | — | **met** |
| DS4 | B | unmet | unmet | — | **unmet** |
| DS5 | B | unmet | unmet | — | **unmet** |
| DS6 | B | unmet | unmet | — | **unmet** |
| DS7 | A | unmet | met | unmet | **unmet** |
| DS8 | A | unmet | unmet | — | **unmet** |
| DS9 | A | unmet | met | unmet | **unmet** |

Raw grader output: [claude](DS-claude.json), [codex](DS-codex.json), [tiebreak](DS-tiebreak.json).

## DS1 (C): met

> The README says what the system does and how to run the tests without credentials, and that command works.

**claude: met.** The README describes the system and gives an offline test command. The command passes with no credentials set. The README never says outright that the command needs no credentials, but in practice it doesn't.

- `README.md:3-6@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (what the system does)`
- `README.md:109-112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (test command)`
- `$ .venv/bin/python -m pytest -q -m 'not integration' (no credentials in env) -> 1026 passed, 1 skipped, 1 deselected in 196.87s`

**codex: met.** The README explains the paper-trading system and gives a working credential-free test command. An initial grader proxy blocked local HTTP test stubs. The full rerun above passed with the proxy removed.

- `README.md:3@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `README.md:112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:250@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i HOME="$HOME" PATH="$PATH" TMPDIR="$TMPDIR" .venv/bin/python -m pytest -q -m 'not integration' → 1026 passed, 1 skipped, 1 deselected in 202.06s (0:03:22)

## DS2 (C): met

> The README links the architecture doc and the strategy or rule spec.

**claude: met.** Both linked files exist at the graded SHA.

- `README.md:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff links [Architecture](ARCHITECTURE.md) and [Strategy spec](docs/STRATEGY-SPEC.md)`
- `$ ls ARCHITECTURE.md docs/STRATEGY-SPEC.md -> both exist`

**codex: met.** Both relative links resolve to their intended documents in the graded tree.

- `README.md:9@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `$ git ls-tree -r --name-only HEAD ARCHITECTURE.md docs/STRATEGY-SPEC.md → ARCHITECTURE.md docs/STRATEGY-SPEC.md`

## DS3 (B): met

> The README's first screen (about 40 lines) states the problem and the key design decision before any installation steps.

**claude: met.** Lines 3-6 come before any install step. They say an LLM agent proposes trades and a deterministic risk engine gates every order ('Nothing trades without passing the engine'). The problem (an untrusted agent must not trade unchecked) is implied rather than stated outright, so this is a marginal pass.

- `README.md:3-6@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `README.md:107@8d548a53cd20ce6a3aa08e2deae1350e0db675ff (first install step, '## Run it locally')`

**codex: met.** Lines 3–6 frame the problem of letting an agent propose paper trades while controlling which orders reach the broker. They introduce deterministic approval before the first installation command on line 110.

- `README.md:3@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `README.md:5@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `README.md:110@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:130@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/validate_mutation.py:250@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## DS4 (B): unmet

> Every number in the README and the architecture doc (test counts, rule counts, dates, returns) reconciles with a command or a cited file at the graded SHA. The grader checks every number; one mismatch makes this unmet.

**claude: unmet.** The README's headline test count (979, of which 958 offline and 21 integration) doesn't match the 1027 tests collected, of which 1 is marked integration. One mismatch is enough to make this unmet.

- `README.md:20@8d548a53cd20ce6a3aa08e2deae1350e0db675ff claims 'Tests \| 979 (958 offline, 21 against a real Postgres in CI)'`
- `$ pytest -q --collect-only -> 1027 tests collected`
- `$ pytest -q --collect-only -m integration -> 1/1027 tests collected (1026 deselected)`
- ARCHITECTURE.md:184@8d548a53cd20ce6a3aa08e2deae1350e0db675ff '57 tests' vs $ pytest --collect-only tests/test_risk_engine.py -> 57 tests collected (this one holds)

**codex: unmet.** The README lists 979 tests, including 958 offline. Collection gives 1,047 total, including 1,026 offline and 21 integration. The architecture also fixes reservation expiry at 16:00 despite the implemented 13:00 early close, and its cited research files for historical monitoring figures are absent.

- `README.md:20@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ uv run --offline --locked --isolated --extra dev --extra ledger python -m pytest --collect-only -q -m integration \| tail -1 → 21/1047 tests collected (1026 deselected) in 4.31s
- `ARCHITECTURE.md:98@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/coordinator.py:378@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `risk_engine/market_calendar.py:100@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ARCHITECTURE.md:330@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `$ git ls-files 'docs/research/0008*' 'docs/research/0009*' \| wc -l → 0`

## DS5 (B): unmet

> A limitations ("what this does not do") section exists, and nothing in the code contradicts it.

**claude: unmet.** Neither the README nor the architecture doc has a limitations section. The nearest thing is ARCHITECTURE's 'Deliberate deferrals', and one of its own headings is contradicted by the scheduled protection monitor that exists in the code.

- `$ grep -niE 'does not do\|limitation\|non-goal' README.md ARCHITECTURE.md CONTEXT.md -> no output`
- ARCHITECTURE.md:289@8d548a53cd20ce6a3aa08e2deae1350e0db675ff deferral heading 'Read-only reconciliation, not a scheduled loop' vs ARCHITECTURE.md:295-297 and scripts/protection_monitor.py (scheduled protection-monitor workflow with renew/convert/tighten)

**codex: unmet.** The “Deliberate deferrals” section says there is one paper account. The committed configuration pins two distinct accounts, and the wrapper implements and tests separate production and drill profiles.

- `ARCHITECTURE.md:254@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `ARCHITECTURE.md:311@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/accounts.json:6@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:57@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_account_profiles.py:98@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## DS6 (B): unmet

> Authorship is stated honestly: the docs say the code is AI-agent-written and human-directed.

**claude: unmet.** No doc says the code is AI-agent-written and human-directed. The README calls the system 'AI-assisted', which describes how it runs, not who wrote it.

- $ grep -rniE 'AI-agent\|agent-written\|written by (claude\|codex\|an ai)\|human-directed\|authorship' README.md ARCHITECTURE.md CONTEXT.md AGENTS.md CLAUDE.md docs/*.md -> only docs/RUBRIC.md:150 (the criterion text itself)

**codex: unmet.** The docs describe Claude’s trading duties and name the coding agents. Commit history credits agent contributions, but I found no documentation stating that agents wrote the code under human direction.

- `README.md:4@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `README.md:138@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ git grep -niE '(agent[- ]written\|AI[- ]written\|AI[- ]generated code\|human[- ]directed\|code (was \|is )?(written\|generated) by)' HEAD -- '*.md' ':!docs/RUBRIC.md' ':!docs/SCORECARD.md' ':!docs/scorecard/**' \| wc -l → 0
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Co-authored-by: Claude Opus 5 (1M context) <noreply@anthropic.com>`

## DS7 (A): unmet

> An offline demo runs in one command, with no network and no credentials, and shows recorded proposals refused or allowed with the rule and reason. Its output matches what the docs say it shows.

**claude: unmet.** No offline one-command demo exists or is documented.

- `$ ls scripts \| grep -iE 'demo\|replay' -> no output`
- `$ grep -niE demo README.md ARCHITECTURE.md -> no output`

**codex: met.** The documented one-command query shows the proposed 11-share LLY buy, its refusal, the violated rule, and the measured distance. All 46 October output rows matched the timestamps and reasons in the committed run and intent records.

- `docs/brain/README.md:25@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/build_brain_index.py:313@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:197@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `state/events.jsonl:199@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" .venv/bin/python scripts/build_brain_index.py --refusals 2026-10 → 2026-10-29T13:45:18+00:00  market-open  LLY  LLY 11 buy refused by submit_entry: stop_distance 10.72% outside 9.5-10.5% band

**tiebreak: unmet.** The only candidate, `build_brain_index.py --refusals`, does run offline in one command with no credentials, but it is a query over the refusal log, not a demo. It prints only refusals and never shows an allowed proposal. Many of its rows are monitor holds, a missing env var, or skipped buys rather than model proposals, and many name no rule. No doc presents it as a demo or says what a demo's output should be.

- `$ ls scripts \| grep -iE 'demo\|replay' -> no output (scripts/ has no demo or replay entry point)`
- $ grep -rniE 'demo\|replay' README.md ARCHITECTURE.md docs/*.md -> no demo described; hits are state-store replay (ARCHITECTURE.md:69, :87), drills, and the rubric itself
- `docs/brain/README.md:28@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" python3 -I scripts/build_brain_index.py --refusals 2026-10 -> '2026-10-12T21:38:31+00:00  protection-monitor  XLP  XLP: HOLD fixed 79.91: stop_never_lowered: stop may never move down: 79.91 -> 75.92238' ... '2026-10-13T20:16:13+00:00  daily-summary  MPC  STRATEGY_VERSION is unset; the approved version is v1.3: set STRATEGY_VERSION=v1' ... '2026-10-21T13:45:46+00:00  market-open  TMO  BUY TMO 15 skipped: no verified live print (IEX quote 1.9-5.5% wide 13:34-13:45 UTC)'

## DS8 (A): unmet

> Docs do not contradict code: for a sample of 10 factual claims across the README, the architecture doc, the ADRs and the glossary, every one holds.

**claude: unmet.** Three of the ten sampled claims don't hold. The README calls the buy order a 'bracket' but the code requires OTO, the test count is wrong, and a deferral heading is contradicted by the code.

- `Sample method: 10 checkable factual claims from README, ARCHITECTURE, an ADR and the glossary, picked to cover safety mechanisms, numbers and parameters.`
- `1 HOLDS README.md:53 non-paper endpoint refused -> scripts/alpaca.sh:39@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `2 HOLDS README.md:52 float rejected at boundary -> risk_engine/models.py:63-65@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `3 HOLDS ARCHITECTURE.md:184 '57 tests' -> pytest --collect-only tests/test_risk_engine.py -> 57 tests collected`
- `4 HOLDS ARCHITECTURE.md:203-204 max 6 positions/20%/3 per week/85% -> risk_engine/versions.py:128-131@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `5 HOLDS ARCHITECTURE.md:229 trail ladder 10->7 at +15->5 at +20 -> risk_engine/versions.py:136@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `6 HOLDS docs/adr/0002 buy uses OTO -> risk_engine/protection.py:126 '"order_class": "oto"'`
- `7 HOLDS CONTEXT.md glossary 'Routine' = pre-market, market-open, midday, daily-summary, weekly-review -> routines/ directory`
- 8 FAILS README.md:33-34 'A buy is always a bracket' -> risk_engine/protection.py:126 and scripts/validate_mutation.py:205 require order_class 'oto', not 'bracket'
- `9 FAILS README.md:20 '979' tests -> 1027 collected`
- `10 FAILS ARCHITECTURE.md:289 'Read-only reconciliation, not a scheduled loop' -> scheduled scripts/protection_monitor.py, described in ARCHITECTURE.md:295-297`

**codex: unmet.** I selected ten operational claims with executable checks, taking three from the README, three from the architecture, two from distinct ADRs, and two from the glossary. Seven held and three contradicted code.

- 1. README.md:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — contradicted. The README calls every buy a bracket. The gate requires order_class=oto at scripts/validate_mutation.py:205@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 2. README.md:52@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. Float money raises TypeError at risk_engine/models.py:63@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 3. README.md:121@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. The default production paper profile is exercised at tests/test_account_profiles.py:92@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 4. ARCHITECTURE.md:70@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. Lease polling defaults to 15 seconds at scripts/coordinator.py:78@8d548a53cd20ce6a3aa08e2deae1350e0db675ff and waits at scripts/coordinator.py:950@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 5. ARCHITECTURE.md:98@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — contradicted. Lost-entry recovery uses the calendar session close at scripts/coordinator.py:480@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, including the early close exercised at tests/test_market_calendar.py:26@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 6. ARCHITECTURE.md:247@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — contradicted. The document says sector failures cannot be computed. The fill-based two-loss ban is exercised at tests/test_blotter.py:109@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 7. docs/adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing.md:53@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. Order proposals require whole shares at risk_engine/models.py:255@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 8. docs/adr/0004-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md:22@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. A process with both account key pairs exits 6 at scripts/alpaca.sh:52@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 9. CONTEXT.md:29@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. The equity parser selects EOD Snapshot headers at scripts/build_dashboard_data.py:112@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.
- 10. CONTEXT.md:84@8d548a53cd20ce6a3aa08e2deae1350e0db675ff — verified. Coverage checks status, time in force, expiry, and full remaining quantity at risk_engine/reconciliation.py:55@8d548a53cd20ce6a3aa08e2deae1350e0db675ff and risk_engine/reconciliation.py:70@8d548a53cd20ce6a3aa08e2deae1350e0db675ff.

## DS9 (A): unmet

> The decision history is told with evidence: how and why rules moved from prompt to code, each step linked to a commit or an incident.

**claude: unmet.** The git history does show rules moving into code, but no doc tells that story with each step linked to a commit or incident. ARCHITECTURE only lists the current enforced-versus-judgement split.

- $ grep -rniE 'prompt to code\|from prose\|graduat\|history of' README.md ARCHITECTURE.md CONTEXT.md docs/adr docs/STRATEGY-SPEC.md docs/research -> only ARCHITECTURE.md:249 ('this rule graduates into the engine', future tense)
- $ git log --oneline \| grep -iE 'prompt\|incident\|mechan\|enforce' -> e.g. 295d3f0 'engine: enforce rule 14 composition mandate (#136)', 0a01fa2 'ARCHITECTURE: stop listing uncalled validators as enforced'

**codex: met.** The commits explain why discretionary prose became an order gate, how scheduled routines adopted it, and why the midday trail ladder and deployment backstop needed executable checks. The strategy spec ties the composition rule to the September 17 XLE entry, and its implementation commit and refusal test show the later move to engine enforcement.

- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Add deterministic risk engine, Postgres ledger, and honest docs (#12)`
- `2f4d40deb72db24001783d513698b49b3ac591e0 — feat(t1): gate mutating alpaca paths behind validate_order`
- `8d7ea1e305883f1526689c33b61240ba03075e6d — feat(t2): wire midday trail/stop through engine validators (#32)`
- `026421aaf60d17a67129d313443ac5af77efb17c — feat(backstop): compute rule-12 deployment mandate in pre-market/market-open`
- `tests/test_t2_midday_trail_validators.py:105@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `tests/test_deployment_status.py:39@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/STRATEGY-SPEC.md:106@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `295d3f027a74832b314ebad42500b8fca0f032b8 — there too. Spec row 14 moves from Advisory to Engine.`
- `tests/test_composition_mandate.py:56@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: unmet.** Single commits record individual moves (e.g. 295d3f0 moves rule 14 from Advisory to Engine), and STRATEGY-SPEC gives each rule's current class. But no doc tells the history of how and why rules moved from prompt to code with each step linked to a commit or incident. ARCHITECTURE.md:247-249 still describes the sector-exit rule as not computable, while STRATEGY-SPEC row 10 classes it as Script. The criterion asks for a story told in the docs, and commit messages scattered through git log do not meet that.

- $ grep -rniE 'prompt to code\|prose to code\|from prose\|graduat\|history of\|how we got\|timeline\|was prose' README.md ARCHITECTURE.md CONTEXT.md docs (excluding RUBRIC) -> only ARCHITECTURE.md:249 ('Add the field and this rule graduates into the engine.', future tense) plus unrelated hits
- `ARCHITECTURE.md:247@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docs/STRATEGY-SPEC.md:106@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `295d3f027a74832b314ebad42500b8fca0f032b8 — 'there too. Spec row 14 moves from Advisory to Engine.'`
- $ grep -rniE 'mechanis\|advisory to engine\|was advisory\|moved? from (advisory\|prompt)' README.md ARCHITECTURE.md docs/PROJECT-STATUS.md docs/STRATEGY-ASSESSMENT.md docs/adr -> no narrative of rule migration (hits are ARCHITECTURE.md:238/247 on unenforced rules, ADR 0002:27 on stop mechanism)

## Top gaps (as reported by each grader)

**claude:**
- DS4: make every number in README and ARCHITECTURE reconcile at the SHA. Start with the README test count (979/958/21), which should read 1027 collected with 1 integration, or be generated by a check.
- DS6: say plainly in the README that the code is written by AI agents (Claude/Codex) under human direction.
- DS5: add a 'What this does not do' section to the README, and make sure nothing in the code contradicts it (for example, drop the stale 'not a scheduled loop' deferral).

**codex:**
- DS4 — Update the README to 1,047 tests, including 1,026 offline and 21 integration. Reconcile the remaining numerical claims with code and supply the missing records behind the monitoring figures.
- DS5 — Update the limitations section to distinguish the scored paper account from the isolated drill account, and verify each stated limitation against current behavior.
- DS6 — Add a reader-facing authorship statement describing which code the AI agents wrote and how the human directed and reviewed that work.
