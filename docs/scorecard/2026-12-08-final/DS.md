# DS: Docs and story

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

**Merged grade: A-**  (grade computed from criteria: Claude A, Codex D)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| DS1 | C | met | unmet | met | **met** |
| DS2 | C | met | met | — | **met** |
| DS3 | B | met | met | — | **met** |
| DS4 | B | met | unmet | met | **met** |
| DS5 | B | met | met | — | **met** |
| DS6 | B | met | met | — | **met** |
| DS7 | A | met | met | — | **met** |
| DS8 | A | met | unmet | unmet | **unmet** |
| DS9 | A | met | met | — | **met** |

Raw grader output: [claude](DS-claude.json), [codex](DS-codex.json), [tiebreak](DS-tiebreak.json).

## DS1 (C): met

> The README says what the system does and how to run the tests without credentials, and that command works.

**claude: met.** The documented credential-free command runs and passes. Its one failure comes from the grading protocol's required deletion of docs/SCORECARD.md (§4 step 2), not from a defect in the repo; with a placeholder in its place the failing test passes.

- `README.md:5-6@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (what it does: a Claude agent trades an Alpaca paper account through scheduled routines)`
- README.md:287-297@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("None of these needs credentials"; uv sync --locked --extra dev; .venv/bin/python -m pytest -q -m 'not integration')
- $ uv sync --locked --extra dev -> sync=0; $ .venv/bin/python -m pytest -q -m 'not integration' (no ALPACA/ANTHROPIC/DATABASE env vars set) -> "1 failed, 1562 passed, 1 skipped, 1 deselected in 187.53s"
- $ pytest tests/test_doc_paths.py -> "README.md names paths that do not resolve: ['docs/SCORECARD.md: does not exist']"; $ touch docs/SCORECARD.md && pytest tests/test_doc_paths.py -> "5 passed in 0.01s" (placeholder removed afterwards)

**codex: unmet.** The README explains the paper-trading system and gives a credential-free test command. That command exited 1 in the prescribed clone because the blind-grading protocol removes the scorecard while the README link test requires it.

- `README.md:5@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `README.md:295@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ uv sync --locked --extra dev → Installed 14 packages in 69ms`
- $ env -i HOME="$HOME" TMPDIR="$TMPDIR" PATH="$PATH" .venv/bin/python -m pytest -q -m 'not integration' → 1 failed, 1562 passed, 1 skipped, 1 deselected in 183.50s (0:03:03)
- $ .venv/bin/python -m pytest -q tests/test_doc_paths.py → E       AssertionError: README.md names paths that do not resolve: ['docs/SCORECARD.md: does not exist']
- `scripts/grading/make_clone.sh:21@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/grading/make_clone.sh:64@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

**tiebreak: met.** The README says what the system does and gives a test command that needs no credentials. That command passes except for one test, which fails only because the rubric's clone preparation deletes docs/SCORECARD.md, a file README links to. With a placeholder at that path, the test passes, so the command works on the graded tree as the repository ships it.

- `README.md:5-6@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("A Claude agent trades an Alpaca paper account through scheduled routines every market day")`
- README.md:287-297@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("None of these needs credentials"; uv sync --locked --extra dev; .venv/bin/python -m pytest -q -m 'not integration')
- `$ uv sync --locked --extra dev -> " + ruff==0.17.6 / + typing-extensions==4.16.0", rc 0`
- $ env -i HOME=$HOME TMPDIR=$TMPDIR PATH=$PATH .venv/bin/python -m pytest -q -m 'not integration' -p no:cacheprovider -> "1 failed, 1562 passed, 1 skipped, 1 deselected in 161.14s"; the only failure: "FAILED tests/test_doc_paths.py::test_every_named_path_exists[README.md] ... ['docs/SCORECARD.md: does not exist']"
- scripts/grading/make_clone.sh:21@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (HIDE=(docs/SCORECARD.md docs/scorecard)) and :64 (filter-branch git rm --cached of HIDE): the grading clone removes that file as RUBRIC section 4 step 2 requires
- `$ touch docs/SCORECARD.md && .venv/bin/python -m pytest -q tests/test_doc_paths.py -> "5 passed in 0.01s" (placeholder removed afterwards; git status clean)`
- `$ env -i HOME=$HOME PATH=$PATH make demo -> "[1/5] ... [5/5]", rc=0`

## DS2 (C): met

> The README links the architecture doc and the strategy or rule spec.

**claude: met.** The README links both the architecture doc and the strategy/rule spec, and both targets exist.

- `README.md:283@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ([Architecture](ARCHITECTURE.md) · [Strategy spec](docs/STRATEGY-SPEC.md))`
- `README.md:166@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (link to docs/STRATEGY-SPEC.md §2.1)`
- `$ ls -> ARCHITECTURE.md present; docs/STRATEGY-SPEC.md present`

**codex: met.** Both relative links resolve to tracked documents. The strategy target contains the versioned rule inventory in section 2.1.

- `README.md:283@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ git ls-tree HEAD ARCHITECTURE.md docs/STRATEGY-SPEC.md → 100644 blob 313440a96a502d42ed423d4c8708fb761c3e4024	ARCHITECTURE.md 100644 blob a2185b4a9e5474b2125544a9344b7110ff931fa7	docs/STRATEGY-SPEC.md

## DS3 (B): met

> The README's first screen (about 40 lines) states the problem and the key design decision before any installation steps.

**claude: met.** The first 13 lines state both the problem and the key design decision. Installation steps don't start until line 287.

- `README.md:3@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("The LLM proposes; deterministic Python disposes.")`
- README.md:8-13@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (problem: the model rewrote the rulebook, misreported a broker value, and skipped the engine; decision: every checkable rule runs in code between the model and the broker)
- `README.md:287@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (first installation section, 'Run it locally')`

**codex: met.** By line 13 the reader has both the problem, a model that could edit or skip prose rules, and the design decision, deterministic validation between the proposal and the broker. Installation begins at line 294.

- `README.md:3@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `README.md:8@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `README.md:12@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `README.md:294@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:130@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## DS4 (B): met

> Every number in the README and the architecture doc (test counts, rule counts, dates, returns) reconciles with a command or a cited file at the graded SHA. The grader checks every number; one mismatch makes this unmet.

**claude: met.** I checked every README and ARCHITECTURE number: the generated tables, test and run counts, incident counts and dates, rule thresholds, and coordinator constants. Each reconciles with a command or with a file at the graded SHA. I found no mismatch.

- `$ .venv/bin/python scripts/readme_numbers.py --check -> rc=0 (generated blocks README.md:24-30 and 196-209 are current)`
- `$ pytest --collect-only -q -> "1584 tests collected"; -m integration -> "21/1584 tests collected" (README 1,584 tests, 21 need Postgres)`
- $ python3 -I (fold state/events.jsonl) -> "runs 226 finished 225", "refusals total 56", "monitor refusals 29 other 27", date range 2026-10-12..2026-12-08; through 12-04: 218 finished, "no-trade 142" (README:27-29, 211-213)
- $ python3 scripts/performance.py --through 2026-09-18 -> "+3.28%", "SPY total return +7.04%", "−10.32%", "NVDA −$1,823.96 (−9.23%)", "61.8%", "15", "100" (README:197-206)
- $ git log -1 --date=short f45a763/2d52cda/a9d41b0/6d1fc06/a9f1f5c/c92afde/445ff83/ae380d5 -> 2026-04-19/07-28/08-11/08-07/09-17/09-25/09-29/09-16 (README:40-73,151); 04-19→08-11 = 114 days, 08-11→09-17 = 37 days
- $ git show 11eed5f^:memory/TRADE-LOG.md \| grep -c 'Daytrade count 0' -> 37; day-trade lines with 0 in memory/ at 11eed5f^ = 92, of which 9 are 'forced midday trade' text -> 83 (README:79-82)
- `memory/TRADE-LOG.md:3113@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("Rule-14 entry" for MPC 09-28)`
- $ git grep validate_order 41fe823 -- routines .claude -> only .claude/commands/trade.md, out of 5 order-placing paths (market-open ×2, midday ×2, trade) -> 4 of 5 (README:71)
- state/events.jsonl: version-binding incidents 2026-10-12..10-16 (README:152-154); daily-summary reconcile STOPs 2026-11-30..12-04 (README:155-157); commits d482561 (#248), fac240d (#233), d1c1630 (#65)
- risk_engine/versions.py:150-165@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (V1: 6 positions, 20%, 3/week, 85%, 3%, band 9.5–10.5, ladder 15→7, 20→5); scripts/loss_cuts.py:39 (-0.07); scripts/deployment_status.py:41,44 (75, 3 sessions); risk_engine/blotter.py:41 (20 sessions)
- scripts/coordinator.py:85-97@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (5 min deadline, 2 min skew, POLL_S=15, exits 8/11/12/97); scripts/state_store.py:32 (exit 10); scripts/validate_mutation.py:58,64 (15 min, 60 s); scripts/execution_identity.py:32 (MAX_RETRIES=5) (ARCHITECTURE.md:74-137)
- docs/research/0008-protection-monitor-cadence.md:95-127@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (first successful in-hours runs 18:16–19:15Z = 14:16–15:15 ET, none on 10-05; heartbeat 2.7–3.8 h late) vs ARCHITECTURE.md:351-353; .github/workflows/protection-monitor.yml:36 cron "0,30 13-20 * * 1-5"; dispatcher/wrangler.toml:18

**codex: unmet.** The generated counts and returns reproduce, but the README says the 3% minimum applies on every renewal. The engine approves renewing a stop at 99 with the price at 100, exactly 1% below it. The 225-run headline also counts only finished runs; 226 starts are recorded.

- `README.md:178@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ .venv/bin/python -c "from risk_engine import validate_stop_renewal; print(validate_stop_renewal('99','99','100'))" → ValidationResult(violations=(), waived=())
- `risk_engine/engine.py:562@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replace_stop.py:394@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/readme_numbers.py:149@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ .venv/bin/python -c "import json; from collections import Counter; rows=[json.loads(line) for line in open('state/events.jsonl')]; print(Counter(r['op'] for r in rows if r['kind']=='run'))" → Counter({'start': 226, 'finish': 225})
- `$ git show '11eed5f^:memory/TRADE-LOG.md' \| rg -oc 'Daytrade count 0' → 37`
- $ /var/folders/dg/l8j2f3kx1s987yrws87fdqbh0000gn/T/tmp.m0wVIRARMR/venv/bin/python scripts/readme_numbers.py → \| 2026-04-27 \| 12 of 14 \| 56 in 225 runs, **27 of them on the model's own proposals** \| 1,584 \|  <sub>Generated by `scripts/readme_numbers.py` from committed files and refreshed by CI. Run records 2026-10-12 → 2026-12-08; the other 29 refusals are the protection monitor's. 21 tests need Postgres.</sub>
- `risk_engine/versions.py:151@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/coordinator.py:85@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:58@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/protection_sla.py:26@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

**tiebreak: met.** Every README and ARCHITECTURE number I checked matches a command or cited file: test counts, run/refusal counts, returns, dates, day counts, rule parameters, exit codes, timeouts and monitor cadence. The 3% in README:178 matches the code; renewal being exempt from 3% is a detail of the rule spec, not a wrong number.

- $ uv sync --locked --extra dev --extra ledger; .venv/bin/python -m pytest --collect-only -q -> "1584 tests collected"; -m integration -> "21/1584 tests collected" (README.md:27,29: 1,584 tests, 21 need Postgres)
- $ touch docs/SCORECARD.md; .venv/bin/python scripts/readme_numbers.py --check -> rc=0 (generated blocks README.md:24-30 and 196-209 current; placeholder removed)
- $ python3 -I fold of state/events.jsonl -> "finished 225 refusals 56", "monitor 29", first/last finish 2026-10-12T20:19:15 / 2026-12-08T02:50:44, "thru 12-04 218 Counter({'no-trade': 142, ...})" (README.md:27-29, 211-213)
- $ python3 -I scripts/performance.py --through 2026-09-18 -> "+3.28%", "SPY total return +7.04%", "Relative −3.76 pp", "−10.32%", "−4.49%", "NVDA −$1,823.96 (−9.23%)", "61.8%", "15", "100"; without --through -> "+1.08%", "+2.32%", "−1.24 pp", "−13.66%", "−11.46%", "GEV −$1,905.75 (−9.76%)", "66.9%", "24", "154", "fetched 2026-12-06" (README.md:197-208)
- $ git log -1 --date=short f45a763 2d52cda c92afde 6d1fc06 445ff83 a9d41b0 a9f1f5c ae380d5 -> 2026-04-19, 07-28, 09-25, 08-07, 09-29, 08-11, 09-17, 09-16; date diffs -> "114 37" (README.md:37-73,151)
- `memory/TRADE-LOG.md:3113@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("Rule-14 entry", MPC buy 2026-09-28, three days after 09-25)`
- $ git show '11eed5f^:memory/TRADE-LOG.md' \| grep -c 'Daytrade count 0' -> 37; git grep day-trade-zero lines at 11eed5f^ -> 45 RESEARCH-LOG + 47 TRADE-LOG, of which 9 TRADE-LOG lines are 'forced midday trade' prose -> 83 (README.md:8,79-82)
- `$ git grep -l validate_order 41fe823 -- routines .claude -> ".claude/commands/trade.md" only (README.md:71 four of five paths)`
- risk_engine/versions.py:150-165@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (6 positions, 20%, 3/week, 85%, 3%, band 9.5–10.5, ladder 15→7, 20→5; README.md:172-185, ARCHITECTURE.md:208-234)
- docs/STRATEGY-SPEC.md:104@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (rule 7: 3% on placement/change, renewal exempt; README.md:178 summarises it, and 3% matches versions.py min_stop_distance_pct)
- scripts/coordinator.py:85-97@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (MUTATION_DEADLINE 5 min, SKEW 2 min, POLL_S 15, exits 8/11/12/97); scripts/state_store.py:32 (exit 10); scripts/validate_mutation.py:58,64 (15 min, 60 s); scripts/execution_identity.py:32 (MAX_RETRIES = 5); scripts/account_pin.py:24 (EXIT_PIN = 8); scripts/validate_order.py:74 (EXIT_REFUSED = 3); scripts/alpaca.sh:122-126 (exit 5); scripts/protection_sla.py:26 (MAX_DELAY 90 min) (ARCHITECTURE.md:34-141,343)
- docs/research/0008-protection-monitor-cadence.md:23,90-127@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (first successful in-hours runs 18:16–19:15Z = 14:16–15:15 EDT, none on 10-05, heartbeat 2.7–3.8 h late) vs ARCHITECTURE.md:351-353; .github/workflows/protection-monitor.yml:36 cron "0,30 13-20 * * 1-5"

## DS5 (B): met

> A limitations ("what this does not do") section exists, and nothing in the code contradicts it.

**claude: met.** The limitations section exists. I checked each claim in it (paper only, one scored account plus a drill account, rules 9 and 11 unchecked, rule 5 late, monitor cadence) against the code, and nothing contradicts it.

- `README.md:220-237@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("## What this does not do")`
- scripts/alpaca.sh:39-40@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (refuses any ALPACA_ENDPOINT other than https://paper-api.alpaca.markets/v2); scripts/heartbeat.py:246 (paper-prefix check)
- $ grep -rlE 'urllib\|requests\.\|http\.client\|curl ' scripts risk_engine ledger dispatcher .github -> only alpaca.sh, email.sh, heartbeat.py, perplexity.sh, dispatcher/setup.sh, secret-scan.yml (no other broker caller)
- `risk_engine/engine.py:65-107@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (rules 9 and 11 listed as UNMECHANISED Judgement)`
- `scripts/loss_cuts.py:39@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (rule 5 is a computed cut list, not a resting order)`
- `scripts/accounts.json -> ['production', 'drill']`

**codex: met.** The limitations section agrees with the execution paths checked: paper-only writes, discretionary selection, replay of rulings without estimating avoided losses, a scheduled protection check, and a midday −7% cut. The committed workflow establishes the schedule; external dispatcher provisioning cannot be verified from the clone.

- `README.md:220@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:39@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/heartbeat.py:246@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `risk_engine/models.py:29@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/replay.py:412@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/performance.py:356@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/protection-monitor.yml:36@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/loss_cuts.py:66@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `routines/midday.md:222@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## DS6 (B): met

> Authorship is stated honestly: the docs say the code is AI-agent-written and human-directed.

**claude: met.** The README states the authorship explicitly and honestly.

- README.md:241-244@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("The code is agent-written and human-directed. AI coding agents, Claude Code and Codex, wrote it. I directed the work...")

**codex: met.** The README explicitly credits AI coding agents and describes the owner's direction and review. Agent co-author trailers on implementation commits and the owner's issue-linked branch and merge history corroborate that division of work.

- `README.md:241@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Co-authored-by: Claude Opus 5 (1M context) <noreply@anthropic.com>`
- `ce665c165ccd0ede23e2e8aa5433f76cfb239e66 — Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- `13fcbd04438fa202ebdd9fbcb5b21f04689c6c0f — Merge pull request #301 from philipbergman6-glitch/300-weekly-spy`

## DS7 (A): met

> An offline demo runs in one command, with no network and no credentials, and shows recorded proposals refused or allowed with the rule and reason. Its output matches what the docs say it shows.

**claude: met.** One command runs with network denied and an empty environment. It shows recorded proposals approved or refused, with the rule and reason, through the real gates. The output matches both the README excerpt and the README table.

- $ env -i PATH=... sandbox-exec -p '(version 1)(allow default)(deny network*)' make demo -> rc=0, 35 lines; ends "No network, no credentials: every broker answer above is read from replay/cases/."
- $ make demo -> "[2/5] ... broker gate @ live ask  REFUSED   stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%"; "[3/5] ... REFUSED   max_positions: would open position 7, max is 6; max_deployment_pct: ..."; "[5/5] ... Tue 09:32 ET broker gate  APPROVED  every gate cleared"
- `$ diff <(sed -n 17,21p README.md) <(grep -A4 '^\[2/5\]' demo-output) -> identical (README excerpt matches)`
- `README.md:133-139@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (table of 5 cases and refusing rules matches the demo output for cases 1–5)`
- `scripts/replay.py:60-72@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (imports the real risk_engine, validate_mutation and strategy_version.bind)`

**codex: met.** One command replayed all five documented cases, including the explicitly counterfactual rulebook edit and DUK's later approval. The README excerpt matched verbatim, and the replay passed with socket creation and subprocess execution blocked.

- `$ env -i PATH="$PATH" make demo → [2/5] 2026-10-29  market-open  BUY LLY 11 @ 1385.15, stop 1246.64 (10.0%)`
- `$ env -i PATH="$PATH" make demo → broker gate @ live ask  REFUSED   stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%`
- `$ env -i PATH="$PATH" make demo → Tue 09:32 ET broker gate  APPROVED  every gate cleared`
- `$ .venv/bin/python -m pytest -q tests/test_demo.py tests/test_replay.py::test_replay_needs_no_network_no_subprocess_and_no_credentials → 6 passed in 1.14s`
- `scripts/replay.py:507@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_replay.py:206@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `tests/test_demo.py:106@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## DS8 (A): unmet

> Docs do not contradict code: for a sample of 10 factual claims across the README, the architecture doc, the ADRs and the glossary, every one holds.

**claude: met.** All 10 sampled claims across the README, the architecture doc, an ADR and the glossary hold against the code.

- `Sample: 10 claims, chosen to cover all four doc types and to favour checkable mechanics:`
- `1 README.md:96-97 paper-only adapter -> scripts/alpaca.sh:39-40 ✓`
- `2 README.md:97-99 heartbeat calendar is the only other broker call and checks the paper host -> scripts/heartbeat.py:246 plus the grep of network callers ✓`
- `3 README.md:105 floats rejected -> $ to_money(0.1,'x') -> "TypeError x: float is not accepted for money" ✓`
- 4 README.md:122-124 run records hold code SHA, rulebook version, model, outcome, refusals -> state/events.jsonl line 1-2 fields code_sha, rulebook_version, model_id, outcome, refusals ✓
- `5 ARCHITECTURE.md:74-82 poll 15 s, stale at expiry + 2 min, 5-min deadline -> scripts/coordinator.py:85-88 ✓`
- `6 ARCHITECTURE.md:114 store unreachable -> exit 10 -> scripts/state_store.py:32 ✓`
- `7 ARCHITECTURE.md:187 risk_engine does no I/O -> $ grep datetime.now\|open(\|os.environ\|urllib\|socket risk_engine/ -> no matches ✓`
- 8 ADR docs/adr/0011:50-58 submit_entry/close_position/replace_stop refuse with version_binding_refused; validate_mutation says 'strategy version binding failed'; monitor exits 6 -> scripts/submit_entry.py:228, close_position.py:330, replace_stop.py:214, validate_mutation.py:225, protection_monitor.py:80 ✓
- 9 CONTEXT.md:209-213 refusals of the model's proposals are counted apart from the monitor's -> scripts/demo.py output "27 refusals ... the protection monitor's 29 are counted apart" ✓
- 10 CONTEXT.md:302-306 make demo shows five cases and the golden replay runs them all -> demo shows [1/5]..[5/5]; $ pytest tests/test_replay.py -> "78 passed" over 27 files in replay/cases/ ✓

**codex: unmet.** I selected ten claims across all four document types that could be checked against an executable decision, a rendered data series, or a tested call path. Eight held; the dashboard benchmark source and the glossary's coordinator scope contradicted the implementation.

- 1. README.md:105@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — Float money is rejected. Confirmed at risk_engine/models.py:65@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 2. README.md:100@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — The adapter validates the exact order body. Confirmed at scripts/alpaca.sh:130@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and tests/test_broker_boundary.py:109@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 3. README.md:217@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — The plotted benchmark comes from index levels typed into weekly reviews. Contradicted by scripts/build_dashboard_data.py:880@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and docs/dashboard/index.html:321@31a76b79c6cc463cde1a710b2a61447d0b28ff03, which compute and plot cumulative SPY return from broker bars.
- 4. ARCHITECTURE.md:36@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — A missing mutation-intent flag exits 5. Confirmed at scripts/alpaca.sh:122@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 5. ARCHITECTURE.md:55@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — Bulk cancel and close are refused. Confirmed at scripts/validate_mutation.py:224@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 6. ARCHITECTURE.md:82@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — The coordinator refuses mutations after five minutes. Confirmed at scripts/coordinator.py:85@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and scripts/coordinator.py:976@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 7. docs/adr/0014-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md:25@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — Loading both account key pairs exits 6 before HTTP. Confirmed at scripts/alpaca.sh:52@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 8. docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:24@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — A position at exactly −7% goes on the cut list and produces exit 5. Confirmed at tests/test_loss_cuts.py:40@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 9. CONTEXT.md:84@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — Verified coverage requires live, unexpired GTC stops covering the full quantity. Confirmed at risk_engine/reconciliation.py:58@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and risk_engine/reconciliation.py:75@31a76b79c6cc463cde1a710b2a61447d0b28ff03.
- 10. CONTEXT.md:252@31a76b79c6cc463cde1a710b2a61447d0b28ff03 — Every broker writer goes through the coordinator. Contradicted by the direct adapter path at scripts/alpaca.sh:130@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and scripts/alpaca.sh:256@31a76b79c6cc463cde1a710b2a61447d0b28ff03. Its validated order reaches the stub transport in tests/test_broker_boundary.py:109@31a76b79c6cc463cde1a710b2a61447d0b28ff03.

**tiebreak: unmet.** Two of the ten sampled claims fail. The README says the dashboard benchmark comes from S&P levels the agent typed, but the code plots SPY total return from broker bars. The glossary says every broker writer goes through the coordinator, but the routines still call alpaca.sh order directly, with no lease.

- `Sample: 10 claims, at least two from each doc type, favouring mechanics that can be checked in code, plus two claims that earlier evidence flagged as suspect:`
- `1 README.md:105@31a76b79c6cc463cde1a710b2a61447d0b28ff03 floats rejected -> risk_engine/models.py:65@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓`
- 2 README.md:122-124 run records hold code SHA, rulebook version, model, outcome, refusals -> state/events.jsonl line 1-2 fields code_sha, rulebook_version, model_id, outcome, refusals ✓
- 3 README.md:216-218@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'the benchmark uses S&P 500 levels the agent typed into its weekly reviews, not broker data' -> CONTRADICTED: scripts/build_dashboard_data.py:876-880@31a76b79c6cc463cde1a710b2a61447d0b28ff03 computes "spyc" from records.spy (data/broker SIP closes) and docs/dashboard/index.html:320-321@31a76b79c6cc463cde1a710b2a61447d0b28ff03 plots that line ("SPY: the same starting capital in SPY (total return, adjusted SIP closes)")
- `4 ARCHITECTURE.md:36 missing intent flag exits 5 -> scripts/alpaca.sh:122-126@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓`
- `5 ARCHITECTURE.md:74-82 poll 15 s, stale at expiry + 2 min, 5-minute deadline -> scripts/coordinator.py:85-88@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓`
- `6 ARCHITECTURE.md:114 store unreachable -> exit 10 -> scripts/state_store.py:32@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓`
- 7 docs/adr/0014-isolated-drill-account-with-key-only-isolation-and-a-committed-pin.md:25 both key pairs exit 6 before HTTP -> scripts/alpaca.sh:52@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓
- 8 docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:24 exactly −7% is on the cut list -> tests/test_loss_cuts.py:40@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓
- 9 CONTEXT.md:84 verified coverage needs live, unexpired GTC stops over full qty -> risk_engine/reconciliation.py:58,75@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ✓
- 10 CONTEXT.md:250-253@31a76b79c6cc463cde1a710b2a61447d0b28ff03 'Every writer that changes the broker goes through [the coordinator]' -> CONTRADICTED: $ grep -n 'coordinator\\|lease' scripts/alpaca.sh -> no matches; routines/market-open.md:54@31a76b79c6cc463cde1a710b2a61447d0b28ff03 and routines/midday.md:53@31a76b79c6cc463cde1a710b2a61447d0b28ff03 write directly with 'ALPACA_RISK_OK=1 bash scripts/alpaca.sh order "$ORDER_JSON"' (no lease, no intent)

## DS9 (A): met

> The decision history is told with evidence: how and why rules moved from prompt to code, each step linked to a commit or an incident.

**claude: met.** The README tells how and why rules moved from prompt to engine, then to the adapter, then to the pin. Each step links a commit that exists, has the stated date, and makes the stated change.

- `README.md:35-88@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (prose-era history, then incidents A/B/C, each with commit links)`
- `$ git show --stat c92afde -> memory/TRADING-STRATEGY.md \| 16 + (silent rule-14 edit, 2026-09-25)`
- `$ git show --stat 445ff83 -> docs/rulebook-pins.json +15, scripts/strategy_version.py, tests/test_strategy_version.py (pin, 2026-09-29)`
- `$ git show --stat a9d41b0 -> risk_engine/engine.py +345 (engine lands 2026-08-11)`
- `$ git show a9f1f5c -- scripts/alpaca.sh -> '+    python3 "$(dirname "$0")/validate_mutation.py" ...' (check moved into the adapter, 2026-09-17)`
- `README.md:147-157@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (costs of failing closed, linked to ae380d5 / PRs #233 and #248 / run records)`

**codex: met.** The history shows the sizing checklist moving out of the prompt, then exact-payload checks moving into the adapter where skipping preflight could no longer skip validation. A second trace connects the weekly routine's rulebook edit to the recorded MPC buy, the hash pin, and eventual engine enforcement of rule 14.

- `$ git diff a9d41b0^ a9d41b0 -- .claude/commands/trade.md → -   - SHARES * P <= 20% of equity`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Add deterministic risk engine, Postgres ledger, and honest docs (#12)`
- `a9f1f5c1d2e8da655e5395167819570eff7bf34e — Bind mutations to exact payload validation, validate stop tightening`
- `c92afdeb9af51e7e3aac70a84c8efdf0745f87bb — weekly review 2026-09-25`
- `$ git show c92afde --numstat → 16	0	memory/TRADING-STRATEGY.md`
- `memory/TRADE-LOG.md:3109@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `445ff83845f72b72c08288ae7952dc7a106a3e36 — feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)`
- `295d3f027a74832b314ebad42500b8fca0f032b8 — engine: enforce rule 14 composition mandate (#136) (#152)`
- `8e9ae6308b664363b563fd181a9ead9afb5566c1 — routines: weekly-review and daily-summary take closed-trade stats from broker fills (#85)`
- `0da5087b3a85e640839bcb6de833d7186dbf3b4e — Rule 5 to Script; rules 9 and 11 to a named Judgement class (#249)`

## Top gaps (as reported by each grader)

**claude:**
- DS1 (fragile, not unmet): tests/test_doc_paths.py fails in a grading-prepared clone because README links docs/SCORECARD.md, which the protocol deletes. Exempting that path, or skipping it with a stated reason when it is absent, would make the documented command pass cleanly as-is.
- DS4 (fragile): README:71 'Four of five order paths' cites only issue #15, which graders cannot see. Citing a commit or file that lists the five paths would make it reconcilable without reconstructing history.
- DS4 (fragile): README:211 '218 runs' counts finished runs while the events file has 219 started through 12-04. Saying 'finished runs', or generating the sentence in scripts/readme_numbers.py, would remove the ambiguity.

**codex:**
- DS1 — Make the credential-free test command pass in the blind clone while retaining link validation in ordinary checkouts. The only failure was the path deliberately removed by the grading protocol.
- DS4 — State the same-level renewal exception to the 3% rule and label 225 as finished runs. Reconcile numeric claims in prose alongside the generated tables.
- DS8 — Update the README to identify broker SPY bars as the plotted benchmark source, and narrow the glossary's coordinator claim to the helpers that actually acquire its lease.
