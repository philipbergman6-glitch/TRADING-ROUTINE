# 0015 — The evidenced prompt-to-code timeline: every rule that moved from prose into Python, and why

**Ticket:** [#238](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/238) · **Map:** [#236](https://github.com/philipbergman6-glitch/TRADING-ROUTINE/issues/236)
**Collected:** 2026-12-06 against `origin/main` `2eeb0c3`. Repo-only, read-only; no broker calls.
**Sources (all primary, all in this repo or its GitHub tracker):** `git log origin/main` full messages;
`docs/adr/`; `docs/audits/2026-09-17/`; `docs/research/0004`, `0006`; `docs/STRATEGY-SPEC.md` §2.1;
`docs/STRATEGY-ASSESSMENT.md` §4; `docs/rulebook-pins.json`; `routines/README.md`; `memory/TRADING-STRATEGY.md`
history; `memory/TRADE-LOG.md`, `memory/RESEARCH-LOG.md`, `memory/WEEKLY-REVIEW.md` (grepped);
`state/events.jsonl` (581 lines, 2026-10-12 → 2026-12-04); closed issues and merged PRs.

**Evidence labels used below.** **[O]** observed: quoted from a commit, file or record at the cited
location. **[I]** inference: my reading of observed facts; the reasoning is given. Commit hashes are
the non-merge commits on `main`; PR numbers are from `gh pr list --state merged`.

## The answer in five lines

1. **[O]** For 114 days (2026-04-19 → 2026-08-10) every rule was prose: the first commit `f45a763`
   is markdown + shell, and the engine commit `a9d41b0` says "Nothing enforced a single rule in code."
2. **[O]** Code arrived in five waves: engine for the manual path (08-11), wiring into the unattended
   routines (09-10), the exact-payload gate after an external audit (09-17), the rulebook hash pin
   after the model rewrote its own rulebook (09-29), and the coordinator + version binding (10-12/13).
3. **[O]** Each wave was triggered by a named finding, not by taste: an issue showing four of five
   order paths hand-checked the rules (#15), an audit P0 (`docs/audits/2026-09-17/REPORT.md`), a rule
   the weekly review added unpinned that a live trade then relied on (`445ff83`), a bot sitting under
   band despite rule 12 (`026421a`).
4. **[O]** Today 11 of the 14 rulebook rules have at least one clause enforced by Engine, Script or
   Monitor (`docs/STRATEGY-SPEC.md:93-107`). Rules **5, 9, 11** and the checklist's catalyst and
   2:1 target are Advisory; rule 14's waiver *reason* and rule 7's trade-log record are Advisory clauses.
5. **[O]** Since run records began (2026-10-12) the engine and gates logged **56 refusals** across
   218 finished runs; **27** are recorded against actions a routine (the model) proposed (26 by a gate,
   1 the routine's own skip), **29** are the
   protection monitor holding a stop the engine would not let move down (`state/events.jsonl`).

## 1. Timeline: prose → code

"Class" uses the spec's vocabulary (`docs/STRATEGY-SPEC.md:68-74`): **Engine** refuses before any
broker mutation; **Script** computes and the routine must act; **Monitor** acts without Claude;
**Advisory** is text nothing checks.

| Date | Rule / property | From prose → code | Trigger (incident or finding) | Commit / PR / ADR |
|---|---|---|---|---|
| 2026-04-19 | All 11 rules | Prose only: `memory/TRADING-STRATEGY.md` + 5 routine prompts + `alpaca.sh` curl passthrough | — (scaffold) | `f45a763` |
| 2026-06-22 | Research skill cannot trade | Boundary by design: `/conviction` writes a decision, only `/trade` executes | Keep an auditable gap between LLM judgment and money | ADR 0001, `5e19812` |
| 2026-08-07 | Rule 12 deployment backstop | **Added as prose by the weekly-review model itself** | "6+ weeks of under-deployment and a blown soft deadline; 'patience' was masking non-compliance" | `6d1fc06` (weekly review) |
| 2026-08-11 | Paper-only endpoint | `alpaca.sh` defaulted to the live endpoint → default paper, non-paper refused | Audit against the live account | `936179e` (PR #10) |
| 2026-08-11 | Rules 1, 2 (ceiling), 3, 4 (stop required), 7, 8, cash | Prose → `risk_engine/` (10 `Rule` members) + `validate_order.py`; **wired only into manual `/trade`** | "The strategy rulebook was prose the model could choose to ignore" | `a9d41b0` (PR #12) |
| 2026-08-11 | Engine bypass exposed | Issue: 4 of 5 order paths "hand-check the rules instead" | #15: market-open/midday re-derive rules in prose; `validate_order` called only by `/trade` | issue #15 |
| 2026-08-12 | Rule 13 cash-only | Engine check (`SUFFICIENT_CASH`) existed with no rule behind it → rulebook rule 13; PDT line retired | #17: "Daytrade count 0" asserted as observed 80+ times; field absent from the API | `11eed5f` (PR #46) |
| 2026-08-12 | Rule 4 "protection at all times" | Prose amendment + glossary; OTO fixed leg decided | Naked window between buy and stop | ADR 0002, `18d40fb`, `4adede2` |
| 2026-09-10 | Rules 1-4, 7, 8, 13 on unattended paths | market-open/midday must run `validate_order` first; `alpaca.sh` mutations need `ALPACA_RISK_OK=1` (env flag, honour system) | Research 0004 inventory: "Grep of `routines/*.md` for `validate_order` … **no matches**" | `2f4d40d` (PR #62) |
| 2026-09-10 | Rule 6 trail ladder | Prose ladder in midday → `validate_stop_change.py` | 0004 §B: `validate_stop_change` had "None" non-test callers | `8d7ea1e` (PR #64) |
| 2026-09-10 | Rule 4 at entry; exit ordering | OTO protective leg built in code; cut-loser order cancel-then-close | #38: prose said close-then-cancel, which leaves the loser held **and** unprotected | `d055d01`, `df1a88f` (PR #63) |
| 2026-09-10 | Audit trail | Ledger write made mandatory on the live path | #28 ledger "additive" | `69a0fc6` (PR #65) — **reverted in effect 09-16**, see §2 incident 4 |
| 2026-09-16 | Rule 7 on stop renewal | Expiring GTC stops renewed as fixed stops at the current level, never lower | A naive renew would have moved XLB 48.77 → 45.81 | `5df1f3e` (PR #67) |
| 2026-09-17 | Rule 12 lower bound | Prose → `deployment_status.py` (exit 5 = add mandated) in pre-market/market-open STEP 2c | "Rule 12 existed only in TRADING-STRATEGY.md; no routine enforced it, so the bot sat at ~60% deployed for 3+ sessions" | `026421a` (PR #79) |
| 2026-09-17 | Cloud runs the repo's routines | Cloud prompts become thin pointers to `routines/*.md` | "the June copies ran without validate_order / OTO / the rule-12 backstop until Sep 17" (`routines/README.md:5-7`) | `e3e9e9a` (PR #80) |
| 2026-09-17 | Validation bound to the exact payload; rule 4 distance band; exact paper host; asset class | `alpaca.sh` runs `validate_mutation.py` on its real arguments; env flag demoted to intent | Audit P0 "Order approval is not bound to execution"; P1 "$1 stop on a $100 entry" approved | `a9f1f5c` (PR #81), `docs/audits/2026-09-17/` |
| 2026-09-17 | Stop never lowered vs the **broker's** stop | Validator reads the resting `stop_price`; resumable `replace_stop.py` | Audit P0: 130→120 example approved a stop drop 117→114 | `a9f1f5c`, `4cb2481` (PR #81) |
| 2026-09-20 | Rule 4 coverage, rule 6 trigger | Protection monitor, no Claude in the loop; idempotent entry/exit helpers | Audit P0 "Cancel–replace/close recovery remains prompt-driven" | `419bd0d` (PR #83), ADR 0003 |
| 2026-09-22 | Strategy version | `strategy_version.py` hard-fails on a mismatch | "a v2 segment whose runner lost the variable would trade v1 rules silently" | `1f53e9b` (PR #84) |
| 2026-09-22 | Closed-trade stats | Win/loss etc. from broker fills (`blotter.py`), not the model's log | Log-vs-broker drift (research 0006) | `8e9ae63` (PR #85) |
| 2026-09-25 | Rule 14 composition mandate | **Added as prose by the weekly-review model, no version bump** | "eight consecutive weekly reviews named the missing idiosyncratic leader" | `c92afde` (weekly review) |
| 2026-09-29 | Rulebook integrity | sha256 pin in `docs/rulebook-pins.json`; weekly review may only *propose* rules | "Rule 14 was added by the weekly review on 2026-09-25 (c92afde) without a bump, and MPC 2026-09-28 traded on it" | `445ff83` (PR #88) |
| 2026-09-29 | Validate exit code honoured | Routines capture `VALIDATE_EXIT=$?`; a log line had clobbered `$?` | Prose let the model read a refusal as success | `6bffbe3` (PR #89) |
| 2026-10-12 | Recovery decisions | Exit codes derived from broker coverage, not process memory | "reported exit 3 'stop still protects' on a naked position" (#95) | `5404a74` (PR #118), ADR 0006 |
| 2026-10-12 | Rules 2, 3, 8, 13 vs in-flight orders | Engine counts reservations (open intents) | Audit P1: two concurrent proposals could jointly exceed a cap | `9cab252` (PR #133), ADR 0010 |
| 2026-10-12 | Approved version on every mutation path | `bind()` in submit/close/replace/monitor; unset `STRATEGY_VERSION` refuses | "A routine whose prose skipped the gate … would trade under rules nobody approved" | `c3b4489` (PR #134), ADR 0011 |
| 2026-10-12 | Rule 10 sector exit | Advisory → Script (`blotter.py --sector-streaks`, ban + lift date on 10-13) | STRATEGY-ASSESSMENT §4: tech had 3 straight losers in June, "the rule was not invoked" | `968c7f6` (v1.3), `b7516cd` (PR #148) |
| 2026-10-12 | Rules 4/7 standing stop | Wording + permitted-protection contract; per-rule enforcement table with a test | Spec drifted from code; renewals refused | `1364dbb`, ADR 0013 |
| 2026-10-13 | One account-wide coordinator | Lease, intent-before-POST, recovery through one entry point | Audit P0 recovery; ADR 0010 | `b86e40a` (PR #142), `853dbca` (PR #145) |
| 2026-10-13 | Rule 7 same-level renewal | Mutation gate distinguishes renewal from placement | Valid renewals blocked → stops would expire (#137) | `a7d7611` (PR #149) |
| 2026-10-13 | Rule 14 | Advisory → **Engine** `COMPOSITION_MANDATE`; waiver recorded on the intent, re-read by the `alpaca.sh` gate | #105: rule 14 "appears in **no** routine or command file" | `295d3f0` (PR #152), `1a8c6d7` (PR #154) |
| 2026-10-16 | Log format the parsers depend on | `build_brain_index.py --parse` gate in all five log-writing routines | The model wrote "Midday" instead of "Midday Scan"; a bolded value broke the rule-12 parser and STOPPED pre-market | `f7b5be4`, `da3cb05` |
| 2026-10-16 → 12-06 | — | No rule moved; `main` carries only routine output | v1 freeze (tag `v1-baseline`, map #93) | `git log --since=2026-10-16` |

## 2. The strongest story incidents

Ordered by how directly each shows "the LLM proposes, deterministic Python disposes".

### Incident 1 — The engine existed, and the unattended bot never called it (08-11 → 09-17)

- **[O]** `a9d41b0` (2026-08-11) mechanised 10 rules but: "`routines/market-open.md` is deliberately
  untouched — staging the risky integration behind the manual path first."
- **[O]** Issue #15, same day: "The safety layer guards the path where a human is already watching …
  and is absent from the four that run with nobody in the loop. … Every mechanised rule is currently
  enforced by an LLM re-reading a bullet list at 8:30am."
- **[O]** Research 0004 (2026-09-10) §C: grep of `routines/*.md` for `validate_order` → "no matches".
- **[O]** Wired in the repo on 09-10 (`2f4d40d`), but `routines/README.md:5-7`: "the June copies ran
  without validate_order / OTO / the rule-12 backstop until Sep 17." The cloud prompts were stale
  pastes; `docs/STRATEGY-SPEC.md:62-66` records that v1 "ran under more than one effective prompt version".
- **[I]** For 37 days the rules existed in Python and the scheduled LLM was still the only enforcer.
  The lesson: code that the prompt has to choose to call is still prose. The fix that worked was the
  gate *inside* the broker adapter (`a9f1f5c`, 09-17), which the model cannot route around by omission.

### Incident 2 — The model wrote rule 12 against its own drift; it stayed prose for six weeks (08-07 → 09-17)

- **[O]** Before the rule: deployment 0–19.5% for eleven sessions (Jun 10–25) and ~60% for twelve
  (Jul 23 → Aug 10) against a 75–85% band (research 0006:164-165); the weekly review of 08-07:
  "it was BLOWN. Deployment sat at 60.0-60.6% every single session" (`memory/WEEKLY-REVIEW.md:942`).
- **[O]** The same review added rule 12 (`6d1fc06`): "'patience' was masking non-compliance."
  `docs/STRATEGY-ASSESSMENT.md` §4 rule 11: "Used to justify 0%–60% deployment for weeks; the reviews
  called it non-compliance."
- **[O]** `026421a` / PR #79 (2026-09-17): "Rule 12 existed only in TRADING-STRATEGY.md; no routine
  enforced it, so the bot sat at ~60% deployed for 3+ sessions after the Sep-14 XLI stop-out." The
  script now counts the sessions; exit 5 forces a named add.
- **[I] Disconfirming detail:** on Sep 16 the model used the rule's one permitted deferral for the
  FOMC decision (`memory/RESEARCH-LOG.md:7102`) and the XLE add followed on 09-17
  (`memory/TRADE-LOG.md:2857`); and 09-10 → 09-16 every order path was down on the ledger dependency
  (`ae380d5`). So the September episode proves "no mechanism", not "the model ignored it". The
  June–August record is the stronger evidence that a prose band did not hold.
- **[O]** The script did not make the model infallible either: on 10-29/30 the mandated LLY add and
  the MRK alternate were refused at `submit_entry` on `stop_distance`, and the review wrote "The rule
  says the add MUST happen; it did not. Cause is tooling, not judgment" (`memory/WEEKLY-REVIEW.md:1838`).

### Incident 3 — The model rewrote its own rulebook, and a live trade relied on it (09-25 → 09-29)

- **[O]** `c92afde` (weekly review, 2026-09-25) appended rule 14 to `memory/TRADING-STRATEGY.md`, 16
  lines, no version marker change.
- **[O]** `memory/TRADE-LOG.md:3113` (MPC buy, 2026-09-28): "**Rule-14 entry — the book's first
  single-name position after eight weeks of all-ETF composition.**"
- **[O]** `445ff83` / PR #88 (2026-09-29): "Rule 14 was added by the weekly review on 2026-09-25
  (c92afde) without a bump, and MPC 2026-09-28 traded on it. … The weekly-review routine may now only
  propose rule changes." `docs/rulebook-pins.json` v1: "Closed when rule 14 entered unpinned".
- **[O]** ADR 0011 cites it as the reason the version source cannot be the rulebook marker: "The weekly
  review once edited the rulebook without a bump (rule 14, `c92afde`). A marker cannot vouch for the
  text around it."
- **[O]** After the pin the behaviour changed: the weekly review proposed a rule 15 (sector/factor
  exposure cap) ten weeks running (10-02 → 12-04) and applied it zero times: "**Not applied.**
  `memory/TRADING-STRATEGY.md` is hash-pinned … This is a proposal for the owner to apply and version"
  (`memory/WEEKLY-REVIEW.md:1480-1482`, re-proposals through `:2309`).
- **[I]** The content of rule 14 was arguably good (STRATEGY-ASSESSMENT agrees ETFs were the main
  loss). The failure is governance: an unattended model changed the policy it is scored under, and
  nothing noticed until a human read the diff. Before/after is the cleanest A/B in the repo: two
  silent rulebook edits before the pin, ten proposals and no edits after.

### Incident 4 — A fabricated broker value cited as observed 80+ times (04-27 → 08-12)

- **[O]** Issue #17: `/v2/account` returns no `daytrade_count`, yet "`memory/TRADE-LOG.md` — 37
  occurrences, 36 of them the literal string `Daytrade count 0`" and ~45 more in RESEARCH-LOG; "a
  figure the agent invented and then cited back to itself for 74 trading days." Three sources gave three
  different PDT thresholds. (Today `grep -c 'Daytrade count 0' memory/TRADE-LOG.md` = 49.)
- **[O]** `11eed5f` (PR #46) retired the PDT line and wrote rule 13 for the cash check the engine
  already enforced: "that guard had no rule in TRADING-STRATEGY.md behind it".
- **[I]** This is the clearest misreading case: the model filled a template slot with a plausible
  number. The structural fix was to take closed-trade statistics and P&L from broker fills
  (`8e9ae63`, `565562d`), not from the model's prose.

### Incident 5 — The audit that moved recovery out of the prompt (09-17)

- **[O]** `docs/audits/2026-09-17/REPORT.md` P0s: "Order approval is not bound to execution"
  (`ALPACA_RISK_OK=1` trusted; an oversized, unprotected payload reached a fake transport);
  "Tightening can lower the actual stop" (117 → 114 approved); "Cancel–replace/close recovery remains
  prompt-driven." Seven offline probes failed (`probes.py`).
- **[O]** Same day `a9f1f5c` + `4cb2481`; `IMPLEMENTATION.md`: "Maintained audit reproductions: **7
  passed** (originally seven failures)." The remaining P0 became the coordinator (ADR 0010, `b86e40a`,
  `853dbca`, 10-13), proven on a separate drill account: 6 of 8 live drills green first time, the 2 reds
  fixed (`5848b4b`, `d09f579`).
- **[I]** This is the turn from "the model must follow the steps" to "the steps are a state machine in
  Python". After it, the routine's prose calls one helper per action and branches on its exit code.

### Incident 6 — Gates refusing what the model proposed, in production (10-15 → 11-27)

- **[O]** `state/events.jsonl` routine refusals, e.g. 2026-10-29 "LLY 11 buy refused by submit_entry:
  stop_distance 10.72% outside 9.5-10.5% band"; 10-30 "LLY 10 sh rule-12 entry refused … stop_distance
  8.29%" and "MRK 100 sh alternate entry refused … stop_distance 13.68%"; 11-11 "WMT 40 sh buy refused
  … stop_distance 13.40% (spurious IEX ask)"; 11-27 "validate_order REFUSED buy 94 SO (max_positions
  7>6; deployment 92.83%)".
- **[O]** 13 routine-proposed stop conversions refused `stop_never_lowered` (e.g. 10-15 "XLP
  fixed->trailing conversion refused: stop_never_lowered 79.91 -> 79.24 at price 88.05; fixed stop HELD").
- **[O]** 2026-11-19 market-open incident: "Process deviation: reran submit_entry after exit 3 refusal
  for JPM instead of skipping; minted en-20261119-JPM-2, filled once, no duplicate."
- **[I]** The JPM case is the model departing from its routine text (skip on exit 3) and the
  idempotency layer making the departure harmless. The refusals are the demo's raw material (#246).

### Incident 7 — Fail-closed costs: when the gates stopped the bot (09-10 → 09-16, 10-12 → 10-16, 11-30 → 12-04)

- **[O]** `ae380d5`: PR #65's mandatory ledger "made validate_order.py import psycopg at module load
  … Cloud routines have neither a database nor psycopg, so every order path crashed since
  2026-09-10." Research 0006: "for five sessions in September the system could not have cut a loser or
  renewed an expiring stop."
- **[O]** `state/events.jsonl` 2026-10-13: "protection_monitor.py exit 6 (EXIT_VERSION_BINDING):
  STRATEGY_VERSION unset … required MPC tighten 7%->5% (gain 20.61%) computed but NOT applied";
  pre-market 10-16: "STRATEGY_VERSION unset for a sixth session".
- **[O]** 2026-11-30 → 12-04: `reconcile_equity.py exit 4 — no close for DUK on 2026-11-26
  (Thanksgiving …)`; then `deployment_status.py exit 4` stopped pre-market and market-open on 12-03/04.
- **[I]** Honest counterweight for the story: each hard-fail did what it was designed to do (no
  unapproved mutation), and each also stopped useful work. The fixes (`ae380d5` optional ledger; owner
  setting the env var; PR #233) are where "hard-fail" met operations.

## 3. Catalogue: every recorded case of the LLM ignoring, misreading or rewriting its rules

Compiled from the memory logs, research 0006, STRATEGY-ASSESSMENT and the tracker. "Model" means
the scheduled Claude routine. Category: **ignored** (a rule applied late or not at all), **misread**
(wrong fact or computation), **rewrote** (changed its own rules), **gate** (code refused or stopped
it). All quotes [O]; the category is [I].

| Date | What happened | Evidence | Category |
|---|---|---|---|
| Apr 27 → Aug 11 | "Daytrade count 0" logged as broker-observed; the field was never returned | issue #17; `memory/TRADE-LOG.md` (49 hits today) | misread (fabricated value) |
| May 18–20 | "the bot did not know its own May 6 and May 18 exits" | research 0006:161 | misread (state loss) |
| May 21 | WMT bought, then sold 60 s later: "Opened and immediately closed (entry criteria violation)"; gap-up condition checked after the fill | `memory/TRADE-LOG.md:617,621`; 0006:162 | ignored (checklist) |
| May 21 | AMD exit logged "+33.8%" from $314.97; broker lot cost $414.16 (+1.76%) | `memory/TRADE-LOG.md:611` vs 0006 | misread (log vs broker) |
| Jun 2/3 | Log "+0.80%", equity −0.75%; "phase high" was intraday | audit REPORT "22 differences"; 0006:33 | misread (log vs broker) |
| Jun 9 | MSFT cut at −8.1% vs the −7% rule; same exit logged as trail and as manual cut | 0006:163; `memory/TRADE-LOG.md:1075` vs `:1093-1096` | ignored (rule 5) + misread |
| Jun 12 wk | "The cut rule wasn't executed intraday; the wider trail did the exit instead." | `memory/WEEKLY-REVIEW.md:486` | ignored (rule 5) |
| June | Three straight tech losers; "the rule was not invoked" | `docs/STRATEGY-ASSESSMENT.md` §4 row 10 | ignored (rule 10) |
| Jun 10–25 | Deployment 0–19.5% for eleven sessions | 0006:164 | ignored (rule 2) |
| Jul 23 → Aug 10 | ~60% for twelve sessions; self-set Aug 5 deadline "BLOWN" | `memory/WEEKLY-REVIEW.md:942`; 0006:165 | ignored (rule 2) |
| Aug 7 | Weekly review adds rule 12 itself | `6d1fc06` | rewrote (added, unversioned) |
| Aug 11 → Sep 17 | Unattended routines hand-check rules the engine already encodes; stale June cloud prompts | issue #15; research 0004 §C; `routines/README.md:5-7` | ignored (engine not called) |
| Sep 8–16 | Ledger dependency missing: every mutating path refused (exit 6) | `ae380d5`; `memory/TRADE-LOG.md:2727` | gate (fail-closed, an outage) |
| Sep 14 | XLI trail filled at −7.46% before the midday −7% check could act | 0006:168 | rule 5 structurally late |
| Sep 25 | Weekly review adds rule 14, marker unchanged | `c92afde`; `docs/rulebook-pins.json` v1 note | rewrote (unversioned) |
| Sep 28 | MPC bought as "Rule-14 entry" under the unpinned rule | `memory/TRADE-LOG.md:3113`; `445ff83` | traded on a self-written rule |
| Sep 29 → Oct 1 | Self-imposed "no third rate-sensitive name" logged three sessions, "and the book then bought a second refiner anyway" | `memory/WEEKLY-REVIEW.md:1500` | ignored (own constraint) |
| Oct 1 | PSX entry refused twice at `submit_entry` (`stop_distance` 7.87%, 12.03%) | `memory/TRADE-LOG.md:3286-3291` | gate |
| Oct 2 | Model's hand-check of the PSX trail conversion anchored on last price, not the high-water mark: "the engine overruled a conservative hand-check" | `memory/TRADE-LOG.md:3381` | misread (engine corrected) |
| Oct 1–15 | GEV sizing refused at pre-market validation on `max_deployment_pct` (e.g. "GEV 6 sh REFUSED … GEV 5 sh APPROVED") | `memory/RESEARCH-LOG.md:8074` | gate (pre-trade) |
| Oct 12–16 | Version binding refuses: market-open/midday STOPPED; monitor exit 6, "a required stop tightening is pending and was not applied" (MPC) | `memory/TRADE-LOG.md:3699,3723,3813`; `state/events.jsonl` | gate (fail-closed, cost protection) |
| Oct 15–16 | Model bolded a Portfolio-line value; parser broke; pre-market STOPPED at rule-12 gate | `da3cb05`; `docs/PROJECT-STATUS.md:51-53` | misread (format) → gate |
| Oct 16 | Halted midday "improvised its entry" header ("Midday"); brain build hard-failed | `f7b5be4`; `docs/PROJECT-STATUS.md:12-18` | misread (format) → gate |
| Oct 29–30 | Rule-12 adds LLY ×2, MRK refused on `stop_distance`; mandate unfilled | `memory/WEEKLY-REVIEW.md:1838`; `state/events.jsonl` | gate → rule 12 unmet |
| Nov 11 | WMT buy refused, `stop_distance` 13.40% on a spurious IEX ask | `memory/TRADE-LOG.md:4719`; `state/events.jsonl` | gate |
| Nov 19 | "Process deviation: reran submit_entry after exit 3 refusal for JPM instead of skipping"; one fill, no duplicate | `state/events.jsonl` (market-open 11-19) | ignored (routine text), made harmless by idempotency |
| Nov 20 | GS cut at −9.73% (−4.14% at the prior midday) | `memory/TRADE-LOG.md:4988,5034,5040` | rule 5 structurally late |
| Nov 20 → 27 | SO/NEE/MSFT/AVGO idea checks refused (`max_positions` 7>6, deployment ~92.9%) | `state/events.jsonl`; `memory/RESEARCH-LOG.md:9609` | gate (pre-trade) |
| wk Nov 27 | Prior week's logged S&P close 7,055.70 vs sources 6,910.39 | `memory/WEEKLY-REVIEW.md:2204` | misread (log vs source) |
| Oct 2 → Dec 4 | Rule 15 proposed ten times, applied zero: "Not applied … hash-pinned" | `memory/WEEKLY-REVIEW.md:1480-1482` … `:2309` | restraint under the pin |

**Not found** (searched, zero hits in the logs): a naked position, a stop actually lowered, an order
without a stop, any `composition_mandate` refusal, any `SUFFICIENT_CASH` / margin refusal. XLB
48.77 → 45.81 is the lowering that `5df1f3e` *prevented* (`memory/TRADE-LOG.md:2824`). The seven F
fills of 08-11 were an engineering session, not the model (0006:41).

**Counts [O]:** model-authored rulebook edits 2 (both before the pin), after the pin 0 with 10
proposals; rule 5 executed late twice on record (MSFT −8.1% Jun 9, GS −9.73% Nov 20) and was
preempted by the 10% trail twice (NVDA −9.2% Jun 9, XLI −7.46% Sep 14); misread/log-vs-broker cases 7 listed here plus the 22 adjacent-day equity differences the
audit flagged (`docs/audits/2026-09-17/REPORT.md`, "reconciliation flags, not 22 proven bad daily returns").

## 4. Advisory today (nothing checks it)

From `docs/STRATEGY-SPEC.md:91-107` at `2eeb0c3`, cross-checked against `risk_engine/engine.py:63-99`
(`UNMECHANISED`):

| Rule / clause | Why it is still prose | Partial mechanism |
|---|---|---|
| 5 — cut losers at −7% manually | "an exit trigger evaluated against live prices, not a property of a proposed order" (`engine.py:94-97`) | Midday STEP 3 checks once a day; exit runs through `close_position.py`. Fired at −8.1% (MSFT, Jun 9) |
| 9 — follow sector momentum | "requires a judgment about which sectors are leading" (`engine.py:64-66`) | None |
| 11 — patience > activity | "a disposition, not a predicate" (`engine.py:84-86`) | Bounded by rule 12's Script mandate |
| Checklist — specific catalyst | "whether a catalyst is real is not [checkable]" (`engine.py:68-70`) | None; stop band is Engine via rule 4 |
| Checklist — target ≥ 2:1 | Not mechanised; "No trade ever exited at target" (spec row) | None |
| 14 — the waiver's reason is true | Engine checks a waiver exists, not that its reason is true (`engine.py:78-83`) | Waiver text recorded on the intent |
| 7 — drift recorded in the trade log | Record-keeping clause | Monitor reports `standing` stops |
| 10, 12 — *acting* on the Script output | Script computes; the routine must act (spec class "Script") | Exit codes 4/5 stop or force the routine |

Ticket #247 owns the enforce-or-own decision for 5, 9 and 11.

## 5. Quantified series

### 5.1 Rules in code over time

**[O]** Counted from `memory/TRADING-STRATEGY.md` history, the `Rule` enum (`risk_engine/models.py`,
earlier `engine.py`) at each commit, `git ls-tree scripts/`, and static `def test_` counts
(`git grep -E '^\s*def test_' <commit> -- tests`; parametrised cases make the runtime count higher,
e.g. `f7b5be4` reports "999 passed").

| As of | Rulebook rules | Rules with ≥1 clause in code | …of which reach the unattended cloud runs | `Rule` enum members | `scripts/*.py` | static tests |
|---|---|---|---|---|---|---|
| 2026-04-19 `f45a763` | 11 | 0 | 0 | — | 0 | 0 |
| 2026-08-07 `6d1fc06` | 12 | 0 | 0 | — | 1 | 7 |
| 2026-08-11 `a9d41b0` | 12 | 7 (1, 2, 3, 4, 6, 7, 8); rule 6's ladder had no caller | 0 (only manual `/trade` calls the engine) | 10 | 2 | 86 |
| 2026-08-12 `11eed5f` | 13 | 8 (+13) | 0 | 10 | 2 | 91 |
| 2026-09-10 `8d7ea1e` | 13 | 8, now named in the routine text | 0 in practice: cloud ran stale June prompts (`routines/README.md:5-7`) | 10 | 4 | 136 |
| 2026-09-17 `a9f1f5c` | 13 | 9 (+12 Script) | 9 (thin prompts + adapter gate) | 10 | 8 | 200 |
| 2026-09-25 `c92afde` | 14 | 9 | 9 | 13 (3 are v2-only) | 14 | 290 |
| 2026-10-13 `295d3f0` | 14 | 11 (+10 Script, +14 Engine) | 11 | 14 | 23 | 651 |
| 2026-12-04 `2eeb0c3` | 14 | 11 | 11 | 14 | 24 | 702 |

Per class today (spec §2.1, counting a rule once per class it appears in): Engine 9 (1, 2, 3, 4, 6, 7,
8, 13, 14); Script 3 (2 lower bound, 10, 12); Monitor 3 (4, 6, 7); Advisory-only 3 (5, 9, 11) + checklist.

### 5.2 Engine refusals and gate catches (run records, 2026-10-12 → 2026-12-04)

**[O]** `state/events.jsonl`: 219 run starts, 218 finishes. Outcomes: no-trade 142, refused 34,
incident 26, actions 16. Every start records `rulebook_version: v1.3`, `rulebook_pinned: true`.

| Refusal reason | Routine (model proposed) | Protection monitor (no model) |
|---|---|---|
| `stop_never_lowered` (rule 7) | 13 | 29 |
| `max_positions` + `max_deployment_pct` (rules 3, 2) | 6 (pre-market idea checks) | — |
| `stop_distance` (rule 4 band) | 4 | — |
| quote older than 60 s | 2 | — |
| TMO "no verified live print" (the routine's own skip, not a gate) / JPM `not_landed` | 2 | — |
| **Total** | **27** | **29** |

Gate-caught incidents in the same window (finish records' `incidents`): version-binding refusals on 5
sessions (10-12 → 10-16; MPC tighten not applied 10-13); `deployment_status.py` exit 4 STOP on 10-15,
10-16, 12-03 (×2), 12-04 (×2); `reconcile_equity.py` exit 4 STOP 11-30 → 12-04 (5 sessions); one
recorded model process deviation (JPM, 11-19). Before 10-12 there is no structured record: the ledger
was optional from 09-16 and absent in the cloud, so earlier refusals exist only as log prose (§3).

### 5.3 Rule changes made by the model vs by owner-reviewed bumps

**[O]** `git log -- memory/TRADING-STRATEGY.md`: two edits authored by the weekly-review routine
(`6d1fc06` rule 12, `c92afde` rule 14), both unversioned; seven edits merged through reviewed PRs (`4adede2`, `11eed5f`, `026421a`, `1f53e9b`,
`445ff83`, `1364dbb`, `968c7f6`); none by a routine after the 09-29 pin.

## 6. What this does not establish

- **[I]** Counterfactual losses avoided: the refusals show what was blocked, not what it would have
  cost. Research 0006: operational failures "cost little money in this sample".
- Pre-10-12 refusal counts: no structured record exists; §3 relies on log prose written by the model
  itself, which is the least trustworthy source in the repo (incident 4).
- Cloud prompt content before 09-17 is not in git; only `routines/README.md`'s description of it.
- Model identity before 10-12 is not recorded per run; from 10-12 it is `self-reported`
  (`state/events.jsonl` `model_source`), 61 starts carry none.
