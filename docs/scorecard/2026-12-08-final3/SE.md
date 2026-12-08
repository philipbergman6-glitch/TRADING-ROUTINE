# SE: Security and secrets

Run `2026-12-08-final3` · SHA `38209e98c871b68d3ff4ba4ac87500264166fd7e` · rubric 1.0

**Merged grade: A**  (grade computed from criteria: Claude A, Codex D)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| SE1 | C | met | met | — | **met** |
| SE2 | C | met | unmet | met | **met** |
| SE3 | B | met | met | — | **met** |
| SE4 | B | met | met | — | **met** |
| SE5 | B | met | met | — | **met** |
| SE6 | A | met | met | — | **met** |
| SE7 | A | met | met | — | **met** |
| SE8 | A | met | met | — | **met** |

Raw grader output: [claude](SE-claude.json), [codex](SE-codex.json), [tiebreak](SE-tiebreak.json).

## SE1 (C): met

> No secrets in the tree or in history (output of a secret scanner over full history, or a pattern search if none is installed).

**claude: met.** I couldn't install gitleaks locally (the install was denied). Instead I used the CI gitleaks run on the graded SHA, which scanned the full history, plus my own full-history pattern search. Neither found a credential, and no .env file was ever committed.

- $ gh run view 48044336021 --json headSha,conclusion -> {"conclusion":"success","headSha":"38209e98c871b68d3ff4ba4ac87500264166fd7e"}; log: "1603 commits scanned." "no leaks found"
- $ git log --all -p \| grep -E '(AKIA[0-9A-Z]{16}\|PK[A-Z0-9]{18}\|re_[A-Za-z0-9]{8,}_[A-Za-z0-9]{8,}\|pplx-[A-Za-z0-9]{20,}\|sk-[A-Za-z0-9]{20,}\|ghp_...\|-----BEGIN ... PRIVATE KEY\|APCA-API-SECRET-KEY: *[A-Za-z0-9]{20,}\|(SECRET_KEY\|API_KEY)=[A-Za-z0-9/+]{16,})' -> only 6 hits, all the identifier 'recovery_store_unavailable_position_unprotected' (false positive)
- `$ git log --all --diff-filter=A --name-only \| grep -E '(^\|/)\.env($\|\.)' -> (no output)`

**codex: met.** The clone’s replacement ref maps the requested SHA to the checked-out HEAD. Gitleaks reported zero findings in the working tree and across all refs in the prepared clone.

- `$ git rev-parse refs/replace/38209e98c871b68d3ff4ba4ac87500264166fd7e HEAD → dda533494a504317523dcd4e685c547b49b1f68f dda533494a504317523dcd4e685c547b49b1f68f`
- $ gitleaks git --log-opts='--all --full-history -m' --redact --no-banner . → 1:06PM INF 1440 commits scanned. 1:06PM INF scanned ~12796656 bytes (12.80 MB) in 1.25s 1:06PM INF no leaks found
- `$ gitleaks dir --redact --no-banner . → 1:06PM INF no leaks found`

## SE2 (C): met

> Secrets come from the environment. A committed template lists variable names with no values, and the local secrets file is git-ignored.

**claude: met.** Secrets come from the environment, and the local .env and .env.* files are git-ignored. The template holds only placeholder values for secrets. It does include non-secret config values, among them the owner's real EMAIL_TO address, which is personal data but not a credential.

- `env.template:4-5@38209e98c871b68d3ff4ba4ac87500264166fd7e (ALPACA_API_KEY=<your_alpaca_api_key_here>, ALPACA_SECRET_KEY=your_alpaca_secret_key_here)`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env .env / .gitignore:2:.env.* .env.drill`
- `scripts/_env.sh:20-25@38209e98c871b68d3ff4ba4ac87500264166fd7e (process env wins; .env only fills unset vars)`
- `scripts/alpaca.sh:62-64@38209e98c871b68d3ff4ba4ac87500264166fd7e (keys read from ALPACA_API_KEY/ALPACA_SECRET_KEY env)`

**codex: unmet.** The loader honors environment variables, and Git ignores both local secrets files. Four credential fields in the committed template contain nonempty placeholders, so the template fails the rubric’s explicit empty-value requirement.

- `scripts/_env.sh:23@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ git check-ignore -v .env .env.drill → .gitignore:1:.env	.env .gitignore:2:.env.*	.env.drill`
- `$ git ls-files .env .env.drill env.template → env.template`
- $ rg -n '^(ALPACA_(API\|SECRET)_KEY\|RESEND_API_KEY\|PERPLEXITY_API_KEY)=.+' env.template → 5:ALPACA_API_KEY=<your_alpaca_api_key_here> 6:ALPACA_SECRET_KEY=your_alpaca_secret_key_here 21:PERPLEXITY_API_KEY=<your_perplexity_api_key_here> 25:RESEND_API_KEY=<enterithere>

**tiebreak: met.** Secrets are read from the process environment, with .env only filling unset variables. The committed env.template is the only tracked env file, and .env/.env.drill are git-ignored. The secret variables in the template hold only obvious placeholders like your_*_here and enterithere, with no credential values, so I read 'no values' as met. The non-empty placeholders are a literal-reading nit, not a leaked secret.

- scripts/_env.sh:20-25@38209e98c871b68d3ff4ba4ac87500264166fd7e (reads .env only for vars not already set: `[[ -n "${!key:-}" ]] && continue  # process env wins`, then `export`)
- `scripts/alpaca.sh:62-64@38209e98c871b68d3ff4ba4ac87500264166fd7e (keys taken from ${ALPACA_API_KEY}/${ALPACA_SECRET_KEY}, refuses with exit 6 if unset)`
- scripts/email.sh:47@38209e98c871b68d3ff4ba4ac87500264166fd7e (`for v in RESEND_API_KEY EMAIL_TO EMAIL_FROM; do` env check; used as `Bearer $RESEND_API_KEY` at :75)
- env.template:5-6,21,25@38209e98c871b68d3ff4ba4ac87500264166fd7e (ALPACA_API_KEY=<your_alpaca_api_key_here>, ALPACA_SECRET_KEY=your_alpaca_secret_key_here, PERPLEXITY_API_KEY=<your_perplexity_api_key_here>, RESEND_API_KEY=<enterithere>; drill keys at :12-13 are commented `=...`)
- `$ git ls-files .env .env.drill env.template -> env.template`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env	.env / .gitignore:2:.env.*	.env.drill`
- `$ git grep -nE '(re_[A-Za-z0-9]{20,}\|pplx-[A-Za-z0-9]{20,}\|PK[A-Z0-9]{18})' 38209e98c871b68d3ff4ba4ac87500264166fd7e -> (no output)`
- `$ git rev-parse HEAD^{tree} 38209e98c871b68d3ff4ba4ac87500264166fd7e^{tree} -> dc82300d… for both (working tree matches pinned SHA)`

## SE3 (B): met

> A secret scan runs automatically, in a pre-commit hook or in CI.

**claude: met.** Gitleaks runs in CI on every push and pull request, over the full history. The binary version is pinned and its checksum is verified.

- `.github/workflows/secret-scan.yml:14-17@38209e98c871b68d3ff4ba4ac87500264166fd7e (on: push, pull_request, workflow_dispatch)`
- `.github/workflows/secret-scan.yml:47@38209e98c871b68d3ff4ba4ac87500264166fd7e (gitleaks git . --redact)`
- `$ gh run list --workflow secret-scan.yml --limit 5 -> completed success ... secret-scan main push 48044336021`

**codex: met.** Pushes and pull requests trigger a full-history checkout, checksum verification of the scanner, and a Gitleaks scan with findings redacted.

- `.github/workflows/secret-scan.yml:15@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/secret-scan.yml:29@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/secret-scan.yml:42@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/secret-scan.yml:47@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## SE4 (B): met

> Committed logs and run records contain no credential values or authorization headers (pattern search over the record directories).

**claude: met.** The record directories (memory/, state/, data/, replay/, docs/audits) mention credential variable names but contain no credential values or authorization headers.

- $ grep -rnE -i '(APCA-API-(KEY-ID\|SECRET-KEY):\s*[A-Za-z0-9]{8,}\|authorization:\s*(bearer\|basic)\s+...\|PK[A-Z0-9]{16,}\|re_..._...\|pplx-...\|(api[_-]?key\|secret[_-]?key\|token\|password)"?\s*[:=]\s*"?[A-Za-z0-9/+_-]{16,})' memory state data docs/audits docs/dashboard docs/brain replay -> only docs/audits/2026-09-17/probes.py:60-61 "offline-placeholder"
- $ grep -noiE '.{0,50}(APCA\|authorization\|secret\|api_key).{0,50}' state/events.jsonl memory/TRADE-LOG.md -> only variable names, e.g. 'RESEND_API_KEY is send-only (restricted_api_key)'

**codex: met.** The pattern search returned no matching files across trading and research logs, run events, broker records, replay cases, and generated summaries.

- $ git grep -IilE '(authorization\|APCA-API-(KEY-ID\|SECRET-KEY)\|([[:alnum:]_]+_)?(API_KEY\|SECRET_KEY\|DATABASE_URL\|GH_TOKEN\|GITHUB_TOKEN))["[:space:]]*[:=]\|(bearer\|basic)[[:space:]]+[A-Za-z0-9_+/=-]{12,}\|(pplx-\|re_\|ghp_)[A-Za-z0-9_-]{16,}\|(PK\|AK)[A-Z0-9]{18}' HEAD -- memory state data/broker replay/cases docs/brain docs/dashboard/data.js; rc=$?; echo "git grep exit $rc" → git grep exit 1
- `$ gitleaks dir --redact --no-banner . → 1:06PM INF no leaks found`

## SE5 (B): met

> Broker access defaults to paper, and code refuses a live endpoint unless it is explicitly configured.

**claude: met.** Broker access defaults to paper, and the live endpoint is refused before credentials are checked. There is no live override at all, which is stricter than the criterion requires. The Python broker paths also check for the paper endpoint.

- `scripts/alpaca.sh:31@38209e98c871b68d3ff4ba4ac87500264166fd7e (API defaults to https://paper-api.alpaca.markets/v2)`
- `scripts/alpaca.sh:39-43@38209e98c871b68d3ff4ba4ac87500264166fd7e (exact-match paper check, exit 4)`
- $ env -i ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account -> 'REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2).' exit=4
- `tests/test_audit_regressions.py:92@38209e98c871b68d3ff4ba4ac87500264166fd7e (test_paper_endpoint_requires_exact_host)`
- `scripts/heartbeat.py:294-296@38209e98c871b68d3ff4ba4ac87500264166fd7e; scripts/validate_order.py:278-279@38209e98c871b68d3ff4ba4ac87500264166fd7e`

**codex: met.** The trading wrapper defaults to the exact paper URL and rejected the live URL with exit 4 before any request. The separate read-only heartbeat also rejects the live URL, though its paper-host check uses a prefix comparison.

- `scripts/alpaca.sh:31@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:39@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/heartbeat.py:295@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- $ env -i PATH="$PATH" ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account → REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported.

## SE6 (A): met

> A written threat analysis covers the LLM's exposure: untrusted input (web, news), tool access (broker) and outbound channels (email), with a mitigation for each leg.

**claude: met.** All three legs are covered, each with at least one mitigation, and I checked several of the cited code locations. The document openly says some sub-threats are unmitigated: direct curl calls with the keys (T2.2) and open egress to other hosts (T3.4).

- `docs/THREAT-MODEL.md:41@38209e98c871b68d3ff4ba4ac87500264166fd7e (Leg 1: untrusted input; T1.1 mitigation: exact-payload gate + risk engine, fail closed)`
- `docs/THREAT-MODEL.md:128@38209e98c871b68d3ff4ba4ac87500264166fd7e (Leg 2: broker; paper guard, account pin, version binding)`
- `docs/THREAT-MODEL.md:184-205@38209e98c871b68d3ff4ba4ac87500264166fd7e (Leg 3: outbound; email mitigated by send-only key, git push by gitleaks)`
- `README.md:290@38209e98c871b68d3ff4ba4ac87500264166fd7e links docs/THREAT-MODEL.md`
- `scripts/alpaca.sh:39 and :130-133@38209e98c871b68d3ff4ba4ac87500264166fd7e (cited mitigations exist: paper guard, validate_mutation, _verify_account)`

**codex: met.** The analysis traces injected news to order revalidation, broker writes to an account-pin check, and outbound email to a configured recipient and restricted key. It also identifies the residual risk that a model with shell access can override the recipient.

- `docs/THREAT-MODEL.md:51@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/THREAT-MODEL.md:130@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `docs/THREAT-MODEL.md:186@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/validate_mutation.py:395@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alpaca.sh:133@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/email.sh:64@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `state/events.jsonl:16@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `$ pytest -q tests/test_broker_boundary.py::test_changed_quantity_never_reaches_post tests/test_threat_model_citations.py → 5 passed in 3.79s`

## SE7 (A): met

> A dependency vulnerability scan of the locked dependencies reports no known high or critical vulnerability, or the scan runs in CI.

**claude: met.** A pip-audit scan of every dependency locked in uv.lock (all extras, 18 packages) reports no known vulnerabilities. CI does not run a dependency scan.

- $ uv export --frozen --all-extras --no-hashes --no-emit-project -o /tmp/se-reqs.txt && uvx pip-audit --no-deps --disable-pip -r /tmp/se-reqs.txt -> 'No known vulnerabilities found'
- `pyproject.toml dependencies = [] ; optional ledger=psycopg[binary], dev=pytest,pytest-cov,ruff,mypy; dispatcher/package.json has no dependencies`

**codex: met.** OSV-Scanner checked all 18 registry packages in the lockfile against the local PyPI advisory database and exited successfully with zero findings.

- `$ osv-scanner --version → osv-scanner version: 2.7.1`
- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/private/tmp/trading-se-check.B8FWM7wG/db /private/tmp/trading-se-check.B8FWM7wG/osv-scanner scan source --offline --offline-vulnerabilities --lockfile uv.lock → Scanned /var/folders/dg/l8j2f3kx1s987yrws87fdqbh0000gn/T/trading-grading/clones/2026-12-08-final3-SE-codex/uv.lock file and found 18 packages
- `Same scan → Loaded PyPI local db from /private/tmp/trading-se-check.B8FWM7wG/db/osv-scalibr/PyPI/all.zip  No issues found`

## SE8 (A): met

> Every CI workflow declares an explicit least-privilege `permissions:` block.

**claude: met.** All 5 workflows declare a top-level permissions block. Each write scope matches something the workflow actually does: git push or issue creation.

- `.github/workflows/tests.yml:14-15@38209e98c871b68d3ff4ba4ac87500264166fd7e (contents: read)`
- `.github/workflows/secret-scan.yml:19-20@38209e98c871b68d3ff4ba4ac87500264166fd7e (contents: read)`
- `.github/workflows/heartbeat.yml:30-33@38209e98c871b68d3ff4ba4ac87500264166fd7e (contents: read, actions: read, issues: write — creates issues at :93-97)`
- `.github/workflows/dashboard.yml:24-25@38209e98c871b68d3ff4ba4ac87500264166fd7e (contents: write — pushes at :86)`
- `.github/workflows/protection-monitor.yml:51-53@38209e98c871b68d3ff4ba4ac87500264166fd7e (contents: write for state store, issues: write for alert issue)`

**codex: met.** All five workflows declare explicit permissions. Tests and secret scanning have read-only contents access, dashboard and monitor writes support Git pushes, and the monitoring workflows use their issue and Actions permissions for alerts and run-history checks.

- `.github/workflows/dashboard.yml:24@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/heartbeat.yml:30@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/protection-monitor.yml:51@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/secret-scan.yml:19@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/tests.yml:14@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `.github/workflows/dashboard.yml:86@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/state_store.py:302@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/heartbeat.py:327@38209e98c871b68d3ff4ba4ac87500264166fd7e`
- `scripts/alert_unverified.sh:69@38209e98c871b68d3ff4ba4ac87500264166fd7e`

## Top gaps (as reported by each grader)

**claude:**
- SE7 rests on a scan I ran here, not one in CI. Adding pip-audit over uv.lock as a CI job would keep it true as dependencies change.
- SE2: env.template carries the owner's real EMAIL_TO address. Replacing it with a placeholder would make the template names-only.
- SE6: the threat model says T2.2 (direct broker curl with the keys in the environment) and T3.4 (open egress) have no mitigation in the repo. Scoped credentials or an egress allowlist would close those legs fully.

**codex:**
- SE2 is the sole unmet criterion. Leave the four credential assignments empty in env.template. With one of two C criteria met, section 1 assigns D despite all B and A criteria passing.
