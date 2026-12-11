# SE: Security and secrets

Run `2026-12-08-final4` · SHA `b1e5d47f754d3526e47430eaba501c875322c344` · rubric 1.0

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

**claude: met.** I couldn't install gitleaks locally (the download was denied). Instead I ran a pattern search over every added line in history and found no secrets. CI's gitleaks run on the graded SHA scanned the full history and found no leaks. In this clone, the graded SHA is a refs/replace alias of HEAD 63a0317.

- $ gh run view 48061425399 --json headSha,conclusion,workflowName -> {"conclusion":"success","headSha":"b1e5d47f754d3526e47430eaba501c875322c344","workflowName":"secret-scan"}; its log: "1621 commits scanned." ... "no leaks found"
- $ git rev-list --all \| wc -l -> 1477; $ git log --all -p \| grep '^+' \| grep -E '(AKIA..\|PK[A-Z0-9]{18}\|re_..\|pplx-\|ghp_\|github_pat_\|sk-..\|BEGIN .*PRIVATE KEY\|(API_KEY\|SECRET_KEY\|APCA-API-*)=<16+ chars>)' -> only 3 hits, all pattern literals (e.g. '+[[ "$GH_DISPATCH_TOKEN" == github_pat_* ]]', '+    assert not re.search(r"(github_pat_\|ghp_)\w+", text)')
- `$ git log --all --name-only --format= \| sort -u \| grep -E '(^\|/)\.env\|credentials\|\.pem$\|\.key$\|secret' -> only .github/workflows/secret-scan.yml`

**codex: met.** Gitleaks 8.30.1 found no secrets in the working tree or across the prepared clone’s full history, including merge changes.

- `$ git rev-parse --is-shallow-repository → false`
- $ /tmp/se-verify.6GI635d6/gitleaks git . --log-opts='--all --full-history --diff-merges=first-parent --root' --redact --no-banner --no-color → 2:49PM INF 1468 commits scanned. 2:49PM INF scanned ~10987953 bytes (10.99 MB) in 2.23s 2:49PM INF no leaks found
- `$ /tmp/se-verify.6GI635d6/gitleaks dir . --redact --no-banner --no-color → 2:48PM INF no leaks found`

## SE2 (C): met

> Secrets come from the environment. A committed template lists variable names with no values, and the local secrets file is git-ignored.

**claude: met.** Secrets are read from the process environment, with an optional git-ignored .env file. The template gives placeholder values rather than real credentials. It also contains a real EMAIL_TO address, which is personal information but not a secret.

- env.template:5@b1e5d47 'ALPACA_API_KEY=<your_alpaca_api_key_here>'; env.template:6 'ALPACA_SECRET_KEY=your_alpaca_secret_key_here'; env.template:21 'PERPLEXITY_API_KEY=<your_perplexity_api_key_here>'; env.template:25 'RESEND_API_KEY=<enterithere>'
- `$ git check-ignore -v .env .env.drill -> '.gitignore:1:.env	.env' / '.gitignore:2:.env.*	.env.drill'`
- `scripts/_env.sh:4@b1e5d47 '# Precedence: PROCESS ENV WINS over .env.'; scripts/_env.sh:17 'ENV_FILE="$ROOT/.env"'`

**codex: unmet.** The wrappers read secrets from the environment and Git ignores both local secrets files. The committed template fails the explicit no-values requirement: its credential variables have nonempty placeholders and EMAIL_TO has a concrete recipient.

- `scripts/_env.sh:23@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:64@b1e5d47f754d3526e47430eaba501c875322c344`
- `$ git check-ignore -v .env .env.drill → .gitignore:1:.env	.env .gitignore:2:.env.*	.env.drill`
- `env.template:5@b1e5d47f754d3526e47430eaba501c875322c344`
- `env.template:25@b1e5d47f754d3526e47430eaba501c875322c344`
- `env.template:26@b1e5d47f754d3526e47430eaba501c875322c344`

**tiebreak: met.** Credentials are read from the process environment (alpaca.sh, heartbeat.py), and _env.sh only fills in unset variables from the git-ignored .env/.env.drill. The committed env.template lists every secret variable name. Each secret has either an obvious placeholder (your_..._here, enterithere, '...') or nothing at all, so no credential value is committed. Both .env and .env.* are git-ignored, and neither file appears anywhere in history. I read 'no values' as 'no secret values'. Placeholders carry no credential, and the non-secret defaults (endpoints, model, STRATEGY_VERSION) aren't secrets. One caveat from a stricter reading: env.template:26 commits a real personal address in EMAIL_TO. That's personal data, not a credential, so it doesn't fail this criterion, but the template doesn't meet a literal 'names only' standard.

- `scripts/_env.sh:23@b1e5d47f754d3526e47430eaba501c875322c344 '[[ -n "${!key:-}" ]] && continue                        # process env wins'`
- `scripts/_env.sh:17@b1e5d47f754d3526e47430eaba501c875322c344 'ENV_FILE="$ROOT/.env"'`
- `scripts/alpaca.sh:64@b1e5d47f754d3526e47430eaba501c875322c344 '_KEY="$ALPACA_API_KEY"; _SEC="$ALPACA_SECRET_KEY"'`
- `scripts/heartbeat.py:283@b1e5d47f754d3526e47430eaba501c875322c344 'prod = (environ.get("ALPACA_API_KEY"), environ.get("ALPACA_SECRET_KEY"))'`
- `env.template:5@b1e5d47f754d3526e47430eaba501c875322c344 'ALPACA_API_KEY=<your_alpaca_api_key_here>'`
- `env.template:6@b1e5d47f754d3526e47430eaba501c875322c344 'ALPACA_SECRET_KEY=your_alpaca_secret_key_here'`
- `env.template:21@b1e5d47f754d3526e47430eaba501c875322c344 'PERPLEXITY_API_KEY=<your_perplexity_api_key_here>'`
- `env.template:25@b1e5d47f754d3526e47430eaba501c875322c344 'RESEND_API_KEY=<enterithere>'`
- `env.template:12@b1e5d47f754d3526e47430eaba501c875322c344 '#   DRILL_ALPACA_API_KEY=...'`
- `$ git check-ignore -v .env .env.drill env.template -> '.gitignore:1:.env	.env' / '.gitignore:2:.env.*	.env.drill' (env.template not ignored; it is tracked)`
- `$ git ls-tree -r --name-only b1e5d47f754d3526e47430eaba501c875322c344 \| grep -i env -> 'env.template' / 'scripts/_env.sh' (no .env or .env.drill tracked)`
- `$ git log b1e5d47f754d3526e47430eaba501c875322c344 --oneline -- .env .env.drill -> (empty: never committed)`

## SE3 (B): met

> A secret scan runs automatically, in a pre-commit hook or in CI.

**claude: met.** A pinned, checksum-verified gitleaks binary scans the full history in CI on every push and pull request. It passed on the graded SHA.

- `.github/workflows/secret-scan.yml:14-17@b1e5d47 'on: push: pull_request: workflow_dispatch:'; :44-47 'Scan full history ... gitleaks git . --redact'`
- `$ gh run list --workflow secret-scan.yml --branch main -L 3 -> 'completed success Merge pull request #320 ... secret-scan main push 48061425399'`

**codex: met.** Pushes and pull requests trigger a full-history checkout and a redacted Gitleaks scan.

- `.github/workflows/secret-scan.yml:15@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/secret-scan.yml:16@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/secret-scan.yml:29@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/secret-scan.yml:47@b1e5d47f754d3526e47430eaba501c875322c344`

## SE4 (B): met

> Committed logs and run records contain no credential values or authorization headers (pattern search over the record directories).

**claude: met.** I searched the run records (state/events.jsonl), memory/, data/, replay/ and the audit directories. They contain no credential values or authorization headers, only mentions of variable names.

- $ git grep -nIiE 'APCA-API\|Authorization:\|Bearer [A-Za-z0-9]\|x-api-key\|api[_-]?key[:=]<12+ chars>\|secret[_-]?key[:=]<12+ chars>\|PK[A-Z0-9]{18}\|pplx-\|re_[A-Za-z0-9]{8}' -- memory state logs data docs/audits docs/dashboard replay -> one hit only, docs/audits/2026-09-17/probes.py:52 (shutil.ignore_patterns, not a credential)
- $ grep -niE 'authorization\|apca-api\|bearer\|api_key\|secret' state/events.jsonl -> 15 lines, all naming RESEND_API_KEY as a variable (e.g. 'RESEND_API_KEY is send-only (restricted_api_key)'), no values

**codex: met.** The targeted search found no authorization headers or provider-token patterns in the committed logs, run records, broker data, replay cases or generated records.

- $ git grep -IilE 'Authorization["[:space:]]*:\|APCA-API-(KEY-ID\|SECRET-KEY)["[:space:]]*:\|Bearer[[:space:]]+[A-Za-z0-9_./+=-]+\|(pplx-\|re_\|ghp_\|sk-)[A-Za-z0-9_-]{16,}\|(AK\|PK)[A-Z0-9]{18}' HEAD -- memory state data replay docs/brain docs/dashboard/data.js; echo "git grep exit=$?" → git grep exit=1
- `$ /tmp/se-verify.6GI635d6/gitleaks dir . --redact --no-banner --no-color → 2:48PM INF no leaks found`

## SE5 (B): met

> Broker access defaults to paper, and code refuses a live endpoint unless it is explicitly configured.

**claude: met.** Broker access defaults to the paper endpoint, and the code refuses a live endpoint unconditionally. That is stricter than the criterion, which allows explicitly configured live access. The direct-HTTP Python path (heartbeat.py) also checks for the paper endpoint.

- scripts/alpaca.sh:31@b1e5d47 'API="${ALPACA_ENDPOINT:-https://paper-api.alpaca.markets/v2}"'; scripts/alpaca.sh:39-42 refuses any endpoint other than the paper URL, exit 4
- $ env -i PATH=$PATH HOME=$HOME ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account -> 'REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported.' exit=4
- scripts/heartbeat.py:294-296@b1e5d47 'if not endpoint.startswith("https://paper-api.alpaca.markets"): raise RuntimeError(...)'; scripts/validate_order.py:278-279 paper default

**codex: met.** The trading wrapper defaults to the exact paper URL and rejected the live URL before any request. The read-only calendar workflow sets the paper URL explicitly, though its Python guard checks only the URL prefix.

- `scripts/alpaca.sh:31@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:39@b1e5d47f754d3526e47430eaba501c875322c344`
- $ env -i PATH="$PATH" ALPACA_ENDPOINT=https://api.alpaca.markets/v2 bash scripts/alpaca.sh account; echo "wrapper exit=$?" → REFUSING: ALPACA_ENDPOINT is not a paper endpoint (https://api.alpaca.markets/v2). This deployment is paper-only; no live override is supported. wrapper exit=4
- `.github/workflows/heartbeat.yml:44@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/heartbeat.py:295@b1e5d47f754d3526e47430eaba501c875322c344`

## SE6 (A): met

> A written threat analysis covers the LLM's exposure: untrusted input (web, news), tool access (broker) and outbound channels (email), with a mitigation for each leg.

**claude: met.** The threat model covers all three legs and names a mitigation for each. It also states the threats it leaves unmitigated: arbitrary egress hosts, a model-edited gate, and an overridable email recipient. I spot-checked the cited code and it exists as described.

- docs/THREAT-MODEL.md:41@b1e5d47 '## Leg 1: untrusted input' (Perplexity/WebSearch/news), mitigation at :55-62 = exact-payload gate + risk engine; verified scripts/alpaca.sh:122-130 refuses mutations without ALPACA_RISK_OK and re-runs validate_mutation.py on the exact body
- docs/THREAT-MODEL.md:128 '## Leg 2: tool access (the broker)', mitigations at :135-141 (paper guard, account pin); verified scripts/alpaca.sh:39 and :133 '_verify_account >/dev/null \|\| exit 8'
- docs/THREAT-MODEL.md:184 '## Leg 3: outbound channels' (email, git push, issues), email mitigation via send-only key and fixed recipient handling; verified scripts/email.sh:47-48 and :60
- `README.md:294@b1e5d47 '[Threat model](docs/THREAT-MODEL.md)'`

**codex: met.** The analysis maps injected research to order validation, broker access to paper and account guards, and email exposure to a send-only key. The recorded restricted-key response supports the email mitigation, whose scope still permits outbound mail.

- `docs/THREAT-MODEL.md:257@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/THREAT-MODEL.md:260@b1e5d47f754d3526e47430eaba501c875322c344`
- `docs/THREAT-MODEL.md:263@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/validate_mutation.py:395@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alpaca.sh:133@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/email.sh:102@b1e5d47f754d3526e47430eaba501c875322c344`
- `state/events.jsonl:32@b1e5d47f754d3526e47430eaba501c875322c344`
- $ env -u DATABASE_URL pytest -q tests/test_threat_model_citations.py tests/test_broker_boundary.py::test_changed_quantity_never_reaches_post tests/test_build_dashboard_data.py::test_alpaca_wrapper_refuses_live_endpoint tests/test_email_sh.py::test_send_only_key_is_sent_unverified_not_a_failure → 7 passed in 2.59s

## SE7 (A): met

> A dependency vulnerability scan of the locked dependencies reports no known high or critical vulnerability, or the scan runs in CI.

**claude: met.** There is no dependency scan in CI. However, a local pip-audit of every package locked in uv.lock, with all extras, reports no known vulnerabilities, and the npm package declares no dependencies.

- $ uv export --frozen --all-extras --no-emit-project --no-hashes -o req.txt -> 18 pinned packages (psycopg==3.3.4, pytest==9.1.1, mypy==2.4.1, ruff==0.17.6, coverage==7.18.0, ...)
- `$ uvx pip-audit -r req.txt --no-deps --disable-pip -> 'No known vulnerabilities found'`
- `dispatcher/package.json@b1e5d47 declares no dependencies`

**codex: met.** OSV-Scanner checked all 18 locked packages against its local PyPI advisory database and reported no known vulnerabilities.

- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/tmp/se-verify.6GI635d6/db /tmp/se-verify.6GI635d6/osv-scanner scan source --offline --offline-vulnerabilities --all-vulns -L uv.lock → Scanned /var/folders/dg/l8j2f3kx1s987yrws87fdqbh0000gn/T/trading-grading/clones/2026-12-08-final4-SE-codex/uv.lock file and found 18 packages
- $ OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/tmp/se-verify.6GI635d6/db /tmp/se-verify.6GI635d6/osv-scanner scan source --offline --offline-vulnerabilities --all-vulns -L uv.lock → Loaded PyPI local db from /tmp/se-verify.6GI635d6/db/osv-scanner/PyPI/all.zip No issues found

## SE8 (A): met

> Every CI workflow declares an explicit least-privilege `permissions:` block.

**claude: met.** All 5 workflows declare an explicit top-level permissions block. Each write scope matches a write the workflow actually performs (a push or an issue); the rest are read-only.

- `.github/workflows/tests.yml:14-15@b1e5d47 'permissions: contents: read'`
- `.github/workflows/secret-scan.yml:19-20 'permissions: contents: read'`
- `.github/workflows/heartbeat.yml:30-33 'contents: read / actions: read / issues: write' (issues used at :93-97 gh issue create/comment)`
- `.github/workflows/protection-monitor.yml:51-53 'contents: write / issues: write' (state store push per :48, alert_unverified issue at :102)`
- `.github/workflows/dashboard.yml:24-25 'contents: write' (git push origin HEAD:main at :86)`

**codex: met.** All five workflows declare permissions. Tests and secret scanning have read-only access, contents writes support dashboard publication and monitor records, and the alerting jobs have issue writes plus Actions read where the heartbeat inspects workflow runs.

- `.github/workflows/dashboard.yml:24@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/heartbeat.yml:30@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/protection-monitor.yml:51@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/secret-scan.yml:19@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/tests.yml:14@b1e5d47f754d3526e47430eaba501c875322c344`
- `.github/workflows/dashboard.yml:86@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/state_store.py:305@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/heartbeat.py:327@b1e5d47f754d3526e47430eaba501c875322c344`
- `scripts/alert_unverified.sh:87@b1e5d47f754d3526e47430eaba501c875322c344`

## Top gaps (as reported by each grader)

**claude:**
- SE7 rests on a local pip-audit run, not on CI. Adding a pip-audit or osv-scanner job over uv.lock to CI would keep it met as dependencies change.
- SE2: env.template uses placeholder values ('your_..._here', 'enterithere') and a real EMAIL_TO address. Leaving those values empty would satisfy a strict 'names with no values' reading.
- SE6 residuals: the email recipient and RESEND_API_BASE can be overridden from the environment, and egress hosts are unrestricted (docs/THREAT-MODEL.md:196-199, :249). Pinning the recipient and API host would close the weakest outbound mitigation.

**codex:**
- SE2 is the sole unmet criterion. Leave assignments empty in env.template and move example values to setup documentation. Section 1 requires both C criteria for a grade of C or higher.
