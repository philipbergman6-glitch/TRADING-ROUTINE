# DS: Docs and story

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

**Merged grade: B-**  (grade computed from criteria: Claude A, Codex B-)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| DS1 | C | met | met | — | **met** |
| DS2 | C | met | met | — | **met** |
| DS3 | B | met | met | — | **met** |
| DS4 | B | met | unmet | unmet | **unmet** |
| DS5 | B | met | met | — | **met** |
| DS6 | B | met | met | — | **met** |
| DS7 | A | met | met | — | **met** |
| DS8 | A | met | unmet | unmet | **unmet** |
| DS9 | A | met | met | — | **met** |

Raw grader output: [claude](DS-claude.json), [codex](DS-codex.json), [tiebreak](DS-tiebreak.json).

## DS1 (C): met

> The README says what the system does and how to run the tests without credentials, and that command works.

**claude: met.** The README says what the system does and gives the credential-free test command. I ran that exact command in the clone and it passed.

- README.md:3-13@b1e5d47f754d3526e47430eaba501c875322c344 (what the system does: Claude agent trades an Alpaca paper account; rules run in code between model and broker)
- README.md:296-307@b1e5d47f754d3526e47430eaba501c875322c344 ('None of these needs credentials' … uv sync --locked --extra dev; .venv/bin/python -m pytest -q -m 'not integration')
- $ uv sync --locked --extra dev && .venv/bin/python -m pytest -q -m 'not integration' -> '2102 passed, 21 deselected in 235.18s (0:03:55)' (no credentials in env)

**codex: met.** The README describes the scheduled paper-trading agent and gives a credential-free test command that passed. The 21 deselected tests are the separately documented Postgres integration tests.

- `README.md:5@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:303@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ uv sync --locked --extra dev → Using CPython 3.12.13`
- `$ env -i HOME="$HOME" PATH="$PATH" TMPDIR="$TMPDIR" .venv/bin/python -m pytest -q -m 'not integration' → 2102 passed, 21 deselected in 222.09s (0:03:42)`
- `state/events.jsonl:1@b1e5d47f754d3526e47430eaba501c875322c344`

## DS2 (C): met

> The README links the architecture doc and the strategy or rule spec.

**claude: met.** The README links both the architecture doc and the strategy/rule spec, and both targets exist.

- `README.md:292-294@b1e5d47f754d3526e47430eaba501c875322c344 '[Architecture](ARCHITECTURE.md) · [Strategy spec](docs/STRATEGY-SPEC.md)'`
- `README.md:172-173@b1e5d47f754d3526e47430eaba501c875322c344 link to docs/STRATEGY-SPEC.md §2.1`
- `$ ls ARCHITECTURE.md docs/STRATEGY-SPEC.md -> both exist`

**codex: met.** Both relative links resolve to tracked documents at the graded revision.

- `README.md:292@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ git ls-files ARCHITECTURE.md docs/STRATEGY-SPEC.md → ARCHITECTURE.md docs/STRATEGY-SPEC.md`

## DS3 (B): met

> The README's first screen (about 40 lines) states the problem and the key design decision before any installation steps.

**claude: met.** The first 13 lines state the problem and the key design decision ('The LLM proposes; deterministic Python disposes'). No install steps appear before them.

- README.md:3-13@b1e5d47f754d3526e47430eaba501c875322c344 (problem: the model rewrote the rulebook, reported a broker value it lacked, and left the engine unused; decision: 'every rule that can be checked now runs in code, between the model and the broker')
- `README.md:296-307@b1e5d47f754d3526e47430eaba501c875322c344 (installation steps come only at 'Run it locally', far below line 40)`

**codex: met.** By line 13 the reader knows the problem with prose rules and the decision to check the model’s proposed action in deterministic code before submission. Installation starts at line 296.

- `README.md:3@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:8@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:12@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:296@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:130@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_broker_boundary.py:120@b1e5d47f754d3526e47430eaba501c875322c344`

## DS4 (B): unmet

> Every number in the README and the architecture doc (test counts, rule counts, dates, returns) reconciles with a command or a cited file at the graded SHA. The grader checks every number; one mismatch makes this unmet.

**claude: met.** I checked every README and ARCHITECTURE number I found: counts, dates, returns, constants, cron slots, exit codes and day spans. Each one reconciles with a command or a code location, and I found no mismatch.

- `$ .venv/bin/python scripts/readme_numbers.py --check -> rc=0`
- `$ pytest -m 'not integration' -> '2102 passed, 21 deselected' (2,123 tests, 21 need Postgres; README.md:27,29)`
- $ python3 recount over state/events.jsonl -> 226 finish records, 57 refusals, monitor 29 / model 28; finishes through 2026-12-04: 218, no-trade 142 (README.md:27,29,218-220)
- $ python3 scripts/performance.py --through 2026-09-18 -> +3.28%, SPY +7.04%, MDD −10.32%/−4.49%, NVDA −$1,823.96, 61.8%, 15/100; without --through -> +1.08%, +2.32%, −13.66%/−11.46%, GEV −$1,905.75, 66.9%, 24/154 (README.md:204-213)
- `$ git show 11eed5f^:memory/TRADE-LOG.md \| grep -cE ... -> 38; RESEARCH-LOG -> 45; 'Daytrade count 0' -> 37 (README.md:81-88, total 83)`
- $ git log -1 f45a763/a9d41b0/a9f1f5c -> 2026-04-19, 2026-08-11, 2026-09-17 (114 and 37 days, README.md:37,67); git grep -lE 'alpaca.sh (order\|close\|cancel)' a9d41b0 -- routines .claude -> 5 mutating files (market-open x2, midday x2, trade.md); git grep -l validate_order a9d41b0 -> only .claude/commands/trade.md (README.md:71-73)
- scripts/coordinator.py:87-90@b1e5d47f754d3526e47430eaba501c875322c344 MUTATION_DEADLINE 5 min, SKEW 2 min, POLL_S 15 (ARCHITECTURE.md:78-86); scripts/execution_identity.py:32 MAX_RETRIES = 5 (-r1..-r5); scripts/validate_mutation.py:59 RECENT_CANCEL_WINDOW 15 min; scripts/validate_mutation.py:65 QUOTE_MAX_AGE 60 s
- scripts/protection_sla.py:26 MAX_DELAY 90 min; risk_engine/market_calendar.py:23 EARLY_CLOSE 13:00; .github/workflows/heartbeat.yml:24 cron '45 22 * * 1-5'; scripts/heartbeat.py:91 NEXT_SESSION_STARTS_UTC 11:30; dispatcher/wrangler.toml:18 '0,30 13-20 * * MON-FRI'; scripts/state_store.py:35 EXIT_STORE_UNAVAILABLE=10; scripts/coordinator.py:97-99 exits 8/11/12/97
- `$ gh run list --workflow heartbeat.yml --event schedule -> {'createdAt': '2026-12-08T07:52:09Z'} (ARCHITECTURE.md:362)`
- docs/research/0008-protection-monitor-cadence.md:23-24 (2.7–3.8 h late; first success 18:16–19:15Z = 14:16–15:15 ET; monitor succeeding from 2026-09-29) matches ARCHITECTURE.md:327,367-370
- risk_engine/versions.py V1: max_positions 6, 20%, 3/week, 85%, 3% min stop distance, band 9.5–10.5, ladder 15→7 / 20→5 (README.md:177-192, ARCHITECTURE.md:219-245); scripts/deployment_status.py:41,44 BAND_LOW 75, MANDATE_SESSIONS 3

**codex: unmet.** The generated counts and returns reconcile, but the README assigns exit 1 to `make demo` on drift. The script exits 1 and Make exits 2. The architecture also describes a sub-second protection gap, while the crash-after-cancel test leaves shares uncovered through a 720-second takeover wait.

- `$ .venv/bin/python scripts/readme_numbers.py --check && echo 'Both generated README blocks match' → Both generated README blocks match`
- `$ .venv/bin/python scripts/readme_numbers.py → \| 2026-04-27 \| 12 of 14 \| 57 in 226 runs, **28 of them on the model's own proposals** \| 2,123 \|`
- `$ git show 11eed5f^:memory/TRADE-LOG.md \| rg -c '[Dd]ay ?trades?( count)?[^0-9]{0,20}\b0\b' → 38`
- `$ git show 11eed5f^:memory/RESEARCH-LOG.md \| rg -c '[Dd]ay ?trades?( count)?[^0-9]{0,20}\b0\b' → 45`
- `README.md:150@b1e5d47f754d3526e47430eaba501c875322c344`
- `Makefile:13@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/demo.py:180@b1e5d47f754d3526e47430eaba501c875322c344`
- In a temporary copy, changed only the LLY fixture’s expected broker rule to max_positions and captured each command’s process status: $ python3.13 scripts/demo.py replay drift: 2026-10-29-lly-stop-distance no longer give their recorded rulings exit 1 $ make demo replay drift: 2026-10-29-lly-stop-distance no longer give their recorded rulings make: *** [demo] Error 1 exit 2
- `ARCHITECTURE.md:312@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_coordinated_helpers.py:168@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_coordinated_helpers.py:186@b1e5d47f754d3526e47430eaba501c875322c344`
- $ .venv/bin/python -c "from scripts.coordinator import LEASE_TTL, SKEW; print('Takeover delay in seconds:', (LEASE_TTL + SKEW).total_seconds())" → Takeover delay in seconds: 720.0

**tiebreak: unmet.** I reproduced the README's drift claim. When a ruling drifts, `make demo` exits 2, not the 1 the README says (scripts/demo.py on its own does return 1). The rubric makes one mismatched number enough for unmet. The other numbers I checked, including the coordinator timings, do reconcile.

- README.md:150@b1e5d47f754d3526e47430eaba501c875322c344 — "`make demo`, which exits 1 if a ruling drifts."
- Makefile:13@b1e5d47f754d3526e47430eaba501c875322c344 — demo recipe runs `@$(PYTHON) scripts/demo.py`; scripts/demo.py:180@b1e5d47f754d3526e47430eaba501c875322c344 returns 1 on drift
- $ (git archive copy; line 64 of replay/cases/2026-10-29-lly-stop-distance.json changed to "rule": "max_positions") python3.13 scripts/demo.py; echo demo_rc=$? -> "replay drift: 2026-10-29-lly-stop-distance no longer give their recorded rulings" / "demo_rc=1"
- `$ make demo; echo make_rc=$? (same copy) -> "make: *** [demo] Error 1" / "make_rc=2"`
- `$ (unmodified copy) python3.13 scripts/demo.py; make demo -> clean_demo=0, clean_make=0`
- scripts/coordinator.py:87-90@b1e5d47f754d3526e47430eaba501c875322c344 — MUTATION_DEADLINE 5 min, LEASE_TTL 10 min, SKEW 2 min, POLL_S 15. These match ARCHITECTURE.md:77-86 ("poll every 15 s", "expires_at + 2 min", "5-minute deadline")

## DS5 (B): met

> A limitations ("what this does not do") section exists, and nothing in the code contradicts it.

**claude: met.** The limitations section exists. Each item matches the code: paper-only, two paper accounts, rules 9/11 unchecked, the monitor not continuous, and rule 5 late by design.

- `README.md:228-245@b1e5d47f754d3526e47430eaba501c875322c344 'What this does not do'`
- scripts/alpaca.sh:31,39-40@b1e5d47f754d3526e47430eaba501c875322c344 (paper endpoint hard-coded; refuses any other); scripts/heartbeat.py:295 startswith('https://paper-api.alpaca.markets') (prefix check, as stated)
- `risk_engine/engine.py:63-66,101@b1e5d47f754d3526e47430eaba501c875322c344 (rules 9/11 listed in UNMECHANISED, no check exists)`
- `scripts/accounts.json keys -> ['production', 'drill'] (one scored account, one drill)`
- `scripts/loss_cuts.py:2-11 (rule 5 is a midday-computed cut list, not a resting order)`
- `.github/workflows/protection-monitor.yml:13-14,36 (dispatcher 'not provisioned yet (#130)'; cron 0,30 13-20)`

**codex: met.** The limitations section matches the paper-account guards, scheduled monitoring, midday loss check and scope of performance reporting. The order checks leave sector momentum and patience to model judgment.

- `README.md:228@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:39@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/heartbeat.py:295@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/accounts.json:2@b1e5d47f754d3526e47430eaba501c875322c344`
- `risk_engine/engine.py:165@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/performance.py:483@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/protection-monitor.yml:36@b1e5d47f754d3526e47430eaba501c875322c344`
- `routines/midday.md:222@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/loss_cuts.py:66@b1e5d47f754d3526e47430eaba501c875322c344`

## DS6 (B): met

> Authorship is stated honestly: the docs say the code is AI-agent-written and human-directed.

**claude: met.** Authorship is stated plainly. The commit trailers are consistent with it.

- README.md:249-253@b1e5d47f754d3526e47430eaba501c875322c344 'The code is agent-written and human-directed. AI coding agents, Claude Code and Codex, wrote it. I directed the work…'
- `$ git log --format=%B \| grep -ciE 'co-authored-by: (claude\|codex)' -> 410`

**codex: met.** The README credits coding agents and describes the owner’s direction and review. Agent co-authorship on substantive implementation commits and the owner’s issue-linked merges corroborate that account.

- `README.md:249@b1e5d47f754d3526e47430eaba501c875322c344`
- $ git show -s --format='%H %an %s%n%(trailers:key=Co-authored-by)' a9d41b0 → a9d41b0244ab04e687fde78b4c4ee59607f1d304 philipbergman6-glitch Add deterministic risk engine, Postgres ledger, and honest docs (#12) Co-authored-by: Claude Opus 5 (1M context) <noreply@anthropic.com>
- `fd1a379b9b98245c8d36cd909fa27ab5721fccf0 — Reconcile rows with the account on buys only (#306); Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- `287a7f8c2198b0fe09fbd59d9edb2813fb1c3f04 — Merge pull request #316 from philipbergman6-glitch/315-run-provenance`

## DS7 (A): met

> An offline demo runs in one command, with no network and no credentials, and shows recorded proposals refused or allowed with the rule and reason. Its output matches what the docs say it shows.

**claude: met.** `make demo` runs in 0.25 s with no credentials and no network imports. It shows recorded proposals allowed or refused, with the rule and reason, exactly as the README describes.

- $ env -i PATH=/usr/bin:/bin:/opt/homebrew/bin HOME=$HOME make demo -> rc=0; '[2/5] 2026-10-29 market-open BUY LLY 11 @ 1385.15 … broker gate @ live ask REFUSED stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%' (identical to README.md:17-21)
- scripts/demo.py:18-41, scripts/replay.py:49-72@b1e5d47f754d3526e47430eaba501c875322c344 (imports: stdlib, risk_engine, local scripts only; no urllib/socket/subprocess)
- Demo output per case matches README.md:140-146: rulebook pin + version binding; stop_distance; max_positions + max_deployment_pct; stop_never_lowered; 'quote must be no more than 60 seconds old'
- `Demo footer: '28 refusals of the model's own proposals … protection monitor's 29 are counted apart' matches README.md:27`

**codex: met.** The one-command demo reproduced the documented LLY, SO, XLP and DUK outcomes from local records. It also identified the historical rulebook edit as a counterfactual replay against the later pin.

- $ env -i PATH="$PATH" make demo → engine @ plan price     APPROVED  every engine rule cleared       broker gate @ live ask  REFUSED   stop_distance: entry fixed stop must be 9.5–10.5% below entry, got 10.72%       source: market-open-20261029T134351Z-34cfda  ✓ same rule as recorded
- $ env -i PATH="$PATH" PYTHONPATH="$guard_dir" make demo (Python audit hook refused sockets and child processes) → Tue 09:32 ET broker gate  APPROVED  every gate cleared
- `scripts/replay.py:488@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/replay.py:510@b1e5d47f754d3526e47430eaba501c875322c344`
- `tests/test_demo.py:31@b1e5d47f754d3526e47430eaba501c875322c344`
- `README.md:142@b1e5d47f754d3526e47430eaba501c875322c344`

## DS8 (A): unmet

> Docs do not contradict code: for a sample of 10 factual claims across the README, the architecture doc, the ADRs and the glossary, every one holds.

**claude: met.** I sampled 10 factual claims across the README, ARCHITECTURE, ADRs 0011/0016/0017 and CONTEXT.md. All 10 hold in code or command output.

- `Sample (chosen to span all four doc types, favouring checkable claims): (1) README.md:101-102 alpaca.sh refuses non-paper endpoint -> scripts/alpaca.sh:39-40 ✓`
- `(2) README.md:146 60-second quote rule -> scripts/validate_mutation.py:65,344 ✓`
- `(3) README.md:218-220 218 finished runs / 142 no-trade through 12-04 -> events.jsonl recount 218/142 ✓`
- `(4) ARCHITECTURE.md:78-86 poll 15 s, skew 2 min, 5-min deadline -> scripts/coordinator.py:87-90 ✓`
- `(5) ARCHITECTURE.md:147 attempts -r1..-r5 -> scripts/execution_identity.py:32 ✓`
- `(6) ARCHITECTURE.md:360 monitor replaces only 0,5,6,10 with exit 9 -> scripts/protection_monitor.py:79-81,146-157 ✓`
- `(7) ADR 0016 session_clock exit 0 inside/3 outside/4 unreadable; STEP 0d after 0c -> scripts/session_clock.py:45, routines/market-open.md:115,127 ✓`
- (8) ADR 0017 Position refuses negative qty, 'BRK-B', 'AAPL​' -> python check: 'refused AAPL ValueError qty must be positive', 'refused BRK-B … not an equity ticker', 'refused AAPL​ … not an equity ticker' ✓
- `(9) ADR 0011 / README.md:113-117 only rs-/rr- restoration passes an unbound version -> scripts/validate_mutation.py:57-58,164,232,250 ✓`
- `(10) CONTEXT.md:217-221 Refusal counted apart from monitor -> events recount model 28 / monitor 29, demo footer same ✓`

**codex: unmet.** I selected ten operational claims across the four requested sources, covering order validation, run recording, recovery, account isolation and stop coverage. Nine held. The November 3 daily summary disproves the README’s claim of complete run-record coverage.

- 1. README, exact-payload validation — README.md:106@b1e5d47f754d3526e47430eaba501c875322c344 and tests/test_broker_boundary.py:120@b1e5d47f754d3526e47430eaba501c875322c344. Changing quantity prevents submission.
- `2. README, float rejection — README.md:112@b1e5d47f754d3526e47430eaba501c875322c344 and risk_engine/models.py:69@b1e5d47f754d3526e47430eaba501c875322c344.`
- 3. README, every run since October 12 has a state-store record — README.md:129@b1e5d47f754d3526e47430eaba501c875322c344. Commit 87d2c6e62daf15db030bd7c23f666e4ead3e3dac — EOD snapshot 2026-11-03. $ .venv/bin/python -c "import json; print(sum(json.loads(l).get('run','').startswith('daily-summary-20261103') for l in open('state/events.jsonl')))" → 0. The store-timeout test also asserts an empty store at tests/test_run_record.py:667@b1e5d47f754d3526e47430eaba501c875322c344.
- 4. Architecture, bulk cancel and close refused — ARCHITECTURE.md:58@b1e5d47f754d3526e47430eaba501c875322c344 and scripts/validate_mutation.py:231@b1e5d47f754d3526e47430eaba501c875322c344.
- 5. Architecture, five-minute mutation deadline — ARCHITECTURE.md:86@b1e5d47f754d3526e47430eaba501c875322c344, scripts/coordinator.py:87@b1e5d47f754d3526e47430eaba501c875322c344 and scripts/coordinator.py:978@b1e5d47f754d3526e47430eaba501c875322c344.
- 6. Architecture, separate production and drill account pins — ARCHITECTURE.md:342@b1e5d47f754d3526e47430eaba501c875322c344 and scripts/accounts.json:2@b1e5d47f754d3526e47430eaba501c875322c344.
- 7. ADR 0016, market-open refuses a pre-open broker clock — docs/adr/0016-routines-refuse-outside-their-session-window-on-the-broker-clock.md:35@b1e5d47f754d3526e47430eaba501c875322c344 and tests/test_session_clock.py:66@b1e5d47f754d3526e47430eaba501c875322c344.
- 8. ADR 0017, negative cash refused — docs/adr/0017-the-engine-refuses-input-that-contradicts-itself.md:55@b1e5d47f754d3526e47430eaba501c875322c344 and tests/test_risk_engine_consistency.py:219@b1e5d47f754d3526e47430eaba501c875322c344.
- 9. Glossary, holding both account key pairs is refused — CONTEXT.md:53@b1e5d47f754d3526e47430eaba501c875322c344 and tests/test_account_profiles.py:144@b1e5d47f754d3526e47430eaba501c875322c344.
- 10. Glossary, expired, held or short-quantity stops cannot verify coverage — CONTEXT.md:85@b1e5d47f754d3526e47430eaba501c875322c344 and tests/test_reconciliation.py:44@b1e5d47f754d3526e47430eaba501c875322c344.

**tiebreak: unmet.** My sample is the 10 claims in evidence list 2 (it spans the README, the architecture doc, ADRs 0016 and 0017, and the glossary). I fully re-checked claim 3, README.md:129, and it fails: the code lets read-only routines carry on without a run record, the 2026-11-03 daily summary did exactly that, and ADR 0012 itself records the gap. Because every sampled claim must hold, this one failure makes DS8 unmet.

- README.md:129@b1e5d47f754d3526e47430eaba501c875322c344 — "Every run since 2026-10-12 leaves a run record in `state/events.jsonl`"
- `commit 87d2c6e62daf15db030bd7c23f666e4ead3e3dac — "EOD snapshot 2026-11-03" (a daily-summary run that touched memory/TRADE-LOG.md)`
- $ python3 -c "...sum(r.get('run','').startswith('daily-summary-20261103') for r in rs)" over state/events.jsonl -> 0; daily-summary record dates jump from '20261102' straight to '20261104'
- docs/adr/0012-run-records-live-in-the-state-store.md:227-229@b1e5d47f754d3526e47430eaba501c875322c344 — "The 2026-11-03 daily summary hit a store fetch timeout at its start and carried on" ("Nothing was written to the store" at :252)
- tests/test_run_record.py:661-665@b1e5d47f754d3526e47430eaba501c875322c344 — a store timeout returns EXIT_STORE_UNAVAILABLE and asserts `runs_on_origin(checkout) == []  # no record: the store never saw the run`
- scripts/run_record.py:285@b1e5d47f754d3526e47430eaba501c875322c344 — PROVENANCE_LABEL = "Run provenance (no run record):" (code path for runs that carry on without a record)

## DS9 (A): met

> The decision history is told with evidence: how and why rules moved from prompt to code, each step linked to a commit or an incident.

**claude: met.** The README tells how and why rules moved from prose to code, through three incidents. Each step links a commit that exists and does what the README says.

- README.md:35-94@b1e5d47f754d3526e47430eaba501c875322c344 (prose era → engine → gate in adapter → pinned rulebook → broker-fill stats, each tied to an incident and commit)
- `$ git log -1 a9d41b0 -> '2026-08-11 Add deterministic risk engine, Postgres ledger, and honest docs (#12)'`
- `$ git show a9f1f5c -- scripts/alpaca.sh -> '+    python3 "$(dirname "$0")/validate_mutation.py" "$cmd" …' (check moved into adapter, 2026-09-17)`
- `$ git show --stat 445ff83 -> 'feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)', scripts/strategy_version.py, tests/test_strategy_version.py`
- `$ git show --stat c92afde -- memory/TRADING-STRATEGY.md -> '16 insertions(+)' (incident A edit); memory/TRADE-LOG.md:3113 'Rule-14 entry'`
- `$ git log -1 8e9ae63 -> 'routines: weekly-review and daily-summary take closed-trade stats from broker fills (#85)'`
- `README.md:177-192 per-rule enforcement table with ADR 0015 rationale`

**codex: met.** The history links specific failures to design changes. The original engine had only one prompt caller, the audit moved validation into the broker adapter, a weekly-review rule edit led to hash pinning, and reporting moved to broker fills.

- `README.md:37@b1e5d47f754d3526e47430eaba501c875322c344`
- `a9d41b0244ab04e687fde78b4c4ee59607f1d304 — Add deterministic risk engine, Postgres ledger, and honest docs (#12)`
- `$ git grep -l validate_order a9d41b0 -- routines .claude → a9d41b0:.claude/commands/trade.md`
- `a9f1f5c1d2e8da655e5395167819570eff7bf34e — Bind mutations to exact payload validation, validate stop tightening`
- `$ git show --format='' --unified=0 c92afde -- memory/TRADING-STRATEGY.md → +14. Composition mandate — the next new position is a single name. While the`
- `445ff83845f72b72c08288ae7952dc7a106a3e36 — feat: pin the rulebook hash; close v1, start v1.1 (rule 14) (#88)`
- `8e9ae6308b664363b563fd181a9ead9afb5566c1 — routines: weekly-review and daily-summary take closed-trade stats from broker fills (#85)`

## Top gaps (as reported by each grader)

**claude:**
- None unmet. Weakest point, DS4: README.md:241-243 and ARCHITECTURE.md:364 describe the Cloudflare dispatcher differently (README: not provisioned; ARCHITECTURE: described as live, with 'Until the owner deploys it' at line 375-376). One sentence in ARCHITECTURE's dispatcher row saying it is not provisioned would remove the ambiguity.
- DS9 rests on the README narrative plus commits. A per-rule timeline (rule → date moved to code → commit/incident) in STRATEGY-SPEC would make it harder to dispute.
- DS7 relies on code inspection for 'no network'. A test that runs scripts/demo.py with sockets disabled would prove it.

**codex:**
- DS4 — Correct the documented drift status for `make demo` and replace the sub-second protection-gap claim with timing that accounts for crash recovery.
- DS8 — Qualify the README’s run-record guarantee, identify the November 3 exception, and describe the provenance written to the routine log when the state store is unavailable.
