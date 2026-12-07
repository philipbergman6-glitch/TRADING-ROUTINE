# SE: Security and secrets

Run `2026-12-07-final` · SHA `0017cfe5410be1bf2b587a163c5a440146e5fae4` · rubric 1.0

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

**claude: met.** A pattern search over every diff in all 1,354 commits found only false positives. No .env file was ever added to history.

- `$ which gitleaks trufflehog detect-secrets -> not found (no scanner installed; pattern search used)`
- `$ git rev-list --all \| wc -l -> 1354`
- $ git log --all -p \| grep -nE '(AKIA[0-9A-Z]{16}\|PK[A-Z0-9]{18}\|sk-[A-Za-z0-9]{20,}\|pplx-[A-Za-z0-9]{20,}\|re_[A-Za-z0-9]{8,}_[A-Za-z0-9]{8,}\|ghp_[A-Za-z0-9]{30,}\|-----BEGIN [A-Z ]*PRIVATE KEY\|xox[bp]-)' -> only false positives: 'recovery_store_unavailable_position_unprotected' (PK match inside UNPROTECTED) and earlier scorecard JSON quoting the same regex
- $ git log --all -p \| grep -nE "^\+.*(TOKEN\|PASSWORD\|PASS\|APCA_API_SECRET_KEY)\s*[=:]\s*[\"']?[A-Za-z0-9/+_-]{16,}" \| grep -viE 'your_\|_here\|placeholder\|example\|\$\{\|\$\(\|secrets\.' -> (no output)
- `$ git log --all --diff-filter=A --name-only --format= \| grep -E '(^\|/)\.env' -> (no output)`

**codex: met.** Gitleaks found no secrets in the working tree or the full reachable history, including merge diffs.

- `$ git rev-parse --is-shallow-repository -> false`
- `$ /private/tmp/se-audit.PIDE8d64/gitleaks git . --log-opts='--all --full-history -m' --redact --no-banner -> 10:39AM INF no leaks found`
- `$ /private/tmp/se-audit.PIDE8d64/gitleaks dir . --redact --no-banner -> 10:38AM INF no leaks found`

## SE2 (C): met

> Secrets come from the environment. A committed template lists variable names with no values, and the local secrets file is git-ignored.

**claude: met.** Credentials come from the process environment, which overrides a git-ignored .env. CI reads them from secrets. The template has placeholders only for every secret. It does commit a real personal address in EMAIL_TO, which is not a credential.

- `scripts/_env.sh:20-25@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:62-64@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:5-6@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:21@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:25@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.gitignore:1-3@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env .env / .gitignore:2:.env.* .env.drill`
- `.github/workflows/protection-monitor.yml:60-66@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**codex: unmet.** The wrappers consume environment variables, and Git ignores both local secrets files. The committed template assigns nonempty placeholders to both Alpaca keys, the Perplexity key and the Resend key, so it fails the rubric’s empty-value requirement.

- `scripts/_env.sh:23@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:64@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env	.env .gitignore:2:.env.*	.env.drill`
- `env.template:5@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:21@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:25@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**tiebreak: met.** Credentials are read from process env (process env wins over an optional .env; CI injects them from secrets), .env and .env.* are git-ignored and untracked, and env.template is committed. Its secret variables hold only obvious placeholders (your_alpaca_api_key_here, enterithere), not credential values. I read 'no values' as 'no secret values', so this is met; the non-secret config defaults are fine, though EMAIL_TO holds a real personal address.

- `scripts/_env.sh:20-25@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:62-64@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/email.sh:47-48@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/protection-monitor.yml:59-67@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:5-6@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:21@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `env.template:25@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.gitignore:1-3@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ git check-ignore -v .env .env.drill -> .gitignore:1:.env	.env / .gitignore:2:.env.*	.env.drill`
- `$ git ls-files \| grep -i env -> env.template / scripts/_env.sh`

## SE3 (B): met

> A secret scan runs automatically, in a pre-commit hook or in CI.

**claude: met.** gitleaks 8.30.1, checksum-verified, scans the full history (fetch-depth 0) on every push, pull request and manual dispatch.

- `.github/workflows/secret-scan.yml:14-17@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:27-29@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:44-47@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**codex: met.** Pushes and pull requests trigger a workflow that fetches full history and runs Gitleaks.

- `.github/workflows/secret-scan.yml:15@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:16@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:29@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:47@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## SE4 (B): met

> Committed logs and run records contain no credential values or authorization headers (pattern search over the record directories).

**claude: met.** The record directories (memory/, state/, data/, replay/, docs/audits, docs/dashboard, docs/brain) contain no credential values and no authorization headers. Mentions name variables only.

- $ grep -rnIE 'Bearer [A-Za-z0-9._-]{10,}\|APCA-API-(KEY-ID\|SECRET-KEY): ?[A-Za-z0-9]\|\b(PK\|AK\|CK)[A-Z0-9]{18}\b\|re_[A-Za-z0-9]{8,}_[A-Za-z0-9]{8,}\|pplx-[A-Za-z0-9]{20,}\|sk-[A-Za-z0-9_-]{20,}\|ghp_[A-Za-z0-9]{20,}\|github_pat_[A-Za-z0-9_]{20,}\|(KEY\|SECRET\|TOKEN)=[A-Za-z0-9/+]{16,}' memory state data replay docs/audits docs/dashboard docs/brain -> (no output)
- $ grep -rnIiE '(authorization\|bearer\|APCA-API-(KEY\|SECRET)\|api[_-]?key\|secret[_-]?key)' memory state data replay -> hits only name variables, e.g. state/events.jsonl:16 'RESEND_API_KEY is send-only (restricted_api_key)', memory/TRADE-LOG.md:3815 'All six required vars set (ALPACA_API_KEY, ...)'

**codex: met.** The committed logs, run records, broker snapshots, replay cases and generated views had zero matches for authorization headers, credential assignments or provider token patterns.

- $ git grep -i -l -E 'authorization["[:space:]]*:\|apca-api-(key-id\|secret-key)["[:space:]]*:\|bearer[[:space:]]+[[:alnum:]._-]{8,}\|(api_key\|secret_key\|database_url\|password\|access_token)["[:space:]]*[:=]["[:space:]]*[[:alnum:]_./+:-]{8,}\|(pplx-\|re_\|github_pat_\|gh[pousr]_)[[:alnum:]_]{20,}\|[AP]K[A-Z0-9]{18}' HEAD -- memory state data/broker replay/cases docs/brain docs/dashboard/data.js; echo "git grep exit=$?" -> git grep exit=1

## SE5 (B): met

> Broker access defaults to paper, and code refuses a live endpoint unless it is explicitly configured.

**claude: met.** The endpoint defaults to paper. Any other endpoint is refused before credentials are used, with no live override, which is stricter than the criterion requires. heartbeat.py also refuses a non-paper endpoint.

- `scripts/alpaca.sh:31@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:39-43@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/heartbeat.py:245-247@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/validate_order.py:246-247@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH=$PATH HOME=/tmp/nohome ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account -> 'REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported.' exit=4

**codex: met.** The trading wrapper defaults to the paper URL. Explicitly supplying the live URL produced exit 4 before any credential lookup or HTTP request.

- `scripts/alpaca.sh:31@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:39@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- $ env -i PATH=/usr/bin:/bin ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account; echo "wrapper exit=$?" -> REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported. wrapper exit=4

## SE6 (A): met

> A written threat analysis covers the LLM's exposure: untrusted input (web, news), tool access (broker) and outbound channels (email), with a mitigation for each leg.

**claude: met.** The document covers all three legs, each with at least one mitigation: untrusted input (exact-payload gate and risk engine), broker (paper guard, account pin) and email (send-only key). I checked the cited code and it matches (set -euo pipefail plus validate_mutation before the account check). Residual gaps are stated openly: direct curl and env override of EMAIL_TO.

- `docs/THREAT-MODEL.md:41-126@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/THREAT-MODEL.md:128-182@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/THREAT-MODEL.md:184-251@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/THREAT-MODEL.md:253-266@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:122-133@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alpaca.sh:4@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/email.sh:47-60@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**codex: met.** The analysis covers injected news steering an order, broker tool access and email egress. Exact-payload tests and the account-pin check verify the trading controls, while a recorded restricted-key response supports the email mitigation’s narrower claim that the send-only key limits account access.

- `docs/THREAT-MODEL.md:41@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/THREAT-MODEL.md:128@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `docs/THREAT-MODEL.md:201@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `$ pytest -q -p no:cacheprovider tests/test_mutation_validation.py::test_changed_payload_cannot_reuse_an_approval -> 6 passed in 0.11s`
- `scripts/alpaca.sh:133@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/account_pin.py:61@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/email.sh:102@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `state/events.jsonl:162@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## SE7 (A): met

> A dependency vulnerability scan of the locked dependencies reports no known high or critical vulnerability, or the scan runs in CI.

**claude: met.** pip-audit over every package locked in uv.lock, all extras included, reports no known vulnerabilities. The dispatcher declares no npm dependencies. No dependency scan runs in CI, so this rests on the local scan.

- $ uv export --frozen --all-extras --format requirements-txt --no-hashes > /tmp/se-reqs.txt (18 pinned packages, e.g. psycopg==3.3.4, pytest==9.1.1, mypy==2.4.1)
- `$ uvx pip-audit -r /tmp/se-reqs2.txt --no-deps --disable-pip --progress-spinner off -> 'No known vulnerabilities found'`
- `dispatcher/package.json:1-5@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**codex: met.** OSV-Scanner checked all 18 locked dependencies against the cached PyPI advisory database and reported no known vulnerability.

- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/private/tmp/se-audit.PIDE8d64/osvdb XDG_CACHE_HOME=/private/tmp/se-audit.PIDE8d64/osvdb /private/tmp/se-audit.PIDE8d64/osv-scanner scan source --offline --offline-vulnerabilities --lockfile=uv.lock -> Loaded PyPI local db from /private/tmp/se-audit.PIDE8d64/osvdb/osv-scanner/PyPI/all.zip No issues found

## SE8 (A): met

> Every CI workflow declares an explicit least-privilege `permissions:` block.

**claude: met.** All 5 workflows declare top-level permissions. Write scopes are used only where needed: dashboard pushes commits, protection-monitor pushes the state store and opens issues, heartbeat opens issues. Read-only workflows get contents: read.

- `.github/workflows/tests.yml:14-15@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:19-20@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:28-31@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/dashboard.yml:24-25@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/dashboard.yml:85-86@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/protection-monitor.yml:51-53@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/state_store.py:302@0017cfe5410be1bf2b587a163c5a440146e5fae4`

**codex: met.** All five workflows declare permissions. Tests and secret scanning only read contents, dashboard publication needs contents write, heartbeat reads workflow runs and opens issues, and the protection monitor pushes run records and opens delivery issues.

- `.github/workflows/tests.yml:14@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/secret-scan.yml:19@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/dashboard.yml:24@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/dashboard.yml:86@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:28@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/heartbeat.py:278@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/heartbeat.yml:95@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `.github/workflows/protection-monitor.yml:51@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/state_store.py:302@0017cfe5410be1bf2b587a163c5a440146e5fae4`
- `scripts/alert_unverified.sh:87@0017cfe5410be1bf2b587a163c5a440146e5fae4`

## Top gaps (as reported by each grader)

**claude:**
- SE7 holds only because of a local scan, and no dependency audit runs in CI. Adding pip-audit (or osv-scanner) over uv.lock to tests.yml would keep it met as dependencies change.
- SE2: env.template commits a real personal email address as the EMAIL_TO value. Replacing it with a placeholder would make the template names-only.
- SE6 residuals: the threat model records no in-repo mitigation for direct broker curl (T2.2), env-overridable email recipient and host (T3.1), or open egress (T3.4). Pinning RESEND_API_BASE and EMAIL_TO, or using egress controls, would close those.

**codex:**
- SE2 is the only unmet criterion. Leave variable assignments empty in env.template and move example values into comments. With only one of two C criteria met, section 1 caps the current grade at D.
