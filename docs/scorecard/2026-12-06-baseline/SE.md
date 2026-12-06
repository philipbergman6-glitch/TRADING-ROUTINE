# SE: Security and secrets

Run `2026-12-06-baseline` · SHA `8d548a53cd20ce6a3aa08e2deae1350e0db675ff` · rubric 1.0

**Merged grade: B-**  (grade computed from criteria: Claude B-, Codex F)

| ID | Bar | Claude | Codex | Tie-break | Merged |
|---|---|---|---|---|---|
| SE1 | C | met | unmet | met | **met** |
| SE2 | C | met | unmet | met | **met** |
| SE3 | B | unmet | unmet | — | **unmet** |
| SE4 | B | met | met | — | **met** |
| SE5 | B | met | met | — | **met** |
| SE6 | A | unmet | unmet | — | **unmet** |
| SE7 | A | met | met | — | **met** |
| SE8 | A | unmet | unmet | — | **unmet** |

Raw grader output: [claude](SE-claude.json), [codex](SE-codex.json), [tiebreak](SE-tiebreak.json).

## SE1 (C): met

> No secrets in the tree or in history (output of a secret scanner over full history, or a pattern search if none is installed).

**claude: met.** A pattern search over all 1270 commits of full history found no credential values. The only matches were string literals and guard code.

- $ which gitleaks trufflehog detect-secrets -> 'gitleaks not found' 'trufflehog not found' 'detect-secrets not found' (no scanner installed, so a pattern search was used)
- $ git log --all -p \| grep -nE '(AKIA[0-9A-Z]{16}\|PK[A-Z0-9]{18}\|AK[A-Z0-9]{18}\|re_..._...\|pplx-...\|sk-...\|ghp_...\|github_pat_\|xox[bp]-\|-----BEGIN [A-Z ]*PRIVATE KEY\|(API_KEY\|SECRET_KEY\|SECRET\|TOKEN\|PASSWORD)\s*[=:]\s*...{16,})' \| grep -viE 'your_\|_here\|placeholder\|example\|\$\{\|\$\(\|secrets\.' -> 5 hits, all false positives: '"recovery_store_unavailable_position_unprotected"', '[[ "$GH_DISPATCH_TOKEN" == github_pat_* ]]', 'assert not re.search(r"(github_pat_\|ghp_)\w+", text)'
- `$ git log --all --diff-filter=A --name-only --format= \| grep -E '(^\|/)\.env($\|\.)' -> (no output): no .env file was ever committed`

**codex: unmet.** Gitleaks reported no findings across history. Compose nevertheless supplies a hardcoded password to the persistent local Postgres service and publishes its port, so the committed value serves as a working credential when that database is initialized.

- `$ gitleaks git --log-opts='--all --full-history -m' --redact=100 --no-banner . → 12:01PM INF no leaks found`
- `docker-compose.yml:13@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docker-compose.yml:18@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `docker-compose.yml:20@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: met.** No secret scanner is installed, so I ran pattern searches over the full history of all refs. Every hit was a false positive: a placeholder, a test fixture, or the local dev Postgres credential trading/trading. No .env file was ever added to history. I could not verify evidence list 2's gitleaks output in this clone.

- $ which gitleaks trufflehog detect-secrets -> 'gitleaks not found' 'trufflehog not found' 'detect-secrets not found' (no scanner installed in this clone, so I could not reproduce evidence list 2's gitleaks run and used a pattern search instead)
- $ git log --all -p \| grep -nE '(AKIA[0-9A-Z]{16}\|PK[A-Z0-9]{18}\|AK[A-Z0-9]{18}\|re_[A-Za-z0-9]{8,}_[A-Za-z0-9]{8,}\|pplx-[A-Za-z0-9]{20,}\|sk-[A-Za-z0-9_-]{20,}\|ghp_[A-Za-z0-9]{20,}\|github_pat_\|xox[bp]-\|-----BEGIN [A-Z ]*PRIVATE KEY\|(API_KEY\|SECRET_KEY\|SECRET\|TOKEN\|PASSWORD)\s*[=:]\s*["']?[A-Za-z0-9/+_-]{16,})' \| grep -viE 'your_\|_here\|placeholder\|example\|\$\{\|\$\(\|secrets\.' -> 5 hits over 1270 commits, all false positives: '"recovery_store_unavailable_position_unprotected"', '[[ "$GH_DISPATCH_TOKEN" == github_pat_* ]]', 'warn "that is not a fine-grained token (expected github_pat_…)"', 'assert not re.search(r"(github_pat_\|ghp_)\w+", text)'
- $ git log --all -p \| grep -nE '^[+-]\s*(export )?[A-Z_]*(API_KEY\|SECRET_KEY\|SECRET\|TOKEN\|PASSWORD)\s*=\s*\S' (deduplicated) -> only placeholders and test fixtures: 'ALPACA_API_KEY=<your_alpaca_api_key_here>', 'PERPLEXITY_API_KEY=<your_perplexity_api_key_here>', 'CLICKUP_API_KEY=<your_clickup_api_key_here>', 'RESEND_API_KEY=<enterithere>', 'ALPACA_API_KEY="<drill-key>", ALPACA_SECRET_KEY="drill-sec"'
- $ git log --all -p \| grep -nE '(Bearer [A-Za-z0-9._-]{20,}\|APCA-API-(KEY-ID\|SECRET-KEY)["': ]+[A-Za-z0-9]{16,}\|[a-z]+://[^/ :]+:[^@ /]{6,}@\|AIza[0-9A-Za-z_-]{35})' -> only 'DATABASE_URL=postgresql://trading:trading@localhost:5433/trading' (a throwaway local dev DB credential)
- docker-compose.yml:13@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'POSTGRES_PASSWORD: trading': a throwaway password for a localhost-only dev Postgres container, documented as such at line 6. Not a secret
- `$ git log --all --diff-filter=A --name-only --format= \| grep -E '(^\|/)\.env($\|\.)' -> (no output, rc=1): no .env file was ever committed`

## SE2 (C): met

> Secrets come from the environment. A committed template lists variable names with no values, and the local secrets file is git-ignored.

**claude: met.** Secrets are read from the process environment or a local .env file, and .env is git-ignored. The template's secret variables carry placeholders rather than real values. It does include a non-secret real EMAIL_TO address and endpoint URLs.

- `env.template:5@8d548a53cd20ce6a3aa08e2deae1350e0db675ff ALPACA_API_KEY=<your_alpaca_api_key_here> (secret vars hold placeholders only, also lines 6, 21, 25)`
- `scripts/_env.sh:4@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'Precedence: PROCESS ENV WINS over .env.' (line 24 exports from the env file)`
- `$ git check-ignore -v .env .env.drill -> '.gitignore:1:.env	.env' '.gitignore:2:.env.*	.env.drill'`

**codex: unmet.** The broker wrapper reads environment credentials, and Git ignores both local secrets files. The committed template assigns nonempty placeholders to the Alpaca, Perplexity and Resend key variables, which fails the rubric’s empty-value requirement.

- `scripts/_env.sh:23@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:64@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `$ git check-ignore -v --no-index .env .env.drill → .gitignore:1:.env	.env .gitignore:2:.env.*	.env.drill`
- `env.template:5@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `env.template:21@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `env.template:25@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

**tiebreak: met.** Credentials reach the scripts as environment variables; .env only fills in variables that are not already set. The committed env.template gives every secret variable a placeholder, never a real value. Only non-secret config (endpoints, model name, strategy version) has real values. .env and .env.drill are both git-ignored.

- env.template:5@8d548a53cd20ce6a3aa08e2deae1350e0db675ff 'ALPACA_API_KEY=<your_alpaca_api_key_here>' (secret variables hold placeholders only: line 6 'ALPACA_SECRET_KEY=your_alpaca_secret_key_here', line 21 'PERPLEXITY_API_KEY=<your_perplexity_api_key_here>', line 25 'RESEND_API_KEY=<enterithere>'; line 34 'DATABASE_URL=' is empty)
- scripts/_env.sh:20@8d548a53cd20ce6a3aa08e2deae1350e0db675ff lines 20-25 read the git-ignored env file, skip any key already set in the process env (line 23 '[[ -n "${!key:-}" ]] && continue'), and export the rest (line 24 'export "$key=$value"')
- scripts/alpaca.sh:62@8d548a53cd20ce6a3aa08e2deae1350e0db675ff '[[ -n "${ALPACA_API_KEY:-}" && -n "${ALPACA_SECRET_KEY:-}" ]] \|\| { echo "REFUSING: ..."; exit 6; }': credentials are taken from environment variables, not hard-coded
- `$ git check-ignore -v --no-index .env .env.drill -> '.gitignore:1:.env	.env' '.gitignore:2:.env.*	.env.drill'`
- `$ git ls-files \| grep -E '(^\|/)\.env' -> (no output): no local secrets file is tracked`

## SE3 (B): unmet

> A secret scan runs automatically, in a pre-commit hook or in CI.

**claude: unmet.** No secret scan runs automatically, either in CI or in a pre-commit hook.

- $ ls .github/workflows -> dashboard.yml heartbeat.yml protection-monitor.yml tests.yml (none run a secret scanner; see .github/workflows/tests.yml:13-85@8d548a53cd20ce6a3aa08e2deae1350e0db675ff)
- `$ cat .pre-commit-config.yaml; git config --get core.hooksPath -> (no output, no pre-commit config or hooks path)`
- `$ grep -rniE 'gitleaks\|trufflehog\|detect-secrets\|secret.?scan' -l . -> docs/RUBRIC.md only`

**codex: unmet.** None of the four tracked workflows invokes a secret scan, and the checkout contains no tracked pre-commit hook that runs one.

- `$ git grep -iEn 'gitleaks\|trufflehog\|detect-secrets\|secretlint\|git-secrets\|secret.scann\|trivy' HEAD -- .github \| wc -l → 0`
- `$ git ls-files \| rg -i '(^\|/)(pre-commit\|\.pre-commit-config\.yaml\|\.githooks/\|\.husky/\|lefthook\.yml)' \| wc -l → 0`
- `.github/workflows/tests.yml:23@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## SE4 (B): met

> Committed logs and run records contain no credential values or authorization headers (pattern search over the record directories).

**claude: met.** The record directories and their full history mention credential variable names only (for example 'RESEND_API_KEY restricted (send-only)'). They contain no credential values and no auth headers.

- $ ls memory state -> memory/{BLOTTER.json,...,TRADE-LOG.md,WEEKLY-REVIEW.md} state/events.jsonl (run records live in state/events.jsonl per scripts/run_record.py)
- $ git log --all -p -- state memory docs/audits \| grep '^+' \| grep -oE '(re_[A-Za-z0-9_]{15,}\|PK[A-Z0-9]{18}\b\|AK[A-Z0-9]{18}\b\|pplx-[A-Za-z0-9]{15,}\|[A-Z_]*(KEY\|SECRET\|TOKEN)[A-Z_]*=[^ "]{6,}\|Bearer [A-Za-z0-9._-]{10,}\|APCA-API-[A-Z-]+: *[A-Za-z0-9]{8,})' -> (no output)
- `$ grep -rnE -i '(APCA-API-(KEY-ID\|SECRET-KEY)\|Authorization:\|Bearer [A-Za-z0-9]\|...)' memory state docs/dashboard docs/brain -> (no output)`

**codex: met.** The credential scans found no leaks in the committed logs or state records. The separate search also found zero authorization headers, bearer tokens or password-bearing Postgres URLs in those records and their published derivatives.

- `$ gitleaks dir --no-banner --redact=100 memory → 12:02PM INF no leaks found`
- `$ gitleaks dir --no-banner --redact=100 state → 12:02PM INF no leaks found`
- $ git grep -IEin 'Authorization[[:space:]"]*:\|APCA-API-(KEY-ID\|SECRET-KEY)[[:space:]"]*:\|Bearer[[:space:]]+[^[:space:]]+\|(postgres\|postgresql)://[^/[:space:]]+:[^/[:space:]]+@' HEAD -- memory state docs/brain docs/dashboard/data.js docs/DRILLS.md \| wc -l → 0

## SE5 (B): met

> Broker access defaults to paper, and code refuses a live endpoint unless it is explicitly configured.

**claude: met.** Broker access defaults to paper and refuses live endpoints outright. This is stricter than the criterion, which allows live when explicitly configured. Every broker-calling path found (alpaca.sh, heartbeat.py, validate_order.py) guards the endpoint.

- `scripts/alpaca.sh:31@8d548a53cd20ce6a3aa08e2deae1350e0db675ff API="${ALPACA_ENDPOINT:-https://paper-api.alpaca.markets/v2}"`
- `scripts/alpaca.sh:39-42@8d548a53cd20ce6a3aa08e2deae1350e0db675ff refuses any endpoint != paper URL, exit 4`
- $ ALPACA_ENDPOINT=https://api.alpaca.markets/v2 ALPACA_API_KEY=x ALPACA_SECRET_KEY=y bash scripts/alpaca.sh account -> 'REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported.' rc=4
- `scripts/heartbeat.py:216-217@8d548a53cd20ce6a3aa08e2deae1350e0db675ff the direct Python path also refuses a non-paper endpoint`

**codex: met.** The broker wrapper defaults to the exact paper URL. An explicit live URL triggered exit 4 before credential lookup or network access.

- `scripts/alpaca.sh:31@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:39@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- $ env -i PATH="$PATH" ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account; echo "exit=$?" → REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported. exit=4

## SE6 (A): unmet

> A written threat analysis covers the LLM's exposure: untrusted input (web, news), tool access (broker) and outbound channels (email), with a mitigation for each leg.

**claude: unmet.** No written threat analysis exists covering untrusted web/news input, broker tool access and email egress, with mitigations for each.

- $ grep -rniE 'injection\|exfiltrat\|untrusted\|attack\|threat' . --include='*.md' (excluding RUBRIC/.git) -> only market commentary hits (memory/RESEARCH-LOG.md, memory/TRADE-LOG.md) and docs/DRILLS.md:20 'Fault injection'
- `$ grep -rliE 'threat\|prompt injection\|untrusted' docs ARCHITECTURE.md README.md CONTEXT.md -> docs/RUBRIC.md only`

**codex: unmet.** The code exposes all three relevant paths: external research, broker mutations and outbound email. I found no written threat analysis tracing how untrusted content could influence those tools and identifying a mitigation for each leg.

- $ git grep -l -iE 'attack surface\|prompt.injection\|threat.model\|exfiltrat\|untrusted (web\|news\|external\|content)\|hostile (web\|news\|content)\|malicious (web\|news\|content)\|indirect injection' HEAD -- ':!docs/RUBRIC.md' \| wc -l → 0
- `scripts/perplexity.sh:34@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/alpaca.sh:130@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`
- `scripts/email.sh:64@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## SE7 (A): met

> A dependency vulnerability scan of the locked dependencies reports no known high or critical vulnerability, or the scan runs in CI.

**claude: met.** pip-audit over the dependencies locked in uv.lock (all extras) reports no known vulnerabilities. The Node dispatcher has no dependencies.

- $ uv export --frozen --all-extras --no-hashes --no-emit-project -> iniconfig==2.3.0 packaging==26.3 pluggy==1.6.0 psycopg==3.3.4 psycopg-binary==3.3.4 pygments==2.20.0 pytest==9.1.1 typing-extensions==4.16.0 ...
- `$ uvx pip-audit -r req.txt --no-deps --disable-pip -> 'No known vulnerabilities found'`
- `dispatcher/package.json@8d548a53cd20ce6a3aa08e2deae1350e0db675ff declares no dependencies`

**codex: met.** OSV-Scanner checked all ten locked third-party packages against its local PyPI advisory database and reported no known vulnerabilities.

- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/private/tmp/se-audit.PIDE8d64/osvdb /private/tmp/se-audit.PIDE8d64/osv-scanner scan source --offline --offline-vulnerabilities --lockfile uv.lock → uv.lock file and found 10 packages
- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/private/tmp/se-audit.PIDE8d64/osvdb /private/tmp/se-audit.PIDE8d64/osv-scanner scan source --offline --offline-vulnerabilities --lockfile uv.lock → Loaded PyPI local db from /private/tmp/se-audit.PIDE8d64/osvdb/osv-scanner/PyPI/all.zip No issues found

## SE8 (A): unmet

> Every CI workflow declares an explicit least-privilege `permissions:` block.

**claude: unmet.** Three of four workflows declare a permissions block, but tests.yml declares none, so it inherits the default token permissions.

- `$ cat -n .github/workflows/tests.yml -> lines 1-85 contain no 'permissions:' key (on: at line 7, jobs: at line 13)`
- dashboard.yml:15@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, heartbeat.yml:28@8d548a53cd20ce6a3aa08e2deae1350e0db675ff, protection-monitor.yml:49@8d548a53cd20ce6a3aa08e2deae1350e0db675ff declare permissions

**codex: unmet.** The dashboard, heartbeat and protection-monitor workflows declare permissions. The tests workflow has no workflow-level or job-level permissions block.

- $ for p in .github/workflows/*.yml; do if ! rg -q '^[[:space:]]*permissions:' "$p"; then echo "$p lacks permissions"; fi; done → .github/workflows/tests.yml lacks permissions
- `.github/workflows/tests.yml:13@8d548a53cd20ce6a3aa08e2deae1350e0db675ff`

## Top gaps (as reported by each grader)

**claude:**
- SE3 (B): add an automatic secret scan, such as a gitleaks job in tests.yml over the full history or a pre-commit hook. This lifts the grade to B by itself.
- SE8 (A): add an explicit least-privilege 'permissions: contents: read' block to .github/workflows/tests.yml.
- SE6 (A): write a threat analysis of the LLM's exposure covering untrusted web/news input (prompt injection), broker tool access and email egress, with a mitigation for each.

**codex:**
- SE1 — Require a locally supplied Postgres password and rotate any database initialized with the committed default. Verify the retired value grants no access and rerun the full-history scan.
- SE2 — Leave the template assignments empty, including all credential fields. Put illustrative settings in separate setup instructions.
- SE3 — Add a secret scan to pull-request and push CI, and verify that a synthetic scanner fixture makes the job fail.
