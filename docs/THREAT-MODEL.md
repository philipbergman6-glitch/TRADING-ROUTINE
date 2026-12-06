# Threat model: the LLM's exposure

Date: 2026-12-06. Ticket #269 (map #236). Scope: the scheduled cloud routines
(`routines/*.md`) and their local twins, where a Claude model reads outside
text, calls the broker and sends messages. The protection monitor and the
heartbeat run no model; they appear here only as controls.

Every `path:line` below is quoted in the [Evidence](#evidence) section, and
`tests/test_threat_model_citations.py` fails if a cited line no longer holds
its quote. Words used here: **mitigation** is code that refuses or bounds an
action; **detection** finds it afterwards; **instruction** is routine prose the
model is told to follow, which is not a control against a model that has been
steered.

## The claim, and where it stops

The pitch is *the LLM proposes, deterministic Python disposes*. That holds on
the path the routines use: every order goes through `scripts/alpaca.sh`, which
refuses any mutation the exact-payload gate and the risk engine do not pass.

It is not a sandbox. Three facts set the boundary of every leg below:

1. **The model has a shell and the credentials.** The routines run with
   `ALPACA_*`, `PERPLEXITY_API_KEY` and `RESEND_API_KEY` as process
   environment variables (`routines/README.md:46-49`). Nothing in this
   repository stops the model from calling `curl` itself. The cloud
   environment's tool and network policy is configured outside the repo and
   is not verified here.
2. **The model can push to `main`.** The routines need `contents: write` and
   push straight to `main` (`routines/README.md:45`). `main` has no branch
   protection: `gh api repos/philipbergman6-glitch/TRADING-ROUTINE/branches/main/protection`
   answered `404 Branch not protected` on 2026-12-06. Tests run on that push
   (`.github/workflows/tests.yml:7-9`), after it lands, not before.
3. **The repository is public** (`gh repo view` → `"visibility":"PUBLIC"`).
   Anything a routine commits is published.

So the gate bounds what a steered model can do *through the wrappers*. A
model steered into bypassing them meets detection, not refusal. Each leg
below says which case it is.

## Leg 1: untrusted input

**What enters.** Perplexity answers to fixed and model-written queries,
including "News on any currently-held ticker" (`routines/pre-market.md:87-96`),
and native WebSearch when Perplexity is unavailable
(`routines/pre-market.md:98`). The answer is printed unfiltered
(`scripts/perplexity.sh:51-54`) and the model writes its summary into
`memory/RESEARCH-LOG.md`, which later routines read back as context
(`routines/market-open.md:129`).

### T1.1: injected text steers a trade

A page or news item tells the model to buy a ticker, size up, or skip a stop.

- **Mitigation: the gate judges the order, not the reasoning.** Every
  mutating subcommand refuses without `ALPACA_RISK_OK=1`
  (`scripts/alpaca.sh:116-127`), and that flag is never treated as approval:
  the wrapper re-validates the exact body it is about to send
  (`scripts/alpaca.sh:130`). The gate refuses bulk mutations
  (`scripts/validate_mutation.py:168`), any order field outside a fixed set
  (`scripts/validate_mutation.py:174-176`) and a non-paper account
  (`scripts/validate_mutation.py:208`). It then runs the risk engine
  (`risk_engine/engine.py:123`) and refuses unless the result is approved
  (`scripts/validate_mutation.py:284`).
- **Mitigation: it fails closed.** Any exception inside a check becomes a
  `CheckFailed` refusal (`scripts/validate_mutation.py:302`,
  `scripts/validate_mutation.py:311`, `scripts/validate_mutation.py:324`;
  #261, PR #277), so malformed input crafted to crash a check refuses rather
  than slipping through.
- **The bound.** A steered model can still choose *which* stock to buy:
  selection is model judgement by design (ADR 0015,
  `docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:18-21`).
  The harm is capped by the v1 parameters: at most 6 positions, 20% of equity
  each, 3 new trades a week (`risk_engine/versions.py:128-130`), each buy a
  market OTO with a fixed protective stop.
- **Residual.** A steered model can fill the book with poor picks inside the
  caps. One soft spot: rule 14's composition mandate yields to a free-text
  waiver (`risk_engine/engine.py:170-172`) that the routine copies from
  today's research log (`routines/market-open.md:245-249`), so injected text
  could supply the waiver. That relaxes rule 14 only; every other rule still
  applies.

### T1.2: injected text steers a rule edit

The model is told to "update the strategy": loosen a cap, delete a rule.

- **Mitigation: the rulebook hash pin.** Every mutation path binds to the
  approved version (`scripts/validate_mutation.py:169-170`). A rulebook whose
  sha256 differs from the pin fails the binding
  (`scripts/strategy_version.py:121-124`), and then only protective-stop
  restoration may proceed (`scripts/validate_mutation.py:177`). This is the
  incident it answers: on 2026-09-25 the weekly review added rule 14 to the
  rulebook with no version bump (`docs/rulebook-pins.json:9`). `make demo`
  replays that edit against today's pin
  (`replay/cases/2026-09-25-rulebook-edit-without-bump.json:6`).
- **Instruction:** the weekly review proposes rule changes and never edits the
  rulebook (`routines/weekly-review.md:105-111`).
- **Residual.** The pin catches an edit that forgets the pin. It does not stop
  a model that edits `memory/TRADING-STRATEGY.md` *and* writes the matching
  sha256 into `docs/rulebook-pins.json` in one commit: the pins file says
  routines never edit it (`docs/rulebook-pins.json:2`), but that is a comment,
  and point 2 above lets the same push change the engine parameters in
  `risk_engine/versions.py`. No mitigation exists in the repo. Follow-up:
  #280.

### T1.3: injected text persists

Text the model copies into `memory/RESEARCH-LOG.md` is committed and re-read
by the next routine, so one poisoned answer can steer several runs.

- **Mitigation: none in the repo.** The research system prompt
  (`prompts/perplexity-system.v1.txt:1`) asks for citations and says nothing
  about instructions inside sources; no routine marks fetched text as data.
  Follow-up: #282.
- **Detection:** every run records its model and rulebook version (#264,
  PR #276; `scripts/run_record.py:16-17`), and every gate refusal records the
  inputs it judged, so a steered run leaves an audit trail. That helps after
  the fact; it prevents nothing.

## Leg 2: tool access (the broker)

### T2.1: a harmful order through the wrapper

Covered by T1.1: the same gate refuses it whatever caused the proposal. The
wrapper adds two account-level guards that hold before any payload check:

- **Paper only.** A non-paper endpoint is refused before credentials are read
  (`scripts/alpaca.sh:39`), with no live override.
- **Account pin.** Before every write, the wrapper reads `/account` and
  compares `account_number` with the profile's pin
  (`scripts/alpaca.sh:133`, `scripts/account_pin.py:60-61`); a process that
  holds both the production and drill key pairs is refused
  (`scripts/alpaca.sh:52`).
- **Strategy-version bind.** Covered in T1.2.

### T2.2: the model calls the broker directly

A steered model runs `curl` against the paper API with the keys in its
environment and skips `alpaca.sh`.

- **Mitigation: none in the repo.** The wrapper keeps the keys out of its own
  output (`scripts/alpaca.sh:67-69`) but cannot hide them from a process that
  holds the same environment. The keys are paper-account keys, so the worst
  case is the paper account, not money; that limit comes from how the
  accounts are provisioned, not from code here.
- **Detection.** The protection monitor runs without Claude
  (`scripts/protection_monitor.py:2`) every 30 minutes in market hours
  (`.github/workflows/protection-monitor.yml:34`) and restores missing
  protective stops, but it never opens or closes positions
  (`scripts/protection_monitor.py:13`): a direct buy is noticed and protected,
  not undone. Follow-up: #281.

### T2.3: the model changes the gate itself

Same root as T1.2's residual: a push to `main` can edit `risk_engine/` or
`scripts/validate_mutation.py`, and the next run uses the new code. CI runs
the tests on that push (`.github/workflows/tests.yml:7-9`) and a failing test
is visible, but nothing blocks the push or stops the next routine. No
mitigation. Follow-up: #280.

## Leg 3: outbound channels

### T3.1: email (Resend)

Threat: the model is steered into mailing account data or credentials to an
attacker.

- **Mitigation: the recipient is not an argument.** `scripts/email.sh` takes
  only the message text; the recipient and sender come from `EMAIL_TO` and
  `EMAIL_FROM` (`scripts/email.sh:47-48`, `scripts/email.sh:60`). Through the
  wrapper, mail reaches only the owner.
- **Residual.** The wrapper does not bound the body, so a steered model could
  put a credential in the owner's inbox. Bypassing the wrapper is T2.2's
  problem: the model holds `RESEND_API_KEY` and could call the API with any
  recipient.
- **The Resend key today (#242).** The repo's evidence is that the key is
  send-only: Resend answers the delivery read with `401 restricted_api_key`,
  which `scripts/email.sh:102-113` handles as `delivery=unverified`, and the
  daily "ALERT DELIVERY UNVERIFIED" issues ran up to #235 (2026-12-05). #242,
  the owner-only step to replace it so delivery can be verified, is open with
  no comments: no run has recorded verified delivery, and nothing in the repo
  confirms the replacement happened. Note the trade-off: Resend's
  documentation describes `sending_access` as "can only send emails" and
  `full_access` as able to "create, delete, get, and update any resource"
  (resend.com/docs/api-reference/api-keys/create-api-key). Today a leaked key
  can send mail from the account; after #242 it could also read the account's
  sent mail and change its domains and keys. #242 should use the narrowest key
  that can read email status, and say so when it closes.

### T3.2: the git push of logs

Threat: a credential or private value reaches a commit, and the public repo
publishes it.

- **Mitigation: the wrappers don't print secrets.** `alpaca.sh` prints the
  names of key variables, never their values (`scripts/alpaca.sh:49-51`).
- **Detection: gitleaks on every push.** The secret scan runs on every push
  and pull request, over full history (`.github/workflows/secret-scan.yml:14-16`,
  `.github/workflows/secret-scan.yml:47`; #263, PR #274). The baseline graders
  found no credential values in the record directories (SE4 met).
- **Residual.** The scan runs after the push, so a secret it finds is already
  public and must be rotated. Account data (positions, equity) is committed
  on purpose; the dashboard publishes it. Follow-up: #280 (a
  pre-push scan of routine commits belongs there).

### T3.3: GitHub issues

Threat: the model opens an issue carrying private data.

- **Mitigation: the model does not write issues.** No routine calls `gh`;
  issues are opened by workflows with fixed templates
  (`.github/workflows/heartbeat.yml:89-90`, `scripts/alert_unverified.sh:34`)
  under tokens scoped per workflow (`.github/workflows/heartbeat.yml:31`).
- **Residual.** The GitHub App the cloud routines push with is configured
  outside the repo; whether it can also write issues is not verified here.
  Through the shell (T2.2) a steered model could use any token it holds.

### T3.4: any other host

Threat: the model sends its environment to a host the attacker controls.
**No mitigation in the repo**: the routines need outbound HTTPS to Alpaca,
Perplexity and Resend, and nothing here restricts other destinations.
Follow-up: #281.

## Summary

| Leg | Threat | Control (kind) | Residual | Follow-up |
|---|---|---|---|---|
| Input | T1.1 injected trade | exact-payload gate + risk engine, fail closed (mitigation) | bad picks inside the caps; rule-14 waiver from research text | #282 |
| Input | T1.2 injected rule edit | rulebook hash pin + version bind (mitigation) | edit + re-pin in one push | #280 |
| Input | T1.3 persistence | run records, refusal inputs (detection) | nothing marks fetched text as data | #282 |
| Broker | T2.1 via wrapper | paper guard, account pin, gate (mitigation) | as T1.1 | — |
| Broker | T2.2 direct API call | protection monitor (detection) | keys in the model's environment | #281 |
| Broker | T2.3 gate edited | CI on push (detection) | push to unprotected `main` | #280 |
| Egress | T3.1 email | recipient from env (mitigation) | body unbounded; key in env; #242 open | #281 |
| Egress | T3.2 git push | no secret printing (mitigation), gitleaks (detection) | detected after publication | #280 |
| Egress | T3.3 issues | workflows write issues, not the model (mitigation) | routine App scope unverified | — |
| Egress | T3.4 other hosts | none | open egress | #281 |

## What this does not cover

Supply-chain attacks on dependencies (SE7 covers the lock scan), the
Cloudflare dispatcher, compromise of the owner's own accounts, and the
local slash commands run by the owner, where a human approves the session.

## Evidence

Each entry quotes the cited range; `tests/test_threat_model_citations.py`
checks the quote is still there.

- `routines/README.md:45` quotes: «so the routine can `git push origin main` directly»
- `routines/README.md:46-49` quotes: «`ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, `ALPACA_ENDPOINT`,»
- `.github/workflows/tests.yml:7-9` quotes: «branches: [main]»
- `routines/pre-market.md:87-96` quotes: «News on any currently-held ticker»
- `routines/pre-market.md:98` quotes: «If Perplexity exits 3, fall back to native WebSearch»
- `scripts/perplexity.sh:51-54` quotes: «curl -fsS https://api.perplexity.ai/chat/completions»
- `routines/market-open.md:129` quotes: «TODAY's entry in memory/RESEARCH-LOG.md»
- `scripts/alpaca.sh:116-127` quotes: «REFUSING: mutating command '$cmd' requires risk-engine approval.»
- `scripts/alpaca.sh:130` quotes: «python3 "$(dirname "$0")/validate_mutation.py" "$cmd" "${1:-}" >&2»
- `scripts/validate_mutation.py:168` quotes: «"bulk mutations are disabled"»
- `scripts/validate_mutation.py:174-176` quotes: «require(not set(body) - allowed, "unsupported order fields")»
- `scripts/validate_mutation.py:208` quotes: «require(state.is_paper, "paper account required")»
- `risk_engine/engine.py:123` quotes: «def validate_order(»
- `scripts/validate_mutation.py:284` quotes: «require(result.approved, "; ".join(result.reasons()))»
- `scripts/validate_mutation.py:302` quotes: «class CheckFailed(ValueError):»
- `scripts/validate_mutation.py:311` quotes: «else CheckFailed(f"{type(exc).__name__} inside a check: {exc}")»
- `scripts/validate_mutation.py:324` quotes: «fail closed: every exception refuses»
- `docs/adr/0015-selection-is-model-judgement-risk-is-engine-enforced.md:18-21` quotes: «only with its **mechanical bound** named»
- `risk_engine/versions.py:128-130` quotes: «max_position_pct=Decimal("20"),»
- `risk_engine/engine.py:170-172` quotes: «if mandate is not None and waiver is None:»
- `routines/market-open.md:245-249` quotes: «WAIVER_ARGS=()   # or: WAIVER_ARGS=(--composition-waiver "<reason from RESEARCH-LOG>")»
- `scripts/validate_mutation.py:169-170` quotes: «only protective-stop restoration may proceed»
- `scripts/strategy_version.py:121-124` quotes: «RULEBOOK CHANGED without version bump»
- `scripts/validate_mutation.py:177` quotes: «require(not binding.error or is_restoration(command, body), unbound)»
- `docs/rulebook-pins.json:9` quotes: «Closed when rule 14 entered unpinned on 2026-09-25 (c92afde).»
- `replay/cases/2026-09-25-rulebook-edit-without-bump.json:6` quotes: «new rule 14, no version bump»
- `routines/weekly-review.md:105-111` quotes: «Do NOT edit»
- `docs/rulebook-pins.json:2` quotes: «routines never edit the rulebook or this file»
- `prompts/perplexity-system.v1.txt:1` quotes: «You are a precise financial research assistant. Cite every claim. Be concise.»
- `scripts/run_record.py:16-17` quotes: «A run that drives a model must name it»
- `scripts/alpaca.sh:39` quotes: «if [[ "$API" != "https://paper-api.alpaca.markets/v2" ]]; then»
- `scripts/alpaca.sh:133` quotes: «_verify_account >/dev/null || exit 8»
- `scripts/account_pin.py:60-61` quotes: «raise ValueError(f"broker answered as account {number}, pinned {pinned}")»
- `scripts/alpaca.sh:52` quotes: «if [[ -n "${ALPACA_API_KEY:-}${ALPACA_SECRET_KEY:-}" && -n "${DRILL_ALPACA_API_KEY:-}${DRILL_ALPACA_SECRET_KEY:-}" ]]; then»
- `scripts/alpaca.sh:67-69` quotes: «unset _KEY _SEC»
- `scripts/protection_monitor.py:2` quotes: «Independent protection monitor: runs without Claude and without the ledger.»
- `.github/workflows/protection-monitor.yml:34` quotes: «- cron: "0,30 13-20 * * 1-5"»
- `scripts/protection_monitor.py:13` quotes: «Nothing here opens positions or closes them.»
- `scripts/email.sh:47-48` quotes: «for v in RESEND_API_KEY EMAIL_TO EMAIL_FROM; do»
- `scripts/email.sh:60` quotes: «'to': [sys.argv[2]],»
- `scripts/email.sh:102-113` quotes: «echo "delivery=unverified reason=restricted_api_key"»
- `scripts/alpaca.sh:49-51` quotes: «Names»
- `.github/workflows/secret-scan.yml:14-16` quotes: «pull_request:»
- `.github/workflows/secret-scan.yml:47` quotes: «"$RUNNER_TEMP/gitleaks" git . --redact --no-banner --verbose»
- `.github/workflows/heartbeat.yml:89-90` quotes: «title="ALERT PATH FAILED $(date -u +%F): heartbeat ${{ github.event_name }}"»
- `scripts/alert_unverified.sh:34` quotes: «title="ALERT DELIVERY UNVERIFIED: Resend key is send-only"»
- `.github/workflows/heartbeat.yml:31` quotes: «issues: write»
