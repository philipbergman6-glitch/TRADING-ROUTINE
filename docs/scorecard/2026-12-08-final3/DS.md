# DS: Docs and story

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

**Merged grade: B-**  (grade computed from criteria: Claude B-, Codex B-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| DS1 | C | met | met | — | **met** |
| DS2 | C | met | met | — | **met** |
| DS3 | B | met | met | — | **met** |
| DS4 | B | unmet | unmet | — | **unmet** |
| DS5 | B | met | met | — | **met** |
| DS6 | B | met | met | — | **met** |
| DS7 | A | met | met | — | **met** |
| DS8 | A | met | unmet | unmet | **unmet** |
| DS9 | A | met | met | — | **met** |

Raw grader output: [claude](DS-claude.json), [codex](DS-codex.json), [tiebreak](DS-tiebreak.json).

## DS1 (C): met

> The README says what the system does and how to run the tests without credentials, and that command works.

**claude: met.** The README explains what the system does and gives a no-credential test command. That command passes in a clean environment with no credentials. The one skip is the ledger module (psycopg not installed), which the README says needs Postgres.

- `README.md:3-12@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:292-302@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ uv sync --locked --extra dev && .venv/bin/python -m pytest -q -m 'not integration' -> '1949 passed, 1 skipped, 1 deselected in 155.66s (0:02:35)'`

**codex: met.** The README describes the scheduled paper-trading system and gives a working credential-free test command. The prepared clone resolves the requested SHA through a Git replacement ref, and its checked-out tree matches.

- `README.md:5@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:299@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ uv sync --locked --extra dev → Installed 14 packages in 30ms`
- $ env -i PATH="$PATH" HOME="$HOME" TMPDIR="$TMPDIR" .venv/bin/python -m pytest -q -m 'not integration' → 1949 passed, 1 skipped, 1 deselected in 148.35s (0:02:28)
- $ git rev-parse 'HEAD^{tree}' '38209e98c871b68d3ff4ba4ac87500264166fd7e^{tree}' → dc82300dca48c5bd91fe70b3b4b51ac7b8743881 dc82300dca48c5bd91fe70b3b4b51ac7b8743881

## DS2 (C): met

> The README links the architecture doc and the strategy or rule spec.

**claude: met.** The README links ARCHITECTURE.md and docs/STRATEGY-SPEC.md, including §2.1. Both files exist at this SHA.

- `README.md:288-290@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:168-169@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**codex: met.** Both relative links resolve to committed documents at the graded SHA.

- `README.md:288@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ git ls-tree 38209e98c871b68d3ff4ba4ac87500264166fd7e ARCHITECTURE.md docs/STRATEGY-SPEC.md → 100644 blob a0b86fc9e41205fef0a8aec898065c512445989e	ARCHITECTURE.md 100644 blob a2185b4a9e5474b2125544a9344b7110ff931fa7	docs/STRATEGY-SPEC.md

## DS3 (B): met

> The README's first screen (about 40 lines) states the problem and the key design decision before any installation steps.

**claude: met.** Lines 1-12 state the problem (prose rules failed with an LLM trader) and the design decision ("The LLM proposes; deterministic Python disposes"; checks run in code between the model and the broker). Installation steps do not start until line 292.

- `README.md:1-12@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:292@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**codex: met.** By line 13 the reader knows the model could rewrite or skip prose rules and that deterministic checks now sit between its proposal and the broker. Installation begins near line 299.

- `README.md:3@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:8@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:12@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `README.md:292@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:130@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## DS4 (B): unmet

> Every number in the README and the architecture doc (test counts, rule counts, dates, returns) reconciles with a command or a cited file at the graded SHA. The grader checks every number; one mismatch makes this unmet.

**claude: unmet.** Every other number I checked reconciles: returns, refusal and run counts, the 83 day-trade reports, commit dates, the 114- and 37-day spans, thresholds and coordinator timings. The README's test count of 1,970 and the 21 that need Postgres were not reconciled: the check exits 2 without the ledger extra installed. An unreconciled number leaves this criterion unmet.

- $ python3 scripts/performance.py --through 2026-09-18 -> +3.28% / SPY +7.04% / MDD -10.32% / -4.49% / NVDA -$1,823.96 (-9.23%) / 61.8% / 15 / 100 (all match README.md:200-209)
- `$ python3 scripts/performance.py -> +1.08% / +2.32% / -13.66% / -11.46% / GEV -$1,905.75 (-9.76%) / 66.9% / 24 / 154 (match)`
- `$ python3 (parse state/events.jsonl finish records) -> total 225 refusals 56; thru 12-04 218 no-trade 142 (match README.md:27-29,214-216)`
- `$ gh run view 48014351868 -> createdAt 2026-12-08T07:52:09Z (matches ARCHITECTURE.md:358)`
- `$ python3 scripts/readme_numbers.py --check -> exit=2 'a test module was skipped at collection ... 1949/1950 tests collected (1 deselected)'`

**codex: unmet.** The generated counts and returns reconcile, as do the 218 finished runs and 142 no-trade outcomes through December 4. The architecture guide says a failed outcome write after broker action yields exit 12, but the coordinator preserves exits 7 and 8 in that same failure path.

- `ARCHITECTURE.md:120@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/coordinator.py:96@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/coordinator.py:1081@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/replace_stop.py:85@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ "${TMPDIR:-/tmp}/ds-readme-BDFaED/bin/python" scripts/readme_numbers.py --check && echo 'README generated counts and returns match' → README generated counts and returns match
- $ jq -s '[.[] \| select(.op=="finish" and .at[:10] <= "2026-12-04")] \| [length, (map(select(.outcome=="no-trade")) \| length)] \| @csv' -r state/events.jsonl → 218,142
- `$ git show '11eed5f^:memory/TRADE-LOG.md' \| rg -cF 'Daytrade count 0' → 37`
- `risk_engine/versions.py:151@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## DS5 (B): met

> A limitations ("what this does not do") section exists, and nothing in the code contradicts it.

**claude: met.** The limitations section exists, and the code is consistent with each item: paper only, the 30-minute cron with the dispatcher unprovisioned, and rule 5 as a computed midday list.

- `README.md:224-241@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:39-40@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/heartbeat.py:295@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/protection-monitor.yml:13-14,36@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/loss_cuts.py:39@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**codex: met.** The limitations section matches the paper-only write guard, the engine’s lack of a thesis-quality test, the scheduled protection checks and the loss-cut script that reports positions for midday action. The performance calculation uses observed equity and benchmark prices.

- `README.md:224@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:39@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/accounts.json:2@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/models.py:389@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/engine.py:169@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/protection-monitor.yml:36@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/loss_cuts.py:66@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/loss_cuts.py:109@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/performance.py:305@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## DS6 (B): met

> Authorship is stated honestly: the docs say the code is AI-agent-written and human-directed.

**claude: met.** The README says the code is agent-written and human-directed.

- `README.md:245-249@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ git log --format=%B \| grep -ciE 'co-authored-by: (claude\|codex)' -> 396`

**codex: met.** The README explicitly credits AI agents with writing code and the human maintainer with direction and review. Agent co-authorship on engine changes and the maintainer’s merge history corroborate that account.

- `README.md:245@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Co-authored-by: Claude Opus 5 (1M context) <noreply@anthropic.com>`
- `03f35c760d251a76e4d9498eb9dcf598d27a2584 — Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- $ git show -s --format='%an \| %s' 38209e98c871b68d3ff4ba4ac87500264166fd7e → philipbergman6-glitch \| Merge pull request #311 from philipbergman6-glitch/306-re-sign

## DS7 (A): met

> An offline demo runs in one command, with no network and no credentials, and shows recorded proposals refused or allowed with the rule and reason. Its output matches what the docs say it shows.

**claude: met.** One offline command runs with no credentials and shows five recorded proposals, each refused or approved with the rule and reason. The output matches README.md:15-21 and 136-142.

- `Makefile:10-12@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ env -i PATH=/usr/bin:/bin HOME=/tmp make demo -> exit=0`
- `$ make demo -> '[2/5] ... broker gate @ live ask REFUSED stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72% ... ✓ same rule as recorded'`

**codex: met.** One command replayed all five cases, including the explicitly labeled counterfactual. The LLY output matched the README verbatim, and replay passed with sockets and subprocesses disabled.

- $ env -i PATH="$PATH" LC_ALL=en_US.UTF-8 make demo → [2/5] 2026-10-29  market-open  BUY LLY 11 @ 1385.15, stop 1246.64 (10.0%)       model wrote: "gapped to ~$1,385 (+7.3% vs $1,290.67 close; pre-market plan $1,312)"       engine @ plan price     APPROVED  every engine rule cleared       broker gate @ live ask  REFUSED   stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%
- $ env -i PATH="$PATH" .venv/bin/python -m pytest -q tests/test_demo.py::test_the_readme_excerpt_is_verbatim_demo_output tests/test_replay.py::test_replay_needs_no_network_no_subprocess_and_no_credentials → 2 passed in 0.07s
- `scripts/replay.py:488@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/replay.py:507@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## DS8 (A): unmet

> Docs do not contradict code: for a sample of 10 factual claims across the README, the architecture doc, the ADRs and the glossary, every one holds.

**claude: met.** Sample of 10 concrete claims across the README, ARCHITECTURE, CONTEXT.md and ADRs 0011/0017. All 10 hold.

- `scripts/alpaca.sh:39@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:231@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/protection-monitor.yml:36@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/rulebook-pins.json:3@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/account_pin.py:24@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:65@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/blotter.py:41@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:49-54@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `risk_engine/models.py:69-70@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/coordinator.py:85-88@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**codex: unmet.** I selected ten operator-facing claims about order validation, failure handling and protection across all four document types. Nine held; a refused entry on an empty book returns exit 3 with no resting stop.

- `1. README — paper-only trading endpoint: scripts/alpaca.sh:39@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `2. README — validation of the exact order body: tests/test_broker_boundary.py:120@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `3. README — rejection of floating-point money: risk_engine/models.py:69@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `4. Architecture — bulk close and cancel refused: scripts/validate_mutation.py:231@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `5. Architecture — account-pin mismatch blocks a write: tests/test_account_profiles.py:173@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- 6. Architecture — exit 3 means a verified stop rests: ARCHITECTURE.md:167@38209e98c871b68d3ff4ba4ac87500264166fd7e. The fixture starts with empty positions and orders at tests/test_submit_entry.py:34@38209e98c871b68d3ff4ba4ac87500264166fd7e and asserts the ordinary refusal at tests/test_submit_entry.py:256@38209e98c871b68d3ff4ba4ac87500264166fd7e. The implementation returns that code at scripts/submit_entry.py:220@38209e98c871b68d3ff4ba4ac87500264166fd7e.
- `7. ADR 0016 — market-open requires an open broker session: tests/test_session_clock.py:66@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `8. ADR 0017 — negative cash is rejected: tests/test_risk_engine_consistency.py:219@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- 9. Glossary — verified coverage requires live, unexpired GTC stops covering the held quantity: risk_engine/reconciliation.py:58@38209e98c871b68d3ff4ba4ac87500264166fd7e and risk_engine/reconciliation.py:75@38209e98c871b68d3ff4ba4ac87500264166fd7e
- `10. Glossary — broad ETFs are the union of the maintained sector and index lists: risk_engine/versions.py:75@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**tiebreak: unmet.** Nine of the ten sampled claims hold, but ARCHITECTURE.md:167 does not. It says exit 3 means a verified stop rests, yet submit_entry.py returns exit 3 for a refused entry on a symbol that is not held, where no stop exists, and a passing test confirms it. The criterion needs every claim to hold, so it is unmet.

- $ git rev-parse 38209e98c871b68d3ff4ba4ac87500264166fd7e^{tree} HEAD^{tree} -> dc82300dca48c5bd91fe70b3b4b51ac7b8743881 (both), so the working tree is the graded tree
- `Sample: I used evidence list 2's ten claims because they cover the README, ARCHITECTURE.md, ADRs 0016/0017 and the CONTEXT.md glossary, and checked each one`
- `1 holds: scripts/alpaca.sh:39@38209e98c871b68d3ff4ba4ac87500264166fd7e refuses any API other than https://paper-api.alpaca.markets/v2 with exit 4`
- `3 holds: risk_engine/models.py:69-70@38209e98c871b68d3ff4ba4ac87500264166fd7e raises TypeError when it gets a float`
- 4 holds: scripts/validate_mutation.py:231@38209e98c871b68d3ff4ba4ac87500264166fd7e require(command in ("order","close","cancel"), "bulk mutations are disabled")
- `9 holds: risk_engine/reconciliation.py:58@38209e98c871b68d3ff4ba4ac87500264166fd7e and :75 count only status new, GTC, unexpired stops and flag covered != qty`
- `10 holds: risk_engine/versions.py:75@38209e98c871b68d3ff4ba4ac87500264166fd7e BROAD_ETFS = SECTOR_ETFS \| INDEX_TRACKERS`
- 2, 5, 7 and 8 hold: $ uv run --offline pytest -q tests/test_submit_entry.py::test_gate_refusal_is_exit_3_with_nothing_submitted_to_the_broker tests/test_broker_boundary.py tests/test_account_profiles.py tests/test_session_clock.py tests/test_risk_engine_consistency.py -> 294 passed in 39.58s
- `6 fails: ARCHITECTURE.md:167@38209e98c871b68d3ff4ba4ac87500264166fd7e says "Exit 3 therefore means a verified stop rests and nothing changed"`
- `scripts/coordinator.py:339-340@38209e98c871b68d3ff4ba4ac87500264166fd7e live_coverage returns (None, None) when the symbol is not held`
- `scripts/submit_entry.py:207-220@38209e98c871b68d3ff4ba4ac87500264166fd7e when coverage is None, refusal() returns Outcome(EXIT_REFUSED, ...), which is exit 3`
- tests/test_submit_entry.py:34@38209e98c871b68d3ff4ba4ac87500264166fd7e fixture sets positions and orders to []; tests/test_submit_entry.py:254-256@38209e98c871b68d3ff4ba4ac87500264166fd7e asserts code == EXIT_REFUSED. The test passed in the run above.

## DS9 (A): met

> The decision history is told with evidence: how and why rules moved from prompt to code, each step linked to a commit or an incident.

**claude: met.** Three incidents, each with commits that verify, tell how and why rules moved from prose to code.

- `README.md:35-90@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ git show c92afde -- memory/TRADING-STRATEGY.md -> '+14. Composition mandate — the next new position is a single name.'`
- `$ git show a9f1f5c -- scripts/alpaca.sh -> '+    python3 "$(dirname "$0")/validate_mutation.py" "$cmd" "${1:-}" >&2'`
- `$ git grep -l validate_order a9d41b0 -- routines .claude -> only .claude/commands/trade.md`

**codex: met.** The linked history shows why the initial engine was insufficient, when validation moved into the broker adapter, and how a routine-authored rule change led to version pinning and executable enforcement. The change to fill-derived statistics is also traceable to its implementation commit.

- `f45a7633612bd670b4137bff7f36138595767f4a — initial scaffold per setup guide`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Add deterministic risk engine, Postgres ledger, and honest docs (#12)`
- `$ git grep -l validate_order a9d41b0 -- routines .claude → a9d41b0:.claude/commands/trade.md`
- `$ git show 'a9f1f5c:scripts/alpaca.sh' \| rg -n validate_mutation → 82:    python3 "$(dirname "$0")/validate_mutation.py" "$cmd" "${1:-}" >&2`
- `c92afdeb9af51e7e3aac70a84c8efdf0745f87bb — weekly review 2026-09-25`
- `memory/TRADE-LOG.md:3113@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `445ff83845f72b72c08288ae7952dc7a106a3e36 — feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)`
- `295d3f027a74832b314ebad42500b8fca0f032b8 — engine: enforce rule 14 composition mandate (#136) (#152)`
- `8e9ae6308b664363b563fd181a9ead9afb5566c1 — routines: weekly-review and daily-summary take closed-trade stats from broker fills (#85)`

## Top gaps (as reported by each grader)

**claude:**
- DS4: reconcile the README's 1,970-test and 21-Postgres counts. `uv sync --locked --extra dev --extra ledger` followed by `python3 scripts/readme_numbers.py --check` must exit 0. This is the only unmet criterion; with it met the grade is A.

**codex:**
- DS4 — Correct the failed-write exit-code description in ARCHITECTURE.md. Exit 12 is the usual outcome, while restoration and unprotected-position outcomes retain exits 7 and 8.
- DS8 — Correct the guide’s interpretation of exit 3. A refused entry can leave the account flat, so the exit code alone cannot establish that a protective stop exists.
