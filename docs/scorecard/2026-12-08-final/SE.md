# SE: Security and secrets

Run `2026-12-08-final` · SHA `31a76b79c6cc463cde1a710b2a61447d0b28ff03` · rubric 1.0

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

**claude: met.** gitleaks wasn't installed locally, and downloading it was denied, so I relied on the CI gitleaks full-history run at the graded SHA plus my own pattern search across all 1412 local commits. Neither found any secret.

- $ gh run view 48018312808 --json headSha,conclusion,workflowName -> {"conclusion":"success","headSha":"31a76b79c6cc463cde1a710b2a61447d0b28ff03","workflowName":"secret-scan"}
- `$ gh run view 48018312808 --log \| grep -iE 'commits scanned\|no leaks' -> "1577 commits scanned." / "no leaks found"`
- $ git log -p --all \| grep -nE 'AKIA..\|PK[A-Z0-9]{18}\|sk-..\|pplx-..\|re_.._..\|ghp_..\|github_pat_\|xox[bp]-\|BEGIN .*PRIVATE KEY\|(SECRET_KEY\|API_KEY\|_TOKEN)=[A-Za-z0-9/+]{16,}' \| grep -v 'your_\\|_here' -> only 3 hits, all pattern literals (setup.sh prefix check `github_pat_*`, a test regex `(github_pat_\|ghp_)\w+`), no credential values
- `$ git log --all --format=%H -- .env .env.drill \| wc -l -> 0`

**codex: met.** Gitleaks 8.30.1 found no secrets in the working tree or across all refs in the prepared clone.

- `$ git rev-parse --is-shallow-repository → false`
- $ /tmp/grader-gitleaks.uBC0mB79/gitleaks git . --log-opts='--all --full-history --diff-merges=first-parent' --redact --no-banner → 10:31AM INF 1407 commits scanned. 10:31AM INF scanned ~9778074 bytes (9.78 MB) in 1.27s 10:31AM INF no leaks found
- `$ /tmp/grader-gitleaks.uBC0mB79/gitleaks dir . --redact --no-banner → 10:29AM INF no leaks found`

## SE2 (C): met

> Secrets come from the environment. A committed template lists variable names with no values, and the local secrets file is git-ignored.

**claude: met.** Secrets come from the environment, and .env and .env.drill are git-ignored. The template has only placeholders for the secrets ('your_..._here', 'enterithere'). Weak point: it also commits non-secret real values, a personal EMAIL_TO address and the endpoint URLs.

- `env.template:3-6@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (ALPACA_API_KEY=<your_alpaca_api_key_here>, ALPACA_SECRET_KEY=your_alpaca_secret_key_here)`
- `scripts/_env.sh:20-26@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (process env wins; .env only fills unset vars)`
- `scripts/alpaca.sh:60-66@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (keys read from ALPACA_API_KEY/ALPACA_SECRET_KEY env)`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env .env / .gitignore:2:.env.* .env.drill`

**codex: unmet.** The wrappers read credentials from the environment, and Git ignores both local secrets files. The template assigns nonempty placeholders to four secret variables, so it misses the explicit requirement to list names with no values.

- `scripts/_env.sh:23@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `$ git check-ignore -v .env .env.drill → .gitignore:1:.env	.env .gitignore:2:.env.*	.env.drill`
- `env.template:5@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `env.template:6@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `env.template:21@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `env.template:25@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

**tiebreak: met.** Secrets are read from the process environment, which wins over .env: _env.sh fills only variables that are unset, alpaca.sh reads ALPACA_API_KEY/ALPACA_SECRET_KEY, and email.sh checks RESEND_API_KEY. The template is committed. Every credential variable in it (ALPACA_API_KEY, ALPACA_SECRET_KEY, PERPLEXITY_API_KEY, RESEND_API_KEY, the DRILL_* pair, DATABASE_URL) is either an obvious placeholder, '...', or empty, so no real credential is committed. The local secrets files .env and .env.drill are git-ignored, and none is tracked. I read 'no values' as 'no real secret values': placeholder text carries no credential. A literal reading that forbids any right-hand side would fail lines 5, 6, 21 and 25. The non-secret config values in the template (endpoints, model, STRATEGY_VERSION, EMAIL_FROM) are not secrets, so they don't count against it. Side note: env.template:26 commits a personal email address as EMAIL_TO. That is not a credential, but it is PII. The checked-out HEAD is 13fcbd0, so I read every file at 31a76b7 with git show; `git diff --stat 31a76b7 13fcbd0` was empty, so the two trees are identical.

- scripts/_env.sh:20-26@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (loads .env only for keys not already set: `[[ -n "${!key:-}" ]] && continue  # process env wins`)
- scripts/alpaca.sh:62-64@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (`_KEY="$ALPACA_API_KEY"; _SEC="$ALPACA_SECRET_KEY"`, refuses with exit 6 if unset)
- scripts/email.sh:47@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (`for v in RESEND_API_KEY EMAIL_TO EMAIL_FROM; do` checks the env vars)
- `env.template:5@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (ALPACA_API_KEY=<your_alpaca_api_key_here>)`
- `env.template:6@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (ALPACA_SECRET_KEY=your_alpaca_secret_key_here)`
- `env.template:21@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (PERPLEXITY_API_KEY=<your_perplexity_api_key_here>)`
- `env.template:25@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (RESEND_API_KEY=<enterithere>)`
- `env.template:12-13@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (DRILL_ALPACA_API_KEY=... / DRILL_ALPACA_SECRET_KEY=..., commented out)`
- `env.template:34@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (DATABASE_URL= empty)`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env	.env / .gitignore:2:.env.*	.env.drill`
- `$ git ls-tree -r --name-only 31a76b79c6cc463cde1a710b2a61447d0b28ff03 \| grep -E '(^\|/)\.env' -> (no output; no .env file is tracked)`

## SE3 (B): met

> A secret scan runs automatically, in a pre-commit hook or in CI.

**claude: met.** gitleaks is checksum-pinned and scans full history on every push and pull request in CI.

- `.github/workflows/secret-scan.yml:14-17@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (on: push, pull_request, workflow_dispatch)`
- `.github/workflows/secret-scan.yml:47@31a76b79c6cc463cde1a710b2a61447d0b28ff03 ("$RUNNER_TEMP/gitleaks" git . --redact --no-banner --verbose)`
- `$ gh run list --workflow secret-scan.yml -> completed success ... secret-scan main push 48018312808 2026-12-08T08:18:20Z`

**codex: met.** Pushes and pull requests trigger a full-depth checkout followed by a Gitleaks scan.

- `.github/workflows/secret-scan.yml:15@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/secret-scan.yml:16@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/secret-scan.yml:29@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/secret-scan.yml:47@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## SE4 (B): met

> Committed logs and run records contain no credential values or authorization headers (pattern search over the record directories).

**claude: met.** I searched every record directory (memory, state, data, replay, audits, dashboard). The records name variables but never contain a value or an authorization header.

- $ git grep -nIE 'APCA-API-(KEY-ID\|SECRET-KEY): *[A-Za-z0-9]{8,}\|Authorization: *(Bearer\|Basic\|token) +[A-Za-z0-9._-]{12,}\|PK[A-Z0-9]{18}\|re_[A-Za-z0-9]{8,}_\|pplx-[A-Za-z0-9]{10,}\|github_pat_[A-Za-z0-9]\|ghp_[A-Za-z0-9]{20}' -- memory logs state data replay docs/audits docs/dashboard -> (no output)
- $ git grep -nIiE 'authorization\|api[-_]?key\|secret[-_]?key\|bearer\|x-api-key\|password' -- memory state data replay docs/audits docs/dashboard -> only variable names (e.g. memory/TRADE-LOG.md:3815 'All six required vars set (ALPACA_API_KEY, ALPACA_SECRET_KEY, ...)') and docs/audits/2026-09-17/probes.py:60-61 'offline-placeholder'

**codex: met.** The pattern search found zero tracked record files containing authorization headers, credential assignments, or recognizable token values. Its scope included the trade and research logs, weekly reviews, and run events.

- $ git grep -IilE 'authorization["[:space:]]*:\|apca-api-(key-id\|secret-key)["[:space:]]*:\|bearer[[:space:]]+[[:alnum:]]\|(api_key\|secret_key\|gh_token\|database_url)["[:space:]]*[:=][[:space:]]*[^[:space:]]\|(pplx-\|re_\|sk-\|gh[pousr]_)[[:alnum:]_-]{16,}' -- memory state data replay docs/brain docs/dashboard \| wc -l → 0

## SE5 (B): met

> Broker access defaults to paper, and code refuses a live endpoint unless it is explicitly configured.

**claude: met.** Broker access defaults to paper, and a live endpoint is refused unconditionally (there is no live override at all). The only direct broker HTTP call outside alpaca.sh is heartbeat.py, and it also refuses anything but paper.

- `scripts/alpaca.sh:31@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (API defaults to https://paper-api.alpaca.markets/v2)`
- `scripts/alpaca.sh:39-43@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (non-paper endpoint -> exit 4, before credentials)`
- `scripts/heartbeat.py:245-247@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (refuses non-paper endpoint, empty default refuses)`
- $ env -i ... ALPACA_ENDPOINT=https://api.alpaca.markets/v2 ALPACA_API_KEY=x ALPACA_SECRET_KEY=y bash scripts/alpaca.sh account -> 'REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2).' exit=4

**codex: met.** The trading wrapper defaults to the exact paper URL and exited 4 before any HTTP request when given the live URL. The separate calendar workflow supplies the paper URL explicitly and its reader checks the paper-host prefix.

- `scripts/alpaca.sh:31@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:39@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- $ env -i PATH="$PATH" ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account → REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2).
- `.github/workflows/heartbeat.yml:42@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/heartbeat.py:246@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## SE6 (A): met

> A written threat analysis covers the LLM's exposure: untrusted input (web, news), tool access (broker) and outbound channels (email), with a mitigation for each leg.

**claude: met.** The threat analysis covers all three legs and names at least one mitigation for each, and I confirmed the cited mitigation code exists. It honestly lists sub-threats that have no code mitigation (T2.2 direct API calls, T3.1 email recipient override via environment).

- docs/THREAT-MODEL.md:41-126@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (Leg 1 untrusted input: Perplexity/WebSearch; mitigation exact-payload gate + risk engine, rulebook hash pin)
- `docs/THREAT-MODEL.md:128-182@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (Leg 2 broker: paper guard, account pin, gate)`
- `docs/THREAT-MODEL.md:184-251@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (Leg 3 outbound: email send-only key, git push gitleaks, issues written by workflows)`
- `scripts/alpaca.sh:116-133@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (cited gate exists: ALPACA_RISK_OK, validate_mutation.py, _verify_account)`
- `$ uv run --frozen pytest -q tests/test_threat_model_citations.py -> 4 passed`
- `README.md:285@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (links docs/THREAT-MODEL.md)`

**codex: met.** The analysis covers trades induced by untrusted news, broker tool access, and outbound email. The order gate requires engine approval, broker writes check the account pin, and a run recorded the restricted email key’s 401 on a delivery read. The analysis also identifies the remaining email-egress risk.

- `docs/THREAT-MODEL.md:41@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/validate_mutation.py:384@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/THREAT-MODEL.md:128@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/alpaca.sh:133@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `docs/THREAT-MODEL.md:201@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/email.sh:102@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `state/events.jsonl:32@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## SE7 (A): met

> A dependency vulnerability scan of the locked dependencies reports no known high or critical vulnerability, or the scan runs in CI.

**claude: met.** The scan does not run in CI (grep for audit/osv/vuln in workflows found nothing), but a local pip-audit of the locked dependencies reports no known vulnerabilities, which meets the first branch of the criterion.

- $ uv export --frozen --all-extras --no-hashes --no-emit-project -o req.txt; uvx pip-audit -r req.txt --no-deps --disable-pip -> 'No known vulnerabilities found' (18 locked packages incl. psycopg 3.3.4, pytest 9.1.1, mypy 2.4.1, ruff 0.17.6)

**codex: met.** OSV-Scanner 2.7.1 checked all 18 locked third-party packages against its local PyPI vulnerability database and exited successfully.

- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/tmp/graded-osv.8g81T1rJ/db /tmp/graded-osv.8g81T1rJ/osv-scanner scan source --offline -L uv.lock → Scanned /var/folders/dg/l8j2f3kx1s987yrws87fdqbh0000gn/T/trading-grading/clones/2026-12-08-final-SE-codex/uv.lock file and found 18 packages
- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/tmp/graded-osv.8g81T1rJ/db /tmp/graded-osv.8g81T1rJ/osv-scanner scan source --offline -L uv.lock → Loaded PyPI local db from /tmp/graded-osv.8g81T1rJ/db/osv-scalibr/PyPI/all.zip  No issues found

## SE8 (A): met

> Every CI workflow declares an explicit least-privilege `permissions:` block.

**claude: met.** All 5 workflows declare an explicit top-level permissions block. Each write scope matches a write the workflow actually performs (pushing to main, creating issues).

- `.github/workflows/tests.yml:14-15@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (contents: read)`
- `.github/workflows/secret-scan.yml:19-20@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (contents: read)`
- .github/workflows/heartbeat.yml:28-31@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (contents: read, actions: read, issues: write; uses gh issue create/comment at :91-95)
- .github/workflows/protection-monitor.yml:51-53@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (contents: write for state-store push per scripts/state_store.py:2, issues: write for scripts/alert_unverified.sh)
- `.github/workflows/dashboard.yml:24-25@31a76b79c6cc463cde1a710b2a61447d0b28ff03 (contents: write; git push origin HEAD:main at :86)`

**codex: met.** All five workflows declare explicit permissions. Tests and secret scanning use contents read, the dashboard writes generated files, the heartbeat reads workflow runs and writes alert issues, and the protection monitor writes run records and alert issues.

- `.github/workflows/dashboard.yml:24@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/dashboard.yml:86@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/heartbeat.yml:28@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/heartbeat.py:278@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/heartbeat.yml:95@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/protection-monitor.yml:51@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/protection-monitor.yml:102@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `scripts/state_store.py:302@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/secret-scan.yml:19@31a76b79c6cc463cde1a710b2a61447d0b28ff03`
- `.github/workflows/tests.yml:14@31a76b79c6cc463cde1a710b2a61447d0b28ff03`

## Top gaps (as reported by each grader)

**claude:**
- SE7 rests only on a grader-run pip-audit. Adding a pip-audit or osv-scanner job over uv.lock in CI would keep it met if a vulnerability appears later.
- SE2 is borderline: env.template commits real non-secret values (a personal EMAIL_TO address and endpoint URLs). Making every value empty or a placeholder would meet 'names with no values' strictly.
- SE1 depends on the CI gitleaks run. A pre-commit gitleaks hook would catch a leaked secret before it reaches published history, which the threat model (T3.2) admits CI does not.

**codex:**
- SE2 is the only unmet criterion. Leave the credential assignments in env.template empty, such as RESEND_API_KEY=. With that C-bar criterion met, all eight criteria would pass.
