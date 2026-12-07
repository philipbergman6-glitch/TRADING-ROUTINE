# DS: Docs and story

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

**Merged grade: B-**  (grade computed from criteria: Claude B-, Codex B-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| DS1 | C | met | met | — | **met** |
| DS2 | C | met | met | — | **met** |
| DS3 | B | met | met | — | **met** |
| DS4 | B | unmet | unmet | — | **unmet** |
| DS5 | B | met | unmet | met | **met** |
| DS6 | B | met | met | — | **met** |
| DS7 | A | met | met | — | **met** |
| DS8 | A | unmet | unmet | — | **unmet** |
| DS9 | A | met | met | — | **met** |

Raw grader output: [claude](DS-claude.json), [codex](DS-codex.json), [tiebreak](DS-tiebreak.json).

## DS1 (C): met

> The README says what the system does and how to run the tests without credentials, and that command works.

**claude: met.** The README says what the system does and gives a test command that needs no credentials. I ran that command in a clean environment and it passed.

- `README.md:3-13@0017cfe5410be1bf2b587a163c5a440146e5fae4 (what the system does)`
- `README.md:277-283@0017cfe5410be1bf2b587a163c5a440146e5fae4 (credential-free test command)`
- $ uv sync --locked --extra dev && .venv/bin/python -m pytest -q -m 'not integration' (no ALPACA/DATABASE env vars set) -> 1409 passed, 1 skipped, 1 deselected in 149.91s

**codex: met.** The README describes a scheduled agent that proposes paper trades. Its documented setup and test command passed in a credential-free environment. The dev-only install skips the optional psycopg test module.

- `README.md:5@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:282@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `state/events.jsonl:199@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ uv sync --locked --extra dev → Installed 14 packages in 25ms`
- $ env -i PATH="$PATH" HOME="$HOME" TMPDIR="$TMPDIR" .venv/bin/python -m pytest -q -m 'not integration' → 1409 passed, 1 skipped, 1 deselected in 150.67s (0:02:30)
- `tests/test_ledger.py:25@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## DS2 (C): met

> The README links the architecture doc and the strategy or rule spec.

**claude: met.** The README links both the architecture doc and the strategy spec, and both files exist.

- `README.md:271@0017cfe5410be1bf2b587a163c5a440146e5fae4 ([Architecture](ARCHITECTURE.md) · [Strategy spec](docs/STRATEGY-SPEC.md))`
- `README.md:156@0017cfe5410be1bf2b587a163c5a440146e5fae4 (link to docs/STRATEGY-SPEC.md §2.1)`
- `$ ls ARCHITECTURE.md docs/STRATEGY-SPEC.md -> both exist`

**codex: met.** Both relative links resolve to tracked documents. The README also links directly to the strategy spec’s rule-by-rule enforcement table.

- `README.md:271@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ git ls-files --error-unmatch ARCHITECTURE.md docs/STRATEGY-SPEC.md → ARCHITECTURE.md docs/STRATEGY-SPEC.md`
- `$ rg -n '##+ .*Rules and who enforces' docs/STRATEGY-SPEC.md → 87:### 2.1 Rules and who enforces each (v1.3)`

## DS3 (B): met

> The README's first screen (about 40 lines) states the problem and the key design decision before any installation steps.

**claude: met.** The first 13 lines state the problem and the key design decision. Installation steps do not start until line 275.

- `README.md:3@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('The LLM proposes; deterministic Python disposes.')`
- README.md:8-13@0017cfe5410be1bf2b587a163c5a440146e5fae4 (problem: prose rulebook rewritten, engine unused; decision: every checkable rule runs in code between model and broker)
- `README.md:275@0017cfe5410be1bf2b587a163c5a440146e5fae4 (installation steps start here, well after line 40)`

**codex: met.** By line 13 the reader knows what went wrong with prose rules and why the project put deterministic checks between the model and the broker. Installation begins at line 275.

- `README.md:8@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:12@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:130@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ rg -n '^##' README.md → 275:## Run it locally`

## DS4 (B): unmet

> Every number in the README and the architecture doc (test counts, rule counts, dates, returns) reconciles with a command or a cited file at the graded SHA. The grader checks every number; one mismatch makes this unmet.

**claude: unmet.** Most numbers in the README reconcile, including the generated blocks, the run counts, the incident dates and day counts, and the rule thresholds. Two numbers in ARCHITECTURE.md do not. It says the engine has 57 tests, but test_risk_engine.py has 58. Its scheduler-cadence figures cite docs/research/0008 and 0009, and neither file exists in the repository or its history.

- `ARCHITECTURE.md:184-185@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('57 tests ... run in 0.03s')`
- `$ .venv/bin/python -m pytest -q tests/test_risk_engine.py -> 58 passed in 0.03s`
- ARCHITECTURE.md:328-329,342-347@0017cfe5410be1bf2b587a163c5a440146e5fae4 (figures '2.7–3.8 h late', 'two scheduled runs per weekday' cite docs/research/0008 and 0009)
- `$ find . -name '*0008*' -not -path './.git/*' -not -path './.venv/*' -> only docs/adr/0008-...; git log --all -- 'docs/research/0008*' -> empty`
- Reconciled: $ scripts/readme_numbers.py --check -> exit=0; $ pytest --collect-only (ledger extra) -> 1430 tests collected; -m integration -> 21/1430; $ scripts/performance.py --through 2026-09-18 -> +3.28%, SPY +7.04%, −3.76 pp, DD −10.32%/−4.49%, NVDA −$1,823.96, 61.8%, 15/100; read_runs(): 220 finished runs, 56 refusals, 218 finished through 12-04 with 142 no-trade; git show 11eed5f^:memory/TRADE-LOG.md \| grep -c 'Daytrade count 0' -> 37; f45a763 2026-04-19 → 08-11 = 114 days; 08-11 → 09-17 = 37 days; STRATEGY_VERSION-unset incidents in state/events.jsonl on 20261012..20261016

**codex: unmet.** The generated README counts and both results columns reproduce. Architecture says 57 engine tests and one paper account, while the named test file runs 58 and the repository pins two distinct accounts. The README’s 114-day markdown-and-shell period also includes a Python dashboard builder added July 28, before the engine arrived August 11.

- `ARCHITECTURE.md:184@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ /private/tmp/ds-0017-all/bin/python -m pytest -q tests/test_risk_engine.py → 58 passed in 0.03s`
- `ARCHITECTURE.md:323@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/accounts.json:2@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/accounts.json:6@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:37@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ git log --diff-filter=A --format='%h %as %s' -- scripts/build_dashboard_data.py → 2d52cda 2026-07-28 Auto-regenerate dashboard data.js from memory logs on EOD push
- $ /private/tmp/ds-0017-all/bin/python scripts/readme_numbers.py --check && echo 'README generated numbers and returns match' → README generated numbers and returns match
- `$ /private/tmp/ds-0017-all/bin/python scripts/performance.py --through 2026-09-18 → Relative             −3.76 pp`
- `$ /private/tmp/ds-0017-all/bin/python scripts/performance.py --through 2026-12-04 → Relative             −1.24 pp`
- `$ git show 11eed5f^:memory/TRADE-LOG.md \| rg -c -F 'Daytrade count 0' → 37`
- `risk_engine/versions.py:142@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/coordinator.py:85@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_mutation.py:58@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## DS5 (B): met

> A limitations ("what this does not do") section exists, and nothing in the code contradicts it.

**claude: met.** The limitations section exists. The claims I checked against the code all hold: paper-only, the monitor's actual cadence, and rule 5 as a midday script check. I found no contradiction.

- `README.md:210-225@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('What this does not do')`
- `scripts/alpaca.sh:31,39-41@0017cfe5410be1bf2b587a163c5a440146e5fae4 (paper endpoint hard-coded, non-paper refused)`
- `.github/workflows/protection-monitor.yml:11,34@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('~2 runs a day'; cron '0,30 13-20 * * 1-5')`
- `scripts/loss_cuts.py:39@0017cfe5410be1bf2b587a163c5a440146e5fae4 (−7% computed as a script, not a resting order)`

**codex: unmet.** The limitations section says paper endpoints are hard-coded in `alpaca.sh`. That holds for order execution, but the read-only heartbeat independently opens a configurable calendar URL and checks only its string prefix. The committed workflow supplies the paper URL.

- `README.md:210@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `README.md:212@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:39@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/heartbeat.py:245@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/heartbeat.py:254@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:42@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**tiebreak: met.** The limitations section exists (README.md:210-225). I checked each verifiable item against the code. (1) Paper-only: alpaca.sh hard-codes the paper endpoint and refuses any other one. I confirmed this by running it: exit 4. The other Python broker paths (heartbeat.py, validate_order.py) also refuse or reject non-paper endpoints. No live trading URL exists in the code. (2) Rules 9 and 11: both appear only as UNMECHANISED entries in engine.py, with no executable check. (3) Rule 5: the -7% cut is computed by scripts/loss_cuts.py and run in the midday routine. It is not a resting order. (4) Protection monitor: the cron is configured for every 30 minutes, as the README says. dispatcher/worker.js exists, but ADR 0009 says its deployment is pending, which matches 'not provisioned yet'. One comment in protection-monitor.yml:15-16 says the level 'is met by dispatcher/worker.js'. That is a design statement in a comment, not executable behaviour, and ADR 0009 qualifies it, so it does not contradict the limitation. The 'about twice a day' firing rate is a claim about the runtime. I did not verify it with gh, but no code contradicts it. Items 'no claim to beat the market', 'refusals don't prove losses avoided' and 'ideas not evaluated' are scope statements that code cannot contradict. I found no contradiction.

- `README.md:210@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('## What this does not do' section, lines 210-225)`
- `scripts/alpaca.sh:31@0017cfe5410be1bf2b587a163c5a440146e5fae4 (API defaults to https://paper-api.alpaca.markets/v2)`
- `scripts/alpaca.sh:39-43@0017cfe5410be1bf2b587a163c5a440146e5fae4 (any non-paper endpoint -> 'REFUSING ... no live override is supported', exit 4)`
- Command: env -i PATH="$PATH" HOME=/tmp ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account; echo "exit=$?" -> 'REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2).' / 'This deployment is paper-only; no live override is supported.' / 'exit=4'
- `scripts/heartbeat.py:245-247@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Python broker call refuses non-paper endpoint)`
- `scripts/validate_order.py:244-245@0017cfe5410be1bf2b587a163c5a440146e5fae4 (_is_paper only true for paper endpoint)`
- Command: grep -rln "alpaca.markets" scripts risk_engine dispatcher replay -> only scripts/alpaca.sh, validate_order.py, heartbeat.py, setup_drill_account.sh (the last only opens app.alpaca.markets/paper dashboard URLs, lines 220,231); no live trading endpoint in code
- `risk_engine/engine.py:65-68@0017cfe5410be1bf2b587a163c5a440146e5fae4 (rule 9 'sector_momentum' in UNMECHANISED, Judgement class)`
- risk_engine/engine.py:103-106@0017cfe5410be1bf2b587a163c5a440146e5fae4 (rule 11 'patience_over_activity' in UNMECHANISED); grep -rn -i momentum scripts/*.py risk_engine/*.py finds no executable rule-9/11 check
- scripts/loss_cuts.py:39@0017cfe5410be1bf2b587a163c5a440146e5fae4 (CUT_AT_PLPC = -0.07 computed by script) and routines/midday.md:222@0017cfe5410be1bf2b587a163c5a440146e5fae4 (run at midday), consistent with 'Rule 5 is late by design'
- `risk_engine/engine.py:114-119@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Structurally late: a scheduled check cannot fire at exactly -7%')`
- `.github/workflows/protection-monitor.yml:34@0017cfe5410be1bf2b587a163c5a440146e5fae4 (cron '0,30 13-20 * * 1-5', i.e. configured every 30 min as README says)`
- docs/adr/0009-protection-monitor-is-dispatched-by-a-cloudflare-cron-worker.md:3@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('Status: accepted (deployment pending the owner)'), consistent with README 'dispatcher ... not provisioned yet'

## DS6 (B): met

> Authorship is stated honestly: the docs say the code is AI-agent-written and human-directed.

**claude: met.** The README says plainly that AI agents wrote the code and a human directed the work, and the commit trailers agree.

- `README.md:229-232@0017cfe5410be1bf2b587a163c5a440146e5fae4 ('The code is agent-written and human-directed. AI coding agents, Claude Code and Codex, wrote it.')`
- `$ git show -s a9f1f5c -> 'Co-Authored-By: Claude Opus 5 (1M context)'`

**codex: met.** The authorship section names the coding agents and describes the owner’s design, direction and review role. Agent co-authorship on the engine commit and owner-attributed merges corroborate that division of work.

- `README.md:229@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Add deterministic risk engine, Postgres ledger, and honest docs (#12)`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Co-authored-by: Claude Opus 5 (1M context) <noreply@anthropic.com>`
- `3b966828e1b5b893251015d1157e9d112c96a0a7 — AI coding agents (Claude Code, Codex) wrote the code; the owner directed`
- $ git log -3 --format='%H %an %s' --author='philip' --merges → 0017cfe5410be1bf2b587a163c5a440146e5fae4 philipbergman6-glitch Merge pull request #290 from philipbergman6-glitch/272-ci-hygiene

## DS7 (A): met

> An offline demo runs in one command, with no network and no credentials, and shows recorded proposals refused or allowed with the rule and reason. Its output matches what the docs say it shows.

**claude: met.** One command runs the demo offline with no credentials. It shows all five recorded proposals approved or refused, each with its rule and reason. The output matches the README excerpt and the case table line for line.

- $ make demo -> '[2/5] 2026-10-29 market-open BUY LLY 11 @ 1385.15 ... broker gate @ live ask REFUSED stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%' ... 'No network, no credentials: every broker answer above is read from replay/cases/.' (0.17s total)
- `$ grep -nE 'import (socket\|urllib\|requests\|http)\|subprocess' scripts/demo.py scripts/replay.py -> no matches`
- `README.md:15-21,123-129@0017cfe5410be1bf2b587a163c5a440146e5fae4 (documented output and the five-case table)`

**codex: met.** One command replayed all five scenes, including the explicitly labelled counterfactual rulebook edit. The README excerpt matched the output verbatim, and replay passed with sockets and subprocesses disabled.

- $ env -i PATH="$PATH" make demo → engine @ plan price     APPROVED  every engine rule cleared       broker gate @ live ask  REFUSED   stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%
- $ env -i PATH="$PATH" make demo → Mon 08:34 ET broker gate  REFUSED   quote must be no more than 60 seconds old       Tue 09:32 ET broker gate  APPROVED  every gate cleared
- $ /private/tmp/ds-0017-all/bin/python -m pytest -q tests/test_replay.py::test_replay_needs_no_network_no_subprocess_and_no_credentials tests/test_demo.py::test_the_readme_excerpt_is_verbatim_demo_output → 2 passed in 0.12s
- `tests/test_replay.py:206@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/replay.py:510@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `replay/cases/2026-10-29-lly-stop-distance.json:7@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `state/events.jsonl:199@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## DS8 (A): unmet

> Docs do not contradict code: for a sample of 10 factual claims across the README, the architecture doc, the ADRs and the glossary, every one holds.

**claude: unmet.** I checked ten claims and eight hold. Two in ARCHITECTURE.md fail: the engine test count, and the citations to research documents that do not exist.

- `Sample (chose 10 checkable claims spread across README, ARCHITECTURE, ADR 0015, CONTEXT):`
- `1 README.md:92-93 alpaca.sh refuses non-paper endpoint -> scripts/alpaca.sh:39-41 HOLDS`
- `2 README.md:99 floats rejected -> risk_engine/models.py:64-65 HOLDS`
- `3 README.md:129 quote >60s refused -> scripts/validate_mutation.py:64,333 HOLDS`
- `4 README.md:166 rule 6 ladder +15/+20 -> risk_engine/versions.py:152 HOLDS`
- `5 README.md:173 rule 12 after 3 sessions under band -> scripts/deployment_status.py:41,44 HOLDS`
- `6 ARCHITECTURE.md:203-204 max 6 positions/20%/3 trades/85% -> risk_engine/versions.py:142-148 HOLDS`
- `7 ARCHITECTURE.md:184 '57 tests' -> pytest tests/test_risk_engine.py: 58 passed FAILS`
- `8 ARCHITECTURE.md:328-329 decided from docs/research/0008 and 0009 -> files absent from repo and history FAILS`
- `9 docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:22-25 rule 5 via loss_cuts.py -> scripts/loss_cuts.py:39 HOLDS`
- `10 CONTEXT.md:209-213 refusals of model counted apart from monitor -> make demo tally '27 ... (protection monitor's 29 counted apart)' HOLDS`

**codex: unmet.** I selected concrete claims about order safety, monitoring and account identity across all four document groups: three from the README, three from Architecture, two from ADRs and two from the glossary. Seven held; the sole-transport, universal hash-refusal and single-account claims contradicted code or configuration.

- 1. README.md:92@0017cfe5410be1bf2b587a163c5a440146e5fae4 claims one broker transport. Failed: scripts/heartbeat.py:254@0017cfe5410be1bf2b587a163c5a440146e5fae4 opens the broker calendar directly.
- 2. README.md:99@0017cfe5410be1bf2b587a163c5a440146e5fae4 says float money inputs are rejected. Passed: risk_engine/models.py:64@0017cfe5410be1bf2b587a163c5a440146e5fae4.
- 3. README.md:101@0017cfe5410be1bf2b587a163c5a440146e5fae4 says a rulebook hash mismatch refuses every order. Failed: scripts/strategy_version.py:130@0017cfe5410be1bf2b587a163c5a440146e5fae4 creates the binding error, and scripts/validate_mutation.py:243@0017cfe5410be1bf2b587a163c5a440146e5fae4 permits protective-stop restoration under that error.
- 4. ARCHITECTURE.md:55@0017cfe5410be1bf2b587a163c5a440146e5fae4 says bulk cancellation and closing are refused. Passed: scripts/validate_mutation.py:224@0017cfe5410be1bf2b587a163c5a440146e5fae4.
- 5. ARCHITECTURE.md:334@0017cfe5410be1bf2b587a163c5a440146e5fae4 specifies a 90-minute protection-check limit. Passed: scripts/protection_sla.py:26@0017cfe5410be1bf2b587a163c5a440146e5fae4.
- 6. ARCHITECTURE.md:323@0017cfe5410be1bf2b587a163c5a440146e5fae4 says there is one paper account. Failed: scripts/accounts.json:2@0017cfe5410be1bf2b587a163c5a440146e5fae4 and scripts/accounts.json:6@0017cfe5410be1bf2b587a163c5a440146e5fae4 pin distinct production and drill accounts.
- 7. docs/adr/0002-buy-protection-uses-oto-with-a-fixed-leg-converted-to-trailing.md:55@0017cfe5410be1bf2b587a163c5a440146e5fae4 requires whole shares for OTO entries. Passed: risk_engine/protection.py:112@0017cfe5410be1bf2b587a163c5a440146e5fae4.
- 8. docs/adr/0014-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md:29@0017cfe5410be1bf2b587a163c5a440146e5fae4 says an account-pin mismatch refuses writes. Passed: tests/test_account_profiles.py:172@0017cfe5410be1bf2b587a163c5a440146e5fae4 checks exit 8 and zero POSTs.
- 9. CONTEXT.md:83@0017cfe5410be1bf2b587a163c5a440146e5fae4 requires live, unexpired GTC stops covering the full held quantity. Passed: tests/test_reconciliation.py:33@0017cfe5410be1bf2b587a163c5a440146e5fae4 exercises canceled, held, expired, short-quantity and day orders.
- 10. CONTEXT.md:170@0017cfe5410be1bf2b587a163c5a440146e5fae4 defines broad ETFs using the maintained sector-fund and index-tracker lists. Passed: risk_engine/versions.py:73@0017cfe5410be1bf2b587a163c5a440146e5fae4.

## DS9 (A): met

> The decision history is told with evidence: how and why rules moved from prompt to code, each step linked to a commit or an incident.

**claude: met.** The README and the ADRs explain how and why rules moved from prompts into code. Each step links to a commit or incident, and the commit dates and contents match the claims.

- `README.md:35-85@0017cfe5410be1bf2b587a163c5a440146e5fae4 (incidents A–C, each linked to a commit)`
- `$ git log -1 --format='%ad %s' 445ff83 -> '2026-09-29 feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)'`
- $ git log -1 c92afde -> '2026-09-25 weekly review 2026-09-25'; a9d41b0 -> '2026-08-11 Add deterministic risk engine...'; a9f1f5c -> '2026-09-17 fix(safety): implement 2026-09-17 audit findings' (touches scripts/alpaca.sh +38)
- `$ git log --since=2026-09-29 -- memory/TRADING-STRATEGY.md -> 445ff83, 1364dbb, 968c7f6 (all PR merges)`
- docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:1-30@0017cfe5410be1bf2b587a163c5a440146e5fae4 (Advisory→Script/Judgement, tickets #247/#249)

**codex: met.** The history links distinct failures to distinct changes: skippable prose led to an engine and then exact-payload validation in the adapter, an unversioned weekly-review edit led to rulebook pinning, and unreliable model-reported figures led to fill-based statistics. The cited diffs and commits substantiate those transitions.

- `README.md:45@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — The strategy rulebook was prose the model could choose to ignore, and`
- `$ git show --format= a9d41b0 -- risk_engine/engine.py \| rg '^\+def validate_order' → +def validate_order(`
- `2f4d40deb72db24001783d513698b49b3ac591e0 — feat(t1): gate mutating alpaca paths behind validate_order`
- `a9f1f5c1d2e8da655e5395167819570eff7bf34e — fix(safety): implement 2026-09-17 audit findings`
- `$ git show a9f1f5c -- scripts/alpaca.sh \| rg '^[+].*validate_mutation' → +    python3 "$(dirname "$0")/validate_mutation.py" "$cmd" "${1:-}" >&2`
- `$ git show c92afde --format= --numstat -- memory/TRADING-STRATEGY.md → 16	0	memory/TRADING-STRATEGY.md`
- `445ff83845f72b72c08288ae7952dc7a106a3e36 — feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)`
- `8e9ae6308b664363b563fd181a9ead9afb5566c1 — routines: weekly-review and daily-summary take closed-trade stats from broker fills (#85)`

## Top gaps (as reported by each grader)

**claude:**
- DS4 (B bar, blocks B): ARCHITECTURE.md:184 says the engine has '57 tests', but tests/test_risk_engine.py has 58. Its cadence figures (lines 328-347) cite docs/research/0008 and 0009, which are not in the repo. To fix: generate or remove the test count, and commit the cited research files or remove the numbers that depend on them.
- DS8 (A bar): two of the ten sampled claims fail, both in ARCHITECTURE.md. Fixing the test count and the missing research citations would satisfy it.
- No other criteria are unmet. With DS4 fixed the grade becomes B+; with DS8 also fixed it becomes A.

**codex:**
- DS4 — Correct the engine-test count, account count and pre-engine chronology. Reconcile the remaining historical and operational numbers against dated records alongside the existing generated README checks.
- DS5 — Scope the paper-endpoint limitation to order execution and describe the heartbeat’s separate read-only calendar path, or route that lookup through the same exact endpoint check.
- DS8 — Document the heartbeat transport and protective-stop restoration exception in the README, and distinguish the scored and drill accounts in Architecture.
